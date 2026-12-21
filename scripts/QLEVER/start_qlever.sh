#!/bin/bash

cd /path/to/qlever-wikidata-truthy-retry || exit 1

export PATH="/path/to/qlever-install/usr/bin:/path/to/.local/bin:$PATH"

export LD_LIBRARY_PATH="/path/to/qlever-install/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH}"

qlever --qleverfile Qleverfile start
