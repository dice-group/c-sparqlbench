# C-SPARQLBench results website

WE ARE TRYING TO MAKE AVAILABLE THE RESULTS AS WEB PAGES FOR BETTER VISIBILITY

## Pages

- `#/`: aggregate metrics per triple store and per SPARQL 1.1 feature category
- `#/comparison`: runtime of every query on all triple stores
- `#/details/<system>`: all per-query results of one triple store

Click a query to see its SPARQL text and any error messages.

## Updating the data

```bash
python3 analysis/build_results_site.py   # run from the repository root
```

This reads the CSV files in `RESULTS/jena_benchmark/` and the queries in
`C-SPARQLBench/`. It writes the following files to `docs/data/`:

- `results.js`
- `query-results.csv`
- `aggregate-results.csv`

Set the triple store versions in the `SYSTEMS` list of the script.

## Viewing and publishing

- Open `docs/index.html` directly in a browser.
- To publish it, go to GitHub → *Settings → Pages* and select
  *Deploy from a branch*, branch `master`, folder `/docs`.
