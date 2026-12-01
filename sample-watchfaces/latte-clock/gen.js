// Latte Clock: a simple, native clock. The scene is the user's reference latte (swirls, no digits); the time is ten hand-poured foam digits
// (GPT Image, keyed and cut to equal cells) used as a native digit set, so it is always correct and costs nothing. Date on top, steps / heart / battery below.
// Always-on: the same digits at half brightness on black. Run: python3 build_assets.py && node gen.js && (repo root) face-cli recipe.json && node post.js
const fs = require('fs');
const D = __dirname + '/', B = D + 'build/';
const kit = fs.readFileSync(D + '../../.claude/skills/create-amazfit-watchface/examples/animated/kit.js', 'utf8');
const G = JSON.parse(fs.readFileSync(B + 'geometry.json', 'utf8'));
const b64 = (f) => fs.readFileSync(B + f).toString('base64');
const FONT = 'Patrick Hand Regular', INK = '#f6ecdc', CY = 225;
const glyph = (size, color) => ({ font: FONT, size, weight: 400, fill: 'solid', color: color || INK, borderColor: '#2b1407', borderWidth: 3 });
const pics = [];
for (let i = 0; i < 10; i++) pics.push(['d' + i, `d${i}.png`], ['dim' + i, `dim${i}.png`]);
pics.push(['colon', 'colon.png'], ['colon-dim', 'colon-dim.png'], ['scene', 'scene.png']);
const loadImg = `const loadB64 = async (s) => { const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode(); const c = mk(im.width, im.height); c.getContext('2d').drawImage(im, 0, 0); return c }
const addPic = async (name, s) => addProjectImage(name, await loadB64(s), {}).name`;
const steps = [
  { script: `project.appId = 2024170; await registerCustomFont({ name: 'patrick-hand-400.ttf', family: '${FONT}', format: 'truetype', ext: '.ttf', dataBase64: '${b64('patrick-hand-400.ttf')}' });
    await document.fonts.load('80px "${FONT}"'); return 1` },
  { script: kit + loadImg + `
const P = {}; ${pics.map(([k, f]) => `P['${k}'] = await addPic('lc/${k}.png', '${b64(f)}')`).join('\n')}
globalThis.LC = P
const e = await addElement('IMG', { src: P.scene }); Object.assign(e, { name: 'Latte (swirls)', src: P.scene, x: 0, y: 0, show: 'normal' })
const ds = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], norm = ds.map((i) => P['d' + i]), dm = ds.map((i) => P['dim' + i])
const mkT = async (name, part, imgs, show) => { const t = await addElement('IMG_TIME', { part, images: imgs, zero: 1, space: 2 }); Object.assign(t, { name, part, images: imgs, zero: 1, space: 2, show, x: 20, y: 100 }); return t }
await mkT('Hour', 'hour', norm, 'normal'); const c = await addElement('IMG', { src: P.colon }); Object.assign(c, { name: 'Colon', src: P.colon, show: 'normal', x: 180, y: 200 }); await mkT('Minute', 'minute', norm, 'normal')
await mkT('Hour AOD', 'hour', dm, 'aod'); const ca = await addElement('IMG', { src: P['colon-dim'] }); Object.assign(ca, { name: 'Colon AOD', src: P['colon-dim'], show: 'aod', x: 180, y: 200 }); await mkT('Minute AOD', 'minute', dm, 'aod')
await loadAllImages(); return 'ok'` },
  { preset: 'weekday' }, { preset: 'day' }, { preset: 'steps' }, { preset: 'hr' }, { preset: 'battery' },
  { edit: 'Weekday', set: { show: 'normal' }, glyph: glyph(36) }, { edit: 'Day', set: { show: 'normal' }, glyph: glyph(36) },
  { edit: 'Steps', set: { show: 'normal', unit: '', hSpace: -5 }, glyph: glyph(32) }, { edit: 'Heart rate', set: { show: 'normal', unit: '', hSpace: -5 }, glyph: glyph(32) }, { edit: 'Battery', set: { show: 'normal', hSpace: -5 }, glyph: glyph(32) },
  { script: kit + `
const wd = E('Weekday'); wd.labelAlign = 'right'; rerenderGlyphLayers(); await loadAllImages()
park(['Weekday', 'Day']); await dateRow(195, 71, 10)
// the clock: hour, colon, minute with equal ink gaps, centred
await seqRow(['Hour', 'Colon', 'Minute'], 195, ${CY}, 6)
await seqRow(['Hour AOD', 'Colon AOD', 'Minute AOD'], 195, 225, 6, 'aod')
// readings: icon + value, one row
const CYR = 379, IS = 30, COL = '${INK}'
park(['Steps', 'Heart rate', 'Battery'])
await chipL('Steps', 'steps', 25, CYR, IS, COL, false, 8)
await chipL('Heart rate', 'heart', 157, CYR, IS, COL, false, 8)
await chipL('Battery', 'bolt', 264, CYR, IS, COL, false, 8)
await chipRow([['Steps', 'Steps icon'], ['Heart rate', 'Heart rate icon'], ['Battery', 'Battery icon']], 195, 22)
project.groups = project.groups || {}
project.groups.gClock = 'Clock'; for (const n of ['Hour', 'Colon', 'Minute']) E(n).group = 'gClock'
project.groups.gAod = 'Always-on clock'; for (const n of ['Hour AOD', 'Colon AOD', 'Minute AOD']) E(n).group = 'gAod'
project.groups.gDate = 'Date'; for (const n of ['Weekday', 'Day']) E(n).group = 'gDate'
project.groups.gRead = 'Readings'; for (const n of ['Steps', 'Steps icon', 'Heart rate', 'Heart rate icon', 'Battery', 'Battery icon']) E(n).group = 'gRead'
return 'laid out'` },
];
fs.writeFileSync(D + 'recipe.json', JSON.stringify({ name: 'Latte Clock', device: 'bip-6', language: 'en-US', optimizePng: 'lossless',
  description: 'The time as hand-poured latte-art foam on a swirled cup of coffee; date on top, steps, heart rate and battery below, and a dim always-on clock.',
  preview: 'preview.png', previewAod: 'preview-aod.png', save: 'project', out: 'out/latte-clock', steps }, null, 1));
console.log('recipe.json written', steps.length, 'steps');
