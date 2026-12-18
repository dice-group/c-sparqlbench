#!/usr/bin/env python3

import csv
import json
import re
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from rdflib import Graph, URIRef, Literal, BNode
from rdflib.namespace import RDF


# ============================================================
# Configuration
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# Virtuoso SPARQL Update endpoint (Digest authentication)
SPARQL_UPDATE_ENDPOINT = os.environ.get(
    "SPARQL_UPDATE_ENDPOINT",
    "http://localhost:8890/sparql-auth"
)

SPARQL_USERNAME = os.environ.get("SPARQL_USERNAME", "dba")

SPARQL_PASSWORD = os.environ.get("SPARQL_PASSWORD", "dba")

# Virtuoso SPARQL query endpoint
SPARQL_ENDPOINT = "http://localhost:8890/sparql-auth"

MANIFEST_FILE = BASE_DIR / "manifest.ttl"

CSV_FILE = BASE_DIR / "virtuoso_clear_test_results.csv"

DEFAULT_GRAPH = "http://example.org/default"

# Virtuoso's SPARQL compiler runs out of memory on a single very large
# INSERT DATA statement. Loading in batches keeps each statement small
# enough to compile while still supporting >10k-triple test graphs.
LOAD_BATCH_SIZE = 1000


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
# Virtuoso SPARQL Update over HTTP (/sparql-auth, Digest auth)
# ============================================================

_opener = None


def _get_opener():

    global _opener

    if _opener is None:
        password_manager = (
            urllib.request.HTTPPasswordMgrWithDefaultRealm()
        )
        password_manager.add_password(
            None,
            SPARQL_UPDATE_ENDPOINT,
            SPARQL_USERNAME,
            SPARQL_PASSWORD
        )
        _opener = urllib.request.build_opener(
            urllib.request.HTTPDigestAuthHandler(
                password_manager
            )
        )

    return _opener


def run_update(update):

    request = urllib.request.Request(
        SPARQL_UPDATE_ENDPOINT,
        data=urllib.parse.urlencode(
            {"update": update}
        ).encode("utf-8"),
        method="POST"
    )

    request.add_header(
        "Content-Type",
        "application/x-www-form-urlencoded"
    )

    try:
        with _get_opener().open(
            request,
            timeout=300
        ) as response:
            return response.read().decode("utf-8")

    except urllib.error.HTTPError as e:
        body = e.read().decode(
            "utf-8",
            errors="replace"
        )[:500]
        raise RuntimeError(
            f"HTTP {e.code} from {SPARQL_UPDATE_ENDPOINT}: "
            f"{body}"
        )

    except urllib.error.URLError as e:
        raise RuntimeError(
            f"Cannot reach {SPARQL_UPDATE_ENDPOINT}: {e.reason}"
        )


def list_example_graphs():

    query = (
        "SELECT DISTINCT ?g "
        "WHERE { GRAPH ?g { ?s ?p ?o } }"
    )

    params = urllib.parse.urlencode(
        {
            "query": query,
            "format": "application/sparql-results+json"
        }
    )

    with _get_opener().open(
        f"{SPARQL_ENDPOINT}?{params}",
        timeout=60
    ) as response:
        data = json.loads(response.read().decode("utf-8"))

    return [
        b["g"]["value"]
        for b in data["results"]["bindings"]
        if b["g"]["value"].startswith("http://example.org/")
    ]


# ============================================================
# RDF helpers
# ============================================================

def parse_ttl(filename):

    graph = Graph()

    graph.parse(
        filename,
        format="turtle"
    )

    return graph


