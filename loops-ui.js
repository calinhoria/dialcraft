/* Living backgrounds in the editor (layer kind LOOP): the files of the project, the moving preview and the rows in Properties. Loaded before renderer.js. */
/* global META, API, project, elements, newElement, uniqName, dev, elBox, put, imgFor, imgMeta, addProjectImage, loadImageEl, imgCache, imageUseCount, loadImgEl, composeFit, ctlSelect, ctlButton, ctlCheck, mkEl,
   propNote, pushHistory, refreshPanels, render, scheduleCode, status, exportRender, gifTick, sceneMode, setDirty, selectOnly */
const projectLoops = new Map();   // file name -> { name, dataBase64, bytes, set, still: blob url or '' }
let loopLib = null;               // the watch's own decoder (core/loops/loop-decoder.js)
let loopClock = 0;                // seconds the live preview has run
const loopRuns = new Map();       // "<layer id>|<live, gif or still>" -> a decoder and what it has drawn

function registerLoop(name, dataBase64) {
  const bin = atob(dataBase64), bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  loopLib = loopLib || new Function(META.loopCode)();
  const len = loopLib.headOf(bytes.slice(0, 8).buffer), set = loopLib.textOf(bytes.slice(8, 8 + len).buffer);
  if (set.v !== 1) throw new Error('this file needs a newer Dialcraft');
  const rec = { name, dataBase64, bytes, set, start: 8 + len, still: set.still ? URL.createObjectURL(new Blob([bytes.slice(bytes.length - set.still)])) : '' };
  const old = projectLoops.get(name);
  if (old && old.still) URL.revokeObjectURL(old.still);
  projectLoops.set(name, rec);
  for (const k of [...loopRuns.keys()]) if (loopRuns.get(k).rec === old) loopRuns.delete(k);
  return rec;
}
function resetLoops(list) {
  for (const r of projectLoops.values()) if (r.still) URL.revokeObjectURL(r.still);
  projectLoops.clear(); loopRuns.clear();
  for (const l of list || []) { try { registerLoop(l.name, l.dataBase64); } catch (e) { status(`${l.name}: ${e.message || e}`, true); } }
}
/** The files a save, an export or an install takes along. */
function loopRecords() {
  const used = new Set(elements().filter((e) => e.kind === 'LOOP' && e.loop).map((e) => e.loop));
  return [...projectLoops.values()].filter((r) => used.has(r.name)).map((r) => ({ name: r.name, dataBase64: r.dataBase64 }));
}
/** The still picture of a layer is named after what it shows, so the same name is always the same picture. */
function loopStillName(e) { return `living_${String(e.loop).replace(/\.loop$/i, '')}_${Math.max(1, Math.round(+e.w))}x${Math.max(1, Math.round(+e.h))}.png`; }
function loopStillOk(e) { const r = projectLoops.get(e.loop); return !r || (r.still ? e.src === loopStillName(e) && !!imgMeta(e.src) : !e.src); }
/** The still picture of the file in the size of the layer, as a picture of the project: the watch draws a picture only at its own size. */
async function fitLoopStill(e) {
  const rec = projectLoops.get(e.loop);
  if (!rec) return;
  if (!rec.still) { e.src = ''; return; }
  const name = loopStillName(e);
  if (!imgMeta(name)) {
    const im = await loadImgEl(rec.still);
    if (!im || projectLoops.get(e.loop) !== rec || loopStillName(e) !== name) return;
    addProjectImage(name, composeFit(im, 'cover', 0.5, 0.5, Math.max(1, Math.round(+e.w)), Math.max(1, Math.round(+e.h))));
    const el = await loadImageEl(imgMeta(name));
    if (el) imgCache.set(name, el);
  }
  e.src = name;
  const used = new Set(elements().filter((x) => x.kind === 'LOOP').map((x) => x.src));   // the ones of other sizes and files
  project.images = project.images.filter((i) => !/^living_.*_\d+x\d+\.png$/.test(i.name) || used.has(i.name) || imageUseCount(i.name));
}
const loopFits = new Map();
function loopStillSoon(e) {
  if (loopFits.has(e.id) || loopStillOk(e)) return;
  loopFits.set(e.id, setTimeout(async () => { try { if (!loopStillOk(e)) await fitLoopStill(e); } finally { loopFits.delete(e.id); } render(); scheduleCode(); }, 250));
}
/** Before a save or an export: every still picture has the size its layer has now. */
async function settleLoops() { for (const e of elements()) if (e.kind === 'LOOP' && e.loop && !loopStillOk(e)) await fitLoopStill(e); }

