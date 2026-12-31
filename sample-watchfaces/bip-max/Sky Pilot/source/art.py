#!/usr/bin/env python3
"""Sky Pilot (Bip Max): turns the GPT Image dials (art/plate-c.png dark, art/plate-light.png inverted) into background pictures, prints the scales,
draws hands, needles, digits and icons, and writes recipe.json (+ recipe-*.json, which only render previews of the other looks)."""
import base64, io, json, math, os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from geometry import *
from parts import PARTS, Z, SHEET
H = os.path.dirname(os.path.abspath(__file__)); FONTS = next(q for q in (H + '/' + '../' * n + 'assets/fonts/' for n in range(2, 6)) if os.path.isdir(q)); K = 8
DARK = dict(sfx='', plate='plate-dark.png', parts='parts-dark.png', frame=(236, 236, 232), lume=(206, 209, 203), print=(226, 226, 222), soft=(150, 152, 152), digit=(240, 240, 236), base=(16, 16, 17), needle=(238, 238, 234), warm=(240, 176, 40), red=(222, 32, 44), brand=(236, 172, 44))
LIGHT = dict(sfx='__t1', plate='plate-light.png', parts='parts-light.png', frame=(22, 23, 25), lume=(62, 64, 66), print=(26, 27, 29), soft=(84, 86, 88), digit=(18, 19, 20), base=(34, 35, 37), needle=(20, 21, 22), warm=(214, 120, 10), red=(196, 20, 32), brand=(150, 88, 0))
LUME = (126, 240, 196)                                                 # night: one flat colour on everything luminous, the same everywhere
images, themed = [], []
def put(name, im):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def pair(name, make):                                                  # the picture and its twin in the inverted style
    for c in (DARK, LIGHT): put(f'sky/{name}{c["sfx"]}.png', make(c))
    themed.append(f'sky/{name}.png'); return f'sky/{name}.png'
font = lambda f, px: ImageFont.truetype(FONTS + f, px)
# ---------------------------------------------------------------- dial
def sdf(inset, rad):
    yy, xx = np.mgrid[0:SH, 0:SW] + .5; qx, qy = abs(xx - SW / 2) - (SW / 2 - inset - rad), abs(yy - SH / 2) - (SH / 2 - inset - rad)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad
def blur(a, r): k = np.exp(-.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2); k /= k.sum(); return np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, 'edge'), k, 'valid'), 0, np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, 'edge'), k, 'valid'), 1, a))
def same_cells(light):                                                 # the light dial keeps its own colours and shadows but gets the crisp honeycomb of the dark one, cell for cell
    raw = np.asarray(plate(DARK), float); dark = raw.mean(2); d = Image.new('L', (SW * 2, SH * 2)); w = ImageDraw.Draw(d); s = lambda *v: [2 * t for t in v]
    for h in range(1, 12): x, y, dx, dy = edge(h * 30, 13); n = 40; q = 16; w.polygon([(2 * px, 2 * py) for px, py in ((x + dx * 4 - dy * q, y + dy * 4 + dx * q), (x + dx * 4 + dy * q, y + dy * 4 - dx * q), (x - dx * 48 + dy * q, y - dy * 48 - dx * q), (x - dx * 48 - dy * q, y - dy * 48 + dx * q))], fill=255)
    w.rounded_rectangle(s(163, 19, 269, 95), 12, fill=255)
    for (x, y), r in ((LEFT, RL + 3), (SUB, RSUB + 3), (LOW, RLOW + 3)): w.ellipse(s(x - r, y - r, x + r, y + r), fill=255)
    (x, y), (a, b, q) = RIGHT, OCT; a += 3; b += 3; w.polygon([(2 * X, 2 * Y) for X, Y in ((x - a + q, y - b), (x + a - q, y - b), (x + a, y - b + q), (x + a, y + b - q), (x + a - q, y + b), (x - a + q, y + b), (x - a, y + b - q), (x - a, y - b + q))], fill=255)
    for x, y, ww, hh in (DATE, HEART): w.rounded_rectangle(s(x - ww / 2 - 3, y - hh / 2 - 3, x + ww / 2 + 3, y + hh / 2 + 3), 14, fill=255)
    for h in range(12):                                                # the raised ring segments
        n = [h * 30 + 4 + 22 * i / 24 for i in range(25)]; w.polygon([(2 * px, 2 * py) for px, py in [edge(t, 7)[:2] for t in n] + [edge(t, 29)[:2] for t in reversed(n)]], fill=255)
    keep = np.asarray(d.resize((SW, SH), Image.BOX), float) / 255
    words = np.zeros((SH, SW)); words[100:148, 125:307] = raw.max(2)[100:148, 125:307] > 95; words = np.asarray(Image.fromarray((words * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5)), float) / 255
    keep = np.clip(blur(np.maximum(keep, words), 1), 0, 1)[..., None]
    free = 1 - keep[..., 0]; grey = light.mean(2); low = (blur(grey * free, 4) / np.maximum(blur(free, 4), .02))[..., None]; cells = dark - blur(dark, 4)
    return light * keep + np.clip(low - 1.55 * cells[..., None], 0, 255) * (1 - keep)
