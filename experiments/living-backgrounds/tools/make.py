"""Scenes -> assets/*.loop. A loop file: 'LOOP', length of the settings, the settings (JSON, padded to 4), then the pictures.
n: pictures of every branch; at / offs: where they are, in bytes from the end of the settings; the first piece paints the hub from black.
A picture is what docs/FORMAT.md of Rect Player says: a word with the number of rectangles, then two words each.
The dice, read by lib/loop.js: next (weights), speed, mirror, palettes + recolour, sparks."""
import sys, os, json, subprocess, struct, base64, numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from scenes import *; from movies import MOVIES; SCENES = {**SCENES, **MOVIES}
AHEAD = 10; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BIN = HERE + '/build/'  # the encoder of Dialcraft, for this machine
os.makedirs(BIN, exist_ok=True); subprocess.run(['cc', '-O3', HERE + '/../../core/loops/encoder/rects.c', '-o', BIN + 'rects'], check=True, stderr=subprocess.DEVNULL)
def watch(c): return np.rint(np.clip(c, 0, 255) / 17).astype(int) * 17  # a canvas of the watch has 16 steps of every colour
def palette(pics, under, most):
    """Like watchPalette of loops-ui.js."""
    q = []
    for p in pics: p = p[::1, ::2].reshape(-1, 3).astype(int); q.append(p if under is None else p[np.abs(p - under[::1, ::2].reshape(-1, 3)).max(1) >= 8])
    u, n = np.unique(watch(np.concatenate(q)), axis=0, return_counts=True); u = u.astype(float); n = n ** .5; d = np.full(len(u), 1e6); out = []
    while len(out) < most:
        i = int((n * d).argmax())
        if d[i] <= 0: break
        out.append(u[i]); e = u - u[i]; l = e @ [.3, .59, .11]; d = np.minimum(d, 2 * l * l + (e[:, 0] - l) ** 2 + (e[:, 2] - l) ** 2)
    return np.array(out, 'uint8')
def middle(pics): v = np.stack(pics); m = np.median(v, 0).astype('uint8'); return m, float(((np.abs(v.astype(int) - m).max(-1) < 14).sum(0) * 2 <= len(v)).mean())
DICE = {
    'lava': dict(speed=[.75, 1.1], mirror=.5, recolour=.35),
    'hearth': dict(speed=[.9, 1.15], mirror=0, recolour=0, sparks=dict(n=8, x=[150, 275], y=[330, 410], size=[1, 2.4], vx=[-14, 14], vy=[-140, -60], sway=9, life=[1, 2.4]), glow=[0xffd257, 0xe8520f]),
    'lamp': dict(speed=[.8, 1.1], mirror=0, recolour=0),
    'fire': dict(speed=[.9, 1.15], mirror=0, recolour=0, sparks=dict(n=8, x=[150, 275], y=[330, 410], size=[1, 2.4], vx=[-14, 14], vy=[-140, -60], sway=9, life=[1, 2.4]), glow=[0xffd257, 0xe8520f]),
    'waves': dict(speed=[.85, 1.1], mirror=0, recolour=0),
    'blob': dict(speed=[.8, 1.2], mirror=.5, recolour=.4),
}
import movies; SMALL = movies.small
def rects(p, calls, start, pal, ming, look='10', under=None, last=None):
    """last: number of the picture that closes the round; it may cost more, what it leaves undone would stay in the next one."""
    e = dict(os.environ, **(dict(CLEAR='1', UNDER=under) if under else {}), **(dict(LESS=f'{last}:{-round(calls * .6)}') if last else {}), **(dict(DIF='3:1', EC='.7') if os.environ.get('SMOOTH') == 'blend' else {}), IMG=start, PAL=pal, K=str(look), MING=str(ming), SNAP='1', CUT='0')
    subprocess.run([BIN + 'rects', p + '.rgb', str(calls), p + '.bin', p + '.out'], env=e, check=True)
    b = open(p + '.bin', 'rb').read(); q = 0; f = []
    while q < len(b): k = struct.unpack_from('<H', b, q)[0]; f.append(b[q:q + 2 + k * 4]); q += 2 + k * 4
    return f
