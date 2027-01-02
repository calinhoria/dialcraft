#!/usr/bin/env bash
# gen.sh digits|crab : pictures by GPT Image -> art/<name>.png
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d); N=$1; I=()
case $N in
digits) cp "$O/../../../previews/rectangle-ideas/1-tide-line.png" "$W/in.png"; I=(-i "$W/in.png"); S="1152x1376 portrait"
P="Edit the attached picture: the same beach from straight above, the same warm pale apricot wet sand, the same golden light from the upper left and the same hand-dug grooves with crumbly raised sand rims, but there is NO sea, NO water and NO foam anywhere: only smooth even sand over the whole picture, evenly lit, no bright patch and no dark corner. The digits are bigger and fill the picture: upper row 1 and 0, lower row 0 and 9, in two equal columns, all four of the same height, each digit 40 percent of the picture height, the four together nearly as wide as the picture with a margin of 9 percent left and right, the grooves about one and a half times as wide as in the attached picture, deep, with dark clear shadow inside so that the time 10 09 reads from far away. Upper row begins at 13 percent of the height, lower row ends at 95 percent. Above them, centred at the very top, small pressed letters FRI 01. The screen is a rounded rectangle whose corners will be cut off: keep the corners plain sand, draw no frame, no border, no bezel, no reflections of glass.";;
crab) S="1536x1024 landscape"
P="Sprite sheet on a perfectly flat pure magenta (#FF00FF) background: one and the same small beach crab seen from exactly straight above, in 6 poses of its sideways walk, 3 columns and 2 rows of equal cells, each crab centred in its cell, the same size and the same direction in all cells (its face with the two eyes points up). Simple bold shapes that survive at 45 pixels: a wide smooth vivid coral red shell with one lighter orange patch, two big claws held forward, four thick legs on each side, the legs clearly in different positions from pose to pose, black eyes. Realistic but simplified, clear dark edges, no shadow, no text, no grid lines.";;
esac
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" "${I[@]}" -- "Use your image_generation tool to make one image.

PROMPT: $P

SIZE: $S

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -3
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/$N.png"; ls -la "$O/$N.png"
