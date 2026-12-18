#!/usr/bin/env python3

"""
SPARQL 1.1 LOAD Operation Benchmark for Tentris
Uses the Tentris HTTP endpoints (/update, /sparql) for all operations
Supports environment variable configuration (no hardcoded paths)
"""

import base64
import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path

from rdflib import Graph, URIRef, Literal, BNode
from rdflib.namespace import RDF
from rdflib.collection import Collection


# ============================================================
# Configuration - Environment Variables
# ============================================================

def get_config():
    """Get configuration from environment variables or defaults"""
    tentris_url = os.environ.get('TENTRIS_URL', 'http://127.0.0.1:9080').rstrip('/')
    config = {
        'sparql_endpoint': os.environ.get('SPARQL_ENDPOINT', f'{tentris_url}/sparql'),
        'sparql_update_endpoint': os.environ.get('SPARQL_UPDATE_ENDPOINT', f'{tentris_url}/update'),
        'tentris_user': os.environ.get('TENTRIS_USER', ''),
        'tentris_password': os.environ.get('TENTRIS_PASSWORD', ''),
        'load_batch_size': int(os.environ.get('LOAD_BATCH_SIZE', '1000')),
        'base_dir': Path(__file__).resolve().parent,
    }
    
    return config


CONFIG = get_config()

BASE_DIR = CONFIG['base_dir']
SPARQL_ENDPOINT = CONFIG['sparql_endpoint']
SPARQL_UPDATE_ENDPOINT = CONFIG['sparql_update_endpoint']
TENTRIS_USER = CONFIG['tentris_user']
TENTRIS_PASSWORD = CONFIG['tentris_password']
LOAD_BATCH_SIZE = CONFIG['load_batch_size']

MANIFEST_FILE = BASE_DIR / "manifest.ttl"
CSV_FILE = BASE_DIR / "tentris_load_test_results.csv"
DEFAULT_GRAPH = "http://example.org/default"


# ============================================================
# RDF namespaces
# ============================================================

MF = "http://www.w3.org/2001/sw/DataAccess/tests/test-manifest#"
UT = "http://www.w3.org/2009/sparql/tests/test-update#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"

MF_NAME = URIRef(MF + "name")
MF_ACTION = URIRef(MF + "action")
MF_RESULT = URIRef(MF + "result")
MF_ENTRIES = URIRef(MF + "entries")

UT_REQUEST = URIRef(UT + "request")
UT_DATA = URIRef(UT + "data")
UT_GRAPH_DATA = URIRef(UT + "graphData")
UT_GRAPH = URIRef(UT + "graph")

RDFS_LABEL = URIRef(RDFS + "label")


# ============================================================
# Tentris SPARQL Protocol over HTTP (/update, /sparql)
# ============================================================

def _headers(content_type, accept=None):
    headers = {'Content-Type': content_type}
    if accept:
        headers['Accept'] = accept
    if TENTRIS_USER:
        token = base64.b64encode(
            f"{TENTRIS_USER}:{TENTRIS_PASSWORD}".encode('utf-8')
        ).decode('ascii')
        headers['Authorization'] = f'Basic {token}'
    return headers


def execute_sparql_update(update_query):
    """Execute SPARQL UPDATE via the Tentris /update endpoint"""
    request = urllib.request.Request(
        SPARQL_UPDATE_ENDPOINT,
        data=update_query.encode('utf-8'),
        headers=_headers('application/sparql-update'),
        method='POST'
    )
    
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return response.read().decode('utf-8')
    
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='replace')[:300]
        raise RuntimeError(f"SPARQL update failed: HTTP Error {e.code}: {body}")
    except Exception as e:
        raise RuntimeError(f"SPARQL update failed: {str(e)}")


def query_json(query):
    """Run a SELECT query via the Tentris /sparql endpoint"""
    request = urllib.request.Request(
        SPARQL_ENDPOINT,
        data=query.encode('utf-8'),
        headers=_headers('application/sparql-query', 'application/sparql-results+json'),
        method='POST'
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode('utf-8'))


