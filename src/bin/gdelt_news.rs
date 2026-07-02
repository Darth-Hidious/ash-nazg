//! News-text puller: GDELT bulk feed → article LINKS → fetch each page → OUR model (GLiNER via
//! the server's /ingest). Replaces trusting GDELT's own (junky) entity lists with our own clean
//! extraction. GDELT is used ONLY for the free/unlimited link list; the article text + the names
//! pulled out of it are ours. Slower than reading GDELT's pre-made lists, but far cleaner.
//!
//! Needs the ash-nazg server running (it loads GLiNER and serves /ingest).
//! Usage: cargo run --bin gdelt_news -- [max_articles] [fetch_timeout_secs]
use std::io::Read;
use std::collections::HashSet;
use chrono::{NaiveDateTime, Duration};
use scraper::{Html, Selector};

/// Most recent fully-published GKG slot (walk back past slots still uploading). Returns (ts, csv).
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
        if ok && body.len() > 100 && &body[0..2] == b"PK" {
            if let Ok(mut zip) = zip::ZipArchive::new(std::io::Cursor::new(body)) {
                if let Ok(mut zf) = zip.by_index(0) {
                    let mut raw = Vec::new();
                    if zf.read_to_end(&mut raw).is_ok() {
                        return Ok((ts, String::from_utf8_lossy(&raw).into_owned()));
                    }
                }
            }
        }
    }
    Err("no published GKG slot found in the last ~2 hours".into())
}

/// Clean text snippet (headline + summary) from raw HTML — robust, paywall-tolerant.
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

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    let max_articles: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(40);
    let timeout_s: u64 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(8);
    let ingest = std::env::var("ASH_NAZG_INGEST").unwrap_or_else(|_| "http://127.0.0.1:8090/ingest".into());

    let poll_secs: u64 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(0); // 0 = one-shot, >0 = daemon

    let bulk = reqwest::blocking::Client::builder().user_agent("ash-nazg/0.1").build()?;
    let web = reqwest::blocking::Client::builder()
        .user_agent("Mozilla/5.0 (compatible; ash-nazg/0.1)")
        .timeout(std::time::Duration::from_secs(timeout_s))
        .build()?;
    if poll_secs > 0 { eprintln!("NEWS daemon: pulling fresh articles every {poll_secs}s (Ctrl-C to stop)"); }

    let mut last_ts = String::new();
    loop {
        match fetch_latest_slot(&bulk) {
            Ok((ts, content)) if ts != last_ts => {
                let mut seen = HashSet::new();
                let mut links: Vec<(String, String)> = Vec::new();
                for line in content.lines() {
                    let f: Vec<&str> = line.split('\t').collect();
                    if f.len() < 5 { continue; }
                    let (date, url) = (f[1].to_string(), f[4].to_string());
                    if !url.starts_with("http") { continue; }
                    if seen.insert(url.clone()) { links.push((url, date)); }
                    if links.len() >= max_articles { break; }
                }
                eprintln!("slot {ts}: fetching {} unique article links…", links.len());
                let (mut fetched, mut ingested, mut failed) = (0, 0, 0);
                for (url, date) in &links {
                    let html = match web.get(url).send().and_then(|r| r.text()) { Ok(h) => h, Err(_) => { failed += 1; continue; } };
                    fetched += 1;
                    let text = extract_text(&html);
                    if text.len() < 15 { failed += 1; continue; }
                    let body = serde_json::json!({ "text": text, "source": url, "event_time": date });
                    match web.post(&ingest).json(&body).send() { Ok(_) => ingested += 1, Err(_) => failed += 1 }
                }
                println!("slot {ts}: fetched {fetched}, ingested {ingested}, failed {failed}");
                last_ts = ts;
            }
            Ok((ts, _)) => eprintln!("slot {ts} already processed — skipping"),
            Err(e) => eprintln!("fetch failed: {e} (retry next cycle)"),
        }
        if poll_secs == 0 { break; }
        std::thread::sleep(std::time::Duration::from_secs(poll_secs));
    }
    Ok(())
}
