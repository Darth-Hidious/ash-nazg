// Live company info — real-time web fetch so the customer profile isn't empty.
// Keyless path: Wikidata + DuckDuckGo. When GEMINI_API_KEY is set, Gemini refines that grounded
// snippet into a crisp IVD-relevant profile (it never invents facts — only reshapes what we fetched).
import { geminiReady, geminiText } from "@/lib/gemini";
import { checkCode, gatewayMode } from "@/lib/codes";
import { readCookie } from "@/app/api/gate/route";
const HDRS = { "user-agent": "ash-nazg-discovery/1.0" };

// Bias the Wikidata pick toward the *company*, not a same-named town/river/person.
const GOOD = ["compan","manufactur","corporat","diagnostic","medical","health","biotech","pharmaceutic","laborator","technolog","instrument","reagent","device","enterprise","business","brand","subsidiary","multinational","firm"];
const BAD  = ["municipalit","town","village","commune","river","mountain","valley","hamlet","settlement","given name","family name","surname","footballer","singer","album","genus","species"];
function scoreHit(desc: string): number {
  const d = desc.toLowerCase();
  return GOOD.reduce((s,k)=> s + (d.includes(k) ? 2 : 0), 0) - BAD.reduce((s,k)=> s + (d.includes(k) ? 3 : 0), 0);
}

async function lookup(name: string): Promise<{ description: string; source: string } | null> {
  try {
    const wd = await fetch(`https://www.wikidata.org/w/api.php?action=wbsearchentities&search=${encodeURIComponent(name)}&language=en&format=json&limit=8`, { headers: HDRS, signal: AbortSignal.timeout(8000) });
    const j = await wd.json();
    const hits = (j?.search ?? []).filter((h: { description?: string }) => h?.description);
    if (hits.length) {
      // only trust Wikidata when a hit looks company-like; otherwise fall through to web search
      // (e.g. "Stago" → "genus of reptiles" on Wikidata, but the right company on the web)
      const ranked = hits.map((h: { label?: string; description: string }) => ({ h, s: scoreHit(h.description) })).sort((a: {s:number}, b: {s:number}) => b.s - a.s);
      if (ranked[0].s > 0) { const best = ranked[0].h; return { description: best.label ? `${best.label} — ${best.description}` : best.description, source: "wikidata.org" }; }
    }
  } catch {}
  try {
    const dd = await fetch(`https://html.duckduckgo.com/html/?q=${encodeURIComponent(name + " company diagnostics")}`, { headers: HDRS, signal: AbortSignal.timeout(9000) });
    const html = await dd.text();
    const m = html.match(/result__snippet[^>]*>([\s\S]*?)<\/a>/);
    if (m) {
      const t = m[1].replace(/<[^>]+>/g, "").replace(/&[a-z]+;/g, " ").trim();
      if (t.length > 20) return { description: t.slice(0, 320), source: "duckduckgo.com" };
    }
  } catch {}
  return null;
}

export async function GET(req: Request) {
  const raw = new URL(req.url).searchParams.get("name") || "";
  const name = raw.replace(/\s*\([^)]*\)\s*$/, "").trim();   // strip trailing "(Country)"
  if (!name) return Response.json({ error: "name required" }, { status: 400 });
  const r = await lookup(name);

  // Gateway: the Gemini step (the billable action) needs a valid, non-revoked access code.
  // The keyless Wikidata/DDG profile still returns, so the dashboard degrades gracefully.
  const codeOk = !gatewayMode() || !!checkCode(decodeURIComponent(readCookie(req, "ash_code") || ""), true);

  // Gemini refinement — grounded by the fetched snippet so it cannot fabricate; skipped if no key / no code.
  if (r && codeOk && geminiReady()) {
    const refined = await geminiText(
      `You are profiling an organisation for a diagnostics sales team (Siemens Healthineers Specialty Lab Solutions — hemostasis and immunoassay reagents).\n` +
      `Organisation: "${name}".\nKnown fact (may be partial): "${r.description}".\n` +
      `Write 1-2 sentences: what it is/does and its relevance to in-vitro diagnostics or lab reagents. ` +
      `Use only the known fact plus widely-established public knowledge. Do NOT invent specifics — no figures, ` +
      `no unverifiable claims. If little is known, say so briefly. Plain text, no preamble.`,
      { timeoutMs: 12000 },
    );
    if (refined) return Response.json({ name, description: refined, source: `${r.source} · refined by Gemini` });
  }
  return Response.json({ name, description: r?.description ?? null, source: r?.source ?? null });
}
