#!/usr/bin/env bash
# check.sh [film.rgb]: the pretend watch of square-digits with the checks of this face behind it; with a file name it only films
cd "$(dirname "$0")/.."; (sed '/^\/\/ ---- checks/,$d' ../square-digits/tools/watch.mjs; cat tools/checks.mjs) > build/check.mjs; node build/check.mjs build/face/zeus "$@"
