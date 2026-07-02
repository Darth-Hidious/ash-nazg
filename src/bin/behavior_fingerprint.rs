//! Behavioral fingerprint: a SECOND position for each entity based on WHO it appears with in the
//! graph (relationship neighbors + entities sharing an article), not its name. OOD-proof — works
//! even for entities the embedding model never saw, because it's built from OUR observed crowd,
//! not the model's training knowledge. We turn each entity's crowd into text ("X. Appears
//! alongside: A, B, C") and embed THAT → n.behavior (separate vector + index from n.embedding).
//!
//! Incremental + self-healing: fast cycles fingerprint only entities that have NO fingerprint yet
//! (so new firehose entities are covered quickly); every `full_every` cycles it re-fingerprints
//! EVERYONE to repair drift (an entity's crowd grows as it's mentioned more). FalkorDB / embed-
//! server hiccups are logged and retried, never fatal.
//! Usage: cargo run --bin behavior_fingerprint -- [batch] [poll_secs] [full_every]
//!        poll_secs 0 = one-shot full pass (original behaviour).
use serde::Deserialize;

#[derive(Deserialize)] struct EmbResp { data: Vec<EmbData> }
#[derive(Deserialize)] struct EmbData { embedding: Vec<f32> }

fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('\'', "\\'") }
fn as_string(v: &redis::Value) -> Option<String> {
    match v {
        redis::Value::BulkString(b) => Some(String::from_utf8_lossy(b).into_owned()),
        redis::Value::SimpleString(s) => Some(s.clone()),
        redis::Value::Array(a) => a.iter().find_map(as_string),
        _ => None,
    }
}

/// The crowd query. `full=false` restricts to entities with no fingerprint yet (cheap, frequent);
/// `full=true` re-does everyone (repairs drift, run occasionally).
fn crowd_query(full: bool) -> String {
    let missing_only = if full { "" } else { "AND n.behavior IS NULL " };
    format!(
        "MATCH (n:Node) WHERE n.name IS NOT NULL {missing_only}\
         OPTIONAL MATCH (n)-[:REL]-(a:Node) \
         OPTIONAL MATCH (n)-[:MENTIONED_IN]->(:Document)<-[:MENTIONED_IN]-(b:Node) WHERE b.id <> n.id \
         WITH n, collect(DISTINCT a.name) + collect(DISTINCT b.name) AS nbrs \
         WHERE size(nbrs) > 0 RETURN n.id, n.name, reduce(s='', x IN nbrs[..25] | s + x + ', ')"
    )
}

/// One pass. Returns how many entities were (re)fingerprinted.
fn fingerprint_cycle(
    con: &mut redis::Connection,
    http: &reqwest::blocking::Client,
    graph: &str,
    embed_url: &str,
    batch: usize,
    full: bool,
) -> Result<usize, Box<dyn std::error::Error>> {
    let rows: redis::Value = redis::cmd("GRAPH.QUERY").arg(graph).arg(crowd_query(full)).query(con)?;

    let mut items: Vec<(String, String, String)> = Vec::new();
    if let redis::Value::Array(top) = &rows {
        if let Some(redis::Value::Array(rs)) = top.get(1) {
            for row in rs {
                if let redis::Value::Array(cells) = row {
                    let id = cells.get(0).and_then(as_string);
                    let name = cells.get(1).and_then(as_string);
                    let nbrtext = cells.get(2).and_then(as_string).unwrap_or_default();
                    if let (Some(id), Some(name)) = (id, name) {
                        if !nbrtext.trim().is_empty() { items.push((id, name, nbrtext)); }
                    }
                }
            }
        }
    }
    if items.is_empty() { return Ok(0); }
    eprintln!("entities to fingerprint{}: {}", if full { " (full refresh)" } else { "" }, items.len());

    let mut done = 0usize;
    for chunk in items.chunks(batch) {
        let texts: Vec<String> = chunk.iter()
            .map(|(_, name, nbrtext)| format!("{}. Appears alongside: {}", name, nbrtext))
            .collect();
        let inputs: Vec<&str> = texts.iter().map(|s| s.as_str()).collect();
        let body = serde_json::json!({ "input": inputs, "model": "qwen3" });
        let resp: EmbResp = match http.post(embed_url).json(&body).send().and_then(|r| r.json()) {
            Ok(r) => r, Err(e) => { eprintln!("embed batch failed: {e} (skipping batch)"); continue; }
        };
        for ((id, _, _), ed) in chunk.iter().zip(resp.data.iter()) {
            let lit = ed.embedding.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",");
            let setq = format!("MATCH (n:Node {{id:'{}'}}) SET n.behavior = vecf32([{}]) RETURN 1", esc(id), lit);
            let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.QUERY").arg(graph).arg(&setq).query(con);
            done += 1;
        }
    }
    Ok(done)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let embed_url = std::env::var("ASH_NAZG_EMBED").unwrap_or_else(|_| "http://127.0.0.1:8082/v1/embeddings".into());
    let dim: usize = std::env::var("ASH_NAZG_EMBED_DIM").ok().and_then(|s| s.parse().ok()).unwrap_or(2560);
    let batch: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(16);
    let poll: u64 = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(0);      // 0 = one-shot
    let full_every: u64 = std::env::args().nth(3).and_then(|s| s.parse().ok()).unwrap_or(12); // every Nth cycle = full

    let http = reqwest::blocking::Client::builder().timeout(std::time::Duration::from_secs(120)).build()?;
    if poll > 0 { eprintln!("FINGERPRINT daemon: missing every {poll}s, full refresh every {full_every} cycles"); }

    let mut cycle: u64 = 0;
    loop {
        // one-shot keeps the original behaviour (a single full pass); daemon does incremental + periodic full
        let full = poll == 0 || (full_every > 0 && cycle % full_every == 0);
        match redis::Client::open(falkor.clone()).and_then(|c| c.get_connection()) {
            Ok(mut con) => {
                let idx = format!("CREATE VECTOR INDEX FOR (n:Node) ON (n.behavior) OPTIONS {{dimension:{dim}, similarityFunction:'cosine'}}");
                let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.QUERY").arg(&graph).arg(&idx).query(&mut con);
                match fingerprint_cycle(&mut con, &http, &graph, &embed_url, batch, full) {
                    Ok(0) => {}
                    Ok(n) => println!("fingerprint cycle: {n} entities{}", if full { " (full)" } else { "" }),
                    Err(e) => eprintln!("fingerprint cycle error: {e} (retry next interval)"),
                }
            }
            Err(e) => eprintln!("falkor connect failed: {e} (retry next interval)"),
        }
        if poll == 0 { break; }
        cycle = cycle.wrapping_add(1);
        std::thread::sleep(std::time::Duration::from_secs(poll));
    }
    Ok(())
}
