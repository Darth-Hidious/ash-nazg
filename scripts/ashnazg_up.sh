#!/bin/zsh
# Ash Nazg supervisor — keeps the whole always-on pipeline alive and self-healing.
#
# Run by launchd (com.ashnazg.supervisor) with KeepAlive=true. This script loops
# forever and, every 30s, restarts any of the eight components that has died. Because
# it never exits, launchd's KeepAlive only ever has to revive it after a reboot/logout.
#
#   Status : tail -f logs/supervisor.log  (and the per-service logs/*.log)
#   Stop   : launchctl bootout gui/$(id -u)/com.ashnazg.supervisor   (then pkill the daemons)
#   Start  : launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.ashnazg.supervisor.plist

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin"
export ASH_NAZG_EMBED_DIM=2560   # 4B model = 2560-dim; must match the existing vector indexes

PROJ="/Users/siddharthakovid/Downloads/ash-nazg"
LLAMA="/Users/siddharthakovid/Downloads/llama.cpp"
QWEN="$PROJ/models/Qwen_Qwen3-Embedding-4B-GGUF/Qwen3-Embedding-4B-Q8_0.gguf"
GEMMA="/Users/siddharthakovid/Downloads/gemma4-12b/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf"
LOGS="$PROJ/logs"
mkdir -p "$LOGS"

up_http()  { [ "$(curl -s -o /dev/null -w '%{http_code}' "$1" 2>/dev/null)" = "200" ]; }
running()  { pgrep -f "$1" >/dev/null 2>&1; }

ensure_all() {
  # 1. FalkorDB (graph + vector store)
  if [ "$(docker inspect -f '{{.State.Running}}' falkordb 2>/dev/null)" != "true" ]; then
    echo "[$(date '+%F %T')] starting falkordb"; docker start falkordb >>"$LOGS/falkor.log" 2>&1
  fi
  # 2. Qwen-4B embedding server :8082  (guard on BOTH health and process so we don't double-start during model load)
  if ! up_http http://127.0.0.1:8082/health && ! running 'llama-server.*port 8082'; then
    echo "[$(date '+%F %T')] starting qwen embed :8082"
    ( cd "$LLAMA" && nohup ./build/bin/llama-server -m "$QWEN" --embedding --pooling last -c 2048 --port 8082 -ngl 99 >>"$LOGS/qwen.log" 2>&1 & )
  fi
  # 3. ash-nazg ingest server :8090 (loads GLiNER, serves /ingest)
  if ! up_http http://127.0.0.1:8090/health && ! running 'target/debug/ash-nazg'; then
    echo "[$(date '+%F %T')] starting ash-nazg server :8090"
    ( cd "$PROJ" && nohup ./target/debug/ash-nazg >>"$LOGS/server.log" 2>&1 & )
  fi
  # 4. News firehose (GDELT bulk -> /ingest): 150 articles/cycle, every 15 min
  if ! running 'target/debug/gdelt_news'; then
    echo "[$(date '+%F %T')] starting news firehose"
    ( cd "$PROJ" && nohup ./target/debug/gdelt_news 150 8 900 >>"$LOGS/firehose.log" 2>&1 & )
  fi
  # 5. Name-vector daemon: fill missing name embeddings every 5 min
  if ! running 'target/debug/embed_entities'; then
    echo "[$(date '+%F %T')] starting embed daemon"
    ( cd "$PROJ" && nohup ./target/debug/embed_entities 32 300 >>"$LOGS/embed.log" 2>&1 & )
  fi
  # 6. Behavioral-fingerprint daemon: missing every 10 min, full drift-repair every 12 cycles (~2h)
  if ! running 'target/debug/behavior_fingerprint'; then
    echo "[$(date '+%F %T')] starting fingerprint daemon"
    ( cd "$PROJ" && nohup ./target/debug/behavior_fingerprint 16 600 12 >>"$LOGS/fingerprint.log" 2>&1 & )
  fi
  # 7. Gemma-12B LLM :8081 (the entity-resolution judge)
  if ! up_http http://127.0.0.1:8081/health && ! running 'llama-server.*port 8081'; then
    echo "[$(date '+%F %T')] starting gemma :8081"
    ( cd "$LLAMA" && nohup ./build/bin/llama-server -m "$GEMMA" --port 8081 --ctx-size 32768 -ngl 99 >>"$LOGS/gemma.log" 2>&1 & )
  fi
  # 8. Entity-resolution daemon: clean identities (LLM-adjudicated SAME_AS + canonical), up to 200 clusters / 30 min
  if ! running 'target/debug/resolve_entities'; then
    echo "[$(date '+%F %T')] starting resolve daemon"
    ( cd "$PROJ" && nohup ./target/debug/resolve_entities 200 1800 >>"$LOGS/resolve.log" 2>&1 & )
  fi
}

echo "[$(date '+%F %T')] ash-nazg supervisor up (pid $$)"
while true; do
  ensure_all
  sleep 30
done
