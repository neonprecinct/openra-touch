export EMSDK_PATH=/home/box/.dotnet/packs/Microsoft.NET.Runtime.Emscripten.3.1.56.Sdk.linux-x64/10.0.16/tools
export DOTNET_EMSCRIPTEN_LLVM_ROOT=$EMSDK_PATH/bin
export DOTNET_EMSCRIPTEN_NODE_JS=/home/box/.dotnet/packs/Microsoft.NET.Runtime.Emscripten.3.1.56.Node.linux-x64/10.0.16/tools/bin/node
export DOTNET_EMSCRIPTEN_BINARYEN_ROOT=$EMSDK_PATH
export EM_CACHE=/home/box/.dotnet/packs/Microsoft.NET.Runtime.Emscripten.3.1.56.Cache.linux-x64/10.0.16/tools/emscripten/cache
export EM_CONFIG=$EMSDK_PATH/emscripten/.emscripten
export PATH=$EMSDK_PATH/emscripten:$EMSDK_PATH/bin:$(dirname $DOTNET_EMSCRIPTEN_NODE_JS):$PATH
export FROZEN_CACHE=
