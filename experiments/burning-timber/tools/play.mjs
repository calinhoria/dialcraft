// The real decoder on a canvas of 16 steps a colour, over the digit pictures: play.mjs file.loop out.rgba pictures "09:00" "60=09:09" ... ; then ffmpeg makes the GIF
import fs from 'fs'; import { execFileSync } from 'child_process'
import { createDigits } from '../lib/digits.js'; import { createDrops, headOf, textOf } from '../build/loop-decoder.mjs'
const [, , loop, out, count, first, ...later] = process.argv, W = 432, H = 514, PLACES = [{ x: 36, y: 12 }, { x: 216, y: 12 }, { x: 36, y: 226 }, { x: 216, y: 226 }]
if (first === ':') PLACES.splice(0, 4, { x: 176, y: 150 })
const b = fs.readFileSync(loop), file = { read(buf, at, n) { new Uint8Array(buf).set(b.subarray(at, at + n)); return buf } }, len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
let seed = 7; const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff)
const layer = () => { const px = new Int32Array(W * H).fill(-1); return { px,
  clear(r) { for (let y = r.y; y < r.y + r.h; y++) px.fill(-1, y * W + r.x, y * W + r.x + r.w) },
  drawRect(r) { if (r.x1 < 0 || r.y1 < 0 || r.x2 >= W || r.y2 >= H) throw new Error('outside'); for (let y = r.y1; y <= r.y2; y++) px.fill(r.color, y * W + r.x1, y * W + r.x2 + 1) },
  drawCircle(o) { for (let y = -o.radius; y <= o.radius; y++) for (let x = -o.radius; x <= o.radius; x++) if (x * x + y * y <= o.radius ** 2 + 1) { const i = (o.center_y + y) * W + o.center_x + x; if (i >= 0 && i < W * H) px[i] = o.color } } } }
const plates = {}, plate = (d) => plates[d] ||= execFileSync('ffmpeg', ['-v', 'error', '-i', `build/plate-${d === ':' ? 'colon' : d}.png`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { maxBuffer: 1e8 })
const fire = layer(), top = layer(), dg = createDigits(file, set, 8 + len, fire, PLACES, rnd), k = set.sparks
const glow = (t) => { const p = set.glow, f = (s) => { const u = (p[0] >> s) & 255; return Math.round(u + (((p[1] >> s) & 255) - u) * t) << s }; return f(16) | f(8) | f(0) }
const drops = createDrops(top, [{ ...k, n: 4, x: [70, 362], y: [45, 75] }, { ...k, n: 4, x: [70, 362], y: [262, 285] }], { w: W, h: H }, rnd, glow)
const plan = { 0: first }; for (const l of later) { const [n, t] = l.split('='); plan[n] = t }
const fd = fs.openSync(out, 'w'); let most = 0, sum = 0, now = ''
for (let n = 0; n < +count; n++) {
  if (plan[n]) { now = plan[n].length > 1 ? plan[n].replace(':', '') : plan[n]; let w = 0; for (let i = 0; i < PLACES.length; i++) if (dg.show(i, now[i], w)) w += 3 }
  dg.step(); if (n > 25) drops.step(1 / set.fps); most = Math.max(most, dg.stat.rects); sum += dg.stat.rects
  const o = Buffer.alloc(W * H * 3)
  PLACES.forEach((p, i) => { const s = plate(now[i]); for (let y = 0; y < 214; y++) s.copy(o, ((p.y + y) * W + p.x) * 3, y * s.length / 214, (y + 1) * s.length / 214) })
  for (const l of [fire, top]) for (let i = 0; i < W * H; i++) { const v = l.px[i]; if (v >= 0) { o[i * 3] = ((v >> 16 & 255) >> 4) * 17; o[i * 3 + 1] = ((v >> 8 & 255) >> 4) * 17; o[i * 3 + 2] = ((v & 255) >> 4) * 17 } }
  fs.writeSync(fd, o)
}
console.log('rectangles a picture: mean', Math.round(sum / count), 'most', most)
