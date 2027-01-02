#!/usr/bin/env bash
# all.sh: the four scenes at once, then build/all.gif and build/look.png
cd "$(dirname "$0")/.."; for n in peek climb nap walk; do (uv run -q --with numpy --with pillow --with scipy --with opencv-python-headless python tools/scene.py $n > build/$n.log 2>&1; echo "$n exit $?"; tail -4 build/$n.log) & done; wait
uv run -q --with pillow python -c "
from PIL import Image
L=[Image.open(f'build/{n}.png') for n in ('peek','nap','climb','walk')]; L=[i.resize((1400,round(i.height*1400/i.width)),1) for i in L]; o=Image.new('RGB',(1400,sum(i.height for i in L))); y=0
for i in L: o.paste(i,(0,y)); y+=i.height
o.save('build/look.png')"
ffmpeg -v error -y -i build/peek.gif -i build/climb.gif -i build/nap.gif -i build/walk.gif -filter_complex "[0]fps=16[a];[1]fps=16[b];[2]fps=16[c];[3]fps=16[d];[a][b][c][d]xstack=inputs=4:layout=0_0|w0+8_0|0_h0+8|w0+8_h0+8:fill=0x333333,split[x][y];[x]palettegen=255[p];[y][p]paletteuse=dither=none:diff_mode=rectangle" build/all.gif; ls -la build/*.gif
