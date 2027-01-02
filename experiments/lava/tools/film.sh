#!/usr/bin/env bash
# film.sh <project folder>: film of the exported face, five wakings (the last with a new minute) -> build/face/watch.gif, still.png, strip.png; previews into the project
set -e; cd "$(dirname "$0")/.."; B=build/face; node ../square-digits/tools/watch.mjs $B/zeus $B/film.rgb > /dev/null; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i $B/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" $B/watch.gif &
ffmpeg $V -i $B/film.rgb -vf "select='eq(n,0)+eq(n,8)+eq(n,16)+eq(n,40)+eq(n,78)+eq(n,160)+eq(n,240)+eq(n,330)+eq(n,378)+eq(n,400)',scale=324:-2,tile=5x2" -frames:v 1 -fps_mode passthrough $B/strip.png &
ffmpeg $V -i $B/film.rgb -vf "select=eq(n\,78)" -frames:v 1 $B/film-still.png; ffmpeg $V -i $B/film.rgb.aod -frames:v 1 $B/aod.png; wait; rm $B/film.rgb $B/film.rgb.aod; cp $B/watch.gif "$1/preview.gif"; cp $B/film-still.png "$1/preview.png"; ls -la $B/watch.gif
