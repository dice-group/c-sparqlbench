#!/bin/bash

cd /upb/users/h/hashim/profiles/unix/cs/qlever-wikidata-truthy-retry || exit 1

export PATH="/upb/users/h/hashim/profiles/unix/cs/qlever-install/usr/bin:/upb/users/h/hashim/profiles/unix/cs/.local/bin:$PATH"

export LD_LIBRARY_PATH="/upb/users/h/hashim/profiles/unix/cs/qlever-install/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH}"

qlever --qleverfile Qleverfile start
