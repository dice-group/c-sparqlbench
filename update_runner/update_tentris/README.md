# SPARQL 1.1 UPDATE Benchmark on Tentris

Runs the Wikidata SPARQL 1.1 UPDATE tests on Tentris. The queries (`*.ru`), test data (`*.ttl`) and manifests (`manifest.ttl`) are identical for all four stores (`update_fuseki`, `update_qlever`, `update_tentris`, `update_virtuoso`); only `run_all_runtime.py` and the results are store-specific.

## Layout

```
update_tentris/
├── add  clear  copy  create  delete_data  delete_where  drop  insert_data  load  move
├── modify_with/{InsertClause,UsingClause}
├── run_all.sh                 # runs all experiments, then builds the combined CSV
├── build_combined_csv.py      # -> tentris_UPDATE_results.csv
└── tentris_UPDATE_results.csv  # all results, grouped by operation, with the query text
```

Each experiment folder contains `manifest.ttl`, the `*.ru` queries, the `*.ttl` data, `run_all_runtime.py` and its result file `tentris_<operation>_test_results.csv`. The `load` folder also contains `serve_data.py`, which serves the files loaded by the LOAD requests.

## Test data

The `*.ttl` data files (initial and expected graphs) are stored compressed in `archives/update-data.tar.gz`. Unpack them into all four store folders with `bash scripts/extract_update_data.sh` from the repository root.

## Setup

Use a **dedicated** instance: every run removes all graphs before and after each test.

```bash
tentris -s ~/tentris_update_datastore init
tentris -s ~/tentris_update_datastore serve 127.0.0.1:9080
curl --fail http://127.0.0.1:9080/health/ready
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
python3 build_combined_csv.py                  # rebuild tentris_UPDATE_results.csv only
```

Environment variables: `TENTRIS_URL` (default `http://127.0.0.1:9080`), `SPARQL_ENDPOINT`, `SPARQL_UPDATE_ENDPOINT`, `TENTRIS_USER` / `TENTRIS_PASSWORD` (Basic auth, off by default).

Protocol: Updates: `POST /update` (`application/sparql-update`); queries: `POST /sparql` (`application/sparql-query`). The real default graph is used (`default-graph-mode = standalone`); cleanup with `CLEAR ALL`.

Before each test, the runner loads the test data (`INSERT DATA` batches of 1,000 triples), executes the `.ru` request, measures only the runtime of this request, and compares the resulting graphs with the expected data from the manifest. The LOAD runner checks that the triple count of the target graph changed.

## Results (Tentris 1.3.0) - 60/60 PASS

| Operation | Passed | Total time (s) |
|-----------|--------|----------------|
| ADD | 8/8 | 0.76 |
| CLEAR | 4/4 | 0.04 |
| COPY | 6/6 | 0.22 |
| CREATE | 6/6 | 0.03 |
| DELETE DATA | 4/4 | 0.05 |
| DELETE WHERE | 4/4 | 0.15 |
| DROP | 4/4 | 0.04 |
| INSERT DATA | 4/4 | 0.07 |
| LOAD | 6/6 | 2.54 |
| MOVE | 6/6 | 0.32 |
| MODIFY - INSERT clause (WITH) | 4/4 | 0.35 |
| MODIFY - USING clause | 4/4 | 0.29 |
| **Total** | **60/60** | **4.86** |

- All tests pass.