def rdf_file_path(uri):

    # Handle relative and absolute URIs
    uri_str = str(uri).strip()
    
    # Remove angle brackets if present
    if uri_str.startswith("<") and uri_str.endswith(">"):
        uri_str = uri_str[1:-1]
    
    # Handle file:// URIs - extract path with subdirectories
    if uri_str.startswith("file://"):
        path = uri_str[7:]  # Remove "file://"
        full_path = Path(path)
        # Look for subdirectory markers and reconstruct relative path
        parts_list = list(full_path.parts)
        for i, part in enumerate(parts_list):
            if part in ["pre", "post", "queries"]:
                rel_path = "/".join(parts_list[i:])
                return BASE_DIR / rel_path
        # If no subdirectory found, just return filename
        return BASE_DIR / full_path.name
    
    # Handle relative paths with subdirectories like "pre/add-01-pre.ttl"
    if "/" in uri_str:
        return BASE_DIR / uri_str
    
    # Handle simple filenames like "add-01-pre.ttl" or "add-default.ttl"
    return BASE_DIR / uri_str


# ============================================================
# Load named graph
# ============================================================

def load_graph(ttl_file, graph_uri):

    graph = parse_ttl(
        ttl_file
    )

    triples = [
        f"{s.n3()} {p.n3()} {o.n3()} ."
        for s, p, o in graph
    ]

    if not triples:
        return graph

    for i in range(0, len(triples), LOAD_BATCH_SIZE):
        batch = triples[i:i + LOAD_BATCH_SIZE]
        triple_text = " ".join(batch)

        query = (
            f"INSERT DATA {{ "
            f"GRAPH <{graph_uri}> {{ "
            f"{triple_text} "
            f"}} "
            f"}}"
        )

        run_update(
            query
        )

    return graph


# ============================================================
# Load default graph
# ============================================================

def load_default_graph(ttl_file):

    graph = parse_ttl(
        ttl_file
    )

    triples = [
        f"{s.n3()} {p.n3()} {o.n3()} ."
        for s, p, o in graph
    ]

    if not triples:
        return graph

    for i in range(0, len(triples), LOAD_BATCH_SIZE):
        batch = triples[i:i + LOAD_BATCH_SIZE]
        triple_text = " ".join(batch)

        query = (
            f"define input:default-graph-uri "
            f"<{DEFAULT_GRAPH}> "
            f"INSERT DATA {{ "
            f"{triple_text} "
            f"}}"
        )

        run_update(
            query
        )

    return graph


# ============================================================
# Clear named graph
# ============================================================

def clear_graph(graph_uri):

    run_update(
        f"CLEAR GRAPH <{graph_uri}>"
    )


# ============================================================
# Clear default graph
# ============================================================

def clear_default_graph():

    query = (
        f"define input:default-graph-uri "
        f"<{DEFAULT_GRAPH}> "
        f"DELETE WHERE {{ ?s ?p ?o }}"
    )

    run_update(
        query
    )


# ============================================================
# Execute update and measure runtime
# ============================================================

def execute_update(update_file):

    update = update_file.read_text().strip()

    # Virtuoso's SPARQL compiler requires an explicit default-graph-uri
    # declaration whenever an update references the DEFAULT graph (e.g.
    # "ADD DEFAULT TO ..." / "ADD ... TO DEFAULT"). This declaration is a
    # no-op for updates that don't touch DEFAULT, so it's always added.
    command = (
        f"define input:default-graph-uri <{DEFAULT_GRAPH}> "
        f"{update}"
    )

    start_time = time.perf_counter()

    run_update(
        command
    )

    end_time = time.perf_counter()

    runtime = end_time - start_time

    return runtime


# ============================================================
# Parse an "ADD [SILENT] <source> TO <target>" statement
# ============================================================

ADD_PATTERN = re.compile(
    r"ADD\s+(SILENT\s+)?"
    r"(DEFAULT|<[^>]+>)\s+TO\s+"
    r"(DEFAULT|<[^>]+>)",
    re.IGNORECASE
)


