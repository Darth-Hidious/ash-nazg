//! Duck-test verifier (Step 1 of the action+audit layer): does each entity FIT ITS CROWD?
//! For every entity, look at its nearest neighbors on the meaning-map; if its declared `kind`
//! disagrees with the kinds of the company it keeps, FLAG it (likely misclassification — e.g.
//! "los angeles" tagged person but its neighbors are all locations). Stamps an audit verdict
//! (verify_status / verify_reason / verified_at) on EVERY node = the audit record, with teeth.
//! Cheap: pure vector math (FalkorDB KNN), no LLM. LLM/human reserved for the flagged outliers.
//! Usage: cargo run --bin verify_entities -- [k_neighbors] [min_own_fraction]
use std::collections::HashMap;

fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('\'', "\\'") }
fn as_string(v: &redis::Value) -> Option<String> {
    match v {
        redis::Value::BulkString(b) => Some(String::from_utf8_lossy(b).into_owned()),
        redis::Value::SimpleString(s) => Some(s.clone()),
        redis::Value::Array(a) => a.iter().find_map(as_string),
        _ => None,
    }
}
/// first row's cells from a GRAPH.QUERY reply
fn first_row(v: &redis::Value) -> Option<Vec<String>> {
    if let redis::Value::Array(top) = v {
        if let Some(redis::Value::Array(rs)) = top.get(1) {
            if let Some(redis::Value::Array(cells)) = rs.get(0) {
                return Some(cells.iter().map(|c| as_string(c).unwrap_or_default()).collect());
            }
        }
    }
    None
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let k: usize = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(8);
    let min_frac: f64 = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(0.34);

    let cli = redis::Client::open(falkor)?;
    let mut con = cli.get_connection()?;

    // every entity with a position on the meaning-map
    let rows: redis::Value = redis::cmd("GRAPH.QUERY").arg(&graph)
        .arg("MATCH (n:Node) WHERE n.embedding IS NOT NULL AND n.name IS NOT NULL RETURN n.id")
        .query(&mut con)?;
    let mut ids: Vec<String> = Vec::new();
    if let redis::Value::Array(top) = &rows {
        if let Some(redis::Value::Array(rs)) = top.get(1) {
            for row in rs {
                if let redis::Value::Array(c) = row {
                    if let Some(id) = c.get(0).and_then(as_string) { ids.push(id); }
                }
            }
        }
    }
    eprintln!("entities to verify: {}", ids.len());

    let (mut verified, mut flagged, mut done) = (0usize, 0usize, 0usize);
    let mut samples: Vec<String> = Vec::new();
    for id in &ids {
        // own kind + neighbor kinds (joined to a string via reduce → dodges list-parsing)
        let q = format!("MATCH (q:Node {{id:'{}'}}) CALL db.idx.vector.queryNodes('Node','embedding',{},q.embedding) YIELD node WHERE node.id <> q.id WITH q, collect(node.kind) AS ks RETURN q.kind, reduce(s='', x IN ks | s + x + ',')", esc(id), k + 1);
        let r: redis::Value = match redis::cmd("GRAPH.QUERY").arg(&graph).arg(&q).query(&mut con) { Ok(x) => x, Err(_) => continue };
        let cells = match first_row(&r) { Some(c) if c.len() >= 2 => c, _ => continue };
        let own = cells[0].clone();
        if own.is_empty() { continue; }
        let kinds: Vec<&str> = cells[1].split(',').map(|s| s.trim()).filter(|s| !s.is_empty()).collect();
        if kinds.is_empty() { continue; }
        let mut counts: HashMap<&str, usize> = HashMap::new();
        for kk in &kinds { *counts.entry(*kk).or_insert(0) += 1; }
        let frac = *counts.get(own.as_str()).unwrap_or(&0) as f64 / kinds.len() as f64;

        let setq = if frac >= min_frac {
            verified += 1;
            format!("MATCH (n:Node {{id:'{}'}}) SET n.verify_status='verified', n.verified_at=timestamp() RETURN 1", esc(id))
        } else {
            let majority = counts.iter().max_by_key(|(_, c)| **c).map(|(k, _)| *k).unwrap_or("?");
            let reason = format!("kind '{}' but crowd is mostly '{}' ({:.0}% match)", own, majority, frac * 100.0);
            flagged += 1;
            if samples.len() < 18 { samples.push(format!("{} → {}", id, reason)); }
            format!("MATCH (n:Node {{id:'{}'}}) SET n.verify_status='flagged', n.verify_reason='{}', n.verified_at=timestamp() RETURN 1", esc(id), esc(&reason))
        };
        let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.QUERY").arg(&graph).arg(&setq).query(&mut con);
        done += 1;
        if done % 1000 == 0 { eprintln!("verified {done}/{}", ids.len()); }
    }
    println!("done: {verified} verified, {flagged} flagged (of {done})");
    println!("--- sample of what the duck test flagged ---");
    for s in &samples { println!("  {s}"); }
    Ok(())
}
