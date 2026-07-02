//! Historical backfill (PARALLEL): pull GDELT GKG slots across a date range at native 15-min
//! resolution, fetch article pages and run them through OUR /ingest (GLiNER), stamping each with its
//! REAL historical event_time. 15-min spacing matters: coarse buckets collapse many events to one
//! timestamp and destroy the temporal-precedence signal the causal layer needs.
//!
//! The producer (main thread) walks slots and fetches each small GKG file; a pool of worker threads
//! does the slow part concurrently — page fetch + /ingest POST. The hard throughput ceiling is GLiNER
//! at the server (one model); workers hide network latency and keep it saturated.
//!
//! Usage: cargo run --bin gdelt_backfill -- <start YYYYMMDD> <end YYYYMMDD> [step_min=15] [max_per_slot=25] [workers=8]
use std::io::Read;
use std::collections::HashSet;
use std::sync::{Arc, mpsc};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;
use chrono::{NaiveDate, Duration};
use scraper::{Html, Selector};

fn extract_text(html: &str) -> String {
    let doc = Html::parse_document(html);
    let mut parts: Vec<String> = Vec::new();
    if let Ok(sel) = Selector::parse("title") {
        if let Some(t) = doc.select(&sel).next() {
            let title = t.text().collect::<String>();
            let title = title.trim();
            if !title.is_empty() { parts.push(title.to_string()); }
        }
    }
    for q in [r#"meta[property="og:description"]"#, r#"meta[name="description"]"#] {
        if let Ok(sel) = Selector::parse(q) {
            if let Some(m) = doc.select(&sel).next() {
                if let Some(c) = m.value().attr("content") {
                    let c = c.trim();
                    if !c.is_empty() { parts.push(c.to_string()); break; }
                }
            }
        }
    }
    parts.join(". ")
}

fn fetch_slot(client: &reqwest::blocking::Client, ts: &str) -> Option<String> {
    let url = format!("http://data.gdeltproject.org/gdeltv2/{ts}.gkg.csv.zip");
    let resp = client.get(&url).send().ok()?;
    if !resp.status().is_success() { return None; }
    let body = resp.bytes().ok()?.to_vec();
    if body.len() < 100 || &body[0..2] != b"PK" { return None; }
    let mut zip = zip::ZipArchive::new(std::io::Cursor::new(body)).ok()?;
    let mut zf = zip.by_index(0).ok()?;
    let mut raw = Vec::new();
    zf.read_to_end(&mut raw).ok()?;
    Some(String::from_utf8_lossy(&raw).into_owned())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 3 {
        eprintln!("usage: gdelt_backfill <start YYYYMMDD> <end YYYYMMDD> [step_min=15] [max_per_slot=25] [workers=8]");
        std::process::exit(1);
    }
    let start = NaiveDate::parse_from_str(&args[1], "%Y%m%d")?;
    let end = NaiveDate::parse_from_str(&args[2], "%Y%m%d")?;
    let step_min: i64 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(15);
    let max_per_slot: usize = args.get(4).and_then(|s| s.parse().ok()).unwrap_or(25);
    let workers: usize = args.get(5).and_then(|s| s.parse().ok()).unwrap_or(8);
    let ingest = std::env::var("ASH_NAZG_INGEST").unwrap_or_else(|_| "http://127.0.0.1:8090/ingest".into());

    let bulk = reqwest::blocking::Client::builder().user_agent("ash-nazg/0.1").build()?;
    let web = reqwest::blocking::Client::builder()
        .user_agent("Mozilla/5.0 (compatible; ash-nazg/0.1)")
        .timeout(std::time::Duration::from_secs(8))
        .build()?;

    let ingested = Arc::new(AtomicUsize::new(0));
    let attempted = Arc::new(AtomicUsize::new(0));

    // worker pool: each owns a bounded receiver (sync_channel = natural backpressure on the producer)
    let mut txs = Vec::with_capacity(workers);
    let mut handles = Vec::with_capacity(workers);
    for _ in 0..workers {
        let (tx, rx) = mpsc::sync_channel::<(String, String)>(32);
        txs.push(tx);
        let web = web.clone();
        let ingest = ingest.clone();
        let (ing, att) = (ingested.clone(), attempted.clone());
        handles.push(thread::spawn(move || {
            while let Ok((url, date)) = rx.recv() {
                att.fetch_add(1, Ordering::Relaxed);
                let html = match web.get(&url).send().and_then(|r| r.text()) { Ok(h) => h, Err(_) => continue };
                let text = extract_text(&html);
                if text.len() < 15 { continue; }
                let body = serde_json::json!({ "text": text, "source": url, "event_time": date });
                if web.post(&ingest).json(&body).send().is_ok() { ing.fetch_add(1, Ordering::Relaxed); }
            }
        }));
    }

    let mut cursor = start.and_hms_opt(0, 0, 0).unwrap();
    let end_dt = end.and_hms_opt(23, 59, 59).unwrap();
    eprintln!("PARALLEL backfill {}..{} | step {step_min}m | <= {max_per_slot}/slot | {workers} workers", args[1], args[2]);

    let (mut slots, mut rr) = (0usize, 0usize);
    while cursor <= end_dt {
        let ts = cursor.format("%Y%m%d%H%M%S").to_string();
        if let Some(content) = fetch_slot(&bulk, &ts) {
            let mut seen = HashSet::new();
            let mut n = 0;
            for line in content.lines() {
                let f: Vec<&str> = line.split('\t').collect();
                if f.len() < 5 { continue; }
                let (date, url) = (f[1].to_string(), f[4].to_string());
                if !url.starts_with("http") { continue; }
                if seen.insert(url.clone()) {
                    let _ = txs[rr % workers].send((url, date)); // blocks if that worker is full -> backpressure
                    rr += 1; n += 1;
                    if n >= max_per_slot { break; }
                }
            }
            slots += 1;
            if slots % 50 == 0 {
                eprintln!("slot {ts} | dispatched {slots} slots | ingested {} / attempted {}",
                    ingested.load(Ordering::Relaxed), attempted.load(Ordering::Relaxed));
            }
        }
        cursor += Duration::minutes(step_min);
    }
    drop(txs); // close channels; workers drain remaining jobs then exit
    for h in handles { let _ = h.join(); }
    println!("backfill done: ingested {} of {} attempted across {slots} slots ({}..{})",
        ingested.load(Ordering::Relaxed), attempted.load(Ordering::Relaxed), args[1], args[2]);
    Ok(())
}
