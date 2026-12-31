// Toy Train: a side-scrolling toy world; the camera follows the train. Layers (bottom to top): sky + lawn, cloud toys, far hills + toys, mid hills / trees + toys,
// fence + toys, track, train, wheels, smoke, native digits on the wagons, front grass + toys, a tap layer. All scrolling is scene.userjs (the face's code).
// Wheels: angle 1 (a non-zero start angle, as Fortune Wheel / Concentric) and center_x/center_y = HALF the picture, counted from the picture's own corner
// (measured on the Bip 6 with five test discs: the screen-coordinate form swings the picture away). Tin and wood trains / wheels are separate layers; the tap shows one set.
// Run: python3 build_assets.py && node gen.js && (repo root) face-cli recipe.json && node post.js        FGDEBUG=1 node gen.js -> test build with a loop-rate readout
const fs = require('fs');
const D = __dirname + '/', B = D + 'build/';
const kit = fs.readFileSync(D + '../../../.claude/skills/create-amazfit-watchface/examples/animated/kit.js', 'utf8') + '\n';
const { G, geo } = require('./layout.js');
const b64 = (f) => fs.readFileSync(B + f).toString('base64');
const scene = fs.readFileSync(D + 'scene.userjs', 'utf8').replace('/*GEO*/null', JSON.stringify(G)).replace('/*DEBUG*/false', process.env.FGDEBUG ? 'true' : 'false');
const userCode = '{\n' + scene + '\n}';
const userImports = "import * as sen from '@zos/sensor'\nimport { readFileSync, writeFileSync } from '@zos/fs'";
const POOL = { sky: 8, far: 8, mid: 9, fence: 10, front: 10 };
// the static look (editor preview, store thumbnail, first frame): a few toys placed by hand; the code moves them at once
const PRE = { sky: [[0, 215, 62], [3, 40, 122], [1, 290, 40]], far: [[0, 20, 140], [3, 250, 140]], mid: [[0, 40, 160], [5, 270, 160], [6, 160, 190]], fence: [[7, 110, 250], [1, 300, 250]], front: [[0, 12, 372], [3, 150, 376], [5, 300, 376]] };
const loadImg = `const loadB64 = async (s) => { const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode(); const c = mk(im.width, im.height); c.getContext('2d').drawImage(im, 0, 0); return c }
const addPic = async (name, s) => addProjectImage(name, await loadB64(s), {}).name
const imgEl = async (name, src, x, y, o) => { const e = await addElement('IMG', { src }); Object.assign(e, { name, src, x, y, show: 'normal' }, o || {}); return e }
`;
const pic = (n) => `await addPic('tt/${n}', '${b64(n)}')`;
const steps = [];
// 1. sky + lawn
steps.push({ script: kit + loadImg + `project.appId = 2024180; globalThis.TT = {}; const sk = ${pic('sky.png')}; await imgEl('Sky and lawn', sk, 0, 0); return 1` });
// 2. cloud toys, then each strip layer: B first (below), A on top (the static look shows A), then its toys
const slot = (id, s) => {
  const pre = PRE[id][s], n = POOL[id], list = []; for (let k = 0; k < n; k++) list.push(`toy-${id}-${k}.png`); list.push('blank.png');
  const shown = pre ? pre[0] : n, order = [shown].concat(list.map((_, i) => i).filter((i) => i !== shown));       // the editor shows the FIRST picture: the intended one goes first, the code finds pictures by name
  return `{ const names = []; ${order.map((i) => `names.push(${pic(list[i])})`).join('; ')}
  const e = await imgEl('${id} toy ${s + 1}', names[0], ${pre ? pre[1] : 0}, ${pre ? pre[2] : 0}, { images: names, handle: '${id}t${s}' }) }`;
};
const toys = (id) => { let out = ''; for (let s = 0; s < 3; s++) out += slot(id, s) + '\n'; return out; };
const stripStep = (nm, y) => `${[1, 0].map((k) => `await imgEl('${nm} ${k ? 'B' : 'A'}', ${pic(nm === 'track' ? `track-${k}.png` : `strip-${nm}-${k}.png`)}, 0, ${y}, { handle: '${nm}${k}' })`).join('\n')}`;
steps.push({ script: kit + loadImg + toys('sky') + 'return 1' });
for (const nm of ['far', 'mid', 'fence']) {
  steps.push({ script: kit + loadImg + stripStep(nm, G[nm].y) + '\n' + toys(nm) + 'return 1' });
}
steps.push({ script: kit + loadImg + stripStep('track', G.track.y) + '\nreturn 1' });
// 3. train (two themes), wheels (two themes each), smoke
steps.push({ script: kit + loadImg + `
await imgEl('Train wood', ${pic('train-wood.png')}, ${G.train.x}, ${G.train.y}, { handle: 'trainw' })
await imgEl('Train', ${pic('train-tin.png')}, ${G.train.x}, ${G.train.y}, { handle: 'train' })
${G.wheels.map((w, i) => ['wood', 'tin'].map((th) => `await imgEl('Wheel ${i + 1}${th === 'wood' ? ' wood' : ''}', ${pic(`wheel-${th}-${i}.png`)}, ${w[0]}, ${w[1]}, { handle: '${th === 'tin' ? 'wh' : 'wk'}${i}', angle: 1, centerX: ${w[2] / 2}, centerY: ${w[2] / 2} })`).join('\n')).join('\n')}
${[0, 1, 2].map((i) => { const ord = [i + 1].concat([0, 1, 2, 3].filter((k) => k !== i + 1)); return `{ const ss = [${ord.map((k) => pic(`smoke-${k}.png`)).join(', ')}]; await imgEl('Smoke ${i + 1}', ss[0], ${G.chim[0] - 23 - i * 12}, ${G.chim[1] - 29 - i * 22}, { images: ss, handle: 'sm${i}' }) }`; }).join('\n')}
return 1` });
// 4. native digits on the wagons (hour, colon, minute) + dim always-on clock

