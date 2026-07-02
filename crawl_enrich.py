#!/usr/bin/env python3
"""
FLUID, TRIAGED OSINT enrichment crawler — grows the fabric WITHOUT blindly populating it.
Design (RAM-aware): TRIAGE picks what's worth enriching (focus-relevance / value / fabric-sparsity; LLM-assisted
when Gemma is up) -> STAGGERED bounded batches, rate-limited, per-run budget, resumable -> for each firm gather
lightweight web-OSINT (Wikidata+DDG) [SpiderFoot optional deep module] -> structure (Gemma if up) -> embed
(on-prem Qwen) -> connect into the latent fabric -> PERSIST with full PROVENANCE (sources, method, timestamp).
No pickle (JSON + plain float npz). Usage:
  python3 crawl_enrich.py [N=6] [--focus <id|cluster:N>] [--spiderfoot] [--daemon]
"""
import sys, os, json, time, re, subprocess, requests
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(ROOT, "panta-exposure/public/graph.json")
ENRICH = os.path.join(ROOT, "panta-exposure/public/enrichment.json")
MATF = os.path.join(ROOT, "panta-exposure/public/firm_mat.npz")     # plain float array (no pickle)
IDSF = os.path.join(ROOT, "panta-exposure/public/firm_ids.json")    # ids as JSON (no pickle)
SF = os.path.join(ROOT, "..", "spiderfoot", "sf.py")
QWEN = "http://127.0.0.1:8082/v1/embeddings"; GEMMA = "http://127.0.0.1:8081/v1/chat/completions"
HDRS = {"user-agent": "ash-nazg-enrich/1.0"}
MAX_PER_RUN = 40   # hard budget — never run away

N = next((int(a) for a in sys.argv[1:] if a.isdigit()), 6)
DAEMON = "--daemon" in sys.argv; USE_SF = "--spiderfoot" in sys.argv
FOCUS = sys.argv[sys.argv.index("--focus") + 1] if "--focus" in sys.argv else None
def now(): return time.strftime("%Y-%m-%dT%H:%M:%S")
def embed(texts): return [e["embedding"] for e in requests.post(QWEN, json={"input": texts, "model": "qwen3"}, timeout=120).json()["data"]]
def gemma_up():
    try: return requests.get("http://127.0.0.1:8081/v1/models", timeout=3).status_code == 200
    except Exception: return False

graph = json.load(open(G)); nodes = graph["nodes"]; meta = {n["id"]: n for n in nodes}

# latent-neighbour vector cache (plain float npz + JSON ids — no pickle)
if os.path.exists(MATF) and os.path.exists(IDSF):
    MAT = np.load(MATF, allow_pickle=False)["mat"]; ids = json.load(open(IDSF))
else:
    print("building firm-vector cache (one-time, staggered)...", flush=True)
    ids, vecs = [], []
    for i in range(0, len(nodes), 64):
        b = nodes[i:i+64]; vecs += embed([f"{n['label']}. {n['sector']}. German company." for n in b]); ids += [n["id"] for n in b]
        if i % 640 == 0: print(f"  {i+len(b)}/{len(nodes)}", flush=True)
    MAT = np.array(vecs, dtype=np.float32); MAT /= (np.linalg.norm(MAT, axis=1, keepdims=True) + 1e-9)
    np.savez(MATF, mat=MAT); json.dump(ids, open(IDSF, "w"))
    print("cached (no pickle)", flush=True)
pos = {x: i for i, x in enumerate(ids)}
enrich = json.load(open(ENRICH)) if os.path.exists(ENRICH) else {}

def triage(focus, limit):
    """Pick WHAT to enrich — not everything. focus-relevance > fabric-sparsity > value; bounded."""
    todo = [n for n in nodes if n["id"] not in enrich]
    if focus and focus.startswith("cluster:"):
        c = int(focus.split(":")[1]); todo = [n for n in todo if n.get("community") == c]
    elif focus and focus in pos:
        # latent-near the focus firm (enrich its neighbourhood first)
        sims = MAT @ MAT[pos[focus]]
        rank = {ids[j]: float(sims[j]) for j in np.argsort(-sims)}
        todo.sort(key=lambda n: -rank.get(n["id"], 0))
        return [n["id"] for n in todo[:limit]]
    # default: value (hubs) + sparsity, bounded — a triaged slice, not the whole graph
    todo.sort(key=lambda n: -n["deg"])
    cand = [n["id"] for n in todo[:limit * 4]]
    # optional LLM triage: let the model pick the worthwhile targets from the shortlist
    if gemma_up() and len(cand) > limit:
        try:
            names = [meta[c]["label"] for c in cand]
            r = requests.post(GEMMA, json={"messages": [{"role": "user", "content":
                f"From this list of German firms, return a JSON array of the {limit} indices (0-based) most "
                f"worth enriching for an economic intelligence graph (real operating businesses, not empty shells). "
                f"List: {list(enumerate(names))}"}], "temperature": 0.1, "max_tokens": 200}, timeout=30)
            txt = r.json()["choices"][0]["message"].get("content", "")
            idxs = json.loads(re.search(r"\[[\d,\s]*\]", txt).group(0))
            return [cand[i] for i in idxs if i < len(cand)][:limit]
        except Exception: pass
    return cand[:limit]

