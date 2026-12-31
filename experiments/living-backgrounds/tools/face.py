"""Puts the test face together: pictures, loop files and code for every watch."""
import json, os, shutil, struct
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; F = R + '../../assets/fonts/SpaceGrotesk-Medium.ttf'
WATCHES = {'bip-max': (432, 514, 'w432', [11206915]), 'bip-6': (390, 450, 'w390', [9765120, 9765121, 10158337])}
SNOW = dict(v=1, name='snow', fps=20, drops=[dict(n=26, size=[1, 1.9], vx=[-6, 6], vy=[22, 60], sway=5, wind=34, colours=[0x7f93b8, 0xa9bbd8]), dict(n=16, size=[2, 4.4], vx=[-8, 8], vy=[60, 120], sway=10, wind=60, colours=[0xc9d6ea, 0xe6eefa, 0xffffff])])
RAIN = dict(v=1, name='rain', fps=24, drops=[dict(n=26, size=[1, 1.9], long=16, vx=[-4, 4], vy=[520, 700], wind=40, ground=[380, 440], splash=0x5f8a8c, colours=[0x3d5f63, 0x557b7e]), dict(n=14, size=[1.5, 2.4], long=17, vx=[-4, 4], vy=[760, 980], wind=50, ground=[440, 506], splash=0x9cc4c2, colours=[0x7fa5a6, 0xa9cbca])])
def plain(s): j = json.dumps(s, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); return b'LOOP' + struct.pack('<I', len(j)) + j
def build():
    shutil.rmtree(R + 'face/assets', ignore_errors=True)
    targets = {}
    for t, (W, H, sr, src) in WATCHES.items():
        a = f'{R}face/assets/{t}/'; os.makedirs(a + 'images'); os.makedirs(a + 'loops')
        for n in ('waves', 'hearth', 'lamp'): Image.open(R + f'assets/{n}.png').convert('RGB').resize((W, H), Image.LANCZOS).save(a + f'images/{n}.png')
        for n in ('waves', 'hearth', 'lamp', 'blob'): shutil.copy(R + f'assets/{n}.loop', a + f'loops/{n}.bin')
        for s in (SNOW, RAIN): open(a + f"loops/{s['name']}.bin", 'wb').write(plain(s))
        for n in ('snow', 'rain'):
            i = Image.open(R + f'art/{n}.png').convert('RGB'); k = max(W / i.width, H / i.height); i = i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS); x = (i.width - W) // 2; i.crop((x, i.height - H, x + W, i.height)).save(a + f'images/{n}.png')
        f = ImageFont.truetype(F, round(W * .3)); cw = max(int(f.getlength(str(d))) for d in range(10)) + 1; ch = round(W * .235)
        def glyph(c, w): i = Image.new('RGBA', (w, ch), (255, 255, 255, 0)); ImageDraw.Draw(i).text((w / 2, ch / 2), c, font=f, fill='white', anchor='mm'); return i
        asc = f.getbbox('0', anchor='mm')
        for d in range(10): g = Image.new('RGBA', (cw, ch), (255, 255, 255, 0)); ImageDraw.Draw(g).text((cw / 2, ch / 2 - (asc[1] + asc[3]) / 2), str(d), font=f, fill='white', anchor='mm'); g.save(a + f'images/d{d}.png')
        kw = round(W * .075); r = W * .017; c = Image.new('RGBA', (kw * 4, ch * 4), (255, 255, 255, 0)); g = ImageDraw.Draw(c)
        for y in (.32, .68): g.ellipse((kw * 2 - r * 4, ch * 4 * y - r * 4, kw * 2 + r * 4, ch * 4 * y + r * 4), fill='white')
        c.resize((kw, ch), Image.LANCZOS).save(a + 'images/colon.png')
        Image.open(a + 'images/hearth.png').resize((W * 2 // 3, H * 2 // 3)).save(a + 'images/preview.png')
        os.makedirs(f'{R}face/watchface/{t}', exist_ok=True)
        code = open(R + 'lib/face.js').read().replace('/*SIZE*/', f'const W = {W}, H = {H}, CW = {cw}, CH = {ch}, KW = {kw}'); open(f'{R}face/watchface/{t}/index.js', 'w').write(code); shutil.copy(R + 'lib/loop.js', f'{R}face/watchface/{t}/loop.js')
        targets[t] = {'module': {'watchface': {'path': f'watchface/{t}/index', 'main': 1, 'editable': 0, 'lockscreen': 1}}, 'platforms': [{'st': 's', 'sr': sr, 'deviceSource': d} for d in src], 'designWidth': W}
    app = {'configVersion': 'v3', 'app': {'appId': 1133764, 'appName': 'Living Backgrounds', 'appType': 'watchface', 'version': {'code': 6, 'name': '0.6.0'}, 'icon': 'images/preview.png', 'cover': ['images/preview.png'], 'vender': 'dialcraft', 'description': 'Test: loops that vary by chance'}, 'permissions': [], 'runtime': {'apiVersion': {'compatible': '4.0', 'target': '4.0', 'minVersion': '4.0'}, 'type': 0}, 'targets': targets, 'i18n': {'en-US': {'appName': 'Living Backgrounds', 'icon': 'images/preview.png'}}, 'defaultLanguage': 'en-US'}
    json.dump(app, open(R + 'face/app.json', 'w'), indent=1); json.dump({'name': 'living-backgrounds', 'version': '0.1.0', 'type': 'module'}, open(R + 'face/package.json', 'w'))
    shutil.copy(R + '../../sample-watchfaces/hour-glass/out/hour-glass/app.js', R + 'face/app.js')

if __name__ == "__main__": build()