def parse_add_statement(update_text):
    """
    Extract (silent, source, target) from an ADD update request.
    `source`/`target` are either the literal string "DEFAULT" or the
    graph IRI (without angle brackets). Returns None if the request
    text does not contain a recognizable ADD statement.
    """

    match = ADD_PATTERN.search(
        update_text
    )

    if not match:
        return None

    silent = bool(
        match.group(1)
    )

    def clean(token):
        if token.upper() == "DEFAULT":
            return "DEFAULT"
        return token[1:-1]  # strip surrounding < >

    source = clean(
        match.group(2)
    )

    target = clean(
        match.group(3)
    )

    return {
        "silent": silent,
        "source": source,
        "target": target
    }


# ============================================================
# Parse a "CLEAR [SILENT] DEFAULT|NAMED|ALL|GRAPH <uri>" statement
# ============================================================

CLEAR_PATTERN = re.compile(
    r"CLEAR\s+(SILENT\s+)?"
    r"(DEFAULT|NAMED|ALL|GRAPH\s+<[^>]+>)",
    re.IGNORECASE
)


def parse_clear_statement(update_text):
    """
    Extract (silent, target) from a CLEAR update request.
    `target` is one of "DEFAULT", "NAMED", "ALL", or "GRAPH" (for
    CLEAR GRAPH <uri>, which Virtuoso already handles natively).
    Returns None if the request text is not a CLEAR statement.
    """

    match = CLEAR_PATTERN.search(
        update_text
    )

    if not match:
        return None

    silent = bool(
        match.group(1)
    )

    target_token = match.group(2).upper()

    if target_token.startswith("GRAPH"):
        target = "GRAPH"
    else:
        target = target_token

    return {
        "silent": silent,
        "target": target
    }


# ============================================================
# SPARQL JSON -> RDFLib term
# ============================================================

def binding_to_term(binding):

    value_type = binding["type"]

    value = binding["value"]

    if value_type == "uri":

        return URIRef(
            value
        )

    if value_type == "bnode":

        return BNode(
            value
        )

    if value_type == "literal":

        datatype = binding.get(
            "datatype"
        )

        language = binding.get(
            "xml:lang"
        )

        if language:

            return Literal(
                value,
                lang=language
            )

        if datatype:

            return Literal(
                value,
                datatype=URIRef(
                    datatype
                )
            )

        return Literal(
            value
        )

    raise ValueError(
        f"Unknown SPARQL result type: "
        f"{value_type}"
    )


# ============================================================
# Extract named graph from Virtuoso
# ============================================================

def get_named_graph(graph_uri):

    query = (
        "SELECT ?s ?p ?o "
        f"WHERE {{ "
        f"GRAPH <{graph_uri}> "
        f"{{ ?s ?p ?o }} "
        f"}}"
    )

    params = urllib.parse.urlencode(
        {
            "query": query,
            "format": "application/sparql-results+json"
        }
    )

    url = (
        f"{SPARQL_ENDPOINT}?{params}"
    )

    request = urllib.request.Request(
        url,
        headers={
            "Accept":
                "application/sparql-results+json"
        }
    )

    with _get_opener().open(
        request
    ) as response:

        data = json.loads(
            response.read().decode(
                "utf-8"
            )
        )

    graph = Graph()

    for result in data[
        "results"
    ]["bindings"]:

        s = binding_to_term(
            result["s"]
        )

        p = binding_to_term(
            result["p"]
        )

        o = binding_to_term(
            result["o"]
        )

        graph.add(
            (s, p, o)
        )

    return graph


# ============================================================
# Extract default graph from Virtuoso
# ============================================================

def get_default_graph():

    query = (
        "SELECT ?s ?p ?o "
        "WHERE { ?s ?p ?o }"
    )

    params = urllib.parse.urlencode(
        {
            "query": query,
            "format":
                "application/sparql-results+json",
            "default-graph-uri":
                DEFAULT_GRAPH
        }
    )

    url = (
        f"{SPARQL_ENDPOINT}?{params}"
    )

    request = urllib.request.Request(
        url,
        headers={
            "Accept":
                "application/sparql-results+json"
        }
    )

    with _get_opener().open(
        request
    ) as response:

        data = json.loads(
            response.read().decode(
                "utf-8"
            )
        )

    graph = Graph()

    for result in data[
        "results"
    ]["bindings"]:

        s = binding_to_term(
            result["s"]
        )

        p = binding_to_term(
            result["p"]
        )

        o = binding_to_term(
            result["o"]
        )

        graph.add(
            (s, p, o)
        )

    return graph


