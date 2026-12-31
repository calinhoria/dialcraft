// Plays a .loop as the watch would, in the size of the grid, with branches by chance. node tools/sim.mjs fire [seconds] : errors a lap, and pictures for a sheet
import { readFileSync, writeFileSync } from 'node:fs'
import { createLoop, headOf, textOf } from '../lib/loop.js'
const [name, laps = 40] = process.argv.slice(2), b = readFileSync(`assets/${name}.loop`), W = 432, H = 240, pic = new Uint8Array(W * H * 3)
const file = { read(buf, at, len) { new Uint8Array(buf, 0, len).set(b.subarray(at, at + len)); return buf } }
const first = () => readFileSync(`build/${name}.start`).subarray(0, W * H * 3)
const c = { clear() { pic.set(first()) }, drawRect(p) { if (p.x1 < 0 || p.y1 < 0 || p.x2 >= W || p.y2 >= H || p.x1 > p.x2 || p.y1 > p.y2) throw new Error('outside ' + JSON.stringify(p)); for (let y = p.y1; y <= p.y2; y++) for (let x = p.x1, i = (y * W + x) * 3; x <= p.x2; x++) { pic[i++] = p.color >> 16; pic[i++] = p.color >> 8; pic[i++] = p.color } } }
let seed = 7; const rnd = () => ((seed = (Math.imul(seed, 1103515245) + 12345) >>> 0) >>> 8) / 16777216
const len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len)); set.recolour = 0; set.mirror = 0
const npy = readFileSync(`build/${name}-want.npy`), want = npy.subarray(npy.length - set.n.reduce((a, b) => a + b, 0) * W * H * 3)
const l = createLoop(file, set, 8 + len, c, { w: W, h: H }, rnd); l.begin()
const err = [], order = [], shots = []
for (let lap = 0; lap < laps; lap++) { const k = l.branch, n = set.n[k], o = set.n.slice(0, k).reduce((a, b) => a + b, 0); let e = 0; order.push(k)
  for (let i = 0; i < n; i++) { l.step(); if (i % 9 === 0 || i === n - 1) { let d = 0; const at = (o + i) * W * H * 3; for (let q = 0; q < pic.length; q += 5) d += (pic[q] - want[at + q]) ** 2; e = Math.max(e, d / (pic.length / 5)) } if (lap === laps - 1 && i % Math.floor(n / 4) === 0 && shots.length < 8) shots.push(Buffer.from(pic), Buffer.from(want.subarray((o + i) * W * H * 3, (o + i + 1) * W * H * 3))) }
  err.push(Math.round(e)) }
console.log(name, 'worst error of each lap', err.slice(0, 6).join(' '), '...', err.slice(-6).join(' '), ' order', order.slice(0, 16).join(''))
writeFileSync(`build/${name}-shots.rgb`, Buffer.concat(shots))
