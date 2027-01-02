#!/usr/bin/env bash
# film.sh energy|beer|cells: film of the exported face, five glances -> build/<name>/watch.gif, still.png, aod.png, strip.png
set -e; cd "$(dirname "$0")/.."; B=build/$1; node tools/watch.mjs $B/zeus $B/film.rgb > /dev/null; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i $B/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" $B/watch.gif &
ffmpeg $V -i $B/film.rgb -vf "select='eq(n,0)+eq(n,10)+eq(n,105)+eq(n,160)+eq(n,182)+eq(n,230)+eq(n,290)+eq(n,330)+eq(n,368)+eq(n,374)',scale=324:-2,tile=5x2" -frames:v 1 -fps_mode passthrough $B/strip.png &
ffmpeg $V -i $B/film.rgb -vf "select=eq(n\,46)" -frames:v 1 $B/still.png; ffmpeg $V -i $B/film.rgb.aod -frames:v 1 $B/aod.png; wait; rm $B/film.rgb $B/film.rgb.aod; ls -la $B/watch.gif
