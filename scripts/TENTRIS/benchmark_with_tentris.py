#!/usr/bin/env python3

import os
import re
import csv
import json
import time
import glob
import subprocess

# --------------------------------------------------
# Configuration
# --------------------------------------------------

HOME = os.path.expanduser("~")

REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# The read-only benchmark queries (from c-sparql requests)
QUERY_DIR = os.environ.get("QUERY_DIR", os.path.join(REPO_DIR, "benchmark-queries", "c-sparql", "requests"))

JENA_HOME = os.environ.get(
    "JENA_HOME", os.path.join(HOME, "jena-wikidata-truthy/apache-jena-6.2.0")
)

JENA_BIN = os.path.join(JENA_HOME, "bin/rsparql")

RIOT_BIN = os.path.join(JENA_HOME, "bin/riot")

JAVA_HOME = os.environ.get("JAVA_HOME", os.path.join(HOME, "jena-wikidata-truthy/java"))

ENDPOINT = os.environ.get("ENDPOINT", "http://127.0.0.1:9080/sparql")

TIMEOUT = 300

OUTPUT_CSV = os.environ.get(
    "OUTPUT_CSV", os.path.join(REPO_DIR, "results", "tentris.results.csv")
)

# --------------------------------------------------
# Environment
# --------------------------------------------------

env = os.environ.copy()
env["JAVA_HOME"] = JAVA_HOME
env["PATH"] = JAVA_HOME + "/bin:" + env.get("PATH", "")


# --------------------------------------------------
# Detect query type
# --------------------------------------------------

def get_query_type(query):

    cleaned = re.sub(r"(?m)^\s*#.*$", "", query)

    cleaned = re.sub(
        r"(?im)^\s*PREFIX\s+[^\s:]*:\s*<[^>]+>\s*",
        "",
        cleaned
    )

    cleaned = re.sub(
        r"(?im)^\s*BASE\s*<[^>]+>\s*",
        "",
        cleaned
    )

    match = re.search(
        r"\b(SELECT|ASK|CONSTRUCT|DESCRIBE)\b",
        cleaned,
        re.IGNORECASE
    )

    return match.group(1).upper() if match else None


# --------------------------------------------------
# Result structure
# --------------------------------------------------

def make_result(query_id, query_type, runtime="", count="",
                status="FAILED", error=""):

    return {
        "query_id": query_id,
        "query_type": query_type or "",
        "runtime_seconds": runtime,
        "result_count": count,
        "status": status,
        "error": error
    }


# --------------------------------------------------
# Count RDF triples using Jena RIOT
# --------------------------------------------------

def count_graph_triples(output):

    process = subprocess.run(
        [
            RIOT_BIN,
            "--syntax=TURTLE",
            "--count",
            "-"
        ],
        input=output,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env=env
    )

    riot_output = process.stdout + "\n" + process.stderr

    if process.returncode != 0:
        raise RuntimeError(
            "RIOT parsing failed: " + riot_output.strip()[:900]
        )

    match = re.search(
        r"Triples\s*=\s*([\d,]+)",
        riot_output
    )

    if not match:
        raise RuntimeError(
            "Could not extract triple count: "
            + riot_output.strip()[:900]
        )

    return int(match.group(1).replace(",", ""))


# --------------------------------------------------
# Execute one query
# --------------------------------------------------