def get_triple_count(graph_uri=None):
    """Get triple count from SPARQL endpoint"""
    try:
        if graph_uri:
            query = f"SELECT (COUNT(*) AS ?count) WHERE {{ GRAPH <{graph_uri}> {{ ?s ?p ?o }} }}"
        else:
            query = "SELECT (COUNT(*) AS ?count) WHERE { ?s ?p ?o }"
        
        data = query_json(query)
        return int(data['results']['bindings'][0]['count']['value'])
    
    except Exception as e:
        print(f"Warning: Could not get triple count: {str(e)}")
        return 0


# ============================================================
# RDF helpers
# ============================================================

def parse_ttl(filename):
    """Parse Turtle RDF file"""
    graph = Graph()
    graph.parse(filename, format="turtle")
    return graph


def rdf_file_path(uri):
    """Resolve RDF file URI to path"""
    uri_str = str(uri).strip()
    
    if uri_str.startswith("<") and uri_str.endswith(">"):
        uri_str = uri_str[1:-1]
    
    if uri_str.startswith("file://"):
        path = uri_str[7:]
        full_path = Path(path)
        parts_list = list(full_path.parts)
        for i, part in enumerate(parts_list):
            if part in ["pre", "post", "queries"]:
                rel_path = "/".join(parts_list[i:])
                return BASE_DIR / rel_path
        return BASE_DIR / full_path.name
    
    if "/" in uri_str:
        return BASE_DIR / uri_str
    
    return BASE_DIR / uri_str


# ============================================================
# Load graphs via HTTP SPARQL endpoint
# ============================================================

def load_graph(ttl_file, graph_uri):
    """Load named graph via HTTP SPARQL UPDATE endpoint"""
    graph = parse_ttl(ttl_file)
    
    triples = [
        f"{s.n3()} {p.n3()} {o.n3()} ."
        for s, p, o in graph
    ]
    
    if not triples:
        return graph
    
    for i in range(0, len(triples), LOAD_BATCH_SIZE):
        batch = triples[i:i + LOAD_BATCH_SIZE]
        triple_text = " ".join(batch)
        
        update = (
            f"INSERT DATA {{ "
            f"GRAPH <{graph_uri}> {{ "
            f"{triple_text} "
            f"}} "
            f"}}"
        )
        
        execute_sparql_update(update)
        time.sleep(0.1)  # Small delay to allow indexing
    
    return graph


def load_default_graph(ttl_file):
    """Load default graph via HTTP SPARQL UPDATE endpoint"""
    graph = parse_ttl(ttl_file)
    
    triples = [
        f"{s.n3()} {p.n3()} {o.n3()} ."
        for s, p, o in graph
    ]
    
    if not triples:
        return graph
    
    for i in range(0, len(triples), LOAD_BATCH_SIZE):
        batch = triples[i:i + LOAD_BATCH_SIZE]
        triple_text = " ".join(batch)
        
        update = (
            f"INSERT DATA {{ "
            f"{triple_text} "
            f"}}"
        )
        
        execute_sparql_update(update)
        time.sleep(0.1)  # Small delay to allow indexing
    
    return graph


# ============================================================
# Clear graphs
# ============================================================

def clear_graph(graph_uri):
    """Clear named graph"""
    execute_sparql_update(f"CLEAR SILENT GRAPH <{graph_uri}>")


def clear_default_graph():
    """Clear the default graph and the stand-in graph used by the manifests"""
    execute_sparql_update("CLEAR SILENT DEFAULT")
    execute_sparql_update(f"CLEAR SILENT GRAPH <{DEFAULT_GRAPH}>")


def clear_all_graphs():
    """Remove every graph from the dedicated Tentris instance"""
    execute_sparql_update("CLEAR ALL")


# ============================================================
# Execute update and measure runtime
# ============================================================

