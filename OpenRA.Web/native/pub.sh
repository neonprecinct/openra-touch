set -e
cd /workspace/openra-android/src
export PATH=$HOME/.dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
rm -rf ../web-out
# runtime.o includes the generated m2n table but is not rebuilt incrementally
rm -f OpenRA.Web/obj/Release/wasm/for-publish/*.o
dotnet publish OpenRA.Web/OpenRA.Web.csproj -c Release -nologo -o ../web-out -p:RunAOTCompilation=true -p:NpWeb=true "$@" > /tmp/wp.log 2>&1 || { grep -E " error " /tmp/wp.log | sort -u | cut -c1-300 | head; exit 1; }
python3 OpenRA.Web/pack-data.py . ../web-out/wwwroot/data
cp OpenRA.Web/serve.py ../web-out/wwwroot/