def plate(c):                                                          # uniform scale + crop, never squeezed; pure black outer edge (no bezel)
    im = Image.open(f'{H}/art/{c["plate"]}').convert('RGB'); s = max(SW / im.width, SH / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - SW) // 2, (im.height - SH) // 2; a = np.asarray(im.crop((x, y, x + SW, y + SH)), float)
    if c is LIGHT: a = same_cells(a)
    if c is DARK: a = 255 * (a / 255) ** .93                           # the real screen swallows near-blacks: the texture is lifted a little
    return Image.fromarray(np.clip(a * np.clip((-sdf(0, RAD) - 5) / 6, 0, 1)[..., None], 0, 255).astype('uint8'))
def printed(c):                                                        # everything printed on the dial, 8x supersampled
    im = Image.new('RGBA', (SW * K, SH * K), c['print'] + (0,)); d = ImageDraw.Draw(im); P = c['print'] + (255,); G = c['soft'] + (255,)
    def tick(cx, cy, deg, r0, r1, w, col=P):
        a = math.radians(deg); s, k = math.sin(a), -math.cos(a); d.line([((cx + s * r0) * K, (cy + k * r0) * K), ((cx + s * r1) * K, (cy + k * r1) * K)], fill=col, width=round(w * K))
    def text(x, y, t, f, px, col=P, track=0, rot=0, wide=1, bold=0):
        ft = font(f, round(px * K)); ws = [ft.getlength(ch) + track * K for ch in t]; w = sum(ws) - track * K; pad = round(px * K)
        lay = Image.new('L', (round(w) + 2 * pad, 3 * pad)); ld = ImageDraw.Draw(lay); q = pad
        for ch, cw in zip(t, ws): ld.text((q, 1.5 * pad), ch, font=ft, fill=255, anchor='lm', stroke_width=round(bold * K)); q += cw
        bb = lay.getbbox(); lay = lay.crop(bb); lay = lay.resize((round(lay.width * wide), lay.height), Image.LANCZOS) if wide != 1 else lay
        if rot: lay = lay.rotate(-rot, Image.BICUBIC, expand=True)
        im.paste(Image.new('RGBA', lay.size, col), (round(x * K - lay.width / 2), round(y * K - lay.height / 2)), lay)
    for m in range(60):                                                # white minute marks on the raised ring segments
        if m % 5 == 0 or m in (1, 2, 29, 31, 58, 59): continue
        x, y, dx, dy = edge(m * 6, 12); d.line([(x * K, y * K), ((x - dx * 9) * K, (y - dy * 9) * K)], fill=P, width=round(1.8 * K))
    x, y = LEFT                                                        # steps: share of the daily goal, 0 to 100 over 270 degrees
    for i in range(41): tick(x, y, -135 + i * 6.75, RL - (14 if i % 10 == 0 else 13), RL - 9, 2.4 if i % 10 == 0 else 1.3)
    for a in (-90, 0, 90): tick(x, y, a, 8 if a else 11, RL - 9 if a else 22, 1.7)
    text(x, y - 30, '50', 'Exo2-SemiBold.ttf', 15.5, P, wide=1.2, bold=.3)
    for a, t in ((-135, '0'), (135, '100')): q = math.radians(a); text(x + math.sin(q) * (31 if t == '0' else 27), y - math.cos(q) * 30, t, 'Exo2-SemiBold.ttf', 12, wide=1.15, bold=.2)
    x, y = SUB; text(x - 9.5, y + 8, 'A', 'Exo2-SemiBold.ttf', 11.5, wide=1.15, bold=.2); text(x + 9.5, y + 8, 'P', 'Exo2-SemiBold.ttf', 11.5, wide=1.15, bold=.2)
    x, y = RIGHT                                                       # battery: E to F over 240 degrees
    for a in (-90, 90): tick(x, y, a, 23, 36, 2.6)
    tick(x, y, 0, 37, 47, 2.6); text(x, y - 27, '100' if False else '50', 'Exo2-SemiBold.ttf', 13.5, wide=1.2)
    for a, t, k in ((-135, 'E', c['red']), (135, 'F', c['print'])): q = math.radians(a); text(x + math.sin(q) * 36, y - math.cos(q) * 40, t, 'Exo2-SemiBold.ttf', 15, k + (255,), wide=1.2)
    text(x, y + 42, 'BATT', 'Exo2-SemiBold.ttf', 9.5, P, .4, wide=1.2)
    x, y = LOW; Q = (18, 18, 20, 255) if c is DARK else (240, 240, 236, 255)   # weekday: letters on the white band (on a dark band in the light dial)
    for a, t in zip(WEEK, ('SU', 'M', 'T', 'W', 'T', 'F', 'S')): q = math.radians(a); text(x + math.sin(q) * 56.6, y - math.cos(q) * 56.6, t, 'Exo2-SemiBold.ttf', 14, Q, rot=a, wide=1.12, bold=.32)
    for a in range(0, 121, 5): tick(x, y, a, 41 if a % 20 else 37, 45, 1.5 if a % 20 else 2)
    for a in (180, 270): tick(x, y, a, 17, 45, 1.7)
    for a in range(150, 361, 15): tick(x, y, a, 42, 45, 1.2) if a % 90 and not 195 <= a <= 255 else None
    text(x - 22, y + 21, 'DAY', 'Exo2-SemiBold.ttf', 11, P, .5, wide=1.15)
    x, y, w, h = HEART; q = heart_mask(17); im.paste(Image.new('RGBA', q.size, c['red'] + (255,)), (round((x - w / 2 + 8) * K), round(y * K - q.height / 2)), q)
    return im.resize((SW, SH), Image.BOX)