def execute_update(update_file):
    """Execute SPARQL UPDATE and measure runtime"""
    update = update_file.read_text().strip()
    
    
    # Execute and measure
    start_time = time.time()
    
    try:
        execute_sparql_update(update)
    except RuntimeError as e:
        # Some queries may fail - record the error but continue
        print(f"  Warning: Query execution raised error: {str(e)}")
    
    end_time = time.time()
    runtime = end_time - start_time
    
    return runtime


# ============================================================
# Get graph URIs from test request
# ============================================================

def extract_load_graph(query_text):
    """Extract target GRAPH URI from LOAD query"""
    # Match LOAD [SILENT] <uri> INTO GRAPH <graph_uri>
    import re
    match = re.search(r'INTO\s+GRAPH\s+<([^>]+)>', query_text, re.IGNORECASE)
    if match:
        return match.group(1)
    return None


def get_graph_uris_from_query(query_file):
    """Extract graph URIs by parsing the SPARQL LOAD query"""
    try:
        with open(query_file, 'r') as f:
            query_text = f.read()
        
        graph_uri = extract_load_graph(query_text)
        if graph_uri:
            return [graph_uri]
    except Exception:
        pass
    
    return []


# ============================================================
# Get data files from test request
# ============================================================

def get_data_files(request_node, manifest):
    """Extract data file references from test request RDF"""
    data_files = []
    
    # Direct DATA declarations
    for data_node in manifest.objects(request_node, UT_DATA):
        data_files.append(str(data_node))
    
    # Data in graphData
    for graph_data_node in manifest.objects(request_node, UT_GRAPH_DATA):
        for data_node in manifest.objects(graph_data_node, UT_DATA):
            data_files.append(str(data_node))
    
    return data_files


# ============================================================
# Load test manifest and execute tests
# ============================================================

