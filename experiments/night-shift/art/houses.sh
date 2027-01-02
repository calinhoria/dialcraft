#!/usr/bin/env bash
# the ten houses, furnished by GPT Image over plan.png -> art/houses.png
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d); cp "$O/plan.png" "$W/plan.png"; cp "$O/empty.png" "$W/style.png"
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -i "$W/plan.png" -i "$W/style.png" -- "Use your image_generation tool with both attached images as input.

PROMPT: The first picture, plan.png, is an exact plan: ten houses in the shape of the digits 0 1 2 3 4 (upper row) and 5 6 7 8 9 (lower row) in a strict 5 x 2 grid on a dark blue night sky. The second picture, style.png, shows the look: a handmade miniature clay dollhouse, cut open. Draw the plan in that look. Keep the exact position, outline, size and proportions of every digit, every pale frame, every floor line, every ladder and every chimney, same grid, same canvas aspect, so that the result lies exactly on top of plan.png. The pale bands become rounded clay walls and floors of the same thickness. The ladders become wooden ladders at exactly the same place and size. The red boxes on top become small brick chimneys. Furnish every room in the look of style.png: warm lit wallpaper in amber, coral, sage green and honey wood, one glowing lamp in every room, small furniture and things: shelves with books, sofa, bed, stove with pots, table and chairs, bathroom sink, plants, pictures, curtains, windows, a record player. Keep the furniture low and against the back wall, and keep the floor in front free so that somebody can walk there. NO people, NO animals, no text, no snow, no smoke, no neon sign. The sky between and inside the digits stays one flat colour #00021E, no stars, no glow. Every house is furnished differently. Sharp, evenly lit, clear warm light.

SIZE: 1740x928 landscape

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -2
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/houses.png"; ls -la "$O/houses.png"
