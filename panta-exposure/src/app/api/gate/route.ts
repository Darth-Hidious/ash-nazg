// Access-code gate: clients present a revocable code (never the Gemini key). POST validates it and
// sets an httpOnly cookie; GET reports whether the gateway is on and whether this client is in.
import { checkCode, gatewayMode } from "@/lib/codes";

const COOKIE = "ash_code";
export const readCookie = (req: Request, name: string) =>
  (req.headers.get("cookie") || "").split(";").map(s => s.trim()).find(s => s.startsWith(name + "="))?.slice(name.length + 1);

function setCookie(value: string) {
  const secure = process.env.NODE_ENV === "production" ? " Secure;" : "";
  return `${COOKIE}=${encodeURIComponent(value)}; HttpOnly; Path=/; SameSite=Lax; Max-Age=2592000;${secure}`;
}

export async function GET(req: Request) {
  const code = decodeURIComponent(readCookie(req, COOKIE) || "");
  return Response.json({ gatewayMode: gatewayMode(), authed: !!checkCode(code) });
}

export async function POST(req: Request) {
  const { code } = await req.json().catch(() => ({ code: "" }));
  const ok = checkCode((code || "").trim());
  if (!ok) return Response.json({ ok: false, error: "Access code invalid, expired, or revoked." }, { status: 401 });
  return new Response(JSON.stringify({ ok: true, label: ok.label }), {
    status: 200, headers: { "content-type": "application/json", "set-cookie": setCookie((code || "").trim()) },
  });
}
