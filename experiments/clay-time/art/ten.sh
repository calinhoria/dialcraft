#!/usr/bin/env bash
# all ten digits in one clay, GPT Image in the look of digits.png -> art/ten.png
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d); cp "$O/digits.png" "$W/style.png"
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -i "$W/style.png" -- "Use your image_generation tool with the attached image as input.

PROMPT: A sheet with the ten digits 0 1 2 3 4 (upper row) and 5 6 7 8 9 (lower row), strict grid of 5 columns and 2 rows, in exactly the hand-modelled plasticine look of the attached picture: fat, soft, rounded digits with fingerprints, thumb dents and gently uneven edges, soft light from the upper left. ALL ten digits are made of the same blue clay as the blue 0 of the attached picture. The 0, 1 and 9 have the same shapes as in the attached picture. All digits have the same height and the same stroke thickness, stand on the same bottom line in their row, and each is alone in the middle of its own equal cell with wide free space around it, never touching its neighbour or the edge. Every digit is clearly readable, the holes of 0, 4, 6, 8 and 9 are open and large enough to see the backdrop through them. The backdrop is one flat plain lilac pink #EE88DD everywhere, also inside the holes, with no shadows, no texture and no gradient. No text, no other objects, no glare, no glossy highlights, no frame.

SIZE: 1740x928 landscape

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -2
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/ten.png"; ls -la "$O/ten.png"
