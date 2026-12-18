# SPARQL 1.1 UPDATE Benchmark on Apache Jena Fuseki

Runs the Wikidata SPARQL 1.1 UPDATE tests on Fuseki. The queries (`*.ru`), test data (`*.ttl`) and manifests (`manifest.ttl`) are identical for all four stores (`update_fuseki`, `update_qlever`, `update_tentris`, `update_virtuoso`); only `run_all_runtime.py` and the results are store-specific.

## Layout

```
update_fuseki/
├── add  clear  copy  create  delete_data  delete_where  drop  insert_data  load  move
├── modify_with/{InsertClause,UsingClause}
├── run_all.sh                 # runs all experiments, then builds the combined CSV
├── build_combined_csv.py      # -> fuseki_UPDATE_results.csv
└── fuseki_UPDATE_results.csv  # all results, grouped by operation, with the query text
```

Each experiment folder contains `manifest.ttl`, the `*.ru` queries, the `*.ttl` data, `run_all_runtime.py` and its result file `fuseki_<operation>_test_results.csv`. The `load` folder also contains `serve_data.py`, which serves the files loaded by the LOAD requests.

## Test data

The `*.ttl` data files (initial and expected graphs) are stored compressed in `archives/update-data.tar.gz`. Unpack them into all four store folders with `bash scripts/extract_update_data.sh` from the repository root.

## Setup

Use a **dedicated** instance: every run removes all graphs before and after each test.

```bash
# Java 21 required
cd ~/apache-jena-fuseki-6.2.0
./fuseki-server --port=3030 --update --loc=$HOME/fuseki_update_datastore /ds
curl http://127.0.0.1:3030/$/ping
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
python3 build_combined_csv.py                  # rebuild fuseki_UPDATE_results.csv only
```

Environment variables: `FUSEKI_URL` (default `http://127.0.0.1:3030/ds`), `SPARQL_ENDPOINT`, `SPARQL_UPDATE_ENDPOINT`, `FUSEKI_USER` / `FUSEKI_PASSWORD` (Basic auth, off by default).

Protocol: Updates: `POST /ds/update` (`application/sparql-update`); queries: `POST /ds/sparql` (`application/sparql-query`). The real default graph is used; cleanup with `CLEAR ALL`.

Before each test, the runner loads the test data (`INSERT DATA` batches of 1,000 triples), executes the `.ru` request, measures only the runtime of this request, and compares the resulting graphs with the expected data from the manifest. The LOAD runner checks that the triple count of the target graph changed.

## Results (Fuseki 6.2.0, TDB2 dataset `/ds`) - 59/60 PASS

| Operation | Passed | Total time (s) |
|-----------|--------|----------------|
| ADD | 8/8 | 4.97 |
| CLEAR | 4/4 | 7.74 |
| COPY | 6/6 | 6.84 |
| CREATE | 6/6 | 0.02 |
| DELETE DATA | 4/4 | 0.01 |
| DELETE WHERE | 4/4 | 0.12 |
| DROP | 4/4 | 7.80 |
| INSERT DATA | 3/4 | 0.01 |
| LOAD | 6/6 | 7.51 |
| MOVE | 6/6 | 14.24 |
| MODIFY - INSERT clause (WITH) | 4/4 | 0.29 |
| MODIFY - USING clause | 4/4 | 0.83 |
| **Total** | **59/60** | **50.38** |

- **INSERT DATA 4** (`insert-data-multi-graph.ru`) fails: the request inserts into the *named* graph `http://example.org/default`, while the manifest expects the triples in the default graph (`http://example.org/default` is only Virtuoso's stand-in for the default graph). The query was not changed.
- Fuseki does not keep empty graphs, so CREATE has no visible effect.
