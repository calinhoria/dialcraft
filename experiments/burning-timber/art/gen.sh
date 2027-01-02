#!/usr/bin/env bash
# the charred timber sheet, drawn by GPT Image: guide.png gives the shapes, reference.png (the picture the user wants) the wood. gen.sh <name>
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d); cp "$O/guide.png" "$O/reference.png" "$W/"
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -i "$W/guide.png" -i "$W/reference.png" -- "Use your image_generation tool with both attached images as input.

PROMPT: Image 1 (guide.png) shows the ten digits 0 1 2 3 4 / 5 6 7 8 9 as white shapes on black in a strict 5 x 2 grid. Image 2 (reference.png) is a clock made of charred burning timber. Redraw image 1 so that every digit is made of EXACTLY the burning wood of image 2. Keep position, size, outline and proportions of every digit of image 1, same 5 x 2 grid, same canvas, so the result lies exactly on top of the guide.
WOOD, as in image 2: one solid log carved into the digit, burnt to charcoal, broken by a network of irregular cracks into uneven chunks, exactly as dense and as large as in image 2: about 18 to 24 chunks in a digit like 0 or 8, big ones beside small ones, cracks running both along and across the stroke and not in line with each other (never a regular brick pattern, never two even rows). Fine wood grain with long fibres running along the stroke, matte black to dark warm grey, a little pale ash on the upper sides, real depth and volume.
GLOW, as in image 2: molten orange light comes from deep inside the cracks, bright yellow-orange veins of molten light in about half of all cracks, branching through the middle of the strokes at the top, the sides and the bottom alike, deep red in others, black in the rest. This network of glowing veins is what makes image 2 beautiful: do not leave it out. The edge of the digit is rough burnt wood with embers eating into it: uneven, broken, here bright orange and wide, there dark red and thin, brighter along the bottom and the inner edges of the holes. NOT an even outline, NOT a neon line, NOT a stroke. The outline must still be readable all around on black.
NO flames, NO tongues of fire, NO sparks, NO smoke: the flames are added later. Background pure flat black #000000. Photorealistic, sharp, high contrast, seen exactly from the front.

SIZE: 1800x856 landscape

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null > "$W/log" 2>&1
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/$1.png" && echo "$1 ok"
