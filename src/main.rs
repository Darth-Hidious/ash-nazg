//! Ash Nazg core — FalkorDB + GLiNER (pure Rust). /ingest = text -> entities (nodes)
//! + relations (CANDIDATE edges, confidence-thresholded). One shared model for NER+RE.
use std::env;
use std::sync::{Arc, Mutex};
use axum::{routing::{get, post}, Router, extract::State, Json};
use redis::{aio::ConnectionManager, Value};
use serde::Deserialize;
use serde_json::{json, Value as J};
use tracing_subscriber::EnvFilter;
use composable::*;
use orp::model::Model;
use orp::pipeline::*;
use orp::params::RuntimeParameters;
use gliner::model::params::Parameters;
use gliner::model::pipeline::{token::TokenPipeline, relation::RelationPipeline};
use gliner::model::input::{text::TextInput, relation::schema::RelationSchema};
use gliner::model::output::decoded::SpanOutput;
use gliner::model::output::relation::RelationOutput;

const REL_THRESHOLD: f32 = 0.60;

#[derive(Clone)]
struct App { conn: ConnectionManager, graph: String, model: Arc<Mutex<Model>>, tok: String }

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt().with_env_filter(EnvFilter::try_from_default_env().unwrap_or_else(|_| "ash_nazg=info".into())).init();
    let url = env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let conn = ConnectionManager::new(redis::Client::open(url.clone())?).await?;
    let glbase = env::var("ASH_NAZG_GLINER").unwrap_or_else(|_| "models/gliner-multitask-large-v0.5".into());
    let tok = format!("{glbase}/tokenizer.json");
    tracing::info!(%glbase, "loading GLiNER model (ort/CoreML)…");
    let model = Model::new(format!("{glbase}/onnx/model.onnx"), RuntimeParameters::default())
        .map_err(|e| anyhow::anyhow!("model load: {e}"))?;
    tracing::info!(%url, %graph, "store + extractor ready");
    let state = App { conn, graph, model: Arc::new(Mutex::new(model)), tok };

    let app = Router::new()
        .route("/health", get(|| async { "ok" }))
        .route("/status", get(status))
        .route("/node", post(upsert_node))
        .route("/edge", post(upsert_edge))
        .route("/ingest", post(ingest))
        .with_state(state);
    let addr = env::var("ASH_NAZG_ADDR").unwrap_or_else(|_| "127.0.0.1:8090".into());
    let listener = tokio::net::TcpListener::bind(&addr).await?;
    tracing::info!(%addr, "ash-nazg core listening");
    axum::serve(listener, app).await?;
    Ok(())
}

async fn cypher(app: &App, q: &str) -> redis::RedisResult<Value> {
    let mut c = app.conn.clone();
    redis::cmd("GRAPH.QUERY").arg(&app.graph).arg(q).query_async(&mut c).await
}
fn first_int(v: &Value) -> Option<i64> {
    match v { Value::Int(i)=>Some(*i), Value::BulkString(d)=>std::str::from_utf8(d).ok()?.trim().parse().ok(),
              Value::Array(a)=>a.iter().find_map(first_int), _=>None }
}
fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('\'', "\\'") }
fn err(e: impl std::fmt::Display) -> Json<J> { Json(json!({"ok":false,"error":e.to_string()})) }

async fn status(State(app): State<App>) -> Json<J> {
    let n = cypher(&app,"MATCH (n) RETURN count(n)").await.ok().as_ref().and_then(first_int).unwrap_or(0);
    let e = cypher(&app,"MATCH ()-[r]->() RETURN count(r)").await.ok().as_ref().and_then(first_int).unwrap_or(0);
    Json(json!({"store":"falkordb","graph":app.graph,"nodes":n,"edges":e}))
}

#[derive(Deserialize)] struct NodeIn { id: Option<String>, kind: String, name: Option<String>, #[serde(default)] source: String }
#[derive(Deserialize)] struct EdgeIn { src: String, dst: String, rel: String, #[serde(default)] confidence: f64, #[serde(default)] source: String }
#[derive(Deserialize)] struct IngestIn { text: String, #[serde(default)] source: String, #[serde(default)] labels: Vec<String>, #[serde(default)] event_time: String }

async fn upsert_node(State(app): State<App>, Json(n): Json<NodeIn>) -> Json<J> {
    let name = n.name.unwrap_or_default();
    let id = n.id.unwrap_or_else(|| format!("{}::{}", n.kind.to_lowercase(), name.to_lowercase()));
    let q = format!("MERGE (n:Node {{id:'{}'}}) ON CREATE SET n.created_at=timestamp() SET n.kind='{}',n.name='{}',n.source='{}',n.updated_at=timestamp() RETURN n.id",
        esc(&id),esc(&n.kind),esc(&name),esc(&n.source));
    match cypher(&app,&q).await { Ok(_)=>Json(json!({"ok":true,"id":id})), Err(e)=>err(e) }
}
async fn upsert_edge(State(app): State<App>, Json(e): Json<EdgeIn>) -> Json<J> {
    let q = format!("MATCH (a:Node {{id:'{}'}}),(b:Node {{id:'{}'}}) MERGE (a)-[r:REL {{rel:'{}'}}]->(b) ON CREATE SET r.created_at=timestamp() SET r.confidence={},r.source='{}',r.valid_from=timestamp() RETURN r.rel",
        esc(&e.src),esc(&e.dst),esc(&e.rel),e.confidence,esc(&e.source));
    match cypher(&app,&q).await { Ok(_)=>Json(json!({"ok":true})), Err(x)=>err(x) }
}

