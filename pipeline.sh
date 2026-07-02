#!/usr/bin/env bash
# Ash Nazg — pipeline orchestrator. Documents the canonical stage order + single entry point.
# Usage: ./pipeline.sh <stage> [arg]      (run with no arg to see the menu)
# Prereqs (the launchd supervisor keeps these up): FalkorDB :6380, Qwen embed :8082, Gemma :8081, ash-nazg :8090
cd "$(dirname "$0")"
case "$1" in
  ingest)     echo "[ingest] register (5.3M, HEAVY) + GLEIF + OSM + Polymarket — idempotent/re-runnable";
              python3 register_ingest.py; python3 gleif_ingest.py; python3 local_ingest.py; python3 polymarket_ingest.py ;;
  encode)     echo "[encode] name + behavior embeddings + sector tags";
              python3 gleif_embed.py; python3 local_embed.py; python3 gleif_behavior.py; python3 register_sector.py ;;
  structure)  echo "[structure] address/ownership/sector edges + emergent communities (Louvain)";
              python3 gleif_address.py; python3 gleif_ownership.py; python3 gleif_sector.py; python3 louvain_cluster.py ;;
  genes)      echo "[genes] LLM names planes + proposes causal genes (priors)"; python3 gene_label.py ;;
  leadgen)    python3 leadgen3.py "${2:-Willms|Haensel|MajTax}" ;;        # three-proximity (GLEIF)
  leadgen-nat) python3 national_leadgen.py "${2:-Maschinenbau}" ;;        # structural, 5.3M register
  leadgen-sme) python3 localbiz_leadgen.py "${2:-Friseur}" ;;             # emergent-cluster, local biz
  cascade)    python3 cascade_v1.py "${2:-Taiwan}" ;;                     # probabilistic, Polymarket P x effect
  eval)       python3 eval.py ;;                                          # held-out benchmark
  demo)       bash demo.sh ;;
  *) cat <<'MENU'
Ash Nazg stages:
  ingest        sources -> graph (register 5.3M + GLEIF + OSM + Polymarket)   [HEAVY/memory]
  encode        embeddings (name + behavior) + sector tags
  structure     address/ownership/sector edges + Louvain emergent communities
  genes         LLM causal genes (planes + shock priors)
  leadgen [seeds]      three-proximity lead-gen (GLEIF)
  leadgen-nat [seed]   structural lead-gen on the 5.3M register
  leadgen-sme [seed]   emergent-cluster lead-gen on local businesses
  cascade [keyword]    probabilistic cascade from a Polymarket event
  eval          held-out benchmark (beats latent baseline)
  demo          full showcase
MENU ;;
esac
