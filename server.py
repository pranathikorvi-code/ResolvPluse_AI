#!/usr/bin/env python3
"""
ResolvPulse AI — Local Development Server
==========================================
Serves the dashboard on http://localhost:8080 using Python's built-in
http.server module. No third-party packages required.

Usage:
    python server.py
"""

import http.server
import socketserver
import os
import sys

PORT = 8080

# Change to the directory where this script lives (i.e. project root)
os.chdir(os.path.dirname(os.path.abspath(__file__)))


class CORSRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Simple HTTP file server with permissive CORS headers for local dev."""

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin',  '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.send_header('Cache-Control',                'no-store, no-cache, must-revalidate')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, fmt, *args):
        # Clean, minimal log output
        sys.stdout.write(f"  [{self.log_date_time_string()}]  {fmt % args}\n")
        sys.stdout.flush()


def main():
    with socketserver.TCPServer(('', PORT), CORSRequestHandler) as httpd:
        httpd.allow_reuse_address = True
        print(f"\n  ⚡ ResolvPulse AI — Dev Server")
        print(f"  ─────────────────────────────────────")
        print(f"  🌐  http://localhost:{PORT}")
        print(f"  📂  Serving: {os.getcwd()}")
        print(f"  Press Ctrl+C to stop.\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  🛑  Server stopped.")


if __name__ == '__main__':
    main()
