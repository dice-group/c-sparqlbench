#!/usr/bin/env python3
"""Build the data files for the static results website in docs/.

Reads the per-query CSV results of every triple store, attaches the SPARQL
text and feature category of each query, computes aggregate metrics, and
writes:

  docs/data/results.js            data embedded for the website
  docs/data/query-results.csv     per-query results of all systems (long format)
  docs/data/aggregate-results.csv aggregate metrics per system and category

Only the queries in C-SPARQLBench/ (the 226 benchmark queries) are included; their
category is the name of their folder.

Usage:  python3 analysis/build_results_site.py
"""

import csv
import json
import math
import statistics
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
QUERIES_DIR = ROOT / "C-SPARQLBench"
FOLDER_TO_CATEGORY = {"miss": "Miscellaneous"}
DOCS_DATA = ROOT / "docs" / "data"

TIMEOUT_SECONDS = 300
PENALTY_FACTORS = (2, 10)

# Edit "version" to show the exact triple store versions on the website.
SYSTEMS = [
    {"id": "fuseki", "name": "Fuseki", "version": "", "csv": "fuseki.results.csv"},
    {"id": "qlever", "name": "QLever", "version": "", "csv": "qlever.results.csv"},
    {"id": "tentris", "name": "Tentris", "version": "",
     "csv": "tentris.results.csv"},
    {"id": "virtuoso", "name": "Virtuoso", "version": "", "csv": "virtuoso.results.csv"},
]

BENCHMARK = {
    "name": "C-SPARQLBench",
    "dataset": "Wikidata Truthy (4 September 2024, ~8.49 billion triples)",
    "timeout": TIMEOUT_SECONDS,
    "client": "Apache Jena ARQ remote client (rsparql), HTTP POST, sequential, one run per query",
    "hardware": "AMD EPYC 7713 64-core, 995 GiB RAM, 14 TB NVMe SSD, Debian 13 (Linux 6.12)",
    "repository": "https://github.com/dice-group/c-sparqlbench",
}



def index_rq_files(directory):
    index = {}
    if directory.is_dir():
        for path in sorted(directory.rglob("*.rq")):
            index.setdefault(path.stem, path)
    return index


def load_queries(query_ids):
    index = index_rq_files(QUERIES_DIR)
    queries = {}
    for qid in query_ids:
        path = index[qid]
        queries[qid] = {"category": FOLDER_TO_CATEGORY.get(path.parent.name, path.parent.name), "subcategory": "",
                        "query": path.read_text(encoding="utf-8").strip(),
                        "source": path.relative_to(ROOT).as_posix()}
    return queries


def normalise_status(row):
    status = (row.get("status") or "").strip().upper()
    if status in ("SUCCESS", "TIMEOUT", "FAILED"):
        return status, False
    # A few rows have no status although a runtime and result count were
    # recorded without error; these are treated as successful.
    if row.get("result_count") and not (row.get("error") or "").strip():
        return "SUCCESS", True
    return "FAILED", True


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def load_results():
    benchmark = set(index_rq_files(QUERIES_DIR))
    results = {}
    order = []
    notes = []
    for system in SYSTEMS:
        path = RESULTS_DIR / system["csv"]
        with path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                qid = row["query_id"].strip()
                if qid not in benchmark:
                    continue
                if qid not in results:
                    results[qid] = {"type": row.get("query_type", "").strip(), "systems": {}}
                    order.append(qid)
                status, inferred = normalise_status(row)
                if inferred:
                    notes.append(f"{system['name']}: {qid} has no status; treated as {status}")
                results[qid]["systems"][system["id"]] = {
                    "runtime": to_float(row.get("runtime_seconds")),
                    "results": to_int(row.get("result_count")) if status == "SUCCESS" else None,
                    "status": status,
                    "error": (row.get("error") or "").strip(),
                }
    return results, order, notes


def penalised_runtimes(entries, factor):
    values = []
    for e in entries:
        if e["status"] == "SUCCESS" and e["runtime"] is not None:
            values.append(max(e["runtime"], 1e-3))
        else:
            values.append(TIMEOUT_SECONDS * factor)
    return values