# ============================================================
# Compare RDF graphs
# ============================================================

def compare_graphs(
    expected,
    actual
):

    missing = expected - actual

    extra = actual - expected

    return missing, extra


# ============================================================
# Print graph differences
# ============================================================

def print_difference(
    missing,
    extra
):

    if missing:

        print(
            "\n    Missing triples:"
        )

        for s, p, o in sorted(
            missing,
            key=lambda x:
                tuple(
                    str(v)
                    for v in x
                )
        ):

            print(
                f"      {s.n3()} "
                f"{p.n3()} "
                f"{o.n3()}"
            )

    if extra:

        print(
            "\n    Extra triples:"
        )

        for s, p, o in sorted(
            extra,
            key=lambda x:
                tuple(
                    str(v)
                    for v in x
                )
        ):

            print(
                f"      {s.n3()} "
                f"{p.n3()} "
                f"{o.n3()}"
            )


# ============================================================
# Read manifest
# ============================================================

def load_manifest():

    manifest = Graph()

    manifest.parse(
        MANIFEST_FILE,
        format="turtle"
    )

    return manifest


# ============================================================
# Get tests from mf:entries
# ============================================================

def get_test_entries(
    manifest
):

    entries = list(
        manifest.objects(
            None,
            MF_ENTRIES
        )
    )

    if not entries:

        raise RuntimeError(
            "mf:entries not found in manifest."
        )

    head = entries[0]

    tests = []

    while head != RDF.nil:

        first = manifest.value(
            head,
            RDF.first
        )

        if first is None:

            break

        tests.append(
            first
        )

        head = manifest.value(
            head,
            RDF.rest
        )

    return tests


# ============================================================
# Parse one test
# ============================================================

def parse_test(
    manifest,
    test_uri
):

    name = manifest.value(
        test_uri,
        MF_NAME
    )

    action = manifest.value(
        test_uri,
        MF_ACTION
    )

    result = manifest.value(
        test_uri,
        MF_RESULT
    )

    request_uri = manifest.value(
        action,
        UT_REQUEST
    )

    request_file = rdf_file_path(
        request_uri
    )

    action_data = list(
        manifest.objects(
            action,
            UT_DATA
        )
    )

    action_graphs = []

    for graph_data in manifest.objects(
        action,
        UT_GRAPH_DATA
    ):

        graph_file = manifest.value(
            graph_data,
            UT_GRAPH
        )

        graph_label = manifest.value(
            graph_data,
            RDFS_LABEL
        )

        action_graphs.append(
            (
                rdf_file_path(
                    graph_file
                ),
                str(
                    graph_label
                )
            )
        )

    result_data = list(
        manifest.objects(
            result,
            UT_DATA
        )
    )

    result_graphs = []

    for graph_data in manifest.objects(
        result,
        UT_GRAPH_DATA
    ):

        graph_file = manifest.value(
            graph_data,
            UT_GRAPH
        )

        graph_label = manifest.value(
            graph_data,
            RDFS_LABEL
        )

        result_graphs.append(
            (
                rdf_file_path(
                    graph_file
                ),
                str(
                    graph_label
                )
            )
        )

    return {
        "id": str(
            test_uri
        ).split("#")[-1],

        "name": str(
            name
        ),

        "request": request_file,

        "action_data": [
            rdf_file_path(x)
            for x in action_data
        ],

        "action_graphs":
            action_graphs,

        "result_data": [
            rdf_file_path(x)
            for x in result_data
        ],

        "result_graphs":
            result_graphs
    }


# ============================================================
# Run one test
# ============================================================

