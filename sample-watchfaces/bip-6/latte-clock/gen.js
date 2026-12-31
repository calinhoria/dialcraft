// Latte Clock: the time is part of the coffee. The scene is one latte photo (swirls and the colon baked in); each of the four digit places is a
// small picture layer whose ten pictures are crops of the same photo with that digit poured in (GPT Image edits of the reference, assembled by
// assemble.py: 40 patches, neighbours overlap and crossfade). A few lines of code read the clock and swap a place's picture when its digit changes.
// Always-on: a native dim clock. Clock only, no other readings.   Run: python3 assemble.py && node gen.js && (repo root) face-cli recipe.json && node post.js
const fs = require('fs');
const D = __dirname + '/', B = D + 'build/';
const kit = fs.readFileSync(D + '../../../.claude/skills/create-amazfit-watchface/examples/animated/kit.js', 'utf8');
const G = JSON.parse(fs.readFileSync(B + 'geometry.json', 'utf8'));
const b64 = (f) => fs.readFileSync(B + f).toString('base64');
const PRE = [1, 0, 0, 9];                                  // the static look shows 10:09
const userCode = String.raw`
const POS = ${JSON.stringify(G.slots.map((s) => [s.x, s.y]))}, PRE = ${JSON.stringify(PRE)}
const PL = [W.p0, W.p1, W.p2, W.p3], LS = [F.p0, F.p1, F.p2, F.p3]
const M = { x: 0, y: 0, src: '' }
let cur = [PRE[0], PRE[1], PRE[2], PRE[3]], timer = null, startedAt = Date.now()
const upd = () => {
  const n = new Date(), h = n.getHours(), m = n.getMinutes(), d = [Math.floor(h / 10), h % 10, Math.floor(m / 10), m % 10]
  for (let i = 0; i < 4; i++) {
    if (d[i] === cur[i]) continue
    cur[i] = d[i]; M.x = POS[i][0]; M.y = POS[i][1]; M.src = LS[i][(d[i] - PRE[i] + 10) % 10]     // the pictures of a place are listed from its starting digit
    PL[i].setProperty(ui.prop.MORE, M)
  }
}
const stop = () => { if (timer) { try { clearTimeout(timer) } catch (e) {} timer = null } }
const tick = () => { timer = null; try { upd() } catch (e) {} timer = setTimeout(tick, 1000) }
const onPause = () => { if (Date.now() - startedAt < 1500) return; stop() }
const onResume = () => { if (Date.now() - startedAt < 1500) return; stop(); tick() }
ui.createWidget(ui.widget.WIDGET_DELEGATE, { pause_call: onPause, resume_call: onResume })
tick()`;
const loadImg = `const loadB64 = async (s) => { const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode(); const c = mk(im.width, im.height); c.getContext('2d').drawImage(im, 0, 0); return c }
const addPic = async (name, s) => addProjectImage(name, await loadB64(s), {}).name`;
const steps = [
  { script: kit + loadImg + `
const sc = await addPic('lb/scene.png', '${b64('scene-colon.png')}')
let e = await addElement('IMG', { src: sc }); Object.assign(e, { name: 'Latte (swirls, colon)', src: sc, x: 0, y: 0, show: 'normal' })
const SL = ${JSON.stringify(G.slots)}, PRE = ${JSON.stringify(PRE)}
for (let p = 0; p < 4; p++) {
  const names = []
  for (let k = 0; k < 10; k++) { const d = (PRE[p] + k) % 10; names.push(await addPic('lb/p' + p + '_' + d + '.png', (JSON.parse(globalThis.__B64 || '{}'))['p' + p + '_' + d] || '')) }
  return 'x'
}` },
];
// the 40 patches go in through one generated step each slot (kept out of a single huge script)
steps.length = 0;
steps.push({ script: kit + loadImg + `
const sc = await addPic('lb/scene.png', '${b64('scene-colon.png')}')
const e0 = await addElement('IMG', { src: sc }); Object.assign(e0, { name: 'Latte (swirls, colon)', src: sc, x: 0, y: 0, show: 'normal' })
globalThis.LBN = sc; return sc` });
for (let p = 0; p < 4; p++) {
  const list = []; for (let k = 0; k < 10; k++) list.push((PRE[p] + k) % 10);
  const s = G.slots[p];
  steps.push({ script: kit + loadImg + `
const names = []; ${list.map((d) => `names.push(await addPic('lb/p${p}_${d}.png', '${b64(`p${p}_${d}.png`)}'))`).join('; ')}
const e = await addElement('IMG', { src: names[0] }); Object.assign(e, { name: 'Digit ${p + 1}', src: names[0], images: names, handle: 'p${p}', x: ${s.x}, y: ${s.y}, show: 'normal' }); return names.length` });
}
steps.push({ script: kit + loadImg + `
const dim = []; ${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => `dim.push(await addPic('lb/dim${i}.png', '${b64(`dim${i}.png`)}'))`).join('; ')}
const col = await addPic('lb/colon-dim.png', '${b64('colon-dim.png')}')
const mkT = async (name, part) => { const t = await addElement('IMG_TIME', { part, images: dim, zero: 1, space: 2 }); Object.assign(t, { name, part, images: dim, zero: 1, space: 2, show: 'aod', x: 20, y: 100 }); return t }
await mkT('Hour AOD', 'hour'); const c = await addElement('IMG', { src: col }); Object.assign(c, { name: 'Colon AOD', src: col, show: 'aod', x: 180, y: 200 }); await mkT('Minute AOD', 'minute')
await loadAllImages(); await seqRow(['Hour AOD', 'Colon AOD', 'Minute AOD'], 195, 225, 6, 'aod')
project.groups = project.groups || {}
project.groups.gDig = 'Digits (coffee)'; for (const n of ['Digit 1', 'Digit 2', 'Digit 3', 'Digit 4']) E(n).group = 'gDig'
project.groups.gAod = 'Always-on clock'; for (const n of ['Hour AOD', 'Colon AOD', 'Minute AOD']) E(n).group = 'gAod'
return 'ok'` });
fs.writeFileSync(D + 'recipe.json', JSON.stringify({ name: 'Latte Clock', device: 'bip-6', language: 'en-US', optimizePng: 'lossless',
  description: 'The time poured into the coffee: each digit is part of the latte photo, foam, halo and swirls in one picture. Clock only, with a dim always-on clock.',
  preview: 'preview.png', previewAod: 'preview-aod.png', save: 'project', out: 'out/latte-clock', userCode, steps }, null, 1));
console.log('recipe.json written', steps.length, 'steps');
