#!/usr/bin/env python3
"""
USING Clause Benchmark Test Runner for Wikidata using Tentris
Tests USING clause operations on real Wikidata subgraph data.

Environment Variables:
  TENTRIS_URL       - Tentris base URL (default: http://127.0.0.1:9080)
  SPARQL_ENDPOINT / SPARQL_UPDATE_ENDPOINT - override /sparql and /update
  TENTRIS_USER / TENTRIS_PASSWORD - Basic auth credentials (default: none)
  LOAD_BATCH_SIZE   - Triples per batch (default: 1000)
"""

import base64
import csv
import time
import urllib.error
import urllib.parse
import urllib.request
import json
import sys
import os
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

CSV_FILE = BASE_DIR / "tentris_using_clause_test_results.csv"

DEFAULT_GRAPH = "http://example.org/default"
LOAD_BATCH_SIZE = int(os.environ.get('LOAD_BATCH_SIZE', '1000'))

# Test graphs used
TEST_GRAPHS = {
    "g01": "http://example.org/g01",
    "g02": "http://example.org/g02",
    "g03": "http://example.org/g03",
}

# Additional cleanup graphs
CLEANUP_GRAPHS = [
    "http://example.org/default",
]


# ============================================================
# Logging
# ============================================================

def log_config():
    """Log configuration for debugging."""
    print("\n>>> CONFIGURATION")
    print(f"  SPARQL Endpoint: {SPARQL_ENDPOINT}")
    print(f"  SPARQL Update Endpoint: {SPARQL_UPDATE_ENDPOINT}")
    print(f"  Batch Size: {LOAD_BATCH_SIZE}")
    print(f"  Test Directory: {BASE_DIR}")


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
    time.sleep(1)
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

def run_single_test(test_num, test_id, test_name, query_file, data_graphs, operation_type, measured_graphs, expected_change):
    """Run a single test."""
    
    print(f"\n{'='*70}")
    print(f"[{test_num}] {test_id}: {test_name}")
    print(f"{'='*70}")
    
    if not query_file.exists():
        print(f"  ✗ Query file not found: {query_file}")
        return None
    
    try:
        # LOAD DATA PHASE
        print("\n  [LOAD PHASE]")
        pre_count = 0
        loaded_graphs = {}
        
        for graph_id in data_graphs:
            graph_uri = TEST_GRAPHS[graph_id]
            ttl_file = BASE_DIR / f"{graph_id}.ttl"
            count = load_ttl_into_graph(ttl_file, graph_uri)
            pre_count += count
            loaded_graphs[graph_id] = count
        
        if pre_count == 0:
            print("  ✗ No data loaded, skipping test")
            return {
                "test_id": test_id,
                "test_name": test_name,
                "runtime_seconds": 0,
                "result": "SKIP",
                "pre_triples": 0,
                "post_triples": 0,
                "modified": 0,
                "operation": operation_type,
                "notes": "No data loaded",
            }
        
        # Wait for indexing
        time.sleep(2)
        
        # Verify pre-count
        verify_pre = sum(count_triples_in_graph(g) for g in measured_graphs)
        print(f"  Verified pre-count: {verify_pre}")
        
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
                "modified": 0,
                "operation": operation_type,
                "notes": "Query execution failed",
            }
        
        # Wait for Tentris to process
        time.sleep(2)
        
        # COUNT RESULTS PHASE
        print("\n  [VERIFY PHASE]")
        post_count = sum(count_triples_in_graph(g) for g in measured_graphs)
        print(f"  Verified post-count: {post_count}")
        
        change = post_count - verify_pre
        modified = abs(change)
        
        if change == expected_change:
            result = "PASS"
            notes = f"{operation_type} changed {change:+d} triples (expected {expected_change:+d})"
            print(f"  ✓ PASS - Changed {change:+d} triples")
        else:
            result = "FAIL"
            notes = f"{operation_type} changed {change:+d} triples (expected {expected_change:+d})"
            print(f"  ✗ FAIL - Changed {change:+d}, expected {expected_change:+d}")
        
        return {
            "test_id": test_id,
            "test_name": test_name,
            "runtime_seconds": runtime,
            "result": result,
            "pre_triples": verify_pre,
            "post_triples": post_count,
            "modified": modified,
            "operation": operation_type,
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
            "modified": 0,
            "operation": operation_type,
            "notes": str(e),
        }


# ============================================================
# Main
# ============================================================

def main():
    """Main test suite."""
    
    log_config()
    
    print(f"\n{'='*70}")
    print("SPARQL 1.1 USING Clause Benchmark")
    print("Wikidata Queries - Tentris")
    print(f"{'='*70}")
    
    # PRE-EXPERIMENT CLEANUP
    print("\n>>> PRE-EXPERIMENT CLEANUP")
    cleanup_all_test_graphs()
    time.sleep(1)
    
    # Define tests
    tests = [
        {
            "id": "delete-using-01",
            "name": "DELETE USING: Remove all triples of taxa from g01",
            "query": BASE_DIR / "delete-using-01.ru",
            "data": ["g01"],
            "operation": "DELETE",
            "measured": [TEST_GRAPHS["g01"]],
            "expected": -58059,
        },
        {
            "id": "delete-using-02",
            "name": "DELETE USING: Remove properties by NCBI Gene ID",
            "query": BASE_DIR / "delete-using-02.ru",
            "data": ["g02"],
            "operation": "DELETE",
            "measured": [TEST_GRAPHS["g02"]],
            "expected": -201,
        },
        {
            "id": "insert-using-01",
            "name": "INSERT USING: Copy UniProt IDs from two graphs",
            "query": BASE_DIR / "insert-using-01.ru",
            "data": ["g01", "g02"],
            "operation": "INSERT",
            "measured": [DEFAULT_GRAPH],
            "expected": 665,
        },
        {
            "id": "insert-using-02",
            "name": "INSERT USING: Add property to genes with NCBI Gene ID",
            "query": BASE_DIR / "insert-using-02.ru",
            "data": ["g03"],
            "operation": "INSERT",
            "measured": [DEFAULT_GRAPH],
            "expected": 186,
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
            test["operation"],
            test["measured"],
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
            "modified",
            "operation",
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
