// Token-guarded remote management of access codes (ported from ABICOR's /api/admin/codes).
// Invisible (404) until ADMIN_TOKEN is set in .env. Lets the operator / Rocky bot issue & revoke
// codes off-box. The real Gemini key is never touched here — only revocable codes.
import { adminToken, issueCode, listCodes, setCodeEnabled, deleteCode } from "@/lib/codes";

function guard(req: Request): Response | null {
  const tok = adminToken();
  if (!tok) return new Response("Not found", { status: 404 });           // invisible while unset
  if ((req.headers.get("x-admin-token") || "") !== tok) return Response.json({ error: "unauthorized" }, { status: 401 });
  return null;
}

export async function GET(req: Request) {
  const bad = guard(req); if (bad) return bad;
  return Response.json({ codes: listCodes() });
}

// Body: {action:"new",  label, expires?, max_uses?}  -> {code,...}
//       {action:"revoke"|"enable"|"rm", ident}
export async function POST(req: Request) {
  const bad = guard(req); if (bad) return bad;
  const b = await req.json().catch(() => ({}));
  switch (b.action) {
    case "new":    return Response.json(issueCode(b.label || "", b.expires || null, b.max_uses ?? null));
    case "revoke": return Response.json({ changed: setCodeEnabled(b.ident, false) });
    case "enable": return Response.json({ changed: setCodeEnabled(b.ident, true) });
    case "rm":     return Response.json({ deleted: deleteCode(b.ident) });
    default:       return Response.json({ error: "action must be new|revoke|enable|rm" }, { status: 400 });
  }
}
