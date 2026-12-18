#!/usr/bin/env python3
"""Compute the query-execution tables of the paper from the raw result CSVs.

Inputs
  C-SPARQLBench/<Category>/*.rq       the 226 C-SPARQLBench queries
  results/<store>.results.csv         C-SPARQLBench results (rsparql, tau = 300 s)
  results/sparqloscope/<store>.csv    Sparqloscope results (105 queries, optional)
  results/watdiv/<store>.csv          WatDiv 1B results (75 queries, optional)

Outputs (analysis/output/)
  query_execution_summary.csv   Table 2: #F, #TO, #S, TR, AQET, QpS (ex/in timeouts)
  per_category.csv              Table 3: S, TO, F and median runtime per category
  ranking.csv                   Table 4: per-query ranking on the three benchmarks
                                (Sparqloscope/WatDiv only if their results exist)

Ranking: on each query, systems are ranked by runtime (1 = fastest; ties share
the better rank). "Excluding timeouts" uses the queries answered by all
systems; "including timeouts" uses all queries on which no system failed, a
timed-out system always ranking last. Position compares the average ranks
rounded to two decimals.

Rows of the raw C-SPARQLBench CSVs whose query is not in C-SPARQLBench/ (8 queries
removed from the final benchmark) are ignored.

Usage: python3 analysis/build_query_tables.py
"""

import csv
import statistics
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = REPO / "results"
OUT = Path(__file__).resolve().parent / "output"
TAU = 300.0
SYSTEMS = ["Fuseki", "Virtuoso", "QLever", "Tentris"]
CATEGORIES = [("B", "BuiltInCall"), ("E", "Expression"), ("P", "Path"),
              ("Q", "QueryForm"), ("S", "Service"), ("SM", "SolutionModifier"),
              ("SQ", "SubQuery"), ("M", "Miscellaneous")]


FOLDER_TO_CATEGORY = {"miss": "Miscellaneous"}


def query_categories():
    return {p.stem: FOLDER_TO_CATEGORY.get(p.parent.name, p.parent.name)
            for p in (REPO / "C-SPARQLBench").rglob("*.rq")}


def load(path, keep=None):
    """{query_id: (status, runtime)} with status S, TO or F."""
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if keep is not None and r["query_id"] not in keep:
                continue
            st = r["status"].strip().upper()
            # Two Tentris rows have an empty status but a result and no error.
            if not st and not (r.get("error") or "").strip():
                st = "SUCCESS"
            st = "S" if st == "SUCCESS" else "TO" if st == "TIMEOUT" else "F"
            rows[r["query_id"]] = (st, float(r["runtime_seconds"]))
    return rows


def result_file(name, system):
    if name == "c-sparqlbench":
        return RESULTS / f"{system.lower()}.results.csv"
    return RESULTS / name / f"{system.lower()}.csv"


def load_benchmark(name, keep=None):
    data = {s: load(result_file(name, s), keep) for s in SYSTEMS}
    ids = set(data[SYSTEMS[0]])
    assert all(set(d) == ids for d in data.values()), f"query sets differ in {name}"
    return data


def execution_stats(rows):
    succ = [t for st, t in rows.values() if st == "S"]
    n_to = sum(st == "TO" for st, _ in rows.values())
    n_f = sum(st == "F" for st, _ in rows.values())
    tr_ex = sum(succ)
    tr_in = tr_ex + n_to * TAU
    aqet_ex, aqet_in = tr_ex / len(succ), tr_in / (len(succ) + n_to)
    return {"F": n_f, "TO": n_to, "S": len(succ),
            "TR_ex_min": tr_ex / 60, "TR_in_min": tr_in / 60,
            "AQET_ex_s": aqet_ex, "AQET_in_s": aqet_in,
            "QpS_ex": 1 / aqet_ex, "QpS_in": 1 / aqet_in}


def ranking(data, include_timeouts):
    ok = {"S", "TO"} if include_timeouts else {"S"}
    queries = sorted(q for q in data[SYSTEMS[0]]
                     if all(data[s][q][0] in ok for s in SYSTEMS))
    counts = {s: Counter() for s in SYSTEMS}
    for q in queries:
        t = {s: TAU if data[s][q][0] == "TO" else data[s][q][1] for s in SYSTEMS}
        for s in SYSTEMS:
            if data[s][q][0] == "TO":
                counts[s][len(SYSTEMS)] += 1
            else:
                counts[s][1 + sum(t[o] < t[s] for o in SYSTEMS)] += 1
    avg = {s: sum(r * c for r, c in counts[s].items()) / len(queries) for s in SYSTEMS}
    pos = {s: 1 + sum(round(avg[o], 2) < round(avg[s], 2) for o in SYSTEMS)
           for s in SYSTEMS}
    return queries, counts, avg, pos


def write(name, header, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"Wrote {OUT / name}")


def fmt(v, d=2):
    return f"{v:.{d}f}"


def main():
    cats = query_categories()
    csb = load_benchmark("c-sparqlbench", keep=set(cats))
    assert len(csb[SYSTEMS[0]]) == len(cats) == 226, len(cats)

    # Table 2
    rows = []
    for s in SYSTEMS:
        st = execution_stats(csb[s])
        rows.append([s, st["F"], st["TO"], st["S"], fmt(st["TR_ex_min"]), fmt(st["TR_in_min"]),
                     fmt(st["AQET_ex_s"]), fmt(st["AQET_in_s"]),
                     fmt(st["QpS_ex"], 3), fmt(st["QpS_in"], 3)])
    write("query_execution_summary.csv",
          ["System", "F", "TO", "S", "TR_ex_min", "TR_in_min", "AQET_ex_s", "AQET_in_s",
           "QpS_ex", "QpS_in"], rows)

    # Table 3
    rows = []
    for abbr, cat in CATEGORIES:
        qs = [q for q, c in cats.items() if c == cat]
        row = [abbr, len(qs)]
        for s in SYSTEMS:
            res = [csb[s][q] for q in qs]
            succ = [t for st, t in res if st == "S"]
            row += [len(succ), sum(st == "TO" for st, _ in res), sum(st == "F" for st, _ in res),
                    fmt(statistics.median(succ)) if succ else "--"]
        rows.append(row)
    write("per_category.csv",
          ["Category", "Queries"] + [f"{s}_{m}" for s in SYSTEMS for m in ("S", "TO", "F", "Med")],
          rows)

    # Table 4
    rows = []
    benchmarks = [("C-SPARQLBench", csb)]
    for name in ("Sparqloscope", "WatDiv"):
        if all(result_file(name.lower(), s).is_file() for s in SYSTEMS):
            benchmarks.append((name, load_benchmark(name.lower())))
        else:
            print(f"Skipping {name} ranking: no results in {RESULTS / name.lower()}")
    for name, data in benchmarks:
        for include in (False, True):
            queries, counts, avg, pos = ranking(data, include)
            for s in SYSTEMS:
                rows.append([name, "including" if include else "excluding", len(queries), s]
                            + [counts[s][r] for r in range(1, 5)] + [fmt(avg[s]), pos[s]])
    write("ranking.csv", ["Benchmark", "Timeouts", "Queries", "System",
                          "1st", "2nd", "3rd", "4th", "AvgRank", "Position"], rows)


if __name__ == "__main__":
    main()
