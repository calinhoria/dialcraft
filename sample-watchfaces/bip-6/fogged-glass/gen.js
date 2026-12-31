// Fogged Glass: the time is wiped through fog with a finger, in Patrick Hand's own handwriting, over a dark rainy street.
// Layers, bottom to top: fog tiles (hidden, only give the code their picture paths), the clear scene, soft headlight sprites (IMG slots
// that drive along the road in perspective), the fog (cells cut out), 4 digit CANVAS layers (one fog tile each; the finger clears it
// with clear()), the still of the final look (editor only), then the native date / readings and the always-on clock.
// The wipe plays on wake (all four digits, staggered) and when a minute / hour changes (only the digits that changed).
// Run: python3 build_assets.py && node gen.js && (from the repo root) face-cli recipe.json
const fs = require('fs'), path = require('path');
const D = __dirname + '/', B = D + 'build/', KIT = D + '../../../.claude/skills/create-amazfit-watchface/examples/animated/kit.js';
const b64 = (f) => fs.readFileSync(B + f).toString('base64');
const kit = fs.readFileSync(KIT, 'utf8');
const paths = JSON.parse(fs.readFileSync(B + 'paths.json', 'utf8')), carData = JSON.parse(fs.readFileSync(B + 'cars.json', 'utf8'));
const png = (f) => { const b = fs.readFileSync(B + f); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const HG = 158, TOP = 146, R = 10, CW = 88, CH = 178, CY = TOP - 10, CXS = [7, 95, 207, 295], FOGA = Math.round(255 * 0.86);
const KINDS = ['cool', 'amber', 'red'], SZ = ['s', 'm', 'l'];
const SPR = {}; for (const k of KINDS) SPR[k] = SZ.map((s) => png(`hl-${k}-${s}.png`));
const flat = {}; for (const d of Object.keys(paths)) flat[d] = [].concat(...paths[d]);
const lanes = carData.lanes.map(([s, k, d]) => [s, KINDS.indexOf(k), d]);
const FONT = 'Patrick Hand Regular';
const userCode = String.raw`
const DEBUG = ${process.env.FGDEBUG ? 'true' : 'false'}                    // true (test build): shows how fast the loop really runs
const say = (m) => { if (DEBUG) console.log('[fg] ' + m) }
const CW = ${CW}, CH = ${CH}, FOGA = ${FOGA}, TICK = 66, SPEED = 0.10, STAGGER = 450          // SPEED: path points per ms (a digit takes about a second), STAGGER: ms between digits
const FLAT = ${JSON.stringify(flat)}                      // each digit: one list of points (cell pixels), one point every 3 px
const CARS = ${JSON.stringify(carData.cars)}              // lane, phase, period (s)
const LANES = ${JSON.stringify(lanes)}                    // slope, picture kind (0 cool, 1 amber, 2 red), +1 comes toward you / -1 drives away
const SIZES = ${JSON.stringify(KINDS.map((k) => SPR[k]))} // [kind][s, m, l] -> {w, h}
const VX = ${carData.vp[0]}, VY = ${carData.vp[1]}, SCW = 390, SCH = 450
const CV = [W.d0, W.d1, W.d2, W.d3], TILE = F.tiles
const RC = { x: 0, y: 0, w: 0, h: 0 }, FP = { x: 0, y: 0, w: CW, h: CH, image: '', alpha: FOGA }
// clear() takes a rectangle: wipe = a few rectangles per finger position (a rounded brush of radius 10)
const clr = (cv, x, y, w, h) => {
  if (x < 0) { w += x; x = 0 } if (y < 0) { h += y; y = 0 }
  if (x + w > CW) w = CW - x; if (y + h > CH) h = CH - y
  if (w <= 0 || h <= 0) return
  RC.x = x; RC.y = y; RC.w = w; RC.h = h; cv.clear(RC)
}
const stamp = (cv, x, y) => { clr(cv, x - 10, y - 5, 20, 10); clr(cv, x - 8, y - 8, 16, 16); clr(cv, x - 5, y - 10, 10, 20) }
const refog = (i) => { clr(CV[i], 0, 0, CW, CH); FP.image = TILE[i]; CV[i].drawImage(FP) }   // fog back over the cell
const digits = () => { const n = new Date(), h = n.getHours(), m = n.getMinutes(); return [Math.floor(h / 10), h % 10, Math.floor(m / 10), m % 10] }
let shown = [-1, -1, -1, -1], jobs = []
const startDigit = (i, d, delay) => {
  refog(i); shown[i] = d
  jobs = jobs.filter((j) => j.i !== i); jobs.push({ i: i, pts: FLAT[d], t0: Date.now() + delay, k: 0 })
}
const wake = () => { const d = digits(); for (let i = 0; i < 4; i++) startDigit(i, d[i], i * STAGGER) }
const stepJobs = (now) => {
  for (let j = 0; j < jobs.length; j++) {
    const b = jobs[j]; if (now < b.t0) continue
    const to = Math.min(b.pts.length, Math.floor((now - b.t0) * SPEED))
    while (b.k < to) { const p = b.pts[b.k++]; stamp(CV[b.i], p[0], p[1]) }
  }
  jobs = jobs.filter((b) => b.k < b.pts.length)
}
const checkTime = () => {
  const d = digits(); let n = 0
  for (let i = 0; i < 4; i++) if (d[i] !== shown[i]) startDigit(i, d[i], 120 * (n++))          // only the digits that changed
}
// headlights: ground-plane perspective from the street's vanishing point; z falls (toward you) or rises (away), size and speed follow
const LS = [], LV = []
for (let c = 0; c < CARS.length; c++) { LS.push(W['c' + c]); LV.push({ x: -1, y: -1, v: -1 }) }
const SM = { x: 0, y: 0, w: 0, h: 0, src: '' }
const T0 = Date.now()
const moveLights = (now) => {
  const t = (now - T0) / 1000 + 2
  for (let c = 0; c < CARS.length; c++) {
    const car = CARS[c], ln = LANES[car.lane], ph = (t / car.per + car.ph) % 1
    const z = ln[2] > 0 ? 1 - ph * 0.88 : 0.12 + ph * 0.88, u = 0.12 / z
    const y = Math.round(VY + u * (SCH - VY + 30)), v = u < 0.38 ? 0 : u < 0.7 ? 1 : 2, sz = SIZES[ln[1]][v]
    const x = Math.round(VX + ln[0] * (y - VY) - sz.w / 2), yy = y - Math.round(sz.h / 2)
    const out = x < 0 || x + sz.w > SCW || yy < 0 || yy + sz.h > SCH
    const L = LV[c], vv = out ? 3 : v, px = out ? 0 : x, py = out ? 0 : yy
    if (L.x === px && L.y === py && L.v === vv) continue
    L.x = px; L.y = py; L.v = vv
    SM.x = px; SM.y = py; SM.src = F['c' + c][vv]; SM.w = out ? 4 : sz.w; SM.h = out ? 4 : sz.h
    LS[c].setProperty(ui.prop.MORE, SM)
  }
}
// loop + pause / resume
let dbg = null, nT = 0, tW = Date.now(), maxJ = 0
if (DEBUG) { try { dbg = ui.createWidget(ui.widget.TEXT, { x: 0, y: 0, w: 390, h: 26, text: 'fg ...', text_size: 20, color: 0xffff00 }) } catch (e) {} }
let timer = null, pausedAt = 0, startedAt = 0
const WAKE_GAP = 3500
const stop = () => { if (timer) { try { clearTimeout(timer) } catch (e) {} timer = null } }
const tick = () => {
  timer = null
  try { const now = Date.now(); checkTime(); stepJobs(now); moveLights(now)
    if (DEBUG && dbg) { nT++; if (jobs.length > maxJ) maxJ = jobs.length; if (now - tW >= 2000) { dbg.setProperty(ui.prop.TEXT, 'loop ' + (nT * 1000 / (now - tW)).toFixed(1) + '/s  jobs ' + maxJ + '  tick ' + TICK + 'ms'); nT = 0; tW = now; maxJ = jobs.length } }
  } catch (e) { say('tick: ' + e) }
  timer = setTimeout(tick, TICK)
}
const start = () => { stop(); startedAt = Date.now(); wake(); tick() }
try { W.tap.addEventListener(ui.event.CLICK_UP, wake) } catch (e) { say('tap: ' + e) }       // a tap plays the wipe again
const onPause = () => { if (Date.now() - startedAt < 1500) return; pausedAt = Date.now(); stop() }
const onResume = () => {
  const n = Date.now()
  if (n - startedAt < 1500) return
  if (n - pausedAt >= WAKE_GAP) wake()
  if (!timer) tick()
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { pause_call: onPause, resume_call: onResume })
start()`;
const fontB64 = b64('patrick-hand-400.ttf');
const glyph = (size, color) => ({ font: FONT, size, weight: 400, fill: 'solid', color: color || '#e6efec' });
const loadImg = `const loadB64 = async (s) => { const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode(); const c = mk(im.width, im.height); c.getContext('2d').drawImage(im, 0, 0); return c }
const addPic = async (name, s) => addProjectImage(name, await loadB64(s), {}).name`;
const steps = [
  { script: `project.appId = 2024160; await registerCustomFont({ name: 'patrick-hand-400.ttf', family: '${FONT}', format: 'truetype', ext: '.ttf', dataBase64: '${fontB64}' });
    await document.fonts.load('80px "${FONT}"'); return 1` },
];
// 1. hidden fog tiles: only so the code can read the four picture paths (F.tiles); the clear scene covers them
steps.push({ script: kit + loadImg + `
const tiles = []; ${[0, 1, 2, 3].map((i) => `tiles.push(${`await addPic('fg/tile${i}.png', '${b64(`tile${i}.png`)}')`})`).join('; ')}
let e = await addElement('IMG', { src: tiles[0] }); Object.assign(e, { name: 'Fog tiles (paths for the code)', src: tiles[0], images: tiles, handle: 'tiles', x: ${CXS[0]}, y: ${CY}, show: 'normal' })
const scn = await addPic('fg/clear.png', '${b64('clear.png')}')
e = await addElement('IMG', { src: scn }); Object.assign(e, { name: 'Scene (clear glass)', src: scn, x: 0, y: 0, show: 'normal' })
return 'ok'` });
// the three kinds x three sizes of headlight pictures, one blank, 7 car slots
steps.push({ script: kit + loadImg + `
const P = {}; ${KINDS.map((k) => SZ.map((s) => `P['${k}-${s}'] = await addPic('fg/hl-${k}-${s}.png', '${b64(`hl-${k}-${s}.png`)}')`).join('; ')).join('\n')}
const blankC = mk(4, 4); const blank = addProjectImage('fg/blank.png', blankC, {}).name
const KINDS = ${JSON.stringify(KINDS)}, LANES = ${JSON.stringify(lanes)}, CARS = ${JSON.stringify(carData.cars)}
for (let c = 0; c < CARS.length; c++) {
  const kn = KINDS[LANES[CARS[c].lane][1]], names = [P[kn + '-s'], P[kn + '-m'], P[kn + '-l'], blank]
  const e = await addElement('IMG', { src: names[0] }); Object.assign(e, { name: 'Light ' + (c + 1), src: names[0], images: names, handle: 'c' + c, x: 40 + c * 30, y: 260 + (c % 3) * 10, show: 'normal' })
}
const fgs = await addPic('fg/fogwin.png', '${b64('fogwin.png')}')
const f = await addElement('IMG', { src: fgs }); Object.assign(f, { name: 'Fog (digit cells cut out)', src: fgs, x: 0, y: 0, show: 'normal' })
return 'ok'` });
// four wipe canvases
steps.push({ script: `for (let i = 0; i < 4; i++) { const e = await addElement('CANVAS', { x: ${JSON.stringify(CXS)}[i], y: ${CY}, w: ${CW}, h: ${CH}, show: 'normal', handle: 'd' + i }); Object.assign(e, { x: ${JSON.stringify(CXS)}[i], y: ${CY}, name: 'Digit ' + (i + 1) + ' (wipe canvas)' }) } return 4` });
// the still of the final look (editor / store only)
steps.push({ script: kit + loadImg + `
const st = await addPic('fg/still.png', '${b64('still.png')}')
const e = await addElement('IMG', { src: st }); Object.assign(e, { name: 'Preview (final look)', src: st, x: 0, y: 0, show: 'normal', previewOnly: true }); return 'ok'` });
module.exports = { userCode, steps, glyph, FONT };
if (require.main === module) {
  const extra = fs.existsSync(D + 'layout.js') ? require(D + 'layout.js')({ glyph, FONT, kit, steps }) : [];
  const all = steps.concat(extra);
  fs.writeFileSync(D + 'recipe.json', JSON.stringify({ name: 'Fogged Glass', device: 'bip-6', language: 'en-US', optimizePng: 'lossless',
    description: 'The time is wiped through fog by a finger, in handwriting, over a rainy night street; headlights drive behind the glass. The wipe plays when the screen wakes and for the digits that change.',
    preview: 'preview.png', previewAod: 'preview-aod.png', save: 'project', out: 'out/fogged-glass', userCode, steps: all }, null, 1));
  console.log('recipe.json written', all.length, 'steps');
}
