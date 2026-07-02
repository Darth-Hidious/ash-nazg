//! GDELT GKG bulk PULLER → FalkorDB. The canonical news firehose (replaces the rate-limited
//! DOC search-API puller `gdelt_pull`). STRUCTURED-FIRST: use GDELT's own org/person extraction,
//! NOT GLiNER (GLiNER is reserved for a later filtered premium lane). Star schema:
//! (entity)-[:MENTIONED_IN]->(:Document{event_time,tone,url,domain}); co-mention = 2-hop, no O(n^2).
//!
//! Bulk files at data.gdeltproject.org are NOT rate-limited (only the search API is).
//! Usage: cargo run --bin gdelt_gkg -- [max_rows(0=all)] [max_entities_per_doc] [poll_secs(0=one-shot)]
//!   one-shot, whole latest slot:    gdelt_gkg 0 15 0
//!   continuous daemon every 15 min: gdelt_gkg 0 15 900
use std::io::Read;
use std::thread;
use std::time::Duration as StdDuration;
use chrono::{NaiveDateTime, Duration};

fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('\'', "\\'") }

/// Resolve + download the most recent FULLY-published GKG slot, walking back past slots that the
/// manifest advertises but are still uploading (404). Returns (slot_timestamp, csv_content).
fn fetch_latest_slot(client: &reqwest::blocking::Client) -> Result<(String, String), Box<dyn std::error::Error>> {
    let last = client.get("http://data.gdeltproject.org/gdeltv2/lastupdate.txt").send()?.text()?;
    let gkg_url = last.lines()
        .filter_map(|l| l.split_whitespace().last())
        .find(|u| u.ends_with(".gkg.csv.zip"))
        .ok_or("no .gkg.csv.zip in lastupdate.txt")?
        .to_string();
    let fname = gkg_url.rsplit('/').next().unwrap_or("");
    let base = NaiveDateTime::parse_from_str(&fname[..14.min(fname.len())], "%Y%m%d%H%M%S")?;
    for step in 0..8i64 {
        let ts = (base - Duration::minutes(15 * step)).format("%Y%m%d%H%M%S").to_string();
        let url = format!("http://data.gdeltproject.org/gdeltv2/{ts}.gkg.csv.zip");
        let resp = client.get(&url).send()?;
        let ok = resp.status().is_success();
        let body = resp.bytes()?.to_vec();
        let n = body.len();
        if ok && n > 100 && &body[0..2] == b"PK" {
            if let Ok(mut zip) = zip::ZipArchive::new(std::io::Cursor::new(body)) {
                if let Ok(mut zf) = zip.by_index(0) {
                    let mut raw = Vec::new();
                    if zf.read_to_end(&mut raw).is_ok() {
                        return Ok((ts, String::from_utf8_lossy(&raw).into_owned()));
                    }
                }
            }
        }
        eprintln!("slot {ts} not published yet (ok={ok}, {n} bytes) — stepping back 15 min…");
    }
    Err("no published GKG slot found in the last ~2 hours".into())
}

/// Parse one GKG slice into FalkorDB. GKG 2.1 cols (0-idx): 1=DATE 3=domain 4=URL 11=Persons 13=Orgs 15=Tone.
fn ingest_slot(con: &mut redis::Connection, graph: &str, content: &str, max_rows: usize, max_ents: usize) -> (usize, usize, usize) {
    let take_n = if max_rows == 0 { usize::MAX } else { max_rows };
    let q = |con: &mut redis::Connection, cy: &str| -> bool {
        matches!(redis::cmd("GRAPH.QUERY").arg(graph).arg(cy).query::<redis::Value>(con), Ok(redis::Value::Array(_)))
    };
    let (mut docs, mut ents, mut edges) = (0usize, 0usize, 0usize);
    for line in content.lines().take(take_n) {
        let f: Vec<&str> = line.split('\t').collect();
        if f.len() < 16 { continue; }
        let (date, domain, url, persons, orgs) = (f[1], f[3], f[4], f[11], f[13]);
        let tone: f64 = f[15].split(',').next().and_then(|t| t.parse().ok()).unwrap_or(0.0);
        if url.is_empty() { continue; }
        let dq = format!("MERGE (d:Document {{id:'{}'}}) ON CREATE SET d.created_at=timestamp() SET d.kind='document',d.url='{}',d.domain='{}',d.event_time='{}',d.tone={},d.source='gdelt-gkg',d.activity='gkg-parse' RETURN 1",
            esc(url), esc(url), esc(domain), esc(date), tone);
        q(con, &dq); docs += 1;
        let mut entity_list: Vec<(&str, &str)> = Vec::new();
        for o in orgs.split(';').map(str::trim).filter(|s| !s.is_empty()) { entity_list.push(("organization", o)); }
        for p in persons.split(';').map(str::trim).filter(|s| !s.is_empty()) { entity_list.push(("person", p)); }
        for (kind, name) in entity_list.into_iter().take(max_ents) {
            let id = format!("{}::{}", kind, name.to_lowercase());
            let nq = format!("MERGE (n:Node {{id:'{}'}}) ON CREATE SET n.created_at=timestamp() SET n.kind='{}',n.name='{}',n.source='gdelt-gkg',n.event_time='{}',n.updated_at=timestamp() RETURN 1",
                esc(&id), kind, esc(name), esc(date));
            q(con, &nq); ents += 1;
            let eq = format!("MATCH (n:Node {{id:'{}'}}),(d:Document {{id:'{}'}}) MERGE (n)-[r:MENTIONED_IN]->(d) ON CREATE SET r.event_time='{}',r.source='gdelt-gkg' RETURN 1",
                esc(&id), esc(url), esc(date));
            if q(con, &eq) { edges += 1; }
        }
    }
    (docs, ents, edges)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    let max_rows: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(0);   // 0 = whole slot
    let max_ents: usize = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(15);
    let poll_secs: u64  = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(0);   // 0 = one-shot
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());

    let client = reqwest::blocking::Client::builder().user_agent("ash-nazg/0.1").build()?;
    let cli = redis::Client::open(falkor)?;
    let mut con = cli.get_connection()?;
    if poll_secs > 0 { eprintln!("PULLER daemon mode: polling newest GKG slot every {poll_secs}s (Ctrl-C to stop)"); }

    let mut last_ts = String::new();
    loop {
        match fetch_latest_slot(&client) {
            Ok((ts, content)) => {
                if ts == last_ts {
                    eprintln!("slot {ts} already ingested — skipping");
                } else {
                    let rows = content.lines().count();
                    let cap = if max_rows == 0 { "all".to_string() } else { max_rows.to_string() };
                    eprintln!("slot {ts}: {rows} rows; ingesting {cap} (cap {max_ents} entities/doc)");
                    let (d, e, g) = ingest_slot(&mut con, &graph, &content, max_rows, max_ents);
                    last_ts = ts.clone();
                    println!("ingested slot {ts}: {d} documents, {e} entity-mentions, {g} MENTIONED_IN edges");
                }
            }
            Err(e) => eprintln!("fetch failed: {e} (will retry next cycle)"),
        }
        if poll_secs == 0 { break; }
        eprintln!("sleeping {poll_secs}s until next poll…");
        thread::sleep(StdDuration::from_secs(poll_secs));
    }
    Ok(())
}
