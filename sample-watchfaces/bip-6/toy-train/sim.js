// Runs scene.userjs on a virtual clock with recording stub widgets: node sim.js [seconds] [fps] [out.json]. Also checks the rules (3 per layer, spacing, variety).
const fs = require('fs'); const { G, geo } = require('./layout.js');
const SECS = +(process.argv[2] || 24), FPS = +(process.argv[3] || 15), OUT = process.argv[4] || __dirname + '/build/sim.json';
let code = fs.readFileSync(__dirname + '/scene.userjs', 'utf8').replace('/*GEO*/null', JSON.stringify(G)).replace('/*DEBUG*/false', 'false');
let vt = 1e9; class VD extends Date { constructor(...a) { if (a.length) super(...a); else super(vt); } static now() { return vt; } }
let q = [], nid = 0; const sT = (f, ms) => { const id = ++nid; q.push({ id, f, at: vt + (ms || 0) }); return id; }, cT = (id) => { q = q.filter((t) => t.id !== id); };
const state = {}; const names = [];
const widget = (name, f) => { names.push(name); state[name] = { x: 0, y: 0, src: null, angle: 0 }; return { setProperty: (p, v) => { const s = state[name];
  if (p === 'MORE') { if ('x' in v) s.x = v.x; if ('y' in v) s.y = v.y; if ('src' in v) s.src = v.src } else if (p === 'ANGLE') s.angle = v; else if (p === 'VISIBLE') s.hidden = !v; else if (p === 'X') s.x = v; else if (p === 'Y') s.y = v }, addEventListener() {} }; };
const Wd = {}, Fd = {};
for (const nm of ['far', 'mid', 'fence', 'front', 'track']) for (let i = 0; i < 2; i++) { Wd[nm + i] = widget(nm + i); state[nm + i].x = i * 390; state[nm + i].y = G[nm].y; state[nm + i].src = `strip-${nm}-${i}.png` }
if (true) for (let i = 0; i < 2; i++) { state['track' + i].src = `track-${i}.png` }
const POOL = { sky: 8, far: 8, mid: 9, fence: 10, front: 10 };
for (const id of Object.keys(POOL)) for (let s = 0; s < 3; s++) { const n = id + 't' + s; Wd[n] = widget(n); Fd[n] = []; for (let k = 0; k < POOL[id]; k++) Fd[n].push(`toy-${id}-${k}.png`); Fd[n].push('blank.png'); state[n].src = 'blank.png' }
Wd.train = widget('train'); Fd.train = ['train-tin.png', 'train-wood.png']; state.train = { x: G.train.x, y: G.train.y, src: 'train-tin.png', angle: 0 }
G.wheels.forEach((w, i) => { Wd['wh' + i] = widget('wh' + i); Wd['wk' + i] = widget('wk' + i); state['wh' + i] = { x: w[0], y: w[1], src: `wheel-tin-${i}.png`, angle: 0 }; state['wk' + i] = { x: w[0], y: w[1], src: `wheel-wood-${i}.png`, angle: 0, hidden: true } });
for (let i = 0; i < 3; i++) { Wd['sm' + i] = widget('sm' + i); Fd['sm' + i] = [0, 1, 2, 3].map((k) => `smoke-${k}.png`); state['sm' + i].src = 'blank.png' }
Wd.trainw = widget('trainw'); state.trainw = { x: G.train.x, y: G.train.y, src: 'train-wood.png', angle: 0, hidden: true }
Wd.tap = widget('tap');
class Acc { onChange(f) { this.f = f; accs.push(this) } start() {} getCurrent() { return { x: 450 * Math.sin(2 * Math.PI * (vt - 1e9) / 6000), y: 300 * Math.sin(2 * Math.PI * (vt - 1e9) / 9000 + 1), z: 970 } } }
const accs = []; const sen = { Accelerometer: Acc };
const ui = { widget: { WIDGET_DELEGATE: 1 }, prop: { MORE: 'MORE', ANGLE: 'ANGLE', X: 'X', Y: 'Y', VISIBLE: 'VISIBLE' }, event: { CLICK_UP: 3 }, createWidget: () => ({}) };
new Function('W', 'F', 'ui', 'Date', 'setTimeout', 'clearTimeout', 'sen', 'readFileSync', 'writeFileSync', code)(Wd, Fd, ui, VD, sT, cT, sen, () => { throw new Error('none') }, () => {});
const frames = [], dt = 1000 / FPS, end = vt + SECS * 1000, stats = {}; let t = 0;
const lay = Object.keys(POOL), seen = {}, lastPic = {}, back2back = {}, minGap = {}, maxOn = {};
for (const id of lay) { seen[id] = new Set(); back2back[id] = 0; minGap[id] = 1e9; maxOn[id] = 0 }
const spawnedPics = {}; for (const id of lay) spawnedPics[id] = []
while (vt < end) {
  const tgt = vt + dt; q.sort((a, b) => a.at - b.at);
  while (q.length && q[0].at <= tgt) { const j = q.shift(); vt = Math.max(vt, j.at); accs.forEach((a) => a.f && a.f()); j.f(); q.sort((a, b) => a.at - b.at) }
  vt = tgt; accs.forEach((a) => a.f && a.f());
  frames.push(JSON.parse(JSON.stringify(state)));
  for (const id of lay) {                                      // rule checks on what is on screen
    const on = []; for (let s = 0; s < 3; s++) { const st = state[id + 't' + s]; if (st.src !== 'blank.png') on.push(st) }
    maxOn[id] = Math.max(maxOn[id], on.length); on.forEach((s) => seen[id].add(s.src))
    on.sort((a, b) => a.x - b.x); for (let i = 1; i < on.length; i++) minGap[id] = Math.min(minGap[id], on[i].x - on[i - 1].x)
    const key = on.map((s) => s.src).sort().join('|'); if (key !== lastPic[id] + '') lastPic[id] = key
  }
}
fs.writeFileSync(OUT, JSON.stringify({ fps: FPS, frames }));
let ok = true; for (const id of lay) { const pass = maxOn[id] <= 3 && minGap[id] > 12; if (!pass) ok = false; console.log(id.padEnd(6), 'max on screen', maxOn[id], '| closest x gap', minGap[id] === 1e9 ? '-' : Math.round(minGap[id]), '| different toys seen', seen[id].size, '/', POOL[id]) }
console.log(ok ? 'RULES OK' : 'RULES BROKEN', frames.length, 'frames');
