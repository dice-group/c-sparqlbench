#!/usr/bin/env python3
"""Combine the per-experiment Virtuoso result CSVs into virtuoso_UPDATE_results.csv.

Each experiment gets a title row, its own header (plus a Query column with
the text of the executed .ru file), and its result rows.
"""

import csv
import re
from pathlib import Path

STORE = "virtuoso"
BASE_DIR = Path(__file__).resolve().parent
OUTPUT = BASE_DIR / f"{STORE}_UPDATE_results.csv"

SECTIONS = [
    ("ADD", "add"),
    ("CLEAR", "clear"),
    ("COPY", "copy"),
    ("CREATE", "create"),
    ("DELETE DATA", "delete_data"),
    ("DELETE WHERE", "delete_where"),
    ("DROP", "drop"),
    ("INSERT DATA", "insert_data"),
    ("LOAD", "load"),
    ("MOVE", "move"),
    ("MODIFY WITH - INSERT CLAUSE", "modify_with/InsertClause"),
    ("MODIFY WITH - USING CLAUSE", "modify_with/UsingClause"),
]


def query_text(path):
    lines = [line.strip() for line in path.read_text().splitlines()]
    return " ".join(line for line in lines if line and not line.startswith("#"))


def main():
    rows = []

    for index, (title, folder) in enumerate(SECTIONS):
        directory = BASE_DIR / folder
        results = next(directory.glob(f"{STORE}_*_test_results.csv"))
        data = list(csv.reader(results.open()))
        header, body = data[0], data[1:]

        if index:
            rows.append([])
        rows.append([title])
        rows.append(header + ["Query"])

        load_requests = (
            re.findall(r"ut:request <([^>]+)>", (directory / "manifest.ttl").read_text())
            if folder == "load" else []
        )

        for position, row in enumerate(body):
            if "Request" in header:
                request = row[header.index("Request")]
            elif folder == "load":
                request = load_requests[position]
            else:
                request = row[0] + ".ru"
            rows.append(row + [query_text(directory / request)])

    with OUTPUT.open("w", newline="") as handle:
        csv.writer(handle).writerows(rows)

    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
