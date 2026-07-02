# Deploy — siemens.darth-hidious.com (mirrors ABICOR-Assembly-Inst)

Self-hosted on **rocky-hetzner (178.105.5.158)**, fronted by the existing **Caddy**. Additive only —
never touch abicor-app, abicor-vault, hermes-*, or restart Caddy (host has a systemd reload bug; use
`caddy reload`).

| Piece | Value |
|---|---|
| App dir | `/opt/siemens-discovery` |
| Runs as | `siemens-app.service` → `next start -H 127.0.0.1 -p 8130` |
| Front | Caddy site block `siemens.darth-hidious.com` → `127.0.0.1:8130` (Let's Encrypt) |
| DNS | A record `siemens.darth-hidious.com` → `178.105.5.158` (DNS-only, like abicor) |
| Secrets | `/opt/siemens-discovery/.env.local` (chmod 600) — `GEMINI_API_KEY`, `REQUIRE_ACCESS_CODE=1`, `ADMIN_TOKEN` |
| Codes | `/opt/siemens-discovery/access_codes.json` (gitignored) — managed by `scripts/manage_codes.mjs` |

## One-time deploy
```bash
# 1. code → box (from the mac)
rsync -az --delete --exclude node_modules --exclude .next --exclude .git \
  --exclude '.env*' --exclude access_codes.json  panta-exposure/  rocky-hetzner:/opt/siemens-discovery/

# 2. on the box
cd /opt/siemens-discovery
corepack enable && corepack prepare pnpm@latest --activate
pnpm install
cat > .env.local <<'EOF'   # then chmod 600 .env.local
GEMINI_API_KEY=            # paste your key here to enable Gemini refinement (optional)
GEMINI_MODEL=gemini-2.5-flash
REQUIRE_ACCESS_CODE=1
ADMIN_TOKEN=<40-char-random>
EOF
pnpm build
cp deploy/siemens-app.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now siemens-app
curl -s localhost:8130/api/gate         # {"gatewayMode":true,"authed":false}

# 3. DNS (Cloudflare): A  siemens  → 178.105.5.158  (DNS-only / grey cloud)

# 4. Caddy (only AFTER DNS resolves)
cat deploy/Caddyfile.siemens >> /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile     # NOT systemctl restart caddy
```

## Issue / revoke a client code
```bash
cd /opt/siemens-discovery
node scripts/manage_codes.mjs new --label "Siemens - Julian Schepp"   # prints the code ONCE
node scripts/manage_codes.mjs list
node scripts/manage_codes.mjs revoke "Siemens - Julian Schepp"        # instant cut-off
```

## Update the app later
```bash
rsync -az --delete --exclude node_modules --exclude .next --exclude .git \
  --exclude '.env*' --exclude access_codes.json  panta-exposure/  rocky-hetzner:/opt/siemens-discovery/
ssh rocky-hetzner 'cd /opt/siemens-discovery && pnpm install && pnpm build && systemctl restart siemens-app'
```