const loopCss = new Map();
/** A canvas of the watch has 16 steps of red, green and blue (seen on a Bip Max), so the preview has them too. */
function cssOf(n) { let s = loopCss.get(n); if (!s) { if (loopCss.size > 8000) loopCss.clear(); s = '#' + (n & 0xffffff).toString(16).padStart(6, '0').replace(/(.)./g, '$1'); loopCss.set(n, s); } return s; }
/** The few calls of a watch canvas that the decoder uses, on a canvas of the page. */
function watchCanvas(w, h) {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const g = cv.getContext('2d');
  return {
    cv,
    drawRect(p) { g.fillStyle = cssOf(p.color); g.fillRect(p.x1, p.y1, p.x2 - p.x1 + 1, p.y2 - p.y1 + 1); },
    drawCircle(p) { g.fillStyle = cssOf(p.color); g.beginPath(); g.arc(p.center_x + 0.5, p.center_y + 0.5, p.radius + 0.3, 0, 6.2832); g.fill(); },
    clear(p) { g.clearRect(p.x, p.y, p.w, p.h); },
  };
}
function loopRun(e, how, w, h) {
  const rec = projectLoops.get(e.loop);
  if (!rec) return null;
  const key = `${e.id}|${how}`, sig = [e.loop, w, h, e.speed, e.colour, e.extras].join('|');
  let r = loopRuns.get(key);
  if (r && r.sig === sig && r.rec === rec) return r;
  // the live one is by chance as on the watch; a recording and a preview picture come out the same every time
  let seed = 11;
  const rnd = how === 'live' ? Math.random : () => ((seed = (Math.imul(seed, 1103515245) + 12345) >>> 0) >>> 8) / 16777216;
  const size = { w, h }, set = rec.set, file = { read(buf, at, len) { new Uint8Array(buf, 0, len).set(rec.bytes.subarray(at, at + len)); return buf; } };
  const base = set.n ? watchCanvas(w, h) : null, kinds = set.drops || (e.extras !== false && set.sparks ? [set.sparks] : null), top = kinds ? watchCanvas(w, h) : null;
  const loop = loopLib.createLoop(file, set, rec.start, base, size, rnd, { speed: +e.speed || 1, colour: +e.colour });
  const drops = top ? loopLib.createDrops(top, loopLib.kindsFor(kinds, size), size, rnd, loopLib.glowOf(set.glow || [0xffffff, 0x888888])) : null;
  loop.begin();
  r = { sig, rec, loop, drops, base, top, t: how === 'live' ? loopClock : 0, from: how === 'live' ? loopClock : 0 };
  loopRuns.set(key, r);
  return r;
}
function loopTo(r, t) {
  if (t < r.t - 1) return;
  for (let n = 0; r.t <= t && n < 2000; n++) { const ms = r.loop.step(); if (r.drops) r.drops.step(Math.min(0.1, ms / 1000)); r.t += ms / 1000; }
}
function drawLoopLayer(c, e) {
  const b = elBox(e), w = Math.max(1, Math.round(b.w)), h = Math.max(1, Math.round(b.h)), im = imgFor(e.src);
  if (im) c.drawImage(im, b.x, b.y, w, h);
  loopStillSoon(e);
  if (sceneMode !== 'normal') return;   // a canvas shows nothing on the always-on screen: the still picture is all there is
  const how = !exportRender ? 'live' : gifTick === null ? 'still' : 'gif', r = loopRun(e, how, w, h);
  if (!r) return;
  if (how === 'gif' && gifTick / 30 < r.t - 1) { loopRuns.delete(`${e.id}|gif`); return drawLoopLayer(c, e); }
  if (how === 'live' && r.loop.over && !r.rest) r.rest = loopClock + 2;   // plays once on the watch; here it comes again after a rest, to be seen
  if (how === 'live' && r.rest && loopClock > r.rest) { r.rest = 0; r.loop.begin(); }
  if (how === 'live' && loopClock - r.t > 0.5) r.t = loopClock;
  loopTo(r, how === 'live' ? loopClock : how === 'gif' ? gifTick / 30 : 2.5);
  if (r.base) c.drawImage(r.base.cv, b.x, b.y);
  if (r.top) c.drawImage(r.top.cv, b.x, b.y);
}
/** Is a living background on the preview now? Then the page redraws all the time. */
function loopsMove() { return elements().some((e) => e.kind === 'LOOP' && e.loop && e.visible !== false && e.show !== 'aod'); }

// ---- the layer ----
/** Puts a file on the face: into the layer given, or the living background there is, or a new layer behind everything but a plain full-screen colour. */
async function useLoop(name, label, layer) {
  const d = dev();
  pushHistory();
  let e = layer || elements().find((x) => x.kind === 'LOOP');
  const fresh = !e;
  if (fresh) {
    e = newElement('LOOP', { x: 0, y: 0, w: d.w, h: d.h, show: 'normal' });
    let at = 0;
    while (at < project.elements.length && project.elements[at].kind === 'FILL_RECT' && +project.elements[at].w >= d.w && +project.elements[at].h >= d.h) at++;
    project.elements.splice(at, 0, e);
  }
  if (!e.loop && !fresh) Object.assign(e, { x: 0, y: 0, w: d.w, h: d.h });   // added from the Add menu: its first background fills the screen
  e.loop = name; e.colour = -1; e.speed = 1; e.extras = true;
  e.name = uniqName(label, new Set(elements().filter((x) => x !== e).map((x) => x.name)));
  await fitLoopStill(e);
  selectOnly(e);
  setDirty(true); refreshPanels(); render(); scheduleCode();
  status(fresh ? `Added “${label}” behind the other layers.` : `The living background is now “${label}”.`);
  return e;
}
async function loopPreset(id, layer) {
  const p = (META.loopPresets || []).find((x) => x.id === id), b64 = p && await API.loopPreset(id);
  if (!b64) throw new Error('that background is not in this Dialcraft');
  if (!projectLoops.has(`${id}.loop`)) registerLoop(`${id}.loop`, b64);
  return useLoop(`${id}.loop`, p.label, layer);
}
function freeLoopName(file) {
  const stem = String(file).replace(/\.\w+$/, '').replace(/[^\w-]+/g, '_').toLowerCase().slice(0, 40) || 'background';
  let name = `${stem}.loop`;
  for (let n = 2; projectLoops.has(name) || (META.loopPresets || []).some((p) => `${p.id}.loop` === name); n++) name = `${stem}_${n}.loop`;
  return name;
}
function b64Of(bytes) { let s = ''; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768)); return btoa(s); }
async function openLoopFile(file, layer) {
  if (!/\.loop$/i.test(file.name)) return importClip(file, layer);
  const name = freeLoopName(file.name), rec = registerLoop(name, b64Of(new Uint8Array(await file.arrayBuffer())));
  return useLoop(name, rec.set.label || name.replace(/\.loop$/, ''), layer);
}
function pickLoopFile(layer) {
  const inp = document.createElement('input');
  inp.type = 'file'; inp.accept = '.loop,.gif,.webp,.mp4,.m4v,.mov,.webm';
  inp.onchange = async () => { const f = inp.files[0]; if (f) { try { await openLoopFile(f, layer); } catch (e) { status(`${f.name}: ${e.message || e}`, true); } } };
  inp.click();
}
/** Size of the movie and its rectangles in a picture on average. */
function loopFacts(rec) {
  const s = rec.set, all = s.n.reduce((a, b) => a + b, 0), bytes = rec.bytes.length - (s.still || 0), movie = bytes - rec.start - s.colours * 1024 - (all + 2) * 4;
  return `${Math.round(bytes / 1024)} KB, about ${Math.round((movie / all - 2) / 4)} rectangles a picture`;
}
function loopRows(frag, add, e) {
  const rec = projectLoops.get(e.loop), presets = META.loopPresets || [], own = [...projectLoops.keys()].filter((n) => !presets.some((p) => `${p.id}.loop` === n));
  add('Background', ctlSelect(e.loop || '', [...(e.loop ? [] : [{ value: '', label: '— pick one —' }]), ...presets.map((p) => ({ value: `${p.id}.loop`, label: p.label })), ...own.map((n) => ({ value: n, label: projectLoops.get(n).set.label || n }))], async (v) => {
    const p = presets.find((x) => `${x.id}.loop` === v);
    try { if (p) await loopPreset(p.id, e); else if (v) await useLoop(v, projectLoops.get(v).set.label || v, e); } catch (err) { status(String(err.message || err), true); }
  }), 'What moves behind the face. Its parts follow each other by chance, so it never repeats the same way');
  add('Own clip', ctlButton('Import…', 'A short video (MP4, WebM), an animated GIF or WebP, or a .loop file', () => pickLoopFile(e)));
  if (rec && rec.set.colours > 1) {
    add('Colours', ctlSelect(String(e.colour ?? -1), [{ value: '-1', label: rec.set.recolour ? 'By chance, new ones each time' : 'As drawn' }, ...Array.from({ length: rec.set.colours }, (_, i) => ({ value: String(i), label: `Set ${i + 1}` }))], (v) => { e.colour = +v; }));
  }
  const sp = document.createElement('input');
  sp.type = 'range'; sp.min = 0.4; sp.max = 1.25; sp.step = 0.05; sp.value = +e.speed || 1;
  sp.onchange = () => { pushHistory(); e.speed = +sp.value; render(); scheduleCode(); };
  add('Speed', sp, 'Slower is easier on the watch; the movement also varies a little by itself');
  if (rec && rec.set.sparks) add('Sparks', ctlCheck(e, 'extras'), 'Small lights that rise by chance, drawn live');
  const mb = rec ? (rec.bytes.length - (rec.set.still || 0)) / 1024 : 0;
  frag.appendChild(propNote(rec
    ? `${mb < 1 ? 'Settings only: the watch draws every flake and drop itself.' : `${rec.set.once ? 'Plays once each time the watch wakes up, then rests on its last picture (here it repeats). ' : ''}${loopFacts(rec)}, about ${Math.round(rec.set.fps * (+e.speed || 1))} pictures a second.`} On the always-on screen only the still picture can show: set “Show in” to Both for that, or leave it black.`
    : 'The file of this background is missing from the project: pick one above.'));
}

