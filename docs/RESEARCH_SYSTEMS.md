# Ash Nazg — RESEARCH_SYSTEMS.md

**Deep, primary-source systems & methods research for the question:** *how do real, production-grade
systems architect a robust causal/network-intelligence engine over heterogeneous data — ingestion →
knowledge graph → entity resolution → causal/predictive layer → use-case decoders — and what are the
proven, robust engineering patterns?*

This is a methods-level companion to `FULL_IDEA_CAPTURE.md`, `PLAN.md`, and the earlier `SOTA_BRIEF.md`.
Where `SOTA_BRIEF.md` gave the academic SOTA per mechanism, this document goes to the **primary
engineering sources of real production systems** (read in full, not abstract-skimmed) and the **actual
method** of the load-bearing papers, then maps both onto our build with explicit ADOPT / BUILD / SKIP
calls and honest open risks.

Sourcing discipline: every system section ends with the URLs actually read in full. Two systems were read
from local source (SpiderFoot, cloned at `~/Downloads/spiderfoot`). Some web fetches were intermittently
denied during research; where a claim rests on a snippet rather than a full-page read, it is flagged.

---

# PART 1 — REAL SYSTEMS (concrete architecture, per system)

The systems cluster into a clean pattern that recurs (synthesized in Part 3). Read in this order: the two
**OSINT collection** engines (SpiderFoot, Maltego), the two **web-scale extraction** engines (Diffbot,
GDELT), the **threat-intel graph** (Recorded Future), the **KG-construction / temporal-KG** pair (GraphRAG,
Graphiti/Zep), the **governance/ontology** exemplar (Palantir), and the **financial validation** discipline.

---

## 1.1 SpiderFoot — event-bus + thin collectors + declarative correlation (read from local source)

**What it is.** An OSINT automation framework: point it at a seed (domain, IP, email, name), and ~230
modules expand outward, each consuming and producing typed events, with a post-scan correlation engine.
This is the cleanest open reference for the *collection→fusion→correlation* spine we want.

**Architecture (from `sfscan.py`, `spiderfoot/plugin.py`, `spiderfoot/correlation.py`):**

- **Typed event bus (pub/sub).** Everything is a `SpiderFootEvent(eventType, data, module, sourceEvent)`.
  Each event carries a **pointer to its parent/source event** — so every datum has a lineage chain back to
  the ROOT event (the seed). This is provenance built into the data primitive, for free. The scanner
  creates a pseudo-module "SpiderFoot UI" that emits the ROOT event; all later events link back to it.
- **Thin modules as listeners.** Each module declares `watchedEvents()` (what types it consumes) and
  `producedEvents()` (what it emits). The scanner wires modules into a graph by these declarations; modules
  never call each other directly. A module's `handleEvent()` does its work (an API call, a regex, a lookup)
  and `notifyListeners()` emits new typed events onto the bus. Adding a source = adding one ~40–200 line
  module — exactly the "thin collector" pattern the Ash Nazg plan wants to port as Rust wrappers.
- **Threaded queues.** Each module has an `incomingEventQueue` and a shared `outgoingEventQueue`; a thread
  pool drains them. Modules are priority-ordered (`_priority`). The bus decouples slow network collectors
  from fast consumers.
- **Storage module is just another listener** (`sfp__stor_db`) — persistence is a subscriber to the bus,
  not a special path. Clean separation of collection from storage.
