#!/bin/bash

PID=$(pgrep -f 'virtuoso-t' | head -n 1)

if [ -z "$PID" ]; then
    echo "Virtuoso is not running."
    exit 0
fi

echo "Stopping Virtuoso (PID: $PID)..."
kill "$PID"

# Wait until the process exits (maximum 60 seconds)
for i in {1..60}; do
    if ! kill -0 "$PID" 2>/dev/null; then
        echo "Virtuoso stopped successfully."
        exit 0
    fi
    sleep 1
done

echo "Virtuoso did not stop within 60 seconds."
echo "Use kill -9 $PID only if necessary."
