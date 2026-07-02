#!/usr/bin/env node
// Revocable access codes for the Siemens discovery gateway (Node port of manage_codes.py).
// The operator hosts the app with their own GEMINI_API_KEY in .env; clients get a revocable code,
// never the key. A code is shown ONCE at creation (only its hash is stored). Run from the app dir.
//
//   node scripts/manage_codes.mjs new --label "Siemens - Julian Schepp"
//   node scripts/manage_codes.mjs new --label "Trial" --expires 2026-12-31 --max-uses 200
//   node scripts/manage_codes.mjs list
//   node scripts/manage_codes.mjs revoke <id|label>      # instant cut-off
//   node scripts/manage_codes.mjs enable <id|label>
//   node scripts/manage_codes.mjs rm     <id|label>
import { createHash, randomBytes } from "crypto";
import { readFileSync, writeFileSync, existsSync } from "fs";
import { join } from "path";

const PATH = join(process.env.DATA_DIR || process.cwd(), "access_codes.json");
const hashCode = (c) => createHash("sha256").update("siemens-access:" + (c || "").trim()).digest("hex");
const load = () => (existsSync(PATH) ? JSON.parse(readFileSync(PATH, "utf8")) : []);
const save = (c) => writeFileSync(PATH, JSON.stringify(c, null, 2));
const today = () => new Date().toISOString().slice(0, 10);
const grp = () => randomBytes(2).toString("hex").toUpperCase();
const match = (c, id) => { id = (id || "").trim().toLowerCase(); return c.id === id || (c.label.trim().toLowerCase() === id && id !== ""); };

const args = process.argv.slice(2);
const cmd = args[0];
const flag = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : null; };
const positional = args.slice(1).find((a) => !a.startsWith("--") && args[args.indexOf(a) - 1]?.startsWith("--") !== true);

if (cmd === "new") {
  const raw = `SIEMENS-${grp()}-${grp()}`;
  const rec = {
    id: randomBytes(4).toString("hex"), label: (flag("--label") || "").trim(), hash: hashCode(raw),
    hint: raw.slice(0, 12) + "..." + raw.slice(-2), enabled: true, created: today(),
    last_used: null, uses: 0, max_uses: flag("--max-uses") ? Number(flag("--max-uses")) : null,
    expires: flag("--expires") || null,
  };
  const codes = load(); codes.push(rec); save(codes);
  console.log("\n  New access code (copy it now — shown only once):\n");
  console.log("      " + raw + "\n");
  console.log(`      label    : ${rec.label || "(none)"}`);
  console.log(`      id       : ${rec.id}`);
  console.log(`      expires  : ${rec.expires || "never"}`);
  console.log(`      max uses : ${rec.max_uses ?? "unlimited"}\n`);
  console.log("  Give this code to the user. Gateway mode is now ON.");
} else if (cmd === "list") {
  const codes = load();
  if (!codes.length) { console.log('(no access codes yet — run:  node scripts/manage_codes.mjs new --label "...")'); process.exit(0); }
  console.log(`${"id".padEnd(10)} ${"on".padEnd(4)} ${"uses".padStart(6)} ${"hint".padEnd(16)} ${"expires".padEnd(12)} label`);
  console.log("-".repeat(74));
  for (const c of codes)
    console.log(`${c.id.padEnd(10)} ${(c.enabled ? "yes" : "NO ").padEnd(4)} ${String(c.uses || 0).padStart(6)} ${(c.hint || "").padEnd(16)} ${(c.expires || "-").padEnd(12)} ${c.label || ""}`);
} else if (cmd === "revoke" || cmd === "enable" || cmd === "rm") {
  const ident = positional || args[1];
  const codes = load(); let n = 0;
  if (cmd === "rm") { const keep = codes.filter((c) => !match(c, ident)); n = codes.length - keep.length; if (n) save(keep); }
  else { for (const c of codes) if (match(c, ident)) { c.enabled = cmd === "enable"; n++; } if (n) save(codes); }
  console.log(n ? `${cmd === "rm" ? "Deleted" : cmd === "enable" ? "Enabled" : "Revoked"} ${n} code(s) matching '${ident}'.` : `No code matched '${ident}'.`);
} else {
  console.log("usage: node scripts/manage_codes.mjs new|list|revoke|enable|rm  [--label .. --expires YYYY-MM-DD --max-uses N]");
  process.exit(1);
}
