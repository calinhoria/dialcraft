#!/usr/bin/env bash
# film of the exported face: four glances of five seconds -> build/timber-watch.gif, first pictures build/first.png, always-on build/aod.png
set -e; cd "$(dirname "$0")/.."; node tools/watch.mjs build/zeus build/film.rgb > /dev/null; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i build/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" build/timber-watch.gif &
ffmpeg $V -i build/film.rgb -vf "select='eq(n,0)+eq(n,1)+eq(n,3)+eq(n,40)+eq(n,86)+eq(n,120)+eq(n,172)+eq(n,216)',tile=4x2" -frames:v 1 -fps_mode passthrough build/first.png
ffmpeg $V -i build/film.rgb -vf "select=eq(n\,40)" -frames:v 1 build/still.png; ffmpeg $V -i build/film.rgb.aod -frames:v 1 build/aod.png; wait; rm build/film.rgb build/film.rgb.aod; ls -la build/timber-watch.gif