def run_test(
    test
):

    name = test["name"]

    test_id = test["id"]

    print(
        "\n" + "=" * 70
    )

    print(
        f"{name}"
    )

    print(
        "=" * 70
    )

    print(
        f"Request: "
        f"{test['request'].name}"
    )

    query_text = test["request"].read_text().strip()

    print(
        "\n  Query:"
    )

    for line in query_text.splitlines():

        print(
            f"    {line}"
        )

    # --------------------------------------------------------
    # Collect named graphs
    # --------------------------------------------------------

    graph_uris = set()

    for _, uri in test[
        "action_graphs"
    ]:

        graph_uris.add(
            uri
        )

    for _, uri in test[
        "result_graphs"
    ]:

        graph_uris.add(
            uri
        )

    # --------------------------------------------------------
    # Clear named graphs
    # --------------------------------------------------------

    print(
        "\n  Clearing test graphs..."
    )

    for uri in graph_uris:

        if uri != DEFAULT_GRAPH:

            clear_graph(
                uri
            )

    # --------------------------------------------------------
    # Clear default graph
    # --------------------------------------------------------

    print(
        "  Clearing default graph..."
    )

    try:

        clear_default_graph()

    except RuntimeError as e:

        print(
            "  WARNING: Could not "
            "clear default graph."
        )

        print(
            "  Virtuoso may not expose "
            "a plain default graph."
        )

        print(
            f"  {e}"
        )

    # --------------------------------------------------------
    # Load default graph data
    # --------------------------------------------------------

    loaded_default = Graph()

    for data_file in test[
        "action_data"
    ]:

        print(
            f"  Loading default data: "
            f"{data_file.name}"
        )

        default_chunk = load_default_graph(
            data_file
        )

        for triple in default_chunk:
            loaded_default.add(triple)

    print(
        f"    -> {len(loaded_default)} triples "
        f"loaded into DEFAULT graph"
    )

    # --------------------------------------------------------
    # Load named graph data
    # --------------------------------------------------------

    # Track the RDF content actually loaded into each named graph
    # (keyed by graph URI) so ADD overlap/union statistics can be
    # computed after the update runs.
    loaded_graphs = {}

    for data_file, graph_uri in test[
        "action_graphs"
    ]:

        print(
            f"  Loading "
            f"{data_file.name} "
            f"into {graph_uri}"
        )

        graph_data = load_graph(
            data_file,
            graph_uri
        )

        loaded_graphs[graph_uri] = graph_data

        print(
            f"    -> {len(graph_data)} triples "
            f"loaded into {graph_uri}"
        )

    # --------------------------------------------------------
    # Execute update
    # --------------------------------------------------------

    print(
        "\n  Executing update..."
    )

    runtime = ""

    try:

        runtime = execute_update(
            test["request"]
        )

        print(
            f"  Runtime: "
            f"{runtime:.6f} seconds"
        )

    except RuntimeError as e:

        print(
            "\n  FAIL - update rejected by the endpoint"
        )

        print(
            f"  {e}"
        )

        return {
            "id": test_id,
            "name": name,
            "request": test[
                "request"
            ].name,
            "runtime": "",
            "result": "FAIL"
        }

    # --------------------------------------------------------
    # Compare results
    # --------------------------------------------------------

    passed = True

    # --------------------------------------------------------
    # ADD source/target overlap analysis
    # --------------------------------------------------------

    # Resolve the RDF content each graph key ("DEFAULT" or a graph URI)
    # held immediately BEFORE the update ran, so we can prove the
    # expected result accounts for any duplicate triples between the
    # ADD source and target (set union, not a naive triple-count sum).
    def resolve_graph(key):
        if key == "DEFAULT":
            return loaded_default
        return loaded_graphs.get(key, Graph())

    add_info = parse_add_statement(
        query_text
    )

    def print_add_overlap(target_key):
        """Print source/target/overlap counts for the ADD target graph."""

        if not add_info:
            return

        if add_info["target"] != target_key:
            return

        source_graph = resolve_graph(
            add_info["source"]
        )

        target_before = resolve_graph(
            add_info["target"]
        )

        overlap = len(
            set(source_graph) & set(target_before)
        )

        naive_sum = len(source_graph) + len(target_before)

        expected_union = naive_sum - overlap

        source_label = (
            "DEFAULT graph"
            if add_info["source"] == "DEFAULT"
            else add_info["source"]
        )

        target_label = (
            "DEFAULT graph"
            if add_info["target"] == "DEFAULT"
            else add_info["target"]
        )

        print(
            f"    ADD source ({source_label}): "
            f"{len(source_graph)} triples"
        )

        print(
            f"    ADD target ({target_label}) before: "
            f"{len(target_before)} triples"
        )

        print(
            f"    Overlapping triples (source ∩ target): "
            f"{overlap}"
        )

        print(
            f"    Naive sum (source + target, no dedup): "
            f"{naive_sum}"
        )

        print(
            f"    Expected distinct union "
            f"(naive sum - overlap): {expected_union}"
        )

    # --------------------------------------------------------
    # Default graph
    # --------------------------------------------------------

    if test[
        "result_data"
    ]:

        expected_default = Graph()

        for data_file in test[
            "result_data"
        ]:

            expected_default.parse(
                data_file,
                format="turtle"
            )

        print(
            "\n  Checking default graph..."
        )

        print_add_overlap(
            "DEFAULT"
        )

        try:

            actual_default = (
                get_default_graph()
            )

            missing, extra = (
                compare_graphs(
                    expected_default,
                    actual_default
                )
            )

            print(
                f"    Expected triples: "
                f"{len(expected_default)}"
            )

            print(
                f"    Actual triples:   "
                f"{len(actual_default)}"
            )

            if missing or extra:

                passed = False

                print_difference(
                    missing,
                    extra
                )

            else:

                print(
                    "    PASS"
                )

        except Exception as e:

            print(
                "    ERROR"
            )

            print(
                f"    {e}"
            )

            passed = False

    # --------------------------------------------------------
    # Named graphs
    # --------------------------------------------------------

    for expected_file, graph_uri in test[
        "result_graphs"
    ]:

        print(
            f"\n  Checking graph: "
            f"{graph_uri}"
        )

        print_add_overlap(
            graph_uri
        )

        expected = parse_ttl(
            expected_file
        )

        try:

            actual = get_named_graph(
                graph_uri
            )

            missing, extra = (
                compare_graphs(
                    expected,
                    actual
                )
            )

            print(
                f"    Expected triples: "
                f"{len(expected)}"
            )

            print(
                f"    Actual triples:   "
                f"{len(actual)}"
            )

            if missing or extra:

                passed = False

                print_difference(
                    missing,
                    extra
                )

            else:

                print(
                    "    PASS"
                )

        except Exception as e:

            print(
                "    ERROR"
            )

            print(
                f"    {e}"
            )

            passed = False

    # --------------------------------------------------------
    # Final test result
    # --------------------------------------------------------

    if passed:

        print(
            "\n  >>> PASS"
        )

        result = "PASS"

    else:

        print(
            "\n  >>> FAIL"
        )

        result = "FAIL"

    return {
        "id": test_id,
        "name": name,
        "request": test[
            "request"
        ].name,
        "runtime": runtime,
        "result": result
    }


