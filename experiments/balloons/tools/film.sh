#!/usr/bin/env bash
# film.sh [project folder]: film of the exported face, four wakings -> build/face/watch.gif, still.png, aod.png, strip.png; into the project folder too
set -e; cd "$(dirname "$0")/.."; B=build/face; node tools/watch.mjs $B/zeus $B/film.rgb > /dev/null; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i $B/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" $B/watch.gif &
ffmpeg $V -i $B/film.rgb -vf "select='eq(n,5)+eq(n,10)+eq(n,15)+eq(n,20)+eq(n,26)+eq(n,42)+eq(n,50)+eq(n,126)+eq(n,216)+eq(n,312)',scale=324:-2,tile=5x2" -frames:v 1 -fps_mode passthrough $B/strip.png &
ffmpeg $V -i $B/film.rgb -vf "select=eq(n\,70)" -frames:v 1 $B/film-still.png; ffmpeg $V -i $B/film.rgb.aod -frames:v 1 $B/aod.png; wait; rm $B/film.rgb $B/film.rgb.aod; ls -la $B/watch.gif
[ -z "$1" ] || { cp $B/watch.gif "$1/preview.gif"; cp $B/film-still.png "$1/preview.png"; }
