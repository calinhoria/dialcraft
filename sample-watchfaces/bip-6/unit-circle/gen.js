// Unit Circle Spiro: the textbook unit-circle diagram (axes, the point (cos θ, sin θ), the angle θ, dashed projections) as a watchface.
// The unit circle is a real circle drawn on a canvas; every wake or tap the point swings to a random angle (random direction, 1-3 turns, springy overshoot) and the arm, projections and angle follow it.
// Layers: Axes (static picture) | still (editor only) | 2 Canvas layers (circle, point) | clock, date, battery (native) | tap catcher.
// Run: node gen.js; electron face-cli recipe.json; node post.js
const fs = require('fs'), B = __dirname + '/build/';
const b64 = (f) => 'data:image/png;base64,' + fs.readFileSync(B + f).toString('base64');
const CV = { x: 70, y: 72, w: 228, h: 228 }, OL = 114, FIT = 111;     // canvas box; the origin (184, 186) is (114, 114) inside it
const CAP = { x: 195, y: 54, w: 190, h: 38 };           // the live caption canvas: (cos θ, sin θ) with its numbers
const userImports = '';
const TABF = __dirname + '/tab.json', TAB = fs.existsSync(TABF) ? fs.readFileSync(TABF, 'utf8') : 'null';
const userCode = String.raw`
const DEBUG = false
const say = (m) => { if (DEBUG) console.log('[uc] ' + m) }
const K1 = W.k1, K2 = W.k2, K3 = W.k3                                   // curve canvas, pen canvas (handles k1, k2)
const O = ${OL}, CLR = { x: 0, y: 0, w: ${CV.w}, h: ${CV.h} }
const CYAN = 0x2adfd5, WHITE = 0xeef0f2, GREY = 0x96a0a5, BLUE = 0x2d9cdb, TXT = 0x4fb0e0
const LN = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, PT = { color: 0, line_width: 2 }, RC = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }
const CI = { center_x: 0, center_y: 0, radius: 6, color: WHITE }, TX = { x: 0, y: 0, text: 'θ', text_size: 26, color: TXT }
const DUR = 9000, TWO = Math.PI * 2
let timer = null, t0 = 0, ringDone = false
const rc = (x1, y1, x2, y2, c) => { RC.x1 = x1; RC.y1 = y1; RC.x2 = x2; RC.y2 = y2; RC.color = c; K2.drawRect(RC) }
const ln = (a, b, c, d, col) => { LN.x1 = a; LN.y1 = b; LN.x2 = c; LN.y2 = d; LN.color = col; K2.drawLine(LN) }
const pen = (p) => {                                         // arm, dashed projections, angle arc, dot: all redrawn on the pen canvas
  K2.clear(CLR)
  const px = p[0], py = p[1], dx = px - O, dy = py - O, len = Math.hypot(dx, dy)
  const xa = Math.min(O, px), xb = Math.max(O, px), ya = Math.min(O, py), yb = Math.max(O, py)
  for (let a = xa; a < xb; a += 11) rc(a, py, Math.min(a + 5, xb), py + 1, GREY)          // dashed projection on the x axis side
  for (let a = ya; a < yb; a += 11) rc(px, a, px + 1, Math.min(a + 5, yb), GREY)          // and on the y axis side
  PT.color = WHITE; PT.line_width = 2; K2.setPaint(PT)
  if (len > 14) {
    const ux = dx / len, uy = dy / len
    ln(O, O, px - ux * 5, py - uy * 5, WHITE)
    ln(px - ux * 5, py - uy * 5, px - ux * 14 - uy * 5, py - uy * 14 + ux * 5, WHITE); ln(px - ux * 5, py - uy * 5, px - ux * 14 + uy * 5, py - uy * 14 - ux * 5, WHITE)
    let th = Math.atan2(-dy, dx); if (th < 0) th += TWO
    const ar = Math.min(30, len * 0.5), n = Math.max(2, Math.ceil(th / 0.35))
    PT.color = BLUE; K2.setPaint(PT)
    let qx = O + ar, qy = O
    for (let i = 1; i <= n; i++) { const a = th * i / n, x = O + ar * Math.cos(a), y = O - ar * Math.sin(a); ln(qx, qy, x, y, BLUE); qx = x; qy = y }
    if (len > 34) { const m = th / 2, r2 = ar + 17; TX.x = Math.round(O + r2 * Math.cos(m) - 7); TX.y = Math.round(O - r2 * Math.sin(m) - 14); K2.drawText(TX) }
  }
  CI.center_x = px; CI.center_y = py; K2.drawCircle(CI)
}
// the unit circle is drawn once on the curve canvas (a real circle, 120 short lines); every wake or tap the point swings to a RANDOM angle:
// a random direction and 1-3 random turns, with a springy overshoot (damped wobble) before it settles; then everything stops
const R = ${FIT}, RING = 120
const ring = () => {
  K1.clear(CLR); PT.color = CYAN; PT.line_width = 2; K1.setPaint(PT)
  let qx = O + R, qy = O
  for (let i = 1; i <= RING; i++) { const a = TWO * i / RING, x = Math.round(O + R * Math.cos(a)), y = Math.round(O - R * Math.sin(a)); LN.x1 = qx; LN.y1 = qy; LN.x2 = x; LN.y2 = y; LN.color = CYAN; K1.drawLine(LN); qx = x; qy = y }
}
let cur = 0.81, th0 = 0.81, dth = 0, dur = 6000                       // current angle (rad), start of the swing, its length, its duration (ms)
const at = (th) => [Math.round(O + R * Math.cos(th)), Math.round(O - R * Math.sin(th))]
// the formula that is running, as the caption: (cos θ, sin θ) = (x / R, -(y - O) / R) of the point, 2 decimals
const CT = { x: 0, y: 4, text: '', text_size: 25, color: WHITE }, CC = { x: 0, y: 0, w: ${CAP.w}, h: ${CAP.h} }
const f2 = (v) => { const r = Math.round(v * 100) / 100; return (r === 0 ? 0 : r).toFixed(2) }
const caption = (p) => {
  const txt = '(' + f2((p[0] - O) / R) + ', ' + f2(-(p[1] - O) / R) + ')'
  let w = txt.length * 12
  try { const m = ui.getTextLayout(txt, { text_size: 25, text_width: 400 }); if (m && m.width) w = m.width } catch (e) {}
  CT.text = txt; CT.x = Math.round((${CAP.w} - w) / 2); K3.clear(CC); K3.drawText(CT)
}
const tick = () => {
  timer = null
  const t = Math.min(1, (Date.now() - t0) / dur), s = t * dur / 1000
  const e = t >= 1 ? 1 : 1 - Math.exp(-1.9 * s) * Math.cos(3.4 * s)     // spring: overshoots, wobbles, settles
  cur = th0 + dth * e
  try { const pp = at(cur); pen(pp); caption(pp) } catch (err) { say('draw: ' + err); return }
  if (t < 1) timer = setTimeout(tick, 30)
}
// the date row: the weekday, month and day words have different widths, so the code (try / catch: if a widget refuses X the static
// layout, made for 'Wed, Jan 29', stays) moves them so the gaps are always the same and the row ends at the divider
const TAB = ${TAB}
const placeDate = () => {
  if (!TAB) return
  try {
    const n = new Date(), w = TAB.wd[(n.getDay() + 6) % 7], m = TAB.mo[n.getMonth()], d = TAB.dd[n.getDate() < 10 ? 0 : 1]
    const s = TAB.endX - (w[1] + TAB.gap + m[1] + TAB.gap + d[1])
    W.wd.setProperty(ui.prop.X, pxv(Math.round(s - w[0]))); W.mo.setProperty(ui.prop.X, pxv(Math.round(s + w[1] + TAB.gap - m[0]))); W.dy.setProperty(ui.prop.X, pxv(Math.round(TAB.endX - d[1] - d[0])))
  } catch (e) { say('date: ' + e) }
}
// pause / resume like Spirograph Live: a short absence carries on, a real wake-up (>= 8 s) starts a new curve
const WAKE_GAP = 8000
let pausedAt = 0, startedAt = 0
const stop = () => { if (timer) { try { clearTimeout(timer) } catch (e) {} timer = null } }
const start = () => {
  stop(); startedAt = Date.now(); placeDate()
  try {
    if (!ringDone) { ring(); ringDone = true }
    th0 = cur; const turns = 0.3 + Math.random() * 1.9                // 0.3 .. 2.2 turns
    dth = (Math.random() < 0.5 ? -1 : 1) * turns * TWO; dur = 4200 + Math.floor(turns * 1800)
    say('swing ' + Math.round(dth * 57.3) + ' deg in ' + dur + ' ms')
  } catch (e) { say('start: ' + e); return }
  t0 = Date.now(); tick()
}
try { W.tap.addEventListener(ui.event.CLICK_UP, start) } catch (e) { say('tap: ' + e) }
const onPause = () => { if (Date.now() - startedAt < 1500) return; pausedAt = Date.now(); stop() }
const onResume = () => {
  const n = Date.now()
  if (n - startedAt < 1500) return
  placeDate()
  if (n - pausedAt >= WAKE_GAP) { start(); return }
  t0 += n - pausedAt; if (Date.now() - t0 < dur) tick()
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { pause_call: onPause, resume_call: onResume })
start()`;
const FONT = 'Outfit Regular';
const fontB64 = (f) => fs.readFileSync(B + f).toString('base64');
const glyph = (size, color) => ({ font: FONT, size, weight: 400, fill: 'solid', color: color || '#ffffff' });
const kit = fs.readFileSync(__dirname + '/../../../.claude/skills/create-amazfit-watchface/examples/animated/kit.js', 'utf8');
const imgStep = (f, key, name, extra) => ({ script: `const im = new Image(); im.src = '${b64(f)}'; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0);
  const n = addProjectImage('${key}', c, {}).name; await loadAllImages(); const e = await addElement('IMG', { src: n }); Object.assign(e, { name: '${name}', src: n, x: 0, y: 0, show: 'normal' }, ${JSON.stringify(extra || {})}); return n` });