def web(name):
    srcs = []
    try:
        j = requests.get("https://www.wikidata.org/w/api.php", params={"action": "wbsearchentities",
            "search": name, "language": "de", "format": "json", "limit": 1}, headers=HDRS, timeout=8).json()
        h = (j.get("search") or [{}])[0]
        if h.get("description"):
            srcs.append({"domain": "wikidata.org", "method": "web-search", "retrieved_at": now()})
            return (f"{h.get('label','')} — {h['description']}").strip(" —"), srcs
    except Exception: pass
    try:
        html = requests.get("https://html.duckduckgo.com/html/", params={"q": name + " Unternehmen"}, headers=HDRS, timeout=9).text
        m = re.search(r'result__snippet[^>]*>([\s\S]*?)</a>', html)
        if m:
            t = re.sub(r"&[a-z]+;", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip()
            if len(t) > 20:
                srcs.append({"domain": "duckduckgo.com", "method": "web-search", "retrieved_at": now()})
                return t[:300], srcs
    except Exception: pass
    return None, srcs

def spiderfoot(name, srcs):
    if not (USE_SF and os.path.exists(SF)): return None
    try:
        out = subprocess.run(["python3", SF, "-s", name, "-m", "sfp_company,sfp_names", "-q", "-o", "json"],
                             capture_output=True, text=True, timeout=90, cwd=os.path.dirname(SF))
        if out.stdout.strip():
            srcs.append({"domain": "spiderfoot", "method": "osint-deep", "retrieved_at": now()})
            return out.stdout[:500]
    except Exception: pass
    return None

def structure(name, raw):
    if not gemma_up(): return {"what_they_do": raw}
    try:
        r = requests.post(GEMMA, json={"messages": [{"role": "user", "content":
            f"From this text about German company '{name}', output ONE JSON object: what_they_do, products(array), "
            f"customers(array). Terse. Text: {raw}"}], "temperature": 0.2, "max_tokens": 400}, timeout=40)
        c = r.json()["choices"][0]["message"]; txt = (c.get("content") or c.get("reasoning_content") or "")
        return json.loads(re.search(r"\{[\s\S]*\}", txt).group(0))
    except Exception: return {"what_they_do": raw}

def enrich_one(fid):
    nm = meta[fid]["label"]; raw, srcs = web(nm); sf = spiderfoot(nm, srcs)
    desc = (raw or f"{nm}. {meta[fid]['sector']}.") + (f" [SpiderFoot] {sf}" if sf else "")
    s = structure(nm, desc)
    qv = np.array(embed([s.get("what_they_do") or desc])[0], dtype=np.float32); qv /= (np.linalg.norm(qv) + 1e-9)
    sims = MAT @ qv; nbrs = []
    for j in np.argsort(-sims):
        if ids[j] == fid: continue
        nbrs.append({"id": ids[j], "label": meta.get(ids[j], {}).get("label", ids[j]), "score": round(float(sims[j]), 2)})
        if len(nbrs) >= 6: break
    enrich[fid] = {"id": fid, "label": nm, "description": s.get("what_they_do") or raw,
                   "products": s.get("products", []), "customers": s.get("customers", []),
                   "sources": srcs, "retrieved_at": now(), "neighbors": nbrs}   # PROVENANCE on every record
    return nbrs, srcs

queue = triage(FOCUS, min(N if not DAEMON else MAX_PER_RUN, MAX_PER_RUN))
print(f"triaged {len(queue)} firms to enrich (focus={FOCUS or 'value+sparsity'}); staggered, budget {MAX_PER_RUN}", flush=True)
done = 0
for fid in queue:
    if done >= MAX_PER_RUN: break
    nb, srcs = enrich_one(fid); done += 1
    print(f"[{done}] {meta[fid]['label'][:34]:<36} -> {len(nb)} links · src={[s['domain'] for s in srcs]}", flush=True)
    json.dump(enrich, open(ENRICH, "w"), ensure_ascii=False)   # persist incrementally (resumable)
    time.sleep(1.5)   # stagger
print(f"DONE: enriched {done}; total persisted {len(enrich)} -> enrichment.json")
