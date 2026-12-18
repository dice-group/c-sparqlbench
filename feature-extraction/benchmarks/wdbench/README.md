# WDBench - Wikidata Benchmark

This directory contains the WDBench (Wikidata Benchmark) query collection from [MillenniumDB/WDBench](https://github.com/MillenniumDB/WDBench). WDBench is a comprehensive SPARQL benchmark suite based on real Wikidata queries and designed to evaluate the performance and compliance of SPARQL query engines on Wikidata data.

## Overview

WDBench contains approximately **2,658 SPARQL queries** organized into 5 categories, each targeting different SPARQL language features and query patterns:

| Category | Queries | Description |
|----------|---------|-------------|
| **single_bgps** | 280 | Simple single-triple queries (Basic Graph Patterns) |
| **multiple_bgps** | 681 | Conjunctive queries with multiple Basic Graph Patterns |
| **opts** | 498 | Queries using OPTIONAL clauses for missing information |
| **paths** | 660 | SPARQL property path queries using regular expressions |
| **c2rpqs** | 539 | C2RPQs (Conjunctive Two-Way Regular Path Queries) |

## Data Source

### Original WDBench Repository
- **Source**: [MillenniumDB/WDBench](https://github.com/MillenniumDB/WDBench)
- **License**: Check the original repository for licensing information
- **Paper/Citation**: WDBench: Benchmarking Graph Data Management Systems

### Wikidata Data
- **Knowledge Graph**: [Wikidata](https://www.wikidata.org/)
- **Data Version**: Wikidata Truthy from 2021-06-23
- **Data Characteristics**: 
  - Cleaned data containing only direct properties (URIs matching `http://www.wikidata.org/prop/direct/P*`)
  - Removed triples with geo-datatypes (#wktLiteral)
  - Approximately 1.3 billion triples when loaded
- **Data Availability**: Available for download from [Figshare](https://figshare.com/s/50b7544ad6b1f51de060)

### Query Origin
- **Source**: Real queries from [Wikidata SPARQL Query Log](https://iccl.inf.tu-dresden.de/web/Wikidata_SPARQL_Logs/en)
- **Processing**: Queries extracted, filtered, and categorized by type (BGPs, properties, paths, etc.)
- **Filtering**: Queries containing errors or unsupported constructs were removed

## Directory Structure

```
wdbench/
├── README.md                 (this file)
├── single_bgps/              (280 queries)
│   ├── single_bgps_001.rq
│   ├── single_bgps_002.rq
│   └── ...
├── multiple_bgps/            (681 queries)
│   ├── multiple_bgps_001.rq
│   └── ...
├── opts/                     (498 queries)
│   ├── opts_001.rq
│   └── ...
├── paths/                    (660 queries)
│   ├── paths_001.rq
│   └── ...
└── c2rpqs/                   (539 queries)
    ├── c2rpqs_001.rq
    └── ...
```

## Query Categories

### 1. Single BGPs (single_bgps_*.rq)
Simple queries with a single triple pattern. Used to test basic query execution and index utilization.

**Example**:
```sparql
PREFIX wd: <http://www.wikidata.org/entity/>

SELECT ?x1 ?x2 WHERE {
  wd:Q10990 ?x1 ?x2 .
}
```

**Features tested**:
- Subject-only lookup
- Predicate wildcards
- Object wildcards
- Index efficiency

### 2. Multiple BGPs (multiple_bgps_*.rq)
Conjunctive queries with multiple Basic Graph Patterns. Used to test join planning and execution.

**Example**:
```sparql
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>

SELECT ?x1 ?x2 ?x3 WHERE {
  wd:Q42 wdt:P31 ?x1 ;
         wdt:P27 ?x2 ;
         wdt:P54 ?x3 .
}
```

**Features tested**:
- Join optimization
- Multiple triple patterns
- Cardinality estimation
- Query planning

### 3. Optionals (opts_*.rq)
Queries using OPTIONAL clauses for handling missing information.

**Example**:
```sparql
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>

SELECT ?x1 ?x2 ?x3 WHERE {
  wd:Q5 wdt:P31 ?x1 .
  OPTIONAL { ?x1 wdt:P279 ?x2 }
  OPTIONAL { ?x1 wdt:P361 ?x3 }
}
```

**Features tested**:
- OPTIONAL clause handling
- Null handling
- Outer join semantics
- Partial pattern matching

### 4. Property Paths (paths_*.rq)
Queries using SPARQL property paths with regular expressions (e.g., `+`, `*`, `?`).

**Example**:
```sparql
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>

SELECT ?x1 ?x2 WHERE {
  wd:Q42 wdt:P279* ?x1 .
}
```

**Features tested**:
- Path operators: `*` (zero or more), `+` (one or more), `?` (zero or one)
- Transitive closure
- Graph traversal
- Path expression optimization

### 5. C2RPQs (c2rpqs_*.rq)
Conjunctive Two-Way Regular Path Queries - complex queries combining multiple path patterns.

**Example**:
```sparql
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>

SELECT ?x1 ?x2 WHERE {
  wd:Q42 wdt:P27*/wdt:P31 ?x1 .
  ?x1 wdt:P131+ ?x2 .
}
```

**Features tested**:
- Complex path expressions
- Path composition
- Multiple conjunctive conditions
- Advanced optimization requirements

## Wikidata Namespaces

Queries use standard Wikidata RDF vocabulary:

| Prefix | Namespace | Purpose |
|--------|-----------|---------|
| `wd:` | `http://www.wikidata.org/entity/` | Wikidata entities (Q numbers) |
| `wdt:` | `http://www.wikidata.org/prop/direct/` | Direct properties (P numbers) |
| `p:` | `http://www.wikidata.org/prop/` | Statement properties (full statements with qualifiers) |
| `ps:` | `http://www.wikidata.org/prop/statement/` | Statement values |
| `pq:` | `http://www.wikidata.org/prop/qualifier/` | Statement qualifiers |
| `rdfs:` | `http://www.w3.org/2000/01/rdf-schema#` | Schema (labels, comments) |

## Running the Benchmark

### Prerequisites
- Wikidata RDF data loaded into your SPARQL endpoint
- SPARQL 1.1 compliant endpoint (Virtuoso, Apache Jena, Qlever, Tentris, etc.)
- Access to query execution API

### Steps

1. **Load Wikidata**: Download and load Wikidata Truthy (2021-06-23) filtered data into your endpoint
   - For Apache Jena: Use `tdbloader2`
   - For Virtuoso: Use `ld_dir()` and `rdf_loader_run()`
   - For Qlever: Use native index builder
   - For Tentris: Use native indexing

2. **Execute Queries**: Run each .rq file against your endpoint
   ```bash
   curl -X POST http://endpoint:port/sparql \
     --data-urlencode query@single_bgps_001.rq
   ```

3. **Collect Metrics**: Record for each query:
   - Execution time (ms)
   - Result count
   - CPU usage
   - Memory usage (if available)
   - Success/failure status

4. **Analyze Results**: Compare performance across different query types and endpoints

## Expected Characteristics

### Query Complexity
- **single_bgps**: O(1) joins, simple scans
- **multiple_bgps**: O(2-5) joins, typical query plans
- **opts**: Variable result sizes, null handling
- **paths**: Graph traversal, potentially expensive
- **c2rpqs**: Most complex, multiple path operations

### Result Sizes
- **single_bgps**: Varies widely (1-100K results)
- **multiple_bgps**: Smaller (1-10K results) due to joins
- **opts**: Larger than multiple_bgps (some null cases)
- **paths**: Varies (depends on path depth)
- **c2rpqs**: Generally small (1-1K results)

## Performance Comparison

This benchmark can be used to compare:
- **Query engines**: Virtuoso vs Jena vs Qlever vs Tentris vs MillenniumDB
- **Language features**: Which SPARQL features are optimized?
- **Index strategies**: SPO vs PSO vs OSP orderings
- **Join algorithms**: Hash joins vs nested loops
- **Path execution**: Graph traversal efficiency

## Notes

- These queries are designed for **semantic/graph queries** testing, not full-text search
- Expected to run against **Wikidata-sized datasets** (billions of triples)
- Some queries may be slow depending on endpoint implementation
- C2RPQs are the most challenging and likely to timeout on some engines

## Citation

If you use WDBench in your research, please cite:

```
@inproceedings{WDBench2021,
  author = {Fernández, Javier D. and Chaves-Fraga, David and Martínez-Rojas, ... },
  title = {WDBench: a SPARQL benchmark for large-scale RDF ...},
  year = {2021},
  booktitle = {...}
}
```

See the original repository for complete citation information.

## References

- **Wikidata**: https://www.wikidata.org/
- **Wikidata Query Service**: https://query.wikidata.org/
- **WDBench Repository**: https://github.com/MillenniumDB/WDBench
- **Wikidata Query Log**: https://iccl.inf.tu-dresden.de/web/Wikidata_SPARQL_Logs/
- **Data Download**: https://figshare.com/s/50b7544ad6b1f51de060

## License

Queries derived from Wikidata (CC0 Public Domain). See original WDBench repository for licensing details.
