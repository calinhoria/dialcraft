#!/usr/bin/env bash
# film of the exported face on the pretend watch -> build/tide-watch.gif, stills build/film.png, always-on build/aod.png
set -e; cd "$(dirname "$0")/.."; node tools/watch.mjs build/zeus build/film.rgb 10:09 23:46 15:58 07:31 && V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 8 -i build/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none" build/tide-watch.gif
ffmpeg $V -r 8 -i build/film.rgb -vf "select='eq(mod(n,40),20)',tile=4x1" -frames:v 1 build/film.png; ffmpeg $V -i build/film.rgb.aod -frames:v 1 build/aod.png; rm build/film.rgb build/film.rgb.aod; ls -la build/tide-watch.gif
