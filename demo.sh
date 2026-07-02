#!/usr/bin/env bash
# Reproducible showcase of the Ash Nazg bank lead-gen prototype on REAL German firms.
# Read-only. Usage: bash demo.sh
cd "$(dirname "$0")"
P="redis-cli -p 6380 GRAPH.QUERY ashnazg"
echo "############ Ash Nazg — reverse-snowball bank lead-gen (real German firms) ############"
echo
echo "== SUBSTRATE (GLEIF, tenant='base', separate from news) =="
$P "MATCH (n:Firm) RETURN count(n) AS firms, count(n.embedding) AS embedded, count(n.behavior) AS fingerprints"
$P "MATCH (:Firm)-[r:AT_ADDRESS]->(:Address) RETURN count(r) AS shared_address_links"
$P "MATCH (:Firm)-[r:OWNS]->(:Firm) RETURN count(r) AS ownership_edges"
$P "MATCH (:Firm)-[r:IN_SECTOR]->(:Sector) RETURN count(r) AS sector_edges"
echo
echo "== DEMO 1: corporate-GROUP lead-gen — seed a Siemens subsidiary (GraphPad) =="
echo "   (expect: the parent + sibling firms found by STRUCTURE, not by name) "
python3 leadgen3.py "GRAPHPAD" 25
echo
echo "== DEMO 2: SECTOR lead-gen — seed 3 known-good tax-advisory clients =="
echo "   (expect: co-located firm via address + tax peers via latent/sector) "
python3 leadgen3.py "Willms|Haensel|MajTax" 25
echo
echo "== DEMO 3: held-out EVALUATION — does it beat a dumb (latent-only) baseline? =="
python3 eval.py
echo
echo "############ end — every lead carries (n)-[:WAS_DERIVED_FROM]->(:Source 'gleif') ############"
