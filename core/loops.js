'use strict';
// Living backgrounds: .loop files (docs/LOOPS.md). A file holds its settings (JSON), a movie as rectangles, and at its end the still picture under it.
const path = require('path');
const fs = require('fs');
const DIR = path.join(__dirname, 'loops');
const PRESETS = [
  { id: 'lamp', label: 'Lava lamp', sub: 'wax rising in a glass lamp' },
  { id: 'fire', label: 'Fireplace', sub: 'flames behind the logs, sparks' },
  { id: 'blob', label: 'Blob', sub: 'a soft shape that changes colour' },
  { id: 'snow', label: 'Snowfall', sub: 'a cabin in the snow, every flake by chance' },
  { id: 'rain', label: 'Rain', sub: 'an old street at night, splashes' },
].filter((p) => fs.existsSync(path.join(DIR, 'presets', `${p.id}.loop`)));

/** { set, head (bytes before the movie), movie (bytes up to the still picture), still (Buffer or null) }; throws when it is no .loop file. */
function parseLoop(buf) {
  if (buf.length < 12 || buf.toString('latin1', 0, 4) !== 'LOOP') throw new Error('this is not a .loop file');
  const len = buf.readUInt32LE(4);
  if (len > buf.length - 8 || len > 65536) throw new Error('this .loop file is cut short');
  const set = JSON.parse(buf.toString('utf8', 8, 8 + len));
  if (set.v !== 1) throw new Error('this .loop file needs a newer Dialcraft');
  const still = Math.max(0, Math.min(buf.length - 8 - len, set.still || 0)), end = buf.length - still;
  if (set.n) {
    const n = set.n.reduce((a, b) => a + b, 0) + 1, table = 8 + len + set.colours * 1024;
    if (table + (n + 1) * 4 > end || buf.readUInt32LE(table + n * 4) + table + (n + 1) * 4 > end) throw new Error('this .loop file is cut short');
  }
  return { set, movie: buf.subarray(0, end), still: still ? buf.subarray(end) : null };
}
const loopNames = (project) => [...new Set((project.elements || []).filter((e) => e && e.kind === 'LOOP' && e.loop).map((e) => path.basename(String(e.loop))))];
/** The name in the watchface package: the .bin of the same name. */
const watchLoopName = (name) => path.basename(String(name)).replace(/\.loop$/i, '').replace(/[^\w-]+/g, '_') + '.bin';
/** The files of the living backgrounds of a face, for assets/<device>/loops/ and the code beside index.js. */
function writeLoops(project, loops, assetDir, codeDir) {
  const names = loopNames(project), dir = path.join(assetDir, 'loops'), warnings = [], keep = new Set();
  for (const name of names) {
    const rec = (loops || []).find((l) => l && l.name === name);
    if (!rec || !rec.dataBase64) { warnings.push(`${name}: the living background's file is missing — the face shows its still picture`); continue; }
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, watchLoopName(name)), parseLoop(Buffer.from(rec.dataBase64, 'base64')).movie);
    keep.add(watchLoopName(name));
  }
  if (fs.existsSync(dir)) {
    for (const f of fs.readdirSync(dir)) if (/\.bin$/.test(f) && !keep.has(f)) fs.unlinkSync(path.join(dir, f));
    if (!fs.readdirSync(dir).length) fs.rmdirSync(dir);
  }
  for (const f of ['loop-decoder.js', 'loop-player.js']) {
    const target = path.join(codeDir, f);
    if (names.length) fs.copyFileSync(path.join(DIR, f), target); else if (fs.existsSync(target)) fs.unlinkSync(target);
  }
  return warnings;
}
const presetFile = (id) => (PRESETS.some((p) => p.id === id) ? fs.readFileSync(path.join(DIR, 'presets', `${id}.loop`)) : null);
/** The decoder for the editor's preview: the watch's own file, as a script body that returns its functions. */
const previewSource = () => ['loop-decoder.js', 'loop-player.js'].map((f, i) => {
  const s = fs.readFileSync(path.join(DIR, f), 'utf8');
  return (i ? s.slice(s.indexOf('/** The settings of the file in the points')).split('\n/**\n * o: {')[0] : s).replace(/^export /gm, '');
}).join('\n') + '\nreturn { createLoop, createDrops, headOf, textOf, kindsFor, glowOf }';
/** The encoder of own clips, for workers of the page. */
const encoderSource = () => ({ rects: fs.readFileSync(path.join(DIR, 'encoder', 'rects.js'), 'utf8'), start: fs.readFileSync(path.join(DIR, 'encoder', 'start.js'), 'utf8') });
module.exports = { encoderSource, PRESETS, parseLoop, loopNames, watchLoopName, writeLoops, presetFile, previewSource };
