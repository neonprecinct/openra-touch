#!/usr/bin/env python3
"""Tiny static server for the OpenRA Touch web build.

    python3 serve.py [port]        ->  open http://localhost:8080/

Sends the COOP/COEP headers the WebAssembly build needs, and provides /proxy?url=... so the in-game
content downloader (Red Alert / Tiberian Dawn / Dune 2000) can fetch mirror lists and content packages
from other hosts (browsers block those cross-origin requests otherwise). The proxy only does GET/HEAD
for http(s) URLs. It listens on all interfaces so a phone/tablet on your LAN can connect; pass
--local to listen on 127.0.0.1 only.
"""
import http.server, os, sys, functools, shutil, urllib.request, urllib.parse

args = [a for a in sys.argv[1:] if not a.startswith('--')]
port = int(args[0]) if args else 8080
host = '127.0.0.1' if '--local' in sys.argv else '0.0.0.0'
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, 'wwwroot') if os.path.isdir(os.path.join(here, 'wwwroot')) else here

class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm', '.js': 'text/javascript',
                      '.mjs': 'text/javascript', '.json': 'application/json', '.bin': 'application/octet-stream', '.txt': 'text/plain'}

    def end_headers(self):
        self.send_header('Cross-Origin-Opener-Policy', 'same-origin')
        self.send_header('Cross-Origin-Embedder-Policy', 'require-corp')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def log_message(self, *a): pass

    def proxy(self, head=False):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        url = (q.get('url') or [''])[0]
        if not url.startswith(('http://', 'https://')):
            self.send_error(400, 'proxy: http(s) url required'); return
        try:
            req = urllib.request.Request(url, method='HEAD' if head else 'GET', headers={'User-Agent': 'OpenRA'})
            with urllib.request.urlopen(req, timeout=60) as r:
                self.send_response(r.status)
                for k in ('Content-Type', 'Content-Length', 'Last-Modified'):
                    if r.headers.get(k): self.send_header(k, r.headers[k])
                self.end_headers()
                if not head: shutil.copyfileobj(r, self.wfile, 1 << 20)
        except urllib.error.HTTPError as e:
            self.send_error(e.code, 'proxy: upstream ' + str(e.code))
        except Exception as e:
            self.send_error(502, 'proxy: ' + str(e)[:200])

    def do_GET(self):
        if self.path.startswith('/proxy?'): return self.proxy()
        return super().do_GET()

    def do_HEAD(self):
        if self.path.startswith('/proxy?'): return self.proxy(True)
        return super().do_HEAD()

print('Serving', root, 'on http://localhost:%d/  (Ctrl+C to stop)' % port)
http.server.ThreadingHTTPServer((host, port), functools.partial(H, directory=root)).serve_forever()
