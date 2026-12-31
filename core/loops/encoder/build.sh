#!/bin/sh
# rects.c (from Rect Player) -> a script for a worker of the page, with its WASM inside. Needs emscripten.
cd "$(dirname "$0")" || exit 1
for f in rects; do
  emcc -O3 -msimd128 $f.c -o $f.js -sMODULARIZE=1 -sEXPORT_NAME=make_$f -sSINGLE_FILE=1 -sENVIRONMENT=worker -sFORCE_FILESYSTEM=1 -sINVOKE_RUN=0 -sINITIAL_MEMORY=64MB -sALLOW_MEMORY_GROWTH=1 -sMAXIMUM_MEMORY=2GB -sSTACK_SIZE=1MB -sEXPORTED_RUNTIME_METHODS=FS,callMain,ENV || exit 1
done