def heart_mask(w):
    n = w * K; m = Image.new('L', (n, round(n * .92))); d = ImageDraw.Draw(m); t = [i / 200 * 2 * math.pi for i in range(200)]
    px = [16 * math.sin(a) ** 3 for a in t]; py = [-(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) for a in t]; y0, y1 = min(py), max(py)
    d.polygon([((x + 16) / 32 * (n - 1), (y - y0) / (y1 - y0) * (m.height - 1)) for x, y in zip(px, py)], fill=255); return m
def dial(c): im = plate(c).convert('RGBA'); im.alpha_composite(printed(c)); return im.convert('RGB')
pair('dial', dial)
def luminous(c):                                                       # the fills of the markers and of the 12, flat colour, cut from the dial picture itself
    a = np.asarray(plate(DARK), float); v = np.clip((a.min(2) - 150) / 60, 0, 1); m = Image.new('L', (SW, SH)); d = ImageDraw.Draw(m); d.rectangle([168, 20, 266, 93], fill=255)   # only the markers and the 12
    for h in range(1, 12): x, y, dx, dy = edge(h * 30, 13); d.line([(x + dx * 3, y + dy * 3), (x - dx * 47, y - dy * 47)], fill=255, width=30)
    keep = np.asarray(m) > 0
    im = Image.new('RGBA', (SW, SH), LUME + (0,)); im.putalpha(Image.fromarray((v * keep * 255).astype('uint8'))); return im
