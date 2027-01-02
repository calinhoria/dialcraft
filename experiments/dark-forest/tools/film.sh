#!/usr/bin/env bash
# film of the exported face on the pretend watch -> build/dark-watch.gif, stills build/film.png, always-on build/aod.png
set -e; cd "$(dirname "$0")/.."; node tools/watch.mjs build/zeus build/film.rgb; V="-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514"
ffmpeg $V -r 16 -i build/film.rgb -vf "split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" build/dark-watch.gif &
ffmpeg $V -i build/film.rgb.aod -frames:v 1 build/aod.png; uv run -q --with numpy --with pillow python tools/pick.py; wait; rm build/film.rgb build/film.rgb.aod; ls -la build/dark-watch.gif
