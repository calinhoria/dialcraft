#!/usr/bin/env bash
# the ink clouds, drawn by GPT Image -> art/ink.png
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d)
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -- "Use your image_generation tool to make one image.

PROMPT: Macro photograph of coloured ink billowing in a tank of clear water, filling the whole frame edge to edge, portrait. Large, full, rounded cauliflower clouds and a few long curling ribbons in exactly three colours: cobalt blue, vermilion red and saffron yellow, curling into each other on a very dark indigo ground that shows in some gaps. Big simple shapes with soft volume and clear light and shadow, rich saturated colour everywhere, the three colours spread evenly over the picture so that every quarter has at least two of them. No text, no digits, no objects, no border, no white areas, no bubbles.

SIZE: 1024x1344 portrait

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -3
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/ink.png"; ls -la "$O/ink.png"
