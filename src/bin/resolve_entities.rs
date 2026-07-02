//! Entity resolution — the LLM-cleaned identity layer. NON-DESTRUCTIVE: never merges or deletes a
//! node; it writes validated (:SAME_AS) edges so downstream (gamma, GNN) can treat a cluster as one
//! entity while every original node and its provenance stays intact.
//!
//! Candidate generation v1: nodes sharing a normalized name but tagged with different kinds
//! (e.g. company::tsmc vs organization::tsmc). Same name + same kind -> auto-link. Same name +
//! DIFFERENT kind -> Gemma (:8081) adjudicates SAME vs genuine homonym ("Apple" co. vs "apple" fruit).
//! You CANNOT just collapse by name — that is exactly why an LLM judges the ambiguous ones.
//! (Fuzzy/alias candidates via embedding-KNN are the next candidate source.)
//!
//! Usage: cargo run --bin resolve_entities -- [max_clusters_per_cycle] [poll_secs]
use serde::Deserialize;

#[derive(Deserialize)] struct ChatResp { choices: Vec<Choice> }
#[derive(Deserialize)] struct Choice { message: Msg }
#[derive(Deserialize)] struct Msg {
    #[serde(default)] content: String,
    #[serde(default)] reasoning_content: String,
}

fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('\'', "\\'") }
fn as_string(v: &redis::Value) -> Option<String> {
    match v {
        redis::Value::BulkString(b) => Some(String::from_utf8_lossy(b).into_owned()),
        redis::Value::SimpleString(s) => Some(s.clone()),
        redis::Value::Array(a) => a.iter().find_map(as_string),
        _ => None,
    }
}
fn rows(v: &redis::Value) -> Vec<&Vec<redis::Value>> {
    let mut out = Vec::new();
    if let redis::Value::Array(top) = v {
        if let Some(redis::Value::Array(rs)) = top.get(1) {
            for r in rs { if let redis::Value::Array(c) = r { out.push(c); } }
        }
    }
    out
}

/// Ask Gemma whether two same-named, differently-typed records are the same real-world entity.
/// Returns Some(true)=same, Some(false)=homonym, None=LLM unavailable/unparseable (leave for retry).
fn gemma_same(http: &reqwest::blocking::Client, url: &str, name: &str, ka: &str, kb: &str) -> Option<bool> {
    let prompt = format!(
        "Entity resolution. Two records share a name but were tagged with different types. Decide if they refer to the SAME real-world entity.\n\
         A: name=\"{name}\", type=\"{ka}\"\nB: name=\"{name}\", type=\"{kb}\"\n\
         Same-name records are USUALLY the same entity (e.g. a firm tagged both \"company\" and \"organization\"). They are DIFFERENT only for genuine homonyms (e.g. \"Apple\" the company vs \"apple\" the fruit; a country vs a person of the same name).\n\
         Think briefly, then end with exactly one line: VERDICT: SAME   or   VERDICT: DIFFERENT");
    let body = serde_json::json!({ "messages": [{"role":"user","content": prompt}], "max_tokens": 400, "temperature": 0 });
    let resp: ChatResp = http.post(url).json(&body).send().ok()?.json().ok()?;
    let m = resp.choices.first()?;
    let text = format!("{} {}", m.message.content, m.message.reasoning_content).to_uppercase();
    let same = text.rfind("VERDICT: SAME");
    let diff = text.rfind("VERDICT: DIFFERENT");
    match (same, diff) {
        (Some(s), Some(d)) => Some(s > d),
        (Some(_), None) => Some(true),
        (None, Some(_)) => Some(false),
        (None, None) => None,
    }
}

