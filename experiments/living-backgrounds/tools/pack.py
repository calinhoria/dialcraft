"""assets/*.loop + their still pictures -> core/loops/presets of Dialcraft (docs/LOOPS.md: the still picture is the end of the file)."""
import io, json, struct, sys; sys.path.insert(0, 'tools')
from PIL import Image
from face import SNOW, RAIN
import scenes, numpy as np
LABEL = {'lamp': 'Lava lamp', 'fire': 'Fireplace', 'blob': 'Blob', 'snow': 'Snowfall', 'rain': 'Rain'}
def pic(i, w=480):
    i = i.convert('RGB'); k = max(w / i.width, w * 514 / 432 / i.height); h = round(w * 514 / 432); i = i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS); x = (i.width - w) // 2; b = io.BytesIO(); i.crop((x, i.height - h, x + w, i.height)).save(b, 'JPEG', quality=93, subsampling=0); return b.getvalue()
for n in sys.argv[1:] or LABEL:
    if n in ('snow', 'rain'): s = dict(SNOW if n == 'snow' else RAIN); rest = b''; p = pic(Image.open(f'art/{n}.png'))
    else:
        b = open(f'assets/{n}.loop', 'rb').read(); l = struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:8 + l]); rest = b[8 + l:]
        p = pic(Image.fromarray(scenes.Blob().frame(0, 0).astype('uint8')) if n == 'blob' else Image.open(f'assets/{n}.png'))
    s.update(label=LABEL[n], still=len(p)); j = json.dumps(s, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(f'../../core/loops/presets/{n}.loop', 'wb').write(b'LOOP' + struct.pack('<I', len(j)) + j + rest + p); print(n, 8 + len(j) + len(rest), '+ picture', len(p))
