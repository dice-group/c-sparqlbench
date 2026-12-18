# SPARQL 1.1 UPDATE Benchmark on QLever

Runs the Wikidata SPARQL 1.1 UPDATE tests on QLever. The queries (`*.ru`), test data (`*.ttl`) and manifests (`manifest.ttl`) are identical for all four stores (`update_fuseki`, `update_qlever`, `update_tentris`, `update_virtuoso`); only `run_all_runtime.py` and the results are store-specific.

## Layout

```
update_qlever/
├── add  clear  copy  create  delete_data  delete_where  drop  insert_data  load  move
├── modify_with/{InsertClause,UsingClause}
├── run_all.sh                 # runs all experiments, then builds the combined CSV
├── build_combined_csv.py      # -> qlever_UPDATE_results.csv
└── qlever_UPDATE_results.csv  # all results, grouped by operation, with the query text
```

Each experiment folder contains `manifest.ttl`, the `*.ru` queries, the `*.ttl` data, `run_all_runtime.py` and its result file `qlever_<operation>_test_results.csv`. The `load` folder also contains `serve_data.py`, which serves the files loaded by the LOAD requests.

## Test data

The `*.ttl` data files (initial and expected graphs) are stored compressed in `archives/update-data.tar.gz`. Unpack them into all four store folders with `bash scripts/extract_update_data.sh` from the repository root.

## Setup

Use a **dedicated** instance: every run removes all graphs before and after each test.

```bash
cd ~/Documents/Documents_Hashim/qlever
./qlever-server -i ~/qlever_benchmark_data/benchmark -p 7001 -a benchmark-token
curl "http://127.0.0.1:7001/api/sparql?query=ASK%7B%7D"
```

For the LOAD experiment, start the data server (port 8889):

```bash
cd load && python3 serve_data.py
```

## Run

Requires Python 3 with `rdflib` (e.g. `benchmark-SPARQL11/.venv`).

```bash
PYTHON=../../.venv/bin/python ./run_all.sh     # all experiments + combined CSV
cd add && python3 run_all_runtime.py           # a single experiment
python3 build_combined_csv.py                  # rebuild qlever_UPDATE_results.csv only
```

Environment variables: `QLEVER_URL` (default `http://127.0.0.1:7001`), `SPARQL_ENDPOINT`, `SPARQL_UPDATE_ENDPOINT`, `QLEVER_TOKEN` (default `benchmark-token`; updates without it are rejected with HTTP 403).

Protocol: Updates: `POST /api/update` with `Authorization: Bearer <token>`; queries: `POST /api/sparql`. Unqualified patterns in QLever read the union of all graphs, so default-graph checks add `default-graph-uri=http://qlever.cs.uni-freiburg.de/builtin-functions/default-graph`. Cleanup with `CLEAR ALL`.

Before each test, the runner loads the test data (`INSERT DATA` batches of 1,000 triples), executes the `.ru` request, measures only the runtime of this request, and compares the resulting graphs with the expected data from the manifest. The LOAD runner checks that the triple count of the target graph changed.

## Results (QLever build `fa64d5f`) - 59/60 PASS

| Operation | Passed | Total time (s) |
|-----------|--------|----------------|
| ADD | 8/8 | 14.80 |
| CLEAR | 4/4 | 13.89 |
| COPY | 6/6 | 17.82 |
| CREATE | 6/6 | 0.01 |
| DELETE DATA | 4/4 | 1.90 |
| DELETE WHERE | 4/4 | 1.47 |
| DROP | 4/4 | 16.64 |
| INSERT DATA | 3/4 | 2.49 |
| LOAD | 6/6 | 15.23 |
| MOVE | 6/6 | 26.66 |
| MODIFY - INSERT clause (WITH) | 4/4 | 1.90 |
| MODIFY - USING clause | 4/4 | 3.75 |
| **Total** | **59/60** | **116.56** |

- **INSERT DATA 4** (`insert-data-multi-graph.ru`) fails for the same reason as on Fuseki: the request inserts into the *named* graph `http://example.org/default`, while the manifest expects the triples in the default graph. The query was not changed.
- Restart QLever before each operation (as done for these results). On a long-running server, update times grow with every update processed: after about 21,000 updates in 8 days, even an empty `CREATE GRAPH` took about 3 s and the totals were 2.6x higher (303 s instead of 117 s).
- Within one run, each update gets slower the more triples have been inserted since the server was started (e.g. a 1,000-triple `INSERT DATA` batch takes about 0.1 s at the beginning and about 1.5 s after 80,000 inserted triples). Only the update itself is timed; loading the test data is not.