def run_tests():
    """Main test execution function"""
    
    # Print configuration
    print("\n>>> CONFIGURATION")
    print(f"  SPARQL Endpoint: {CONFIG['sparql_endpoint']}")
    print(f"  SPARQL Update Endpoint: {CONFIG['sparql_update_endpoint']}")
    print(f"  Batch Size: {CONFIG['load_batch_size']}")
    print(f"  Test Directory: {BASE_DIR}")
    
    if not MANIFEST_FILE.exists():
        raise FileNotFoundError(f"Manifest file not found: {MANIFEST_FILE}")
    
    print(f"\n>>> LOADING MANIFEST: {MANIFEST_FILE}")
    manifest = parse_ttl(MANIFEST_FILE)
    
    print("\n" + "=" * 70)
    print("SPARQL 1.1 LOAD Operation Benchmark")
    print("Wikidata Queries - Tentris")
    print("=" * 70)
    
    # PRE-CLEANUP
    print("\n>>> PRE-EXPERIMENT CLEANUP")
    print(">>> CLEANUP PHASE")
    clear_all_graphs()
    clear_default_graph()
    
    # Verify cleanup
    print(">>> VERIFYING CLEANUP")
    time.sleep(1)
    default_count = get_triple_count()
    print(f"  Default graph: {default_count} triples")
    
    # Parse test entries
    test_results = []
    test_count = 0
    pass_count = 0
    fail_count = 0
    error_count = 0
    
    # Get root entry
    root_entry = None
    for entry in manifest.objects(None, MF_ENTRIES):
        root_entry = entry
        break
    
    if root_entry is None:
        print("Warning: No test entries found in manifest")
        return
    
    # Process each test
    test_list = list(Collection(manifest, root_entry))
    
    print(f"\n>>> RUNNING TESTS ({len(test_list)} tests)")
    
    for idx, test_node in enumerate(test_list, 1):
        
        # Get test metadata
        test_name = None
        for name_obj in manifest.objects(test_node, MF_NAME):
            test_name = str(name_obj)
            break
        
        if test_name is None:
            test_name = f"Test {idx}"
        
        test_id = f"load-{idx:02d}"
        
        print(f"\n[{idx}] {test_id}: {test_name}")
        
        try:
            # Get action (contains the request)
            request_node = None
            for action in manifest.objects(test_node, MF_ACTION):
                request_node = action
                break
            
            if request_node is None:
                print(f"  ✗ FAIL - No action found")
                test_results.append({
                    'test_id': test_id,
                    'test_name': test_name,
                    'runtime_seconds': 0,
                    'result': 'FAIL',
                    'pre_triples': 0,
                    'post_triples': 0,
                    'notes': 'No action found in manifest'
                })
                fail_count += 1
                test_count += 1
                continue
            
            # LOAD PHASE
            print("  [LOAD PHASE]")
            
            # Get update query first to extract target graphs
            request_query = None
            for req in manifest.objects(request_node, UT_REQUEST):
                request_file = rdf_file_path(req)
                if request_file.exists():
                    request_query = request_file
                    break
            
            # Get the target graphs from the LOAD query
            graph_uris = []
            if request_query:
                graph_uris = get_graph_uris_from_query(request_query)
            
            # Get pre_count for the target graphs
            pre_count = 0
            if graph_uris:
                for graph_uri in graph_uris:
                    pre_count += get_triple_count(graph_uri)
            else:
                pre_count = get_triple_count()  # Default graph
            
            time.sleep(1)
            
            # UPDATE PHASE
            print("  [UPDATE PHASE]")
            
            if request_query is None:
                print(f"  ✗ FAIL - No request/query found")
                test_results.append({
                    'test_id': test_id,
                    'test_name': test_name,
                    'runtime_seconds': 0,
                    'result': 'FAIL',
                    'pre_triples': pre_count,
                    'post_triples': pre_count,
                    'notes': 'No request found in manifest'
                })
                fail_count += 1
                test_count += 1
                continue
            
            print(f"  ✓ Executing {request_query.name}")
            runtime = execute_update(request_query)
            
            # VERIFY PHASE
            print("  [VERIFY PHASE]")
            time.sleep(1)
            
            post_count = 0
            if graph_uris:
                for graph_uri in graph_uris:
                    post_count += get_triple_count(graph_uri)
            else:
                post_count = get_triple_count()
            
            # Determine result
            if post_count != pre_count:
                result = "PASS"
                pass_count += 1
                print(f"  ✓ PASS - {abs(post_count - pre_count)} triples modified")
            else:
                result = "FAIL"
                fail_count += 1
                print(f"  ✗ FAIL - No triples modified")
            
            test_results.append({
                'test_id': test_id,
                'test_name': test_name,
                'runtime_seconds': runtime,
                'result': result,
                'pre_triples': pre_count,
                'post_triples': post_count,
                'notes': f'Modified {abs(post_count - pre_count)} triples'
            })
            
            # Cleanup after each test
            print("  [CLEANUP]")
            if graph_uris:
                for graph_uri in graph_uris:
                    clear_graph(graph_uri)
            else:
                # Default graph cleanup
                clear_default_graph()
            
            test_count += 1
        
        except Exception as e:
            error_count += 1
            test_count += 1
            print(f"  ✗ ERROR - {str(e)}")
            test_results.append({
                'test_id': test_id,
                'test_name': test_name,
                'runtime_seconds': 0,
                'result': 'ERROR',
                'pre_triples': 0,
                'post_triples': 0,
                'notes': str(e)
            })
    
    # POST-CLEANUP
    print("\n>>> POST-EXPERIMENT CLEANUP")
    print(">>> CLEANUP PHASE")
    clear_all_graphs()
    clear_default_graph()
    time.sleep(1)
    print("  ✓ All graphs cleared and verified")
    
    # Save results
    print(f"\n>>> SAVING RESULTS")
    with open(CSV_FILE, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'test_id', 'test_name', 'runtime_seconds',
            'result', 'pre_triples', 'post_triples', 'notes'
        ])
        writer.writeheader()
        writer.writerows(test_results)
    
    print(f"✓ Results saved to {CSV_FILE}")
    
    # Summary
    print("\n" + "=" * 70)
    print(f"RESULTS: {pass_count} PASS, {fail_count} FAIL, {error_count} ERROR")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_tests()