// ---- own clips: a video or an animated picture becomes a .loop file, all in the app ----
const LW = 432, LH = 240, LRECTS = 250, LAHEAD = 10;   // the grid, rectangles a picture unless asked otherwise, pictures the encoder looks ahead
/** Milliseconds of a picture on the watch: for the screen, and for every rectangle. Measured on a Bip Max (197, 229 and 279 rectangles) and, less surely, a Bip 6. */
const LOOP_COST = { 'bip-max': [10, 0.1], 'bip-6': [16, 0.23] };
/** Pictures a second that many rectangles leave time for: a tenth for the varying speed and a quarter for everything else the face does; never over 24. */
function loopFps(rects, target = project && project.device) { const [base, each] = LOOP_COST[target] || LOOP_COST['bip-max']; return Math.max(3, Math.min(24, Math.floor(1000 / (1.1 * 1.25 * (base + each * rects))))); }
const LOOP_EXTRAS = {
  snow: { drops: [{ n: 26, size: [1, 1.9], vx: [-6, 6], vy: [22, 60], sway: 5, wind: 34, colours: [0x8a9bb0, 0xffffff] }, { n: 8, size: [2.2, 3.6], vx: [-8, 8], vy: [60, 95], sway: 8, wind: 34, colours: [0xffffff] }] },
  rain: { drops: [{ n: 26, size: [1, 1.9], long: 16, vx: [-4, 4], vy: [520, 700], wind: 40, colours: [0x6f8494, 0xc8d8e4] }] },
  sparks: { sparks: { n: 10, x: [60, 372], y: [380, 514], size: [1, 2.4], vx: [-14, 14], vy: [-140, -60], sway: 9, life: [1.2, 3] }, glow: [0xffd257, 0xe8520f] },
};
/** Ways to hide that a canvas shows 16 steps of every colour, all done by the encoder: see rects.c. */
const LOOP_SMOOTH = { none: {}, blend: { DIF: '3:1', EC: '.7' }, lines: { LINES: '4' } };
/** One run of the encoder in a thread of its own. files: name -> bytes; gives the bytes of the file asked for. */
function encoderRun(code, tool, env, args, files, want) {
  const body = `${code[tool]}
self.onmessage = async (ev) => {
  const { env, args, files, want } = ev.data;
  try {
    const M = await make_${tool}({ preRun: [(m) => { Object.assign(m.ENV, env); for (const k of Object.keys(files)) m.FS.writeFile(k, files[k]); }] });
    const r = M.callMain(args);
    if (r) throw new Error('the encoder stopped (' + r + ')');
    const out = want.map((f) => M.FS.readFile(f));
    self.postMessage({ out }, out.map((b) => b.buffer));
  } catch (e) { self.postMessage({ error: String(e && e.message || e) }); }
};`;
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(new Blob([body], { type: 'text/javascript' })), w = new Worker(url);
    const end = (f, v) => { w.terminate(); URL.revokeObjectURL(url); f(v); };
    w.onmessage = (ev) => (ev.data.error ? end(reject, new Error(ev.data.error)) : end(resolve, ev.data.out));
    w.onerror = (ev) => end(reject, new Error(ev.message || 'the encoder did not start'));
    w.postMessage({ env, args, files, want });
  });
}
const joined = (list) => { const o = new Uint8Array(list.reduce((n, b) => n + b.length, 0)); let q = 0; for (const b of list) { o.set(b, q); q += b.length; } return o; };
function piecesOf(bin) { const f = []; for (let q = 0; q < bin.length;) { const e = q + 2 + 4 * (bin[q] | bin[q + 1] << 8); f.push(bin.slice(q, e)); q = e; } return f; }