def aggregate(entries):
    n = len(entries)
    if n == 0:
        return None
    ok = [e for e in entries if e["status"] == "SUCCESS" and e["runtime"] is not None]
    p2 = penalised_runtimes(entries, 2)
    p10 = penalised_runtimes(entries, 10)
    timeouts = sum(e["status"] == "TIMEOUT" for e in entries)
    errors = sum(e["status"] == "FAILED" for e in entries)
    return {
        "queries": n,
        "success": len(ok),
        "timeouts": timeouts,
        "errors": errors,
        "failedPct": 100.0 * (timeouts + errors) / n,
        "gmean2": math.exp(sum(math.log(v) for v in p2) / n),
        "gmean10": math.exp(sum(math.log(v) for v in p10) / n),
        "median2": statistics.median(p2),
        "amean2": sum(p2) / n,
        "under1sPct": 100.0 * sum(e["runtime"] <= 1 for e in ok) / n,
        "between1and5sPct": 100.0 * sum(1 < e["runtime"] <= 5 for e in ok) / n,
        "over5sPct": 100.0 * sum(e["runtime"] > 5 for e in ok) / n,
    }


def compute_aggregates(results, queries):
    categories = ["All"] + sorted({q["category"] for q in queries.values()})
    out = {}
    for cat in categories:
        out[cat] = {}
        qids = [qid for qid in results if cat == "All" or queries[qid]["category"] == cat]
        for system in SYSTEMS:
            entries = [results[q]["systems"][system["id"]] for q in qids
                       if system["id"] in results[q]["systems"]]
            out[cat][system["id"]] = aggregate(entries)
    return out


def write_csvs(results, order, queries, aggregates):
    with (DOCS_DATA / "query-results.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["query_id", "category", "subcategory", "query_type", "system",
                    "runtime_seconds", "result_count", "status", "error"])
        for qid in order:
            for system in SYSTEMS:
                e = results[qid]["systems"].get(system["id"])
                if e is None:
                    continue
                w.writerow([qid, queries[qid]["category"], queries[qid]["subcategory"],
                            results[qid]["type"], system["name"], e["runtime"],
                            "" if e["results"] is None else e["results"], e["status"], e["error"]])

    fields = ["queries", "success", "timeouts", "errors", "failedPct", "gmean2", "gmean10",
              "median2", "amean2", "under1sPct", "between1and5sPct", "over5sPct"]
    with (DOCS_DATA / "aggregate-results.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "system"] + fields)
        for cat, per_system in aggregates.items():
            for system in SYSTEMS:
                agg = per_system.get(system["id"])
                if agg:
                    w.writerow([cat, system["name"]] +
                               [round(agg[f], 3) if isinstance(agg[f], float) else agg[f] for f in fields])


def main():
    DOCS_DATA.mkdir(parents=True, exist_ok=True)
    results, order, notes = load_results()
    queries = load_queries(order)
    aggregates = compute_aggregates(results, queries)

    missing_text = [q for q in order if not queries[q]["query"]]
    data = {
        "benchmark": BENCHMARK,
        "generated": date.today().isoformat(),
        "penaltyFactors": list(PENALTY_FACTORS),
        "systems": [{k: s[k] for k in ("id", "name", "version")} for s in SYSTEMS],
        "queries": [{"id": qid, "type": results[qid]["type"], **queries[qid],
                     "systems": results[qid]["systems"]} for qid in order],
        "aggregates": aggregates,
    }
    js = "window.BENCHMARK_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (DOCS_DATA / "results.js").write_text(js, encoding="utf-8")
    write_csvs(results, order, queries, aggregates)

    print(f"{len(order)} queries, {len(SYSTEMS)} systems -> {DOCS_DATA.relative_to(ROOT)}")
    for note in notes:
        print("note:", note)
    if missing_text:
        print("warning: no query text found for", ", ".join(missing_text))
    unknown = [q for q in order if queries[q]["category"] == "Unknown"]
    if unknown:
        print("warning: no category found for", ", ".join(unknown))


if __name__ == "__main__":
    main()
