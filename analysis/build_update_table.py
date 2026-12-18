#!/usr/bin/env python3
"""Build the update-results table (Table 5) from the per-operation result CSVs.

Reads update_runner/update_<store>/<operation>/<store>_*_test_results.csv for
Fuseki, Virtuoso, QLever and Tentris and writes
analysis/output/update_results.csv.
PS = passed tests / selected tests, T = total runtime in seconds.

Usage: python3 analysis/build_update_table.py
"""

import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO / "update_runner"
OUTPUT = Path(__file__).resolve().parent / "output" / "update_results.csv"

STORES = [("fuseki", "Fuseki"), ("virtuoso", "Virtuoso"),
          ("qlever", "QLever"), ("tentris", "Tentris")]

# Modify = DELETE/INSERT WHERE, i.e. the InsertClause (WITH) and UsingClause tests
OPERATIONS = [
    ("Load", ["load"]),
    ("Clear", ["clear"]),
    ("Copy", ["copy"]),
    ("Drop", ["drop"]),
    ("Create", ["create"]),
    ("Add", ["add"]),
    ("Move", ["move"]),
    ("InsertData", ["insert_data"]),
    ("DeleteData", ["delete_data"]),
    ("DeleteWhere", ["delete_where"]),
    ("Modify", ["modify_with/InsertClause", "modify_with/UsingClause"]),
]


def column(row, prefix):
    return next(key for key in row if key and key.lower().startswith(prefix))


def summarize(store, folders):
    passed = total = 0
    runtime = 0.0
    for folder in folders:
        directory = RESULTS_DIR / f"update_{store}" / folder
        results = next(directory.glob(f"{store}_*_test_results.csv"))
        rows = list(csv.DictReader(results.open()))
        result_key, runtime_key = column(rows[0], "result"), column(rows[0], "runtime")
        passed += sum(row[result_key] == "PASS" for row in rows)
        total += len(rows)
        runtime += sum(float(row[runtime_key] or 0) for row in rows)
    return f"{passed}/{total}", f"{runtime:.2f}"


def main():
    header = ["Operation"] + [f"{name}_{m}" for _, name in STORES for m in ("PS", "T")]
    rows = []
    for label, folders in OPERATIONS:
        row = [label]
        for store, _ in STORES:
            row.extend(summarize(store, folders))
        rows.append(row)
    total = ["Total"]
    for store, _ in STORES:
        total.extend(summarize(store, [f for _, folders in OPERATIONS for f in folders]))
    rows.append(total)

    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
