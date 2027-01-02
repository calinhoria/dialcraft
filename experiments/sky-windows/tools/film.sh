#!/usr/bin/env bash
# film of the exported face on the pretend watch -> build/sky-watch.gif, stills build/film.png, always-on build/aod.png
set -e; cd "$(dirname "$0")/.."; node tools/watch.mjs build/zeus build/film.rgb 07:12 12:48 19:35 22:06; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 8 -i build/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none" build/sky-watch.gif
ffmpeg $V -r 8 -i build/film.rgb -vf "select='eq(mod(n,48),14)+eq(mod(n,48),40)',tile=4x2" -frames:v 1 build/film.png; ffmpeg $V -i build/film.rgb.aod -frames:v 1 build/aod.png; rm build/film.rgb build/film.rgb.aod; ls -la build/sky-watch.gif