/** Which pictures of the clip follow each other: branches that all end on the picture they start from, or the clip once. mix: [picture, other picture, share of the other]. */
function planLoop(count, parts, loop = true, fps = 20) {
  if (!loop) return { hub: [0, 0, 0], branches: [Array.from({ length: count - 1 + LAHEAD }, (_, i) => [Math.min(count - 1, i + 1), 0, 0])], n: [count - 1] };
  if (!parts || count < fps * 3.5) {
    const B = Math.max(2, Math.min(Math.round(fps * 0.7), Math.floor(count / 4))), L = count - B;   // the end melts into what came before the start
    const at = (i) => { i %= L; return i < L - B ? [i + B, i + B, 0] : [i + B, i - (L - B), (i - (L - B) + 1) / (B + 1)]; };
    return { hub: at(0), branches: [Array.from({ length: L + LAHEAD }, (_, i) => at(i + 1))], n: [L] };
  }
  // three stretches of the clip; each leaves the same moment and comes back to it, moving on all the time
  const B = Math.max(2, Math.round(fps * 0.6)), n = Math.floor(count / 2), h = Math.max(B, Math.min(count - 1 - B, Math.floor(count / 2)));
  const branch = (a) => Array.from({ length: n + LAHEAD }, (_, k) => {
    const i = k + 1;
    if (i > n) return [Math.min(count - 1, h + i - n), h, 0];
    if (i < B) return [Math.min(count - 1, h + i), a + i, i / B];
    if (i > n - B) return [Math.min(count - 1, a + i), h - (n - i), 1 - (n - i) / B];
    return [Math.min(count - 1, a + i), h, 0];
  });
  const starts = [0, Math.floor((count - n) / 2), count - n - 1];
  return { hub: [h, h, 0], branches: starts.map(branch), n: starts.map(() => n) };
}
/** pics: the pictures of the clip, RGB, LW x LH. Gives the .loop file. still: a JPEG of the hub in full detail. */
async function encodeLoop(pics, plan, still, o, onStep) {
  const code = await API.loopEncoder(), N = LW * LH, hub = pics[plan.hub[0]], start = !(o.mirror || o.recolour), under = start && o.plate ? o.plate : hub, rects = o.rects || LRECTS, smooth = LOOP_SMOOTH[o.smooth] || {};
  // a pixel that hardly leaves the picture under the canvas stays on it: no work for the noise of a camera
  const picture = ([a, b, t]) => {
    const p = pics[a], q = pics[b], r = new Uint8Array(N * 3);
    for (let i = 0; i < N * 3; i += 3) {
      let v0 = p[i], v1 = p[i + 1], v2 = p[i + 2];
      if (t) { v0 += (q[i] - v0) * t; v1 += (q[i + 1] - v1) * t; v2 += (q[i + 2] - v2) * t; }
      const d0 = v0 - under[i], d1 = v1 - under[i + 1], d2 = v2 - under[i + 2], d = Math.max(Math.abs(d0), Math.abs(d1), Math.abs(d2)), w = d >= 14 ? 1 : d <= 5 ? 0 : (d - 5) / 9;
      r[i] = under[i] + d0 * w; r[i + 1] = under[i + 1] + d1 * w; r[i + 2] = under[i + 2] + d2 * w;
    }
    return r;
  };
  const pal = watchPalette(pics, start ? under : null, start ? 255 : 256);
  let at = hub, base = [0, 0, 0], head = new Uint8Array(2);
  if (!start) {   // the first picture is painted too, from one colour: only then can it turn round or change its colours
    base = [0, 1, 2].map((c) => { const v = Array.from({ length: N / 16 }, (_, i) => hub[i * 48 + c]).sort((x, y) => x - y); return v[v.length >> 1]; });
    const flat = new Uint8Array(N * 3); for (let i = 0; i < N * 3; i++) flat[i] = base[i % 3];
    const [bin, seen] = await encoderRun(code, 'rects', { IMG: 'img', PAL: 'pal', ...smooth, K: '1', MING: '300', SNAP: '1' }, ['in', '1100', 'out', 'shown'], { in: joined([hub]), img: flat, pal }, ['out', 'shown']);
    head = piecesOf(bin)[0]; at = seen.slice(0, N * 3);
  }
  if (start && under !== hub) {   // the first picture over the empty background
    const [bin, seen] = await encoderRun(code, 'rects', { IMG: 'img', PAL: 'pal', ...smooth, CLEAR: '1', K: '1', MING: '300', SNAP: '1' }, ['in', '1100', 'out', 'shown'], { in: joined([picture(plan.hub)]), img: under, pal }, ['out', 'shown']);
    head = piecesOf(bin)[0]; at = seen.slice(0, N * 3);
  }
  let done = 0;
  const branches = await Promise.all(plan.branches.map(async (list, k) => {
    const [bin] = await encoderRun(code, 'rects', { IMG: 'img', PAL: 'pal', ...smooth, ...(start ? { CLEAR: '1', UNDER: 'under' } : {}), K: String(LAHEAD), MING: String(Math.round(1500 * Math.min(1, LRECTS / rects))), SNAP: '1',
      LESS: `${plan.n[k] - 1}:${-Math.round(rects * 0.6)}` /* the last picture may cost more: what it leaves undone would stay in the next round */ }, ['in', String(rects), 'out'], { in: joined(list.map(picture)), img: at, under, pal }, ['out']);
    if (onStep) onStep(++done / plan.branches.length);
    return piecesOf(bin).slice(0, plan.n[k]);
  }));
  const pieces = [head, ...branches.flat()], colours = [], turn = o.recolour ? [0, 60, 150, 240] : [0];
  for (const deg of turn) for (let i = 0; i < 256; i++) colours.push(watchColour(hueTurn(pal[i * 3] || 0, pal[i * 3 + 1] || 0, pal[i * 3 + 2] || 0, deg)));
  const set = { v: 1, name: o.label, label: o.label, fps: o.fps || 20, n: plan.n, next: plan.n.map(() => 1), ...(start ? { start: 1, clear: 1 } : {}), base: start ? 0 : base[0] << 16 | base[1] << 8 | base[2], colours: turn.length,
    speed: o.steady ? [1, 1] : [0.85, 1.1], mirror: o.mirror ? 0.5 : 0, recolour: o.recolour ? 1 : 0, ...(o.loop === false ? { once: 1 } : {}), ...(LOOP_EXTRAS[o.extra] || {}), still: still.length };
  // the settings are read a byte at a time on the watch, so letters outside plain ASCII are written as their codes
  let text = JSON.stringify(set).replace(/[^\x20-\x7e]/g, (c) => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0')); text += ' '.repeat(-text.length & 3);
  const offs = [0]; for (const p of pieces) offs.push(offs[offs.length - 1] + p.length);
  const bytes = (a) => new Uint8Array(new Uint32Array(a).buffer), plain = new TextEncoder();
  return joined([plain.encode('LOOP'), bytes([text.length]), plain.encode(text), bytes(colours), bytes(offs), ...pieces, still]);
}
/** The colours for a clip, out of the 4096 a canvas of the watch can show: the frequent ones and the ones far from all others. hub: what stays like it needs no colour. */
function watchPalette(pics, hub, most) {
  const count = new Float64Array(4096);
  for (let k = 0; k < pics.length; k += Math.max(1, Math.floor(pics.length / 40))) {
    const p = pics[k];
    for (let i = 0; i < p.length; i += 9) {
      const r = p[i], g = p[i + 1], b = p[i + 2];
      if (hub && Math.max(Math.abs(r - hub[i]), Math.abs(g - hub[i + 1]), Math.abs(b - hub[i + 2])) < 8) continue;
      count[Math.round(r / 17) << 8 | Math.round(g / 17) << 4 | Math.round(b / 17)]++;
    }
  }
  const all = []; for (let i = 0; i < 4096; i++) if (count[i]) all.push({ r: (i >> 8) * 17, g: (i >> 4 & 15) * 17, b: (i & 15) * 17, n: Math.sqrt(count[i]), d: 1e6 });
  const pal = [];
  while (pal.length < most * 3) {
    let m = null; for (const c of all) if (c.d > 0 && (!m || c.n * c.d > m.n * m.d)) m = c;
    if (!m) break;
    pal.push(m.r, m.g, m.b);
    for (const c of all) { const r = c.r - m.r, g = c.g - m.g, b = c.b - m.b, l = 0.3 * r + 0.59 * g + 0.11 * b, d = 2 * l * l + (r - l) ** 2 + (b - l) ** 2; if (d < c.d) c.d = d; }
  }
  return new Uint8Array(pal.length ? pal : [0, 0, 0]);
}
/** A colour turned round the wheel; its brightness for the eye stays. */
const watchColour = (n) => [16, 8, 0].reduce((o, s) => o | Math.round((n >> s & 255) / 17) * 17 << s, 0) >>> 0;
function hueTurn(r, g, b, deg) {
  const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), k = (v) => Math.max(0, Math.min(255, Math.round(v)));
  return (k((0.299 + 0.701 * c + 0.168 * s) * r + (0.587 - 0.587 * c + 0.33 * s) * g + (0.114 - 0.114 * c - 0.497 * s) * b) << 16
    | k((0.299 - 0.299 * c - 0.328 * s) * r + (0.587 + 0.413 * c + 0.035 * s) * g + (0.114 - 0.114 * c + 0.292 * s) * b) << 8
    | k((0.299 - 0.3 * c + 1.25 * s) * r + (0.587 - 0.588 * c - 1.05 * s) * g + (0.114 + 0.886 * c - 0.203 * s) * b)) >>> 0;
}
/** The clip as something that gives its picture at any time: { w, h, dur, at(t) -> what drawImage takes, close() } */
async function openClip(file) {
  if (/^video\//.test(file.type) || /\.(mp4|m4v|mov|webm)$/i.test(file.name)) {
    const v = document.createElement('video'), url = URL.createObjectURL(file);
    v.muted = true; v.preload = 'auto'; v.src = url;
    await new Promise((ok, no) => { v.onloadeddata = ok; v.onerror = () => no(new Error('this video cannot be read here (MP4 with H.264 or WebM works)')); });
    if (!Number.isFinite(v.duration)) { v.currentTime = 1e7; await new Promise((ok) => { v.onseeked = ok; }); }   // recordings of a screen do not say how long they are
    const dur = Number.isFinite(v.duration) ? v.duration : v.currentTime;
    let queue = Promise.resolve();
    return { w: v.videoWidth, h: v.videoHeight, dur, close() { v.removeAttribute('src'); v.load(); URL.revokeObjectURL(url); },
      at(t) { return (queue = queue.then(() => new Promise((ok) => { t = Math.max(0.001, Math.min(dur - 0.02, t)); if (Math.abs(v.currentTime - t) < 1e-4 && v.readyState >= 2) return ok(v); const go = () => { clearTimeout(late); v.onseeked = null; ok(v); }, late = setTimeout(go, 3000); v.onseeked = go; v.currentTime = t; }))); } };
  }
  const dec = new ImageDecoder({ data: new Uint8Array(await file.arrayBuffer()), type: file.type || (/\.webp$/i.test(file.name) ? 'image/webp' : 'image/gif') });
  await dec.tracks.ready;
  const count = dec.tracks.selectedTrack ? dec.tracks.selectedTrack.frameCount : 0;
  if (count < 2) { dec.close(); throw new Error('this picture does not move'); }
  const frames = [], ends = []; let t = 0;
  for (let i = 0; i < Math.min(count, 1200) && t < 60; i++) { const { image } = await dec.decode({ frameIndex: i }); t += Math.max(0.02, (+image.duration || 100000) / 1e6); frames.push(await createImageBitmap(image, image.displayWidth > 900 ? { resizeWidth: 900, resizeQuality: 'high' } : {})); ends.push(t); image.close(); }
  dec.close();
  return { w: frames[0].width, h: frames[0].height, dur: t, close() { frames.forEach((f) => f.close()); }, async at(x) { let i = ends.findIndex((e) => e > x); if (i < 0) i = frames.length - 1; return frames[i]; } };
}
const LMAX = 15;   // seconds a background lasts at most
/**
 * How the trimmed clip runs: { count (pictures), src(i) -> second of the clip, secs, cut (it was shortened to fit LMAX) }.
 * pace 0.5: half as fast. loop: round and round; otherwise it plays once and rests on its last picture. stop: only then, it slows down to that rest.
 */