/// text -> entities (nodes, grounded) + relations (CANDIDATE edges, thresholded)
async fn ingest(State(app): State<App>, Json(req): Json<IngestIn>) -> Json<J> {
    let labels: Vec<String> = if req.labels.is_empty() {
        ["company","organization","person","location","facility","product","event","government agency"].iter().map(|s| s.to_string()).collect()
    } else { req.labels.clone() };
    let label_refs: Vec<&str> = labels.iter().map(|s| s.as_str()).collect();
    let rel_types = ["supplies","owns","partners with","located in","affects","disrupts","acquired","competes with"];

    let (entities, relations): (Vec<(String,String,f32)>, Vec<(String,String,String,f32)>) = {
        let guard = app.model.lock().unwrap();
        let m: &Model = &guard;
        let params = Parameters::default();
        let mut schema = RelationSchema::new();
        for r in rel_types { schema.push(r); }
        // NER
        let ner_in = match TextInput::from_str(&[req.text.as_str()], &label_refs) { Ok(i)=>i, Err(e)=>return err(e) };
        let ner = match TokenPipeline::new(&app.tok) { Ok(p)=>p, Err(e)=>return err(e) };
        let span_out: SpanOutput = match ner.to_composable(m,&params).apply(ner_in) { Ok(o)=>o, Err(e)=>return err(e) };
        let ents = span_out.spans.into_iter().flatten().map(|s| (s.text().to_string(), s.class().to_string(), s.probability())).collect();
        // RE
        let re_in = match TextInput::from_str(&[req.text.as_str()], &label_refs) { Ok(i)=>i, Err(e)=>return err(e) };
        let tp = match TokenPipeline::new(&app.tok) { Ok(p)=>p, Err(e)=>return err(e) };
        let rp = match RelationPipeline::default(&app.tok, &schema) { Ok(p)=>p, Err(e)=>return err(e) };
        let re = composed![ tp.to_composable(m,&params), rp.to_composable(m,&params) ];
        let rel_out: RelationOutput = match re.apply(re_in) { Ok(o)=>o, Err(e)=>return err(e) };
        let rels = rel_out.relations.into_iter().flatten().map(|r| (r.subject().to_string(), r.class().to_string(), r.object().to_string(), r.probability())).collect();
        (ents, rels)
    };

    let source = if req.source.is_empty() { "manual".into() } else { req.source.clone() };
    let et = esc(&req.event_time); // valid-time (world time), e.g. GDELT seendate YYYYMMDDTHHMMSSZ — lexicographically sortable
    // structural provenance: the source is a FIRST-CLASS node; every extracted fact links to it (PROV-O wasDerivedFrom)
    let domain = source.split('/').nth(2).unwrap_or("").to_string();
    let _ = cypher(&app, &format!(
        "MERGE (s:Source {{id:'{0}'}}) ON CREATE SET s.created_at=timestamp() SET s.url='{0}', s.domain='{1}', s.agent='gliner-ner', s.event_time='{2}' RETURN s.id",
        esc(&source), esc(&domain), et)).await;
    let mut nodes_written = 0; let mut edges_written = 0; let mut rejected = 0;
    // nodes (grounding gate)
    for (text, class, prob) in &entities {
        if !req.text.contains(text.as_str()) { rejected += 1; continue; }
        let id = format!("{}::{}", class.to_lowercase(), text.to_lowercase());
        let q = format!("MERGE (n:Node {{id:'{}'}}) ON CREATE SET n.created_at=timestamp() SET n.kind='{}',n.name='{}',n.source='{}',n.activity='gliner-ner',n.confidence={},n.event_time='{}',n.updated_at=timestamp() WITH n MATCH (s:Source {{id:'{}'}}) MERGE (n)-[:WAS_DERIVED_FROM]->(s) RETURN n.id",
            esc(&id),esc(class),esc(text),esc(&source),prob,et,esc(&source));
        if cypher(&app,&q).await.is_ok() { nodes_written += 1; }
    }
    // candidate edges (thresholded)
    for (subj, rel, obj, prob) in &relations {
        if *prob < REL_THRESHOLD { continue; }
        if !req.text.contains(subj.as_str()) || !req.text.contains(obj.as_str()) { continue; }
        let q = format!("MATCH (a:Node {{name:'{}'}}),(b:Node {{name:'{}'}}) MERGE (a)-[r:REL {{rel:'{}'}}]->(b) ON CREATE SET r.created_at=timestamp() SET r.confidence={},r.source='{}',r.activity='gliner-relation',r.candidate=true,r.event_time='{}',r.valid_from=timestamp() RETURN r.rel",
            esc(subj),esc(obj),esc(rel),prob,esc(&source),et);
        if let Ok(v) = cypher(&app,&q).await { if matches!(v, Value::Array(ref a) if !a.is_empty()) { edges_written += 1; } }
    }
    Json(json!({"ok":true,"source":source,"entities":entities.len(),"nodes_written":nodes_written,"rejected":rejected,
                "relations_found":relations.len(),"candidate_edges_written":edges_written}))
}
