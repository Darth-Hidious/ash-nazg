# Overnight Build Plan — what gets built, how it's tested, how to monitor

Driven by cron `1036fc22` (fires ~every 30 min at :13/:43 while the Claude Code session is open).
Live progress is appended to `docs/OVERNIGHT_PROGRESS.md`. This file = the fixed plan to check against.

## The three phases (in order)

### Phase A — Structural provenance  [STARTED, compiles]
- **Build:** `src/main.rs` `/ingest` writes a first-class `(:Source {url,domain,agent})` node and links
  every extracted entity via `(n)-[:WAS_DERIVED_FROM]->(s)`. Then: apply to the live server
  (`pkill -f 'target/debug/ash-nazg'` → supervisor restarts the new binary), then reify EDGE provenance.
- **Test:** POST a test ingest, then
  `redis-cli -p 6380 GRAPH.QUERY ashnazg "MATCH (n:Node)-[:WAS_DERIVED_FROM]->(s:Source) RETURN n.name, s.url LIMIT 5"`
  → expect Source nodes + links. Also confirm the live firehose still ingests (no breakage).
- **Files:** `src/main.rs` (+ maybe a small migration). **Risk:** compiles ≠ runs — must verify on a real
  ingest before trusting; restarting the live server is the one place it could disrupt the firehose.

### Phase B — German corporate substrate (GLEIF)  [the prototype DATA]
- **Build:** a bin `gleif_ingest` (Rust) or Python loader → pulls German firms from GLEIF
  (`api.gleif.org/.../lei-records?filter[entity.legalAddress.country]=DE`, 250k available, free) + their
  **ownership relationships** (GLEIF Level-2 / bulk golden-copy). Writes `(:Firm)`-style nodes
  **tenant='base', SEPARATE from news nodes (never blended)**, with structural edges: ownership,
  shared-address, same city/sector. Enrich sector via Wikidata. Embed name+sector via Qwen (:8082).
- **Test:** `MATCH (n) WHERE n.tenant='base' RETURN count(n)` (firm count);
  `MATCH ()-[r:OWNS|:PARENT_OF|:SHARED_ADDRESS]->() RETURN count(r)` (structural edges);
  **connectivity check** — is there a connected component big enough to traverse? (the real risk: many
  small GmbHs are isolated → must pick firms that HAVE relationships). Embedding coverage > 0.
- **Files:** `src/bin/gleif_ingest.rs` or `gleif_ingest.py`. **Risk:** GLEIF API is slow at scale (prefer
  bulk for relationships); a DISCONNECTED subset = reverse-snowball has nothing to traverse = weak demo.

### Phase C — Reverse-snowball lead-gen decoder  [THE PROTOTYPE]
- **Build:** a bin `leadgen` → given seed firm id(s), rank candidate leads by a COMBINED, hub-reweighted
  score of THREE proximities: (a) RWR/Personalized-PageRank over the ownership/structural edges from the
  seeds (`r=(1-α)s+αT·r`); (b) structural-role similarity; (c) feature similarity from the firm
  embeddings. **NOT embedding-KNN alone.** Output ranked leads + the "why" (ownership path / shared
  address / shared sector) + GLEIF provenance.
- **Test:** seed a few German firms → ranked lead list. Sanity: do top leads share real structure with
  seeds (not just the biggest hubs)? **Beat a structural-only baseline** (SOTA discipline). Log the top
  leads + their "why".
- **Files:** `src/bin/leadgen.rs`. **Risk:** "structural-role similarity" is non-trivial; the
  three-way weighting needs tuning; demo quality depends on Phase B being connected.

## How to monitor (what to check)
1. **`docs/OVERNIGHT_PROGRESS.md`** — should get a new dated chunk every ~30 min. If timestamps stop
   advancing → the loop stalled or the session died.
2. **Cron alive:** ask me to run `CronList`, or it's gone if the session closed.
3. **New files:** `ls src/bin/` (expect `gleif_ingest`, `leadgen`); `ls docs/`.
4. **Graph grew:** `redis-cli -p 6380 GRAPH.QUERY ashnazg "MATCH (n) WHERE n.tenant='base' RETURN count(n)"`.
5. **It compiles:** `cargo build` (the loop verifies this each chunk).

## Compaction / hitting-the-limit reality (honest)
- **What survives:** everything is on disk — `docs/{PLAN,FULL_IDEA_CAPTURE,SOTA_BRIEF,RESEARCH_SYSTEMS,
  STOCKTAKE,OVERNIGHT_PLAN,OVERNIGHT_PROGRESS}.md` + the memory files. The cron prompt is **self-contained**
  and tells a fresh post-compaction "me" exactly what to do + which docs to read. So compaction does NOT
  lose the plan; the loop resumes from `OVERNIGHT_PROGRESS.md`.
- **What does NOT survive:** if the Claude Code **session closes** or **hits a usage limit**, the cron
  stops firing (it needs the REPL running). That's the single failure mode to watch.
- **What YOUR monitor should watch:** (1) is the session/terminal still alive; (2) is
  `OVERNIGHT_PROGRESS.md` still getting entries every ~30 min; (3) did `cargo build` ever break (a stuck
  loop will log the error in PROGRESS rather than silently die).

## Guardrails (the loop will NOT)
Push/modify GitHub · contact the bank or send anything outward · destructive-delete · build event-occurrence
forecasting (Hawkes/DHP/γ — the rejected goal). Local-only, verified chunks, logged.

## ★ HARD SAFETY (absolute — user runs OTHER things on this machine; baked into cron 536e8c1f)
- NEVER delete / rm / move / overwrite-destroy ANY file. Only CREATE or Edit files inside ~/Downloads/ash-nazg/.
  Touch nothing outside that directory.
- NEVER broad-kill processes. Only `pkill -f 'target/debug/ash-nazg'` (exact), and only to apply a rebuild.
- NEVER delete graph data except a node/edge created in the SAME step by exact unique id. No DROP, no bulk-delete.
- DO NOT crash the machine: GLEIF <= ~3000 firms in batches; SPARSE graph ops only (NO dense N×N matrices);
  <= 8 concurrent workers; ONE heavy job at a time; no unbounded processes/agents; test small first.
