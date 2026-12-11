#!/usr/bin/env python3
"""Tiny static server for the Neon Precinct web build: python3 serve.py [port]  ->  open http://localhost:8080/"""
import http.server, os, sys, functools
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wwwroot') if os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wwwroot')) else os.path.dirname(os.path.abspath(__file__))
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.bin': 'application/octet-stream'}
    def end_headers(self):
        self.send_header('Cross-Origin-Opener-Policy', 'same-origin')
        self.send_header('Cross-Origin-Embedder-Policy', 'require-corp')
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def log_message(self, *a): pass
print('Serving', root, 'on http://localhost:%d/' % port)
http.server.ThreadingHTTPServer(('0.0.0.0', port), functools.partial(H, directory=root)).serve_forever()
