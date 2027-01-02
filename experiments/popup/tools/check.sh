#!/usr/bin/env bash
# check.sh [film.rgb]: the pretend watch of square-digits with the checks of this face behind it; with a file name it only films. SEED=n: the same chance every time
cd "$(dirname "$0")/.."; O=build/check${SEED:-}.mjs; (sed '/^\/\/ ---- checks/,$d' ../square-digits/tools/watch.mjs | sed "s/^let d = await load('a')/if (process.env.SEED) { let s = +process.env.SEED * 7919; Math.random = () => (s = (s * 16807) % 2147483647) \/ 2147483647 }\n&/"; cat tools/checks.mjs) > $O; node $O build/face/zeus "$@"
