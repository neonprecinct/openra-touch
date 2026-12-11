# test.sh <lines> <seconds> <shot> [actions.json]
cd /workspace/openra-android
pkill -f "serve.py 8099"; (nohup python3 web-out/wwwroot/serve.py 8099 > /tmp/serve.log 2>&1 &); sleep 1
. wasm/emenv.sh >/dev/null; rm -rf /tmp/np-chrome
S=${2:-60}
timeout $((S + 90)) node wasm/cdp.mjs http://127.0.0.1:8099/ $S ${3:-/tmp/w1.png} $4 2>&1 | cut -c1-400 | awk '!seen[$0]++' | tail -${1:-40}
