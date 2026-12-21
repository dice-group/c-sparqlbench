

#!/bin/bash
set -e

TENTRIS_BIN="/path/to/tentris-install/bin/tentris"
CONFIG="/path/to/tentris-install/config/tentris-server-config.toml"

exec "$TENTRIS_BIN" --config "$CONFIG" serve