const L = JSON.parse(fs.readFileSync(__dirname + '/layout.json', 'utf8'));
const steps = [
  { script: `project.appId = 2024151; await registerCustomFont({ name: 'outfit-400.ttf', family: '${FONT}', format: 'truetype', ext: '.ttf', dataBase64: '${fontB64('outfit-400.ttf')}' });
    await document.fonts.load('80px "${FONT}"'); return 1` },
  imgStep('scene.png', 'uc/scene.png', 'Axes'),
  imgStep('scene_aod.png', 'uc/scene_aod.png', 'Axes (always-on)', { show: 'aod' }),
  imgStep('still.png', 'uc/still.png', 'Unit circle (preview)', { previewOnly: true }),
  { script: `for (let i = 1; i <= 3; i++) { const b = i < 3 ? ${JSON.stringify(CV)} : ${JSON.stringify(CAP)}; const e = await addElement('CANVAS', { x: b.x, y: b.y, w: b.w, h: b.h, show: 'normal', handle: 'k' + i }); Object.assign(e, { x: b.x, y: b.y, name: ['Unit circle', 'Point, arm and angle', 'Live (x, y) caption'][i - 1] }) } return 3` },
  { preset: 'clock' }, { preset: 'weekday' }, { preset: 'month' }, { preset: 'day' }, { preset: 'battery' },
  { script: `const t = await addElement('TEXT', { x: 0, y: 0, w: 390, h: 450, text: '', show: 'normal', handle: 'tap' }); Object.assign(t, { x: 0, y: 0, name: 'Tap to swing the point' }); return 1` },
  { edit: 'Hour', set: { show: 'both', zero: 1 }, glyph: glyph(L.clockSize) },
  { edit: 'Colon', set: { show: 'both' }, glyph: glyph(L.clockSize, '#6db8f5') },
  { edit: 'Minute', set: { show: 'both', zero: 1 }, glyph: glyph(L.clockSize) },
  { script: `const e = project.elements.find((x) => x.name === 'Month'); e.isCharacter = true; e.part = 'month'; e.labelCase = ''; rememberGlyphStyle(e, ${L.dateSize}); e.images = await genLabelSet(e, 'month'); return e.images.length` },
  { edit: 'Weekday', set: { labelCase: '' }, glyph: glyph(L.dateSize) }, { edit: 'Month', set: { labelCase: '' }, glyph: glyph(L.dateSize) }, { edit: 'Day', set: { space: -3 }, glyph: glyph(L.dateSize) },
  { edit: 'Battery', set: { space: -3, hSpace: -4 }, glyph: glyph(L.dateSize) },
  { script: kit + fs.readFileSync(__dirname + '/layout.js', 'utf8').replace('/*L*/', 'const L = ' + JSON.stringify(L) + ';').replace('/*MEASURE*/false', process.env.MEASURE ? 'true' : 'false') },
];
fs.writeFileSync(__dirname + '/recipe.json', JSON.stringify({ name: 'Unit Circle', device: 'bip-6', language: 'en-US', optimizePng: 'lossless',
  translations: { names: { 'week.short': { 'en-US': ['Mon,', 'Tue,', 'Wed,', 'Thu,', 'Fri,', 'Sat,', 'Sun,'] } } },
  previewScene: { clock: { h: 16, m: 25, s: 36 }, date: { day: 29, month: 1, year: 2026, weekday: 3 }, data: { BATTERY: 92 } },
  description: 'The unit-circle diagram from a maths book as a watchface: axes, the point (cos θ, sin θ), the angle θ and dashed projections, with a random twist: every wake or tap the point swings to a new random angle, in a random direction, and settles with a springy wobble.',
  preview: 'preview.png', previewAod: 'preview-aod.png', save: 'project', out: 'out/unit-circle', userCode, steps }, null, 1));
console.log('recipe.json written');
