cd /workspace/openra-android
pkill -f "serve.py 8099"; sleep 0.5
nohup python3 web-out/wwwroot/serve.py 8099 > /tmp/serve.log 2>&1 &
for i in $(seq 1 30); do curl -sf -o /dev/null http://127.0.0.1:8099/packs.json && break; curl -sf -o /dev/null http://127.0.0.1:8099/index.html && break; sleep 0.5; done
. wasm/emenv.sh >/dev/null
for m in ra cnc d2k; do rm -rf /tmp/np-chrome; timeout 150 node wasm/cdp.mjs "http://127.0.0.1:8099/?mod=$m" 25 /tmp/m-$m.png > /tmp/m-$m.raw 2>&1; done
echo ALLDONE > /tmp/mods.done
