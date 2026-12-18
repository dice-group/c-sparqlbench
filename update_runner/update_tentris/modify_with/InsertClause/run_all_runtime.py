#!/usr/bin/env python3
"""
INSERT WITH Benchmark Test Runner for Wikidata using Tentris
Tests INSERT WITH operations on real Wikidata subgraph data.
"""

import base64
import csv
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import json
import sys
from pathlib import Path

from rdflib import Graph


# ============================================================
# Configuration
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# Tentris server (dedicated instance; see ../../README.md)
TENTRIS_URL = os.environ.get(
    "TENTRIS_URL", "http://127.0.0.1:9080"
).rstrip("/")
SPARQL_UPDATE_ENDPOINT = os.environ.get(
    "SPARQL_UPDATE_ENDPOINT", f"{TENTRIS_URL}/update"
)
SPARQL_ENDPOINT = os.environ.get(
    "SPARQL_ENDPOINT", f"{TENTRIS_URL}/sparql"
)

# Authentication is off by default in Tentris; set both to enable Basic auth
TENTRIS_USER = os.environ.get("TENTRIS_USER", "")
TENTRIS_PASSWORD = os.environ.get("TENTRIS_PASSWORD", "")

CSV_FILE = BASE_DIR / "tentris_insert_with_test_results.csv"

DEFAULT_GRAPH = "http://example.org/default"
LOAD_BATCH_SIZE = 1000

# Data file stem -> graph IRI; must match the WITH <graph> of the queries
TEST_GRAPHS = {
    "g01": "http://example.org/g1",
}

CLEANUP_GRAPHS = [
    "http://example.org/default",
]


# ============================================================
# Tentris SPARQL Protocol over HTTP (/update, /sparql)
# ============================================================

def _headers(content_type, accept=None):
    headers = {"Content-Type": content_type}
    if accept:
        headers["Accept"] = accept
    if TENTRIS_USER:
        token = base64.b64encode(
            f"{TENTRIS_USER}:{TENTRIS_PASSWORD}".encode("utf-8")
        ).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
    return headers


