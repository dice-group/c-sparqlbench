# SPARQL 1.1 UPDATE Benchmark on OpenLink Virtuoso

Runs the Wikidata SPARQL 1.1 UPDATE tests on Virtuoso. The queries (`*.ru`), test data (`*.ttl`) and manifests (`manifest.ttl`) are identical for all four stores (`update_fuseki`, `update_qlever`, `update_tentris`, `update_virtuoso`); only `run_all_runtime.py` and the results are store-specific.

## Layout

```
update_virtuoso/
├── add  clear  copy  create  delete_data  delete_where  drop  insert_data  load  move
├── modify_with/{InsertClause,UsingClause}
├── run_all.sh                 # runs all experiments, then builds the combined CSV
├── build_combined_csv.py      # -> virtuoso_UPDATE_results.csv
└── virtuoso_UPDATE_results.csv  # all results, grouped by operation, with the query text
```

Each experiment folder contains `manifest.ttl`, the `*.ru` queries, the `*.ttl` data, `run_all_runtime.py` and its result file `virtuoso_<operation>_test_results.csv`. The `load` folder also contains `serve_data.py`, which serves the files loaded by the LOAD requests.

## Test data

The `*.ttl` data files (initial and expected graphs) are stored compressed in `archives/update-data.tar.gz`. Unpack them into all four store folders with `bash scripts/extract_update_data.sh` from the repository root.

## Setup

Use a **dedicated** instance: every run removes all graphs before and after each test.

Start a dedicated Virtuoso instance with the SPARQL endpoint on port 8890 and SPARQL UPDATE rights for the `dba` user (`/sparql-auth`, HTTP Digest).
```bash
curl --digest -u dba:dba "http://localhost:8890/sparql-auth?query=ASK%7B%7D"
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
python3 build_combined_csv.py                  # rebuild virtuoso_UPDATE_results.csv only
```

Environment variables: `SPARQL_UPDATE_ENDPOINT` (default `http://localhost:8890/sparql-auth`), `SPARQL_USERNAME` / `SPARQL_PASSWORD` (default `dba` / `dba`).

Protocol: Updates and queries: `POST /sparql-auth` with HTTP Digest authentication. The named graph `http://example.org/default` is used as a stand-in for the default graph. Cleanup with `DROP SILENT GRAPH`.

Before each test, the runner loads the test data (`INSERT DATA` batches of 1,000 triples), executes the `.ru` request, measures only the runtime of this request, and compares the resulting graphs with the expected data from the manifest. The LOAD runner checks that the triple count of the target graph changed.

## Results (Virtuoso 7.2.17) - 54/60 PASS

| Operation | Passed | Total time (s) |
|-----------|--------|----------------|
| ADD | 8/8 | 2.72 |
| CLEAR | 2/4 | 2.36 |
| COPY | 6/6 | 6.42 |
| CREATE | 6/6 | 0.02 |
| DELETE DATA | 4/4 | 0.02 |
| DELETE WHERE | 4/4 | 0.34 |
| DROP | 4/4 | 1.87 |
| INSERT DATA | 4/4 | 0.02 |
| LOAD | 6/6 | 5.50 |
| MOVE | 6/6 | 8.64 |
| MODIFY - INSERT clause (WITH) | 4/4 | 0.66 |
| MODIFY - USING clause | 0/4 | 0.00 |
| **Total** | **54/60** | **28.57** |

- **CLEAR NAMED / CLEAR ALL** fail on Virtuoso.
- **USING clause**: all 4 tests are `SKIP` with "No data loaded" in the current results; the runner could not load the test data into Virtuoso, so the updates were not executed.
