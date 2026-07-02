"use client";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import DemandMap, { type MapNode } from "@/components/DemandMap";
import OntologyGraph from "@/components/OntologyGraph";

type Nbr = { id: string; score: number };
type Ev = { title: string; id: string; topic: string };
type LensView = { community: number; clabel: string; x: number; y: number; deg: number };
type Org = { id: string; label: string; type: string; country: string; concepts: string[]; evidence: Ev[]; topics: string[]; oaid: string; neighbors: Nbr[]; lenses: Record<string, LensView> };
type Graph = { nodes: Org[]; edgesByLens: Record<string,{s:string;t:string}[]>; lenses: string[]; totals: { organisations: number; companies: number }; proof: Record<string,[number,number]> };
type Effect = { event: string; p: number; chain: { segment: string; sign: string; order: number; why: string }[] };
type Subfield = { field: string; n_orgs: number; concepts: { concept: string; orgs: number }[] };
type Onto = { tree: Subfield[]; concept_subfield: Record<string,string> };

const TYPE_LABEL: Record<string,string> = { company:"Company", facility:"Lab / facility", healthcare:"Hospital / clinic", education:"Research", government:"Government", nonprofit:"Non-profit" };
const TYPE_COLOR: Record<string,string> = { company:"#0e7490", facility:"#4f46e5", healthcare:"#be123c", education:"#b45309", government:"#475569", nonprofit:"#15803d" };
const PETROL = "#0e7490";
const LENS_LABEL: Record<string,string> = { research:"Research profile", method:"Assay technology", disease:"Disease & target", domain:"Bioproteomics domain" };
const SEED_HINTS = ["Siemens Healthineers","Sysmex","Werfen","Stago","bioMérieux","Ortho Clinical","Roche Diagnostics","Abbott","Quidel"];
type Tab = "candidates" | "map" | "ontology" | "effects";