- **Declarative correlation engine (the decoder analogue).** After a scan finishes, `SpiderFootCorrelator`
  runs a **ruleset of YAML rules** over the stored events. Each rule has three stages:
  - **`collect`** — filter events by `type`/`field` via `exact` / `regex` / `not` matchers (e.g. collect all
    `MALICIOUS_*` and `BLACKLIST_*` events, excluding affiliates/co-hosts).
  - **`aggregation`** — group collected events by a field (e.g. `source.data`).
  - **`analysis`** — apply a method: **`threshold`** (group must have ≥ N members — e.g. "malicious per ≥2
    sources"), **`outlier`** (value appears in ≤ X% of cases — e.g. "country in ≤10% of countries found"),
    `first_collection_only`, `match_all_to_first_collection`.
  - Produces a headlined **finding** with a `risk` level (INFO/LOW/HIGH) and a templated headline.

**Why it is robust / what to steal.** (1) Provenance is structural (parent-event pointers), not bolted on.
(2) Collection is fully decoupled from analysis — the correlation rules are *declarative and live outside
the collectors*, so new "decoders" are added as data, not code. (3) The same typed-event interface lets
heterogeneous sources compose without glue. (4) `threshold`/`outlier` over an aggregation is a
multiple-source-corroboration pattern (a fact believed by ≥2 independent sources is more trustworthy) — a
cheap, robust confidence primitive.

**Limitations for us.** Single-seed, single-scan, batch model (no continuous/bitemporal graph); correlation
runs only post-scan; no entity resolution across scans; no embeddings. We take the *architecture*
(event-bus + thin collectors + declarative correlation), not the runtime.

**Source:** local clone `~/Downloads/spiderfoot` — `sf.py`, `sfscan.py`, `spiderfoot/plugin.py`,
`spiderfoot/correlation.py`, `correlations/*.yaml` (read `multiple_malicious.yaml`, `outlier_country.yaml`).

---

## 1.2 Maltego — typed entities + transforms + the snowball pivot (the OSINT lead-expansion pattern)

**What it is.** The canonical link-analysis tool: an investigator drags a seed entity onto a graph, runs
*transforms* that expand it into related entities, and pivots outward — the literal manual reverse-snowball.

**Architecture / model (from Maltego docs):**

- **Entity = typed node** = `(type, value, properties)`. Types: Domain, IP, DNSName, Person, EmailAddress,
  PhoneNumber, Company, Location, Phrase, AS, … plus user-defined custom types. Properties are *static*
  (declared on the type), *dynamic* (created at runtime by a transform), or *calculated* (derived).
- **Transform = a function `Entity → {Entities}`.** Exactly one input entity, zero-or-more output entities;
  "transforms one type of information into another" (Website→IP, Person→EmailAddresses, Domain→HistoricWHOIS
  emails). The TRX (Python) library shape: a transform emits entities via `addEntity(type, value)`, sets a
  relevance `setWeight()`, attaches client-side `addDisplayInformation()` (read-only provenance, never
  resent to server), and **styles the connecting edge** (`setLinkLabel/Color/Style`) — so the
  *relationship type and producing transform are encoded on the edge*.
- **The snowball / pivot pattern (load-bearing).** "The results produced by a transform act as a new lead …
  which a researcher can use to collect other information." Output entities are themselves valid inputs to
  the next transform → expand outward indefinitely. A fully-traced real example: Phrase(name) →
  Wikipedia page → website → emails/phones → social handles → mutual-follows (find connected accounts +
  a company lead) → company officers → **historic WHOIS email** → *other domains owned by the same person*
  → Pipl → home address/identity. **Cross-source pivoting works because every source exposes transforms over
  the same shared typed-entity interface** — no bespoke glue between DomainTools, Pipl, Shodan, etc.
- **Merge-on-(type, value).** When a transform returns an entity that already exists, Maltego *merges* into
  the existing node (display info merges, notes append/stack, bookmarks merge) rather than duplicating —
  so two pivot paths arriving at the same entity *converge*, which is exactly what reveals a shared
  "gatekeeper" node bridging two subgraphs. **Composed Entities** explicitly aggregate child entities
  (Name/Alias/Email/Phone) from multiple sources into one real-world-object node = node-level identity
  resolution.
- **Machines** = declarative macros chaining transforms+filters = automated multi-hop expansion.
- **Connector architecture.** Client (graph UI) ↔ **TDS** (Transform Distribution Server: discovery +
  routing, install via a "Seed URL") ↔ **TRX Transform Server** (where code actually runs; Maltego-hosted,
  partner-hosted, or on-prem `iTDS`). A new data source = a **Hub Item** bundling Transforms + Entity types
  + Machines. 100+ data partners plug in this way. This is precisely the **MCP-client-as-universal-socket**
  idea in Ash Nazg's plan, predating MCP.

**Why robust / what to steal.** The **typed-entity interface as a universal pivot contract** is the single
most reusable idea: heterogeneous sources compose into one snowball with no glue because they all speak
`Entity → {Entities}` over shared types. Reify the *edge* with relationship + source. Merge on canonical
identity so converging paths reveal shared pivots. **Lazy expansion** (pull on pivot) vs Recorded Future's
**pre-materialized** graph is the single biggest architectural fork (Ash Nazg leans pre-materialized for
the base world, lazy/MCP for long-tail sources).

**Sources read in full:** Maltego Glossary; Standard Transforms intro; Building Integrations (TDS/iTDS/TRX);
TRX Transform Library Guide; the Person-of-Interest OSINT walkthrough; Composition / Composed Entities.

---

## 1.3 Diffbot Knowledge Graph — web-scale extraction, record-linking + knowledge-fusion

**What it is.** An autonomously-built knowledge graph of the public web: crawl → AI page-extraction →
typed entities → record linking → knowledge fusion. ~2B entities, ~10T facts, rebuilt every 4–5 days.

**Architecture (from Diffbot blog + docs):**

- **Two-stage AI page extraction.** (1) **Computer vision** renders each page (headless, at web scale) and
  visually parses structure the way a human eye does — classifying the page into a *page type* (Article /
  Product / Organization / Person / Discussion / Image), stripping boilerplate/nav/ads, isolating primary
  content. (2) **NLP + ML** parse the isolated content into a typed structured record. Rule-free,
  multilingual (one unified pipeline across languages — contrast Google/Bing's per-language indices).
- **Ontology = schema + typed relationships.** Entity types with rich fields; relationships are typed edges
  (`supplier`/`customer`/`competitor`/`subsidiary`/`parentCompany`/`acquiredBy` between orgs; `employments`/
  `ceo`/`boardMembers`/`founders` org↔person). Organization carries dozens of **national registry IDs**
  (SEC CIK, Companies House, VAT, etc.) — these double as strong entity-resolution keys.
- **Entity resolution = two named stages (load-bearing):**
  - **Record Linking** — for each newly extracted record, decide *which existing entity it refers to*,
    **before** attaching any facts. Uses surrounding context + strong keys (URIs, registry IDs). The named
    failure modes are **overmerging** (two distinct "John Smith"s collapsed into one) and **undermerging**
    (same entity not unified). ML at billions-of-entities scale.
  - **Knowledge Fusion** — runs **after** linking: merge all origins for an entity and **pick the winning
    value (and source) per fact** when origins conflict, via a per-source **weighting / "truthiness"**
    score. Each fact is sourced from ~6 weighted web locations; the Apple entity fuses 560 origins.
- **Provenance is per-origin, first-class.** Every entity carries `origins` (list of source URLs),
  `nbOrigins`, `originDetails` (with `crawledAt`), `allUriDetails`. Caveat: provenance is at *origin/entity*
  granularity with internal per-source weighting; there is **no publicly-documented per-individual-triple
  confidence scalar** — a gap to note when we claim "PROV-O on every edge."
- **Freshness.** The whole KG is rebuilt from scratch every **4–5 days** fully autonomously; per-entity
  `crawlTimestamp` makes freshness traceable.

**Why robust / what to steal.** The **linking-then-fusion split** is the clean decomposition we want:
*which entity does this record belong to* (resolution) is a different problem from *given all records, what
is the canonical fact value* (fusion), and they should be separate stages. Registry IDs as resolution keys.
Per-source truthiness weighting as the conflict-resolver. Naming overmerge/undermerge as the two error
modes to measure against.

**Sources read in full:** Diffbot "approach to knowledge graph" blog; "Master Plan part one"; glossary pages
for entity-resolution / knowledge-fusion / record-linking; docs (getting-started, ontology, all-entities,
organization, person, article); Wikipedia (scale figures).

---

## 1.4 GDELT — realtime CAMEO event-coding + GKG theme/tone extraction (and its honest noise)

**What it is.** A free, global, **15-minute-cadence** stream over world news in 65+ languages (via GDELT
Translingual). Two coupled products: the **Event Database** (dyadic CAMEO-coded events) and the **Global
Knowledge Graph (GKG)** (per-document themes/persons/orgs/locations/emotions/quotes). The news-first
substrate Ash Nazg already pulls.

**Architecture (from the V2 codebooks, read in full):**

- **GKG record = one row per document** (tab-delimited). Key fields: `GKGRECORDID` (a `-T` flag marks a
  machine-translated doc), `V2.1DATE` (publication time — *not* time-shifted), source-collection identifier
  (WEB / broadcast / academic / closed-captioning), **`V2ENHANCEDTHEMES`** (>300 controlled themes, each
  with a character offset), **`V2ENHANCEDLOCATIONS`** (fulltext geocoding; use `FeatureID` (GNS/GNIS) to
  dedupe spellings), **`V2ENHANCEDPERSONS`/`ORGANIZATIONS`** (high-recall NER), **`V1.5TONE`** (6 floats:
  Tone = Positive − Negative, Polarity, etc.), **`V2GCAM`** (Global Content Analysis Measures — 24 packages
  → 2,300+ emotion/theme dimensions, native dictionaries in 15 languages), `V2.1QUOTATIONS` (with the
  introducing **verb** — "retorted" vs "agreed"), `V2.1ALLNAMES`, `V2.1AMOUNTS`, `V2.1TRANSLATIONINFO`.
  **Relationships in the GKG are pure co-occurrence + character-offset proximity** — *not* asserted typed
  relations (contrast Diffbot's typed edges). The emergent "Global Knowledge Graph" network is the
  co-occurrence graph across millions of documents.
- **Event Database = dyadic CAMEO.** `Actor1 → Action → Actor2`. Codes every event in a document.
  **Critical mechanism:** all actor attributes *except* CountryCode come from the **TABARI ACTORS
  dictionary, not the text** (dictionary label wins). `EventCode`/`EventBaseCode`/`EventRootCode` = the
  3-level CAMEO action taxonomy; `QuadClass` (verbal/material × cooperation/conflict); **`GoldsteinScale`**
  (−10..+10 stability impact, **keyed to event *type* only — ignores magnitude**, so a 10-person and a
  10,000-person riot score identically). `Geo_*` fields with `FeatureID` for dedupe.
- **Mentions table (new in 2.0)** = one row per mention per article → tracks a story's spread through the
  media network. Carries **`Confidence` (10–100%)** = how aggressively GDELT had to coref/restructure to
  extract the event (sort by it for the cleanest events) and `InRawText` (1 = literal, 0 = synthesized via
  coref). Compare `EventTimeDate` vs `MentionTimeDate` to separate first-mentions from re-mentions.

**Documented data-quality limitations (honest, and they matter):** key-field accuracy ≈ 55%; duplicate
events up to ~20%; some duplicate `GlobalEventID`s; **geocoding run in a deliberately aggressive
high-false-positive stance** ("use with caution for subnational geospatial analysis"); Goldstein ignores
magnitude; actor attributes are dictionary-derived (stale/mislabeled); NER over-includes (discard names
seen once/twice); coverage counters (`NumMentions` etc.) frozen at first-seen; tone is crude/document-level.

**Why robust / what to steal.** The **per-mention `Confidence`** and the **multi-source `Mentions` table**
(a story's network spread) are exactly the corroboration/propagation primitives we want — and the project's
own plan already says to prefer GDELT's bulk feed over the rate-limited API and to run our own GLiNER over
fetched article text rather than trust GDELT's junky entities. This research confirms *why*: GDELT entities
are high-recall/low-precision per-document mentions with no cross-document resolution, and tone is crude —
so use GDELT for **coverage, timing, and the co-occurrence/mention network**, and do our own
extraction+resolution+emotion on top.

**Sources read in full:** GDELT GKG 2.1 Codebook (PDF, all pages); GDELT Event 2.0 Codebook (PDF, all
pages); GDELT 2.0 launch blog; GKG 2.0 introduction blog.

---

## 1.5 Recorded Future — the Intelligence Graph (source-grounded extraction at scale)

**What it is.** A threat-intelligence "Intelligence Graph": continuously harvest the open/dark/technical web
in many languages → extract entities + events + time → a graph with risk scores. The closest commercial
analogue to Ash Nazg's news-shock + de-risking ambition.

**Architecture (from CTO Staffan Truvé's engineering write-up + the Kallus/MIT paper that ran on the live
feed):**

- **Two coupled subgraphs (a load-bearing design choice).**
  - **Ontology graph** = slow-changing, high-reliability facts (geographic containment, person↔company
    roles, org relationships) = the stable spine.
  - **Event graph** = fast-changing observations harvested continuously, connected to the entity nodes the
    events involve. **Events are reified as first-class nodes** (a cyberattack event node links to attacker
    + target entity nodes) — so an event carries its own time/source/role attributes instead of being a
    bare edge. *This is the same "base world vs signal layer" split the Ash Nazg plan already names.*
- **Reference nodes = provenance as a node class.** Every *mention* of an entity/event by a source is
  materialized as a **reference node** carrying source, media type, publication time, **event time**, and
  text-computed attributes (sentiment). So "cite every data point" is structural and free — you can filter
  the graph by source attribute. Scale: >63B reference nodes, >4B entity nodes, ~40M new references/day.
- **Harvesting → per-language NLP → graph write-back.** >300k sources, 7+ languages, ~50 extractions/sec
  (2013 numbers; now "1M+ sources"). Per document, NLP resolves **(a) event type, (b) which entities in
  which role, (c) sentiment/tone, (d) the event's occurrence time range** — **per-language, not
  translate-then-extract** (caught Arabic-only forward-looking protest announcements with no English
  coverage). Output creates/updates entity nodes and creates event reference nodes + edges.
- **Temporal model = event-time decoupled from publication-time.** Every event mention is tagged with the
  time range in which the event is *said to occur* — so a document published today describing a *future*
  event ties to a future time, enabling **forecasting from forward-looking mention volume**. The original
  engine was literally the "Temporal Analytics Engine."
- **Risk scoring = transparent monotonic rule aggregation.** A score = aggregation over 40+ **Risk Rules**;
  each triggered rule carries criticality + rule name + an **evidence string** + a **mitigation string**.
  Design rule: **additional evidence can only RAISE, never lower, a score** (monotone). The score is just a
  citable aggregation of individually-evidenced rules — the explainability model.

**Why robust / what to steal.** (1) **Split stable ontology from volatile events** — directly validates our
base-world/signal-layer plan. (2) **Reify events and mentions as nodes** so time/source/role attach
naturally and provenance is a node class. (3) **Separate event-time from publication-time** — the single
most important temporal move for converting lagging news into leading signal (cause precedes effect). (4)
**Scores as monotone aggregations of individually-evidenced rules**, not opaque floats.

**Sources read in full:** Recorded Future "security intelligence engine" blog (Truvé); Intelligence Graph
product page; Kallus (MIT) "Predicting Crowd Behavior with Big Public Data" (arXiv:1402.2308, built on the
live feed); Recorded Future Wikipedia; Sandbox-scoring support doc (the monotone risk-rule mechanism).

---

## 1.6 Microsoft GraphRAG — LLM-extracted KG + hierarchical community summarization

**What it is.** Convert a corpus into an entity-relationship KG via LLM extraction, partition it into a
*hierarchy of communities*, pre-summarize each community, and answer global ("what are the themes?")
questions by map-reduce over those summaries. The reference for **LLM-driven KG construction + global
sensemaking**.

**The indexing pipeline (from arXiv:2404.16130, read in full):**

1. **Documents → text chunks** (~600 tokens, 100 overlap). Explicit recall/cost tradeoff: GPT-4 extracted
   ~2× more entity references at 600 vs 2400 tokens (smaller chunks = more LLM calls = more cost but better
   recall).
2. **Chunks → element instances.** One multi-part LLM prompt extracts entities (name/type/description),
   relationships (source/target/description), and optional **claims/covariates**. **Gleaning:** a
   self-reflection loop ("were entities missed?" forced via a logit bias) drives extra extraction rounds so
   bigger chunks don't lose recall.
3. **Instances → element summaries (graph construction).** Dedup by **exact string match** on entity names;
   **edge weight = count of duplicate relationship instances** across chunks (captures prevalence).
4. **KG → communities (Leiden, hierarchical/recursive).** Leiden yields a **MECE partition at each level**
   (C0 root → … → leaf), which is what makes divide-and-conquer summarization valid.
5. **Communities → community reports (summaries).** Bottom-up: leaf reports pack element summaries in
   decreasing node-degree order until the token budget; higher levels substitute shorter sub-community
   summaries for overflowing element summaries.
6. **Query time.** **Global search** = map-reduce: shuffle+chunk community reports, each chunk → a partial
   answer + a **helpfulness score (0–100)** in parallel (map); drop score-0; sort by helpfulness and pack
   into the final answer (reduce). A **fixed 8k context window beat 16k/32k/64k** on comprehensiveness.
   **Local search** = entity-anchored (map query → entities → their relationships/claims/text/community
   reports).

**Costs / limitations (honest).** Indexing is expensive and upfront: ~1M-token podcast corpus took **281
minutes** with GPT-4-turbo, cost dominated by per-chunk extraction. **The whole index must be rebuilt if
the corpus changes** — a static batch index (the key contrast with Graphiti). Eval limited to two ~1M-token
corpora; no fabrication-rate comparison. Wins vs naive vector RAG: comprehensiveness 72–83%, diversity
62–82% (LLM-judged).

**Why robust / what to steal — and what NOT to.** The **community-summary hierarchy** is the right tool for
*global sensemaking* ("what's going on in semiconductors this week"), and gleaning is a cheap recall fix.
But the **batch-rebuild static index is wrong for a continuously-updating intelligence engine** — which is
exactly what Graphiti fixes.

**Sources read in full:** GraphRAG paper (arXiv:2404.16130v2, multiple passes); Microsoft Research GraphRAG
launch blog; Graphiti README's GraphRAG-vs-Graphiti comparison.

---

## 1.7 Graphiti / Zep — bitemporal KG with incremental updates + edge invalidation

**What it is.** An open-source temporal-KG engine (Graphiti) and the agent-memory product on top (Zep). The
reference for **continuously-updated, bitemporal knowledge graphs** — the model Ash Nazg's bitemporal store
should follow.

**Architecture (from arXiv:2501.13956, read in full):**

- **Bitemporal model (load-bearing — exact fields).** Two independent timelines: **valid-time T** (when a
  fact held true in the world: `t_valid` / `t_invalid`, a.k.a. `valid_at`/`invalid_at`) and
  **transaction-time T′** (when Graphiti ingested it: `t'_created` / `t'_expired`, a.k.a.
  `created_at`/`expired_at`). **Every edge carries all four timestamps.** Each ingested message has a
  reference timestamp `t_ref` anchoring extraction of absolute and relative dates. This is exactly the
  valid-time-vs-transaction-time distinction the Ash Nazg plan needs for leakage-free point-in-time replay.
- **Incremental, non-lossy ingestion — no batch recompute.** New data arrives as **Episodes**; the graph is
  updated as each episode lands. **No whole-graph reindex** (the explicit contrast with GraphRAG's 281-min
  batch). "New data integrates immediately without batch recomputation."
- **Edge invalidation, not overwrite (the key contradiction-handling mechanism).** When a new edge is added,
  an LLM compares it against semantically-related existing edges; on a temporally-overlapping
  **contradiction**, it **invalidates the old edge by setting its `t_invalid` to the new edge's `t_valid`**
  — the old edge is *not deleted*, it keeps a closed validity window. New information is prioritized
  (following T′). This is what lets you query "what's true now" *or* "what was true at time X." This is the
  non-destructive, provenance-preserving update Ash Nazg's "claims not facts" + airlock wants.
- **Three-tier hierarchy.** **Episodic subgraph** (raw input nodes = non-lossy ground-truth store, with
  bidirectional indices back to extracted entities = citation), **semantic entity subgraph** (resolved
  entity nodes + fact edges; multi-entity facts as hyper-edges), **community subgraph** (clusters +
  summaries).
- **Entity resolution on ingest.** Extract with a reflexion loop to reduce misses; embed each entity name
  (1024-d) + a separate full-text search → candidate duplicates → an LLM resolution prompt returns
  `is_duplicate` + matched uuid + canonical name. Writes via **predefined Cypher** (not LLM-generated
  queries) for schema safety. Edge dedup is constrained to edges *between the same entity pair* (shrinks
  search, avoids cross-pair contamination).
- **Community detection = label propagation, NOT Leiden** — specifically because label propagation has a
  cheap single-step **dynamic extension** (a new node joins the community of the plurality of its
  neighbors), avoiding full recompute on every update.
- **Retrieval = hybrid, no LLM at query time.** Cosine (vector) + **BM25** (full-text, both via Neo4j
  Lucene) + **breadth-first graph traversal** (seeded from recent episodes), then a reranker (RRF / MMR /
  episode-mentions / node-distance / cross-encoder). Query-time needs no LLM summarization → low latency.

**Benchmarks.** Deep Memory Retrieval 94.8% (gpt-4-turbo). LongMemEval (~115k-token convos): +18.5% accuracy
and **~90% latency reduction** (28.9s→2.58s) by shrinking context 115k→1.6k tokens; biggest gains on
temporal-reasoning and multi-session; one regression (single-session-assistant −17.7%).

**Why robust / what to steal.** The **bitemporal four-timestamp edge + edge-invalidation-not-overwrite** is
*the* model for our bitemporal store and "claims not facts." Incremental ingestion (no rebuild) is mandatory
for a live engine. Predefined-Cypher-not-LLM-query is a robustness rule we should copy verbatim. Hybrid
retrieval without query-time LLM is the latency win.

**Sources read in full:** Zep paper (arXiv:2501.13956, full PDF — bitemporal §2.2.3, three-tier §2, hybrid
search §3, benchmark tables); Graphiti GitHub README.

---

## 1.8 Palantir Foundry / Gotham / AIP — ontology, governed actions, lineage-coupled security

**What it is.** The design target named in `FULL_IDEA_CAPTURE.md`: a semantic **ontology** (objects/links)
+ a **kinetic action layer** (governed writes) + **lineage** + **LLM agents constrained by the ontology**.

**Architecture (from Palantir's own docs, read in full):**

- **Ontology = semantic + kinetic.** *Semantic* = object types / properties / link types (the nouns).
  *Kinetic* = **action types** + functions + dynamic security (the verbs). Docs are explicit: "semantics
  must be paired with kinetics." The ontology sits **over** datasets/models (it is an operational layer, not
  a storage engine), served by microservices: **Ontology Metadata Service** (schema authority), **object
  databases** (indexed storage; V2 *decouples indexing from querying* for horizontal scale), **Object Set
  Service** (reads: search/filter/aggregate → object sets), **Actions service** (writes), **Object Data
  Funnel** (orchestrates writes from datasets *and* user/AI edits into the index).
- **The Action model = writes ONLY through governed actions (audit-grade).** All mutation goes through
  **action types**: one transaction, with parameters, **submission criteria** (who may run it), validations,
  and side effects. The same action logic is reused across all apps (consistent edits). Actions create a
  **historical action log** (every governed write captured) and land edits in a **writeback dataset**.
  **Function-backed actions** allow complex multi-object/multi-link transactional edits. The governance
  model segments *explore → stage → commit* (who can propose vs review vs commit). **This is exactly the
  "LLM proposes candidate patches → validators → commit; actions are the only write path → audit-grade"
  pattern in the Ash Nazg plan.**
- **Provenance / lineage.** Datasets are versioned as **transactions ≈ git commits, branches ≈ git
  branches**. The build system compiles a build graph from JobSpecs with fallback chains; **pipeline
  rollback uses upstream-transaction provenance to identify and roll back all downstream datasets**
  consistently. **Global Branching** forks the whole environment (datasets + ontology) with Proposals,
  conflict-detection checks, reviewers, and merge — the audit trail for *change*. "Decision lineage" ties a
  decision to *which data version* and *which app* produced it.
- **AIP = LLM agents constrained by the ontology.** Central rule: **"LLMs do not have direct access to
  tools; LLMs can only *ask* to use tools, and tool calls are executed within the invoking user's
  permissions."** Tool taxonomy: Action (edit; auto or **require confirmation** = the human-in-the-loop
  knob), Object query (which types/properties the LLM may read), Function, Command, **Request clarification**
  (LLM pauses to ask). Edits can be auto-applied **or staged for human review**. "View reasoning" exposes
  the chain for audit. *This is the constraint model for our WEAVER embedded-LLM.*
- **Gotham entity resolution = reversible.** Object resolution merges objects referring to the same
  real-world entity but is **reversible (unresolution)**: a `canonicalObjectPrimaryKey`, an internally-created
  `winnerObjectPrimaryKey` (new post-merge writes attach here so they can be cleanly separated on unmerge),
  and `otherObjectPrimaryKeys` (the bag of folded-in constituents). **This is the non-destructive,
  provenance-preserving "vicinity not hard-merge" entity model Ash Nazg wants** — merges are reversible
  because each constituent keeps its independent history.
- **Security = mandatory controls propagate via lineage.** *Mandatory* controls (markings) **travel with
  each unit of data through provenance/lineage**; row-level = object security policies, column-level =
  property security policies, **cell-level = both combined** (fail the object policy → row hidden; fail the
  property policy → that property returns `null`). RBAC + classification-based + purpose-based. **Security
  traveling with provenance** is the most reusable governance idea for a multi-tenant engine.

**Why robust / what to steal.** Three load-bearing patterns: (1) **actions are the only write path + every
write is logged** (audit-grade governance, and the exact LLM-write constraint we want); (2) **reversible
entity resolution** (merge with a winner-key bag so unmerge cleanly partitions post-merge facts); (3)
**security/markings travel with lineage** (so tenant isolation and "prove why this was flagged" are the same
mechanism). Plus: LLMs *ask* to use ontology-bound tools, executed under the user's permissions, with
auto-vs-confirm and stage-for-review.

**Sources read in full:** Foundry architecture-center (ontology-system); object-backend overview; action-types
overview + function-actions; data-lineage overview; foundry-branching core-concepts + data-integration
branching; AIP Logic overview; Agent Studio tools; Gotham resolution-basics; security overview +
object-security-policies; time-series overview; blog.palantir.com "Connecting AI to Decisions with the
Palantir Ontology."

---

## 1.9 Financial / quant intelligence — news→entities→signals, and the validation discipline

**What it is.** How serious financial systems turn text into entity-linked signals *and validate that the
signal is real* — the "Jane Street discipline" the Ash Nazg plan invokes. Two halves: entity-linking to
permanent IDs, and the anti-false-discovery validation math.

**Kensho (S&P Global) — entity linking to permanent IDs.**
- **Kensho NERD** (Named Entity Recognition **and Disambiguation**) links text mentions to **permanent IDs**
  in two KBs: **S&P Capital IQ** company IDs and **Wikidata** Q-IDs (people/places/events). Output = JSON
  annotations, each with span, name, **ID**, type, an **NER score** (is this a mention?) and an **NED score**
  (is this the right link?) — explicitly *not probabilities*, but **thresholding knobs**: `ned>0.9` for
  recall-weighted, `ned>0.98` for precision-weighted use.
- **Disambiguation is collective/context-conditioned** — "Apple" near "Microsoft" resolves via the tech
  context + the competitive relationship + co-mentioned entities. Handles abbreviations, acronyms, aliases,
  **historical/former names** (the hard alias cases). **Kensho Link** maps messy external IDs onto S&P
  permanent IDs via the BECRS cross-reference dataset.
- **Takeaway:** anchor every resolved entity to a **permanent ID in a reference KB**, and expose
  recall-vs-precision as an explicit score threshold. (For us: GLEIF LEIs / Wikidata QIDs = the permanent
  anchors; the NER/NED two-score split mirrors our name-embedding + behavioral-fingerprint two-map design.)

**AlphaSense — recall-first search.** **Smart Synonyms** = context-sensitive query-time term expansion
("revenue"→sales/turnover/income) embodying a deliberate **"nothing is missed" / no-false-negatives**
posture; generative features use **RAG grounded in sourced documents to minimize hallucination**. Takeaway:
for analyst-facing retrieval, **over-recall and ground every answer in a citable source**.

**Bloomberg — sentiment, supply-chain graph, validated.**
- **News sentiment** labeled **from the perspective of a long-term investor in that company** (not generic
  pos/neg); a one-vs-one SVM over bag-of-words → continuous −1..+1 + a **dispersion (confidence) score**
  used as a filter. Validated via backtesting (top vs bottom tertile ≈ 23% annualized, significant Sharpe).
- **Supply-chain graph (`SPLC`)**: >100k companies, 500k+ directed supplier/customer relationships parsed
  from filings/reports/transcripts, with a proprietary algorithm **estimating edge weights** (buyer cost /
  supplier revenue %). This is the real-world analogue of the Ash Nazg shock-propagation graph: typed,
  weighted, directed corporate edges anchored in filings.
- **BloombergGPT** (50.6B, 363B-token FinPile): the biggest internal lift is **+25–30 points on
  proprietary NER+NED** — reconfirming entity-linking as the hard, high-value capability.

**The validation discipline (LOAD-BEARING — how to not fool yourself):**
- **Event study (MacKinlay):** fit a market model (α,β,σ) on a pre-event **estimation window**; in a short
  **event window** compute **Abnormal Return = actual − expected**, aggregate to **CAR/CAAR**, t-test vs the
  estimation-window RMSE. No-lookahead is built in (baseline uses only pre-event data). *This is the correct
  way to validate "did the news actually move the asset" — the Ash Nazg shock-propagation backtest.*
- **Point-in-time / no-lookahead / survivorship:** use data *as known on that date* (financials enter only
  after the release date); test on a **dynamic universe including delisted/acquired names**. "A single
  lookahead bug can turn a losing strategy into an apparent Sharpe>3." (Confirms our bitemporal point-in-time
  replay requirement.)
- **Purged & Combinatorial Purged CV (López de Prado):** **purge** training observations whose label-time
  window overlaps a test label; add an **embargo** buffer after each test fold; **CPCV** tests all (N choose
  k) test-group combinations → a *distribution* of backtest paths, not one number. *This is how to do
  walk-forward CV on overlapping-label financial data without leakage.*
- **Multiple-testing correction — Deflated Sharpe Ratio:** the Sharpe needed to clear "luck" rises with the
  number of (effectively independent) trials (False Strategy Theorem; cluster correlated strategies, use the
  cluster count as N); the **Probabilistic Sharpe** corrects for track-record length + skew + kurtosis.
  Requires **logging every backtest run**. **Harvey-Liu-Zhu:** with 300+ published factors the t>2 bar is
  too lax — use **t≈3** (Bonferroni/Holm/BHY) and adjust for unpublished tests. *This is the FDR /
  deflated-Sharpe discipline the plan names — and the antidote to the "predicting Trump trends" trap.*
- **López de Prado construction toolkit:** triple-barrier labeling, meta-labeling (a secondary
  bet/no-bet+size classifier), fractional differentiation (stationary but memory-preserving).

**Sources read in full:** Event-study (Wikipedia/MacKinlay); Deflated Sharpe Ratio (Wikipedia, full
formulas); Purged cross-validation (Wikipedia); BloombergGPT (arXiv:2303.17564). Kensho NERD mechanics,
Bloomberg SVM/SPLC, AlphaSense, and Harvey-Liu-Zhu / López de Prado specifics from authoritative search
snippets (domain-level WebFetch denials during research — flagged).

---

# PART 2 — CROSS-SYSTEM SYNTHESIS: the convergent robust patterns

Across nine independent systems, the same patterns recur. **These are the proven engineering answers** —
what every serious system does. The differences (where they fork) follow.

### The convergent patterns (what every serious system does)

**C1 — Reify the relationship-bearing thing as a NODE, and split the stable substrate from the volatile
signal layer.** Recorded Future splits an *ontology graph* (slow, reliable) from an *event graph* (fast,
harvested), and reifies events as nodes carrying time/source/role. GDELT reifies events (CAMEO dyads) and
mentions. Palantir reifies actions. The base-world/signal-layer split in `FULL_IDEA_CAPTURE.md` is the
mainstream design, not a novelty. → *Don't model "ASML supplies Intel" as a bare edge; model the supply
relationship (or the news event asserting it) as a node with time, source, and confidence.*

**C2 — Provenance is STRUCTURAL, not bolted on; the source/mention is a first-class object.** SpiderFoot:
every event points to its parent event back to ROOT. Recorded Future: every mention is a *reference node*.
Graphiti: an *episodic subgraph* with bidirectional indices back to source. Diffbot: per-origin `origins`
list. Palantir: lineage carries security and enables consistent rollback. → *PROV-O on every node/edge is
the proven pattern; the cite-the-source requirement is satisfied by making the mention/claim a node, not by
a side-table.*

**C3 — Entity resolution = NON-DESTRUCTIVE, reversible, recall-first, anchored to permanent IDs, with two
named error modes.** Palantir Gotham: reversible resolution (winner-key bag, unmerge cleanly partitions
post-merge facts). Diffbot: *record-linking then knowledge-fusion*, with **overmerge/undermerge** as the
measured failures. Kensho: link to **permanent IDs** with a recall-vs-precision **score threshold**.
Graphiti: embedding + full-text candidates → LLM `is_duplicate`. Maltego: merge-on-(type,value), Composed
Entities aggregate aliases. → *Exactly the Ash Nazg "vicinity not hard-merge, preserve provenance" model.
Add: anchor to GLEIF/Wikidata permanent IDs; split linking (which entity) from fusion (which value wins);
measure overmerge/undermerge with cluster precision/recall.*

**C4 — Bitemporal time, with event-time decoupled from ingestion-time, and updates that INVALIDATE rather
than OVERWRITE.** Graphiti: four timestamps per edge (`valid`/`invalid` × `created`/`expired`); contradictions
close the old edge's validity window, never delete it. Recorded Future: event-time ≠ publication-time
(enables forecasting). Palantir: transactions-as-commits + point-in-time per branch. Quant: point-in-time
data is mandatory. → *This is the prerequisite for leakage-free backtesting and "what was true at time X."
Adopt the four-timestamp edge verbatim.*

**C5 — Two-layer compute everywhere: cheap high-recall candidate generation, then expensive high-precision
validation.** Entity matching: **blocking → LLM match → listwise select** (ComEM, CE-RAG4EM). Causal: skeleton/
snowball → directional test. GraphRAG: pre-extracted community reports → query-time map-reduce. Maltego:
transforms propose → analyst disposes. Kensho/AlphaSense: over-recall in retrieval → precise downstream. →
*The candidate-generate-cheap / validate-expensive split is the universal scalability+robustness pattern. It
is already in the Ash Nazg plan (snowball = candidate-generator, directional test = certifier).*

**C6 — Confidence is an explicit, monotone, multi-source-corroboration primitive; nothing is a bare float.**
Recorded Future: scores = monotone aggregation of individually-evidenced rules (evidence can only raise).
GDELT: per-mention `Confidence`; corroboration via the Mentions table. SpiderFoot: `threshold` (≥N sources)
and `outlier` rules. Bloomberg: a dispersion/confidence score gates the sentiment signal. Diffbot:
per-source truthiness weighting. Debeire-Runge: bootstrap frequency = per-edge confidence. → *Make
confidence = corroboration across independent sources/runs, attached and explainable. Never report a raw
score without it.*

**C7 — Governed writes + constrained LLMs: the LLM PROPOSES, deterministic/governed code COMMITS.** Palantir:
actions are the only write path, logged; LLMs *ask* to use ontology-bound tools under the user's permissions,
auto-or-confirm, stage-for-review. Graphiti: writes via predefined Cypher, not LLM-generated queries.
GraphRAG: gleaning is bounded self-reflection, not free-form. → *Precisely the Ash Nazg airlock / WEAVER
constraint: LLM proposes candidate patches → validators → commit; actions are the only write path.*

**C8 — Honest, leakage-free validation against a dumb baseline is the deliverable, not the model.** Quant:
event-study abnormal returns, purged/combinatorial CV, deflated Sharpe / t≈3, log every trial. GraphRAG &
Zep: report win-rates/accuracy vs explicit baselines (naive RAG, full-context). GDELT: documents its own
~55% accuracy and ~20% duplication honestly. → *Every Ash Nazg decoder must beat a dumb baseline
(persistence/popularity/structural-only) under point-in-time replay, with multiple-testing correction.*

### Where serious systems DIFFER (the real forks)

- **Pre-materialized vs lazy-expanded graph.** Recorded Future / Diffbot / GDELT pre-harvest and index the
  whole graph; Maltego / SpiderFoot expand lazily on pivot. *Ash Nazg fork:* pre-materialize the **base
  world** (Wikidata/GLEIF/EDGAR/FRED), lazy-expand the **long tail** via MCP collectors.
- **Batch-rebuild vs incremental.** GraphRAG rebuilds the whole index (281 min/1M tokens); Graphiti updates
  incrementally with no rebuild; Diffbot rebuilds every 4–5 days. *For a live engine, incremental
  (Graphiti) is mandatory; reserve batch community-summarization for periodic global-sensemaking.*
- **Typed asserted relations vs co-occurrence proximity.** Diffbot/Recorded Future/Palantir assert typed
  relationships; GDELT GKG is co-occurrence + character-offset only. *Co-occurrence is cheap recall but
  noisy; assert typed edges (with provenance) for anything the decoders score on.*
- **Centrality vs causal inference.** No serious system claims centrality = causal influence — and the
  academic result (Dablander-Hinne) says generic centrality is a poor proxy. *Use centrality as a cheap
  candidate index (free, emergent), not as the causal answer.*
- **Community detection: Leiden (GraphRAG, batch, hierarchical) vs label-propagation (Graphiti, dynamic,
  single-step).** *Pick label-propagation if the graph updates continuously.*

---

# PART 3 — METHOD PAPERS (the actual technique, why robust, failure modes, baselines)

Read in full unless flagged. These are the load-bearing SOTA methods for each analytical layer. (Where the
prior `SOTA_BRIEF.md` listed these, this section adds the *actual method* extracted from the full papers.)

## 3.1 Link prediction = the reverse-snowball lead-gen mechanism

### "Revisiting Link Prediction: A Data-Centric Perspective" — arXiv:2310.00793 (the THREE proximities)
- **Method.** A *data-centric analysis* (not a new model). Link probability decomposes into **three
  factors**, each a heuristic family: **Local Structural Proximity (LSP)** = triadic closure (Common
  Neighbors, Resource Allocation, Adamic-Adar); **Global Structural Proximity (GSP)** = longer paths
  (Katz, SimRank, Personalized PageRank); **Feature Proximity (FP)** = feature homophily (cosine on
  features). Two theorems: **(Lemma 1)** LSP and GSP are *not additive* — GSP only helps *when LSP is
  deficient* (sparse graphs); LSP dominates when available. **(Lemma 2)** LSP and FP are *negatively
  correlated* — nodes with many shared neighbors but no edge tend to have dissimilar features — so a single
  shared GNN encoder gets conflicting signals (top-LSP and top-FP predictions overlap <20%). Fix: **decouple**
  feature and structure into separate encoders.
- **Why robust.** Recognizes no single factor is universal and they can't be naively fused; routing feature
  vs structural signal through separate encoders avoids the conflict.
- **Failure modes.** Embedding-only / GNN4LP methods underperform on feature-dominated edges; pure
  feature/KNN collapses on structural graphs (FH 5.03 vs Katz 29.85 MRR on `power`); standard benchmarks
  under-test two of four dataset categories.
- **Baselines + metrics.** Heuristics (CN/RA/AA, Katz/SimRank/PPR, FH) + GCN/GraphSAGE + GNN4LP
  (SEAL/BUDDY/NeoGNN/NCN/NCNC/NBFNet); Hits@K, MRR.
- **→ Ash Nazg:** the reverse-snowball score must combine **local + global structural proximity + feature
  (name+behavior) proximity, decoupled** — *not* embedding-KNN alone (provably weak on the exact
  triadic-closure edges that dominate dense corporate graphs). Validate as **lift over a structural-only
  baseline.**

### Link prediction under TOPOLOGICAL DISTRIBUTION SHIFT — arXiv:2310.04612 (Topological Concentration)
- **Method.** **Topological Concentration (TC):** for a node, the expected multi-hop overlap between its
  computation subgraph and its neighbors' — degree and clustering-coefficient miss this. **Topological
  Distribution Shift (TDS):** as a graph grows, new (test) neighbors interact less with a node's old
  (training) neighbors → LP silently degrades; quantified by ΔTC = TC_val − TC_test. **Approximated TC
  (ATC)** uses random-feature diffusion dot-products to cut cost from O(K²|V|²) → O(Kd(|E|+|V|)).
  **Fix:** TC-based **edge re-weighting** in message passing (up-weight neighbors well-connected to the
  neighborhood, since they'll also connect to incoming test neighbors).
- **Why robust.** Diagnoses *which* nodes/hubs the LP model will silently fail on under graph growth and
  re-weights toward edges that generalize; TC correlates ~82% better with per-node LP performance than
  degree.
- **Failure modes.** TC is correlational not causal (complete-training-clique-with-no-test-edges → TC=1 but
  fails); modest gains where the model already uses common neighbors (NCN <2%).
- **Baselines + metrics.** GCN/GraphSAGE/LightGCN/NCN with/without re-weighting; Hits@K, MRR; temporal-split
  Collab is where TDS bites.
- **→ Ash Nazg:** our lead-gen graph grows over time → **TC is the diagnostic for which seeds the
  reverse-snowball will silently fail on** (the hub problem we already hit); ATC computes it cheaply at
  scale. Pair with the three-proximity fusion above.

## 3.2 Entity matching / resolution = the alias problem

### ComEM — arXiv:2405.16884 (compound match-compare-select with blocking)
- **Method.** **Blocking → ranking/filtering (medium LLM) → selecting (powerful LLM).** Three LLM strategies
  with complementary errors: **matching** (pairwise yes/no — high recall, false-positive-prone),
  **comparing** (pairwise tournament — for ranking), **selecting** (listwise single call — high precision but
  position-biased / long-context-sensitive). ComEM: a cheap 3B model filters blocked candidates to top-4,
  then GPT-4o-mini does **listwise select over only those 4** (short list neutralizes position bias).
- **Why robust.** Composes complementary error profiles: cheap high-recall proposer + precise listwise
  disposer over a list short enough that selecting's failure mode doesn't bite.
- **Failure modes.** Selecting's position bias (F1 drops 60%+ as the true match moves 1→10); long-context
  degradation >~10 candidates; doesn't fully solve global/transitive consistency.
- **Baselines + metrics.** Ditto/HierGAT/ZeroER/Sudowoodo + single-strategy LLM; F1 + USD cost (ComEM ≈
  $0.09/400 records, *cheaper* than selecting-alone while +2–18% F1). Blocking (Sparkly, recall@10 86–99%)
  is the O(N²)→O(n) gate.

### CE-RAG4EM — arXiv:2602.05708 (block-then-batch RAG entity matching)
- **Method.** **Unsupervised blocking** (Q-Gram) → dense KG retrieval (Jina V3 embeddings → Wikidata
  triples; EXP 1-hop cheap vs BFS multi-hop) → **blocking-based batch retrieval** (one retrieval per block,
  not per pair) → knowledge refinement (use retrieved knowledge only if it helps) → **batch generation**
  (answer all pairs in a block in one LLM call).
- **Why robust / scales.** Blocking kills the all-pairs explosion; batch retrieval+generation amortize the
  per-call overhead → no N² LLM calls. Largest gains on small models (Qwen3-4B +2–15% F1).
- **Failure modes.** F1 collapses past block-size ~6; batch generation trades precision for recall (worst on
  mixed text+numeric); BFS enrichment is the cost bottleneck.
- **Baselines + metrics.** Ditto/Unicorn (PLM, leave-one-out) + LLM-only + vanilla RAG4EM; F1/P/R + latency
  + retrieval-API-calls.
- **→ Ash Nazg (3.2):** the alias resolver = **block (cheap candidates) → embedding+structural sim →
  LLM-adjudicate only the ambiguous (ComEM-style listwise over a short list) → cluster, not hard-merge**;
  optionally RAG external KG (Wikidata/GLEIF) per CE-RAG4EM. Measure with cluster precision/recall
  (overmerge/undermerge). The blocker is the scalability gate — we have neither blocking nor the eval
  harness yet.

## 3.3 Causal / shock-propagation = the directional certifier (the robustness-critical layer)

### Bagged-PCMCI+ — Debeire & Runge, arXiv:2306.08946 (bootstrap + confidence)
- **Method.** Run **PCMCI+** (time-series CI-based causal discovery) on **B bootstrap datasets**
  (B∈{25..1000}; a time-series bootstrap that preserves lag structure) → B graphs → **aggregate by majority
  vote, cast per variable-pair-and-lag** → **per-edge confidence = the frequency the edge appears across the
  B replicates.**
- **Why robust.** Bagging averages out the instability of a single CI-based run → similar recall, **higher
  precision, lower FPR**, gains most pronounced in hard regimes (short samples, many variables, high
  autocorrelation), especially for **contemporaneous-link orientation**. Gives a calibrated-ish per-edge
  confidence the base algorithm cannot.
- **Failure modes.** No proven asymptotic consistency; the confidence measure has a **positive bias at
  mid-range true frequencies (~40–60%)** (contemporaneous existing links worst-calibrated, ~6.5% MAE); B×
  compute cost.
- **Baselines + metrics.** Single PCMCI+ (primary), Bagged-PC; precision-recall, F1 (adjacency vs
  contemporaneous orientation separately), FPR, calibration error.
- **→ Ash Nazg:** *the* core robustness move for the causal layer — **never trust one causal-discovery run;
  bootstrap → confidence-scored edges.** Needs per-entity time-series depth (Phase 1), cannot run on a
  snapshot.

### Latent-confounder-aware discovery — RLCD (arXiv:2312.11001) + TS-ICD (arXiv:2306.00624)
- **RLCD (Rank-based Latent Causal Discovery).** Does **not** assume causal sufficiency. Detects hidden
  confounders via **rank constraints on observed-covariance submatrices** (rank deficiency = a shared latent
  parent; rank/t-separation carries more info than CI under latents). Three phases: rank-based CI skeleton →
  find causal clusters (atomic covers) via rank-deficiency → refine clusters, latent cardinalities, orient.
  Robust to hidden common causes because it *detects* latents by their rank footprint. Fails on
  triangle/collider structures and latents with no observed descendant; needs rank-faithfulness. Baselines:
  FCI variants, Tetrad/tensor methods, Huang et al. (2022); SHD.
- **TS-ICD (temporal→contemporaneous, ICML 2023).** Constraint-based, SVAR + latent confounders → a **PAG**
  (latents surface as bidirected edges). Learns **long-term lagged → short-term lagged → contemporaneous**
  relations in that order, which **shrinks conditioning sets** (fewer/smaller CI tests = fewer finite-sample
  errors). Baselines: FCI/FCI+/RFCI, SVAR-RFCI, LPCMCI; fewer CI tests, more accurate graphs. *(Method
  details partly from PMLR/Semantic Scholar snippets — the ICML PDF/HTML was inaccessible.)*
- **→ Ash Nazg:** directly answers the user's exact worry — "spurious co-reporting edges / hidden common
  cause." Use a latent-confounder-aware orienter so two assets both reacting to an unseen third driver
  aren't called causal of each other.

### The centrality caveat — Dablander & Hinne 2019 (Scientific Reports 9:6846)
- **What they showed.** On simulated linear-Gaussian DAGs, generic centralities (degree/strength/closeness/
  betweenness) correlate only weakly (mean rank-corr ~0.3–0.5, *negative* for dense graphs) with true causal
  influence (do-intervention ACE / KL effect) — picking an intervention target by centrality is **no better
  than random**. **The one exception is eigenvector centrality** (strong positive correlation across
  settings). Cause: undirecting a DAG loses direction and moralizes colliders (spurious edges).
- **→ Ash Nazg:** **don't treat high-centrality nodes as causally important.** Centrality is the cheap,
  free, emergent candidate index (kills the brute-force N² of which pairs to causal-test) — *not* the causal
  answer. Notably, **eigenvector centrality is the defensible one** — which is exactly the centrality the
  plan assigns to the lead-gen decoder (prestige/network-wealth). Closeness/betweenness are fine for
  *propagation distance / bottleneck* framing but must not be sold as causal effect.

## 3.4 The encoder = deviation forecasting (the JEPA/contrastive lane)

### ST-SSDL — arXiv:2510.04908 (self-supervised deviation learning)
- **Method.** Forecast **deviations from a learned historical baseline, not absolute levels.** (1) Anchor:
  retrieve the timestamp-aligned historical average (weekly prototype) for the current input. (2) Encode
  current and anchor with a shared encoder. (3) **Learnable prototype memory** (M prototypes = a discretized
  memory of typical patterns); attention selects top-1 (positive) and top-2 (negative). (4) **Deviation =
  latent distance ‖current − anchor‖**, approximated by prototype-space distance. (5) Forecast on an adaptive
  graph built from the combined representation. Two self-supervised losses: a **contrastive** (triplet,
  inter-prototype discriminability) and a **deviation** (prototype distances track physical deviation
  magnitude), plus MAE. Stop-gradient prevents collapse.
- **Why robust.** Anchoring removes the easy, high-autocorrelation, "popularity" periodic component so
  capacity goes to the *residual* signal (lower variance than predicting absolute levels); the discretized
  prototype memory routes normal vs anomalous conditions to different prototypes → distribution-shift
  handling without an explicit detector. **Ablation: the prototype discretization is the single biggest
  robustness lever** (bigger than the contrastive loss alone).
- **Failure modes.** Assumes periodicity (fails for non-periodic regimes); slow iterative backbone;
  sensitive to prototype count/dim; lazy-mode collapse without stop-gradient.
- **Baselines + metrics.** STGCN/DCRNN/GraphWaveNet/MTGNN/AGCRN/... + naive HI/GRU; MAE/RMSE/MAPE.
- **→ Ash Nazg:** the encoder must predict **deviation from each entity's own prototype/baseline, not
  absolute levels** — robust to the popularity/autocorrelation collapse we already hit ("predicting Trump
  trends"). The anchor-subtract-then-residual + learnable-prototype-memory pattern is directly transferable
  to a JEPA/contrastive encoder; benchmark it against persistence, or don't ship it.

---

# PART 4 — A ROBUST BLUEPRINT FOR ASH NAZG (proven patterns → our build)

Mapping the convergent patterns (C1–C8) and the methods onto FalkorDB + local models + the 5 phases of
`PLAN.md`, with explicit **ADOPT / BUILD / SKIP** calls and honest open risks. The throughline: **build the
ingestion engine as the spine; every analytical layer follows the same recipe — cheap candidate-gen →
ensemble-validated, confidence-scored, baseline-beating, deviation-based readout — with structural
provenance and governed writes.**

## 4.1 The spine (Phase 1 substrate) — what to ADOPT wholesale

**ADOPT — SpiderFoot's event-bus + thin collectors + declarative correlation, on FalkorDB.** A typed-event
bus where every event carries a parent-event pointer (structural provenance, C2); collectors are thin
(~40–200 LOC Rust wrappers / MCP tools, C-Maltego connector model); correlation/decoders are **declarative
rules over the store**, not code in the collectors (SpiderFoot YAML model). This is the proven OSINT fusion
architecture and matches the plan exactly.

**ADOPT — Recorded Future's two-graph split = our base-world / signal-layer.** Pre-materialize a stable
**ontology/base-world** graph (Wikidata, GLEIF/LEI registries, EDGAR, FRED, geography) and flow a volatile
**signal layer** (news/filings/econ-points/policy) over it, resolving to the same nodes. Reify events and
mentions as **nodes** (C1) — not bare edges — each carrying time, source, role.

**ADOPT — Graphiti's bitemporal four-timestamp edge + edge-invalidation-not-overwrite (C4).** Every
edge/claim carries `valid_at`/`invalid_at` (world time) and `created_at`/`expired_at` (ingest time). New
contradicting facts **close the old edge's validity window**, never delete it. This *is* the bitemporal
store + "claims not facts" the plan names, and it is the prerequisite for leakage-free point-in-time replay.
**ADOPT** the predefined-Cypher-not-LLM-query robustness rule too.

**ADOPT — Diffbot's linking-then-fusion split + permanent-ID anchoring (C3).** Resolution (which entity a
record refers to) is a separate stage from fusion (which value wins, by per-source truthiness weight).
Anchor entities to **permanent IDs** (GLEIF LEI, Wikidata QID) à la Kensho NERD. Measure overmerge/undermerge.

**ADOPT — Palantir's governed-action write path + lineage-coupled security (C7) for the airlock/WEAVER.**
Actions are the only write path and every write is logged; the LLM (WEAVER) *asks* to use ontology-bound
tools under constraints, auto-or-confirm, **stage-for-review** for anything ambiguous; markings/tenant
labels travel with lineage (so multi-tenant bank data isolation and "prove why this was flagged" are the
same mechanism). **ADOPT — Gotham reversible resolution** (winner-key bag) as the concrete model for
"vicinity not hard-merge": merges are reversible because each constituent keeps independent history.

## 4.2 The decoders (Phases 2 & 4) — BUILD on the methods

**BUILD — Phase 2 reverse-snowball lead-gen as robust link prediction.** Score = **local + global structural
proximity (the free/emergent closeness) × feature proximity (name+behavior vicinity), decoupled**
(arXiv:2310.00793), **degree-/TC-re-weighted** to kill the hub bias and diagnose silent-failure seeds under
graph growth (arXiv:2310.04612). Seed = client's known-good accounts; rank hidden structurally-similar
high-value nodes; **eigenvector centrality** is the defensible prestige signal here (Dablander-Hinne).
Validate as **lift over a structural-only baseline** (C8). NOT embedding-KNN alone.

**BUILD — Phase 4 causal / shock-propagation as the directional certifier.** **Bootstrapped PCMCI+ with
per-edge confidence** (Debeire-Runge) as the core robustness move; a **latent-confounder-aware orienter**
(RLCD / TS-ICD-style PAG) to answer the spurious-co-reporting worry; centrality as the cheap candidate index
that kills N², never the causal answer (Dablander-Hinne); **Hawkes only for the propagation step**, always vs
a persistence baseline. Validate with an **event-study abnormal-return backtest** (did flagged holdings
actually move) under **point-in-time replay**, **purged/combinatorial CV**, and **deflated-Sharpe / t≈3
multiple-testing correction** — log every trial. Needs Phase-1 per-entity time-series depth; cannot run on a
snapshot.

## 4.3 The encoder (Phase 3) — BUILD, but make it EARN its place

**BUILD — a deviation-predicting encoder (ST-SSDL pattern).** Predict **deviation from each entity's own
prototype/baseline, not absolute levels** (robust to the popularity/autocorrelation collapse we already
hit); learnable prototype memory + contrastive + deviation losses. The JEPA/next-latent idea is co-equal,
not central. **Gate:** it must beat persistence/moving-average and beat the static embedding maps on a
concrete decoder task, or it does not ship (C8).

## 4.4 Validation (Phase 5) — ADOPT the quant discipline wholesale

**ADOPT** the financial validation stack as the project's validation contract: **point-in-time / no-lookahead
replay** via the bitemporal graph; **event-study CAR** for shock-propagation; **purged + combinatorial CV**
for overlapping-label data; **deflated Sharpe / Probabilistic Sharpe + Harvey-Liu-Zhu t≈3** for
multiple-testing; **log every backtest run**. Window = [LLM-cutoff, now − effect-horizon]. Realized outcomes
= ground truth. **No decoder ships without beating its dumb baseline.**

## 4.5 Explicit SKIP calls

- **SKIP — a hand-built centrality module as the product.** Centrality is emergent/free from the graph (the
  user's own insight) and is a *candidate index*, not the causal answer (Dablander-Hinne). Don't build or
  sell it as the value; the ingestion engine is the value.
- **SKIP — GraphRAG's batch-rebuild static index as the live store.** Wrong for a continuously-updating
  engine (281 min/1M-token rebuilds). **Reserve** Leiden community-summarization for *periodic* global
  sensemaking ("what's happening in semiconductors this week") only; use Graphiti-style incremental updates +
  **label-propagation** communities for the live graph.
- **SKIP — trusting GDELT's own entities/tone, and trusting raw co-occurrence as relationships.** GDELT
  entities are high-recall/low-precision per-document mentions (~55% key accuracy, ~20% duplication, aggressive
  geocoding); use GDELT for **coverage/timing/the mention-network**, run our own GLiNER + resolution +
  emotion on fetched article text (the plan already says this — now justified).
- **SKIP — event-occurrence forecasting (the DHP/Hawkes/γ drift).** Predicting "what trends in the news
  next" is the explicitly-wrong goal. Repoint the propagation math to **shock-propagation-to-a-target-
  portfolio**, not event occurrence.
- **SKIP — translate-then-extract.** Recorded Future's per-language extraction caught signals English-only
  pipelines missed; prefer multilingual extraction (GLiNER2-multi) over translate-first where feasible.

## 4.6 Honest open risks

1. **Per-triple provenance granularity.** Even Diffbot keeps provenance at origin/entity granularity, not a
   clean per-individual-fact confidence scalar. Our PROV-O-on-every-edge ambition is *stronger* than what
   production systems actually ship — verify it is tractable at scale on FalkorDB before promising it.
2. **Historical depth is still the binding constraint.** The causal/propagation layer needs per-entity
   time-series (C4); the backfill failed (data is news-only, ~1 month). Until Phase 1 fixes depth (GDELT bulk
   co-mention history + GLiNER firehose for the recent window), nothing causal/closeness can be validated —
   regardless of method quality.
3. **Confidence-measure bias.** Bootstrap causal confidence is positively biased at mid-range frequencies
   (~40–60%, Debeire-Runge); don't over-trust mid-confidence edges. Corroboration across *independent
   sources* (C6) is a separate, complementary confidence axis — use both.
4. **Latent-confounder methods have hard identifiability limits.** RLCD fails on triangle/collider
   structures and latents with no observed descendant; TS-ICD needs stationarity/SVAR. Real economic graphs
   violate these. Treat causal *direction* as a confidence-scored hypothesis, never a certified fact —
   exactly the "candidate vs confirmed" split the plan already mandates.
5. **Entity-resolution errors poison everything downstream.** Overmerge inflates centrality/closeness;
   undermerge fragments the snowball. This is load-bearing and currently has neither blocking nor an eval
   harness. Build the cluster-precision/recall harness *before* trusting any decoder output.
6. **LLM extraction cost & determinism.** GraphRAG's 281-min/1M-token indexing is a warning. Prefer
   GLiNER2 (span-native, cheaper, more deterministic) over LLM extraction for the firehose; reserve the LLM
   for adjudicating the ambiguous (C5), per ComEM.

---

# Appendix — full source ledger (what was actually read)

**Local source (read directly):** `~/Downloads/spiderfoot/` — `sfscan.py`, `spiderfoot/plugin.py`,
`spiderfoot/correlation.py`, `correlations/multiple_malicious.yaml`, `correlations/outlier_country.yaml`.

**Palantir (read in full):** docs.palantir.com — architecture-center/ontology-system; object-backend/overview;
action-types/overview; action-types/function-actions-overview; data-lineage/overview;
foundry-branching/core-concepts; data-integration/branching; logic/overview (AIP Logic); agent-studio/tools;
gotham/api .../resolution/resolution-basics; security/overview; object-permissioning/object-security-policies;
time-series/time-series-overview. blog.palantir.com — "Connecting AI to Decisions with the Palantir Ontology."

**Recorded Future (read in full):** recordedfuture.com/blog/security-intelligence-engine;
recordedfuture.com/platform/intelligence-graph; arXiv:1402.2308 (Kallus, built on RF feed);
en.wikipedia.org/wiki/Recorded_Future; support.recordedfuture.com sandbox-scoring article.

**Maltego (read in full):** docs.maltego.com — Glossary; Standard Transforms intro; Building Integrations;
TRX Transform Library Guide; Composition/Composed Entities. maltego.com/blog Person-of-Interest OSINT
walkthrough.

**GraphRAG (read in full):** arXiv:2404.16130v2 (multiple passes); Microsoft Research GraphRAG launch blog.

**Graphiti / Zep (read in full):** arXiv:2501.13956 (full PDF); github.com/getzep/graphiti README.

**Diffbot (read in full):** blog.diffbot.com — approach-to-knowledge-graph; master-plan-part-one; glossary
entity-resolution / knowledge-fusion / record-linking. docs.diffbot.com — getting-started; ontology;
ont-all-entities; ont-organization; ont-person; ont-article. en.wikipedia.org/wiki/Diffbot.

**GDELT (read in full):** GKG 2.1 Codebook (PDF); Event 2.0 Codebook (PDF); blog.gdeltproject.org — GDELT 2.0
launch; GKG 2.0 introduction.

**Financial / quant (read in full):** en.wikipedia.org — Event_study, Deflated_Sharpe_ratio,
Purged_cross-validation; arXiv:2303.17564 (BloombergGPT). Snippet-only (WebFetch denied during research):
Kensho NERD docs (NER/NED scores, thresholds, JSON schema, context disambiguation); Bloomberg TREN/SPLC;
AlphaSense Smart Synonyms; Harvey-Liu-Zhu (t≈3); López de Prado GARP "10 reasons"; SPGISpeech (Kensho Scribe).

**Method papers (read in full):** arXiv:2310.00793 (three proximities); arXiv:2310.04612 (Topological
Concentration); arXiv:2405.16884 (ComEM); arXiv:2602.05708 (CE-RAG4EM); arXiv:2510.04908 (ST-SSDL);
arXiv:2306.08946 (Bagged-PCMCI+); arXiv:2312.11001 (RLCD); pmc.ncbi.nlm.nih.gov PMC6497646 (Dablander &
Hinne 2019). Snippet-only: arXiv:2306.00624 (TS-ICD — ICML PDF/HTML inaccessible; method from PMLR/Semantic
Scholar snippets).
