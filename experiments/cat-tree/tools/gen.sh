# gen.sh <folder> <prompt> <input pictures...>: one picture, always the one of this very session
d=$1; p=$2; shift 2; a=(); for f in "$@"; do a+=(-i "$f"); done
codex exec -m gpt-6-luna --skip-git-repo-check -s workspace-write -C "$d" "${a[@]}" -- "$p Use your image_generation tool and make exactly ONE picture. You do not need to copy or save it anywhere afterwards." </dev/null > "$d/log" 2>&1
id=$(grep -io 'session id: *[0-9a-f-]*' "$d/log" | head -1 | awk '{print $NF}'); [ -n "$id" ] && cp "$(ls -t ~/.codex/generated_images/$id/*.png | head -1)" "$d/out.png" && echo "$d ok"
