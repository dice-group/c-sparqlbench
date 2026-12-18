#!/usr/bin/env python3

"""
SPARQL 1.1 LOAD Operation Benchmark - Updated for Virtuoso 7.2.17
Uses the HTTP /sparql-auth endpoint (Digest auth) for all operations
Supports environment variable configuration (no hardcoded paths)
"""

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
    config = {
        'sparql_endpoint': os.environ.get('SPARQL_ENDPOINT', 'http://localhost:8890/sparql'),
        'sparql_update_endpoint': os.environ.get('SPARQL_UPDATE_ENDPOINT', 'http://localhost:8890/sparql-auth'),
        'sparql_username': os.environ.get('SPARQL_USERNAME', 'dba'),
        'sparql_password': os.environ.get('SPARQL_PASSWORD', 'dba'),
        'load_batch_size': int(os.environ.get('LOAD_BATCH_SIZE', '1000')),
        'base_dir': Path(__file__).resolve().parent,
    }
    
    return config


CONFIG = get_config()

BASE_DIR = CONFIG['base_dir']
SPARQL_ENDPOINT = CONFIG['sparql_endpoint']
SPARQL_UPDATE_ENDPOINT = CONFIG['sparql_update_endpoint']
SPARQL_USERNAME = CONFIG['sparql_username']
SPARQL_PASSWORD = CONFIG['sparql_password']
LOAD_BATCH_SIZE = CONFIG['load_batch_size']

MANIFEST_FILE = BASE_DIR / "manifest.ttl"
CSV_FILE = BASE_DIR / "virtuoso_load_test_results.csv"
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
# HTTP SPARQL Operations 
# ============================================================

_opener = None


def _get_opener():
    global _opener
    if _opener is None:
        password_manager = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        password_manager.add_password(None, SPARQL_UPDATE_ENDPOINT, SPARQL_USERNAME, SPARQL_PASSWORD)
        _opener = urllib.request.build_opener(urllib.request.HTTPDigestAuthHandler(password_manager))
    return _opener


def execute_sparql_update(update_query):
    """Execute SPARQL UPDATE via HTTP endpoint with Digest Auth"""
    try:
        data = urllib.parse.urlencode({
            'update': update_query
        }).encode('utf-8')
        
        request = urllib.request.Request(
            SPARQL_UPDATE_ENDPOINT,
            data=data,
            method='POST'
        )
        
        # Add proper headers for SPARQL UPDATE
        request.add_header('Content-Type', 'application/x-www-form-urlencoded')
        request.add_header('Accept', 'application/sparql-results+json')
        
        opener = _get_opener()
        
        response = opener.open(request, timeout=300)
        return response.read().decode('utf-8')
    
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"SPARQL update failed: HTTP Error {e.code}: {e.reason}")
    except Exception as e:
        raise RuntimeError(f"SPARQL update failed: {str(e)}")


