# bg.sh <secs> <shot> [actions] : run cdp test detached, output in /tmp/t.out
cd /workspace/openra-android
pkill -f "remote-debugging-port=9333"; sleep 0.3
pkill -f "serve.py 8099"; sleep 0.5
XDG_CONFIG_HOME=/workspace/openra-android/test-config nohup python3 web-out/wwwroot/serve.py 8099 > /tmp/serve.log 2>&1 &
for i in $(seq 1 30); do curl -sf -o /dev/null http://127.0.0.1:8099/index.html && break; sleep 0.5; done
. wasm/emenv.sh >/dev/null; [ -n "$KEEP" ] || rm -rf /tmp/np-chrome
timeout $(( $1 + 120 )) node wasm/cdp.mjs http://127.0.0.1:8099/$NPPATH $1 $2 $3 > /tmp/t.raw 2>&1
cut -c1-400 /tmp/t.raw | awk '!seen[$0]++' > /tmp/t.out; echo DONE >> /tmp/t.out
