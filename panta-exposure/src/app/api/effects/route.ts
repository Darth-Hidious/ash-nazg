// LIVE effects — the news-causality chains regenerate via Gemini (grounded in the real market
// segments present in the data) instead of being a static file. Cached 30 min so it feels live
// without re-billing every request. Falls back to the bundled effects.json when Gemini is off.
import { geminiReady, geminiText } from "@/lib/gemini";
import { readFileSync } from "fs";
import { join } from "path";

type Graph = { nodes: { concepts: string[] }[] };
let GRAPH: Graph | null = null;
function graph() { if (!GRAPH) GRAPH = JSON.parse(readFileSync(join(process.cwd(), "public", "lifesci_graph_v3.json"), "utf8")); return GRAPH!; }
type Effect = { event: string; p: number; chain: { segment: string; sign: string; order: number; why: string }[] };
let CACHE: { ts: number; effects: Effect[] } | null = null;
const TTL = 30 * 60 * 1000;
const staticFallback = () => { try { return JSON.parse(readFileSync(join(process.cwd(), "public", "effects.json"), "utf8")); } catch { return []; } };

export async function GET() {
  if (CACHE && Date.now() - CACHE.ts < TTL) return Response.json({ effects: CACHE.effects, generatedAt: CACHE.ts, live: true });
  if (!geminiReady()) return Response.json({ effects: staticFallback(), generatedAt: null, live: false });

  const g = graph();
  const freq: Record<string, number> = {};
  for (const n of g.nodes) for (const c of n.concepts) freq[c] = (freq[c] || 0) + 1;
  const N = g.nodes.length;
  const segs = Object.entries(freq).filter(([, d]) => d >= 0.02 * N && d <= 0.5 * N).sort((a, b) => b[1] - a[1]).slice(0, 44).map(([c]) => c);

  const out = await geminiText(
    `You generate near-term market-event causal chains for in-vitro diagnostics demand ` +
    `(hemostasis, immunoassay, infectious disease, oncology, point-of-care).\n` +
    `Use ONLY these market segments verbatim: ${segs.join(", ")}.\n` +
    `Return {"effects":[{"event":"one concrete near-term sentence (regulatory change, outbreak, reagent shortage, ` +
    `guideline update, reimbursement shift, or technology breakthrough)","p":0.2-0.7,` +
    `"chain":[{"segment":"<from list>","sign":"+|-","order":1|2|3,"why":"short clause"}]}]} ` +
    `with EXACTLY 4 events; each chain 4-5 steps with >=1 second-order, >=1 third-order, >=1 negative sign. JSON only.`,
    { json: true, timeoutMs: 25000 },
  );
  let effects: Effect[] = [];
  try {
    const txt = (out || "{}").trim().replace(/^```(?:json)?\s*/i, "").replace(/```$/, "").trim();
    const parsed = JSON.parse(txt);
    const arr = Array.isArray(parsed) ? parsed : (parsed.effects || []);
    const segset = new Set(segs);
    effects = arr.map((e: Effect) => ({
      event: String(e.event), p: Math.round((+e.p || 0.4) * 100) / 100,
      chain: (e.chain || []).filter(s => segset.has(s.segment) && ["+", "-"].includes(s.sign) && [1, 2, 3].includes(s.order)),
    })).filter((e: Effect) => e.chain.length >= 3);
  } catch {}
  if (effects.length < 2) return Response.json({ effects: staticFallback(), generatedAt: null, live: false });
  CACHE = { ts: Date.now(), effects };
  return Response.json({ effects, generatedAt: CACHE.ts, live: true });
}
