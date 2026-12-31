// Rose Curve: the maths-animation rose r = a cos(kθ) as a rose-pink watchface. Every wake or tap the pen picks a RANDOM k (2..12, or a
// half step like 3.5), draws the rose slowly (about 9 s) on two canvases (a wide soft glow, a thin bright line) and the formula box shows
// the running formula with that k. When the curve is closed everything stops and the face costs nothing.
// Layers: Axes (grid, axes, title, box) | Axes always-on | still (editor only) | 3 Canvas layers | clock | tap catcher.
// Run: ./run.sh measure (once) ; ./run.sh ; node post.js
const fs = require('fs'), B = __dirname + '/build/';
const b64 = (f) => 'data:image/png;base64,' + fs.readFileSync(B + f).toString('base64');
const RC = { x: 85, y: 60, w: 220, h: 220 }, OL = 110, RAD = 108;        // rose canvases: the plot's centre (195, 170) is (110, 110) inside
const TC = { x: 86, y: 303, w: 218, h: 38 };                             // formula text canvas, inside the gold box
const userCode = String.raw`
const DEBUG = false
const say = (m) => { if (DEBUG) console.log('[rose] ' + m) }
const K1 = W.k1, K2 = W.k2, K3 = W.k3                         // soft glow, bright line, formula text
const O = ${OL}, R = ${RAD}, CLR = { x: 0, y: 0, w: ${RC.w}, h: ${RC.h} }, TCLR = { x: 0, y: 0, w: ${TC.w}, h: ${TC.h} }
const PINK = 0xff5aa5, GLOW = 0xd2285f, CREAM = 0xffe2bd
const LN = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, PG = { color: GLOW, line_width: 6 }, PL = { color: PINK, line_width: 2 }
const TX = { x: 0, y: 2, text: '', text_size: 26, color: CREAM }
const KS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 2.5, 3.5, 4.5, 5.5, 6.5]
const DUR = 9000
let k = 10, span = Math.PI * 2, P = 900, done = 0, last = null, timer = null, t0 = 0
const pt = (i) => { const th = span * i / P, r = R * Math.cos(k * th); return [Math.round(O + r * Math.cos(th)), Math.round(O - r * Math.sin(th))] }
const formula = () => {
  const txt = 'r = a cos(' + k + 'θ)'
  let w = txt.length * 13, h = 34
  try { const m = ui.getTextLayout(txt, { text_size: 26, text_width: 400 }); if (m && m.width) { w = m.width; if (m.height) h = m.height } } catch (e) {}
  TX.text = txt; TX.x = Math.max(2, Math.round((${TC.w} - w) / 2)); TX.y = Math.max(0, Math.round((${TC.h} - h) / 2) - 1)   // centred on the measured text box
  K3.clear(TCLR); K3.drawText(TX)
}
const tick = () => {
  timer = null
  const prog = Math.min(1, (Date.now() - t0) / DUR), tgt = Math.floor(prog * P)
  try {
    if (tgt > done) {
      K1.setPaint(PG); K2.setPaint(PL)
      while (done < tgt) {
        done++; const p = pt(done)
        LN.x1 = last[0]; LN.y1 = last[1]; LN.x2 = p[0]; LN.y2 = p[1]
        LN.color = GLOW; K1.drawLine(LN); LN.color = PINK; K2.drawLine(LN); last = p
      }
    }
  } catch (e) { say('draw: ' + e); return }
  if (prog < 1) timer = setTimeout(tick, 40)
}
// pause / resume like the other canvas faces: a short absence carries on, a real wake-up (>= 8 s) draws a new rose
const WAKE_GAP = 8000
let pausedAt = 0, startedAt = 0
const stop = () => { if (timer) { try { clearTimeout(timer) } catch (e) {} timer = null } }
const start = () => {
  stop(); startedAt = Date.now()
  try {
    let n = k; while (n === k) n = KS[Math.floor(Math.random() * KS.length)]
    k = n; const half = k !== Math.floor(k)
    span = half ? Math.PI * 4 : (k % 2 ? Math.PI : Math.PI * 2); P = half ? 1800 : (k % 2 ? 450 : 900)   // where the curve closes
    K1.clear(CLR); K2.clear(CLR); done = 0; last = pt(0); formula()
    say('k ' + k)
  } catch (e) { say('start: ' + e); return }
  t0 = Date.now(); tick()
}
try { W.tap.addEventListener(ui.event.CLICK_UP, start) } catch (e) { say('tap: ' + e) }
const onPause = () => { if (Date.now() - startedAt < 1500) return; pausedAt = Date.now(); stop() }
const onResume = () => {
  const n = Date.now()
  if (n - startedAt < 1500) return
  if (n - pausedAt >= WAKE_GAP) { start(); return }
  t0 += n - pausedAt; if (done < P) tick()
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { pause_call: onPause, resume_call: onResume })
start()`;
const FONT = 'Outfit Regular';
const glyph = (size, color) => ({ font: FONT, size, weight: 400, fill: 'solid', color: color || '#ffffff' });
const kit = fs.readFileSync(__dirname + '/../../../.claude/skills/create-amazfit-watchface/examples/animated/kit.js', 'utf8');
const imgStep = (f, key, name, extra) => ({ script: `const im = new Image(); im.src = '${b64(f)}'; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0);
  const n = addProjectImage('${key}', c, {}).name; await loadAllImages(); const e = await addElement('IMG', { src: n }); Object.assign(e, { name: '${name}', src: n, x: 0, y: 0, show: 'normal' }, ${JSON.stringify(extra || {})}); return n` });
