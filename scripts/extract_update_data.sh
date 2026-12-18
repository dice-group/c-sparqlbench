#!/usr/bin/env bash
# Unpacks the initial and expected graphs of the update tests (64 Turtle
# files, ~712 MB unpacked) from archives/update-data.tar.gz, verifies the
# checksum and copies them into
# update_runner/update_{fuseki,virtuoso,qlever,tentris}/<operation>/.
# The data is identical for all four triple stores.
#
# Usage: bash scripts/extract_update_data.sh [path/to/update-data.tar.gz]
set -euo pipefail

SHA256="2f3b452d96d123775a548d1764e7e1cf54a69dfcc10b68a8a91626ffa5b56f8b"
STORES=(fuseki virtuoso qlever tentris)

REPO="$(cd "$(dirname "$0")/.." && pwd)"
ARCHIVE="$(realpath "${1:-$REPO/archives/update-data.tar.gz}")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "$SHA256  $ARCHIVE" | sha256sum -c -
tar -xzf "$ARCHIVE" -C "$TMP"

for store in "${STORES[@]}"; do
  cp -r "$TMP/update-data/." "$REPO/update_runner/update_$store/"
  echo "Copied $(find "$TMP/update-data" -type f | wc -l) files into update_runner/update_$store/"
done
