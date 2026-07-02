// Revocable access codes — the "API, but not API" gateway (ported from ABICOR config.py).
// The real GEMINI_API_KEY lives only in the server .env and is NEVER sent to a browser.
// Clients hold a revocable code (SIEMENS-1A2B-3C4D); only its sha256 hash is stored on disk.
// Gateway mode turns on automatically the moment any code exists (or REQUIRE_ACCESS_CODE=1);
// with no codes the app stays open (local dev / self-hosting). NODE-ONLY: uses fs + crypto.
import { createHash } from "crypto";
import { readFileSync, writeFileSync, existsSync } from "fs";
import { join } from "path";

const DATA_DIR = process.env.DATA_DIR || process.cwd();
const CODES_PATH = join(DATA_DIR, "access_codes.json");   // gitignored — operator-managed

export type CodeRec = {
  id: string; label: string; hash: string; hint: string; enabled: boolean;
  created: string; last_used: string | null; uses: number; max_uses: number | null; expires: string | null;
};

export const hashCode = (code: string) =>
  createHash("sha256").update("siemens-access:" + (code || "").trim()).digest("hex");

function loadCodes(): CodeRec[] {
  if (!existsSync(CODES_PATH)) return [];
  try { return JSON.parse(readFileSync(CODES_PATH, "utf8")); } catch { return []; }
}
function saveCodes(codes: CodeRec[]) { writeFileSync(CODES_PATH, JSON.stringify(codes, null, 2)); }

const today = () => new Date().toISOString().slice(0, 10);

export const adminToken = () => (process.env.ADMIN_TOKEN || "").trim() || null;

export function gatewayMode(): boolean {
  if (["1", "true", "yes", "on"].includes((process.env.REQUIRE_ACCESS_CODE || "").trim().toLowerCase())) return true;
  return loadCodes().length > 0;
}

// Returns {id,label} if the code is valid + active, else null. consume=true meters one use.
export function checkCode(code: string, consume = false): { id: string; label: string } | null {
  code = (code || "").trim();
  if (!code) return null;
  const h = hashCode(code);
  const codes = loadCodes();
  const rec = codes.find(c => c.hash === h);
  if (!rec || !rec.enabled) return null;
  if (rec.expires && today() > rec.expires) return null;
  if (rec.max_uses != null && (rec.uses || 0) >= rec.max_uses) return null;
  if (consume) { rec.uses = (rec.uses || 0) + 1; rec.last_used = new Date().toISOString().slice(0, 19); saveCodes(codes); }
  return { id: rec.id, label: rec.label || "" };
}

export const listCodes = () => loadCodes().map(({ hash, ...c }) => c); // never expose the hash

const rnd = (n: number) => createHash("sha256").update(String(Math.random()) + n + Date.now()).digest("hex");

export function issueCode(label = "", expires: string | null = null, maxUses: number | null = null) {
  const raw = "SIEMENS-" + rnd(1).slice(0, 4).toUpperCase() + "-" + rnd(2).slice(0, 4).toUpperCase();
  const rec: CodeRec = {
    id: rnd(3).slice(0, 8), label: label.trim(), hash: hashCode(raw),
    hint: raw.slice(0, 12) + "..." + raw.slice(-2), enabled: true, created: today(),
    last_used: null, uses: 0, max_uses: maxUses, expires: expires || null,
  };
  const codes = loadCodes(); codes.push(rec); saveCodes(codes);
  return { code: raw, id: rec.id, label: rec.label, hint: rec.hint, expires: rec.expires, max_uses: rec.max_uses };
}

const match = (c: CodeRec, ident: string) => {
  ident = (ident || "").trim().toLowerCase();
  return c.id === ident || (c.label.trim().toLowerCase() === ident && ident !== "");
};
export function setCodeEnabled(ident: string, enabled: boolean): number {
  const codes = loadCodes(); let n = 0;
  for (const c of codes) if (match(c, ident)) { c.enabled = enabled; n++; }
  if (n) saveCodes(codes);
  return n;
}
export function deleteCode(ident: string): number {
  const codes = loadCodes(); const keep = codes.filter(c => !match(c, ident));
  const n = codes.length - keep.length; if (n) saveCodes(keep);
  return n;
}