steps.push({ script: kit + loadImg + `
const norm = [${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => pic(`d${i}.png`)).join(', ')}]
const dm = [${[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => pic(`dim${i}.png`)).join(', ')}]
const col = ${pic('colon.png')}, cold = ${pic('colon-dim.png')}
const mkT = async (name, part, imgs, show, x, y, sp) => { const t = await addElement('IMG_TIME', { part, images: imgs, zero: 1, space: sp }); Object.assign(t, { name, part, images: imgs, zero: 1, space: sp, show, x, y, alignH: 'LEFT' }); return t }
await mkT('Hour', 'hour', norm, 'normal', 13, 243, -2); await imgEl('Colon', col, 129, 243); await mkT('Minute', 'minute', norm, 'normal', 158, 243, 3)
await mkT('Hour AOD', 'hour', dm, 'aod', 20, 100, 2); await imgEl('Colon AOD', cold, 180, 200, { show: 'aod' }); await mkT('Minute AOD', 'minute', dm, 'aod', 200, 100, 2)
await loadAllImages(); await seqRow(['Hour AOD', 'Colon AOD', 'Minute AOD'], 195, 225, 6, 'aod')
return 1` });
if (process.env.DIAG) {
  const X = (i) => 8 + 78 * i, Y = 60, cfg = [
    `centerX: ${X(0) + 35}, centerY: ${Y + 35}`,                       // 1: centre as screen coordinates (the form that swings)
    `centerX: 35, centerY: 35`,                                          // 2: centre counted from the picture's corner
    `centerX: 35, centerY: 35, posX: 35, posY: 35`,                      // 3: both, relative
    `posX: 35, posY: 35`,                                                // 4: the rotation point only
    `centerX: ${X(4) + 35}, centerY: ${Y + 35}, posX: 35, posY: 35`,     // 5: screen centre + rotation point
  ];
  steps.push({ script: kit + loadImg + `
const dp = ${pic('diag.png')}
${cfg.map((c, i) => `await imgEl('Diag ${i + 1}', dp, ${X(i)}, ${Y}, { handle: 'dg${i}', angle: 1, ${c} })`).join('\n')}
return 1` });
}
// 5. front grass + toys, the tap layer, groups
steps.push({ script: kit + loadImg + stripStep('front', G.front.y) + '\n' + toys('front') + `
const t = await addElement('TEXT', { x: 0, y: 0, w: 390, h: 450, text: '', show: 'normal', handle: 'tap' }); Object.assign(t, { x: 0, y: 0, name: 'Tap the train: tin / wood' })
project.groups = project.groups || {}
const grp = (key, label, names) => { project.groups[key] = label; for (const n of names) { const e = E(n); if (e) e.group = key } }
grp('gSky', 'Sky toys', ['sky toy 1', 'sky toy 2', 'sky toy 3']); grp('gFar', 'Far hills', ['far B', 'far A', 'far toy 1', 'far toy 2', 'far toy 3']); grp('gMid', 'Mid hills', ['mid B', 'mid A', 'mid toy 1', 'mid toy 2', 'mid toy 3'])
grp('gFence', 'Fence', ['fence B', 'fence A', 'fence toy 1', 'fence toy 2', 'fence toy 3']); grp('gTrack', 'Track', ['track B', 'track A'])
grp('gTrain', 'Train', ['Train', 'Train wood'].concat([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((i) => 'Wheel ' + i)).concat([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((i) => 'Wheel ' + i + ' wood')).concat(['Smoke 1', 'Smoke 2', 'Smoke 3'])); grp('gClock', 'Clock', ['Hour', 'Colon', 'Minute']); grp('gAod', 'Always-on clock', ['Hour AOD', 'Colon AOD', 'Minute AOD'])
grp('gFront', 'Front grass', ['front B', 'front A', 'front toy 1', 'front toy 2', 'front toy 3'])
return 1` });
fs.writeFileSync(D + 'recipe.json', JSON.stringify({ name: 'Toy Train', device: 'bip-6', language: 'en-US', optimizePng: 'lossless',
  description: 'A toy steam train carries the time while the camera follows it and a toy world scrolls past in layers: toys of every kind appear at random, the wheels turn, the smoke rises and a tilt of the wrist moves the view. Tap the train to switch between the tin and the wooden toy.',
  preview: 'preview.png', previewAod: 'preview-aod.png', save: 'project', out: 'out/toy-train', userImports, userCode, steps }, null, 1));
console.log('recipe.json written', steps.length, 'steps', Math.round(fs.statSync(D + 'recipe.json').size / 1024), 'KB');