def sparql_query(query_str, endpoint=None, timeout=60):
    """Execute a SPARQL query via the /sparql endpoint (JSON results)."""
    request = urllib.request.Request(
        endpoint or SPARQL_ENDPOINT,
        data=query_str.encode("utf-8"),
        headers=_headers(
            "application/sparql-query",
            "application/sparql-results+json"
        ),
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except Exception as e:
        print(f"ERROR in SPARQL query: {e}")
        return None


def run_update(update, desc=""):
    """Execute a SPARQL update via the /update endpoint."""
    request = urllib.request.Request(
        SPARQL_UPDATE_ENDPOINT,
        data=update.encode("utf-8"),
        headers=_headers("application/sparql-update"),
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300):
            pass

        if desc:
            print(f"  ✓ {desc}")
        return True

    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        print(f"  ✗ Update rejected (HTTP {e.code}): {desc}")
        print(f"    {body}")
        return False
    except Exception as e:
        print(f"  ✗ Update failed ({desc}): {e}")
        return False


# ============================================================
# Graph Management
# ============================================================

def count_triples_in_graph(graph_uri):
    """Count triples in a graph via HTTP."""
    query = f"""
    SELECT (COUNT(*) AS ?count) 
    WHERE {{ 
        GRAPH <{graph_uri}> {{ ?s ?p ?o }} 
    }}
    """
    
    result = sparql_query(query)
    if result and "results" in result and "bindings" in result["results"]:
        bindings = result["results"]["bindings"]
        if bindings and "count" in bindings[0]:
            return int(bindings[0]["count"]["value"])
    return 0


def clear_graph(graph_uri):
    """Drop a graph over HTTP."""
    command = f"DROP SILENT GRAPH <{graph_uri}>"
    run_update(command, f"Dropping {graph_uri.split('/')[-1]}")


def load_ttl_into_graph(ttl_file, graph_uri):
    """Load TTL file into a graph."""
    
    if not ttl_file.exists():
        print(f"  ✗ File not found: {ttl_file}")
        return 0
    
    try:
        graph = Graph()
        graph.parse(ttl_file, format="turtle")
    except Exception as e:
        print(f"  ✗ Failed to parse {ttl_file.name}: {e}")
        return 0
    
    triples = list(graph)
    if not triples:
        print(f"  ⚠ No triples in {ttl_file.name}")
        return 0
    
    print(f"  Loading {ttl_file.name}: {len(triples)} triples into {graph_uri.split('/')[-1]}...")
    
    # Load in batches
    for batch_idx in range(0, len(triples), LOAD_BATCH_SIZE):
        batch = triples[batch_idx:batch_idx + LOAD_BATCH_SIZE]
        triple_text = " ".join(
            f"{s.n3()} {p.n3()} {o.n3()} ."
            for s, p, o in batch
        )
        
        insert_cmd = (
            f"INSERT DATA {{ "
            f"GRAPH <{graph_uri}> {{ "
            f"{triple_text} "
            f"}} "
            f"}}"
        )
        
        if not run_update(insert_cmd):
            print(f"    ✗ Failed at batch {batch_idx // LOAD_BATCH_SIZE + 1}")
            return 0
    
    # Verify load
    time.sleep(1)  # Let Tentris index
    actual = count_triples_in_graph(graph_uri)
    print(f"    ✓ Loaded {actual}/{len(triples)} triples")
    return actual


# ============================================================
# Cleanup
# ============================================================

def cleanup_all_test_graphs():
    """Remove all test graphs."""
    print("\n>>> CLEANUP PHASE")
    run_update("CLEAR ALL", "Clearing all graphs")
    
    # Clear main test graphs
    for graph_id, graph_uri in TEST_GRAPHS.items():
        clear_graph(graph_uri)
    
    # Clear additional cleanup graphs
    for graph_uri in CLEANUP_GRAPHS:
        clear_graph(graph_uri)
    
    # Verify cleanup
    time.sleep(1)
    for graph_id, graph_uri in TEST_GRAPHS.items():
        count = count_triples_in_graph(graph_uri)
        if count == 0:
            print(f"    ✓ {graph_id} is empty")
        else:
            print(f"    ⚠ {graph_id} still has {count} triples")
    
    # Verify additional graphs
    for graph_uri in CLEANUP_GRAPHS:
        count = count_triples_in_graph(graph_uri)
        graph_name = graph_uri.split("/")[-1]
        if count == 0:
            print(f"    ✓ {graph_name} is empty")
        else:
            print(f"    ⚠ {graph_name} still has {count} triples")


# ============================================================
# Test Execution
# ============================================================

def run_single_test(test_num, test_id, test_name, query_file, data_graph, expected_inserted):
    """Run a single test."""
    
    print(f"\n{'='*70}")
    print(f"[{test_num}] {test_id}: {test_name}")
    print(f"{'='*70}")
    
    if not query_file.exists():
        print(f"  ✗ Query file not found: {query_file}")
        return None
    
    graph_uri = TEST_GRAPHS[data_graph]
    
    try:
        # LOAD DATA PHASE
        print("\n  [LOAD PHASE]")
        ttl_file = BASE_DIR / f"{data_graph}.ttl"
        pre_count = load_ttl_into_graph(ttl_file, graph_uri)
        
        if pre_count == 0:
            print("  ✗ No data loaded, skipping test")
            return {
                "test_id": test_id,
                "test_name": test_name,
                "runtime_seconds": 0,
                "result": "SKIP",
                "pre_triples": 0,
                "post_triples": 0,
                "inserted": 0,
                "notes": "No data loaded",
            }
        
        # Wait for indexing
        time.sleep(2)
        
        # Verify pre-count
        verify_pre = count_triples_in_graph(graph_uri)
        print(f"  Verified pre-insert count: {verify_pre}")
        
        # EXECUTE UPDATE PHASE
        print("\n  [UPDATE PHASE]")
        query_text = query_file.read_text().strip()
        
        update_command = query_text
        
        start_time = time.perf_counter()
        success = run_update(update_command, f"Executing {test_id}")
        runtime = time.perf_counter() - start_time
        
        if not success:
            print("  ✗ Query execution failed")
            return {
                "test_id": test_id,
                "test_name": test_name,
                "runtime_seconds": runtime,
                "result": "FAIL",
                "pre_triples": verify_pre,
                "post_triples": 0,
                "inserted": 0,
                "notes": "Query execution failed",
            }
        
        # Wait for Tentris to process
        time.sleep(2)
        
        # COUNT RESULTS PHASE
        print("\n  [VERIFY PHASE]")
        post_count = count_triples_in_graph(graph_uri)
        print(f"  Verified post-insert count: {post_count}")
        
        inserted = post_count - verify_pre
        
        # Determine result
        if inserted == expected_inserted:
            result = "PASS"
            notes = f"Inserted {inserted} triples (expected {expected_inserted})"
            print(f"  ✓ PASS - Inserted {inserted} triples")
        else:
            result = "FAIL"
            notes = f"Inserted {inserted} triples (expected {expected_inserted})"
            print(f"  ✗ FAIL - Inserted {inserted}, expected {expected_inserted}")
        
        return {
            "test_id": test_id,
            "test_name": test_name,
            "runtime_seconds": runtime,
            "result": result,
            "pre_triples": verify_pre,
            "post_triples": post_count,
            "inserted": inserted,
            "notes": notes,
        }
        
    except Exception as e:
        print(f"  ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {
            "test_id": test_id,
            "test_name": test_name,
            "runtime_seconds": 0,
            "result": "ERROR",
            "pre_triples": 0,
            "post_triples": 0,
            "inserted": 0,
            "notes": str(e),
        }


# ============================================================
# Main
# ============================================================

def main():
    """Main test suite."""
    
    print(f"\n{'='*70}")
    print("SPARQL 1.1 INSERT WITH Benchmark")
    print("Wikidata Queries - Tentris")
    print(f"{'='*70}")
    
    # PRE-EXPERIMENT CLEANUP
    print("\n>>> PRE-EXPERIMENT CLEANUP")
    cleanup_all_test_graphs()
    time.sleep(1)
    
    # Define tests
    tests = [
        {
            "id": "insert-with-01",
            "name": "INSERT WITH: Add end date to organizations",
            "query": BASE_DIR / "insert-with-01.ru",
            "data": "g01",
            "expected": 19353,
        },
        {
            "id": "insert-with-02",
            "name": "INSERT WITH: Add start date to classified items",
            "query": BASE_DIR / "insert-with-02.ru",
            "data": "g01",
            "expected": 19353,
        },
        {
            "id": "insert-with-03",
            "name": "INSERT WITH: Add animal classification to gene IDs",
            "query": BASE_DIR / "insert-with-03.ru",
            "data": "g01",
            "expected": 189,
        },
        {
            "id": "insert-with-04",
            "name": "INSERT WITH: Copy UniProt IDs to new property",
            "query": BASE_DIR / "insert-with-04.ru",
            "data": "g01",
            "expected": 454,
        },
    ]
    
    results = []
    
    # Run tests
    print("\n>>> RUNNING TESTS")
    for idx, test in enumerate(tests, 1):
        result = run_single_test(
            idx,
            test["id"],
            test["name"],
            test["query"],
            test["data"],
            test["expected"]
        )
        if result:
            results.append(result)
        
        # Cleanup after each test
        print(f"\n  [CLEANUP AFTER TEST {idx}]")
        cleanup_all_test_graphs()
        time.sleep(1)
    
    # POST-EXPERIMENT CLEANUP
    print("\n>>> POST-EXPERIMENT CLEANUP")
    cleanup_all_test_graphs()
    time.sleep(1)
    
    # Save results
    print(f"\n>>> SAVING RESULTS")
    with open(CSV_FILE, "w", newline="") as f:
        fieldnames = [
            "test_id",
            "test_name",
            "runtime_seconds",
            "result",
            "pre_triples",
            "post_triples",
            "inserted",
            "notes",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    
    print(f"✓ Results saved to {CSV_FILE}")
    
    # Summary
    print(f"\n{'='*70}")
    passed = sum(1 for r in results if r["result"] == "PASS")
    failed = sum(1 for r in results if r["result"] == "FAIL")
    errors = sum(1 for r in results if r["result"] == "ERROR")
    
    print(f"RESULTS: {passed} PASS, {failed} FAIL, {errors} ERROR")
    print(f"{'='*70}\n")
    
    return 0 if (passed + failed + errors) > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
