// Runs the face's userCode on a virtual clock with recording stubs; writes sim.json (per-frame canvas / sprite operations).
// node sim.js [startSecond=56] [seconds=9] [fps=15]
const fs = require('fs'); const { userCode } = require('./gen.js');
const start = +(process.argv[2] || 56), secs = +(process.argv[3] || 9), fps = +(process.argv[4] || 15);
const car = JSON.parse(fs.readFileSync(__dirname + '/build/cars.json', 'utf8')); const KINDS = ['cool', 'amber', 'red'];
let vt = new Date(2026, 9, 24, 10, 9, 0).getTime() + start * 1000;
class VD extends Date { constructor(...a) { if (a.length) super(...a); else super(vt); } static now() { return vt; } }
let q = [], nid = 0;
const sT = (f, ms) => { const id = ++nid; q.push({ id, f, at: vt + (ms || 0) }); return id; }, cT = (id) => { q = q.filter((t) => t.id !== id); };
let ops = [];
const canvas = (i) => ({ clear: (o) => ops.push(['clear', i, o.x, o.y, o.w, o.h]), drawImage: (o) => ops.push(['img', i, o.image, o.alpha]) });
const W = { tap: { addEventListener() {} } }, F = { tiles: ['T0', 'T1', 'T2', 'T3'] };
for (let i = 0; i < 4; i++) W['d' + i] = canvas(i);
car.cars.forEach((c, i) => { const k = car.lanes[c.lane][1]; F['c' + i] = [k + '-s', k + '-m', k + '-l', 'blank']; W['c' + i] = { setProperty: (p, v) => ops.push(['spr', i, v.x, v.y, v.src, v.w, v.h]) }; });
let delegate = null;
const ui = { widget: { WIDGET_DELEGATE: 1 }, prop: { MORE: 'MORE' }, event: { CLICK_UP: 3 }, createWidget: (t, o) => { if (t === 1) delegate = o; return {}; } };
new Function('W', 'F', 'ui', 'Date', 'setTimeout', 'clearTimeout', userCode)(W, F, ui, VD, sT, cT);
const frames = [], dt = 1000 / fps; let t = 0;
const endAt = vt + secs * 1000;
while (vt < endAt) {
  const tgt = vt + dt; q.sort((a, b) => a.at - b.at);
  while (q.length && q[0].at <= tgt) { const j = q.shift(); vt = Math.max(vt, j.at); j.f(); q.sort((a, b) => a.at - b.at); }
  vt = tgt; frames.push(ops); ops = [];
}
fs.writeFileSync(__dirname + '/build/sim.json', JSON.stringify({ fps, frames }));
const n = frames.reduce((s, f) => s + f.length, 0), cl = frames.reduce((s, f) => s + f.filter((o) => o[0] === 'clear').length, 0);
console.log('frames', frames.length, 'ops', n, 'clears', cl, 'maxClearsPerFrame', Math.max(...frames.map((f) => f.filter((o) => o[0] === 'clear').length)));
