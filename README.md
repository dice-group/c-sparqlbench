# C-SPARQLBench

**A benchmark for comprehensive SPARQL 1.1 feature coverage in triple stores.**

## What's inside
- **226 queries**, most drawn from the real-world Wikidata query log and filtered with [FEASIBLE](https://github.com/dice-group/FEASIBLE) for structural diversity (triple patterns, projections, joins, etc.).
- **58 update requests**, adapted from the W3C SPARQL 1.1 test suite.
- **Nine categories** aligned with the SPARQL 1.1 specification, so you can evaluate individual query features and update operations separately.

## Evaluated systems

We used the benchmark to compare Apache Jena Fuseki, OpenLink Virtuoso, QLever, and Tentris, measuring execution time, timeouts, failures, and throughput. Their relative ranking differs from the one obtained with existing benchmarks, showing how much feature coverage affects benchmark results.



| Category | Folder | Requests |
|---|---|---:|
| BuiltInCall (B) | `C-SPARQLBench/BuiltInCall` | 116 |
| Expression (E) | `C-SPARQLBench/Expression` | 32 |
| Miscellaneous (M) | `C-SPARQLBench/miss` | 30 |
| Query Form (Q) | `C-SPARQLBench/QueryForm` | 17 |
| Property Path (P) | `C-SPARQLBench/Path` | 14 |
| Solution Modifier (SM) | `C-SPARQLBench/SolutionModifier` | 14 |
| Service (S) | `C-SPARQLBench/Service` | 2 |
| SubQuery (SQ) | `C-SPARQLBench/SubQuery` | 1 |
| Update (U) | `C-SPARQLBench/Update` | 58 |
| **Total** | | **284** |

License: [MIT](LICENSE) · Results website: [`docs/`](docs/README.md)

## Repository layout

```
c-sparqlbench/
├── C-SPARQLBench/          # the benchmark: 226 queries (.rq) in 8 category folders,
│                           #   58 update requests (.ru) in Update/
├── scripts/                # read-only query execution, one folder per triple store
│   ├── FUSEKI/             #   start/stop script + run_fuseki_benchmark.py
│   ├── VIRTUOSO/           #   start script + benchmark_with_virtuoso.py
│   ├── QLEVER/             #   start/stop script + benchmark_with_qlever.py
│   ├── TENTRIS/            #   start script + benchmark_with_tentris.py
│   └── extract_update_data.sh   # unpacks the update test graphs into update_runner/
├── archives/               # update-data.tar.gz: initial/expected graphs of the update tests
├── update_runner/          # update tests, one folder per triple store
│   └── update_<store>/     #   <operation>/ with manifest.ttl, *.ru, initial/expected
│                           #   graphs (*.ttl, unpacked), run_all_runtime.py and the
│                           #   results CSV; run_all.sh, build_combined_csv.py, README.md
├── benchmark-queries/      # queries of the benchmarks used for the ranking comparison
│   ├── sparqloscope/       #   105 Sparqloscope queries for Wikidata Truthy
│   └── watdiv/             #   75 WatDiv queries (WatDiv 1B)
├── results/                # raw per-query results of the 226 queries (+ 8 removed ones)
│   └── <store>.results.csv
├── feature-extraction/     # SPARQL 1.1 feature extraction and coverage analysis
│   ├── sparql_ast_extractor.py       # RDFLib-based feature extractor (122 features)
│   ├── create_benchmark_coverage.py  # coverage of all benchmarks (Table 1)
│   ├── categories/                   # the 122 features per category
│   ├── benchmarks/                   # query sets of the 12 compared benchmarks
│   └── output/                       # generated coverage CSVs
├── analysis/               # scripts that compute the result tables from the raw CSVs
│   └── output/             # generated CSVs
├── docs/                   # static results website (GitHub Pages)
├── CITATION.cff
├── requirements.txt
└── LICENSE
```

## 1. How the benchmark was created

The benchmark was built in the following steps (Section 3 of the paper).

1. **Feature categories.** The SPARQL 1.1 language features were organised into
   nine categories following the SPARQL 1.1 grammar, its algebra and the W3C
   test suite: BuiltInCall, Expression, Property Path, Query Form, Service,
   Solution Modifier, Update, SubQuery and Miscellaneous. The 122 features of
   these categories are listed in
   [`feature-extraction/categories/`](feature-extraction/categories).
2. **Requirements.** Every request must satisfy
   - **R1 Language coverage**: every feature is exercised by at least one request;
   - **R2 Realism**: wherever possible, queries come from real users and run
     on a real-world, large-scale knowledge graph;
   - **R3 Feature focus**: each request is assigned to a single category;
   - **R4 Executability**: every query returns a non-empty result on at least
     one of the evaluated triple stores.
3. **Candidate queries from the Wikidata query log.** Candidates for each
   feature were taken from the Wikidata query log in LSQ (844,256 unique
   queries), which annotates every query with the SPARQL features it uses.
4. **Manual queries for missing features.** For features without suitable
   logged queries, one query per feature was written manually, based on the
   examples of the SPARQL 1.1 specification and adapted to the Wikidata
   vocabulary.
5. **Selecting representative queries with FEASIBLE.** For frequent features
   (e.g., `FILTER`), FEASIBLE clustered the candidates by their structural
   characteristics into five clusters and selected one query per cluster. If
   fewer than five candidates were available, all of them were kept.
6. **Validation.** All candidates were executed on the four triple stores.
   Duplicates, queries with syntax errors and queries that failed, timed out or
   returned an empty result on all four stores (R4) were removed. This left
   226 queries.
7. **Update requests.** Since public query logs contain no updates, the update
   part is based on the W3C SPARQL 1.1 test suite. For each test case, the
   initial graphs were replaced by Wikidata subgraphs (80,000 triples for the
   default graph, 80,000–100,000 triples per named graph), the update requests
   were rewritten with Wikidata entities and properties, and the expected
   graphs were derived. Every test is described in a W3C-style `manifest.ttl`.
   The 58 requests cover all 11 update operations (`LOAD`, `CLEAR`, `DROP`,
   `CREATE`, `ADD`, `MOVE`, `COPY`, `INSERT DATA`, `DELETE DATA`,
   `DELETE WHERE`, Modify with `WITH`/`USING`) and yield 60 test cases, because
   two `ADD` requests run against two initial datasets.
8. **Coverage check.** The feature extractor (Section 3 below) confirms that
   C-SPARQLBench covers all 122 features.

## 2. Requirements

- Python 3.8+ and `pip install -r requirements.txt` (RDFLib, used by the
  feature extraction and the update runners).
- Apache Jena 6.2.0 (`rsparql`, `riot`) and Java for the query runners.
- The triple stores to be evaluated. In the paper: Virtuoso 7.2.18-dev
  (commit `d166f17809`), Tentris 1.4.0, QLever 0.6.0 and Fuseki 6.2.0.
- The Wikidata Truthy dump of 4 September 2024 (about 8.49 billion triples),
  available from the
  [DICE mirror](https://files.dice-research.org/datasets/Wikidata/wikidata-20240904-truthy-BETA/),
  loaded into each triple store.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. SPARQL 1.1 feature extraction and coverage (Table 1)

`feature-extraction/sparql_ast_extractor.py` parses each query with RDFLib,
translates it into the SPARQL algebra and traverses the algebra tree to record
the operators and function calls it uses (no keyword matching). Function names
are matched case-insensitively.

`feature-extraction/create_benchmark_coverage.py` applies the extractor to
C-SPARQLBench (`C-SPARQLBench/`) and to the 12 benchmarks in
`feature-extraction/benchmarks/` (BioBench, BowlognaBench, BSBM, DBPSB,
FEASIBLE, FishMark, LDBC SNB, SP²Bench, Sparqloscope, TrainBench, WatDiv,
WDBench):

```bash
python3 feature-extraction/create_benchmark_coverage.py
```

Outputs in `feature-extraction/output/`:

- `sparql_coverage.csv`: per benchmark, the coverage of each category, the
  overall coverage, the number of covered features, query files and
  unparsable files (Table 1 of the paper);
- `csparqlbench_categories.csv`: per C-SPARQLBench category, the number of
  features, covered features and requests.

The category coverage is `cov(B, c) = |F_c ∩ F(B)| / |F_c|`, the share of the
features of category `c` used by at least one query of benchmark `B`. The
overall coverage weights each category by its share of all 122 features.

**Other query sets.** To measure the coverage of another benchmark, add a folder
with its `.rq`, `.ru` or `.sparql` files to `feature-extraction/benchmarks/`
and add it to the `BENCHMARKS` list in `create_benchmark_coverage.py`.

## 4. Running the read-only queries

1. Start the triple store with the Wikidata Truthy dataset. The start/stop
   scripts in `scripts/<STORE>/` show the configuration used in the paper
   (e.g., Fuseki with TDB2, 8 GB initial and 512 GB maximum heap, timeout
   300 s); adapt the installation paths to your machine.
2. Run the runner of the store:

```bash
export JENA_HOME=/path/to/apache-jena-6.2.0   # provides bin/rsparql and bin/riot
export JAVA_HOME=/path/to/java

python3 scripts/FUSEKI/run_fuseki_benchmark.py        # http://127.0.0.1:3030/wikidata/query
python3 scripts/VIRTUOSO/benchmark_with_virtuoso.py   # http://127.0.0.1:8892/sparql
python3 scripts/QLEVER/benchmark_with_qlever.py       # http://127.0.0.1:7001
python3 scripts/TENTRIS/benchmark_with_tentris.py     # http://127.0.0.1:9080/sparql
```

Each runner executes all `.rq` files below `C-SPARQLBench/` (except `Update/`)
sequentially with `rsparql` over HTTP POST, with a timeout of 300 s, and writes
`results/<store>.results.csv`. The defaults can be overridden with the
environment variables `ENDPOINT`, `QUERY_DIR`, `OUTPUT_CSV`, `JENA_HOME` and
`JAVA_HOME`. To benchmark another triple store, run any runner with
`ENDPOINT` set to its SPARQL endpoint. The same runners execute the
Sparqloscope and WatDiv queries in [`benchmark-queries/`](benchmark-queries)
when `QUERY_DIR` points to their folder.

Runtimes are measured on the client and include result serialisation, transfer
and parsing. `rsparql` starts a new JVM per query; this overhead of about one
second is included in all runtimes.

**Result CSV columns:** `query_id` (file name without `.rq`), `query_type`,
`runtime_seconds`, `result_count`, `status` (`SUCCESS`, `TIMEOUT`, `FAILED`)
and `error`. The CSVs in `results/` also contain 8 queries that were removed
from the final benchmark; the analysis scripts ignore them.

## 5. Running the update tests

Each `update_runner/update_<store>/` folder is self-contained: the requests,
manifests and initial/expected graphs are identical for all stores, only the
runners (endpoints, authentication) differ.

The initial and expected graphs (64 Turtle files, about 712 MB) are stored
compressed in `archives/update-data.tar.gz` (57 MB). Unpack them once; the
script verifies the checksum and copies them into all four `update_<store>/`
folders:

```bash
bash scripts/extract_update_data.sh
```

Then run the tests of a store:

```bash
# LOAD tests need the data server in a second terminal:
cd update_runner/update_fuseki/load && python3 serve_data.py

# run all operations and build fuseki_UPDATE_results.csv:
bash update_runner/update_fuseki/run_all.sh
```

Every test (1) clears the involved graphs, (2) loads the initial graphs with
`INSERT DATA` requests of 1,000 triples, (3) executes the update request and
measures its runtime, and (4) retrieves the resulting graphs and compares them
with the expected graphs. A test passes only if the resulting graphs contain
exactly the expected triples. The endpoints are set with environment
variables; see the `README.md` of each `update_<store>/` folder.

## 6. Reproducing the result tables

The scripts in `analysis/` compute the tables of the paper from the raw CSVs
and write CSV files to `analysis/output/`:

```bash
python3 analysis/build_query_tables.py   # Tables 2, 3 and 4
python3 analysis/build_update_table.py   # Table 5
python3 analysis/build_results_site.py   # data of the results website in docs/data/
```

| Output | Content |
|---|---|
| `query_execution_summary.csv` | Table 2: #F, #TO, #S, total runtime, AQET and QpS, excluding and including timeouts |
| `per_category.csv` | Table 3: successful, timed-out and failed queries and median runtime per category |
| `ranking.csv` | Table 4: per-query ranking of the triple stores |
| `update_results.csv` | Table 5: passed/selected update tests and total runtime per operation |

Metrics (τ = 300 s, failed queries excluded):
`AQET_ex = Σ_{i∈S} t_i / |S|`, `AQET_in = (Σ_{i∈S} t_i + |T|·τ) / (|S| + |T|)`,
`QpS = 1 / AQET`. For the ranking, the systems are ranked by runtime on each
query (1 = fastest, ties share the better rank), excluding timeouts (queries
answered by all systems) and including timeouts (queries on which no system
failed; a timeout ranks last).

## Citation

If you use C-SPARQLBench, please cite it as described in
[`CITATION.cff`](CITATION.cff).

## Maintenance and contact

C-SPARQLBench is maintained by the [Data Science (DICE) group](https://dice-research.org/)
at Paderborn University. New versions are published as GitHub releases. Please report problems via the
[GitHub issue tracker](https://github.com/dice-group/c-sparqlbench/issues).

## License

[MIT](LICENSE)
