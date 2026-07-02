// DYNAMIC lens — Gemini defines a relationship grouping LIVE, the Qwen map provides the structure.
// You name a relationship ("supply chain", "care setting", "regulatory pathway") and Gemini groups
// the organisations along THAT dimension over the existing concept vocabulary. Honest split:
// Gemini draws the map (which clusters, what they mean); the data (org concepts) places each org.
// Gated + metered like the other billable Gemini paths.
import { geminiReady, geminiText } from "@/lib/gemini";
import { checkCode, gatewayMode } from "@/lib/codes";
import { readCookie } from "@/app/api/gate/route";
import { readFileSync } from "fs";
import { join } from "path";

type Node = { id: string; concepts: string[]; lenses?: Record<string, { deg?: number }> };
let GRAPH: { nodes: Node[]; edgesByLens: Record<string, { s: string; t: string }[]> } | null = null;
function graph() {
  if (!GRAPH) GRAPH = JSON.parse(readFileSync(join(process.cwd(), "public", "lifesci_graph_v3.json"), "utf8"));
  return GRAPH!;
}
const hash = (s: string) => { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return h; };

export async function POST(req: Request) {
  const code = decodeURIComponent(readCookie(req, "ash_code") || "");
  if (gatewayMode() && !checkCode(code, true)) return Response.json({ error: "access code required" }, { status: 401 });
  if (!geminiReady()) return Response.json({ error: "gemini not configured on server" }, { status: 503 });
  const { prompt } = await req.json().catch(() => ({ prompt: "" }));
  if (!prompt || !String(prompt).trim()) return Response.json({ error: "prompt required" }, { status: 400 });

  const g = graph();
  const freq: Record<string, number> = {};
  for (const n of g.nodes) for (const c of n.concepts) freq[c] = (freq[c] || 0) + 1;
  const vocab = Object.entries(freq).filter(([, d]) => d >= 8).sort((a, b) => b[1] - a[1]).slice(0, 150).map(([c]) => c);

  const out = await geminiText(
    `You organise in-vitro diagnostics organisations along ONE requested relationship dimension.\n` +
    `Use ONLY this concept vocabulary (verbatim): ${vocab.join(", ")}.\n` +
    `Relationship dimension requested: "${String(prompt).trim()}".\n` +
    `Return {"clusters":[{"label":"<=3 words","concepts":["6-12 concepts from the vocabulary that define this group along the dimension"]}]} ` +
    `with 5-7 mutually-distinct clusters that together span the dimension. JSON only, no prose.`,
    { json: true, timeoutMs: 22000 },
  );
  let clusters: { label: string; concepts: string[] }[] = [];
  const txt = (out || "").trim().replace(/^```(?:json)?\s*/i, "").replace(/```$/, "").trim();
  try {
    const parsed = JSON.parse(txt || "{}");
    const arr = Array.isArray(parsed) ? parsed : (parsed.clusters || []);
    clusters = arr.filter((c: { label?: string; concepts?: string[] }) => c.label && Array.isArray(c.concepts));
  } catch {}
  if (clusters.length < 2) return Response.json({ error: "Gemini could not build that lens — try rephrasing.", raw: txt.slice(0, 240) }, { status: 422 });

  const K = clusters.length;
  const cset = clusters.map(c => new Set(c.concepts));
  const cx = clusters.map((_, i) => 600 + 440 * Math.cos((2 * Math.PI * i) / K));
  const cy = clusters.map((_, i) => 390 + 300 * Math.sin((2 * Math.PI * i) / K));
  const nodes = g.nodes.map(n => {
    let best = 0, bi = -1;
    for (let i = 0; i < K; i++) { let s = 0; for (const c of n.concepts) if (cset[i].has(c)) s++; if (s > best) { best = s; bi = i; } }
    const ci = bi >= 0 ? bi : K; // K = "other" bucket, parked at center
    const ang = ((hash(n.id) % 628) / 100);
    const r = (bi >= 0 ? 36 : 70) + (best >= 0 ? (hash(n.id + "r") % 60) : 30);
    const ox = bi >= 0 ? cx[bi] : 600, oy = bi >= 0 ? cy[bi] : 390;
    return { id: n.id, community: ci, clabel: bi >= 0 ? clusters[bi].label : "other",
      deg: n.lenses?.research?.deg ?? 4,
      x: Math.round((ox + Math.cos(ang) * r) * 10) / 10, y: Math.round((oy + Math.sin(ang) * r) * 10) / 10 };
  });
  const comm: Record<string, number> = Object.fromEntries(nodes.map(n => [n.id, n.community]));
  const edges = (g.edgesByLens.research || []).filter(e => comm[e.s] === comm[e.t] && comm[e.s] < K).slice(0, 6000);
  return Response.json({ prompt: String(prompt).trim(), clusters: clusters.map((c, i) => ({ label: c.label, community: i })), nodes, edges });
}