pair('lume', luminous); put('sky/blank.png', Image.new('RGBA', (SW, SH)))
# ---------------------------------------------------------------- hands: an enamelled frame with a sunk luminous insert, lit from nowhere in particular (they turn)
def shape(size, pts): m = Image.new('L', (size[0] * K, size[1] * K)); ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in pts], fill=255); return m
def grow(m, px): return m.filter(ImageFilter.MaxFilter(2 * round(px * K) + 1)) if px > 0 else m.filter(ImageFilter.MinFilter(2 * round(-px * K) + 1))
def fill(im, m, col): im.paste(Image.new('RGBA', im.size, tuple(col) + (255,)), (0, 0), m)
sheets = {}
def part(c, name, lume=None, keep=False):                              # one part of the photographed sheet, cut along its exact outline (8x when keep, else screen size)
    if c['parts'] not in sheets: sheets[c['parts']] = Image.open(f'{H}/art/{c["parts"]}').convert('RGB')
    sh = sheets[c['parts']]; f = sh.width / SHEET[0] * Z, sh.height / SHEET[1] * Z; size, piv, (ox, oy), pieces = PARTS[name]
    im = sh.resize((size[0] * K, size[1] * K), Image.LANCZOS, box=(ox * f[0], oy * f[1], (ox + size[0]) * f[0], (oy + size[1]) * f[1])).convert('RGBA')
    m = Image.new('L', im.size); d = ImageDraw.Draw(m); hub = {'cap': 11.6, 'slim': 5.2, 'day': 5.2}.get(name)
    for _, pts in pieces or []: d.polygon([(x * K, y * K) for x, y in pts], fill=255)
    if hub: d.ellipse([(piv[0] - hub) * K, (piv[1] - hub) * K, (piv[0] + hub) * K, (piv[1] + hub) * K], fill=255)
    if lume: fill(im, shape(size, dict(pieces)['lume']), lume)         # the glow: one flat colour, the frame around it stays as it is
    im.putalpha(grow(m, -.25)); return im if keep else im.resize(size, Image.BOX)
def shadow(im, a=.55, blur=2.2):
    m = im.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: round(v * a)); o = Image.new('RGBA', im.size, (0, 0, 0, 0)); o.putalpha(m); return o
for h in ('hour', 'minute'):
    pair(h, lambda c: part(c, h)); pair(h + '_lume', lambda c: part(c, h, LUME)); pair(h + '_shadow', lambda c: shadow(part(c, h), .72 if c is DARK else .42))
pair('second', lambda c: part(c, 'second')); pair('second_shadow', lambda c: shadow(part(c, 'second'), .6 if c is DARK else .34, 1.4)); put('sky/cap.png', part(DARK, 'cap'))
# ---------------------------------------------------------------- small needles: one ready picture per position, each with a true (non-turning) shadow
def needle(c, name, box, deg, scale=1):
    p = part(c, name, keep=True); px, py = (v * K * scale for v in PARTS[name][1]); p = p.resize((round(p.width * scale), round(p.height * scale)), Image.LANCZOS) if scale != 1 else p
    m = Image.new('RGBA', (box * K, box * K)); q = box * K / 2; m.paste(p, (round(q - px), round(q - py))); m = m.rotate(-deg, Image.BICUBIC, center=(q, q)).resize((box, box), Image.BOX)
    o = ImageChops.offset(shadow(m, .75 if c is DARK else .4, 1.3), 1, 3); o.alpha_composite(m); return o
