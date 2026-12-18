

#!/bin/bash
set -e

TENTRIS_BIN="/upb/users/h/hashim/profiles/unix/cs/tentris-install/bin/tentris"
CONFIG="/upb/users/h/hashim/profiles/unix/cs/tentris-install/config/tentris-server-config.toml"

exec "$TENTRIS_BIN" --config "$CONFIG" serve
