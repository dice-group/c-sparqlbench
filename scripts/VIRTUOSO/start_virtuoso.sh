#!/usr/bin/env bash

# Virtuoso installation

BIN_DIR="/upb/users/h/hashim/profiles/unix/cs/vos7-develop7-install/bin"
DB_DIR="/upb/users/h/hashim/profiles/unix/cs/virtuoso-develop7-test/database"

# Configuration and log files
INI_FILE="/upb/users/h/hashim/profiles/unix/cs/virtuoso-develop7-test/virtuoso.ini"
LOG_FILE="$DB_DIR/virtuoso.log"

# Executable
VIRTUOSO="$BIN_DIR/virtuoso-t"

echo "Starting Virtuoso..."
echo "Database: $DB_DIR"
echo "Configuration: $INI_FILE"
echo "Log: $LOG_FILE"

# Check required files
if [[ ! -x "$VIRTUOSO" ]]; then
    echo "ERROR: Virtuoso executable not found: $VIRTUOSO"
    exit 1
fi

if [[ ! -f "$INI_FILE" ]]; then
    echo "ERROR: Configuration file not found: $INI_FILE"
    exit 1
fi

cd "$DB_DIR" || exit 1

# Start Virtuoso
exec "$VIRTUOSO" -c "$INI_FILE" -f +foreground