# ============================================================
# Write CSV results
# ============================================================

def write_csv(
    results
):

    with open(
        CSV_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(
            file
        )

        writer.writerow(
            [
                "Test ID",
                "Test Name",
                "Request",
                "Runtime (seconds)",
                "Result"
            ]
        )

        for result in results:

            writer.writerow(
                [
                    result["id"],
                    result["name"],
                    result["request"],
                    result["runtime"],
                    result["result"]
                ]
            )


# ============================================================
# Cleanup - Remove test graphs from Virtuoso
# ============================================================

def cleanup_virtuoso():
    """Drop test graphs from Virtuoso (keeps built-in Virtuoso graphs)"""

    print("\n" + "=" * 70)
    print("CLEANUP: Removing test graphs from Virtuoso...")
    print("=" * 70)

    try:
        print("  Scanning for test graphs...")
        found = list_example_graphs()

        # CREATE GRAPH makes empty graphs that the scan cannot see
        known = [
            "http://example.org/default",
            "http://example.org/g1",
            "http://example.org/g2",
            "http://example.org/g3",
            "http://example.org/g4",
            "http://example.org/g5",
            "http://example.org/g6",
            "http://example.org/g7",
        ]

        all_graphs = list(dict.fromkeys(found + known))

        if found:
            print(f"    Found {len(found)} test graphs to remove:")
            for graph_uri in found:
                print(f"      - {graph_uri}")
        else:
            print("    No non-empty test graphs found (already clean)")

        print("  Dropping graphs...")
        for graph_uri in all_graphs:
            try:
                run_update(
                    f"DROP SILENT GRAPH <{graph_uri}>"
                )
            except RuntimeError as e:
                print(f"    Failed to drop {graph_uri}: {e}")

        try:
            print("  Clearing test DEFAULT graph...")
            run_update(
                f"define input:default-graph-uri <{DEFAULT_GRAPH}> "
                f"CLEAR DEFAULT"
            )
            print("    Test DEFAULT graph cleared")
        except RuntimeError:
            pass

        print("  Verifying cleanup...")
        remaining = list_example_graphs()
        for graph_uri in remaining:
            print(f"    Still present: {graph_uri}")

        if not remaining:
            print("    All test graphs successfully removed")
            print("    Virtuoso built-in graphs preserved")
        else:
            print(f"    Warning: {len(remaining)} test graphs still present")

    except Exception as e:
        print(f"  Warning: Cleanup error: {e}")


# ============================================================
# Main
# ============================================================

def main():

    print(
        "=" * 70
    )

    print(
        "W3C SPARQL 1.1 UPDATE TEST RUNNER"
    )

    print(
        "WIKIDATA CLEAR TEST SUITE"
    )

    print(
        "=" * 70
    )

    # ========================================================
    # Pre-test cleanup
    # ========================================================

    cleanup_virtuoso()

    print(
        "\n" + "=" * 70
    )

    print(
        "Starting experiments..."
    )

    print(
        "=" * 70
    )

    manifest = load_manifest()

    tests = get_test_entries(
        manifest
    )

    print(
        f"\nTests found in manifest: "
        f"{len(tests)}"
    )

    results = []

    for test_uri in tests:

        test = parse_test(
            manifest,
            test_uri
        )

        result = run_test(
            test
        )

        results.append(
            result
        )

    # ========================================================
    # Test summary
    # ========================================================

    print(
        "\n"
    )

    print(
        "=" * 70
    )

    print(
        "TEST SUMMARY"
    )

    print(
        "=" * 70
    )

    passed = 0
    failed = 0
    errors = 0

    for result in results:

        print(
            f"{result['name']:<30} "
            f"{result['result']:<7} "
            f"{result['runtime']}"
        )

        if result["result"] == "PASS":

            passed += 1

        elif result["result"] == "FAIL":

            failed += 1

        else:

            errors += 1

    print(
        "-" * 70
    )

    print(
        f"Total:  {len(results)}"
    )

    print(
        f"PASS:   {passed}"
    )

    print(
        f"FAIL:   {failed}"
    )

    print(
        f"ERROR:  {errors}"
    )

    print(
        "=" * 70
    )

    # ========================================================
    # CSV
    # ========================================================

    write_csv(
        results
    )

    print(
        f"\nRuntime results saved to:"
    )

    print(
        f"{CSV_FILE}"
    )

    # ========================================================
    # Post-test cleanup
    # ========================================================

    cleanup_virtuoso()

    return (
        0
        if failed == 0 and errors == 0
        else 1
    )


if __name__ == "__main__":

    raise SystemExit(
        main()
    )
