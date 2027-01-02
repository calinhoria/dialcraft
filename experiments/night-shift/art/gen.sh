#!/usr/bin/env bash
# gen.sh empty|people: GPT Image over scene.png -> art/<name>.png
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d); cp "$O/scene.png" "$W/scene.png"
case $1 in
empty) P="Edit the attached picture scene.png: remove every person and the cat from the rooms, and nothing else. Where they were, continue the wall, the floor, the ladder, the sofa, the bed and the furniture behind them. The woman at the stove, the boy with the watering can (remove the can too), the person on the ladder, the cat on the red sofa, the cellist with the cello, bow and music stand, the woman reading in bed (the bed stays, made, with its green blanket), the dancer: all gone. Also remove the steam over the pot. Every other thing keeps its exact place, size, colour and light: same digits, same frames, same rooms, same lamps, same neon sign, same canvas and aspect, so that the result lies exactly on top of the original."; S="1150x1368 portrait";;
people) P="A sprite sheet for an animation, in exactly the handmade miniature clay look of the attached picture scene.png, with the same characters. Strict grid of 6 columns and 5 rows, every sprite in the middle of its own equal cell, complete, never touching the cell edge, same size and same foot line within a row. The background is one flat pure magenta #FF00FF everywhere, no shadows on it, no lines, no text, no furniture. Row 1: a woman with dark bun and red apron walking to the right, seen from the side, 6 steps of one walk cycle with clearly different legs and arms. Row 2: a boy with orange knitted cap and cream sweater seen from behind, climbing, 6 steps of one climbing cycle with alternating raised arms and legs, without a ladder. Row 3: the dancer with dark bun in a red dress turning a pirouette on one toe, 6 angles of one full turn: front, three-quarter, side, back, other side, other three-quarter. Row 4: a white and orange cat walking to the right, 6 steps of one walk cycle. Row 5: a woman with dark bob hair and dark green dress sitting and playing the cello, 6 positions of the bow from far left to far right."; S="1536x1280 landscape";;
esac
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -i "$W/scene.png" -- "Use your image_generation tool with the attached image as input.

PROMPT: $P

SIZE: $S

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -2
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/$1.png"; ls -la "$O/$1.png"
