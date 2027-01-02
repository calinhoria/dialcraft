#!/usr/bin/env bash
# all.sh: the four effects side by side -> previews/rectangle-ideas/2-all.gif (needs build/head.png, the line of names)
cd "$(dirname "$0")/.."; O=../../previews/rectangle-ideas
ffmpeg -v error -y -i build/head.png -i $O/2-A-wave.gif -i $O/2-B-minute-change.gif -i $O/2-C-wind.gif -i $O/2-D-two-sides.gif -filter_complex "[0]loop=-1:1,fps=50/3[h];[h][1]overlay=0:52:shortest=1[a];[a][2]overlay=448:52[b];[b][3]overlay=896:52[c];[c][4]overlay=1344:52,split[x][y];[x]palettegen=255[p];[y][p]paletteuse=dither=none" -frames:v 112 $O/2-all.gif
