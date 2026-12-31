#!/bin/bash
# gen.sh <prompt.txt> <out.png> [reference.png [material.png ...]]: one GPT Image picture through the codex CLI (ChatGPT sign-in). CODEX_MODEL picks the chat model that calls the image tool.
set -e
P=$(cat "$1"); OUT=$2; REF=$3; W=$(mktemp -d); IMG=()
[ -n "$REF" ] && cp "$REF" "$W/reference.png" && IMG=(-i "$W/reference.png")
n=0; for r in "${@:4}"; do n=$((n+1)); cp "$r" "$W/material$n.png"; IMG+=(-i "$W/material$n.png"); done   # further pictures: material references
codex exec -m "${CODEX_MODEL:-gpt-6-luna}" --skip-git-repo-check -s workspace-write -C "$W" "${IMG[@]}" -- "Use your image_generation tool to create an image.

PROMPT: $P
SIZE: exactly the same width and height as the attached reference.png

Requirements:
- You MUST call the image_generation tool. Do NOT write a script or fabricate a PNG any other way.
- Save the resulting PNG as out.png in your current working directory (relative path).
- Reply with only the file name." </dev/null >"$W/log" 2>&1 || { tail -5 "$W/log"; exit 1; }
[ -f "$W/out.png" ] || { echo "no picture"; tail -15 "$W/log"; exit 1; }
cp "$W/out.png" "$OUT"; echo "$OUT"
