//! γ (gamma) engine — v0 of THE MOAT: turn a shock at one entity into a forward-looking,
//! TRACEABLE ripple score across the graph. This is NOT PageRank/centrality: the ripple rides
//! the DIRECTIONAL edges (subj -> obj) weighted by extraction confidence, with per-hop decay β so
//! it is bounded/stable (Katz-style attenuation, branching ratio < 1 → converges, never blows up).
//! Principled target = Dynamic Hawkes (arXiv:2105.11152) modulated by JEPA latent state; this is the toy.
//!
//! v0 honesty:
//!  - edges are directional + confidence-weighted but NOT yet causally oriented (PCMCI/Hawkes next);
//!  - entities are collapsed by canonical (lowercased) NAME so id-duplicates ("company::tsmc" vs
//!    "organization::tsmc") don't fragment the ripple — NON-DESTRUCTIVE, computation-only. Real
//!    entity resolution (vicinity by embedding) is the later rigorous layer; same-name-different-
//!    person collisions are a known v0 limitation.
//!
//! Usage: cargo run --bin gamma -- "<seed entity name or id>" [shock=1.0] [hops=3] [beta=0.6] [topN=20]
use std::collections::{HashMap, HashSet};

// Standalone interactive ripple map (vis-network via CDN). /*DATA*/ is replaced with the graph JSON.
const GAMMA_HTML_TEMPLATE: &str = r#"<!doctype html><html><head><meta charset="utf-8"><title>Ash Nazg — Lead Signals</title>
<script>/*VISJS*/</script>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#0b0f17;color:#cbd5e1;font-family:system-ui,Segoe UI,Roboto,sans-serif}
#bar{padding:12px 18px;border-bottom:1px solid #1e293b}
#bar h1{margin:0;font-size:16px;font-weight:650;color:#e2e8f0}
#bar p{margin:3px 0 0;font-size:12.5px;opacity:.62}#bar b{color:#fca5a5}
#wrap{display:flex;height:calc(100vh - 60px)}
#side{width:400px;min-width:400px;overflow:auto;border-right:1px solid #1e293b}
#side h2{font-size:11px;letter-spacing:.08em;text-transform:uppercase;opacity:.5;margin:12px 16px 6px}
.lead{padding:10px 16px;border-bottom:1px solid #131a26;cursor:pointer}
.lead:hover{background:#0f1726}
.lead .t{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.lead .n{font-size:14px;color:#e2e8f0;font-weight:600}
.lead .g{font-size:12px;color:#38bdf8;font-variant-numeric:tabular-nums}
.lead .w{font-size:11.5px;opacity:.55;margin-top:3px;line-height:1.35}
#net{flex:1}
</style></head><body>
<div id="bar"><h1>Ash Nazg — Lead Signals</h1>
<p>Leads ranked by γ from the signal at <b id="seed"></b> · click a lead to trace <i>why</i> · node size = γ score, arrows = direction of influence</p></div>
<div id="wrap"><div id="side"><h2>Top leads from this signal</h2><div id="leads"></div></div><div id="net"></div></div>
<script>
const D = /*DATA*/;
const esc = s => String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
document.getElementById('seed').textContent = D.seed;
const nodes = new vis.DataSet(D.nodes.map(n=>({id:n.id,label:n.label,value:Math.max(n.gamma,0.01),
  title:'γ='+n.gamma.toFixed(4),
  color:n.seed?{background:'#ef4444',border:'#fca5a5'}:{background:'#2563eb',border:'#60a5fa'},
  font:{color:'#e2e8f0'}})));
const edges = new vis.DataSet(D.edges.map(e=>({from:e.from,to:e.to,arrows:'to',width:0.5+3*e.w,color:{color:'#334155',opacity:0.7}})));
const net = new vis.Network(document.getElementById('net'),{nodes,edges},{
  nodes:{shape:'dot',scaling:{min:6,max:48}},
  physics:{stabilization:true,barnesHut:{gravitationalConstant:-8000,springLength:120}},
  interaction:{hover:true}});
const box = document.getElementById('leads');
D.leads.forEach((l,i)=>{const d=document.createElement('div');d.className='lead';
  d.innerHTML='<div class="t"><span class="n">'+(i+1)+'. '+esc(l.label)+'</span><span class="g">γ='+l.gamma.toFixed(3)+'</span></div><div class="w">'+esc(l.why)+'</div>';
  d.onclick=()=>{try{net.selectNodes([l.id]);net.focus(l.id,{scale:1.3,animation:true});}catch(e){}};
  box.appendChild(d);});
</script></body></html>"#;

fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('\'', "\\'") }
fn canon(s: &str) -> String { s.trim().to_lowercase() }

fn as_string(v: &redis::Value) -> Option<String> {
    match v {
        redis::Value::BulkString(b) => Some(String::from_utf8_lossy(b).into_owned()),
        redis::Value::SimpleString(s) => Some(s.clone()),
        redis::Value::Array(a) => a.iter().find_map(as_string),
        _ => None,
    }
}
fn as_f64(v: &redis::Value) -> Option<f64> {
    match v {
        redis::Value::Double(d) => Some(*d),
        redis::Value::Int(i) => Some(*i as f64),
        redis::Value::BulkString(b) => String::from_utf8_lossy(b).parse().ok(),
        redis::Value::SimpleString(s) => s.parse().ok(),
        redis::Value::Array(a) => a.iter().find_map(as_f64),
        _ => None,
    }
}

/// Pull rows from a GRAPH.QUERY reply ([header, rows, stats]) as cell-arrays.
fn rows(v: &redis::Value) -> Vec<&Vec<redis::Value>> {
    let mut out = Vec::new();
    if let redis::Value::Array(top) = v {
        if let Some(redis::Value::Array(rs)) = top.get(1) {
            for r in rs { if let redis::Value::Array(cells) = r { out.push(cells); } }
        }
    }
    out
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let falkor = std::env::var("ASH_NAZG_FALKOR").unwrap_or_else(|_| "redis://127.0.0.1:6380".into());
    let graph = std::env::var("ASH_NAZG_GRAPH").unwrap_or_else(|_| "ashnazg".into());
    let a = std::env::args().collect::<Vec<_>>();
    let seed_arg = a.get(1).cloned().unwrap_or_default();
    if seed_arg.is_empty() { eprintln!("need a seed entity, e.g.  gamma \"nvidia\""); std::process::exit(1); }
    let shock: f64 = a.get(2).and_then(|s| s.parse().ok()).unwrap_or(1.0);
    let hops: usize = a.get(3).and_then(|s| s.parse().ok()).unwrap_or(3);
    let beta: f64 = a.get(4).and_then(|s| s.parse().ok()).unwrap_or(0.6);
    let topn: usize = a.get(5).and_then(|s| s.parse().ok()).unwrap_or(20);

    let cli = redis::Client::open(falkor)?;
    let mut con = cli.get_connection()?;
    // self-contained: don't depend on the DB's RESULTSET_SIZE (default 10k truncates our pulls)
    let _: redis::RedisResult<redis::Value> = redis::cmd("GRAPH.CONFIG").arg("SET").arg("RESULTSET_SIZE").arg("-1").query(&mut con);

    // resolve seed -> canonical name
    let q = format!("MATCH (n:Node) WHERE n.id='{0}' OR toLower(n.name)=toLower('{0}') RETURN n.canonical, n.name LIMIT 1", esc(&seed_arg));
    let r: redis::Value = redis::cmd("GRAPH.QUERY").arg(&graph).arg(&q).query(&mut con)?;
    let (seed, seed_display) = match rows(&r).first() {
        Some(c) => {
            let nm = c.get(1).and_then(as_string).unwrap_or_default();
            // identity = resolver-validated canonical id if present, else the canonical name (fallback)
            let key = c.get(0).and_then(as_string).filter(|s| !s.trim().is_empty()).unwrap_or_else(|| canon(&nm));
            (key, nm)
        }
        None => { eprintln!("seed '{seed_arg}' not found in graph"); std::process::exit(1); }
    };

    // directional edges, keyed by canonical name; parallel edges collapsed by MAX confidence
    let er: redis::Value = redis::cmd("GRAPH.QUERY").arg(&graph)
        .arg("MATCH (x:Node)-[r:REL]->(y:Node) WHERE x.name IS NOT NULL AND y.name IS NOT NULL RETURN x.canonical, x.name, y.canonical, y.name, r.confidence, r.precedence")
        .query(&mut con)?;
    let mut adj: HashMap<String, HashMap<String, f64>> = HashMap::new();
    let mut display: HashMap<String, String> = HashMap::new();
    display.insert(seed.clone(), seed_display.clone());
    // identity key = resolver-validated canonical id if present, else canonical name (fallback)
    let key_of = |canonical: Option<String>, nm: &str| -> String {
        canonical.filter(|s| !s.trim().is_empty()).unwrap_or_else(|| canon(nm))
    };
    let mut raw_edges = 0usize;
    for c in rows(&er) {
        if let (Some(xn), Some(yn)) = (c.get(1).and_then(as_string), c.get(3).and_then(as_string)) {
            let cx = key_of(c.get(0).and_then(as_string), &xn);
            let cy = key_of(c.get(2).and_then(as_string), &yn);
            display.entry(cx.clone()).or_insert(xn);
            display.entry(cy.clone()).or_insert(yn);
            if cx == cy { continue; } // self-loop after collapsing the same identity
            // causal influence = extraction confidence * temporal precedence (default 0.5 = undetermined,
            // so proven-causal edges outweigh unknown ones and anti-causal directions are damped)
            let conf = c.get(4).and_then(as_f64).unwrap_or(0.6).clamp(0.0, 1.0);
            let prec = c.get(5).and_then(as_f64).unwrap_or(0.5).clamp(0.0, 1.0);
            let w = (conf * prec).clamp(0.0, 1.0);
            let e = adj.entry(cx).or_default().entry(cy).or_insert(0.0);
            if w > *e { *e = w; }
            raw_edges += 1;
        }
    }
    eprintln!("seed: {seed_display}  | shock {shock} hops {hops} decay {beta}  | {} distinct entities, {} directed links",
        display.len(), adj.values().map(|m| m.len()).sum::<usize>());
    let _ = raw_edges;

    // bounded ripple: γ accumulates incoming contribution across hops; β<1 guarantees decay
    let mut current: HashMap<String, f64> = HashMap::new();
    current.insert(seed.clone(), shock);
    let mut gamma: HashMap<String, f64> = HashMap::new();
    let mut best_pred: HashMap<String, (String, f64)> = HashMap::new();
    for _ in 0..hops {
        let mut next: HashMap<String, f64> = HashMap::new();
        for (u, &gu) in &current {
            if let Some(nbrs) = adj.get(u) {
                for (v, w) in nbrs {
                    let c = beta * w * gu;
                    if c <= 1e-9 || *v == seed { continue; }
                    *next.entry(v.clone()).or_insert(0.0) += c;
                    *gamma.entry(v.clone()).or_insert(0.0) += c;
                    let e = best_pred.entry(v.clone()).or_insert((String::new(), 0.0));
                    if c > e.1 { *e = (u.clone(), c); }
                }
            }
        }
        current = next;
    }

    let mut scored: Vec<(String, f64)> = gamma.into_iter().collect();
    scored.sort_by(|x, y| y.1.partial_cmp(&x.1).unwrap_or(std::cmp::Ordering::Equal));

    let disp = |c: &str| display.get(c).cloned().unwrap_or_else(|| c.to_string());
    // strongest path back to the seed = the plain-language "why this lead"
    let why_of = |idc: &str| -> String {
        let mut chain = vec![idc.to_string()];
        let mut cur = idc.to_string();
        for _ in 0..hops + 2 {
            if cur == seed { break; }
            match best_pred.get(&cur) { Some((p, _)) if !p.is_empty() => { chain.push(p.clone()); cur = p.clone(); } _ => break }
        }
        chain.reverse();
        chain.iter().map(|x| display.get(x).cloned().unwrap_or_else(|| x.clone())).collect::<Vec<_>>().join(" -> ")
    };
    println!("\nγ ripple from \"{seed_display}\" — top {topn} downstream targets:\n");
    for (i, (id, g)) in scored.iter().take(topn).enumerate() {
        let mut chain = vec![id.clone()];
        let mut cur = id.clone();
        for _ in 0..hops + 2 {
            if cur == seed { break; }
            match best_pred.get(&cur) { Some((p, _)) if !p.is_empty() => { chain.push(p.clone()); cur = p.clone(); } _ => break }
        }
        chain.reverse();
        let path = chain.iter().map(|x| disp(x)).collect::<Vec<_>>().join(" → ");
        println!("{:>2}. γ={:.4}  {}", i + 1, g, disp(id));
        println!("      why: {path}");
    }

    // optional: write a self-contained, OFFLINE interactive ripple map for the pitch demo
    if let Ok(path) = std::env::var("GAMMA_HTML") {
        let topk = topn.max(40);
        let mut keep: HashSet<String> = scored.iter().take(topk).map(|(k, _)| k.clone()).collect();
        keep.insert(seed.clone());
        let gmap: HashMap<&String, f64> = scored.iter().map(|(k, v)| (k, *v)).collect();
        let nodes: Vec<_> = keep.iter().map(|c| serde_json::json!({
            "id": c,
            "label": display.get(c).cloned().unwrap_or_else(|| c.clone()),
            "gamma": if *c == seed { 1.0 } else { *gmap.get(c).unwrap_or(&0.0) },
            "seed": *c == seed,
        })).collect();
        let mut edges = Vec::new();
        for u in &keep {
            if let Some(nbrs) = adj.get(u) {
                for (v, w) in nbrs { if keep.contains(v) { edges.push(serde_json::json!({"from": u, "to": v, "w": w})); } }
            }
        }
        let leads: Vec<_> = scored.iter().take(15).map(|(id, g)| serde_json::json!({
            "id": id, "label": disp(id), "gamma": g, "why": why_of(id),
        })).collect();
        let (nn, ne, nl) = (nodes.len(), edges.len(), leads.len());
        let data = serde_json::json!({ "nodes": nodes, "edges": edges, "leads": leads, "seed": seed_display });
        let visjs = std::fs::read_to_string("assets/vis-network.min.js")
            .unwrap_or_else(|_| { eprintln!("warn: assets/vis-network.min.js missing — run from project root; map will be blank"); String::new() });
        // replace DATA first (in the template only), THEN inject the JS, so library bytes are never scanned
        let html = GAMMA_HTML_TEMPLATE.replace("/*DATA*/", &data.to_string()).replace("/*VISJS*/", &visjs);
        std::fs::write(&path, &html)?;
        eprintln!("wrote MVP demo -> {path}  ({nn} nodes, {ne} edges, {nl} leads, offline)");
    }
    Ok(())
}
