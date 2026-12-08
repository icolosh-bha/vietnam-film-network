#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export NEO4J_USER=neo4j NEO4J_URI=bolt://localhost:7687
if [[ -z "${NEO4J_PASSWORD:-}" ]]; then
  read -rsp "Mật khẩu Neo4j (ít nhất 8 ký tự): " NEO4J_PASSWORD
  echo
fi
export NEO4J_PASSWORD
docker compose up -d
python3 -m venv .venv
.venv/bin/python -m pip install 'neo4j>=5,<7'
.venv/bin/python - <<'PY'
import os,time
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable
with GraphDatabase.driver(os.environ['NEO4J_URI'],auth=('neo4j',os.environ['NEO4J_PASSWORD'])) as d:
    for attempt in range(90):
        try:
            d.verify_connectivity();break
        except ServiceUnavailable:
            if attempt==89:raise
            time.sleep(2)
PY
.venv/bin/python neo4j_import.py --layer press
if [[ "${1:-}" == "--with-wiki" ]]; then
  .venv/bin/python neo4j_import.py --layer wiki
fi
.venv/bin/python press_graph/verify.py
