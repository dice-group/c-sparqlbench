#!/usr/bin/env python3
"""
Simple HTTP server to serve LOAD test data files
Run this before executing the test suite:
    python3 serve_data.py
Then LOAD queries will fetch from: http://localhost:8889/load-default.ttl
"""

import http.server
import socketserver
from pathlib import Path
import os

PORT = 8889
BASE_DIR = Path(__file__).resolve().parent

class LoadDataHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Serve files from BASE_DIR/data/ directory
        path = os.path.normpath(path)
        if path.startswith('/'):
            path = path[1:]
        return str(BASE_DIR / path)

    def end_headers(self):
        # Add CORS headers to allow the SPARQL server to access
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        super().end_headers()

if __name__ == '__main__':
    Handler = LoadDataHandler
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"✓ HTTP Server started on http://localhost:{PORT}")
        print(f"  Serving LOAD test data files from: {BASE_DIR}")
        print(f"  Example: http://localhost:{PORT}/load-default.ttl")
        print("\nPress Ctrl+C to stop server\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
