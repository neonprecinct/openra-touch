OpenRA Touch - WebAssembly build (Neon Precinct + Red Alert, Tiberian Dawn, Dune 2000)

Run it:
  1. Unzip, then cd into the folder.
  2. python3 serve.py            (or: python3 serve.py --local   to listen on 127.0.0.1 only)
  3. Open http://localhost:8080 in desktop Chrome/Chromium or Firefox.

The game chooser opens first. Neon Precinct is bundled and plays right away.
Red Alert / Tiberian Dawn / Dune 2000 contain only the GPL engine and mod files - no EA content.
On first launch they open the content installer; choose the Quick Install download. serve.py relays the
download through its /proxy?url= endpoint (the browser needs it for CORS). Downloaded content is kept in
the browser (IndexedDB), so it only happens once per browser.

serve.py has to be used (not file://) because it sends the COOP/COEP headers and provides the proxy.
Without --local it binds 0.0.0.0, so anyone on your LAN can use the proxy.
Optional port: python3 serve.py 9000
