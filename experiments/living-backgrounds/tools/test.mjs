// The whole face on a pretend watch: every background for a while, taps, screen off and on. Strict about what the real canvas does not take.
import { registerHooks } from 'node:module'
import { readFileSync, writeFileSync } from 'node:fs'
const t = process.argv[2] || 'bip-max', root = new URL('../face/', import.meta.url), U = globalThis.U = { w: [], q: [], t: 1e6, fd: new Map(), calls: 0, errors: [] }
const mods = { '@zos/ui': `const U=globalThis.U;const types=['FILL_RECT','IMG','CANVAS','IMG_TIME','TEXT','BUTTON','WIDGET_DELEGATE'];const widget=Object.fromEntries(types.map(x=>[x,x]))
export default {widget,show_level:{ONLY_NORMAL:1,ONLY_AOD:2},align:{LEFT:0,CENTER_H:1,CENTER_V:2},prop:{MORE:'more',VISIBLE:'vis'},event:{CLICK_UP:'up'},createWidget:(type,o)=>globalThis.U.make(type,o)}`,
  '@zos/fs': `const U=globalThis.U;let id=0;export const openAssetsSync=({path})=>{U.fd.set(++id,U.asset(path));return id},closeSync=({fd})=>{U.fd.delete(fd)},readSync=({fd,buffer,options:o})=>{const b=U.fd.get(fd);if(o.position+o.length>b.length||o.length>buffer.byteLength)throw new Error('read past the end');U.reads=(U.reads||0)+1;new Uint8Array(buffer,o.offset,o.length).set(b.subarray(o.position,o.position+o.length));return o.length}` }
registerHooks({ resolve: (s, c, n) => (mods[s] ? { url: 'm:' + s, shortCircuit: true } : s === './loop' ? n('./loop.js', c) : n(s, c)), load: (u, c, n) => (u.startsWith('m:') ? { format: 'module', source: mods[u.slice(2)], shortCircuit: true } : n(u, c)) })
U.asset = (p) => readFileSync(new URL(`assets/${t}/${p}`, root))
let canvases = 0
U.make = (type, o) => { if (!type) throw new Error('unknown widget'); const w = { type, o, vis: true, on: {}, setProperty(k, v) { if (k === 'vis') w.vis = v; else Object.assign(o, v) }, addEventListener(e, f) { w.on[e] = f } }; if (o.src) U.asset(o.src); U.w.push(w)
  if (type === 'CANVAS') { if (++canvases > 4) throw new Error('too many canvases'); const W = o.w, H = o.h, px = w.px = new Uint8Array(W * H * 4); const set = (x, y, c, a = 255) => { const i = (y * W + x) * 4; px[i] = c >> 16; px[i + 1] = c >> 8; px[i + 2] = c; px[i + 3] = a }, ok = (...v) => { U.calls++; for (const n of v) if (!Number.isInteger(n)) throw new Error('not a whole number ' + v) }
    w.drawRect = (p) => { ok(p.x1, p.y1, p.x2, p.y2, p.color); if (p.x1 < 0 || p.y1 < 0 || p.x2 >= W || p.y2 >= H || p.x1 > p.x2 || p.y1 > p.y2) throw new Error('rect outside ' + JSON.stringify(p)); for (let y = p.y1; y <= p.y2; y++) for (let x = p.x1; x <= p.x2; x++) set(x, y, p.color) }
    w.drawCircle = (p) => { ok(p.center_x, p.center_y, p.radius, p.color); for (let y = -p.radius; y <= p.radius; y++) for (let x = -p.radius; x <= p.radius; x++) if (x * x + y * y <= p.radius * p.radius + 1) set(p.center_x + x, p.center_y + y, p.color) }
    w.setPaint = (p) => { ok(p.color, p.line_width); w.lw = p.line_width }; w.setAlpha = (a) => { ok(a); if (a < 0 || a > 255) throw new Error('alpha ' + a); w.alpha = a }
    w.drawLine = (p) => { ok(p.x1, p.y1, p.x2, p.y2, p.color); if (!w.lw) throw new Error('no line width'); if (Math.min(p.x1, p.x2, p.y1, p.y2) < 1 || Math.max(p.x1, p.x2) >= W - 1 || Math.max(p.y1, p.y2) >= H - 1) throw new Error('line outside ' + JSON.stringify(p)); const n = Math.max(1, Math.abs(p.x2 - p.x1), Math.abs(p.y2 - p.y1)); for (let i = 0; i <= n; i++) { const x = Math.round(p.x1 + (p.x2 - p.x1) * i / n), y = Math.round(p.y1 + (p.y2 - p.y1) * i / n); set(x, y, p.color); set(x + 1, y, p.color); set(x, y + 1, p.color) } }
    w.clear = (p) => { ok(p.x, p.y, p.w, p.h); if (p.x < 0 || p.y < 0 || p.x + p.w > W || p.y + p.h > H) throw new Error('clear outside ' + JSON.stringify(p)); for (let y = p.y; y < p.y + p.h; y++) for (let x = p.x; x < p.x + p.w; x++) set(x, y, 0, 0) } }
  return w }
Date.now = () => Math.floor(U.t); globalThis.setTimeout = (f, ms) => { const e = { at: U.t + ms, f }; U.q.push(e); return e }; globalThis.clearTimeout = (e) => { U.q = U.q.filter((q) => q !== e) }
const says = []; console.log = (s) => says.push(s)
const run = (s) => { const end = U.t + s * 1000; while (U.q.length) { U.q.sort((a, b) => a.at - b.at); if (U.q[0].at > end) break; const e = U.q.shift(); U.t = Math.max(U.t, e.at); const n = U.calls; e.f(); U.t += 14 + (U.calls - n) * 0.1 } U.t = Math.max(U.t, end) }
let face; globalThis.WatchFace = (f) => { face = f }
await import(new URL(`watchface/${t}/index.js`, root)); face.build()
const cv = U.w.filter((w) => w.type === 'CANVAS'), still = U.w.find((w) => w.type === 'IMG'), d = U.w.find((w) => w.type === 'WIDGET_DELEGATE').o, shots = {}
const tap = (y) => { const b = U.w.filter((w) => w.o.x <= 200 && w.o.y <= y && y < w.o.y + w.o.h && w.type !== 'WIDGET_DELEGATE').pop(); if (!b.on.up) throw new Error('a ' + b.type + ' lies on top and takes the tap'); b.on.up({}); U.t += 400 }
for (const n of ['waves', 'hearth', 'lamp', 'blob', 'snow', 'rain']) { for (let i = 0; i < 3; i++) { { const r = U.reads; run(9); if (U.reads !== r) throw new Error('reads while it plays') } if ((n === 'snow' || n === 'rain') && cv[0].px.some((v) => v)) throw new Error('the last background stays behind ' + n); /* the watch does not hide a canvas (VISIBLE), seen on a Bip Max */ if (i < 2) { shots[n + i] = { still: still.vis ? still.o.src : '', layers: cv.map((c) => Buffer.from(c.px).toString('base64')) }; tap(400) } } d.pause_call(); if (U.q.length) throw new Error('works while the screen is off'); d.resume_call(); run(2); tap(50) }
run(3); face.onDestroy(); if (U.q.length || U.fd.size) throw new Error('something stays: ' + U.q.length + ' ' + U.fd.size)
writeFileSync(new URL('../build/shots.json', import.meta.url), JSON.stringify(shots))
if (!says.some((s) => /taps 18/.test(s))) throw new Error('taps got lost')
process.stdout.write(t + '\n' + says.filter((s, i) => i % 3 === 0 || !/ max /.test(s)).join('\n') + '\n')
