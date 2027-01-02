"""face.py <folder of the project> -> build/face/recipe.json: pictures, layers, movies, code"""
import sys, os, json, base64, struct; import numpy as np; from PIL import Image; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE); B = HERE + '/build/face'; G = json.load(open(B + '/geo.json')); J = {n: json.load(open(f'build/movie-{n}.json')) for n in ('walk', 'peek', 'sleep')}; images = []; L = []
# the sleeping cat as the movie begins: the same pixels, without the shadow
F = np.load('build/cut-sleep.npy', mmap_mode='r')[0].astype('float32'); x, y, w, h = J['sleep']['box']; q = F[y:y + h, x:x + w]; c = np.dstack([(q[..., :3] / np.maximum(q[..., 3:], .01)).clip(0, 1), q[..., 3] > .5]); Image.fromarray(np.rint(c * 255).astype('uint8')).save(B + '/cat.png', optimize=True)
def pic(n): f = f'{B}/{n}.png'; im = Image.open(f); images.append(dict(name=n + '.png', width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(open(f, 'rb').read()).decode())); return n + '.png'
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
A = np.load('build/cut-sleep.npy', mmap_mode='r')[0][..., 3] > .5; Y, X = np.nonzero(A); ox = round(214 - (X.min() + X.max()) / 2); oy = 500 - Y.max() - 1; cat = [int(ox + x), int(oy + y)]
P = J['peek']['box']; mid, ledge = 330 * 154 / 640 - P[0], 312 * 87 / 360 - P[1]; holes = {}
for d, o in G['holes'].items(): holes[d] = dict(cat=[round(o['x'] + o['w'] / 2 - mid), round(o['top'] + 7 - ledge) if d == '0' else o['y'] - 2], rim=[o['x'] - o['m'], o['y'] - o['m']])
data = dict(movie='cats.bin', x=G['x'], y=G['y'], holes=holes, walk=[J['walk']['box'][0], 502 - 224 + J['walk']['box'][1]], cat=cat); at = 0; M = {}; blob = b''
for n, j in J.items(): b = open(f'build/movie-{n}.bin', 'rb').read(); M[n] = dict(box=j['box'], frames=j['frames'], at=len(blob), size=len(b), colours=j['colours']); blob += b
s = json.dumps(dict(v=1, fps=12, movies=M), separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); loop = b'LOOP' + struct.pack('<I', len(s)) + s + blob
digits, aod = [pic(f'digit_{i}') for i in range(10)], [pic(f'aod_{i}') for i in range(10)]; [pic(n) for n in ['cat'] + ['rim_' + d for d in holes]]; W2 = G['x'][1] - G['x'][0] - G['w']
lay('LOOP', 'Movies (played by the code)', 'gCats', loop='cats.loop', src='', x=0, y=0, w=432, h=514, show='aod')
lay('IMG', 'Room', None, handle='room', src=pic('back'), x=0, y=0, w=432, h=514, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 1)):
    lay('IMG_TIME', n, 'gDigits', part=part, images=digits, zero=1, space=W2, x=G['x'][0], y=G['y'][j], show='normal'); lay('IMG_TIME', n + ' AOD', 'gAod', part=part, images=aod, zero=1, space=W2, x=G['x'][0], y=G['y'][j], show='aod')
b = G['sleeper']; lay('IMG', 'Sleeping cat', 'gCats', handle='sleeper', src=pic('sleeper'), x=b[0], y=b[1], w=b[2] - b[0], h=b[3] - b[1], show='normal')
lay('IMG', 'Sleeping cat (preview only)', 'gCats', handle='inPreview', src='cat.png', x=cat[0], y=cat[1], w=w, h=h, previewOnly=True, show='normal')
imports = open('../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open('lib/cats.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Digits', gCats='Cats', gAod='Digits AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
build = '''const FACE = __FACE__; registerLoop('cats.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
base = dict(name='Cat Digits', device='bip-max', language='en-US', description='Plush digits with three cats: one walks by or one sleeps in front of them, and one peeks out of the holes.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build.replace('__FACE__', json.dumps(face))}])
json.dump(dict(base, preview=B + '/still-app.png', previewAod=out + '/preview-aod.png', save=out, out=B + '/zeus', build=True), open(B + '/recipe.json', 'w')); run = dict(base, preview=B + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(B + '/recipe-run.json', 'w'))
print(len(images), 'pictures', sum(len(i['url']) for i in images) * 3 // 4096, 'KB; movies', len(loop) // 1024, 'KB', data)
