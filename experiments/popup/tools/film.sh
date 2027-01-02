#!/usr/bin/env bash
# film.sh <project folder>: film of the exported face, five wakings (the last with a new minute) -> build/face/watch.gif, still.png, strip.png; previews into the project
export SEED=${SEED:-3}; set -e; # this chance shows all four folds
 cd "$(dirname "$0")/.."; B=build/face; tools/check.sh $B/film.rgb > /dev/null; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i $B/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" $B/watch.gif &
ffmpeg $V -i $B/film.rgb -vf "select='eq(n,5)+eq(n,10)+eq(n,91)+eq(n,98)+eq(n,175)+eq(n,181)+eq(n,260)+eq(n,267)+eq(n,374)+eq(n,385)',scale=324:-2,tile=5x2" -frames:v 1 -fps_mode passthrough $B/strip.png &
ffmpeg $V -i $B/film.rgb -vf "select=eq(n\,78)" -frames:v 1 $B/film-still.png; ffmpeg $V -i $B/film.rgb.aod -frames:v 1 $B/aod.png; wait; rm $B/film.rgb $B/film.rgb.aod; cp $B/watch.gif "$1/preview.gif"; cp $B/film-still.png "$1/preview.png"; ls -la $B/watch.gif
