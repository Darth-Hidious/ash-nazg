//! DEPRECATED (2026-06-22): superseded by `gdelt_gkg` (the bulk-feed puller). The DOC search API
//! this uses is rate-limited (~1 req / 5s) — wrong tool for a firehose. Kept only as a reference
//! for the future GLiNER-on-text "premium" lane (it runs OUR extraction via /ingest, unlike the
//! structured-first GKG puller). Do not use for volume ingestion.
//!
//! Minimal GDELT DOC 2.0 puller → POST article titles to /ingest with event valid-time.
//! Starts accumulating the TIMESTAMPED event stream that layers 2-5 (cleaning, causal
//! orientation, Hawkes propagation, causal centrality) all require — none of them can run
//! on a static snapshot. Titles are entity-dense and need zero scraping; full-text later.
//!
//! Usage: cargo run --bin gdelt_pull -- "<query>" [maxrecords] [timespan]
//!   e.g. cargo run --bin gdelt_pull -- "(semiconductor OR chip)" 75 1d
use serde::Deserialize;
use std::{thread, time::Duration};

#[derive(Deserialize)]
struct Article {
    #[serde(default)] url: String,
    #[serde(default)] title: String,
    #[serde(default)] seendate: String, // YYYYMMDDTHHMMSSZ — lexicographically time-sortable
    #[serde(default)] language: String,
    #[serde(default)] domain: String,
}
#[derive(Deserialize)]
struct DocResp { #[serde(default)] articles: Vec<Article> }

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    let query = args.get(1).cloned().unwrap_or_else(|| "(semiconductor OR chip OR \"supply chain\")".into());
    let maxrecords = args.get(2).cloned().unwrap_or_else(|| "75".into());
    let timespan = args.get(3).cloned().unwrap_or_else(|| "1d".into());
    let ingest = std::env::var("ASH_NAZG_INGEST").unwrap_or_else(|_| "http://127.0.0.1:8090/ingest".into());

    let url = format!(
        "https://api.gdeltproject.org/api/v2/doc/doc?query={}&mode=ArtList&format=json&maxrecords={}&timespan={}&sort=datedesc",
        urlencoding::encode(&query), maxrecords, timespan
    );
    eprintln!("GDELT GET {url}");
    let client = reqwest::blocking::Client::builder().user_agent("ash-nazg/0.1").build()?;

    // GDELT throttles to ~1 req / 5s and returns plain-text rate-limit notices, not JSON.
    let mut raw = String::new();
    for attempt in 1..=4u32 {
        let r = client.get(&url).send()?.text()?;
        if r.contains("Please limit requests") || r.trim().is_empty() {
            eprintln!("GDELT rate-limited (attempt {attempt}/4), waiting 6s…");
            thread::sleep(Duration::from_secs(6));
            continue;
        }
        raw = r;
        break;
    }
    if raw.is_empty() { eprintln!("GDELT still throttling after retries; try again shortly."); return Ok(()); }
    let resp: DocResp = match serde_json::from_str(&raw) {
        Ok(r) => r,
        Err(e) => { eprintln!("GDELT response not JSON ({e}); first 300 bytes:\n{}", &raw.chars().take(300).collect::<String>()); return Ok(()); }
    };
    eprintln!("GDELT returned {} articles", resp.articles.len());

    // English titles only for now (GLiNER multitask model is English).
    let mut ok = 0; let mut fail = 0;
    for (i, a) in resp.articles.iter().enumerate() {
        if a.title.trim().is_empty() { continue; }
        if !a.language.is_empty() && a.language.to_lowercase() != "english" { continue; }
        let body = serde_json::json!({ "text": a.title, "source": a.url, "event_time": a.seendate });
        match client.post(&ingest).json(&body).send() {
            Ok(r) => {
                ok += 1;
                if i < 8 {
                    let t: String = a.title.chars().take(70).collect();
                    println!("[{}] {} ({})", a.seendate, t, a.domain);
                    println!("    -> {}", r.text().unwrap_or_default());
                }
            }
            Err(e) => { fail += 1; eprintln!("POST failed for {}: {e}", a.url); }
        }
    }
    println!("done: {ok} ingested, {fail} failed");
    Ok(())
}
