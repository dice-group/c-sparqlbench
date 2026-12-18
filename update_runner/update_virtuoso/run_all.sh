#!/bin/bash
# Runs every Virtuoso experiment sequentially against the dedicated instance
# (default http://localhost:8890/sparql-auth) and builds virtuoso_UPDATE_results.csv.
# The LOAD experiment needs its data server: cd load && python3 serve_data.py
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
for d in add clear copy create delete_data delete_where drop insert_data load move \
         modify_with/InsertClause modify_with/UsingClause; do
  echo "=== $d ==="
  (cd "$d" && $PY run_all_runtime.py; rm -rf __pycache__)
done
$PY build_combined_csv.py