N = 41; steps = [pair(f'st{i:02}', lambda c: needle(c, 'slim', 94, -135 + 270 * i / (N - 1))) for i in range(N)]
batt = [pair(f'ba{i:02}', lambda c: needle(c, 'slim', 84, -120 + 240 * i / (N - 1), .84)) for i in range(N)]
week = [pair(f'wd{i + 1}', lambda c: needle(c, 'day', 94, (WEEK[1:] + WEEK[:1])[i])) for i in range(7)]   # the watch counts from Monday
ampm = [pair(n, lambda c: needle(c, 'slim', 44, a, .44)) for n, a in (('am', -48), ('pm', 48))]
# ---------------------------------------------------------------- digits, equal cells
def digits(name, f, px, cell, h, chars, col, pairs=True):
    ft = font(f, px * K); out = []
    def make(ch, rgb):
        im = Image.new('RGBA', (cell * K, h * K), tuple(rgb) + (0,)); m = Image.new('L', im.size); ImageDraw.Draw(m).text((cell * K / 2, h * K / 2 + ft.getbbox('0', anchor='ls')[1] / -2), ch, font=ft, fill=255, anchor='ms', stroke_width=round(.45 * K)); w = round(m.width * 1.16); m = m.resize((w, m.height), Image.LANCZOS).crop(((w - im.width) // 2, 0, (w - im.width) // 2 + im.width, m.height)); im.putalpha(m); return im.resize((cell, h), Image.BOX)
    for i, ch in enumerate(chars): out.append(pair(f'{name}{i}', lambda c: make(ch, c['digit'])) if pairs else put(f'sky/{name}{i}.png', make(ch, col)))
    return out
date = digits('d', 'Exo2-SemiBold.ttf', 36, 22, 30, '0123456789', None); hr = digits('h', 'Exo2-SemiBold.ttf', 28, 17, 24, '0123456789-', None); dash, hr = hr[10], hr[:10]
def shade(c):                                                          # the wheel lies under the dial: the frame throws a soft shadow on its upper and left edge, digits included
    im = Image.new('RGBA', (SW, SH)); a = np.zeros((SH, SW))
    for x, y, w, h in (DATE, HEART):
        x0, y0, x1, y1 = round(x - w / 2 + 2.5), round(y - h / 2 + 2.5), round(x + w / 2 - 2.5), round(y + h / 2 - 2.5); yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]
        a[y0:y1, x0:x1] = np.clip(np.maximum(.62 * np.exp(-yy / 4.2), .4 * np.exp(-xx / 3)), 0, 1)
    im.putalpha(Image.fromarray((a * 255 * (1 if c is DARK else .6)).astype('uint8'))); return im
pair('shade', shade)
# ---------------------------------------------------------------- always-on: thin dim outlines, no seconds
def aod_dial():
    im = Image.new('RGB', (SW * 4, SH * 4)); d = ImageDraw.Draw(im)
    for h in range(12):
        x, y, dx, dy = edge(h * 30, 15); n, w = (34, 6) if h % 3 == 0 else (24, 3)
        d.line([(x * 4, y * 4), ((x - dx * n) * 4, (y - dy * n) * 4)], fill=(112, 114, 112), width=w * 4)
    return im.resize((SW, SH), Image.BOX)
def aod_hand(h):
    size, _, _, pieces = PARTS[h]; g = dict(pieces); im = Image.new('RGBA', tuple(v * K for v in size)); b = shape(size, g['frame']); fill(im, shape(size, g['base']), (44, 45, 44)); fill(im, b, (168, 170, 166)); fill(im, grow(b, -2.2), (16, 17, 16)); return im.resize(size, Image.BOX)
put('sky/adial.png', aod_dial()); [put(f'sky/a{h}.png', aod_hand(h)) for h in ('hour', 'minute')]; adate = digits('ad', 'Exo2-SemiBold.ttf', 36, 22, 30, '0123456789', (112, 114, 112), False)
# ---------------------------------------------------------------- layers, bottom to top
L = []
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(dict(show='normal'), name=name, **p)))
def clock(name, sfx='', dx=0, dy=0, pre='', second=None, both=True, **p):
    q = dict(centerX=CX + dx, centerY=CY + dy)
    if both:
        for h in ('hour', 'minute'): q.update({h: f'sky/{pre}{h}{sfx}.png', h + 'PivotX': PARTS[h][1][0], h + 'PivotY': PARTS[h][1][1]})
    if second: q.update(second=second, secondPivotX=PARTS['second'][1][0], secondPivotY=PARTS['second'][1][1])
    lay('TIME_POINTER', name, p.pop('group', 'gClock'), **q, **p)
