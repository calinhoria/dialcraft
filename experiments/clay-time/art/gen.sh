#!/usr/bin/env bash
# gen.sh digits|critters: GPT Image over scene.png -> art/<name>.png
O="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d); cp "$O/scene.png" "$W/scene.png"
case $1 in
digits) P="Edit the attached picture scene.png. Keep the red 1, the yellow 0 and the blue 0 exactly as they are: same place, same size, same clay, same thumb prints, same light, same soft contact shadows. Change only these things: 1. The green digit becomes a clean, complete, perfectly readable fat number 9 in the same green hand-modelled plasticine, as tall as the blue 0 beside it and standing on the same bottom line: a round closed bowl with a hole above and one thick tail that curves down to the left and ends round, with fingerprints and thumb dents like the others. 2. Remove the lump of green clay, the folds and the small green ball completely. 3. Remove the white letters FRI 01. Below the lower two digits there is only the empty smooth lilac-pink backdrop. Same canvas and aspect, no text, no frame, no glare."; S="1150x1368 portrait";;
critters) P="A sprite sheet for a stop-motion animation in exactly the hand-modelled plasticine look and light (soft, from the upper left) of the attached picture scene.png. Strict grid of 4 columns and 2 rows, every sprite alone in the middle of its own equal cell, complete, about 70 percent of the cell, never touching the cell edge. All seen exactly from above, as if they crawl on a wall, all heading straight UP. The background is one flat pure green #00FF00 everywhere, no shadows on it, no lines, no text. Row 1: the same cute chubby clay ladybird four times, 4 steps of one walk cycle with clearly different positions of its six short fat legs: cream white wing covers with five big turquoise dots and a middle line, dark violet head with two big white eyes and short feelers. Row 2, cell 1: the round head of a caterpillar from above in bright orange clay, with two big white eyes with black pupils at the upper edge and two short feelers. Row 2, cell 2: one round ball of bright orange clay with a fingerprint. Row 2, cell 3: one round ball of cream white clay with a fingerprint. Row 2, cell 4: one round ball of turquoise clay with a fingerprint."; S="1536x768 landscape";;
esac
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$W" -i "$W/scene.png" -- "Use your image_generation tool with the attached image as input.

PROMPT: $P

SIZE: $S

You MUST call the image_generation tool; do not draw it with a script. Save the PNG as out.png in the current working directory. Reply with only the file name." </dev/null 2>&1 | tee "$W/log" | tail -2
id=$(grep -m1 'session id:' "$W/log" | awk '{print $3}'); f="$W/out.png"; [ -f "$f" ] || f=$(ls -t ~/.codex/generated_images/"$id"/*.png | head -1); cp "$f" "$O/$1.png"; ls -la "$O/$1.png"
