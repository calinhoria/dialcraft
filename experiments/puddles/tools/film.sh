#!/usr/bin/env bash
# film.sh: film of the exported face, five wakings -> build/puddles/watch.gif, still.png, aod.png, strip.png
set -e; cd "$(dirname "$0")/.."; B=build/puddles; node ../square-digits/tools/watch.mjs $B/zeus $B/film.rgb > /dev/null; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i $B/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" $B/watch.gif &
ffmpeg $V -i $B/film.rgb -vf "select='eq(n,0)+eq(n,6)+eq(n,12)+eq(n,18)+eq(n,23)+eq(n,28)+eq(n,36)+eq(n,160)+eq(n,366)+eq(n,400)',scale=324:-2,tile=5x2" -frames:v 1 -fps_mode passthrough $B/strip.png &
ffmpeg $V -i $B/film.rgb -vf "select=eq(n\,78)" -frames:v 1 $B/still.png; ffmpeg $V -i $B/film.rgb.aod -frames:v 1 $B/aod.png; wait; rm $B/film.rgb $B/film.rgb.aod; ls -la $B/watch.gif
