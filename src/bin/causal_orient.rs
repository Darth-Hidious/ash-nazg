//! Causal orientation (v1, temporal precedence) — the "build the causalities" step. Using the
//! historical event_time on REL edges, it measures whether entity A's activity LEADS entity B's
//! within a window: the necessary evidence for orienting an edge causally (A precedes B) rather than
//! treating co-occurrence as symmetric. It stamps r.precedence in [0,1] on each REL edge so gamma can
//! weight causal influence = confidence * precedence.
//!
//! This is NOT full PCMCI/Hawkes — it's an honest first precedence estimator. It needs temporal
//! depth to mean anything (precedence defaults to 0.5 = undetermined when there's no lead/lag
//! evidence), so it sharpens as the historical backfill deepens. Re-run after the backfill fills.
//! Usage: cargo run --bin causal_orient -- [window_days=3] [max_pairs=20000]
use std::collections::{HashMap, HashSet};
use chrono::NaiveDateTime;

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
    let mut o = Vec::new();
    if let redis::Value::Array(t) = v {
        if let Some(redis::Value::Array(rs)) = t.get(1) {
            for r in rs { if let redis::Value::Array(c) = r { o.push(c); } }
        }
    }
    o
}
fn epoch(t: &str) -> Option<i64> {
    NaiveDateTime::parse_from_str(t.trim(), "%Y%m%d%H%M%S").ok().map(|d| d.and_utc().timestamp())
}
fn key(canonical: Option<String>, id: &str) -> String {
    canonical.filter(|s| !s.trim().is_empty()).unwrap_or_else(|| id.to_string())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let window_days: i64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).unwrap_or(3);
    let max_pairs: usize = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(20000);
    let w = window_days * 86400;

    let cli = redis::Client::open(falkor)?;
    let mut con = cli.get_connection()?;
    let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.CONFIG").arg("SET").arg("RESULTSET_SIZE").arg("-1").query(&mut con);

    // all timestamped REL edges, with canonical-or-id identity keys + the underlying id pair to write back
    let er: redis::Value = redis::cmd("GRAPH.QUERY").arg(&graph)
        .arg("MATCH (a:Node)-[r:REL]->(b:Node) WHERE r.event_time IS NOT NULL RETURN a.canonical, a.id, b.canonical, b.id, r.event_time")
        .query(&mut con)?;

    let mut ent_times: HashMap<String, Vec<i64>> = HashMap::new();
    let mut pair_ids: HashMap<(String, String), Vec<(String, String)>> = HashMap::new();
    let mut seen_idpair: HashSet<(String, String)> = HashSet::new();
    for c in rows(&er) {
        let aid = match c.get(1).and_then(as_string) { Some(x) => x, None => continue };
        let bid = match c.get(3).and_then(as_string) { Some(x) => x, None => continue };
        let t = match c.get(4).and_then(as_string).as_deref().and_then(epoch) { Some(x) => x, None => continue };
        let ka = key(c.get(0).and_then(as_string), &aid);
        let kb = key(c.get(2).and_then(as_string), &bid);
        ent_times.entry(ka.clone()).or_default().push(t);
        ent_times.entry(kb.clone()).or_default().push(t);
        if ka == kb { continue; }
        if seen_idpair.insert((aid.clone(), bid.clone())) {
            pair_ids.entry((ka, kb)).or_default().push((aid, bid));
        }
    }
    for v in ent_times.values_mut() { v.sort_unstable(); v.dedup(); }
    eprintln!("entities {} | directed key-pairs {}", ent_times.len(), pair_ids.len());

    // lead(A,B) = # of A-timestamps that are followed by a B-timestamp within (ta, ta+W]
    let lead = |a: &Vec<i64>, b: &Vec<i64>| -> usize {
        let mut n = 0;
        for &ta in a {
            let i = b.partition_point(|&x| x <= ta); // first b strictly after ta
            if i < b.len() && b[i] <= ta + w { n += 1; }
        }
        n
    };

    let (mut processed, mut updated, mut decisive) = (0usize, 0usize, 0usize);
    for ((ka, kb), ids) in pair_ids.iter() {
        if processed >= max_pairs { break; }
        processed += 1;
        let (a, b) = match (ent_times.get(ka), ent_times.get(kb)) { (Some(a), Some(b)) => (a, b), _ => continue };
        let (lab, lba) = (lead(a, b), lead(b, a));
        let denom = lab + lba;
        let prec = if denom == 0 { 0.5 } else { lab as f64 / denom as f64 };
        if denom > 0 { decisive += 1; }
        for (aid, bid) in ids {
            let setq = format!(
                "MATCH (a:Node {{id:'{}'}})-[r:REL]->(b:Node {{id:'{}'}}) SET r.precedence = {:.4} RETURN 1",
                esc(aid), esc(bid), prec);
            if redis::cmd("GRAPH.QUERY").arg(&graph).arg(&setq).query::<redis::Value>(&mut con).is_ok() { updated += 1; }
        }
    }
    println!("causal_orient: {processed} key-pairs scored ({decisive} with real lead/lag evidence), precedence stamped on {updated} edges (window {window_days}d)");
    Ok(())
}