export default function Discovery() {
  const [g, setG] = useState<Graph | null>(null);
  const [fx, setFx] = useState<Effect[]>([]);
  const [onto, setOnto] = useState<Onto | null>(null);
  const [seeds, setSeeds] = useState<string[]>([]);
  const [typeF, setTypeF] = useState<"company"|"labs"|"all">("company");
  const [q, setQ] = useState(""); const [addQ, setAddQ] = useState("");
  const [concept, setConcept] = useState<string | null>(null);
  const [expand, setExpand] = useState<string | null>(null);
  const [sel, setSel] = useState<Org | null>(null);
  const [tab, setTab] = useState<Tab>("candidates");
  const [evi, setEvi] = useState(0);
  const [lens, setLens] = useState("research");
  const [dyn, setDyn] = useState<{prompt:string;clusters:{label:string;community:number}[];nodes:(MapNode & {x:number;y:number})[];edges:{s:string;t:string}[]}|null>(null);
  const [lensInput, setLensInput] = useState(""); const [lensBusy, setLensBusy] = useState(false); const [lensErr, setLensErr] = useState<string|null>(null);
  const [info, setInfo] = useState<{description:string|null;source:string|null}|null>(null);
  const [infoLoading, setInfoLoading] = useState(false);
  const [gate, setGate] = useState<{gatewayMode:boolean;authed:boolean}|null>(null);

  useEffect(()=>{ fetch("/api/gate").then(r=>r.json()).then(setGate).catch(()=>setGate({gatewayMode:false,authed:true})); },[]);
  useEffect(() => {
    fetch("/lifesci_graph_v3.json").then(r=>r.json()).then((d:Graph)=>{ setG(d);
      const def = SEED_HINTS.map(h => d.nodes.find(n=>n.label.includes(h))?.id).filter(Boolean).slice(0,6) as string[];
      setSeeds(def.length ? def : d.nodes.filter(n=>n.type==="company").slice(0,6).map(n=>n.id)); }).catch(()=>{});
    fetch("/api/effects").then(r=>r.json()).then(d=>setFx(d.effects||[])).catch(()=>fetch("/effects.json").then(r=>r.json()).then(setFx).catch(()=>{}));
    fetch("/ontology.json").then(r=>r.json()).then(setOnto).catch(()=>{});
  }, []);
  useEffect(()=>{ if(!sel){setInfo(null);return;} setInfo(null); setInfoLoading(true);
    fetch(`/api/company?name=${encodeURIComponent(sel.label)}`).then(r=>r.json()).then(setInfo).catch(()=>setInfo({description:null,source:null})).finally(()=>setInfoLoading(false)); },[sel]);

  const byId = useMemo(()=> g ? Object.fromEntries(g.nodes.map(n=>[n.id,n])) : {}, [g]);
  const lv = (n:Org)=> n.lenses[lens] ?? n.lenses["research"];
  const dynClab = useMemo<Record<string,string>>(()=> dyn ? Object.fromEntries(dyn.nodes.map(n=>[n.id,(n as {clabel?:string}).clabel||"—"])) : {}, [dyn]);
  const clabelOf = (o:Org)=> lens==="dyn" ? (dynClab[o.id] ?? "—") : (lv(o)?.clabel ?? "—");
  async function buildLens(p:string){ setLensBusy(true); setLensErr(null);
    try{ const r=await fetch("/api/lens",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({prompt:p})});
      const d=await r.json(); if(!r.ok) setLensErr(d.error||"could not build lens"); else { setDyn(d); setLens("dyn"); setTab("map"); setLensInput(""); } }
    catch{ setLensErr("network error"); } finally{ setLensBusy(false); } }
  const seedConcepts = useMemo(()=> new Set(seeds.flatMap(id=> byId[id]?.concepts ?? [])), [seeds, byId]);

  const candidates = useMemo(() => {
    if (!g) return [];
    const acc: Record<string,{score:number;n:number}> = {};
    for (const id of seeds) for (const nb of (byId[id]?.neighbors ?? [])) { (acc[nb.id] ??= {score:0,n:0}); acc[nb.id].score += nb.score; acc[nb.id].n++; }
    return Object.entries(acc).filter(([id])=>!seeds.includes(id)).map(([id,v])=>{ const o=byId[id]; if(!o) return null;
        return { o, score:v.score, n:v.n, shared:o.concepts.filter(c=>seedConcepts.has(c)) }; })
      .filter(Boolean as any).map(x=>x as {o:Org;score:number;n:number;shared:string[]})
      .filter(x=> typeF==="all" || (typeF==="company"? x.o.type==="company" : (x.o.type==="company"||x.o.type==="facility")))
      .filter(x=> !concept || x.o.concepts.includes(concept))
      .filter(x=> !q || x.o.label.toLowerCase().includes(q.toLowerCase()))
      .sort((a,b)=> b.n-a.n || b.score-a.score);
  }, [g, seeds, byId, seedConcepts, typeF, concept, q]);

  const proofX = useMemo(()=> g?.proof?.["100"] ? Math.round(g.proof["100"][0]/Math.max(0.001,g.proof["100"][1])) : 0, [g]);
  const ev = fx[evi];
  const mapNodes = useMemo(()=> {
    if(!g) return [] as (Org & LensView)[];
    if(lens==="dyn" && dyn) return dyn.nodes.map(n=>({...(byId[n.id]||{}), ...n})) as unknown as (Org & LensView)[];
    // drop the few degree-0 orgs that have no layout in this lens (would render as NaN circles)
    return g.nodes.map(n=>({...n, ...lv(n)})).filter(n=> Number.isFinite((n as {x?:number}).x) && Number.isFinite((n as {y?:number}).y)) as (Org & LensView)[];
  }, [g, lens, dyn, byId]);
  const mapEdges = useMemo(()=> lens==="dyn" && dyn ? dyn.edges : (g?.edgesByLens[lens] ?? []), [g, lens, dyn]);
  const highlight = useMemo(()=> { if(!g) return [];
    if (tab==="effects" && ev) { const keys=ev.chain.map(c=>c.segment.toLowerCase().split(/[ (]/)[0]); return g.nodes.filter(n=>n.concepts.some(c=>keys.some(k=>c.toLowerCase().includes(k)))).map(n=>n.id); }
    if (concept) return g.nodes.filter(n=>n.concepts.includes(concept)).map(n=>n.id);
    return [...seeds, ...candidates.slice(0,30).map(x=>x.o.id)];
  }, [g, tab, ev, concept, seeds, candidates]);

  if (!gate) return <div className="grid min-h-screen place-items-center bg-slate-50 text-sm text-slate-400">…</div>;
  if (gate.gatewayMode && !gate.authed) return <GateScreen onOk={()=>setGate({gatewayMode:true,authed:true})} />;

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-800">
      <aside className="sticky top-0 flex h-screen w-[262px] shrink-0 flex-col gap-4 overflow-y-auto border-r border-slate-200 bg-white p-4">
        <div><div className="mb-1.5 h-[3px] w-9 rounded" style={{background:PETROL}}/><div className="text-[15px] font-semibold leading-tight">Market &amp; Customer<br/>Discovery</div><div className="mt-1 text-[11px] text-slate-500">Siemens Healthineers · Specialty Lab Solutions</div></div>
        <div>
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">Seed: your customers / accounts</div>
          <div className="mb-2 flex flex-wrap gap-1">{seeds.map(id=>(<span key={id} className="flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] text-white" style={{background:PETROL}}>{byId[id]?.label?.slice(0,22)}<button onClick={()=>setSeeds(s=>s.filter(x=>x!==id))} className="opacity-70 hover:opacity-100">×</button></span>))}</div>
          <input value={addQ} onChange={e=>setAddQ(e.target.value)} placeholder="add a seed org…" className="w-full rounded border border-slate-200 px-2 py-1 text-xs outline-none focus:border-slate-400"/>
          {addQ.length>1 && g && (<div className="mt-1 max-h-36 overflow-y-auto rounded border border-slate-100">{g.nodes.filter(n=>n.label.toLowerCase().includes(addQ.toLowerCase())&&!seeds.includes(n.id)).slice(0,8).map(n=>(<button key={n.id} onClick={()=>{setSeeds(s=>[...s,n.id]);setAddQ("");}} className="block w-full px-2 py-1 text-left text-[11px] hover:bg-slate-50">{n.label} <span className="text-slate-400">{n.type}</span></button>))}</div>)}
        </div>
        <div>
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">Bioproteomics ontology</div>
          <div className="space-y-0.5">{onto?.tree.map(b=>(<div key={b.field}>
            <button onClick={()=>setExpand(e=>e===b.field?null:b.field)} className="flex w-full items-center gap-1.5 rounded px-1.5 py-1 text-left text-[12px] hover:bg-slate-50"><span className="text-slate-400">{expand===b.field?"▾":"▸"}</span><span className="flex-1 font-medium text-slate-700">{b.field}</span><span className="text-[10px] text-slate-400">{b.n_orgs}</span></button>
            {expand===b.field && <div className="ml-4 mb-1 space-y-0.5">{b.concepts.map(c=>(<button key={c.concept} onClick={()=>setConcept(concept===c.concept?null:c.concept)} className={`flex w-full items-center gap-1 rounded px-1.5 py-0.5 text-left text-[11px] ${concept===c.concept?"bg-cyan-100 text-cyan-900":"text-slate-500 hover:bg-slate-50"}`}><span className="flex-1 truncate">{c.concept}</span><span className="text-[10px] text-slate-400">{c.orgs}</span></button>))}</div>}
          </div>))}</div>
        </div>
        <div><div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-400">Show</div>
          <div className="flex flex-col gap-1">{([["company","Companies (customers)"],["labs","+ Labs & facilities"],["all","All organisations"]] as const).map(([v,l])=>(<button key={v} onClick={()=>setTypeF(v)} className={`rounded px-2 py-1 text-left text-xs ${typeF===v?"text-white":"text-slate-600 hover:bg-slate-100"}`} style={typeF===v?{background:PETROL}:{}}>{l}</button>))}</div></div>
        <div className="rounded-lg border border-cyan-100 bg-cyan-50/60 p-2.5 text-[11px] text-cyan-900"><b>Validated.</b> Hide known customers → recovered <b>{proofX}×</b> better than random (recall@100). On-prem Qwen embeddings.</div>
        <div className="mt-auto border-t border-slate-100 pt-3 text-[11px] leading-relaxed text-slate-400">data: OpenAlex · {g?.totals.organisations ?? "…"} orgs · sourced</div>
      </aside>

      <main className="flex-1 overflow-x-hidden p-6">
        <div className="mb-5 grid grid-cols-2 gap-4 md:grid-cols-4">
          <Kpi n={g?.totals.organisations ?? 0} l="Organisations mapped" />
          <Kpi n={g?.lenses.length ?? 0} l="Relationship lenses" accent />
          <Kpi n={candidates.length} l="Candidate customers" accent />
          <Kpi n={`${proofX}×`} l="vs random (recall@100)" />
        </div>
        <div className="mb-4 flex items-center gap-1 border-b border-slate-200">
          {([["candidates","Candidates"],["map","Demand Map"],["ontology","Ontology"],["effects","Effects · news causality"]] as const).map(([v,l])=>(<button key={v} onClick={()=>setTab(v)} className={`-mb-px border-b-2 px-4 py-2 text-sm font-medium ${tab===v?"":"border-transparent text-slate-400 hover:text-slate-600"}`} style={tab===v?{borderColor:PETROL,color:"#0f172a"}:{}}>{l}</button>))}
          {concept && <span className="ml-3 text-xs text-slate-500">ontology: <b className="text-cyan-800">{concept}</b> <button onClick={()=>setConcept(null)} className="ml-1 text-cyan-700 underline">clear</button></span>}
          {tab==="candidates" && <input value={q} onChange={e=>setQ(e.target.value)} placeholder="search…" className="ml-auto w-40 rounded border border-slate-200 px-2 py-1 text-xs outline-none focus:border-slate-400"/>}
        </div>

        {tab==="candidates" && (
          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white"><div className="max-h-[600px] overflow-y-auto">
            <table className="w-full text-sm"><thead className="sticky top-0 bg-white"><tr className="border-b border-slate-200 text-[11px] uppercase tracking-wide text-slate-400"><th className="px-4 py-2 text-left font-semibold">Lookalike organisation</th><th className="px-2 py-2 text-left font-semibold">Type</th><th className="px-2 py-2 text-left font-semibold">Cluster</th><th className="px-4 py-2 text-left font-semibold" style={{width:"34%"}}>Connected via · evidence</th></tr></thead>
            <tbody>{candidates.slice(0,120).map(({o,shared})=>(<tr key={o.id} onClick={()=>setSel(o)} className="cursor-pointer border-b border-slate-50 hover:bg-cyan-50/40">
              <td className="px-4 py-2.5"><div className="font-medium">{o.label}</div><div className="text-[11px] text-slate-400">{o.country}</div></td>
              <td className="px-2 py-2.5"><span className="rounded px-1.5 py-0.5 text-[11px] font-medium text-white" style={{background:TYPE_COLOR[o.type]||"#64748b"}}>{TYPE_LABEL[o.type]||o.type}</span></td>
              <td className="px-2 py-2.5 text-xs text-slate-500">{clabelOf(o)}</td>
              <td className="px-4 py-2.5"><div className="mb-1 flex flex-wrap gap-1">{(shared.length?shared:o.concepts).slice(0,3).map(t=><span key={t} className="rounded bg-cyan-50 px-1.5 py-0.5 text-[10px] text-cyan-800">{t}</span>)}</div><div className="text-[11px] text-slate-400">{o.evidence[0]?.title?.slice(0,72) ?? "—"}</div></td></tr>))}
              {candidates.length===0 && <tr><td colSpan={4} className="px-4 py-10 text-center text-slate-400">add a seed customer to discover lookalikes</td></tr>}
            </tbody></table></div></section>)}

        {tab==="map" && g && (<section className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs">
            <span className="mr-1 font-medium text-slate-500">Qwen lenses:</span>
            {g.lenses.map(ln=>(<button key={ln} onClick={()=>setLens(ln)} className={`rounded px-2.5 py-1 ${lens===ln?"text-white":"text-slate-500 hover:bg-slate-100"}`} style={lens===ln?{background:PETROL}:{}}>{LENS_LABEL[ln]||ln}</button>))}
            {dyn && <button onClick={()=>setLens("dyn")} className={`rounded px-2.5 py-1 ${lens==="dyn"?"text-white":"text-cyan-700 hover:bg-cyan-50"}`} style={lens==="dyn"?{background:PETROL}:{}}>✦ {dyn.prompt}</button>}
          </div>
          <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs">
            <span className="mr-1 font-medium text-cyan-700">live lens (Gemini):</span>
            {["Supply chain & manufacturing","Care setting / buyer","Regulatory pathway","Biomarker class","Sample / specimen"].map(p=>(
              <button key={p} disabled={lensBusy} onClick={()=>buildLens(p)} className="rounded-full border border-cyan-200 px-2.5 py-1 text-cyan-800 hover:bg-cyan-50 disabled:opacity-50">{p}</button>))}
            <form onSubmit={e=>{e.preventDefault(); if(lensInput.trim())buildLens(lensInput.trim());}} className="flex items-center gap-1">
              <input value={lensInput} onChange={e=>setLensInput(e.target.value)} placeholder="describe a lens…" className="w-44 rounded border border-slate-200 px-2 py-1 outline-none focus:border-cyan-600"/>
              <button disabled={lensBusy} className="rounded px-2.5 py-1 font-medium text-white disabled:opacity-50" style={{background:PETROL}}>{lensBusy?"building…":"build"}</button>
            </form>
            {lensErr && <span className="text-rose-600">{lensErr}</span>}
            <span className="ml-auto text-slate-400">Gemini groups the orgs live · map morphs</span>
          </div>
          <DemandMap nodes={mapNodes} edges={mapEdges} highlight={highlight} onSelect={(n)=>setSel(byId[n.id] as Org)} /></section>)}

        {tab==="ontology" && onto && (<section className="rounded-xl border border-slate-200 bg-white p-3">
          <OntologyGraph tree={onto.tree} active={concept} onConcept={(c)=>{setConcept(c);setTab("candidates");}} />
        </section>)}

        {tab==="effects" && (<section className="grid gap-4 lg:grid-cols-[300px_1fr]">
          <div className="space-y-2">{fx.map((e,i)=>(<button key={i} onClick={()=>setEvi(i)} className={`w-full rounded-xl border p-3 text-left text-sm ${evi===i?"border-cyan-500 bg-white shadow-sm":"border-slate-200 bg-white hover:border-cyan-300"}`}><div className="font-medium leading-snug">{e.event}</div><div className="mt-1 text-xs text-slate-400">likelihood {Math.round(e.p*100)}%</div></button>))}<p className="px-1 pt-1 text-[11px] text-slate-400">An event propagates through the market graph — 1st → 2nd → 3rd order. Affected markets highlight on the Demand Map.</p></div>
          <div className="rounded-xl border border-slate-200 bg-white p-5">{ev && (<><div className="mb-1 text-base font-semibold">{ev.event}</div><div className="mb-4 text-xs text-slate-400">likelihood {Math.round(ev.p*100)}% · causal chain through your markets</div>
            <div className="space-y-2">{ev.chain.sort((a,b)=>a.order-b.order).map((s,i)=>(<div key={i} className="flex items-start gap-3"><span className="mt-0.5 w-12 shrink-0 text-[11px] font-semibold uppercase text-slate-400">{["1st","2nd","3rd"][s.order-1]||s.order}</span><span className="w-6 text-center text-lg font-bold leading-none" style={{color:s.sign==="+"?"#15803d":"#be123c"}}>{s.sign==="+"?"▲":"▼"}</span><div><span className="font-medium">{s.segment}</span> demand {s.sign==="+"?"rises":"falls"}<div className="text-xs text-slate-500">{s.why}</div></div></div>))}</div>
            <div className="mt-5 border-t border-slate-100 pt-3 text-xs text-slate-500">→ customers in the <b style={{color:"#15803d"}}>rising</b> markets are the ones to pursue. Open the <button onClick={()=>setTab("map")} className="text-cyan-700 underline">Demand Map</button>.</div></>)}</div>
        </section>)}
      </main>

      {sel && (<div className="sticky top-0 h-screen w-[340px] shrink-0 overflow-y-auto border-l border-slate-200 bg-white p-6">
        <button onClick={()=>setSel(null)} className="mb-3 text-xs text-slate-400 hover:text-slate-700">✕ close</button>
        <div className="mb-1 text-lg font-semibold leading-tight">{sel.label}</div>
        <div className="mb-4 flex flex-wrap items-center gap-2 text-xs text-slate-500"><span className="rounded px-1.5 py-0.5 text-white" style={{background:TYPE_COLOR[sel.type]||"#64748b"}}>{TYPE_LABEL[sel.type]||sel.type}</span>{sel.country} · {clabelOf(sel)}</div>
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">About <span className="text-cyan-600">· live</span></div>
        <p className="mb-4 text-sm leading-relaxed text-slate-600">{infoLoading? <span className="text-slate-400">fetching real-time company info…</span> : (info?.description ?? <span className="text-slate-400">no public profile found</span>)}{info?.source && <> <a href={`https://${info.source}`} target="_blank" rel="noreferrer" className="text-xs text-cyan-700 underline">{info.source} ↗</a></>}</p>
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">Connected via</div>
        <div className="mb-4 flex flex-wrap gap-1">{sel.concepts.slice(0,8).map(c=><span key={c} className={`rounded px-1.5 py-0.5 text-[11px] ${seedConcepts.has(c)?"bg-cyan-100 text-cyan-800":"bg-slate-100 text-slate-500"}`}>{c}</span>)}</div>
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">Evidence</div>
        <div className="mb-4 space-y-1.5">{sel.evidence.map((e,i)=>(<a key={i} href={e.id} target="_blank" rel="noreferrer" className="block text-xs text-slate-600 hover:text-cyan-700"><span className="text-cyan-700">↗</span> {e.title}</a>))}{sel.evidence.length===0 && <span className="text-xs text-slate-400">—</span>}</div>
        <a href={sel.oaid} target="_blank" rel="noreferrer" className="text-xs text-cyan-700 underline">profile: OpenAlex ↗</a></div>)}
    </div>
  );
}
function Kpi({n,l,accent}:{n:number|string;l:string;accent?:boolean}) {
  return (<div className="rounded-xl border border-slate-200 bg-white p-4"><div className="text-2xl font-semibold tabular-nums" style={accent?{color:PETROL}:{}}>{typeof n==="number"?n.toLocaleString():n}</div><div className="mt-0.5 text-xs text-slate-500">{l}</div></div>);
}
function GateScreen({onOk}:{onOk:()=>void}) {
  const [code,setCode]=useState(""); const [err,setErr]=useState<string|null>(null); const [busy,setBusy]=useState(false);
  async function submit(e:FormEvent){ e.preventDefault(); if(!code.trim())return; setBusy(true); setErr(null);
    const r=await fetch("/api/gate",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({code:code.trim()})});
    const d=await r.json().catch(()=>({ok:false})); setBusy(false);
    if(d.ok) onOk(); else setErr(d.error||"Access code invalid, expired, or revoked."); }
  return (
    <div className="grid min-h-screen place-items-center bg-slate-50 px-4 text-slate-800">
      <form onSubmit={submit} className="w-full max-w-sm rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
        <div className="mb-1.5 h-[3px] w-9 rounded" style={{background:PETROL}}/>
        <div className="text-[17px] font-semibold leading-tight">Market &amp; Customer Discovery</div>
        <div className="mt-1 mb-5 text-[12px] text-slate-500">Siemens Healthineers · Specialty Lab Solutions — private preview</div>
        <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-400">Access code</label>
        <input autoFocus value={code} onChange={e=>setCode(e.target.value)} placeholder="SIEMENS-XXXX-XXXX"
          className="w-full rounded-lg border border-slate-200 px-3 py-2 font-mono text-sm tracking-wide outline-none focus:border-cyan-600"/>
        {err && <div className="mt-2 text-[12px] text-rose-600">{err}</div>}
        <button disabled={busy} className="mt-4 w-full rounded-lg py-2 text-sm font-medium text-white disabled:opacity-60" style={{background:PETROL}}>{busy?"Verifying…":"Enter"}</button>
        <p className="mt-4 text-[11px] leading-relaxed text-slate-400">Your code is private and revocable. Models run on our infrastructure — no key or customer data is exposed.</p>
      </form>
    </div>
  );
}