lay('IMG', 'Dial', src='sky/dial.png', x=0, y=0, w=SW, h=SH)
lay('IMG', 'Night lume', src='sky/blank.png', x=0, y=0, w=SW, h=SH, handle='nightlume')
at = lambda c, n: dict(x=round(c[0] - n / 2), y=round(c[1] - n / 2), w=n, h=n)
lay('IMG_LEVEL', 'Steps needle', 'gData', dataType='STEP', images=steps, **at(LEFT, 94)); lay('IMG_LEVEL', 'Battery needle', 'gData', dataType='BATTERY', images=batt, **at(RIGHT, 84)); lay('IMG', 'AM / PM needle', 'gData', src=ampm[0], **at(SUB, 44), handle='ampm')
p = at(LOW, 94); lay('IMG_WEEK', 'Weekday needle', 'gDate', images=week, x=p['x'], y=p['y'])
lay('IMG_DATE', 'Date', 'gDate', part='day', images=date, zero=1, space=0, x=DATE[0] - 22, y=DATE[1] - 15)
lay('TEXT_IMG', 'Heart rate', 'gData', dataType='HEART', images=hr, hSpace=0, alignH='CENTER_H', x=HEART[0] - 13, y=HEART[1] - 12, w=51, invalid=dash)
lay('IMG', 'Window shade', src='sky/shade.png', x=0, y=0, w=SW, h=SH)
clock('Hand shadows', '_shadow', 2, 5); clock('Hands, luminous', '_lume'); clock('Hands', handle='dayhands')
clock('Second hand shadow', dx=3, dy=7, second='sky/second_shadow.png', both=False); clock('Second hand', second='sky/second.png', both=False)
lay('IMG', 'Centre cap', 'gClock', src='sky/cap.png', x=CX - 15, y=CY - 15, w=30, h=30)
lay('TAP', 'Tap the dial: normal / inverted', action='theme', x=CX - 75, y=150, w=150, h=150)
lay('IMG', 'Dial AOD', 'gAod', src='sky/adial.png', x=0, y=0, w=SW, h=SH, show='aod')
lay('IMG_DATE', 'Date AOD', 'gAod', part='day', images=adate, zero=1, space=0, x=DATE[0] - 22, y=DATE[1] - 15, show='aod'); clock('Hands AOD', pre='a', show='aod', group='gAod')
groups = dict(gClock='Clock', gDate='Date', gData='Readings', gAod='Always-on')
def recipe(look):
    by = {i['name']: i for i in images}; t = lambda n: n.replace('.png', '__t1.png') if 'inverted' in look and n in themed else n
    lit = {'sky/blank.png': 'sky/lume.png', 'sky/hour.png': 'sky/hour_lume.png', 'sky/minute.png': 'sky/minute_lume.png'} if 'night' in look else {}
    im = [dict(i, url=by[t(lit.get(i['name'], i['name']))]['url']) for i in images] if look else images
    face = dict(images=im, layers=L, groups=groups, themed=themed, userImports="import { Time as GlowTime } from '@zos/sensor'\nimport * as glowSensors from '@zos/sensor'", userCode=open(H + '/glow.js').read())
    if look: face.update(userImports='', userCode='')
    r = dict(name='Sky Pilot', device='bip-max', language='en-US', description="A photorealistic pilot's watch dial: hour, minute and second hands, date, weekday, steps, battery and heart rate. At night the hands and markers glow for 5 seconds when the watch wakes. Tap the dial for the inverted (light) version.",
             steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': open(H + '/build.js').read().replace('__FACE__', json.dumps(face))}])
    r.update(dict(preview=f'preview-{look}.png') if look else dict(optimizePng='lossless', preview='preview.png', previewAod='preview-aod.png', save='project', out='out/sky-pilot')); return r
for look in ('', 'inverted', 'night', 'night-inverted'): json.dump(recipe(look), open(H + '/recipe' + ('-' + look if look else '') + '.json', 'w'))
print('pictures', len(images), 'KB', round(sum(len(i['url']) for i in images) * .75 / 1024))