def make(name):
    if name in MOVIES: return movie(name)
    c = SCENES[name](); b = 'build/' + name; n = c.frames
    pics = [[np.clip(c.frame(i / n if i <= n else i / n - 1, k if i <= n else 0), 0, 255).astype('uint8') for i in range(1, n + AHEAD + 1)] for k in range(c.branches)]
    hub = np.clip(c.frame(0, 0), 0, 255).astype('uint8')
    pal = palette([hub] + [p for v in pics for p in v[::6]], None, 256).astype(float); open(b + '.pal', 'wb').write(pal.astype('uint8').tobytes())
    open(b + '-hub.rgb', 'wb').write(hub.tobytes() * 2); base = watch(np.median(hub.reshape(-1, 3), 0)).astype('uint8'); open(b + '.black', 'wb').write(base.tobytes() * (W * H))
    h = rects(b + '-hub', 1100, b + '.black', b + '.pal', 300); shown = open(b + '-hub.out', 'rb').read()[:W * H * 3]; open(b + '.hub', 'wb').write(shown)
    pieces, offs = [h[0]], [0]
    def one(k): open(f'{b}-{k}.rgb', 'wb').write(b''.join(p.tobytes() for p in pics[k])); return rects(f'{b}-{k}', c.calls, b + '.hub', b + '.pal', 2500 if c.ahead > 4 else 900, c.ahead)[:n]
    with ThreadPoolExecutor(2) as ex: br = list(ex.map(one, range(c.branches)))
    for v in br: pieces += v
    at = 0; offs = []
    for p in pieces: offs.append(at); at += len(p)
    offs.append(at)
    col = [[int(r) << 16 | int(g) << 8 | int(bb) for r, g, bb in watch(q)] for q in c.palettes(pal)]
    dark = [i for i, q in enumerate(watch(pal)) if q.sum() <= 17]; col = [[0 if i in dark else v for i, v in enumerate(q)] for q in col]; base = base * (base.sum() > 17)  # nearly black is black: the screen is off there
    set_ = dict(v=1, name=name, fps=c.fps, n=[n] * c.branches, next=[1] * c.branches, base=int(base[0]) << 16 | int(base[1]) << 8 | int(base[2]), colours=len(col), **DICE[name])
    j = json.dumps(set_, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    tab = b''.join(struct.pack('<256I', *(q + [0] * (256 - len(q)))) for q in col) + struct.pack(f'<{len(offs)}I', *offs)
    f = b'LOOP' + struct.pack('<I', len(j)) + j + tab + b''.join(pieces); os.makedirs('assets', exist_ok=True); open(f'assets/{name}.loop', 'wb').write(f)
    np.save(b + '-want.npy', np.array([v[:n] for v in pics])); r = [(len(p) - 2) // 4 for v in br for p in v]
    print(name, len(f) // 1024, 'KB, pictures', n * c.branches, 'rectangles', round(np.mean(r)), 'most', max(r), 'hub', (len(h[0]) - 2) // 4)
def movie(name):
    """Like make, but the hub is a picture file (start.png, 128 colours) and the branches go on from it: what stands still keeps every detail."""
    from PIL import Image
    c = SCENES[name](); b = 'build/' + name; ns = getattr(c, 'lengths', None) or [c.frames] * c.branches; w = getattr(c, 'WEIGHTS', [1] * c.branches)
    def branch(k): n = ns[k]; return [np.clip(c.frame(i / n if i <= n else i / n - 1, k if i <= n else 0), 0, 255).astype('uint8') for i in range(1, n + c.ahead + 1)]
    with ThreadPoolExecutor(4) as ex: pics = list(ex.map(branch, range(c.branches)))
    hub = np.clip(c.frame(0, 0), 0, 255).astype('uint8')
    flat = [p for v, n in zip(pics, ns) for p in v[:n]]; plate, restless = middle(flat[::max(1, len(flat) // 41)]); alone = restless < .15; under = plate if alone else hub
    def steady(p): p, u = p.astype(float), under.astype(float); d = p - u; w = np.clip((np.abs(d).max(-1, keepdims=True) - 5) / 9, 0, 1); return (u + d * w).astype('uint8')
    pics = [[steady(p) for p in v] for v in pics]; pal = palette([hub] + [p for v in pics for p in v[::8]], under, 255)
    open(b + '.pal', 'wb').write(pal.tobytes()); open(b + '.under', 'wb').write(under.tobytes()); open(b + '.start', 'wb').write(hub.tobytes()); first = struct.pack('<H', 0)
    if alone: open(b + '-hub.rgb', 'wb').write(steady(hub).tobytes()); first = rects(b + '-hub', 1100, b + '.under', b + '.pal', 300, 1, b + '.under')[0]; open(b + '.start', 'wb').write(open(b + '-hub.out', 'rb').read()[:W * H * 3])
    def one(k): open(f'{b}-{k}.rgb', 'wb').write(b''.join(p.tobytes() for p in pics[k])); return rects(f'{b}-{k}', c.calls, b + '.start', b + '.pal', 1500, c.ahead, b + '.under', ns[k] - 1)[:ns[k]]
    with ThreadPoolExecutor(3) as ex: br = list(ex.map(one, range(c.branches)))
    import movies; movies.small = lambda p: np.clip(p, 0, 1) * 255
    big = [np.clip(c.frame((i + .5) / 5, k), 0, 255).astype('uint8') for k in range(c.branches) for i in range(5)] if alone else [np.clip(c.frame(0, 0), 0, 255).astype('uint8')]
    Image.fromarray(middle(big)[0] if alone else big[0]).save(f'assets/{name}.png'); movies.small = SMALL  # what lies under the canvas, in all its detail
    pieces = [first] + [p for v in br for p in v]; offs = [0]
    for p in pieces: offs.append(offs[-1] + len(p))
    col = [int(r) << 16 | int(g) << 8 | int(bb) for r, g, bb in pal]
    set_ = dict(v=1, name=name, fps=c.fps, n=ns, next=w, start=1, clear=1, base=0, colours=1, **DICE[name]); j = json.dumps(set_, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(f'assets/{name}.loop', 'wb').write(b'LOOP' + struct.pack('<I', len(j)) + j + struct.pack('<256I', *(col + [0] * (256 - len(col)))) + struct.pack(f'<{len(offs)}I', *offs) + b''.join(pieces))
    np.save(b + '-want.npy', np.array([p for v, n in zip(pics, ns) for p in v[:n]])); r = [(len(p) - 2) // 4 for v in br for p in v]
    print(name, 'restless', round(restless, 3), os.path.getsize(f'assets/{name}.loop') // 1024, 'KB + picture', os.path.getsize(f'assets/{name}.png') // 1024, 'KB, pictures', sum(ns), 'rectangles', round(np.mean(r)), 'most', max(r), 'error', round(float(np.mean([((np.frombuffer(open(f'{b}-{k}.out', 'rb').read(), 'uint8')[:ns[k] * W * H * 3].astype(float) - np.concatenate([p.ravel() for p in pics[k][:ns[k]]])) ** 2).mean() for k in range(c.branches)])), 1))
if __name__ == '__main__':
    for x in sys.argv[1:] or SCENES: make(x)
