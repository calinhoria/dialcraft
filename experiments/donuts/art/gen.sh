#!/usr/bin/env bash
# gen.sh: the source picture -> art/dough.png (GPT Image through codex)
cd "$(dirname "$0")"; GEN="$PWD/../../square-digits/tools/gen.sh"; B="$PWD/../build"
one() { mkdir -p "$B/$1"; bash "$GEN" "$B/$1" "$2" && cp "$B/$1/out.png" "$1.png"; }
one dough "Seamless close photograph of the smooth golden brown surface of a freshly fried yeast donut without any glaze, sugar or sprinkles, seen from straight above, filling the whole square picture evenly: fine soft pores, tiny darker golden freckles, even diffuse light, no shine, no edges, no holes, no objects, no text."
