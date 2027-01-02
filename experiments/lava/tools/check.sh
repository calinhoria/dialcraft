#!/usr/bin/env bash
# check.sh: the shared strict pretend watch; the loop is compared after its first whole round (4 + 10 s), that is all that differs
cd "$(dirname "$0")/.."; sed 's/wake(10, 8); run(8)/wake(10, 8); run(15)/' ../square-digits/tools/watch.mjs > build/check.mjs; node build/check.mjs build/face/zeus