const steps = [
  { script: `project.appId = 2024152; await registerCustomFont({ name: 'outfit-400.ttf', family: '${FONT}', format: 'truetype', ext: '.ttf', dataBase64: '${fs.readFileSync(B + 'outfit-400.ttf').toString('base64')}' });
    await document.fonts.load('80px "${FONT}"'); return 1` },
  imgStep('scene.png', 'rc/scene.png', 'Grid, axes and title'),
  imgStep('scene_aod.png', 'rc/scene_aod.png', 'Axes and rose (always-on)', { show: 'aod' }),
  imgStep('still.png', 'rc/still.png', 'Rose k=10 (preview)', { previewOnly: true }),
  { script: `const B = [${JSON.stringify(RC)}, ${JSON.stringify(RC)}, ${JSON.stringify(TC)}], N = ['Rose glow', 'Rose line', 'Formula text'], AL = [95, 255, 255];
    for (let i = 0; i < 3; i++) { const b = B[i]; const e = await addElement('CANVAS', { x: b.x, y: b.y, w: b.w, h: b.h, show: 'normal', handle: 'k' + (i + 1) }); Object.assign(e, { x: b.x, y: b.y, alpha: AL[i], name: N[i] }) } return 3` },
  { preset: 'clock' },
  { script: `const t = await addElement('TEXT', { x: 0, y: 0, w: 390, h: 450, text: '', show: 'normal', handle: 'tap' }); Object.assign(t, { x: 0, y: 0, name: 'Tap for a new rose' }); return 1` },
  { edit: 'Hour', set: { show: 'both', zero: 1 }, glyph: glyph(88) },
  { edit: 'Colon', set: { show: 'both' }, glyph: glyph(88, '#ff5aa5') },
  { edit: 'Minute', set: { show: 'both', zero: 1 }, glyph: glyph(88) },
  { script: kit + `
park(['Hour', 'Colon', 'Minute'])
await seqRow(['Hour', 'Colon', 'Minute'], 195, 390, 12)
project.groups = project.groups || {}
project.groups.gCanvas = 'Canvas'; for (const n of ['Formula text', 'Rose line', 'Rose glow']) E(n).group = 'gCanvas'
const b = await inkBox(['Hour', 'Colon', 'Minute']); return JSON.stringify(b)` },
];
fs.writeFileSync(__dirname + '/recipe.json', JSON.stringify({ name: 'Rose Curve', device: 'bip-6', language: 'en-US', optimizePng: 'lossless',
  description: 'The rose curve r = a cos(kθ) in rose pink: every wake or tap the pen picks a new random k and draws the rose slowly, with the running formula in the box below it.',
  preview: 'preview.png', previewAod: 'preview-aod.png', save: 'project', out: 'out/rose-curve', userCode, steps }, null, 1));
console.log('recipe.json written');