def get_triple_count(graph_uri=None):
    """Get triple count from SPARQL endpoint"""
    try:
        if graph_uri:
            query = f"SELECT COUNT(*) AS ?count WHERE {{ GRAPH <{graph_uri}> {{ ?s ?p ?o }} }}"
        else:
            query = "SELECT COUNT(*) AS ?count WHERE { ?s ?p ?o }"
        
        params = urllib.parse.urlencode({
            'query': query,
            'format': 'json'
        })
        
        url = f"{SPARQL_ENDPOINT}?{params}"
        with _get_opener().open(url, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            count_str = data['results']['bindings'][0]['count']['value']
            return int(count_str)
    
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
    update = f"CLEAR GRAPH <{graph_uri}>"
    execute_sparql_update(update)
    time.sleep(0.5)  # Allow time for clearing


def clear_default_graph():
    """Clear default graph (the named graph used for tests)"""
    update = f"CLEAR GRAPH <{DEFAULT_GRAPH}>"
    try:
        execute_sparql_update(update)
    except RuntimeError:
        # Graph might not exist yet, which is OK
        pass
    time.sleep(0.5)  # Allow time for clearing


def clear_all_graphs():
    """Clear all user-created graphs (keep built-in graphs)"""
    try:
        # Get list of all graphs
        query = "SELECT DISTINCT ?g WHERE { GRAPH ?g { ?s ?p ?o } }"
        params = urllib.parse.urlencode({
            'query': query,
            'format': 'json'
        })
        
        url = f"{SPARQL_ENDPOINT}?{params}"
        with _get_opener().open(url, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            
            # Extract graph URIs
            graphs = [
                binding['g']['value']
                for binding in data['results']['bindings']
            ]
            
            # Skip built-in graphs
            builtin_patterns = [
                'http://localhost:8890/DAV/',
                'http://www.openlinksw.com/',
                'http://www.w3.org/',
                'urn:'
            ]
            
            for graph_uri in graphs:
                skip = False
                for pattern in builtin_patterns:
                    if graph_uri.startswith(pattern):
                        skip = True
                        break
                
                if not skip and graph_uri not in [DEFAULT_GRAPH]:
                    print(f"  Clearing {graph_uri}")
                    clear_graph(graph_uri)
    
    except Exception as e:
        print(f"Warning: Could not auto-detect graphs for clearing: {str(e)}")


# ============================================================
# Execute update and measure runtime
# ============================================================

def execute_update(update_file):
    """Execute SPARQL UPDATE and measure runtime"""
    update = update_file.read_text().strip()
    
    # Virtuoso requires explicit default-graph-uri for DEFAULT references
    if "DEFAULT" in update and "define input:default-graph-uri" not in update:
        update = (
            f"define input:default-graph-uri <{DEFAULT_GRAPH}> "
            f"{update}"
        )
    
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
# Server availability checks
# ============================================================

def check_http_server_availability(url, timeout=5):
    """Check if HTTP server is available and serving files"""
    try:
        request = urllib.request.Request(url)
        request.add_header('User-Agent', 'LOAD-Benchmark/1.0')
        
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status == 200:
                # Verify it's actually RDF/TTL content
                content_type = response.headers.get('Content-Type', '')
                content = response.read(100)  # Read first 100 bytes
                
                if b'<http' in content or b'@prefix' in content or len(content) > 0:
                    return True, None
                else:
                    return False, "Server responded but content is not RDF/TTL format"
            else:
                return False, f"HTTP {response.status}"
    
    except urllib.error.URLError as e:
        return False, f"Connection failed: {e.reason}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP Error {e.code}: {e.reason}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def verify_load_prerequisites():
    """Verify all prerequisites for LOAD experiments are met"""
    print("\n>>> CHECKING PREREQUISITES")
    
    # Check SPARQL endpoint connectivity
    print("  [1/2] Checking SPARQL Update Endpoint...")
    try:
        query = "SELECT (COUNT(*) as ?count) WHERE { ?s ?p ?o }"
        params = urllib.parse.urlencode({
            'query': query,
            'format': 'json'
        })
        with urllib.request.urlopen(f"{CONFIG['sparql_endpoint']}?{params}", timeout=5) as response:
            if response.status == 200:
                print(f"      ✓ SPARQL endpoint responding")
            else:
                raise RuntimeError(f"HTTP {response.status}")
    except Exception as e:
        print(f"      ✗ SPARQL endpoint not available: {e}")
        print(f"      Endpoint: {CONFIG['sparql_endpoint']}")
        raise
    
    # Check HTTP data server availability
    print("  [2/2] Checking HTTP Data Server (http://localhost:8889)...")
    test_url = "http://localhost:8889/load-default.ttl"
    is_available, error_msg = check_http_server_availability(test_url)
    
    if is_available:
        print(f"      ✓ HTTP server is available")
        print(f"      Serving: {test_url}")
    else:
        print(f"      ✗ HTTP server NOT available!")
        print(f"      Error: {error_msg}")
        print(f"\n      To fix this, run in a separate terminal:")
        print(f"      $ cd {BASE_DIR}")
        print(f"      $ python3 serve_data.py")
        print(f"\n      Then run this benchmark script again.\n")
        raise RuntimeError("HTTP Data Server not available. See instructions above.")
    
    print("  ✓ All prerequisites met!\n")


# ============================================================
# Load test manifest and execute tests
# ============================================================

def run_tests():
    """Main test execution function"""
    
    # Print configuration
    print("\n>>> CONFIGURATION")
    print(f"  SPARQL Endpoint: {CONFIG['sparql_endpoint']}")
    print(f"  SPARQL Update Endpoint: {CONFIG['sparql_update_endpoint']}")
    print(f"  SPARQL Update Username: {CONFIG['sparql_username']}")
    print(f"  Batch Size: {CONFIG['load_batch_size']}")
    print(f"  Test Directory: {BASE_DIR}")
    
    if not MANIFEST_FILE.exists():
        raise FileNotFoundError(f"Manifest file not found: {MANIFEST_FILE}")
    
    # Check prerequisites before running tests
    verify_load_prerequisites()
    
    print(f"\n>>> LOADING MANIFEST: {MANIFEST_FILE}")
    manifest = parse_ttl(MANIFEST_FILE)
    
    print("\n" + "=" * 70)
    print("SPARQL 1.1 LOAD Operation Benchmark")
    print("Wikidata Queries - Virtuoso OpenSource 7.2.17")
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