def execute_query(query_file):

    query_id = os.path.basename(query_file).removesuffix(".rq")

    with open(query_file, "r", encoding="utf-8") as f:
        query = f.read()

    query_type = get_query_type(query)

    if not query_type:
        return make_result(
            query_id,
            "",
            status="FAILED",
            error="Could not identify query type"
        )

    result_format = (
        "TURTLE"
        if query_type in ("CONSTRUCT", "DESCRIBE")
        else "JSON"
    )

    command = [
        JENA_BIN,
        "--service", ENDPOINT,
        "--query", query_file,
        "--results", result_format,
        "--post"
    ]

    # ----------------------------------------------
    # Execute query and measure runtime
    # ----------------------------------------------

    start = time.monotonic()

    try:

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            env=env
        )

        runtime = round(time.monotonic() - start, 3)

    except subprocess.TimeoutExpired:

        runtime = round(time.monotonic() - start, 3)

        return make_result(
            query_id,
            query_type,
            runtime=runtime,
            status="TIMEOUT",
            error=f"Exceeded {TIMEOUT} seconds"
        )

    except Exception as e:

        runtime = round(time.monotonic() - start, 3)

        return make_result(
            query_id,
            query_type,
            runtime=runtime,
            status="FAILED",
            error=str(e)[:1000]
        )

    # ----------------------------------------------
    # Check rsparql execution
    # ----------------------------------------------

    if process.returncode != 0:

        error = process.stderr or process.stdout

        return make_result(
            query_id,
            query_type,
            runtime=runtime,
            status="FAILED",
            error=error.strip()[:1000]
        )

    output = process.stdout

    # ----------------------------------------------
    # SELECT and ASK results
    # ----------------------------------------------

    if query_type in ("SELECT", "ASK"):

        try:

            data = json.loads(output)

            if query_type == "SELECT":
                count = len(data["results"]["bindings"])

            else:
                count = 1 if data["boolean"] else 0

        except Exception as e:

            return make_result(
                query_id,
                query_type,
                runtime=runtime,
                status="FAILED",
                error=("JSON parsing failed: " + str(e))[:1000]
            )

    # ----------------------------------------------
    # CONSTRUCT and DESCRIBE results
    # ----------------------------------------------

    else:

        try:

            count = count_graph_triples(output)

        except subprocess.TimeoutExpired:

            return make_result(
                query_id,
                query_type,
                runtime=runtime,
                status="FAILED",
                error="RIOT triple counting exceeded timeout"
            )

        except Exception as e:

            return make_result(
                query_id,
                query_type,
                runtime=runtime,
                status="FAILED",
                error=str(e)[:1000]
            )

    return make_result(
        query_id,
        query_type,
        runtime=runtime,
        count=count,
        status="SUCCESS"
    )


# --------------------------------------------------
# Main benchmark
# --------------------------------------------------

def main():

    query_files = sorted(
        f for f in glob.glob(os.path.join(QUERY_DIR, "**", "*.rq"), recursive=True)
        if os.sep + "Update" + os.sep not in f
    )

    if not query_files:
        print("No .rq files found!")
        return

    print("=" * 65)
    print("Tentris rsparql Benchmark")
    print("=" * 65)
    print(f"Endpoint: {ENDPOINT}")
    print(f"Query directory: {QUERY_DIR}")
    print(f"Total queries: {len(query_files)}")
    print(f"Timeout: {TIMEOUT} seconds")
    print(f"Output CSV: {OUTPUT_CSV}")
    print("=" * 65)

    fields = [
        "query_id",
        "query_type",
        "runtime_seconds",
        "result_count",
        "status",
        "error"
    ]

    successful = 0
    failed = 0
    timed_out = 0

    with open(
        OUTPUT_CSV,
        "w",
        newline="",
        encoding="utf-8"
    ) as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=fields
        )

        writer.writeheader()

        for i, query_file in enumerate(query_files, 1):

            result = execute_query(query_file)

            writer.writerow(result)
            csvfile.flush()

            status = result["status"]

            if status == "SUCCESS":
                successful += 1

            elif status == "TIMEOUT":
                timed_out += 1

            else:
                failed += 1

            print(
                f"[{i}/{len(query_files)}] "
                f"{result['query_id']:<35} "
                f"{status:<8} "
                f"{result['runtime_seconds']} s "
                f"Results: {result['result_count']}",
                flush=True
            )

    print("\n" + "=" * 65)
    print("BENCHMARK COMPLETED")
    print("=" * 65)
    print(f"Total:      {len(query_files)}")
    print(f"Successful: {successful}")
    print(f"Failed:     {failed}")
    print(f"Timed out:  {timed_out}")
    print(f"CSV file:   {OUTPUT_CSV}")
    print("=" * 65)


if __name__ == "__main__":
    main()