fn run_cycle(falkor: &str, graph: &str, gemma: &str, http: &reqwest::blocking::Client, cap: usize)
    -> Result<(usize, usize, usize, usize, usize), Box<dyn std::error::Error>> {
    let cli = redis::Client::open(falkor)?;
    let mut con = cli.get_connection()?;
    let mut q = |c: &mut redis::Connection, s: &str| -> redis::RedisResult<redis::Value> {
        redis::cmd("GRAPH.QUERY").arg(graph).arg(s).query(c)
    };

    // name-clusters with >1 member and at least one unprocessed member.
    // count(n.alias_done) counts non-null = already-processed; done < total => something new to do.
    let cq = format!(
        "MATCH (n:Node) WHERE n.name IS NOT NULL \
         WITH toLower(trim(n.name)) AS k, count(n) AS total, count(n.alias_done) AS done \
         WHERE total > 1 AND done < total RETURN k ORDER BY total DESC LIMIT {cap}");
    let cr = q(&mut con, &cq)?;
    let names: Vec<String> = rows(&cr).iter().filter_map(|c| c.get(0).and_then(as_string)).collect();

    let (mut auto, mut conf, mut rej, mut edges) = (0usize, 0usize, 0usize, 0usize);
    for name in &names {
        let mq = format!("MATCH (n:Node) WHERE toLower(trim(n.name)) = '{}' RETURN n.id, n.kind", esc(name));
        let mr = q(&mut con, &mq)?;
        let members: Vec<(String, String)> = rows(&mr).iter()
            .filter_map(|c| Some((c.get(0).and_then(as_string)?, c.get(1).and_then(as_string).unwrap_or_default())))
            .collect();
        if members.len() < 2 { continue; }
        let (canon_id, canon_kind) = (members[0].0.clone(), members[0].1.clone());
        // the canonical node owns its own id as the cluster identity
        let _ = q(&mut con, &format!("MATCH (a:Node {{id:'{}'}}) SET a.canonical = a.id RETURN 1", esc(&canon_id)));

        for (id, kind) in members.iter().skip(1) {
            let same = if *kind == canon_kind {
                auto += 1; true
            } else {
                match gemma_same(http, gemma, name, &canon_kind, kind) {
                    Some(true) => { conf += 1; true }
                    Some(false) => { rej += 1; eprintln!("  homonym kept apart: '{name}' ({canon_kind} vs {kind})"); false }
                    None => continue,
                }
            };
            if same {
                let method = if *kind == canon_kind { "auto" } else { "gemma" };
                let link = format!(
                    "MATCH (a:Node {{id:'{}'}}),(b:Node {{id:'{}'}}) MERGE (a)-[r:SAME_AS]->(b) \
                     SET r.method='{}', r.resolved_at=timestamp(), b.canonical = a.id RETURN 1",
                    esc(&canon_id), esc(id), method);
                if q(&mut con, &link).is_ok() { edges += 1; }
            } else {
                // genuine homonym: give it its OWN identity so downstream never name-collapses it with the canon
                let _ = q(&mut con, &format!("MATCH (b:Node {{id:'{}'}}) SET b.canonical = b.id RETURN 1", esc(id)));
            }
        }
        // mark every member processed so we don't re-adjudicate unless a NEW member appears later
        let _ = q(&mut con, &format!("MATCH (n:Node) WHERE toLower(trim(n.name)) = '{}' SET n.alias_done = true", esc(name)));
    }
    Ok((names.len(), auto, conf, rej, edges))
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let gemma = std::env::var("ASH_NAZG_LLM").unwrap_or_else(|_| "http://127.0.0.1:8081/v1/chat/completions".into());
    let cap: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(200);
    let poll: u64 = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(0);

    let http = reqwest::blocking::Client::builder().timeout(std::time::Duration::from_secs(90)).build()?;
    if poll > 0 { eprintln!("RESOLVE daemon: cleaning entity identities every {poll}s (Ctrl-C to stop)"); }

    loop {
        match run_cycle(&falkor, &graph, &gemma, &http, cap) {
            Ok((cl, auto, conf, rej, edges)) =>
                println!("resolve: {cl} clusters | auto-merged {auto} | gemma SAME {conf} | gemma DIFFERENT {rej} | SAME_AS +{edges}"),
            Err(e) => eprintln!("resolve cycle error: {e} (retry next interval)"),
        }
        if poll == 0 { break; }
        std::thread::sleep(std::time::Duration::from_secs(poll));
    }
    Ok(())
}
