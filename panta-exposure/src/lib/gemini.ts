// Minimal Gemini (Google Generative Language API) client.
// Returns null when no key is set or on any error, so every call site degrades gracefully to its
// keyless path. Used ONLY for public-company enrichment text and news-effect narration — the org
// embeddings stay on-prem (Qwen). No client/customer data is sent here, only public company names.
const KEY = process.env.GEMINI_API_KEY;
const MODEL = process.env.GEMINI_MODEL || "gemini-2.5-flash";

export function geminiReady() { return !!KEY; }

export async function geminiText(prompt: string, opts?: { json?: boolean; timeoutMs?: number }): Promise<string | null> {
  if (!KEY) return null;
  try {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent?key=${KEY}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        contents: [{ parts: [{ text: prompt }] }],
        generationConfig: {
          temperature: 0.4,
          // 2.5/3.x flash are *thinking* models — without this the thinking tokens can starve a
          // JSON response, leaving the output empty/truncated. Disable thinking for structured calls.
          ...(opts?.json ? { responseMimeType: "application/json", maxOutputTokens: 2048, thinkingConfig: { thinkingBudget: 0 } } : {}),
        },
      }),
      signal: AbortSignal.timeout(opts?.timeoutMs ?? 15000),
    });
    if (!r.ok) return null;
    const d = await r.json();
    const t = (d?.candidates?.[0]?.content?.parts ?? []).map((p: { text?: string }) => p.text || "").join("").trim();
    return t || null;
  } catch { return null; }
}
