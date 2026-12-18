
#!/usr/bin/env bash

set -Eeuo pipefail

# --------------------------------------------------
# Virtuoso SPARQL benchmark configuration
# --------------------------------------------------

QLEVER="/upb/users/h/hashim/profiles/unix/cs/.local/bin/qlever"
QUERIES_TSV="/upb/users/h/hashim/profiles/unix/cs/QUERIES/Queries/all_queries_changed/unique_queries/BENCHMARK_QUERIES/Benchmark_Queries.tsv"

ENGINE="virtuoso"
DATASET="wikidata"
RESULT_FILE="${ENGINE}.${DATASET}"
LOG_FILE="${ENGINE}_${DATASET}.log"
SPARQL_ENDPOINT="http://127.0.0.1:8892/sparql"

# --------------------------------------------------
# Run benchmark
# --------------------------------------------------

echo "Starting ${ENGINE} benchmark..."
echo "Endpoint:   ${SPARQL_ENDPOINT}"
echo "Queries:    ${QUERIES_TSV}"
echo "Result:     ${RESULT_FILE}"
echo "Log:        ${LOG_FILE}"
echo

"${QLEVER}" benchmark-queries \
    --queries-tsv "${QUERIES_TSV}" \
    --download-or-count download \
    --result-file "${RESULT_FILE}" \
    --accept AUTO \
    --timeout 300s \
    --sparql-endpoint "${SPARQL_ENDPOINT}" \
    2>&1 | tee "${LOG_FILE}"

echo
echo "${ENGINE} benchmark completed successfully."
