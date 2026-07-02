//! Give every entity a position on the "meaning map": embed its name with the local Qwen model
//! (llama.cpp /v1/embeddings on :8082) and store it in FalkorDB's vector index. NON-DESTRUCTIVE —
//! nodes are NOT merged; "same/related" becomes nearest-neighbor in vector space (the vicinity idea).
//!
//! Incremental + self-healing: each cycle it grabs only the entities that still have NO vector,
//! embeds them, then sleeps. A brief FalkorDB or embed-server outage is logged and retried, never
//! fatal — so it can run forever and the map never goes stale as the firehose adds entities.
//! Usage: cargo run --bin embed_entities -- [batch_size] [poll_secs]   (poll_secs 0 = one-shot)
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

/// GRAPH.QUERY reply = [header, rows, stats]; rows = array of [id, name] cells.
fn parse_id_name(v: &redis::Value) -> Vec<(String, String)> {
    let mut out = Vec::new();
    if let redis::Value::Array(top) = v {
        if let Some(redis::Value::Array(rows)) = top.get(1) {
            for row in rows {
                if let redis::Value::Array(cells) = row {
                    if let (Some(id), Some(name)) = (cells.get(0).and_then(as_string), cells.get(1).and_then(as_string)) {
                        out.push((id, name));
                    }
                }
            }
        }
    }
    out
}

/// One pass: embed every entity that still lacks a name-vector. Returns how many were placed.
/// Errors bubble up so the daemon loop can log + retry instead of dying.
fn embed_cycle(
    con: &mut redis::Connection,
    http: &reqwest::blocking::Client,
    graph: &str,
    embed_url: &str,
    batch: usize,
) -> Result<usize, Box<dyn std::error::Error>> {
    let rows: redis::Value = redis::cmd("GRAPH.QUERY").arg(graph)
        .arg("MATCH (n:Node) WHERE n.name IS NOT NULL AND n.embedding IS NULL RETURN n.id, n.name")
        .query(con)?;
    let pairs = parse_id_name(&rows);
    if pairs.is_empty() { return Ok(0); }
    eprintln!("entities missing a name-vector: {}", pairs.len());

    let mut done = 0usize;
    for chunk in pairs.chunks(batch) {
        let inputs: Vec<&str> = chunk.iter().map(|(_, name)| name.as_str()).collect();
        let body = serde_json::json!({ "input": inputs, "model": "qwen3" });
        let resp: EmbResp = match http.post(embed_url).json(&body).send().and_then(|r| r.json()) {
            Ok(r) => r,
            Err(e) => { eprintln!("embed batch failed: {e} (skipping batch)"); continue; }
        };
        for ((id, _), ed) in chunk.iter().zip(resp.data.iter()) {
            let lit = ed.embedding.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",");
            let q = format!("MATCH (n:Node {{id:'{}'}}) SET n.embedding = vecf32([{}]) RETURN 1", esc(id), lit);
            let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.QUERY").arg(graph).arg(&q).query(con);
            done += 1;
        }
    }
    Ok(done)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let embed_url = std::env::var("ASH_NAZG_EMBED").unwrap_or_else(|_| "http://127.0.0.1:8082/v1/embeddings".into());
    let batch: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(32);
    let poll: u64 = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(0); // 0 = one-shot
    let dim: usize = std::env::var("ASH_NAZG_EMBED_DIM").ok().and_then(|s| s.parse().ok()).unwrap_or(2560);

    let http = reqwest::blocking::Client::builder().timeout(std::time::Duration::from_secs(120)).build()?;
    if poll > 0 { eprintln!("EMBED daemon: filling missing name-vectors every {poll}s (Ctrl-C to stop)"); }

    loop {
        match redis::Client::open(falkor.clone()).and_then(|c| c.get_connection()) {
            Ok(mut con) => {
                // ensure the vector index exists at the right size (idempotent — ignore "already indexed")
                let create_idx = format!("CREATE VECTOR INDEX FOR (n:Node) ON (n.embedding) OPTIONS {{dimension:{dim}, similarityFunction:'cosine'}}");
                let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.QUERY").arg(&graph).arg(&create_idx).query(&mut con);
                match embed_cycle(&mut con, &http, &graph, &embed_url, batch) {
                    Ok(0) => {}
                    Ok(n) => println!("embed cycle: placed {n} new entities on the map"),
                    Err(e) => eprintln!("embed cycle error: {e} (retry next interval)"),
                }
            }
            Err(e) => eprintln!("falkor connect failed: {e} (retry next interval)"),
        }
        if poll == 0 { break; }
        std::thread::sleep(std::time::Duration::from_secs(poll));
    }
    Ok(())
}
