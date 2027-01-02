#!/usr/bin/env bash
# ten fat digits dug into sand with a narrow edge: shapes of fat-guide.png, look of ten.png -> art/<name>.png (fat.sh [name])
O="$(cd "$(dirname "$0")" && pwd)"; N="${1:-fat}"; W=$(mktemp -d); cp "$O/fat-guide.png" "$W/guide.png"; cp "$O/ten.png" "$W/style.png"
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -i "$W/guide.png" -i "$W/style.png" -- "Use your image_generation tool with both attached images as input.

PROMPT: The first attached image is the exact layout: ten very fat digits 0 1 2 3 4 (upper row) and 5 6 7 8 9 (lower row). Keep every turquoise digit EXACTLY where it is, with exactly the same shape, the same great thickness and the same size. Only change the surface around them to the sand of the second attached image: smooth even orange beach sand seen from straight above, and around every digit, also around its inner islands, ONE NARROW raised edge of small crumbly sand clumps, about 16 pixels wide, lying outside the turquoise, with a short soft shadow at its lower right. The turquoise stays ONE FLAT PLAIN COLOUR #00A8B8 up to the edge, without shading, texture, shadow or gradient. Do NOT make the turquoise narrower: the digits must stay as fat as in the first image. The 4 is open as in the first image, the 1 has no foot. Evenly lit, no text, no objects, no water, no glare, no frame, no grid lines.

SIZE: 1740x928 landscape

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -2
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/$N.png"; ls -la "$O/$N.png"
