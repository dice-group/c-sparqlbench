#!/bin/bash

PID=$(pgrep -f 'tentris' | head -n 1)

if [ -z "$PID" ]; then
    echo "Tentris is not running."
    exit 0
fi

echo "Stopping Tentris (PID: $PID)..."
kill "$PID"

# Wait until the process exits (maximum 60 seconds)
for i in {1..60}; do
    if ! kill -0 "$PID" 2>/dev/null; then
        echo "Tentris stopped successfully."
        exit 0
    fi
    sleep 1
done

echo "Tentris did not stop within 60 seconds."
echo "Use kill -9 $PID only if necessary."