function clipTimes(o, dur) {
  const LFPS = o.fps || 20;
  const rest = o.loop ? 0 : 0.8, down = o.stop && !o.loop ? 0.5 : 0, area = 1 - down / 2, pace = o.pace || 1;
  const want = Math.max(0.3, Math.min(o.to, dur) - o.from), len = Math.min(want, (LMAX - rest) * pace * area), run = len / (pace * area), count = Math.max(8, Math.round((run + rest) * LFPS));
  const way = (u) => { if (u >= 1) return 1; let a = u; if (down && u > 1 - down) { const d = u - (1 - down); a -= d * d / (2 * down); } return a / area; };
  return { count, secs: count / LFPS, cut: want > len + 0.05, src: (i) => o.from + len * way((i + 0.5) / LFPS / run) };
}
/** o: { from, to (seconds of the clip), pace, stop, zoom, fx, fy, parts, mirror, recolour, steady, extra, label } */
async function clipToLoop(clip, o, onStep) {
  const times = clipTimes(o, clip.dur), count = times.count, pics = [];
  const cv = document.createElement('canvas'); cv.width = LW; cv.height = LH;
  const g = cv.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high';
  const plan = planLoop(count, o.parts, o.loop, o.fps);
  const grab = async (t) => {
    clipDraw(g, await clip.at(t), clip, o, LW, LH);
    const d = g.getImageData(0, 0, LW, LH).data, p = new Uint8Array(LW * LH * 3);
    for (let a = 0, b = 0; a < d.length; a += 4) { p[b++] = d[a]; p[b++] = d[a + 1]; p[b++] = d[a + 2]; }
    return p;
  };
  // slowed down, there are more pictures than the clip has: the ones between are mixed from the two beside them
  const slow = (o.pace || 1) < 1 || (o.stop && !o.loop), near = new Map(), GRID = 24;
  const kept = async (k) => { if (!near.has(k)) { near.set(k, await grab((k + 0.5) / GRID)); for (const x of near.keys()) if (x < k - 1) near.delete(x); } return near.get(k); };
  for (let i = 0; i < count; i++) {
    if (!slow) pics.push(await grab(times.src(i)));
    else {
      const t = Math.max(0, times.src(i) * GRID - 0.5), k = Math.floor(t), f = t - k, a = await kept(k), b = f > 0.02 ? await kept(k + 1) : a;
      if (a === b) pics.push(a); else { const p = new Uint8Array(a.length); for (let j = 0; j < p.length; j++) p[j] = a[j] + (b[j] - a[j]) * f + 0.5; pics.push(p); }
    }
    if (onStep) onStep(0.4 * (i + 1) / count);
  }
  const big = document.createElement('canvas'); big.width = 480; big.height = 571;
  const bg = big.getContext('2d'); bg.imageSmoothingQuality = 'high';
  clipDraw(bg, await clip.at(times.src(plan.hub[0])), clip, o, 480, 571);
  let plate = null;
  if (!o.mirror && !o.recolour) {   // is it something that moves before a background that stands still? Then the background alone lies under the canvas
    const at = Array.from({ length: Math.min(15, count) }, (_, i, a) => Math.floor((i + 0.5) * count / Math.min(15, count)));
    const low = middle(at.map((i) => pics[i]), 3);
    if (low.restless < 0.15) {
      const list = [];
      for (const i of at) { clipDraw(bg, await clip.at(times.src(i)), clip, o, 480, 571); list.push(bg.getImageData(0, 0, 480, 571).data); }
      bg.putImageData(new ImageData(new Uint8ClampedArray(middle(list, 4).p), 480, 571), 0, 0); plate = low.p;
    }
  }
  const still = new Uint8Array(await (await new Promise((ok) => big.toBlob(ok, 'image/jpeg', 0.93))).arrayBuffer());
  return encodeLoop(pics, plan, still, { ...o, plate }, (p) => onStep && onStep(0.4 + 0.6 * p));
}
/** The middle value of every pixel over some pictures, and how much of the picture has no value that it keeps half of the time. */
function middle(list, step) {
  const p = new Uint8Array(list[0].length), v = new Uint8Array(list.length), half = list.length >> 1; let restless = 0;
  for (let i = 0; i < p.length; i += step) {
    let still = true;
    for (let c = 0; c < step; c++) {
      for (let k = 0; k < v.length; k++) v[k] = list[k][i + c];
      v.sort(); const m = p[i + c] = v[half];
      let near = 0; for (let k = 0; k < v.length; k++) if (Math.abs(v[k] - m) < 14) near++;
      if (near * 2 <= v.length) still = false;
    }
    if (!still) restless++;
  }
  return { p, restless: restless / (p.length / step) };
}
/** The part of the clip that fills a screen of 432 x 514 points, on a canvas of w x h pixels. */
function clipDraw(g, im, clip, o, w, h) {
  const k = Math.max(432 / clip.w, 514 / clip.h) * (o.zoom || 1), sw = 432 / k, sh = 514 / k;
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
  g.drawImage(im, 0, 0, im.videoWidth || im.width, im.videoHeight || im.height, -(clip.w - sw) * o.fx * w / sw, -(clip.h - sh) * o.fy * h / sh, clip.w * w / sw, clip.h * h / sh);
}
/** Asks how the clip should become a background, and makes it. */
async function importClip(file, layer) {
  status(`Opening ${file.name}…`);
  const clip = await openClip(file);
  if (clip.dur < 0.5) { clip.close(); throw new Error('this clip is too short, it needs at least half a second'); }
  const o = { from: 0, to: Math.min(clip.dur, 8), rects: LRECTS, fps: loopFps(LRECTS), pace: 1, loop: true, stop: false, zoom: 1, fx: 0.5, fy: 0.5, parts: clip.dur >= 4, mirror: false, recolour: false, steady: false, smooth: 'none', extra: '', label: file.name.replace(/\.\w+$/, '').slice(0, 40) };
  const back = mkEl('div', 'modal-backdrop'), box = mkEl('div', 'modal'), stage = mkEl('div', 'imgfit-stage'), cv = document.createElement('canvas');
  back.id = 'clipModal'; cv.width = 432; cv.height = 514; stage.style.width = '252px'; stage.style.height = '300px'; cv.style.width = '252px'; cv.style.height = '300px'; stage.appendChild(cv);
  const title = mkEl('h3', '', 'Make a living background '); title.appendChild(mkEl('span', 'muted', file.name)); box.append(title, stage);
  const row = (label, ctl, tip) => { const r = mkEl('div', 'row'), l = mkEl('span', 'lbl', label); if (tip) r.title = tip; r.append(l, ctl); box.appendChild(r); return ctl; };
  const range = (min, max, step, v, fn) => { const wrap = mkEl('span', 'rowctl'), i = document.createElement('input'), t = mkEl('b', '', ''); i.type = 'range'; i.min = min; i.max = max; i.step = step; i.value = v; i.oninput = () => { t.textContent = fn(+i.value); }; wrap.append(i, t); i.oninput(); return wrap; };
  const tick = (key) => { const i = document.createElement('input'); i.type = 'checkbox'; i.checked = o[key]; i.onchange = () => { o[key] = i.checked; }; return i; };
  let t0 = performance.now();
  const secs = (v) => v.toFixed(1) + ' s';
  let started = false;
  const ends = {}, info = mkEl('div', 'muted'), result = () => {
    if (!started) return;
    const t = clipTimes(o, clip.dur), parts = o.parts && o.loop, n = parts && t.count >= o.fps * 3.5 ? t.count * 1.5 : t.count;
    info.textContent = `${secs(t.secs)} on the watch, up to ${Math.max(1, Math.round(n * (o.rects * 4 + 6) / 10240)) * 10} KB.${t.cut ? ` The end is cut: a background lasts ${LMAX} seconds at most.` : ''}`;
  };
  const trim = (key, v) => {   // the start stays before the end, at most LMAX apart
    o[key] = v; const least = Math.min(0.5, clip.dur);
    if (key === 'from') o.to = Math.max(Math.min(clip.dur, v + least), Math.min(o.to, v + LMAX)); else o.from = Math.min(Math.max(0, v - least), Math.max(o.from, v - LMAX));
    const other = ends[key === 'from' ? 'to' : 'from'];
    if (other) { other.firstChild.value = o[key === 'from' ? 'to' : 'from']; other.lastChild.textContent = secs(o[key === 'from' ? 'to' : 'from']); }
    t0 = performance.now(); result(); return secs(v);
  };
  const last = Math.floor(clip.dur * 10) / 10;
  ends.from = row('Start', range(0, Math.max(0, last - 0.5).toFixed(1), 0.1, 0, (v) => trim('from', v)), 'Where the clip begins');
  ends.to = row('End', range(0.5, last.toFixed(1), 0.1, Math.min(last, 8).toFixed(1), (v) => trim('to', v)), `Where it ends; at most ${LMAX} seconds after the start`);
  const pace = document.createElement('select'); for (const [v, l] of [[1, 'As filmed'], [0.75, '¾ speed'], [0.5, 'Half speed'], [0.25, 'Quarter speed']]) { const p = document.createElement('option'); p.value = v; p.textContent = l; pace.appendChild(p); }
  pace.onchange = () => { o.pace = +pace.value; t0 = performance.now(); result(); }; row('Slow motion', pace);
  const stopBox = tick('stop'), partsBox = tick('parts');
  const loopBox = tick('loop'), only = () => { stopBox.closest('.row').hidden = o.loop; partsBox.closest('.row').hidden = !o.loop; };
  loopBox.onchange = () => { o.loop = loopBox.checked; only(); t0 = performance.now(); result(); };
  stopBox.onchange = () => { o.stop = stopBox.checked; t0 = performance.now(); result(); };
  partsBox.onchange = () => { o.parts = partsBox.checked; result(); };
  row('Detail', range(100, 700, 10, o.rects, (v) => { o.rects = v; o.fps = loopFps(v); t0 = performance.now(); result(); return `${v} · ~${o.fps} fps`; }),
    `Rectangles in every picture. More: sharper, but fewer pictures a second. Good for slow clips; fast ones look better with fewer.${LOOP_COST[project.device] ? '' : ' The speed is measured on a Bip Max, not on this watch.'}`);
  const soft = document.createElement('select'); for (const [v, l] of [['none', 'Clean'], ['blend', 'Blend colours'], ['lines', 'Fine lines']]) { const p = document.createElement('option'); p.value = v; p.textContent = l; soft.appendChild(p); }
  soft.onchange = () => { o.smooth = soft.value; }; row('Smoothing', soft, 'The watch shows only 16 steps of every colour here. Clean: flat areas, no pattern. Blend colours: neighbours make up for each other, closest to the clip and calmest; good for water, clouds, smoke; rendering takes longer. Fine lines: mixes colours with thin lines, like an old screen');
  row('Loop', loopBox, 'On: round and round, the join is smoothed. Off: it plays once each time the watch wakes up and rests on its last picture');
  row('Slow stop', stopBox, 'The movement slows down until it rests on the last picture');
  row('Zoom', range(1, 3, 0.05, 1, (v) => { o.zoom = v; return v.toFixed(2) + ' ×'; }), 'Drag the picture to move it');
  row('Vary order', partsBox, 'Cuts the clip into stretches that follow each other by chance and pass through the same picture. Good for fire, water, clouds; leave it off for something that has a beginning and an end');
  row('Vary speed', (() => { const i = tick('steady'); i.checked = true; i.onchange = () => { o.steady = !i.checked; }; return i; })(), 'A little faster or slower every time');
  row('Vary sides', tick('mirror'), 'Left and right change places now and then; the picture is then a little coarser');
  row('Vary colours', tick('recolour'), 'Other colours each time the watch wakes up; the picture is then a little coarser');
  const ex = document.createElement('select'); for (const [v, l] of [['', 'Nothing'], ['snow', 'Snow'], ['rain', 'Rain'], ['sparks', 'Sparks']]) { const p = document.createElement('option'); p.value = v; p.textContent = l; ex.appendChild(p); }
  ex.onchange = () => { o.extra = ex.value; }; row('On top', ex, 'Drawn live by the watch, never the same twice');
  const btns = mkEl('div', 'modal-btns'), no = ctlButton('Cancel'), go = ctlButton('Render', 'Draws it the way the watch will, and shows it here');
  btns.append(no, go); box.append(info, btns); back.appendChild(box); document.body.appendChild(back); status(''); started = true; only(); result();
  let live = true, drag = null;
  cv.onpointerdown = (ev) => { drag = [ev.clientX, ev.clientY]; cv.setPointerCapture(ev.pointerId); };
  cv.onpointerup = () => { drag = null; };
  cv.onpointermove = (ev) => {
    if (!drag) return;
    const k = Math.max(432 / clip.w, 514 / clip.h) * o.zoom, rx = (clip.w * k - 432) * 252 / 432, ry = (clip.h * k - 514) * 252 / 432, lim = (v) => Math.max(0, Math.min(1, v));
    if (rx > 0.5) o.fx = lim(o.fx - (ev.clientX - drag[0]) / rx); if (ry > 0.5) o.fy = lim(o.fy - (ev.clientY - drag[1]) / ry);
    drag = [ev.clientX, ev.clientY]; changed();
  };
  // the picture: the clip as it is, or once rendered what the watch will draw, by the watch's own decoder
  let made = null, run = null;
  const TRY = '(preview)', rows = () => box.querySelectorAll('.row'), drop = () => { made = run = null; const x = projectLoops.get(TRY); if (x && x.still) URL.revokeObjectURL(x.still); projectLoops.delete(TRY); for (const k of [...loopRuns.keys()]) if (k.startsWith(TRY)) loopRuns.delete(k); };
  const changed = () => { if (!made) return; drop(); go.textContent = 'Render'; t0 = performance.now(); result(); };
  box.addEventListener('input', changed); box.addEventListener('change', changed);
  const g = cv.getContext('2d');
  (async () => {
    while (live) {
      try {
        const sec = (performance.now() - t0) / 1000;
        if (made) {
          if (!run) { const r = loopRun({ id: TRY, loop: TRY, speed: 1, colour: -1, extras: true }, 'live', 432, 514); r.t = 0; run = { r, still: await loadImgEl(made.still), rest: 0 }; }
          const { r, still } = run;
          if (r.loop.over && !run.rest) run.rest = sec + 1.5;
          if (run.rest && sec > run.rest) { run.rest = 0; r.loop.begin(); }
          if (sec - r.t > 0.5) r.t = sec;
          loopTo(r, sec);
          g.fillStyle = '#000'; g.fillRect(0, 0, 432, 514);
          if (still) { const k = Math.max(432 / still.naturalWidth, 514 / still.naturalHeight), w = still.naturalWidth * k, h = still.naturalHeight * k; g.drawImage(still, (432 - w) / 2, (514 - h) / 2, w, h); }
          if (r.base) g.drawImage(r.base.cv, 0, 0);
          if (r.top) g.drawImage(r.top.cv, 0, 0);
        } else if (!go.disabled) { const t = clipTimes(o, clip.dur), im = await clip.at(t.src(Math.floor(sec * o.fps) % t.count)); if (live && !made) clipDraw(g, im, clip, o, 432, 514); }
      } catch (e) { /* the settings changed in between */ }
      await new Promise((ok) => setTimeout(ok, 40));
    }
  })();
  return new Promise((resolve) => {
    let stop = false;
    const close = () => { live = false; stop = true; drop(); back.remove(); clip.close(); };
    no.onclick = () => { close(); resolve(null); };
    go.onclick = async () => {
      if (made) {
        const b64 = made.dataBase64, name = freeLoopName(file.name);
        close(); registerLoop(name, b64);
        resolve(await useLoop(name, o.label, layer)); return;
      }
      go.disabled = true; rows().forEach((x) => { x.inert = true; }); cv.style.pointerEvents = 'none'; info.textContent = 'Reading the clip…';
      try {
        const bytes = await clipToLoop(clip, { ...o }, (p) => { if (stop) throw new Error('stopped'); info.textContent = p < 0.4 ? `Reading the clip… ${Math.round(p * 250)}%` : `Drawing it with rectangles… ${Math.round((p - 0.4) / 0.6 * 100)}%`; });
        if (stop) return;
        drop(); made = registerLoop(TRY, b64Of(bytes)); t0 = performance.now(); go.textContent = 'Use it';
        info.textContent = `This is how the watch draws it: ${loopFacts(made)}, about ${made.set.fps} pictures a second. Change anything to go back to the clip.`;
      } catch (e) { if (stop) return; info.textContent = String(e.message || e); }
      go.disabled = false; rows().forEach((x) => { x.inert = false; }); cv.style.pointerEvents = '';
    };
  });
}
