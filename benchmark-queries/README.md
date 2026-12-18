# Queries of the compared benchmarks

Queries of the two existing benchmarks that we ran on the same four triple
stores to compare their runtime rankings with those on C-SPARQLBench
(Section 5.4 of the paper).

| Folder | Benchmark | Dataset | Queries |
|---|---|---|---:|
| [`sparqloscope/`](sparqloscope) | Sparqloscope | Wikidata Truthy (4 September 2024) | 105 |
| [`watdiv/`](watdiv) | WatDiv | WatDiv 1B | 75 |

The query sets used for the feature-coverage analysis (Table 1) are in
[`../feature-extraction/benchmarks/`](../feature-extraction/benchmarks).

## Sources

- **Sparqloscope**: `sparqloscope/wikidata-truthy.benchmark.tsv` is the file
  `benchmarks/wikidata-truthy.benchmark.tsv` of
  [ad-freiburg/sparqloscope](https://github.com/ad-freiburg/sparqloscope)
  (commit `61ad92f7ae3de202580ab6112aa4f08001990f56`, Apache License 2.0).
  `sparqloscope/queries/` contains one `.rq` file per query; the file name is
  the query name with `-` replaced by `_`, and the first line is the query
  description as a comment.
- **WatDiv**: `watdiv/query_<n>.rq`, the 75 queries run on the WatDiv 1B
  dataset ([download](https://dsg.uwaterloo.ca/watdiv/watdiv.1000M.tar.bz2)).

## Running

The query runners in [`../scripts/`](../scripts) execute these queries when
`QUERY_DIR` points to their folder, e.g.:

```bash
QUERY_DIR=benchmark-queries/sparqloscope/queries \
OUTPUT_CSV=results/sparqloscope/qlever.csv \
python3 scripts/QLEVER/benchmark_with_qlever.py
```
