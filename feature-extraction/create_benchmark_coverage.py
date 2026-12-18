#!/usr/bin/env python3
"""
Benchmark coverage analysis.

For every benchmark in benchmarks/ all SPARQL query/update files (.rq, .ru,
.sparql) are parsed with rdflib and checked against the 122 SPARQL 1.1
features defined in categories/*.csv. Per category, coverage is the share of
the category's features that occur in at least one query of the benchmark.
Overall coverage is the weighted mean of the category coverages, where each
category is weighted by its share of all 122 features (categories/OverAll.csv).
This equals (#covered features) / 122.

C-SPARQLBench itself is read from C-SPARQLBench/ at the repository root
(read-only query categories and Update/).

Outputs (feature-extraction/output/):
  sparql_coverage.csv          coverage per benchmark and category (Table 1)
  csparqlbench_categories.csv  features, covered features and queries per
                               C-SPARQLBench category

Usage: python3 feature-extraction/create_benchmark_coverage.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sparql_ast_extractor import (CATEGORY_FEATURES, SPARQLQueryParser,
                                  find_query_files, total_feature_count)

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
BENCHMARKS_DIR = ROOT / 'benchmarks'
CATEGORIES_DIR = ROOT / 'categories'
OUT_DIR = ROOT / 'output'
OUT_CSV = OUT_DIR / 'sparql_coverage.csv'
OUT_CATS_CSV = OUT_DIR / 'csparqlbench_categories.csv'
# C-SPARQLBench: read-only queries and update requests
CSPARQLBENCH_DIR = REPO / 'C-SPARQLBench'
CSPARQLBENCH_PATHS = [CSPARQLBENCH_DIR]

# Table columns: (category, column label, caption name)
COLUMNS = [
    ('BuiltInCall', 'B', 'BuiltInCall'),
    ('Expression', 'E', 'Expression'),
    ('Path', 'P', 'Property Path'),
    ('QueryForm', 'Q', 'Query Form'),
    ('Service', 'S', 'Service'),
    ('SolutionModifier', 'SM', 'Solution Modifier'),
    ('Update', 'U', 'Update'),
    ('SubQuery', 'SQ', 'SubQuery'),
    ('Miscellaneous', 'M', 'Miscellaneous'),
]

# Table rows in paper order: (benchmark folder, display name)
BENCHMARKS = [
    ('ldbc', 'LDBC'),
    ('sparqloscope', 'Sparqloscope'),
    ('feasible', 'FEASIBLE'),
    ('bsbm', 'BSBM'),
    ('biobench', 'BioBench'),
    ('dbpsb', 'DBPSB'),
    ('sp2b', 'sp2Bench'),
    ('bowlognaBench', 'BowlognaBench'),
    ('wdbench', 'WDBench'),
    ('trainbench', 'TrainBench'),
    ('fishmark', 'FishMark'),
    ('watdiv', 'WatDiv'),
    ('C-SPARQLBench', 'C-SPARQLBench'),
]


def load_category_counts() -> dict:
    """Feature count per category from categories/OverAll.csv."""
    counts = {}
    with open(CATEGORIES_DIR / 'OverAll.csv', newline='', encoding='utf-8') as f:
        for row in csv.reader(f):
            cells = [c.strip() for c in row]
            if len(cells) > 2 and cells[1] and cells[2].isdigit():
                name = 'SubQuery' if cells[1].lower() == 'subquery' else cells[1]
                if name.lower() != 'total':
                    counts[name] = int(cells[2])
    return counts


def category_weights() -> dict:
    counts = load_category_counts()
    for cat, feats in CATEGORY_FEATURES.items():
        if counts.get(cat) != len(feats):
            raise SystemExit(f'Feature count mismatch for {cat}: '
                             f'OverAll.csv={counts.get(cat)}, extractor={len(feats)}')
    total = sum(counts.values())
    assert total == total_feature_count()
    return {cat: 100.0 * n / total for cat, n in counts.items()}


def analyze_benchmark(path) -> dict:
    paths = path if isinstance(path, list) else [path]
    features, n_files, failed = set(), 0, []
    for qf in (f for p in paths for f in find_query_files(p)):
        text = qf.read_text(encoding='utf-8', errors='ignore')
        if not text.strip():
            continue
        n_files += 1
        parser = SPARQLQueryParser(text)
        if parser.parsed:
            features |= parser.get_features()
        else:
            failed.append((qf, parser.error))
    coverage = {cat: 100.0 * len(features & set(feats)) / len(feats)
                for cat, feats in CATEGORY_FEATURES.items()}
    return {'features': features, 'coverage': coverage,
            'files': n_files, 'failed': failed}


def overall(coverage: dict, weights: dict) -> float:
    return sum(coverage[cat] * weights[cat] / 100.0 for cat in weights)


def write_csv(results: list, weights: dict):
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Benchmark']
                   + [f'{cat}({weights[cat]:.1f}%)' for cat, _, _ in COLUMNS]
                   + ['Overall Coverage(%)', 'Covered Features', 'Query Files',
                      'Unparsable Files'])
        for name, r in results:
            w.writerow([name]
                       + [f"{r['coverage'][cat]:.1f}" for cat, _, _ in COLUMNS]
                       + [f"{r['overall']:.1f}",
                          f"{len(r['features'])}/{total_feature_count()}",
                          r['files'], len(r['failed'])])


# C-SPARQLBench category folders (category, folder, display name)
CSPARQLBENCH_CATEGORIES = [
    ('BuiltInCall', CSPARQLBENCH_DIR / 'BuiltInCall', 'BuiltInCall'),
    ('Expression', CSPARQLBENCH_DIR / 'Expression', 'Expression'),
    ('Path', CSPARQLBENCH_DIR / 'Path', 'Property Path'),
    ('QueryForm', CSPARQLBENCH_DIR / 'QueryForm', 'Query Form'),
    ('Service', CSPARQLBENCH_DIR / 'Service', 'Service'),
    ('SolutionModifier', CSPARQLBENCH_DIR / 'SolutionModifier', 'Solution Modifier'),
    ('Update', CSPARQLBENCH_DIR / 'Update', 'Update'),
    ('SubQuery', CSPARQLBENCH_DIR / 'SubQuery', 'SubQuery'),
    ('Miscellaneous', CSPARQLBENCH_DIR / 'miss', 'Miscellaneous'),
]


def analyze_csparqlbench(weights: dict) -> list:
    """Per category: #features, #features covered by the category's own
    queries, #queries and weight."""
    rows = []
    for cat, folder, name in CSPARQLBENCH_CATEGORIES:
        r = analyze_benchmark(folder)
        if r['failed']:
            raise SystemExit(f'Unparsable C-SPARQLBench queries: {r["failed"]}')
        covered = len(r['features'] & set(CATEGORY_FEATURES[cat]))
        rows.append({'category': name, 'features': len(CATEGORY_FEATURES[cat]),
                     'covered': covered, 'queries': r['files'],
                     'weight': weights[cat]})
    return rows


