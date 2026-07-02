#!/usr/bin/env bash
# One-command launcher for the PANTA Exposure Console — full local demo (on-prem latent enrichment ON).
# Run this a few minutes before the meeting, then open http://localhost:3000
set -e
PROJ="$HOME/Downloads/ash-nazg"
LLAMA="$HOME/Downloads/llama.cpp"
QWEN="$PROJ/models/Qwen_Qwen3-Embedding-4B-GGUF/Qwen3-Embedding-4B-Q8_0.gguf"
APP="$PROJ/panta-exposure"
mkdir -p "$PROJ/logs"

echo "1/4 · on-prem embed model (Qwen :8082)"
if ! curl -s -m3 http://127.0.0.1:8082/health >/dev/null 2>&1; then
  ( cd "$LLAMA" && nohup ./build/bin/llama-server -m "$QWEN" --embedding --pooling last -c 2048 --port 8082 -ngl 99 >>"$PROJ/logs/qwen.log" 2>&1 & )
  curl -s --retry 90 --retry-delay 2 --retry-connrefused --retry-all-errors -o /dev/null -m 200 http://127.0.0.1:8082/health
fi
echo "    Qwen up."

echo "2/4 · build the app"
cd "$APP"
pnpm build >/dev/null 2>&1
echo "    built."

echo "3/4 · serve on :3000"
lsof -ti:3000 | xargs kill 2>/dev/null || true
nohup pnpm start -p 3000 >"$APP/serve.log" 2>&1 &
curl -s --retry 40 --retry-delay 1 --retry-connrefused -o /dev/null -m 60 http://127.0.0.1:3000
echo "    serving."

echo "4/4 · pre-warm latent index (embeds firms once, so first click is instant)"
FIRST=$(python3 -c "import json;print(json.load(open('$APP/public/graph.json'))['nodes'][0]['id'])")
curl -s -m 200 "http://127.0.0.1:3000/api/enrich?id=$FIRST" | python3 -c "import sys,json;d=json.load(sys.stdin);print('    latentOnline =', d.get('latentOnline'), '· neighbours:', len(d.get('neighbors',[])))"

echo ""
echo "READY ✅  open  http://localhost:3000   (full demo: graph · lens switch · cascade · live click-enrichment)"
echo "to stop after:  lsof -ti:3000 | xargs kill ; pkill -f llama-server"