def write_csparqlbench_csv(rows: list):
    OUT_CATS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CATS_CSV, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Category', 'Features', 'Covered Features', 'Queries', 'Weight(%)'])
        for r in rows:
            w.writerow([r['category'], r['features'], r['covered'], r['queries'],
                        f"{r['weight']:.1f}"])
        w.writerow(['Total', sum(r['features'] for r in rows),
                    sum(r['covered'] for r in rows), sum(r['queries'] for r in rows),
                    f"{sum(r['weight'] for r in rows):.1f}"])


def main():
    weights = category_weights()
    print(f'{total_feature_count()} features; weights: '
          + ', '.join(f'{c} {w:.2f}%' for c, w in weights.items()))
    results = []
    for folder, name in BENCHMARKS:
        path = CSPARQLBENCH_PATHS if folder == 'C-SPARQLBench' else BENCHMARKS_DIR / folder
        if isinstance(path, Path) and not path.is_dir():
            print(f'  missing benchmark folder: {path}')
            continue
        r = analyze_benchmark(path)
        r['overall'] = overall(r['coverage'], weights)
        results.append((name, r))
        print(f"{name:15s} files={r['files']:5d} unparsable={len(r['failed']):4d} "
              f"covered={len(r['features']):3d}/{total_feature_count()} "
              + ' '.join(f"{lab}={r['coverage'][cat]:5.1f}" for cat, lab, _ in COLUMNS)
              + f" Overall={r['overall']:.1f}")
        for qf, err in r['failed'][:3]:
            print(f'    unparsable: {qf.relative_to(REPO)} ({err})')
    write_csv(results, weights)
    cat_rows = analyze_csparqlbench(weights)
    write_csparqlbench_csv(cat_rows)
    for out in (OUT_CSV, OUT_CATS_CSV):
        print(f'Wrote {out}')


if __name__ == '__main__':
    main()
