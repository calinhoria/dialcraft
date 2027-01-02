'use strict';
// Renderer for the Amazfit (Zepp OS) watchface designer.
//
// The editor model is a plain object:
//   project = { version, name, device, appId, vender, description, font,
//               groups, elements[], images[] }
// `elements` are the watchface widgets (see core/kinds.js for the kind list and
// the Zepp docs at https://docs.zepp.com/docs/watchface/api/hmUI/widget/ for the
// parameters each one maps to). `images` is the project image pool; each image
// is { name, width, height, url } where url is a data: URL so the canvas can
// draw it and the main process can write the PNG on save.
//
// core/codegen.js turns the same model into a Zeus CLI project (app.json +
// app.js + watchface/<target>/index.js), so every field edited here has to stay
// in sync with the emitters there.

const $ = (id) => document.getElementById(id);

// ------------------------------------------------------------------ state --
let META = null;
let DEVICES = [], DATA_TYPES = [], KINDS = [], SHOW_LEVELS = [], WEATHER_ICONS = [], SYSTEM_STATUS = [];
const DT_BY_KEY = {};
const KIND_BY_ID = {};

let project = null;
let selectedId = null;
let multiSel = new Set();
let groupCollapsed = new Set();      // group ids collapsed in the Layers panel
let dirty = false;
const APP_TITLE = 'Dialcraft';
// the unsaved-changes marker: a dot after the face name and in the window title
function updateTitle() {
  const name = project ? (project.name || 'Watchface') : '';
  if (project) $('watchTitle').textContent = name + (dirty ? ' •' : '');
  document.title = project ? `${dirty ? '• ' : ''}${name} — ${APP_TITLE}` : APP_TITLE;
}
function setDirty(v) {
  dirty = !!v;
  updateTitle();
}
// Before anything replaces or closes the open project: Save / Don't save /
// Cancel. Resolves true when it is fine to go ahead.
async function guardUnsaved(detail) {
  if (!project || !dirty) return true;
  const answer = await API.confirmUnsaved({ name: project.name, detail });
  if (answer === 'cancel') return false;
  if (answer === 'discard') return true;
  return doSave();
}

let variantIdx = 0;                  // which picture the variants layers show in the preview
let layerFocus = true;               // dim the layers the current preview doesn't draw
let sceneMode = 'normal';            // the state being drawn right now (drawScene)
let previewMode = 'normal';          // 'normal' | 'aod' | 'edit' (the customise screen)
let liveClock = false;
let previewLang = '';   // the language the preview shows ('' = the project language)
let clockTimer = null;

let showGrid = true;
let showMask = true;
let exportRender = false;            // true while composing the saved preview
let guides = { v: [], h: [] };

const GRID_PX = 20;
const SNAP_PX = 4;
const SAFE_PX = 2;
// System states the status icons (IMG_STATUS) react to. The watch draws such an icon
// only while its state is on, so the preview does the same; the Test data panel flips them.
const SYS_STATUS_DEFAULT = { CLOCK: true, DISCONNECT: true, DISTURB: false, LOCK: false };
let sysStatus = { ...SYS_STATUS_DEFAULT };
const statusOff = (e) => e.kind === 'IMG_STATUS' && !sysStatus[e.status || 'DISCONNECT'];
const REF_CLOCK = { h: 10, m: 9, s: 36 };  // design-spec reference time 10:09:36
const REF_DATE = { day: 17, month: 10, year: 2026, weekday: 6 }; // 1 = Monday

let clock = { ...REF_CLOCK };
let dateParts = { ...REF_DATE };
let testData = {};                    // dataType key -> preview value

const imgCache = new Map();           // name -> HTMLImageElement
// copies the designer keeps for itself: colour-theme variants and the original pictures of a restyled imported set
const HIDDEN_IMG_RE = /__(t\d+|src)\.png$/i;
let glyphFont = 'Open Sans';

// geometric kinds whose anchor is a centre rather than a top-left corner
const CENTER_KINDS = new Set(['CIRCLE', 'ARC_PROGRESS', 'TIME_POINTER', 'DATE_POINTER']);
// kinds whose box is driven by the w/h fields (resizable from the corners)
// (not IMG_POINTER: the watch draws the pointer at its image size, pivoting on
// its own x/y — see pointerBox)
const WH_KINDS = new Set(['EDIT_SLOT', 'SLEEP_CHART', 'PAI_CHART', 'POLYLINE', 'TAP', 'IMG', 'IMG_LEVEL', 'IMG_PROGRESS', 'IMG_ANIM',
  'IMG_STATUS', 'IMG_CLICK', 'TEXT', 'FILL_RECT', 'STROKE_RECT', 'ARC', 'CANVAS', 'LOOP']);
// kinds that draw digit images and therefore take an image array + metrics
const SET_KINDS = new Set(['IMG_TIME', 'IMG_WEEK', 'IMG_DATE', 'TEXT_IMG', 'IMG_LEVEL', 'IMG_PROGRESS']);
// text styling is only written to Text layers when a group/multi selection is used
const TEXT_KINDS = new Set(['TEXT']);

const dev = () => DEVICES.find((d) => d.target === (project && project.device)) || DEVICES[0];
const dtByKey = (k) => DT_BY_KEY[k] || null;
const kindById = (k) => KIND_BY_ID[k] || null;
const elements = () => (project ? project.elements : []);
const elementById = (id) => elements().find((e) => e.id === id) || null;
const selEl = () => elementById(selectedId);
const selection = () => elements().filter((e) => multiSel.has(e.id));

// ------------------------------------------------------------------ toast --
const TOAST_MS = 10000;
let toastEl = null, toastTimer = null, toastStart = 0, toastLeft = TOAST_MS;
function dismissToast() {
  if (!toastEl) return;
  clearTimeout(toastTimer);
  toastEl.remove(); toastEl = null;
}
function showUndoToast(message, onUndo, label = 'Undo') {
  dismissToast();
  const host = $('toastHost');
  const el = document.createElement('div');
  el.className = 'toast';
  const msg = document.createElement('span');
  msg.className = 'tmsg'; msg.textContent = message;
  const btn = document.createElement('button');
  btn.className = 'tbtn'; btn.textContent = label;
  btn.onclick = () => { dismissToast(); onUndo(); };
  const close = document.createElement('button');
  close.className = 'tclose'; close.title = 'Dismiss';
  close.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  close.onclick = () => dismissToast();
  const bar = document.createElement('div');
  bar.className = 'tbar';
  el.appendChild(msg); el.appendChild(btn); el.appendChild(close); el.appendChild(bar);
  el.onmouseenter = () => { el.classList.add('paused'); toastLeft -= (Date.now() - toastStart); clearTimeout(toastTimer); };
  el.onmouseleave = () => { el.classList.remove('paused'); toastStart = Date.now(); toastTimer = setTimeout(dismissToast, toastLeft); };
  host.appendChild(el);
  toastEl = el; toastStart = Date.now(); toastLeft = TOAST_MS;
  toastTimer = setTimeout(dismissToast, TOAST_MS);
}

function status(msg, isErr) {
  const m = $('meta');
  m.textContent = msg || '';
  m.classList.toggle('err', !!isErr);
}

// ------------------------------------------------------------------ history --
let past = [], future = [];
function snapshot() { return project ? JSON.stringify(project) : null; }
function updateHistoryButtons() {
  $('btnUndo').disabled = !past.length;
  $('btnRedo').disabled = !future.length;
}
// While a gesture runs (scrubbing a number, a burst of wheel steps) every
// change is held, and the whole gesture becomes one undo step at the end.
let historyHold = null;
function holdHistory() { if (historyHold == null) historyHold = snapshot(); }
function releaseHistory() {
  const before = historyHold;
  historyHold = null;
  if (before != null) commitHistory(before);
}
function pushHistory() {
  if (historyHold != null) { setDirty(true); scheduleCode(); return; }
  const s = snapshot();
  if (s == null) return;
  if (past.length && past[past.length - 1] === s) return;
  past.push(s);
  if (past.length > 80) past.shift();
  future = [];
  setDirty(true);
  updateHistoryButtons();
  scheduleCode();
}
// Record a step only when something actually changed since `before` (a
// snapshot taken when a gesture started) — a click that moves nothing must not
// leave a no-op step behind for the next Ctrl+Z.
function commitHistory(before) {
  if (before == null || before === snapshot()) return false;
  if (!(past.length && past[past.length - 1] === before)) past.push(before);
  if (past.length > 80) past.shift();
  future = [];
  setDirty(true);
  updateHistoryButtons();
  scheduleCode();
  return true;
}
// The Undo button of a delete toast: the same step as Ctrl+Z, offered only while
// that step is still the latest one (afterwards Ctrl+Z walks back to it).
function undoToast(message) {
  const after = snapshot();
  showUndoToast(message, () => {
    if (project && snapshot() === after) undo();
    else status('The project changed since — use Undo (Ctrl/Cmd+Z) to step back to it.', true);
  });
}
function restoreHistory(json) {
  const p = JSON.parse(json);
  // the device goes with the layout: "Change device" rescales every layer and picture, and detaches the project from its folder
  if (p.device && p.device !== project.device) { project.device = p.device; project.savePath = p.savePath || null; }
  project.elements = p.elements;
  project.groups = p.groups || {};
  project.name = p.name; project.description = p.description;
  project.appId = p.appId; project.font = p.font; project.fontChosen = p.fontChosen;
  project.userImports = p.userImports; project.userCode = p.userCode; project.userCodeBefore = p.userCodeBefore;
  project.language = p.language || project.language;
  project.i18n = p.i18n || { languages: [], names: {}, strings: {}, meta: {} };
  project.images = p.images || project.images;
  loadAllImages().then(() => { if (project) render(); });
  if (selectedId && !elementById(selectedId)) selectedId = null;
  multiSel = new Set([...multiSel].filter((id) => elementById(id)));
  setDirty(true);
  refreshPanels(); render(); scheduleCode();
}
function undo() {
  if (!past.length) return;
  future.push(snapshot());
  restoreHistory(past.pop());
  updateHistoryButtons();
}
function redo() {
  if (!future.length) return;
  past.push(snapshot());
  restoreHistory(future.pop());
  updateHistoryButtons();
}
window.addEventListener('keydown', (e) => {
  const mod = e.ctrlKey || e.metaKey;
  if (mod && e.key.toLowerCase() === 'z' && !e.shiftKey) { e.preventDefault(); undo(); return; }
  if (mod && (e.key.toLowerCase() === 'y' || (e.key.toLowerCase() === 'z' && e.shiftKey))) { e.preventDefault(); redo(); return; }
  if (!project) return;
  if (mod && e.key.toLowerCase() === 's') { e.preventDefault(); doSave(); return; }
  if (mod && e.key.toLowerCase() === 'g') { e.preventDefault(); e.shiftKey ? ungroup() : groupSelection(); return; }
  if (mod && e.key.toLowerCase() === 'd') { e.preventDefault(); duplicateSelection(); return; }
  // layer order: ] / [ forward / backward, with Shift to the front / back
  if (mod && (e.code === 'BracketRight' || e.code === 'BracketLeft')) {
    e.preventDefault();
    const up = e.code === 'BracketRight';
    reorderSelection(e.shiftKey ? (up ? 'front' : 'back') : (up ? 'forward' : 'backward'));
    return;
  }
  // typing in a field (renaming a group, editing a value) must not nudge or
  // deselect layers
  const typing = document.activeElement && /input|select|textarea/i.test(document.activeElement.tagName);
  if (typing) return;
  // Enter (or F2) renames the selected layer, or the selected group, the same as a double-click on its name
  if (!mod && !e.altKey && (e.key === 'Enter' || e.key === 'F2') && !(document.activeElement && document.activeElement.tagName === 'BUTTON')) {
    const sel = selection();
    // a whole group selected (its header was clicked): rename the group
    const g = sel.length > 1 && sel[0].group && sel.every((x) => x.group === sel[0].group) ? sel[0].group : null;
    if (g && elements().filter((x) => x.group === g).length === sel.length) {
      const head = [...document.querySelectorAll('#layers .group-row')].find((h) => h.dataset.gid === String(g));
      const gspan = head && head.querySelector('.gname');
      if (gspan) { e.preventDefault(); startGroupRename(g, gspan); return; }
    }
    if (sel.length === 1) {
      const span = document.querySelector(`#layers .layer[data-id="${sel[0].id}"] .nname`);
      if (span) { e.preventDefault(); startLayerRename(sel[0], span); return; }
    }
  }
  if (mod && !e.shiftKey && e.key.toLowerCase() === 'a') {
    e.preventDefault();
    const all = elements().filter((x) => !x.locked && !offView(x));
    if (!all.length) return;
    multiSel = new Set(all.map((x) => x.id));
    if (!multiSel.has(selectedId)) selectedId = all[all.length - 1].id;
    refreshPanels(); render();
    status(`Selected ${all.length} layer${all.length === 1 ? '' : 's'}`);
    return;
  }
  if (e.key === 'Delete' || e.key === 'Backspace') {
    const sel = selection();
    if (!sel.length) return;
    e.preventDefault(); deleteSelection(); return;
  }
  // face variant of the selection: Shift+N normal, Shift+A AOD, Shift+B both
  if (e.shiftKey && !mod && /^[NAB]$/i.test(e.key) && selection().length) {
    e.preventDefault();
    setShowIn(selection(), { n: 'normal', a: 'aod', b: 'both' }[e.key.toLowerCase()]);
    return;
  }
  if (e.key === 'Escape') { selectedId = null; multiSel = new Set(); refreshPanels(); render(); return; }
  if (e.key.startsWith('Arrow') && selection().length) {
    e.preventDefault();
    const step = e.shiftKey ? 10 : 1;
    const d = e.key === 'ArrowLeft' ? [-step, 0] : e.key === 'ArrowRight' ? [step, 0] : e.key === 'ArrowUp' ? [0, -step] : [0, step];
    pushHistory();
    for (const el of selection()) moveEl(el, d[0], d[1]);
    refreshPanels(); render();
  }
});

// ------------------------------------------------------------------ images --
function loadImageEl(img) {
  return new Promise((resolve) => {
    const im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => resolve(null);
    im.src = img.url;
  });
}
async function loadAllImages() {
  imgCache.clear();
  if (!project) return;
  await Promise.all(project.images.map(async (it) => {
    const im = await loadImageEl(it);
    if (im) imgCache.set(it.name, im);
  }));
}
let themeIdx = 0;                    // preview colour theme (0 = the face as drawn)
const themedName = (name, i) => String(name).replace(/\.png$/i, `__t${i}.png`);
function imgFor(name) {
  if (!name) return null;
  if (themeIdx && project && project.themes && project.themes.recolored && project.themes.recolored.includes(name)) {
    const t = imgCache.get(themedName(name, themeIdx));
    if (t) return t;
  }
  return imgCache.get(name) || null;
}
function imgMeta(name) { return (project && project.images.find((i) => i.name === name)) || null; }

function addProjectImage(name, canvas, { replace = true } = {}) {
  const url = canvas.toDataURL('image/png');
  const w = canvas.width, h = canvas.height;
  const existing = project.images.find((i) => i.name === name);
  if (existing) {
    if (!replace) { name = uniqImageName(name); }
    else { existing.url = url; existing.width = w; existing.height = h; return { name, url }; }
  }
  project.images.push({ name, width: w, height: h, url });
  return { name, url };
}
function uniqImageName(base) {
  const taken = new Set(project.images.map((i) => i.name));
  if (!taken.has(base)) return base;
  const dot = base.lastIndexOf('.');
  const stem = dot > 0 ? base.slice(0, dot) : base;
  const ext = dot > 0 ? base.slice(dot) : '';
  let n = 2;
  while (taken.has(`${stem}_${n}${ext}`)) n++;
  return `${stem}_${n}${ext}`;
}
function imageDataBase64(img) { return String(img.url || '').split(',')[1] || ''; }
function projectImagesPayload() {
  return project.images.map((i) => ({ name: i.name, dataBase64: imageDataBase64(i) }));
}
// what an export/build/install ships: the project's images plus the freshly
// rasterised PNGs of every styled Text layer (see bakedTextImages)
async function exportImagesPayload() {
  await settleLoops();
  return [...projectImagesPayload(), ...(await bakedTextImages())];
}
// imported fonts: the file travels with the project (<dir>/fonts/<file>) and is
// copied into the Zeus export when a Text layer actually uses it
function fontRecords() {
  return customFonts.map((f) => ({
    name: f.name, family: f.family, ext: f.ext, format: f.format, dataBase64: f.dataBase64,
  }));
}
function projectFontsPayload() { return customFonts.map((f) => ({ name: f.name, family: f.family })); }

// ------------------------------------------------------------------- fonts --
// The typeface catalogue arrives with the meta payload (core/fonts.js). Fonts
// imported by the user are registered here with FontFace, kept in memory as data
// URLs and written to <project>/fonts/ on save, so a project stays portable.
let BUNDLED_FONTS = [];
let FONT_VARIATIONS = {};
const customFonts = [];              // { name, family, ext, format, url, dataBase64 }
const fontCache = new Set();         // families already handed to document.fonts
let glyphOpts = { size: 48, color: '#ffffff', weight: 400, variations: '' };

function baseName(p) { return String(p || '').split(/[\\/]/).pop(); }
function customFont(family) { return customFonts.find((f) => f.family === family); }
function bundledFont(family) { return BUNDLED_FONTS.find((f) => f.family === family); }
function fontFamilies() { return [...customFonts.map((f) => f.family), ...BUNDLED_FONTS.map((f) => f.family)]; }
function fontUrlFor(family) {
  const c = customFont(family);
  if (c) return c.url;
  const b = bundledFont(family);
  return b ? b.file : null;
}
// a Text layer stores the font *file* it ships with; map it back to a family
function familyForFontFile(file) {
  if (!file) return null;
  const n = baseName(file);
  const c = customFonts.find((f) => f.name === n);
  if (c) return c.family;
  const b = BUNDLED_FONTS.find((x) => baseName(x.file) === n);
  return b ? b.family : null;
}
function fontFileOptions() {
  const out = [{ value: '', label: 'System font (default)' }];
  for (const f of customFonts) out.push({ value: f.name, label: `${f.family} · imported` });
  for (const f of BUNDLED_FONTS) out.push({ value: baseName(f.file), label: `${f.family} · bundled` });
  return out;
}
async function registerCustomFont(rec, { quiet } = {}) {
  let family = rec.family || baseName(rec.name).replace(/\.[^.]+$/, '');
  // two files can share a family (Inter-Bold vs Inter-Thin): keep them apart so
  // each one can be rasterized and shipped on its own
  if (customFonts.some((f) => f.family === family && f.name !== rec.name)) {
    family = rec.full || rec.subfamily ? `${rec.family || family} ${rec.subfamily || rec.full}`.trim() : `${family} ${customFonts.length + 1}`;
  }
  const url = rec.url || (rec.dataBase64 ? `data:font/${rec.format || 'ttf'};base64,${rec.dataBase64}` : null);
  if (!url) return null;
  const entry = {
    name: rec.name, family,
    ext: rec.ext || ('.' + (baseName(rec.name).split('.').pop() || 'ttf')),
    format: rec.format || 'truetype',
    url, dataBase64: rec.dataBase64 || '',
    coverage: rec.coverage || null,
  };
  const at = customFonts.findIndex((f) => f.name === entry.name);
  if (at >= 0) customFonts[at] = entry; else customFonts.push(entry);
  try {
    const ff = new FontFace(family, `url("${url}")`);
    await ff.load();
    document.fonts.add(ff);
    fontCache.add(family);
    return entry;
  } catch (e) {
    if (!quiet) status(`Could not load “${family}” (${e && e.message ? e.message : e}).`, true);
    return entry;
  }
}
function setFontOn(ctx, family, size, weight, variations) {
  const w = +weight || 0;
  ctx.font = `${w && w !== 400 ? `${w} ` : ''}${size}px "${family}"`;
  const v = (variations != null && variations !== '') ? variations : FONT_VARIATIONS[family];
  try { ctx.fontVariationSettings = v || 'normal'; } catch (e) { /* unsupported */ }
}
async function ensureFont(family, weight) {
  if (!family) return false;
  if (fontCache.has(family)) return true;
  const src = fontUrlFor(family);
  if (!src) return false;
  try {
    const ff = new FontFace(family, `url("${src}")`, weight ? { weight: String(weight) } : undefined);
    await ff.load();
    document.fonts.add(ff);
    fontCache.add(family);
    await document.fonts.ready;
    return true;
  } catch (e) { return false; }
}
// ---------------------------------------------------- glyph coverage --
// A canvas never says a font lacks a character: it quietly draws it with a
// system font, so "SÂMBĂTĂ" in a font without Ă came out in two typefaces. The
// main process reads each font's cmap (core/fonts.js readCmapRanges); here a
// missing letter is drawn from the font's *own* glyphs instead:
//   1. the other Romanian form (ș ↔ ş, ț ↔ ţ — comma below vs cedilla);
//   2. the base letter plus its accent, the accent taken from the font's
//      spacing mark (ˆ ¸ ´ ¨ …) or, for a breve the font does not have,
//      drawn as a crescent the thickness of the font's stems;
//   3. only when the base letter is missing too does the system font step in —
//      and the caller is told, so the panel can say so.
function fontCoverage(family) {
  const c = customFont(family);
  if (c) return c.coverage || null;
  const b = bundledFont(family);
  return b ? b.coverage || null : null;
}
function fontHas(family, ch) {
  const r = fontCoverage(family);
  if (!r || !ch) return true;                // unknown coverage (woff): trust the font
  const cp = ch.codePointAt(0);
  if (cp <= 0x20) return true;
  let lo = 0, hi = r.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (cp < r[mid][0]) hi = mid - 1;
    else if (cp > r[mid][1]) lo = mid + 1;
    else return true;
  }
  return false;
}
const GLYPH_ALTERNATES = { 'ș': 'ş', 'ş': 'ș', 'ț': 'ţ', 'ţ': 'ț', 'Ș': 'Ş', 'Ş': 'Ș', 'Ț': 'Ţ', 'Ţ': 'Ț' };
// combining mark -> the font's spacing form of the same accent
const MARK_SPACING = {
  '\u0300': ['`'], '\u0301': ['\u00B4'], '\u0302': ['\u02C6', '^'], '\u0303': ['\u02DC', '~'],
  '\u0304': ['\u00AF'], '\u0306': ['\u02D8'], '\u0307': ['\u02D9'], '\u0308': ['\u00A8'],
  '\u030A': ['\u02DA', '\u00B0'], '\u030B': ['\u02DD'], '\u030C': ['\u02C7'],
  '\u0326': [','], '\u0327': ['\u00B8', ','], '\u0328': ['\u02DB'],
};
const MARK_BELOW = new Set(['\u0326', '\u0327', '\u0328']);
// ---- the fallback table: the plain letter for an accented or special letter (Ț→T, Ș→S, Ă→A, Ł→L, ß→SS …) ----
// Most accented letters decompose (Ț = T + comma below), so their plain letter is found by dropping the mark. The letters that are
// not an accent on another letter are listed here. The Translations dialog (Letters tab) shows every letter the languages need and
// lets any entry be changed: project.i18n.fallback holds those edits.
const PLAIN_SPECIAL = {
  'Ł': 'L', 'ł': 'l', 'Ø': 'O', 'ø': 'o', 'Đ': 'D', 'đ': 'd', 'Ð': 'D', 'ð': 'd', 'Þ': 'TH', 'þ': 'th',
  'Æ': 'AE', 'æ': 'ae', 'Œ': 'OE', 'œ': 'oe', 'ß': 'ss', 'ẞ': 'SS', 'ı': 'i', 'ĸ': 'k', 'Ŋ': 'N', 'ŋ': 'n',
  'Ħ': 'H', 'ħ': 'h', 'Ŧ': 'T', 'ŧ': 't', 'Ƶ': 'Z', 'ƶ': 'z', 'ȷ': 'j', 'Ə': 'E', 'ə': 'e', 'Ɵ': 'O', 'ɵ': 'o',
};
function plainLetterOf(ch, useOwn = true) {
  const own = useOwn && project && project.i18n && project.i18n.fallback && project.i18n.fallback[ch];
  if (own) return String(own);
  if (PLAIN_SPECIAL[ch]) return PLAIN_SPECIAL[ch];
  const base = [...ch.normalize('NFD')].filter((c) => !/\p{M}/u.test(c)).join('');
  return base && base !== ch ? base : '';
}
// what to do when the glyph font lacks a letter: 'compose' (the font's own letter + accent, then the plain letter),
// 'plain' (always the plain letter from the table) or 'system' (a system font fills in — two typefaces in one word)
function missingMode() { return (project && project.i18n && project.i18n.missing) || 'compose'; }
// how one character is drawn with this family: as itself, as an alternate form,
// composed from base + accent, or (last resort) by the system font
function glyphPlan(family, ch) {
  if (fontHas(family, ch)) return { how: 'native', ch };
  const alt = GLYPH_ALTERNATES[ch];
  if (alt && fontHas(family, alt)) return { how: 'alternate', ch: alt };
  const mode = missingMode();
  const parts = [...ch.normalize('NFD')];
  if (mode !== 'plain' && parts.length > 1 && fontHas(family, parts[0])) {
    const marks = parts.slice(1).map((m) => {
      const spacing = (MARK_SPACING[m] || []).find((g) => fontHas(family, g));
      return { mark: m, glyph: spacing || null, below: MARK_BELOW.has(m) };
    });
    if (marks.every((m) => m.glyph || m.mark === '\u0306')) return { how: 'composed', base: parts[0], marks };
  }
  // the plain letter from the fallback table, if the font has it (a system font is the last resort)
  if (mode !== 'system') {
    const pl = plainLetterOf(ch);
    if (pl && [...pl].every((c) => fontHas(family, c))) return { how: 'plain', ch: pl, from: ch };
  }
  return { how: 'system', ch };
}
// the characters of `text` this family cannot draw natively, by how they end up
function coverageReport(family, text) {
  const out = { alternate: [], composed: [], plain: [], system: [] };
  for (const ch of new Set([...String(text || '')])) {
    if (/\s/.test(ch)) continue;
    const p = glyphPlan(family, ch);
    if (p.how !== 'native') out[p.how].push(ch);
  }
  return out;
}
function coverageSummary(family, text) {
  const r = coverageReport(family, text);
  const bits = [];
  if (r.alternate.length) bits.push(`${r.alternate.join(' ')} drawn in its other form`);
  if (r.composed.length) bits.push(`${r.composed.join(' ')} composed from the font's own letter + accent`);
  if (r.plain.length) bits.push(`${r.plain.map((c) => `${c}→${plainLetterOf(c)}`).join(' ')} drawn as the plain letter`);
  if (r.system.length) bits.push(`${r.system.join(' ')} not in the font — a system font fills in`);
  return { ...r, native: !bits.length, text: bits.join(' · ') };
}
// Lay a string out with the current ctx.font (textAlign left, alphabetic
// baseline): plain runs stay one fillText (kerning kept), a composed letter is
// its base glyph plus accent pieces. Returns the pieces and the ink box.
const runCache = new Map();
function layoutRun(c, family, text) {
  const key = `${c.font}|${c.fontVariationSettings || ''}|${family}|${text}`;
  const hit = runCache.get(key);
  if (hit) return hit;
  const px = /(\d+(?:\.\d+)?)px/.exec(c.font);
  const size = (px && parseFloat(px[1])) || 32;
  const pieces = [];
  let x = 0, buf = '';
  let L = 0, R = 0, A = 0, D = 0, any = false;
  const ink = (l, r, a, d) => {
    if (!any) { L = l; R = r; A = a; D = d; any = true; return; }
    L = Math.min(L, l); R = Math.max(R, r); A = Math.max(A, a); D = Math.max(D, d);
  };
  const flush = () => {
    if (!buf) return;
    const m = c.measureText(buf);
    pieces.push({ kind: 'text', s: buf, x, y: 0 });
    ink(x - (m.actualBoundingBoxLeft || 0), x + (m.actualBoundingBoxRight || 0), m.actualBoundingBoxAscent || 0, m.actualBoundingBoxDescent || 0);
    x += m.width;
    buf = '';
  };
  let stem = 0;
  const stemWidth = () => {
    if (!stem) {
      const m = c.measureText('l');
      stem = Math.max(1, Math.min(size * 0.2, (m.actualBoundingBoxLeft || 0) + (m.actualBoundingBoxRight || 0) || size * 0.1));
    }
    return stem;
  };
  for (const ch of [...String(text == null ? '' : text)]) {
    const plan = glyphPlan(family, ch);
    if (plan.how !== 'composed') { buf += plan.ch; continue; }
    flush();
    const bm = c.measureText(plan.base);
    pieces.push({ kind: 'text', s: plan.base, x, y: 0 });
    const bl = x - (bm.actualBoundingBoxLeft || 0), br = x + (bm.actualBoundingBoxRight || 0);
    let top = -(bm.actualBoundingBoxAscent || size * 0.7), bottom = bm.actualBoundingBoxDescent || 0;
    ink(bl, br, -top, bottom);
    const cx = (bl + br) / 2;
    const gap = Math.max(1, size * 0.06);
    for (const mk of plan.marks) {
      if (mk.glyph) {
        const mm = c.measureText(mk.glyph);
        const mw = (mm.actualBoundingBoxRight || 0) - (mm.actualBoundingBoxLeft || 0);
        const gx = cx - mw / 2;
        const gy = mk.below
          ? bottom + gap + (mm.actualBoundingBoxAscent || 0)
          : top - gap - (mm.actualBoundingBoxDescent || 0);
        pieces.push({ kind: 'text', s: mk.glyph, x: gx, y: gy });
        const a = -(gy - (mm.actualBoundingBoxAscent || 0)), d = gy + (mm.actualBoundingBoxDescent || 0);
        ink(gx - (mm.actualBoundingBoxLeft || 0), gx + (mm.actualBoundingBoxRight || 0), a, d);
        if (mk.below) bottom = d; else top = -a;
      } else {
        // a breve: a crescent as wide as half the letter, as thick as its stems
        const t = stemWidth() * 0.8;
        const rx = Math.max(t * 1.6, (br - bl) * 0.28), ry = Math.max(t * 1.2, rx * 0.55);
        const yb = top - gap;                  // bottom of the crescent
        const yc = yb - ry;                    // centre line of the ellipse
        const path = new Path2D();
        path.ellipse(cx, yc, rx, ry, 0, 0, Math.PI, false);
        path.ellipse(cx, yc, Math.max(0.5, rx - t), Math.max(0.5, ry - t), 0, Math.PI, 0, true);
        path.closePath();
        pieces.push({ kind: 'path', path });
        ink(cx - rx, cx + rx, -(yc - t * 0.2), yc + ry);
        top = yc - t * 0.2;
      }
    }
    x += bm.width;
  }
  flush();
  const run = { pieces, width: x, left: any ? -L : 0, right: any ? R : 0, asc: any ? A : 0, desc: any ? D : 0 };
  if (runCache.size > 2000) runCache.clear();
  runCache.set(key, run);
  return run;
}
function runFill(c, run, ox = 0, oy = 0) {
  for (const p of run.pieces) {
    if (p.kind === 'text') c.fillText(p.s, ox + p.x, oy + p.y);
    else { c.save(); c.translate(ox, oy); c.fill(p.path); c.restore(); }
  }
}
function runStroke(c, run, ox = 0, oy = 0) {
  for (const p of run.pieces) {
    if (p.kind === 'text') c.strokeText(p.s, ox + p.x, oy + p.y);
    else { c.save(); c.translate(ox, oy); c.stroke(p.path); c.restore(); }
  }
}
// every non-ASCII letter a language writes in its weekday and month names
function languageChars(tag) {
  const out = new Set();
  try { Intl.getCanonicalLocales(tag); } catch (e) { return ''; }   // a hand-typed or imported tag that is not a locale
  for (const kind of ['week', 'month']) {
    for (const form of ['short', 'long']) {
      for (const n of localeNames(kind, tag, form)) {
        for (const ch of [...n.toLocaleUpperCase(tag), ...n.toLocaleLowerCase(tag)]) if (ch.codePointAt(0) > 0x7e) out.add(ch);
      }
    }
  }
  return [...out].join('');
}
function fillFontSelect(sel) {
  sel.innerHTML = '';
  if (sel.id === 'projFont') {
    const o = document.createElement('option');
    o.value = ''; o.textContent = `Not set (new glyphs use ${DEFAULT_GLYPH_FONT})`;
    sel.appendChild(o);
  }
  const cats = [];
  const addTo = (label, f) => {
    let g = cats.find((x) => x.label === label);
    if (!g) { g = document.createElement('optgroup'); g.label = label; cats.push(g); sel.appendChild(g); }
    const o = document.createElement('option');
    o.value = f.family; o.textContent = f.family;
    g.appendChild(o);
  };
  for (const f of customFonts) addTo('Project fonts', f);
  for (const f of BUNDLED_FONTS) addTo(f.cat || 'Bundled', f);
  sel.value = sel.id === 'projFont' ? ((project && project.font) || '') : glyphFont;
  if (sel.id === 'projFont' && typeof updateFontDetectButton === 'function') updateFontDetectButton();
}
const DEFAULT_GLYPH_FONT = 'Open Sans';   // a plain sans with every Latin accent; Orbitron (techno) is a choice, not the default

// font_#_0-9 style asset naming rules from the watchface specification
let glyphSetSeq = 1;
function nextDigitPrefix() {
  const used = project.images
    .map((i) => /^font_(\d+)_\d+\.png$/.exec(i.name))
    .filter(Boolean).map((m) => +m[1]);
  let n = 1;
  while (used.includes(n)) n++;
  glyphSetSeq = n + 1;
  return `font_${n}`;
}

// Paint one glyph with the layer's style: solid colour, a 2-stop gradient, a
// gradient parsed from CSS, or a hollow outline — plus optional faux bold (a
// stroke of the same paint, so single-weight fonts get a real bold) and italic
// (a 0.212 slant, applied by the caller as a transform). `gx`/`gy` place the
// gradient back over the glyph cell when the context is already translated.
// `run` is the layoutRun() of the text, so a letter the font lacks is drawn from
// the font's own glyphs (see glyphPlan) in every one of these passes.
function paintGlyph(c, st, run, cellW, cellH, gx, gy) {
  const t = st.fill || 'solid';
  const color = st.color || '#ffffff';
  const box = { x: gx, y: gy, w: cellW, h: cellH };
  if (t === 'gradient') c.fillStyle = linearFill(c, box, st.angle == null ? 90 : +st.angle, [[st.from || color, 0], [st.to || '#000000', 1]]);
  else if (t === 'css') c.fillStyle = cssGradientFill(c, { cssGradient: st.css, color }, box);
  else c.fillStyle = color;
  // visibility aids: a border (the glyph grown by borderWidth) and a drop shadow, both painted
  // behind the fill. The shadow is cast by an off-canvas copy, so only the shadow lands here.
  const bw = Math.max(0, +st.borderWidth || 0);
  const sx = +st.shadowX || 0, sy = +st.shadowY || 0, sb = Math.max(0, +st.shadowBlur || 0);
  if (t !== 'outline' && (bw > 0 || sx || sy || sb)) {
    const grow = (fn) => {
      fn(0, 0);
      if (bw > 0) {
        const steps = Math.max(8, Math.min(24, Math.round(bw * 8)));
        for (let i = 0; i < steps; i++) { const a2 = (i / steps) * Math.PI * 2; fn(Math.cos(a2) * bw, Math.sin(a2) * bw); }
      }
    };
    if (sx || sy || sb) {
      const OFF = 4000;
      c.save();
      c.shadowColor = st.shadowColor || '#000000';
      c.shadowBlur = sb; c.shadowOffsetX = sx + OFF; c.shadowOffsetY = sy;
      c.fillStyle = '#000000';
      grow((dx, dy) => runFill(c, run, dx - OFF, dy));
      c.restore();
    }
    if (bw > 0) {
      c.save();
      c.fillStyle = st.borderColor || '#000000';
      grow((dx, dy) => runFill(c, run, dx, dy));
      c.restore();
    }
  }
  if (t === 'outline') {
    // A stroked glyph puts a join disc on every corner, and at a sharp angle that
    // disc creeps into the letter ("renders inside the number"). Draw the
    // silhouette dilated by the outline width, then carve the glyph back out:
    // a true outline that never covers the inside, sharp corners included.
    const w = Math.max(1, +st.outlineWidth || 2) + (st.bold ? Math.max(1, Math.round((st.size || 48) / 18)) : 0);
    c.save();
    c.fillStyle = st.outlineColor || color;
    runFill(c, run);
    const steps = Math.max(8, Math.min(24, Math.round(w * 8)));
    for (let i = 0; i < steps; i++) {
      const a2 = (i / steps) * Math.PI * 2;
      runFill(c, run, Math.cos(a2) * w, Math.sin(a2) * w);
    }
    c.globalCompositeOperation = 'destination-out';
    runFill(c, run);
    c.restore();
    return;
  }
  if (st.bold) {
    c.lineJoin = 'round';
    c.miterLimit = 2;
    c.lineWidth = Math.max(1, Math.round((st.size || 48) / 18));
    c.strokeStyle = c.fillStyle;
    runStroke(c, run);
  }
  runFill(c, run);
}

// Draw a set of glyphs from one font into transparent PNGs and register them.
// mono=true shares one cell width so digits line up; entries are {tag,char}.
// `style` carries the glyph styling (fill type, gradient, outline, bold,
// italic); `replace` keeps the existing file names so a layer can be
// restyled in place instead of piling up a new set.
//   metricsRef  extra strings whose height the cell must also fit — separators
//               pass the digits, so colon.png gets the digits' exact cell
//               height and baseline and lines up when placed at the same Y
//   align       where the ink sits in a shared (mono) cell: center/left/right
// The returned names carry `.coverage`: the characters the font could not
// draw natively (see coverageReport).
// How many px of room a border / shadow adds around every glyph picture, beyond the plain cell.
function glyphAidExtra(st) {
  const size = +st.size || 48;
  const aid = Math.ceil((+st.borderWidth || 0) + Math.max(Math.abs(+st.shadowX || 0), Math.abs(+st.shadowY || 0)) + (+st.shadowBlur || 0) * 1.5);
  if (!aid || st.fill === 'outline') return 0;
  const base = Math.max(1, Math.round(size / 28), Math.round(st.outlineWidth != null ? +st.outlineWidth : 2) + 1);
  return Math.max(0, aid + 1 - base);
}
async function genGlyphImages(entries, opts = {}) {
  const {
    size = glyphOpts.size, color = glyphOpts.color, prefix = null, mono = true,
    family = null, weight = glyphOpts.weight, variations = glyphOpts.variations,
    replace = false, style = null, cellH = 0, metricsRef = null, align = 'center',
  } = opts;
  const st = { fill: 'solid', color, size, ...(style || {}) };
  const fam = family || glyphFont;
  if (!await ensureFont(fam, weight)) throw new Error(`Font not available: ${fam}`);
  const chars = entries.map((e) => e.char).join('');
  try { await document.fonts.load(`${weight && weight !== 400 ? weight + ' ' : ''}${size}px "${fam}"`, chars); } catch (e) { /* keep going */ }
  const meas = document.createElement('canvas').getContext('2d');
  setFontOn(meas, fam, size, weight, variations);
  // An outline ring is drawn outside the glyph, so the cell always reserves room
  // for it — that also keeps the cell size the same when the fill type changes,
  // so toggling Solid/Outline never shifts the digits around.
  // (2 is the outline width a style starts with — the same default for a set
  // generated from the font library, so every cell of a size has one height)
  const aidPad = Math.ceil((+st.borderWidth || 0) + Math.max(Math.abs(+st.shadowX || 0), Math.abs(+st.shadowY || 0)) + (+st.shadowBlur || 0) * 1.5);
  const pad = Math.max(1, Math.round(size / 28), Math.round(st.outlineWidth != null ? +st.outlineWidth : 2) + 1, aidPad ? aidPad + 1 : 0);
  const info = entries.map((e) => {
    const run = layoutRun(meas, fam, e.char);
    return {
      e, run,
      left: run.left,
      right: run.right,
      asc: run.asc || (/\S/.test(e.char) ? size * 0.8 : 0),
      desc: run.desc,
    };
  });
  const refs = (metricsRef || []).map((t) => layoutRun(meas, fam, t));
  const ascent = Math.ceil(Math.max(0, ...info.map((i) => i.asc), ...refs.map((r) => r.asc)));
  const descent = Math.ceil(Math.max(0, ...info.map((i) => i.desc), ...refs.map((r) => r.desc)));
  // cellH forces a taller cell while keeping the ink where it is (at the top):
  // that is how the degree sign is rasterised as a superscript.
  const H = cellH ? Math.max(1, Math.round(cellH)) : Math.max(1, ascent + descent + pad * 2);
  const slant = st.italic ? Math.ceil(H * 0.212) : 0;
  const wide = Math.ceil(Math.max(...info.map((i) => i.left + i.right)));
  const pre = prefix || nextDigitPrefix();
  const names = [];
  for (const i of info) {
    const cw = Math.max(1, Math.ceil(mono ? wide : (i.left + i.right)) + pad * 2 + slant);
    const c2 = document.createElement('canvas');
    c2.width = cw; c2.height = H;
    const c = c2.getContext('2d');
    setFontOn(c, fam, size, weight, variations);
    c.textAlign = 'left'; c.textBaseline = 'alphabetic';
    const inkW = Math.max(0, i.left + i.right);
    c.save();
    const free = cw - inkW - slant - pad * 2;
    const lead = align === 'left' ? 0 : align === 'right' ? free : free / 2;
    const tx = pad + lead + i.left + slant;
    const ty = pad + ascent;
    c.translate(tx, ty);
    if (st.italic) c.transform(1, 0, -0.212, 1, 0, 0);
    // paint after the transform, offsetting the gradient so it still spans the cell
    paintGlyph(c, st, i.run, cw, H, -tx, -ty);
    c.restore();
    // an in-place re-render must keep the existing file names (`replace`), a
    // fresh set must never overwrite one that is already in the project
    const want = i.e.name || `${pre}_${i.e.tag}.png`;
    const name = replace ? want : uniqImageName(want);
    addProjectImage(name, c2, { replace });
    names.push(name);
  }
  await loadAllImages();
  names.coverage = coverageReport(fam, entries.map((e) => e.char).join(''));
  return names;
}

// simple non-glyph artwork (analog hands)
function drawHandCanvas(w, h, pivotY, color = '#ffffff', width = 8) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  g.fillStyle = color;
  const x = w / 2;
  const r = Math.min(width, w) / 2;
  const round = (yy1, yy2) => {
    g.beginPath();
    g.moveTo(x - r, yy1); g.lineTo(x + r, yy1); g.lineTo(x + r, yy2); g.lineTo(x - r, yy2);
    g.closePath(); g.fill();
    g.beginPath(); g.arc(x, yy1, r, Math.PI, 0); g.fill();
    g.beginPath(); g.arc(x, yy2, r, 0, Math.PI); g.fill();
  };
  round(6, pivotY);
  return c;
}
// --------------------------------------------------------------- preview values --
// Normalisers used to size the reading (the design spec caps the digits per type).
function clamp01(v) { return Math.max(0, Math.min(1, v)); }
function pad2(v) { return String(v == null ? 0 : v).replace(/[^0-9]/g, '').padStart(2, '0').slice(-2); }

// full-scale value per data type — the denominator for level/progress widgets
let EDIT_TYPES = [];
let DT_MAX = {};                      // the value a reading is full at (core/datatypes.js)
function dtValue(key) {
  if (key == null) return 0;
  if (Object.prototype.hasOwnProperty.call(testData, key)) return testData[key];
  const d = dtByKey(key);
  return d && d.preview != null ? d.preview : 0;
}
// the string a Text layer shows: the reading when it follows one, else its own text
function textOf(e) {
  if (e && !e.dataType && previewLang && project && project.i18n && project.i18n.strings) {
    const t = (project.i18n.strings[e.id] || {})[previewLang];
    if (t) return String(t);
  }
  return e && e.dataType ? valueString(e.dataType) : String(e && e.text != null ? e.text : '');
}
// the weekday / month pictures the preview shows: the chosen language's set when the layer has one
function labelPics(e) {
  const s = previewLang && e && e.sets && e.sets[previewLang];
  return s && s.length ? s : ((e && e.images) || []);
}
function valueString(key) {
  const v = dtValue(key);
  const d = dtByKey(key);
  if (typeof v === 'number' && d && d.dot) return v.toFixed(2);
  // the watch draws the alarm as H:M, without leading zeros (07:03 shows as 7:3)
  if (key === 'ALARM_CLOCK') {
    const m = /^\s*(\d{1,2})\s*:\s*(\d{1,2})\s*$/.exec(String(v));
    if (m) return `${+m[1]}:${+m[2]}`;
  }
  return String(v);
}
function levelFraction(key, staticLevel) {
  if (!key) return clamp01((+staticLevel || 0) / 100);
  const max = DT_MAX[key] || 100;
  return clamp01(Number(dtValue(key)) / max);
}
function weekIndexS() { return Math.max(0, Math.min(6, (+dateParts.weekday || 1) - 1)); }
// What the canvas draws for the sample time/date, spelled out in Properties so
// the leading-zero switch, the alignment anchor (and the preview as a whole) can
// be checked against what the generated code asks the watch to do.
// ---- digit spacing helpers ---------------------------------------------------
const digitKinds = (e) => e && (e.kind === 'IMG_TIME' || e.kind === 'IMG_DATE' || e.kind === 'TEXT_IMG');
const spaceKey = (e) => (e.kind === 'TEXT_IMG' ? 'hSpace' : 'space');
const inkCache = new Map();
// the painted columns of a picture (the digits of a Maker set carry padding on the right)
function inkWidth(name) {
  const im = imgFor(name);
  if (!im || !im.width) return null;
  const k = `${name}:${im.width}x${im.height}`;
  if (inkCache.has(k)) return inkCache.get(k);
  const cv = document.createElement('canvas');
  cv.width = im.width; cv.height = im.height;
  const c = cv.getContext('2d');
  c.drawImage(im, 0, 0);
  let min = im.width, max = -1;
  try {
    const d = c.getImageData(0, 0, im.width, im.height).data;
    for (let x = 0; x < im.width; x++) {
      for (let y = 0; y < im.height; y++) if (d[(y * im.width + x) * 4 + 3] > 40) { if (x < min) min = x; if (x > max) max = x; break; }
    }
  } catch (err) { return null; }
  const out = max >= min ? { left: min, right: max, w: max - min + 1 } : null;
  inkCache.set(k, out);
  return out;
}
// the spacing that makes the digits sit as wide as they are painted (no padding between them)
function tightSpace(e) {
  const names = (e.images || []).filter(Boolean);
  if (!names.length) return null;
  const cell = setCell(e);
  let w = 0;
  for (const n of names) { const i = inkWidth(n); if (i && i.w > w) w = i.w; }
  return w ? w - cell.w : null;
}
// where the drag handle between the first two digits sits (device px), or null
function spaceHandlePos(e) {
  if (!digitKinds(e) || e.isCharacter || followSource(e)) return null;
  const text = digitTextFor(e).replace('-', '');
  if (text.length < 2) return null;
  const b = digitBox(e);
  const m = measureSet(e);
  const x = digitRunX(e, b) + m.cell.w + m.sp;
  return { x, y: b.y + b.h / 2 };
}
// Align as three buttons; dimmed when the value already fills the box (nothing to shift)
function ctlAlignSeg(e, title) {
  const wrap = mkEl('div', 'seg');
  wrap.style.gridTemplateColumns = 'repeat(5, 1fr)';
  const cur = e.alignH || 'LEFT';
  const b = digitBox(e);
  const idle = b.run >= b.w;
  for (const [key, label, tip] of [['LEFT', 'Left', 'The value starts at the left edge of the box'], ['CENTER_H', 'Center', 'The value is centred in the box'], ['RIGHT', 'Right', 'The value ends at the right edge of the box']]) {
    const btn = mkEl('button', 'seg-b' + (cur === key ? ' on' : ''), label);
    btn.type = 'button';
    btn.title = `${tip}${idle ? ' — the value fills the box right now, so nothing moves (turn Leading 0 off, or change the data, to see it)' : ''}`;
    btn.onclick = () => { if (cur === key) return; pushHistory(); e.alignH = key; refreshPanels(); render(); scheduleCode(); };
    wrap.appendChild(btn);
  }
  if (idle) wrap.classList.add('idle');
  if (title) wrap.title = title;
  return wrap;
}
// the spacing field with two helpers: fit to the painted width, back to 0
function ctlSpace(e) {
  const wrap = mkEl('div', 'rowctl');
  const key = spaceKey(e);
  wrap.appendChild(ctlNum(e, key));
  const tight = ctlButton('Tight', 'Spacing that puts the digits side by side as painted (removes the padding Maker sets carry). Also: drag the handle between the first two digits on the canvas.', () => {
    const v = tightSpace(e);
    if (v == null) { status('No digit pictures to measure yet.', true); return; }
    pushHistory(); e[key] = v; refreshPanels(); render(); scheduleCode();
    status(`Spacing ${v} — digits side by side as painted.`);
  });
  const reset = ctlButton('0', 'Reset the spacing to 0', () => { pushHistory(); e[key] = 0; refreshPanels(); render(); scheduleCode(); });
  wrap.appendChild(tight); wrap.appendChild(reset);
  return wrap;
}
function digitPreviewNote(e) {
  const t = digitTextFor(e);
  const isDate = e.kind === 'IMG_DATE';
  // with the live clock running the value changes every second, so the note
  // describes the rule instead of quoting a value that is stale a second later
  const sample = isDate ? `${dateParts.year}-${pad2(dateParts.month)}-${pad2(dateParts.day)}`
      : `${pad2(clock.h)}:${pad2(clock.m)}:${pad2(clock.s)}`;
  const what = liveClock ? 'the live time' : `“${t}” at ${sample}`;
  const key = `${isDate ? (e.part === 'month' || e.part === 'year' ? e.part : 'day') : (e.part || 'hour')}_zero`;
  const zero = !!+e.zero;
  const zeroTxt = `leading zero ${zero ? 'on' : 'off'} (${key}: ${zero ? 1 : 0})`;
  const b = digitBox(e);
  const cap = digitCapacity(e);
  const src = followSource(e);
  if (src) {
    return `Preview draws ${what} right after “${src.name || src.part}” (Follow) — ${zeroTxt}, with that layer's spacing and alignment.`;
  }
  const boxTxt = cap ? `a ${cap}-digit box ${Math.round(b.w)}×${Math.round(b.h)}` : `its ${Math.round(b.w)}px run`;
  const alignTxt = b.run >= b.w ? 'the value fills the box, so Align has nothing to shift'
      : e.alignH === 'RIGHT' ? 'Align Right puts the run at the box\'s right edge'
        : e.alignH === 'CENTER_H' ? 'Align Center centres the run in the box'
          : 'Align Left puts the run at the box\'s left edge';
  return `Preview draws ${what} in ${boxTxt} — ${zeroTxt} · ${alignTxt}.`;
}

// digit string a widget shows in the preview. It has to mirror what the
// generated code asks the watch for — including the leading-zero switch
// (`zero` → hour_zero / minute_zero / day_zero …): with it off the watch draws
// "9", with it on "09", and the editor has to show the same.
function padDigits(v, zero) { return zero ? pad2(v) : String(v); }
function digitTextFor(e) {
  const zero = !!+e.zero;
  switch (e.kind) {
    case 'IMG_TIME': {
      const p = e.part || 'hour';
      if (p === 'minute') return padDigits(clock.m, zero);
      if (p === 'second') return padDigits(clock.s, zero);
      if (p === 'hour12') { const h = clock.h % 12; return padDigits(h === 0 ? 12 : h, zero); }
      return padDigits(clock.h, zero);
    }
    case 'IMG_DATE': {
      const part = e.part || 'day';
      // the year is the last two digits, as the Maker's own preview draws it
      return padDigits(part === 'month' ? dateParts.month : part === 'year' ? (+dateParts.year || 0) % 100 : dateParts.day, zero);
    }
    case 'TEXT_IMG': {
      if (e.text) return String(e.text).replace(/[^0-9]/g, '');
      const d = dtByKey(e.dataType);
      // the widget shows the reading as it is (22°, 8670 steps); the data type's
      // digit count is the *box* it stays in, not a padding request
      let raw = valueString(e.dataType);
      // zero padding: the alarm shows both parts as two digits (07:03)
      if (+e.padding && e.dataType === 'ALARM_CLOCK') { const m = /^\s*(\d{1,2})\s*:\s*(\d{1,2})\s*$/.exec(String(dtValue('ALARM_CLOCK'))); if (m) raw = `${m[1].padStart(2, '0')}:${m[2].padStart(2, '0')}`; }
      // a reading with a decimal point keeps it when the layer has a dot picture
      const dotted = !!(e.dot && d && d.dot);
      // a clock-like reading (sunrise, sunset) keeps its colon when the layer has a separator picture
      const coloned = !!(e.dot && d && d.colon);
      let t = raw.replace(dotted ? /[^0-9.]/g : coloned ? /[^0-9:]/g : /[^0-9]/g, '');
      if (d && d.digits) {
        let left = d.digits, k = t.length;
        while (k > 0 && left > 0) { k--; if (t[k] !== '.' && t[k] !== ':') left--; }
        t = t.slice(k);
      }
      // zero padding fills a plain number up to the data type's digit count (battery 58 → 058)
      if (+e.padding && d && d.digits && !d.colon && !dotted && /^\d+$/.test(t)) t = t.padStart(d.digits, '0');   // not the clock-like readings: their digit count includes the colon
      // a negative reading puts the layer's minus picture in front, when it has one
      return e.negative && /^\s*-/.test(raw) && t ? '-' + t : t;
    }
    case 'IMG_LEVEL': return String(levelIndex(e));
    case 'IMG_PROGRESS': return String(progressCount(e));
    case 'IMG_WEEK': return String(weekIndexS());
    default: return '';
  }
}
function setFirstImage(e) {
  const list = (e.images || []).filter(Boolean);
  for (const n of list) { const m = imgMeta(n); if (m) return m; }
  return null;
}
function setCell(e) {
  const m = setFirstImage(e);
  if (m) return { w: m.width, h: m.height, any: true };
  const size = +e.size || 44;
  return { w: Math.max(8, Math.round(size * 0.6)), h: Math.max(8, size), any: false };
}
function setSpacing(e) {
  if (e.kind === 'TEXT_IMG') return +e.hSpace || 0;
  if (e.kind === 'IMG_TIME' || e.kind === 'IMG_DATE') return +e.space || 0;
  return 0;
}
function setUnitWidth(e) {
  const m = e.unit ? imgMeta(e.unit) : null;
  return m ? m.width + 2 : 0;
}
// `Follow` is the watch's *_follow: the value is drawn directly after the
// previous part of the same kind, using that part's spacing and alignment — the
// export then sends no startX, *_space or *_align for it, exactly like Zepp's own
// tool. Time reads hour → minute → second, a date month → day (the spec's
// "12/04" order).
const FOLLOW_ORDER = {
  IMG_TIME: ['hour', 'hour12', 'minute', 'second'],
  IMG_DATE: ['month', 'day'],
};
function followSource(e) {
  if (!+e.follow) return null;
  const order = FOLLOW_ORDER[e.kind];
  if (!order) return null;
  const idx = order.indexOf(e.part || order[0]);
  if (idx <= 0) return null;
  for (let i = idx - 1; i >= 0; i--) {
    const src = elements().find((x) => x.kind === e.kind && (x.part || order[0]) === order[i] && x !== e);
    if (src) return src;
  }
  return null;
}
// the alignment and spacing a layer really uses (a following part inherits them)
function effAlign(e) { const s = followSource(e); return s ? effAlign(s) : (e.alignH || 'LEFT'); }
function effSpace(e) { const s = followSource(e); return s ? effSpace(s) : setSpacing(e); }
// a month shown as its name: one picture out of the twelve, at its own size
function monthNameImage(e) {
  if (e.kind !== 'IMG_DATE' || !e.isCharacter) return null;
  const idx = Math.max(0, Math.min(11, (+dateParts.month || 1) - 1));
  return labelPics(e)[idx] || null;
}
// A 12-hour layer that only holds the AM / PM pictures (no digit images): which
// one the clock shows, and where. Null for every other layer.
function ampmImage(e) {
  if (e.kind !== 'IMG_TIME' || (e.part || 'hour') !== 'hour12' || (e.images || []).length) return null;
  if (!e.am && !e.pm) return null;
  const pm = clock.h >= 12;
  const name = pm ? e.pm : e.am;
  if (!name) return { name: null, x: devNum(e.x), y: devNum(e.y), w: 0, h: 0 };
  const m = imgMeta(name);
  return { name, x: devNum(pm ? e.pmX : e.amX), y: devNum(pm ? e.pmY : e.amY), w: m ? m.width : 24, h: m ? m.height : 24 };
}
function measureSet(e) {
  if (e.kind === 'IMG_DATE' && e.isCharacter) {
    const m = imgMeta(monthNameImage(e));
    const cell = setCell(e);
    const w = m ? m.width : cell.w, h = m ? m.height : cell.h;
    return { w, h, cell: { w, h }, n: 1, sp: 0 };
  }
  const cell = setCell(e);
  const text = digitTextFor(e);
  const neg = text.startsWith('-') ? imgMeta(e.negative) : null;
  const dm = /[.:]/.test(text) ? imgMeta(e.dot) : null;
  const n = Math.max(1, text.replace(/[-.:]/g, '').length);
  const sp = effSpace(e);
  return { w: n * cell.w + Math.max(0, n - 1) * sp + setUnitWidth(e) + (neg ? neg.width + sp : 0) + (dm ? dm.width + sp : 0), h: cell.h, cell, n, sp };
}
// The box a digit widget occupies. hmUI gives IMG_TIME / IMG_DATE / TEXT_IMG no
// width, so the watch lays the value out inside a box as wide as the part can
// get — hour/minute/second/day/month are two digits, a TEXT_IMG reading as many
// as its data type can show — and `align` places the value *inside* that box
// (Zepp's own tool does the same: getImgArrAfterAlign shifts the run by
// `u - b` / `(u - b) / 2` / 0, and not at all once the run is wider than the
// box). That is why a reading stays put when it grows (9:00 → 10:00) and why a
// value that fills the box looks the same in every align mode. The box is
// anchored at the layer's X — the startX the export sends — so it never jumps.
function digitCapacity(e) {
  if (e.kind === 'IMG_DATE' && e.isCharacter) return 0;   // a name has no fixed width
  if (e.kind === 'IMG_TIME' || e.kind === 'IMG_DATE') return 2;
  if (e.kind === 'TEXT_IMG') {
    if (e.isCharacter) return 0;             // month names have no fixed width
    const d = dtByKey(e.dataType);
    return (d && d.digits) || 0;
  }
  return 0;                                  // IMG_WEEK: one image, no align
}
function digitBox(e) {
  const m = measureSet(e);
  // a following part sits directly after the part it follows
  const sb = followSource(e) ? digitBox(followSource(e)) : null;
  const x = sb ? sb.x + sb.w : devNum(e.x);
  const y = sb ? sb.y : devNum(e.y);
  const cap = digitCapacity(e);
  const dotM = e.kind === 'TEXT_IMG' && e.dot && ((dtByKey(e.dataType) || {}).dot || (dtByKey(e.dataType) || {}).colon) ? imgMeta(e.dot) : null;
  const capW = cap ? cap * m.cell.w + Math.max(0, cap - 1) * m.sp + setUnitWidth(e) + (dotM ? dotM.width + m.sp : 0) : 0;
  const explicit = e.kind === 'TEXT_IMG' ? devNum(e.w) : 0;   // TEXT_IMG may carry a width
  return { x, y, w: Math.max(explicit, capW, m.w), h: m.h, anchor: x, run: m.w };
}
// where the value's own run starts inside that box (the value is what grows and
// shrinks, the box does not)
function digitRunX(e, b) {
  const run = b.run == null ? b.w : b.run;
  if (run >= b.w) return b.x;
  const mode = effAlign(e);
  if (mode === 'RIGHT') return b.x + b.w - run;
  if (mode === 'CENTER_H') return b.x + (b.w - run) / 2;
  return b.x;
}
function levelIndex(e) {
  const n = Math.max(1, (e.images || []).length);
  const frac = levelFraction(e.dataType, e.level);
  return Math.max(0, Math.min(n - 1, Math.round(frac * (n - 1))));
}
function progressCount(e) {
  const n = Math.max(1, (e.images || []).length);
  const frac = levelFraction(e.dataType, e.level);
  return Math.max(0, Math.min(n, Math.round(frac * n)));
}

// --------------------------------------------------------------------- boxes --
// On-screen box of a widget in device pixels (used for hit-testing, snapping,
// selection frames and the resize handles).
function elBox(e) {
  const W = dev().w, H = dev().h;
  const num = (v, d = 0) => (Number.isFinite(+v) ? +v : d);
  switch (e.kind) {
    case 'CIRCLE':
    case 'ARC_PROGRESS': {
      const r = Math.max(1, num(e.radius, 60));
      return { x: num(e.centerX) - r, y: num(e.centerY) - r, w: r * 2, h: r * 2 };
    }
    case 'TIME_POINTER': case 'DATE_POINTER': return { x: 0, y: 0, w: W, h: H };
    case 'BAR': {
      const len = Math.max(1, num(e.length, 100)), lw = Math.max(1, num(e.lineWidth, 10));
      return e.vertical ? { x: num(e.x), y: num(e.y), w: lw, h: len } : { x: num(e.x), y: num(e.y), w: len, h: lw };
    }
    case 'IMG_POINTER': return pointerBox(e);
    case 'IMG':
    case 'IMG_ANIM':
    case 'IMG_STATUS':
    case 'IMG_CLICK': {
      const m = imgMeta(e.kind === 'IMG_ANIM' ? (e.frames || [])[0] : pictureOf(e))
        || (e.kind === 'IMG_ANIM' ? imgMeta((e.frames || []).find(Boolean)) : null);
      const w = num(e.w, 0) || (m ? m.width : 60);
      const h = num(e.h, 0) || (m ? m.height : 60);
      if (e.solarDial?.role === 'marker') {
        const point = solarDialPoint(e.solarDial, solarPreviewState().angle);
        return { x: Math.round(point.x - w / 2), y: Math.round(point.y - h / 2), w, h };
      }
      return { x: num(e.x), y: num(e.y), w, h };
    }
    case 'TEXT': return { x: num(e.x), y: num(e.y), w: num(e.w, 200), h: num(e.h, 40) };
    case 'IMG_TIME':
    case 'IMG_WEEK':
    case 'IMG_DATE':
    case 'TEXT_IMG': {
      const ampm = ampmImage(e);
      if (ampm) return { x: ampm.x, y: ampm.y, w: ampm.w, h: ampm.h };
      return digitBox(e);
    }
    case 'IMG_LEVEL': {
      const m = setFirstImage(e);
      return { x: num(e.x), y: num(e.y), w: num(e.w, 0) || (m ? m.width : 100), h: num(e.h, 0) || (m ? m.height : 100) };
    }
    case 'IMG_PROGRESS': {
      const m = setFirstImage(e);
      const n = Math.max(1, (e.images || []).length);
      const cw = m ? m.width : 20, ch = m ? m.height : 20;
      const spread = num(e.spread, 24);
      if (Array.isArray(e.positions) && e.positions.length) {
        const xs = e.positions.map((q) => +q[0]), ys = e.positions.map((q) => +q[1]);
        return { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs) + cw, h: Math.max(...ys) - Math.min(...ys) + ch };
      }
      return { x: num(e.x), y: num(e.y), w: cw + (n - 1) * spread, h: ch };
    }
    case 'ARC': return { x: num(e.x), y: num(e.y), w: num(e.w, 100), h: num(e.h, 100) };
    case 'FILL_RECT':
    case 'STROKE_RECT': return { x: num(e.x), y: num(e.y), w: num(e.w, 100), h: num(e.h, 100) };
    default: return { x: num(e.x), y: num(e.y), w: num(e.w, 100), h: num(e.h, 100) };
  }
}
// IMG_POINTER (docs: hmUI.widget.IMG_POINTER): center_x/center_y is the pivot on
// the screen, x/y the pivot *inside the pointer image* — so the unrotated image
// sits with its own (x, y) on the screen's (centerX, centerY).
function pointerBox(e) {
  const m = imgMeta(e.src);
  const w = m ? m.width : 20, h = m ? m.height : 60;
  return { x: devNum(e.centerX) - devNum(e.x), y: devNum(e.centerY) - devNum(e.y), w, h };
}
// Bounding box of several boxes / of the current selection. Align, distribute
// and group dragging all work on this box, so what the panel promises is what
// the canvas shows.
function devNum(v, d = 0) { return Number.isFinite(+v) ? +v : d; }
function unionBox(boxes) {
  const x = Math.min(...boxes.map((b) => b.x)), y = Math.min(...boxes.map((b) => b.y));
  const x1 = Math.max(...boxes.map((b) => b.x + b.w)), y1 = Math.max(...boxes.map((b) => b.y + b.h));
  return { x, y, w: x1 - x, h: y1 - y };
}
function selBox(sel) { return unionBox(sel.map((e) => elBox(e))); }
function moveEl(e, dx, dy) {
  if (e.kind === 'CIRCLE' || e.kind === 'ARC_PROGRESS') {
    e.centerX = Math.round((+e.centerX || 0) + dx);
    e.centerY = Math.round((+e.centerY || 0) + dy);
    return;
  }
  if (e.kind === 'TIME_POINTER' || e.kind === 'IMG_POINTER' || e.kind === 'DATE_POINTER') {
    e.centerX = Math.round((+e.centerX || 0) + dx);
    e.centerY = Math.round((+e.centerY || 0) + dy);
    return;
  }
  e.x = Math.round((+e.x || 0) + dx);
  e.y = Math.round((+e.y || 0) + dy);
}
function placeEl(e, x, y) {
  const b = elBox(e);
  moveEl(e, Math.round(x - b.x), Math.round(y - b.y));
}

// ------------------------------------------------------------------- rendering --
// a layer can be tied to the half of the day it shows in (a lit AM / PM label)
// an Image layer with 2+ pictures is a variants layer: the preview shows variantIdx
function variantList(e) {
  return e && e.kind === 'IMG' && Array.isArray(e.images) && e.images.filter(Boolean).length >= 2 ? e.images.filter(Boolean) : null;
}
// a variants layer with start hours follows the time of day (the preview clock), else the Variant selector
function variantIndexOf(e, n) {
  const hs = e && e.variantHours;
  if (Array.isArray(hs) && hs.length === n && hs.every((x) => Number.isFinite(+x))) {
    const h = (+clock.h || 0) + (+clock.m || 0) / 60;
    let b = -1, mx = 0;
    for (let i = 0; i < n; i++) { if (+hs[i] > +hs[mx]) mx = i; if (+hs[i] <= h && (b < 0 || +hs[i] > +hs[b])) b = i; }
    return b < 0 ? mx : b;
  }
  return variantIdx % n;
}
function pictureOf(e) {
  const v = variantList(e);
  if (v && e.solarDial) {
    const state = solarPreviewState();
    return v[e.solarDial.role === 'sky' ? state.sky : Number(!state.day)] || e.src;
  }
  if (v && typeof codeRunPick === 'function') { const p = codeRunPick(e); if (p !== undefined) return p; }
  return v ? v[variantIndexOf(e, v.length)] : e.src;
}
function variantName(e, i) {
  const v = variantList(e);
  const n = e && e.variantNames && e.variantNames[i];
  return n || (v && v[i] ? String(v[i]).replace(/^.*\//, '').replace(/\.png$/i, '') : `Variant ${i + 1}`);
}
// ---- complication slots: a layer can belong to one choice of a slot -------------------------
let editPick = {};                      // slot editId → the choice the preview shows
const editSlotOf = (id) => elements().find((x) => x.kind === 'EDIT_SLOT' && String(x.editId) === String(id));
function slotType(slot) { return editPick[slot.editId] || slot.defaultType || ((slot.optionalTypes || [])[0] || {}).type || ''; }
function editAllows(e) {
  if (e.editSlot == null || e.editSlot === '') return true;
  const slot = editSlotOf(e.editSlot);
  return !slot || e.editType === slotType(slot);
}
let editSlotId = null;                  // the complication whose choices the second pill lists
// One row, two pills: pick a complication, then what it shows (the choices that complication offers)
function syncEditSels() {
  const host = $('editSels');
  if (!host) return;
  host.innerHTML = '';
  const slots = project ? elements().filter((e) => e.kind === 'EDIT_SLOT' && (e.optionalTypes || []).length) : [];
  host.hidden = !slots.length;
  if (!slots.length) return;
  if (!slots.some((x) => String(x.editId) === String(editSlotId))) editSlotId = slots[0].editId;
  const cur = slots.find((x) => String(x.editId) === String(editSlotId));
  const pill = (title, opts, value, onchange) => {
    const sel = document.createElement('select');
    sel.title = title;
    for (const [v, t] of opts) { const o = document.createElement('option'); o.value = v; o.textContent = t; sel.appendChild(o); }
    sel.value = value; sel.onchange = () => onchange(sel.value);
    return sel;
  };
  if (slots.length > 1) {
    host.appendChild(pill('Which complication the next pill is about', slots.map((x) => [String(x.editId), x.name || `Complication ${x.editId}`]), String(cur.editId), (v) => { editSlotId = v; syncEditSels(); }));
    const lbl = document.createElement('span'); lbl.className = 'slot-lbl'; lbl.textContent = 'shows'; host.appendChild(lbl);
  } else {
    const lbl = document.createElement('span'); lbl.className = 'slot-lbl'; lbl.textContent = `${cur.name || 'Complication'} shows`; host.appendChild(lbl);
  }
  host.appendChild(pill(`What the wearer has picked for “${cur.name || 'complication'}” on the watch — the face below shows that choice`,
    cur.optionalTypes.map((o) => [o.type, (dtByKey(o.type) || {}).label || o.type]), slotType(cur), (v) => { editPick[cur.editId] = v; render(); }));
}
function syncVariantSel() {
  syncEditSels();
  syncThemeSel();
  const sel = $('variantSel');
  if (!sel) return;
  const lay = project ? elements().find((e) => variantList(e) && !e.solarDial) : null;
  sel.hidden = !lay;
  if (!lay) return;
  const n = variantList(lay).length;
  sel.innerHTML = '';
  for (let i = 0; i < n; i++) {
    const o = document.createElement('option');
    o.value = String(i); o.textContent = variantName(lay, i);
    sel.appendChild(o);
  }
  variantIdx = Math.min(variantIdx, n - 1);
  sel.value = String(variantIdx);
}
// the editor has no weather data: the preview takes a sunrise at 06:30 and a sunset at 18:30 (the watch reads today's real times)
const SUN_PREVIEW = { rise: 6 * 60 + 30, set: 18 * 60 + 30 };
// "HH:MM" from Test data -> minutes since midnight (null when it is not a time)
function clockMinutes(v) {
  const m = /^\s*(\d{1,2})\s*:\s*(\d{2})/.exec(String(v == null ? '' : v));
  return m && +m[1] < 24 && +m[2] < 60 ? +m[1] * 60 + +m[2] : null;
}
function solarPreviewState() {
  return solarDialState(clock.h * 60 + clock.m, clockMinutes(testData.SUN_RISE), clockMinutes(testData.SUN_SET));
}

function drawSolarTrack(c, dial) {
  const state = solarPreviewState();
  const rad = (angle) => (angle - 90) * Math.PI / 180;
  c.save();
  c.lineWidth = 2;
  c.strokeStyle = '#536d9d';
  c.beginPath();
  c.arc(dial.centerX, dial.centerY, dial.trackRadius, 0, 2 * Math.PI);
  c.stroke();
  c.strokeStyle = '#f6be59';
  c.beginPath();
  c.arc(dial.centerX, dial.centerY, dial.trackRadius, rad(state.sunrise), rad(state.sunset));
  c.stroke();
  state.twilight.forEach((angle, index) => {
    const point = solarDialPoint(dial, angle, dial.trackRadius - 8);
    c.fillStyle = ['#dfaa81', '#b594c7', '#8299d3'][Math.floor(index / 2)];
    c.beginPath();
    c.arc(Math.round(point.x), Math.round(point.y), 2, 0, 2 * Math.PI);
    c.fill();
  });
  c.restore();
}

function whenAllows(e, h = clock.h) {
  if (!e.showWhen) return true;
  if (e.showWhen === 'sunset' || e.showWhen === 'sunrise') {
    const rise = clockMinutes(testData.SUN_RISE), set = clockMinutes(testData.SUN_SET);
    const sr = rise == null ? SUN_PREVIEW.rise : rise, ss = set == null ? SUN_PREVIEW.set : set;
    const m = h * 60 + (+clock.m || 0), day = m >= sr && m < ss;
    return (e.showWhen === 'sunset') === day;
  }
  return (e.showWhen === 'pm') === (h >= 12);
}
function showAllowed(show, mode) {
  // the customise screen draws the normal rules; the draw loop then keeps only edit-related layers
  if (mode === 'edit') return show === 'edit' || show === 'normal' || show === 'both' || show == null;
  if (show === 'edit') return false;
  if (mode === 'aod') return show === 'aod' || show === 'both';
  return show === 'normal' || show === 'both' || show == null;
}
function hexOrWhite(c) { return typeof c === 'string' && c ? c : '#ffffff'; }
function drawMissing(c, x, y, w, h) {
  c.save();
  c.strokeStyle = 'rgba(255,255,255,0.28)';
  c.setLineDash([4, 3]);
  c.lineWidth = 1;
  c.strokeRect(x + 0.5, y + 0.5, Math.max(1, w - 1), Math.max(1, h - 1));
  c.setLineDash([]);
  c.restore();
}
function drawGlyphPlaceholder(c, ch, x, y, w, h, color) {
  c.save();
  c.fillStyle = hexOrWhite(color);
  c.globalAlpha *= 0.85;
  c.font = `${Math.max(8, Math.round(h * 0.76))}px "Inter", sans-serif`;
  c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillText(ch, x + w / 2, y + h / 2 + 1);
  c.restore();
}
function put(c, name, x, y, w, h) {
  const im = imgFor(name);
  if (!im) { drawMissing(c, x, y, w, h); return false; }
  c.drawImage(im, x, y, w, h);
  return true;
}
function putRot(c, name, x, y, w, h, deg, cx, cy) {
  const im = imgFor(name);
  if (!im) { drawMissing(c, x, y, w, h); return; }
  c.save();
  c.translate(cx, cy);
  c.rotate((deg * Math.PI) / 180);
  c.drawImage(im, x - cx, y - cy, w, h);
  c.restore();
}
function drawDigits(c, e, x, y, text) {
  if (e.kind === 'IMG_DATE' && e.isCharacter) {
    const name = monthNameImage(e), m = imgMeta(name);
    if (m) c.drawImage(imgFor(name), x, y, m.width, m.height);
    else drawGlyphPlaceholder(c, String(dateParts.month), x, y, 24, 24, e.color);
    return x + (m ? m.width : 24);
  }
  const { cell, sp } = measureSet(e);
  const names = e.images || [];
  let cx = x;
  for (let i = 0; i < text.length; i++) {
    if (text[i] === '-') {
      const nm = imgMeta(e.negative);
      if (nm) { put(c, e.negative, cx, y + Math.max(0, (cell.h - nm.height) / 2), nm.width, nm.height); cx += nm.width + sp; }
      continue;
    }
    if (text[i] === '.' || text[i] === ':') {
      const dm = imgMeta(e.dot);
      if (dm) { put(c, e.dot, cx, y + Math.max(0, (cell.h - dm.height) / 2), dm.width, dm.height); cx += dm.width + sp; }
      continue;
    }
    const idx = +text[i];
    const name = names[idx];
    const im = imgFor(name);
    if (im) c.drawImage(im, cx, y, cell.w, cell.h);
    else drawGlyphPlaceholder(c, text[i], cx, y, cell.w, cell.h, e.color);
    cx += cell.w + sp;
  }
  if (e.unit) {
    const m = imgMeta(e.unit);
    // never above the cell: a unit image taller than the digits (a degree sign
    // generated for a bigger set) is drawn from the cell top instead of centred
    if (m) put(c, e.unit, cx, y + Math.max(0, (cell.h - m.height) / 2), m.width, m.height);
  }
  return cx;
}
// ------------------------------------------------------------- text styles --
// The TEXT widget on the watch takes only one flat `color` plus `text_size`,
// `font` and spacing (https://docs.zepp.com/docs/reference/device-app-api/
// newAPI/ui/widget/TEXT/) — no gradient, no outline, no bold, no italic. Those
// styles exist only in the designer: the canvas draws them live and the export
// rasterises the layer into a transparent PNG that is emitted as an IMG
// widget. core/codegen.js mirrors needsTextBake()/bakeReason() to pick the
// widget, so the two sides must stay in step.
const TEXT_FILL_TYPES = [
  { value: 'solid', label: 'Solid' },
  { value: 'gradient', label: 'Linear gradient' },
  { value: 'css', label: 'CSS gradient' },
  { value: 'outline', label: 'Outline' },
];
function textFillType(e) { return e && TEXT_FILL_TYPES.some((t) => t.value === e.fillType) ? e.fillType : 'solid'; }
function textAids(e) {
  return !!e && ((+e.borderWidth || 0) > 0 || !!(+e.shadowX || +e.shadowY || +e.shadowBlur));
}
function needsTextBake(e) {
  return !!e && e.kind === 'TEXT'
    && (textFillType(e) !== 'solid' || !!e.bold || !!e.italic || textAids(e));
}
function bakeReason(e) {
  const why = [];
  const f = textFillType(e);
  if (f === 'gradient') why.push('gradient fill');
  else if (f === 'css') why.push('CSS gradient fill');
  else if (f === 'outline') why.push('outline fill');
  if (e.bold) why.push('bold');
  if (e.italic) why.push('italic');
  if ((+e.borderWidth || 0) > 0) why.push('border');
  if (+e.shadowX || +e.shadowY || +e.shadowBlur) why.push('shadow');
  return why.join(' + ') || 'styled text';
}
// A Text layer is drawn live on the watch with the font file it ships, so a
// letter that file lacks cannot appear there (the designer can only compose
// missing letters into glyph images). '' when the font has every character.
function textMissingChars(e) {
  const fam = e && e.fontFile ? familyForFontFile(e.fontFile) : null;
  if (!fam) return '';
  // the text of the layer and every translation of it
  const tr = (project && project.i18n && project.i18n.strings && project.i18n.strings[e.id]) || {};
  const r = coverageReport(fam, [textOf(e), ...Object.values(tr)].join(''));
  return [...r.alternate, ...r.composed, ...r.plain, ...r.system].join(' ');
}
// A Text layer is drawn live on the watch with the font file it ships, so a letter that file lacks would not appear. The export
// writes the plain letter from the fallback table in its place (Ș→S) — for the text and every translation; what is stored is never changed.
function fallbackText(fam, text) {
  return [...String(text == null ? '' : text)].map((ch) => (fontHas(fam, ch) ? ch : (plainLetterOf(ch) || ch))).join('');
}
function projectForCode() {
  if (!project) return project;
  let changed = false;
  const fontOf = (e) => (e && e.kind === 'TEXT' && !e.dataType && e.fontFile ? familyForFontFile(e.fontFile) : null);
  const els = project.elements.map((e) => {
    const fam = fontOf(e); if (!fam) return e;
    const t = fallbackText(fam, e.text);
    if (t === String(e.text == null ? '' : e.text)) return e;
    changed = true; return { ...e, text: t };
  });
  let strings = project.i18n && project.i18n.strings;
  if (strings) {
    const out = {};
    for (const [id, m] of Object.entries(strings)) {
      const fam = fontOf(project.elements.find((x) => x.id === id));
      out[id] = fam ? Object.fromEntries(Object.entries(m).map(([c, t]) => { const f = fallbackText(fam, t); if (f !== t) changed = true; return [c, f]; })) : m;
    }
    strings = out;
  }
  return changed ? { ...project, elements: els, i18n: { ...project.i18n, strings } } : project;
}
// the watch has no fake-bold either: pick the heavy end of the family
function textWeight(e) { const w = +e.weight || 400; return e.bold ? Math.max(700, w) : w; }

// measured size of a Text layer as the canvas would draw it (used by the lint,
// because a baked image is clipped to the layer box while the preview is not)
let measureCanvas = null;
function textMetrics(e) {
  if (!measureCanvas) measureCanvas = document.createElement('canvas');
  const c = measureCanvas.getContext('2d');
  setFontOn(c, familyForFontFile(e.fontFile) || 'Inter', +e.size || 32, textWeight(e), e.variations);
  const lines = textOf(e).split('\n');
  const w = lines.reduce((m, l) => Math.max(m, c.measureText(l).width), 0);
  const h = lines.length * ((+e.size || 32) * 1.15 + (+e.lineSpace || 0));
  return { w, h };
}

function clamp01(v) { const n = +v; return Number.isFinite(n) ? Math.max(0, Math.min(1, n)) : 0; }

// Minimal CSS gradient parser → { type, angle, stops:[{color,pos}] } or null.
// Handles (repeating-)linear / radial / conic, `to top` or `90deg` directions,
// `NN%` stops, and any colour token the canvas accepts (#hex, names, rgb()).
function parseCssGradient(css) {
  const s = String(css || '').trim();
  const m = /^(-webkit-)?(repeating-)?(linear|radial|conic)-gradient\(([\s\S]*)\)$/i.exec(s);
  if (!m) return null;
  const type = m[3].toLowerCase();
  const parts = [];
  let depth = 0, cur = '';
  for (const ch of m[4]) {
    if (ch === '(') depth++;
    else if (ch === ')') depth--;
    if (ch === ',' && depth === 0) { parts.push(cur.trim()); cur = ''; continue; }
    cur += ch;
  }
  if (cur.trim()) parts.push(cur.trim());
  if (parts.length < 2) return null;
  const isDir = (t) => /^to\s/i.test(t) || /^-?[\d.]+(deg|grad|rad|turn)$/i.test(t);
  // `circle`, `ellipse`, `closest-far`, `… at 30% 40%` — radial/conic head tokens
  const isShape = (t) => /^(circle|ellipse)$/i.test(t) || /^(closest|farthest)-(side|corner)$/i.test(t) || /(^|\s)at(\s|$)/i.test(t);
  const toDeg = (t) => {
    const mm = /^(-?[\d.]+)(deg|grad|rad|turn)$/i.exec(t);
    if (mm) {
      const v = parseFloat(mm[1]), u = mm[2].toLowerCase();
      return u === 'turn' ? v * 360 : u === 'grad' ? v * 0.9 : u === 'rad' ? (v * 180) / Math.PI : v;
    }
    // `to right` / `to bottom right` — CSS angles start at "up", clockwise
    const words = t.replace(/^to\s+/i, '').split(/[\s-]+/).filter(Boolean);
    const dir = { top: 0, right: 90, bottom: 180, left: 270 };
    if (words.length === 1) return dir[words[0]] != null ? dir[words[0]] : 90;
    const a = dir[words[0]], b = dir[words[1]];
    if (a == null || b == null) return 90;
    let d = b - a;
    if (d > 180) d -= 360;
    if (d < -180) d += 360;
    return (a + d / 2 + 360) % 360;
  };
  let start = 0;
  let angle = 180;          // CSS default for linear-gradient: to bottom
  let center = null;        // `at …` position of a radial/conic gradient
  const readAt = (t) => { const m = /(?:^|\s)at\s+(.+)$/i.exec(t); if (m) center = m[1].trim(); };
  if (type === 'linear') {
    if (isDir(parts[0])) { angle = toDeg(parts[0]); start = 1; }
  } else if (type === 'radial') {
    if (isShape(parts[0]) || /^(circle|ellipse)?\s*(closest|farthest)/i.test(parts[0])) {
      readAt(parts[0]);
      start = 1;
    }
  } else if (type === 'conic') {
    const fm = /^from\s+(-?[\d.]+(?:deg|grad|rad|turn))/i.exec(parts[0] || '');
    if (fm || isShape(parts[0])) {
      if (fm) angle = toDeg(fm[1]);
      readAt(parts[0]);
      start = 1;
    }
  }
  const stops = [];
  for (let i = start; i < parts.length; i++) {
    const t = parts[i];
    if (!t) continue;
    const head = /^(-?[\d.]+%)(?:\s+([\s\S]+))?$/.exec(t);
    const tail = /(?:^|\s)(-?[\d.]+%)$/.exec(t);
    let color = null, pos = null;
    if (head) { pos = parseFloat(head[1]) / 100; color = (head[2] || '').trim(); }
    else if (tail) { pos = parseFloat(tail[1]) / 100; color = t.slice(0, tail.index).trim(); }
    else color = t;
    if (!color) continue;
    stops.push({ color, pos });
  }
  if (stops.length < 2) return null;
  return { type, angle, center, stops };
}
// `at 30% 40%`, `at 10px 20px`, `at left center` inside the element box
function cssPos(tok, base, size, axis) {
  const t = String(tok || '').trim().toLowerCase();
  if (/%$/.test(t)) return base + (parseFloat(t) / 100) * size;
  const px = /^(-?[\d.]+)px$/.exec(t);
  if (px) return base + parseFloat(px[1]);
  const start = axis === 'x' ? 'left' : 'top';
  const end = axis === 'x' ? 'right' : 'bottom';
  if (t === start) return base;
  if (t === end) return base + size;
  return base + size / 2;       // center / missing / unknown
}
function cssCenter(b, center) {
  if (!center) return { x: b.x + b.w / 2, y: b.y + b.h / 2 };
  const [a, c] = String(center).split(/\s+/);
  return { x: cssPos(a, b.x, b.w, 'x'), y: cssPos(c, b.y, b.h, 'y') };
}
// CSS uses the "magic corners" rule for its gradient line; the preview and the
// bake just use half the box diagonal, which is visually the same at watch size.
function linearFill(c, b, cssAngle, stops) {
  const a = ((+cssAngle || 0) - 90) * Math.PI / 180;   // CSS: 0deg points up
  const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
  const r = Math.hypot(b.w, b.h) / 2 || 1;
  const dx = Math.cos(a) * r, dy = Math.sin(a) * r;
  const g = c.createLinearGradient(cx - dx, cy - dy, cx + dx, cy + dy);
  for (const [color, pos] of stops) g.addColorStop(clamp01(pos), String(color || '#ffffff'));
  return g;
}
function radialFill(c, b, stops, center) {
  const ctr = cssCenter(b, center);
  const g = c.createRadialGradient(ctr.x, ctr.y, 0, ctr.x, ctr.y, Math.hypot(b.w, b.h) / 2 || 1);
  for (const [color, pos] of stops) g.addColorStop(clamp01(pos), String(color || '#ffffff'));
  return g;
}
function cssGradientFill(c, e, b) {
  const g = parseCssGradient(e.cssGradient);
  if (!g) return hexOrWhite(e.color);
  const stops = g.stops.map((s, i, a) => [s.color, s.pos == null ? (a.length > 1 ? i / (a.length - 1) : 0) : s.pos]);
  // conic has no canvas equivalent — drawn as a linear ramp, same stops
  return g.type === 'radial' ? radialFill(c, b, stops, g.center) : linearFill(c, b, g.angle, stops);
}
function textFillStyle(c, e, b) {
  const t = textFillType(e);
  if (t === 'gradient') return linearFill(c, b, +e.gradAngle || 0, [[e.color, 0], [e.color2 || e.color, 1]]);
  if (t === 'css') return cssGradientFill(c, e, b);
  return hexOrWhite(e.color);
}

// Shared glyph painter: used by the canvas preview *and* by the PNG bake, so
// what you see in the editor is exactly what lands in the .zab.
// the TEXT widget's text_style: WRAP breaks a line that is wider than the box, ELLIPSIS cuts it with …
function fitTextLines(c, lines, w, style) {
  if (!style || style === 'NONE' || !(w > 0)) return lines;
  const out = [];
  for (const line of lines) {
    if (c.measureText(line).width <= w) { out.push(line); continue; }
    if (style === 'ELLIPSIS') {
      let s = line;
      while (s.length > 1 && c.measureText(s + '…').width > w) s = s.slice(0, -1);
      out.push(s + '…');
      continue;
    }
    let cur = '';
    for (const word of line.split(/(\s+)/)) {
      if (cur && c.measureText(cur + word).width > w) { out.push(cur.trimEnd()); cur = word.trimStart(); } else cur += word;
    }
    if (cur) out.push(cur);
  }
  return out;
}
function drawTextInto(c, e, b, fam, box) {
  const size = +e.size || 32;
  c.save();
  setFontOn(c, fam, size, textWeight(e), e.variations);
  if (e.italic) { try { c.font = `oblique 11deg ${c.font}`; } catch (err) { /* unsupported */ } }
  const outline = textFillType(e) === 'outline';
  c.fillStyle = outline ? hexOrWhite(e.color) : textFillStyle(c, e, b);
  const va = e.alignV || 'CENTER_V';
  c.textBaseline = va === 'TOP' ? 'top' : va === 'BOTTOM' ? 'bottom' : 'middle';
  const lines = fitTextLines(c, textOf(e).split('\n'), b.w, e.textStyle);
  const lh = size * 1.15 + (+e.lineSpace || 0);
  const totalH = lines.length * lh;
  const y0 = va === 'TOP' ? b.y : va === 'BOTTOM' ? b.y + b.h - totalH + lh : b.y + (b.h - totalH) / 2 + lh / 2;
  const run = (fn) => {
    let y = y0;
    for (const line of lines) {
      c.textAlign = 'left';
      fn(line, alignTextX(c, line, e, box), y);
      y += lh;
    }
  };
  if (outline) {
    c.lineJoin = 'round';
    c.miterLimit = 2;
    c.lineWidth = Math.max(1, +e.outlineWidth || 2);
    c.strokeStyle = hexOrWhite(e.outlineColor);
    run((t, x, y) => c.strokeText(t, x, y));
  }
  // visibility aids: a shadow (cast by an off-canvas copy) and a border behind the text
  const bw = Math.max(0, +e.borderWidth || 0);
  const sx = +e.shadowX || 0, sy = +e.shadowY || 0, sb = Math.max(0, +e.shadowBlur || 0);
  if (!outline && (sx || sy || sb)) {
    const OFF = 4000;
    c.save();
    c.shadowColor = e.shadowColor || '#000000'; c.shadowBlur = sb; c.shadowOffsetX = sx + OFF; c.shadowOffsetY = sy;
    c.fillStyle = '#000000'; c.strokeStyle = '#000000';
    c.lineJoin = 'round'; c.miterLimit = 2; c.lineWidth = bw * 2;
    run((t, x, y) => { c.fillText(t, x - OFF, y); if (bw > 0) c.strokeText(t, x - OFF, y); });
    c.restore();
  }
  if (!outline && bw > 0) {
    c.save();
    c.lineJoin = 'round'; c.miterLimit = 2; c.lineWidth = bw * 2;
    c.strokeStyle = e.borderColor || '#000000';
    run((t, x, y) => c.strokeText(t, x, y));
    c.restore();
  }
  run((t, x, y) => c.fillText(t, x, y));
  c.restore();
}

// ---------------------------------------------------------------- text bake --
const bakeCache = new Map();      // image name -> base64, survives style edits
function textStyleKey(e) {
  return JSON.stringify([
    textOf(e), +e.size || 32, e.color, e.color2, e.gradAngle,
    e.cssGradient, e.outlineColor, e.outlineWidth, textFillType(e), !!e.bold, !!e.italic,
    e.fontFile || '', textWeight(e), e.variations || '', e.alignH, e.alignV,
    e.lineSpace, e.charSpace, Math.round(+e.w || 200), Math.round(+e.h || 40),
    e.alpha != null && +e.alpha < 255 ? +e.alpha : 255,
    e.borderColor, e.borderWidth, e.shadowColor, e.shadowX, e.shadowY, e.shadowBlur,
  ]);
}
function hashString(s) {
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
  return h.toString(36);
}
// deterministic name (`text_<layer>_<stylehash>.png`) so two exports of the
// same project produce the same assets
function bakedTextName(e) { return `text_${e.id}_${hashString(textStyleKey(e))}.png`; }

function bakeText(e) {
  const w = Math.max(1, Math.round(+e.w || 200));
  const h = Math.max(1, Math.round(+e.h || 40));
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  const c = cv.getContext('2d');
  if (e.alpha != null && +e.alpha < 255) c.globalAlpha = Math.max(0, +e.alpha) / 255;
  drawTextInto(c, e, { x: 0, y: 0, w, h }, familyForFontFile(e.fontFile) || 'Inter', { x: 0, w });
  const dataBase64 = cv.toDataURL('image/png').split(',')[1] || '';
  return { name: bakedTextName(e), dataBase64 };
}

// Refresh every styled Text layer's bitmap and hand the export a payload of
// them. The PNGs are *not* part of the project file (they are re-derived on
// demand and cached by style hash); `e.bakedImage` is what codegen reads.
async function bakedTextImages() {
  stampBoxRects();               // gives codegen the box behind each text layer
  const out = [];
  for (const e of elements()) {
    if (!needsTextBake(e)) {
      if (e.bakedImage) { delete e.bakedImage; delete e.bakedKey; }
      continue;
    }
    if (e.visible === false) continue;   // codegen skips hidden layers too
    const key = textStyleKey(e);
    if (e.bakedKey === key && e.bakedImage && bakeCache.has(e.bakedImage)) {
      out.push({ name: e.bakedImage, dataBase64: bakeCache.get(e.bakedImage) });
      continue;
    }
    const fam = familyForFontFile(e.fontFile) || 'Inter';
    if (!fontCache.has(fam)) await ensureFont(fam, textWeight(e));
    const img = bakeText(e);
    if (!img.dataBase64) continue;
    bakeCache.set(img.name, img.dataBase64);
    e.bakedImage = img.name;
    e.bakedKey = key;
    out.push(img);
  }
  return out;
}
function clearBakeCache() { bakeCache.clear(); }
// the baked bitmaps are regenerated on demand, so they never travel in .wfproj.json
function stripBakeKeys(e) { const { bakedImage, bakedKey, boxRect, ...rest } = e; return rest; }

function alignTextX(c, text, e, box) {
  const a = e.alignH || 'CENTER_H';
  const b = box || { x: +e.x, w: +e.w || 200 };
  if (a === 'LEFT') return b.x;
  const w = c.measureText(text).width;
  if (a === 'RIGHT') return b.x + b.w - w;
  return b.x + (b.w - w) / 2;
}
// A box behind text, so it stays readable on a busy picture: as wide as the layer's box ("text") or
// the whole screen ("full"), grown by `boxPad` on every side.
function hasBox(e) { return !!e && !!e.boxOn && (isGlyphLayer(e) || e.kind === 'TEXT'); }
function boxRectOf(e) {
  const b = elBox(e), pad = Math.max(0, +e.boxPad || 0);
  return e.boxWidth === 'full'
    ? { x: 0, y: Math.round(b.y - pad), w: dev().w, h: Math.round(b.h + pad * 2) }
    : { x: Math.round(b.x - pad), y: Math.round(b.y - pad), w: Math.round(b.w + pad * 2), h: Math.round(b.h + pad * 2) };
}
function drawBox(c, e) {
  const r = boxRectOf(e);
  c.save();
  c.globalAlpha = Math.max(0, Math.min(100, e.boxOpacity == null ? 60 : +e.boxOpacity)) / 100;
  c.fillStyle = hexOrWhite(e.boxColor || '#000000');
  roundRect(c, r.x, r.y, r.w, r.h, +e.boxRadius || 0);
  c.fill();
  c.restore();
}
function stampBoxRects() {
  for (const e of elements()) {
    if (hasBox(e) && e.visible !== false) e.boxRect = boxRectOf(e);
    else delete e.boxRect;
  }
}
function drawElement(c, e) {
  const bg = (hex) => `0x${hex}`;
  if (hasBox(e)) drawBox(c, e);
  switch (e.kind) {
    case 'TAP': {
      if (!(e.text || e.normalColor) || e.show === 'aod') break;
      const b = elBox(e);
      c.save();
      if (e.normalColor) { c.fillStyle = hexOrWhite(e.normalColor); roundRect(c, b.x, b.y, b.w, b.h, +e.radius || 0); c.fill(); }
      if (e.text) {
        c.fillStyle = hexOrWhite(e.textColor);
        c.font = `${Math.max(8, +e.textSize || 28)}px Inter, sans-serif`;
        c.textAlign = 'center'; c.textBaseline = 'middle';
        c.fillText(String(e.text), b.x + b.w / 2, b.y + b.h / 2, Math.max(10, b.w - 4));
      }
      c.restore();
      break;
    }
    case 'EDIT_SLOT': break;
    case 'POLYLINE': {
      // the firmware's gradient line chart; a sample curve stands in for the data
      const b = elBox(e);
      const pts = [0.55, 0.4, 0.62, 0.3, 0.5, 0.2, 0.45, 0.58, 0.35, 0.48];
      const xy = pts.map((v, i) => [b.x + (i / (pts.length - 1)) * b.w, b.y + v * b.h]);
      c.save();
      const g = c.createLinearGradient(0, b.y, 0, b.y + b.h);
      g.addColorStop(0, 'rgba(255,90,90,0.55)'); g.addColorStop(1, 'rgba(255,90,90,0)');
      c.beginPath(); c.moveTo(xy[0][0], b.y + b.h);
      xy.forEach(([x, y]) => c.lineTo(x, y));
      c.lineTo(xy[xy.length - 1][0], b.y + b.h); c.closePath(); c.fillStyle = g; c.fill();
      c.beginPath(); xy.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
      c.strokeStyle = e.dataType === 'SLEEP' ? '#8cb0d8' : '#ff5a5a'; c.lineWidth = 2; c.stroke();
      c.restore();
      break;
    }
    case 'SLEEP_CHART': {
      // sample night: one row per stage (awake on top, deep at the bottom), like the watch draws it
      const b = elBox(e);
      const rows = { wake: 0, rem: 1, light: 2, deep: 3 };
      const col = { wake: e.colorWake, rem: e.colorRem, light: e.colorLight, deep: e.colorDeep };
      const SAMPLE = [['light', 0, 0.12], ['deep', 0.12, 0.3], ['light', 0.3, 0.4], ['rem', 0.4, 0.5], ['deep', 0.5, 0.62], ['light', 0.62, 0.78], ['rem', 0.78, 0.88], ['wake', 0.88, 0.9], ['light', 0.9, 1]];
      const rh = b.h / 4;
      for (const [st, a, z] of SAMPLE) {
        c.fillStyle = hexOrWhite(col[st]);
        const x = b.x + a * b.w, w = Math.max(2, (z - a) * b.w), y = b.y + rows[st] * rh;
        c.beginPath();
        if (c.roundRect) c.roundRect(x, y, w, rh, 5); else c.rect(x, y, w, rh);
        c.fill();
      }
      break;
    }
    case 'PAI_CHART': {
      // sample week: 7 bars, oldest left, today (right) in its own colour
      const b = elBox(e);
      const vals = [42, 65, 20, 88, 51, 30, 74];
      const lh = e.labels === false ? 0 : (+e.labelSize || 18) + 4;
      const ch = Math.max(2, b.h - lh), slot = b.w / 7, bw = Math.max(2, slot * 0.6), max = Math.max(10, ...vals);
      const dayIdx = REF_DATE.weekday % 7;   // 0 = Sunday, like Date.getDay()
      for (let i = 0; i < 7; i++) {
        const bh = Math.max(2, Math.round(ch * vals[i] / max));
        c.fillStyle = hexOrWhite(i === 6 ? e.colorToday : e.color);
        c.beginPath();
        const x = b.x + i * slot + (slot - bw) / 2, y = b.y + ch - bh, r = Math.min(6, bw / 2);
        if (c.roundRect) c.roundRect(x, y, bw, bh, r); else c.rect(x, y, bw, bh);
        c.fill();
        if (lh) {
          c.fillStyle = hexOrWhite(e.labelColor); c.font = `${+e.labelSize || 18}px sans-serif`;
          c.textAlign = 'center'; c.textBaseline = 'top';
          c.fillText('SMTWTFS'.charAt((dayIdx - (6 - i) + 14) % 7), b.x + (i + 0.5) * slot, b.y + ch + 2);
        }
      }
      break;
    }
    case 'BAR': {
      // a bar that fills with the reading: from the start (or from the far end when inverted, or
      // outwards from the middle when mirrored) over `length`, `lineWidth` thick
      const b = elBox(e);
      const frac = levelFraction(e.dataType, e.level);
      const len = e.vertical ? b.h : b.w;
      const fill = Math.round(len * frac);
      if (fill <= 0) break;
      let off = 0;
      let size = fill;
      if (e.mirror) { off = (len - fill) / 2; } else if (e.inversion) { off = len - fill; }
      const x = e.vertical ? b.x : b.x + off, y = e.vertical ? b.y + off : b.y;
      const w = e.vertical ? b.w : size, h = e.vertical ? size : b.h;
      c.fillStyle = hexOrWhite(e.color);
      if (e.rounded) {
        const r = Math.min(w, h) / 2;
        c.beginPath();
        if (c.roundRect) c.roundRect(x, y, w, h, r); else c.rect(x, y, w, h);
        c.fill();
      } else c.fillRect(x, y, w, h);
      break;
    }
    case 'IMG': {
      const b = elBox(e);
      if (e.solarDial?.role === 'marker') drawSolarTrack(c, e.solarDial);
      // A turned picture's pivot (center_x / center_y) is counted from the PICTURE's own top-left corner, not from the screen: measured on a Bip 6, a test disc
      // given its centre in screen coordinates swung away from its place, one given its half size (35, 35 for a 70-px disc) turned in place. Empty = the middle.
      if (e.angle) putRot(c, pictureOf(e), b.x, b.y, b.w, b.h, +e.angle, +e.centerX ? b.x + (+e.centerX) : b.x + b.w / 2, +e.centerY ? b.y + (+e.centerY) : b.y + b.h / 2);
      else {
        // the watch draws the picture at its own pixel size and clips it to the
        // widget box — a 400-px background in a 390-px box loses its right edge
        // instead of being squeezed (which would shift everything painted in it)
        const im = imgFor(pictureOf(e));
        if (im && (+e.posX || +e.posY)) {
          // pos_x / pos_y push the picture inside the box (overflow hidden): a tall strip scrolled by code
          c.save(); c.beginPath(); c.rect(b.x, b.y, b.w, b.h); c.clip();
          c.drawImage(im, b.x + (+e.posX || 0), b.y + (+e.posY || 0)); c.restore();
        } else if (im) {
          const sw = Math.min(im.width, b.w), sh = Math.min(im.height, b.h);
          c.drawImage(im, 0, 0, sw, sh, b.x, b.y, sw, sh);
        } else drawMissing(c, b.x, b.y, b.w, b.h);
      }
      break;
    }
    case 'IMG_ANIM': {
      const frames = e.frames || [];
      if (!frames.length) { const b = elBox(e); drawMissing(c, b.x, b.y, b.w, b.h); break; }
      const i = exportRender && gifTick === null ? Math.min(frames.length - 1, Math.max(0, +e.defaultFrame || 0)) : Math.floor((gifTick === null ? animTick : gifTick) * (Math.max(1, +e.fps || 30) / 30)) % frames.length;
      const b = elBox(e);
      put(c, frames[i], b.x, b.y, b.w, b.h);
      break;
    }
    case 'IMG_LEVEL': {
      const b = elBox(e);
      const name = (e.images || [])[levelIndex(e)];
      put(c, name, b.x, b.y, b.w, b.h);
      break;
    }
    case 'IMG_PROGRESS': {
      const b = elBox(e);
      const n = (e.images || []).length;
      const filled = progressCount(e);
      if (Array.isArray(e.positions) && e.positions.length === n) {
        for (let i = 0; i < filled && i < n; i++) { const m = imgMeta(e.images[i]); put(c, e.images[i], +e.positions[i][0], +e.positions[i][1], m ? m.width : 20, m ? m.height : 20); }
        break;
      }
      const spread = +e.spread || 24;
      const cw = b.w && n ? (b.w - (n - 1) * spread) / n : 20;
      const ch = b.h;
      for (let i = 0; i < filled && i < n; i++) put(c, (e.images || [])[i], b.x + i * spread, b.y, cw, ch);
      break;
    }
    case 'IMG_POINTER': {
      const b = elBox(e);
      const dt = dtByKey(e.dataType);
      let ang = +e.angle || 0;
      if (e.dataType) {
        const frac = levelFraction(e.dataType, e.level);
        ang = (+e.startAngle || 0) + frac * ((+e.endAngle || 360) - (+e.startAngle || 0));
      }
      putRot(c, e.src, b.x, b.y, b.w, b.h, ang, devNum(e.centerX), devNum(e.centerY));
      break;
    }
    case 'IMG_TIME':
    case 'IMG_DATE':
    case 'TEXT_IMG': {
      // an AM / PM label layer carries no digits: the watch draws the AM or the PM picture
      const ampm = ampmImage(e);
      if (ampm) { if (ampm.name) put(c, ampm.name, ampm.x, ampm.y, ampm.w, ampm.h); break; }
      const b = digitBox(e);
      // a rotated reading turns clockwise around the widget's x, y (its top-left corner), as on the watch
      const rot = (+e.angle || 0) * Math.PI / 180;
      if (rot) { c.save(); c.translate(b.x, b.y); c.rotate(rot); c.translate(-b.x, -b.y); }
      drawDigits(c, e, digitRunX(e, b), b.y, digitTextFor(e));
      if (rot) c.restore();
      break;
    }
    case 'IMG_WEEK': {
      const b = elBox(e);
      const name = labelPics(e)[weekIndexS()];
      const cell = setCell(e);
      // another language's pictures differ in width: the watch draws each at its own size, so the preview does too
      const own = previewLang && e.sets && e.sets[previewLang] ? imgMeta(name) : null;
      put(c, name, b.x, b.y, own ? own.width : cell.w, own ? own.height : cell.h);
      break;
    }
    case 'TEXT': {
      const b = elBox(e);
      const fam = familyForFontFile(e.fontFile) || 'Inter';
      if (e.fontFile && !fontCache.has(fam)) ensureFont(fam, e.weight).then(() => render());
      drawTextInto(c, e, b, fam);
      break;
    }
    case 'IMG_STATUS': {
      if (statusOff(e)) break;
      const b = elBox(e);
      put(c, e.src, b.x, b.y, b.w, b.h);
      break;
    }
    case 'IMG_CLICK': {
      // a tap zone without a picture (the Maker's shortcuts) draws nothing on the watch
      if (!e.src) break;
      const b = elBox(e);
      put(c, e.src, b.x, b.y, b.w, b.h);
      break;
    }
    case 'LOOP': drawLoopLayer(c, e); break;
    case 'CANVAS': {
      // what the code draws on it while Run code runs (nothing at design time: the Preview-only still shows the result)
      const ov = codeRun && codeRun.layerCanvases && codeRun.layerCanvases.get(e);
      if (ov && ov.visible) { c.globalAlpha *= ov.alpha; c.drawImage(ov.c, ov.x, ov.y); }
      break;
    }
    case 'FILL_RECT': {
      c.save();
      c.fillStyle = hexOrWhite(e.color);
      roundRect(c, +e.x, +e.y, +e.w, +e.h, +e.radius || 0);
      c.fill();
      c.restore();
      break;
    }
    case 'STROKE_RECT': {
      c.save();
      c.strokeStyle = hexOrWhite(e.color);
      c.lineWidth = Math.max(1, +e.lineWidth || 2);
      roundRect(c, (+e.x) + c.lineWidth / 2, (+e.y) + c.lineWidth / 2,
        (+e.w) - c.lineWidth, (+e.h) - c.lineWidth, +e.radius || 0);
      c.stroke();
      c.restore();
      break;
    }
    case 'CIRCLE': {
      c.save();
      c.fillStyle = hexOrWhite(e.color);
      c.beginPath();
      c.arc(+e.centerX || 0, +e.centerY || 0, Math.max(0.5, +e.radius || 0), 0, Math.PI * 2);
      c.fill();
      c.restore();
      break;
    }
    case 'ARC': {
      const b = elBox(e);
      c.save();
      c.strokeStyle = hexOrWhite(e.color);
      c.lineWidth = Math.max(1, +e.lineWidth || 12);
      c.beginPath();
      const s = (+e.startAngle || 0) * Math.PI / 180;
      const en = (+e.endAngle || 0) * Math.PI / 180;
      c.arc(b.x + b.w / 2, b.y + b.h / 2, Math.max(0.5, +e.radius || Math.min(b.w, b.h) / 2), s, en);
      c.stroke();
      c.restore();
      break;
    }
    case 'ARC_PROGRESS': {
      const frac = levelFraction(e.dataType, e.level);
      const s = (+e.startAngle || 0) * Math.PI / 180;
      const en = (+e.endAngle || 0) * Math.PI / 180;
      const cx = +e.centerX || 0, cy = +e.centerY || 0, r = Math.max(0.5, +e.radius || 0);
      c.save();
      if (e.bg) {
        const m = imgMeta(e.bg);
        if (m) c.drawImage(imgFor(e.bg), cx - r - (+e.lineWidth || 12) / 2, cy - r - (+e.lineWidth || 12) / 2, m.width, m.height);
      }
      // track
      c.strokeStyle = 'rgba(255,255,255,0.13)';
      c.lineWidth = Math.max(1, +e.lineWidth || 12);
      c.beginPath(); c.arc(cx, cy, r, s, en); c.stroke();
      // value
      c.strokeStyle = hexOrWhite(e.color);
      c.beginPath(); c.arc(cx, cy, r, s, s + frac * (en - s)); c.stroke();
      c.restore();
      break;
    }
    case 'DATE_POINTER': {
      const cx = +e.centerX || 0, cy = +e.centerY || 0;
      if (e.scale) { const m = imgMeta(e.scale); if (m) c.drawImage(imgFor(e.scale), +e.scaleX || 0, +e.scaleY || 0, m.width, m.height); }
      // the pointer turns from start to end angle across the week (7), month days (31) or year (12)
      const t = e.dateType || 'WEEK';
      const frac = t === 'DAY' ? ((+dateParts.day || 1) - 1) / 30 : t === 'MONTH' ? ((+dateParts.month || 1) - 1) / 11 : (weekIndexS()) / 6;
      const a0 = +e.startAngle || 0, a1 = e.endAngle == null ? 180 : +e.endAngle;
      const m = imgMeta(e.src);
      if (m) {
        c.save();
        c.translate(cx, cy);
        c.rotate(((a0 + (a1 - a0) * frac) * Math.PI) / 180);
        c.drawImage(imgFor(e.src), -(+e.posX || 0), -(+e.posY || 0), m.width, m.height);
        c.restore();
      }
      if (e.cover) { const cm = imgMeta(e.cover); if (cm) c.drawImage(imgFor(e.cover), +e.coverX || 0, +e.coverY || 0, cm.width, cm.height); }
      break;
    }
    case 'TIME_POINTER': {
      const cx = +e.centerX || 0, cy = +e.centerY || 0;
      const hands = [
        ['hour', (clock.h % 12) * 30 + clock.m * 0.5, e.hour, e.hourPivotX, e.hourPivotY],
        ['minute', clock.m * 6 + clock.s * 0.1, e.minute, e.minutePivotX, e.minutePivotY],
        ['second', clock.s * 6, e.second, e.secondPivotX, e.secondPivotY],
      ];
      for (const [, ang, name, pxv, pyv] of hands) {
        if (!name) continue;
        const m = imgMeta(name);
        if (!m) continue;
        c.save();
        c.translate(cx, cy);
        c.rotate((ang * Math.PI) / 180);
        c.drawImage(imgFor(name), -(+pxv || 0), -(+pyv || 0), m.width, m.height);
        c.restore();
      }
      for (const name of [e.cover, e.minuteCover, e.secondCover]) {
        if (!name) continue;
        const m = imgMeta(name);
        if (m) { c.drawImage(imgFor(name), cx - m.width / 2, cy - m.height / 2, m.width, m.height); }
      }
      break;
    }
    default: break;
  }
}
function roundRect(c, x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2));
  c.beginPath();
  c.moveTo(x + rr, y);
  c.arcTo(x + w, y, x + w, y + h, rr);
  c.arcTo(x + w, y + h, x, y + h, rr);
  c.arcTo(x, y + h, x, y, rr);
  c.arcTo(x, y, x + w, y, rr);
  c.closePath();
}
let animTick = 0;

// editor overlays: grid, safe area, snap guides, selection frames + handles
function handleRects(b) {
  const s = 7;
  const pts = [[b.x, b.y], [b.x + b.w, b.y], [b.x, b.y + b.h], [b.x + b.w, b.y + b.h]];
  return pts.map(([x, y]) => ({ x: x - s / 2, y: y - s / 2, s }));
}
function drawOverlay(c, W, H) {
  if (showGrid) {
    c.save();
    c.lineWidth = 1;
    c.strokeStyle = 'rgba(255,255,255,0.06)';
    c.beginPath();
    for (let x = GRID_PX; x < W; x += GRID_PX) { c.moveTo(x + 0.5, 0); c.lineTo(x + 0.5, H); }
    for (let y = GRID_PX; y < H; y += GRID_PX) { c.moveTo(0, y + 0.5); c.lineTo(W, y + 0.5); }
    c.stroke();
    c.strokeStyle = 'rgba(255,255,255,0.11)';
    c.beginPath();
    for (let x = GRID_PX * 4; x < W; x += GRID_PX * 4) { c.moveTo(x + 0.5, 0); c.lineTo(x + 0.5, H); }
    for (let y = GRID_PX * 4; y < H; y += GRID_PX * 4) { c.moveTo(0, y + 0.5); c.lineTo(W, y + 0.5); }
    c.stroke();
    c.setLineDash([5, 4]);
    c.strokeStyle = 'rgba(91,140,255,0.45)';
    c.beginPath();
    c.moveTo(W / 2 + 0.5, 0); c.lineTo(W / 2 + 0.5, H);
    c.moveTo(0, H / 2 + 0.5); c.lineTo(W, H / 2 + 0.5);
    c.stroke();
    c.restore();
  }
  // 2px safe area (design specification)
  c.save();
  c.strokeStyle = 'rgba(255,193,107,0.35)';
  c.setLineDash([6, 5]);
  c.lineWidth = 1;
  c.strokeRect(SAFE_PX + 0.5, SAFE_PX + 0.5, W - SAFE_PX * 2 - 1, H - SAFE_PX * 2 - 1);
  c.restore();
  if (guides.v.length || guides.h.length) {
    c.save();
    c.strokeStyle = 'rgba(255,120,220,0.95)';
    c.lineWidth = 1;
    c.beginPath();
    for (const x of guides.v) { c.moveTo(x + 0.5, 0); c.lineTo(x + 0.5, H); }
    for (const y of guides.h) { c.moveTo(0, y + 0.5); c.lineTo(W, y + 0.5); }
    c.stroke();
    c.restore();
  }
  // complication slots: where the wearer's choice appears
  for (const e of elements()) {
    if (e.kind !== 'EDIT_SLOT' || e.visible === false || e.show === 'aod') continue;
    const b = elBox(e);
    c.save();
    c.setLineDash([2, 3]);
    c.strokeStyle = 'rgba(120,200,255,0.9)';
    c.strokeRect(b.x + 0.5, b.y + 0.5, b.w - 1, b.h - 1);
    c.setLineDash([]);
    c.fillStyle = 'rgba(160,215,255,0.95)';
    c.font = '600 9px system-ui, sans-serif';
    c.textBaseline = 'bottom';
    c.fillText('⚙ ' + slotType(e), b.x + 2, b.y - 1);
    c.restore();
  }
  // tap zones draw nothing on the watch: show where they are, with what they do
  for (const e of elements()) {
    if (e.kind !== 'TAP' || e.visible === false || !showAllowed(e.show, previewMode) || !editAllows(e) || !whenAllows(e)) continue;
    const b = elBox(e);
    c.save();
    c.setLineDash([4, 3]);
    c.strokeStyle = 'rgba(255,170,60,0.85)';
    c.fillStyle = 'rgba(255,170,60,0.10)';
    c.fillRect(b.x, b.y, b.w, b.h);
    c.strokeRect(b.x + 0.5, b.y + 0.5, b.w - 1, b.h - 1);
    c.setLineDash([]);
    c.fillStyle = 'rgba(255,200,120,0.95)';
    c.font = '600 10px system-ui, sans-serif';
    c.textBaseline = 'top';
    c.fillText(e.action === 'variant' ? '↻ variant' : e.action === 'theme' ? '◐ theme' : e.action === 'sysapp' ? '↗ ' + String((META.systemApps || []).find((a) => a.key === e.sysApp)?.label || 'app') : e.action === 'app' ? '↗ ' + String(e.appUrl || 'app').replace(/Screen$/, '') : 'tap', b.x + 4, b.y + 3, Math.max(10, b.w - 8));
    c.restore();
  }
  // tap shortcuts (IMG_CLICK) open a watch screen on tap: outline them like the tap zones, with what they open
  for (const e of elements()) {
    if (e.kind !== 'IMG_CLICK' || e.visible === false || !showAllowed(e.show, previewMode) || offView(e) || !editAllows(e) || !whenAllows(e)) continue;
    const b = elBox(e);
    c.save();
    c.setLineDash([4, 3]);
    c.strokeStyle = 'rgba(255,170,60,0.85)';
    c.strokeRect(b.x + 0.5, b.y + 0.5, b.w - 1, b.h - 1);
    c.setLineDash([]);
    c.fillStyle = 'rgba(255,200,120,0.95)';
    c.font = '600 10px system-ui, sans-serif';
    c.textBaseline = 'top';
    c.fillText('↗ ' + clickTarget(e), b.x + 4, b.y + 3, Math.max(10, b.w - 8));
    c.restore();
  }
  const sel = selection();
  for (const e of sel) {
    const b = elBox(e);
    const primary = e.id === selectedId;
    // a full-screen widget (analog clock / date pointer) would put its frame on
    // the canvas edge, where the round bezel clips it: draw a circle + name on a
    // round watch, and an inset frame on square ones
    const full = b.x <= 0 && b.y <= 0 && b.w >= W && b.h >= H;
    c.save();
    c.strokeStyle = primary ? '#5b8cff' : 'rgba(91,140,255,0.55)';
    c.lineWidth = primary && full ? 1.5 : 1;
    if (full) {
      if (dev().shape === 'r') {
        c.beginPath();
        c.arc(W / 2, H / 2, Math.max(8, Math.min(W, H) / 2 - 14), 0, Math.PI * 2);
        c.stroke();
      } else {
        c.strokeRect(7.5, 7.5, Math.max(1, W - 15), Math.max(1, H - 15));
      }
      if (primary && sel.length === 1) {
        const label = e.name || e.kind;
        c.font = '600 11px -apple-system, BlinkMacSystemFont, sans-serif';
        const tw = c.measureText(label).width;
        const lx = Math.round(W / 2 - tw / 2), ly = 19;
        c.fillStyle = 'rgba(13,15,20,0.85)';
        c.fillRect(lx - 5, ly - 11, tw + 10, 16);
        c.strokeStyle = 'rgba(91,140,255,0.55)';
        c.lineWidth = 1;
        c.strokeRect(lx - 4.5, ly - 11.5, tw + 9, 16);
        c.fillStyle = '#cdd9ff';
        c.fillText(label, lx, ly);
      }
    } else {
      const frame = b;
      c.strokeRect(frame.x + 0.5, frame.y + 0.5, Math.max(1, frame.w - 1), Math.max(1, frame.h - 1));
      if (primary && WH_KINDS.has(e.kind)) {
        for (const hRect of handleRects(frame)) {
          c.fillStyle = '#0d0f14';
          c.fillRect(hRect.x, hRect.y, hRect.s, hRect.s);
          c.strokeStyle = '#5b8cff';
          c.strokeRect(hRect.x + 0.5, hRect.y + 0.5, hRect.s - 1, hRect.s - 1);
        }
      }
    }
    if (primary && sel.length === 1) {
      // drag this to change the spacing between the digits
      const hp = spaceHandlePos(e);
      if (hp) {
        c.fillStyle = '#ffb347';
        c.strokeStyle = '#0d0f14';
        c.lineWidth = 1.5;
        c.beginPath();
        c.moveTo(hp.x, hp.y - 7); c.lineTo(hp.x + 5, hp.y); c.lineTo(hp.x, hp.y + 7); c.lineTo(hp.x - 5, hp.y);
        c.closePath(); c.fill(); c.stroke();
        c.strokeStyle = 'rgba(255,179,71,0.6)';
        c.setLineDash([3, 3]);
        c.beginPath(); c.moveTo(hp.x, b.y); c.lineTo(hp.x, b.y + b.h); c.stroke();
        c.setLineDash([]);
      }
    }
    if (primary && (e.kind === 'CIRCLE' || e.kind === 'ARC_PROGRESS')) {
      c.fillStyle = '#5b8cff';
      c.beginPath();
      c.arc(b.x + b.w, b.y + b.h / 2, 4, 0, Math.PI * 2);
      c.fill();
    }
    if (primary && (e.kind === 'TIME_POINTER' || e.kind === 'IMG_POINTER' || e.kind === 'DATE_POINTER')) {
      c.fillStyle = '#ff78dc';
      c.beginPath();
      c.arc(+e.centerX || 0, +e.centerY || 0, 4, 0, Math.PI * 2);
      c.fill();
    }
    // a digit widget: the value sits *inside* the part's box, so show both — the
    // dashed outline is where the glyphs are, the dot is the box origin (the X
    // the export sends as startX)
    if (primary && (e.kind === 'IMG_TIME' || e.kind === 'IMG_DATE' || e.kind === 'TEXT_IMG')) {
      const db = digitBox(e);
      const rx = digitRunX(e, db);
      const ay = db.y + db.h / 2;
      c.save();
      c.strokeStyle = 'rgba(255,120,220,0.75)';
      c.lineWidth = 1;
      c.setLineDash([3, 2]);
      c.strokeRect(rx + 0.5, db.y + 0.5, Math.max(db.run - 1, 1), Math.max(db.h - 1, 1));
      c.setLineDash([]);
      c.beginPath();
      c.moveTo(db.x - 7, ay); c.lineTo(db.x + 7, ay);
      c.stroke();
      c.fillStyle = '#ff78dc';
      c.beginPath();
      c.arc(db.x, ay, 3, 0, Math.PI * 2);
      c.fill();
      c.restore();
    }
    c.restore();
  }
  // A group (or any multi-selection) gets one box around the whole selection,
  // plus a faint outline per member: this is the box that Align to box and the
  // drag snapping use, so it has to be visible.
  if (sel.length > 1) {
    const gb = selBox(sel);
    c.save();
    c.setLineDash([3, 3]);
    c.strokeStyle = 'rgba(91,140,255,0.45)';
    c.lineWidth = 1;
    for (const e of sel) {
      const eb = elBox(e);
      c.strokeRect(eb.x + 0.5, eb.y + 0.5, Math.max(eb.w - 1, 1), Math.max(eb.h - 1, 1));
    }
    c.setLineDash([]);
    c.strokeStyle = '#5b8cff';
    c.lineWidth = 2;
    c.strokeRect(gb.x + 1, gb.y + 1, Math.max(gb.w - 2, 2), Math.max(gb.h - 2, 2));
    // size label, kept inside the canvas whichever edge the box is on
    const label = `${sel.length} layers · ${Math.round(gb.w)}×${Math.round(gb.h)}`;
    c.font = '600 11px -apple-system, BlinkMacSystemFont, sans-serif';
    const tw = c.measureText(label).width;
    const lx = Math.min(Math.max(gb.x, 4), Math.max(4, W - tw - 12));
    const above = gb.y - 16 >= 0;
    const ly = above ? gb.y - 6 : Math.min(H - 4, gb.y + gb.h + 15);
    c.fillStyle = 'rgba(13,15,20,0.85)';
    c.fillRect(lx - 4, ly - 11, tw + 8, 15);
    c.strokeStyle = 'rgba(91,140,255,0.55)';
    c.lineWidth = 1;
    c.strokeRect(lx - 4.5, ly - 11.5, tw + 9, 16);
    c.fillStyle = '#cdd9ff';
    c.fillText(label, lx, ly);
    c.restore();
  }
}

let backdropRender = false;   // while the Edit-screen placeholder is drawn: the face without its complications
function drawScene(c, W, H, mode, overlay) {
  sceneMode = mode;
  c.save();
  c.clearRect(0, 0, W, H);
  c.fillStyle = '#000000';
  c.fillRect(0, 0, W, H);
  if (codeRun) codeRunOverlays(c, true, mode);      // widgets made by userCodeBefore sit under the layers (as on the watch)
  for (const e of elements()) {
    if (e.visible === false) continue;
    if (backdropRender && editRelated(e)) continue;
    if (!showAllowed(e.show, mode) || (mode === 'edit' && !editRelated(e)) || !whenAllows(e) || !editAllows(e)) continue;
    c.save();
    if (e.alpha != null && e.alpha < 255) c.globalAlpha = Math.max(0, e.alpha / 255);
    try { drawElement(c, e); } catch (err) { /* never let one widget break the preview */ }
    c.restore();
  }
  if (codeRun) codeRunOverlays(c, false, mode);     // other widgets the code made, on top (live preview, showcase GIF)
  c.restore();
  if (overlay) drawOverlay(c, W, H);
}
// ------------------------------------------------------------------ canvas --
function fitScale() {
  const d = dev();
  const cs = document.querySelector('main .center');
  const availW = Math.max(220, (cs ? cs.clientWidth : 560) - 48);
  const availH = Math.max(220, window.innerHeight - 320);
  return Math.max(0.24, Math.min(availW / d.w, availH / d.h, 1));
}
function render() {
  if (!project) return;
  const d = dev(), W = d.w, H = d.h;
  const cv = $('cv');
  if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const scale = fitScale();
  cv.style.width = Math.round(W * scale) + 'px';
  cv.style.height = Math.round(H * scale) + 'px';
  drawScene(cv.getContext('2d'), W, H, previewMode, true);
  updateTitle();
  const shape = d.shape === 'r' ? 'round' : d.shape === 's' ? 'square' : 'band';
  $('watchSub').textContent = `${d.name} · ${W}×${H} ${shape} · ${previewMode === 'aod' ? 'AOD preview' : previewMode === 'edit' ? 'customise-screen preview' : 'normal preview'}`;
  applyDeviceMask();
}
window.addEventListener('resize', () => { if (project) render(); });

// device mask — assets/masks/<target>.svg, generated by tools/gen-masks.js and
// listed in the masks manifest that arrives with the metadata
function applyDeviceMask() {
  const host = $('cvDevice');
  const cv = $('cv');
  if (!project) return;
  const d = dev();
  const meta = (META && META.masks) ? META.masks[project.device] : null;
  const rect = cv.getBoundingClientRect();
  const scale = cv.width ? (rect.width / cv.width) : 1;
  const pad = parseFloat(getComputedStyle(host).paddingTop) || 0;
  const roundShape = d.shape === 'r' || (meta && meta.shape === 'r');
  // corner radius: half the canvas for a round face, the device radius otherwise
  const devRadius = (meta ? meta.radius : d.radius) || 0;
  const corner = roundShape ? rect.width / 2 : devRadius * scale;
  cv.style.borderRadius = showMask ? Math.round(corner) + 'px' : '0px';
  host.style.borderRadius = showMask ? Math.round(corner + pad) + 'px' : '0px';
  host.classList.toggle('plain', !showMask || !meta);
  if (showMask && meta) {
    const url = `url("assets/masks/${project.device}.svg")`;
    cv.style.webkitMaskImage = cv.style.maskImage = url;
    cv.style.webkitMaskSize = cv.style.maskSize = '100% 100%';
    cv.style.webkitMaskRepeat = cv.style.maskRepeat = 'no-repeat';
  } else {
    cv.style.webkitMaskImage = cv.style.maskImage = 'none';
  }
}
$('btnMask').classList.toggle('on', showMask);
$('btnMask').onclick = () => {
  showMask = !showMask;
  $('btnMask').classList.toggle('on', showMask);
  if (project) render();
};
$('btnGrid').classList.toggle('on', showGrid);
$('btnGrid').onclick = () => {
  showGrid = !showGrid;
  $('btnGrid').classList.toggle('on', showGrid);
  if (!showGrid) guides = { v: [], h: [] };
  if (project) render();
};

// compose the saved preview: black background, normal state, no editor overlay
let gifTick = null;   // set while the store GIF is recorded: the animation clock in 1/30 s units (null: layers show their default frame)
function composePreviewCanvas(shaped, scene) {
  const d = dev();
  const cv = document.createElement('canvas');
  cv.width = d.w; cv.height = d.h;
  const prev = exportRender;
  // the store preview and app icon always read 10:09:36 (the design spec's
  // reference time), whatever the live clock in the editor shows
  const keep = { clock, dateParts, previewLang, themeIdx, editPick, testData };
  clock = { ...REF_CLOCK }; dateParts = { ...REF_DATE };
  // a showcase scene: another time of day, date, language, colour theme and complication choices
  if (scene) {
    if (scene.clock) clock = { ...scene.clock };
    if (scene.date) dateParts = { ...scene.date };
    if (scene.lang !== undefined) previewLang = scene.lang;
    if (scene.theme !== undefined) themeIdx = scene.theme;
    if (scene.picks) editPick = { ...scene.picks };
    if (scene.data) testData = { ...testData, ...scene.data };
  }
  exportRender = true;
  try {
    const cx = cv.getContext('2d', { willReadFrequently: true });
    // shaped: the screen's own outline (round / rounded rectangle) with a transparent outside, for the store pictures
    if (shaped) { cx.beginPath(); cx.roundRect(0, 0, d.w, d.h, Math.min(d.radius || 0, d.w / 2, d.h / 2)); cx.clip(); }
    drawScene(cx, d.w, d.h, (scene && scene.state) || 'normal', false);
  }
  finally { exportRender = prev; clock = keep.clock; dateParts = keep.dateParts; previewLang = keep.previewLang; themeIdx = keep.themeIdx; editPick = keep.editPick; testData = keep.testData; }
  return cv;
}
function composePreviewB64(shaped) {
  return composePreviewCanvas(shaped).toDataURL('image/png').split(',')[1];
}
// Zepp "app introduction screenshot": 360x360 PNG, transparent background, the screen shape (round, or the rounded rectangle) filling the frame:
// round screens with no margins, rectangular ones with equal left/right margins and none top/bottom.
function composeStoreShotB64() {
  const d = dev(), S = 360, k = S / Math.max(d.w, d.h);
  const w = d.w * k, h = d.h * k, r = Math.min(d.radius || 0, d.w / 2, d.h / 2) * k;
  const out = document.createElement('canvas');
  out.width = S; out.height = S;
  const c = out.getContext('2d');
  c.imageSmoothingQuality = 'high';
  c.beginPath();
  c.roundRect((S - w) / 2, (S - h) / 2, w, h, r);
  c.clip();
  c.drawImage(composePreviewCanvas(true), (S - w) / 2, (S - h) / 2, w, h);
  return out.toDataURL('image/png').split(',')[1];
}

// ---- the store GIF (showcase.gif): the face's own code on a virtual clock, written as a GIF ----
// One shared palette of 255 colours, index 255 is transparent. Every picture holds only the rectangle that changed, a point that stays is transparent, and a
// picture that equals the one before only makes that one last longer. `tol` is how far a point may be from its own colour (0: not at all): the LZW then
// takes the longest run it already knows that is close enough. The distance is always to the true picture, so nothing adds up from picture to picture.
function gifPalette(frames) {
  // median cut over 5-bit colours, each counted where it newly appears, then a few rounds that move every colour to the middle of what it stands for
  const sum = new Float64Array(32768 * 4), all = [];
  let prev = null;
  for (const f of frames) {
    const p = f.data;
    for (let i = 0; i < p.length; i += 4) {
      if (p[i + 3] < 128 || (prev && prev[i] === p[i] && prev[i + 1] === p[i + 1] && prev[i + 2] === p[i + 2])) continue;
      const k = (((p[i] >> 3) << 10) | ((p[i + 1] >> 3) << 5) | (p[i + 2] >> 3)) * 4;
      sum[k] += p[i]; sum[k + 1] += p[i + 1]; sum[k + 2] += p[i + 2]; sum[k + 3]++;
    }
    prev = p;
  }
  for (let k = 0; k < sum.length; k += 4) { const n = sum[k + 3]; if (n) all.push([sum[k] / n, sum[k + 1] / n, sum[k + 2] / n, Math.pow(n, 0.6)]); }   // large areas count less than their size, small bright things stay
  const box = (a) => {
    const m = [0, 0, 0], v = [0, 0, 0];
    let w = 0;
    for (const x of a) { w += x[3]; for (let i = 0; i < 3; i++) m[i] += x[i] * x[3]; }
    for (let i = 0; i < 3; i++) m[i] /= w || 1;
    for (const x of a) for (let i = 0; i < 3; i++) v[i] += (x[i] - m[i]) ** 2 * x[3];
    const axis = v.indexOf(Math.max(...v));
    return { a, m, axis, err: a.length > 1 ? v[axis] : 0 };
  };
  const boxes = [box(all)];
  while (boxes.length < 255) {
    const i = boxes.reduce((b, x, k) => (x.err > boxes[b].err ? k : b), 0), x = boxes[i];
    if (!x.err) break;
    const lo = x.a.filter((q) => q[x.axis] <= x.m[x.axis]), hi = x.a.filter((q) => q[x.axis] > x.m[x.axis]);
    if (!lo.length || !hi.length) x.err = 0; else boxes.splice(i, 1, box(lo), box(hi));
  }
  let pal = boxes.map((b) => b.m);
  const near = (x) => { let b = 0, bd = 1e9; for (let i = 0; i < pal.length; i++) { const q = pal[i], d = (q[0] - x[0]) ** 2 + (q[1] - x[1]) ** 2 + (q[2] - x[2]) ** 2; if (d < bd) { bd = d; b = i; } } return b; };
  for (let round = 0; round < 4; round++) {
    const t = pal.map(() => [0, 0, 0, 0]);
    for (const x of all) { const q = t[near(x)]; for (let i = 0; i < 3; i++) q[i] += x[i] * x[3]; q[3] += x[3]; }
    pal = pal.map((q, i) => (t[i][3] ? [t[i][0] / t[i][3], t[i][1] / t[i][3], t[i][2] / t[i][3]] : q));
  }
  pal = pal.map((q) => q.map(Math.round));
  const dist = new Float32Array(65536).fill(1e9);   // [what shows << 8 | what should show], green counts most, as for the eye
  for (let a = 0; a < pal.length; a++) for (let b = 0; b < pal.length; b++) dist[(a << 8) | b] = Math.sqrt((2 * (pal[a][0] - pal[b][0]) ** 2 + 4 * (pal[a][1] - pal[b][1]) ** 2 + 3 * (pal[a][2] - pal[b][2]) ** 2) / 9);
  return { pal, dist, near, known: new Int16Array(262144).fill(-1) };
}
// a picture in the numbers of the palette
function gifIndex(f, P) {
  const p = f.data, out = new Uint8Array(p.length / 4);
  for (let i = 0, j = 0; i < p.length; i += 4, j++) {
    if (p[i + 3] < 128) { out[j] = 255; continue; }   // outside the screen shape: transparent
    const k = ((p[i] >> 2) << 12) | ((p[i + 1] >> 2) << 6) | (p[i + 2] >> 2);
    if (P.known[k] < 0) P.known[k] = P.near([p[i], p[i + 1], p[i + 2]]);
    out[j] = P.known[k];
  }
  return out;
}
// want: the picture, show: what the GIF shows so far (brought up to date here); only the rectangle x0, y0, w, h is written
function gifLzw(want, show, W, x0, y0, w, h, dist, tol, out) {
  const first = new Int16Array(4096), next = new Int16Array(4096), up = new Int16Array(4096).fill(-1), col = new Uint8Array(4096), n = w * h, pos = new Int32Array(n);
  for (let i = 0; i < 256; i++) col[i] = i;
  for (let i = 0; i < n; i++) pos[i] = (y0 + Math.floor(i / w)) * W + x0 + (i % w);
  let size = 9, top = 258, cur = 0, bits = 0, last = -1, left = 0, best = 0, len = 0, err = 0;
  const emit = (c) => { cur |= c << bits; bits += size; while (bits >= 8) { out.push(cur & 255); cur >>>= 8; bits -= 8; } };
  const reset = () => { emit(256); first.fill(-1); size = 9; top = 258; last = -1; };
  const off = (k, j) => (want[j] === 255 ? (k === 255 ? 0 : 1e9) : dist[((k === 255 ? show[j] : k) << 8) | want[j]]);
  const walk = (node, i, l, e) => {   // the longest known run from point i that is close enough, the nearest one of that length
    if (l > len || (l === len && e < err)) { best = node; len = l; err = e; }
    if (i + l >= n || left-- <= 0) return;
    for (let c = first[node]; c >= 0; c = next[c]) { const d = off(col[c], pos[i + l]); if (d <= tol) walk(c, i, l + 1, e + d * d); }
  };
  reset();
  for (let i = 0; i < n; i += len) {
    len = 0; left = 400;
    if (off(255, pos[i]) <= tol) walk(255, i, 1, 0);
    if (want[pos[i]] !== 255) walk(want[pos[i]], i, 1, 0);
    let m = best;
    for (let q = i + len - 1; q >= i; q--) { if (col[m] !== 255) show[pos[q]] = col[m]; if (q > i) m = up[m]; }
    if (last >= 0) { if (top >= (1 << size) && size < 12) size++; col[top] = col[m]; up[top] = last; next[top] = first[last]; first[last] = top++; }
    emit(best); last = best;
    if (top >= 4096) reset();
  }
  emit(257);
  if (bits > 0) out.push(cur & 255);
}
// pics: [{ idx: gifIndex, ms }]
function gifEncode(pics, w, h, P, tol) {
  const out = [71, 73, 70, 56, 57, 97, w & 255, w >> 8, h & 255, h >> 8, 0xF7, 0, 0];
  for (let i = 0; i < 256; i++) out.push(...(P.pal[i] || [0, 0, 0]));
  out.push(0x21, 0xFF, 11, ...[...'NETSCAPE2.0'].map((c) => c.charCodeAt(0)), 3, 1, 0, 0, 0);
  const show = new Uint8Array(w * h).fill(255);
  let at = 0, time = 0, sent = 0;   // at: where the delay of the last picture stands; the delays are 1/100 s and keep to the real time together
  for (const { idx, ms } of pics) {
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0, j = 0; y < h; y++) for (let x = 0; x < w; x++, j++) if (idx[j] !== 255 && P.dist[(show[j] << 8) | idx[j]] > tol) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; y1 = y; }
    time += ms;
    const delay = Math.max(2, Math.round(time / 10) - sent);
    sent += delay;
    if (x1 < 0 && at) { const d = Math.min(65535, (out[at] | (out[at + 1] << 8)) + delay); out[at] = d & 255; out[at + 1] = d >> 8; continue; }
    if (x1 < 0) x0 = y0 = x1 = y1 = 0;
    const bw = x1 - x0 + 1, bh = y1 - y0 + 1, data = [];
    out.push(0x21, 0xF9, 4, (1 << 2) | 1);
    at = out.length;
    out.push(delay & 255, delay >> 8, 255, 0, 0x2C, x0 & 255, x0 >> 8, y0 & 255, y0 >> 8, bw & 255, bw >> 8, bh & 255, bh >> 8, 0, 8);
    gifLzw(idx, show, w, x0, y0, bw, bh, P.dist, tol, data);
    for (let i = 0; i < data.length; i += 255) { const n = Math.min(255, data.length - i); out.push(n); for (let j = 0; j < n; j++) out.push(data[i + j]); }
    out.push(0);
  }
  out.push(0x3B);
  return Uint8Array.from(out);
}
// The recorder behind showcase.gif, the one store GIF. A scene is { start: Date (the virtual clock when it begins), warm: ms the face's own code and
// animations run before the first frame, frames: how many, dt: ms between them, view: what composePreviewCanvas overrides (clock, date, language,
// theme, picks, data), restart: run the code afresh }. The code runs for real on a virtual clock (timers and Date are replaced while recording), so a
// game, a custom sensor or a frame animation shows what it does on the watch, not a still.
function recordScenes(scenes) {
  const d = dev();
  const hasCode = !!((project.userCode || '').trim() || (project.userCodeBefore || '').trim());
  const RD = Date, rs = window.setTimeout, ri = window.setInterval, rc = window.clearTimeout, rci = window.clearInterval;
  let vt = 0, q = [], nid = 0;
  class VD extends RD { constructor(...a) { if (a.length) super(...a); else super(vt); } static now() { return vt; } }
  window.Date = VD;
  // on the virtual clock a 0 ms timer would run forever at the same instant (a draw loop's setTimeout(tick, 0)): at least one frame (16 ms)
  window.setTimeout = (f, ms) => { const id = ++nid; q.push({ id, f, at: vt + Math.max(16, +ms || 0) }); return id; };
  window.setInterval = (f, ms) => { const id = ++nid; const r = Math.max(16, +ms || 0); q.push({ id, f, at: vt + r, rep: r }); return id; };
  window.clearTimeout = window.clearInterval = (id) => { q = q.filter((t) => t.id !== id); };
  const pump = (target) => {
    for (let guard = 0; guard < 20000; guard++) { q.sort((a, b) => a.at - b.at); const n = q[0]; if (!n || n.at > target) break; vt = n.at; if (n.rep) n.at += n.rep; else q.shift(); try { n.f(); } catch (e) { /* the code's own errors show in the status bar */ } }
    vt = target;
  };
  const frames = [];
  try {
    scenes.forEach((sc, i) => {
      if (hasCode && (sc.restart || i === 0)) { stopCodeRun(); q = []; }
      vt = sc.start.getTime();
      const t0 = vt;
      if (hasCode && (sc.restart || i === 0)) startCodeRun();
      for (let j = 0; j < sc.frames; j++) {
        const el = (sc.warm || 0) + j * sc.dt;
        gifTick = (el / 1000) * 30;
        pump(t0 + el);
        frames.push(composePreviewCanvas(true, sc.view).getContext('2d').getImageData(0, 0, d.w, d.h));
      }
    });
  } finally {
    gifTick = null;
    stopCodeRun();
    window.Date = RD; window.setTimeout = rs; window.setInterval = ri; window.clearTimeout = rc; window.clearInterval = rci;
  }
  return frames;
}
// is anything on the face moving by itself (code, frame animations)?
function faceMoves() { return !!((project.userCode || '').trim() || (project.userCodeBefore || '').trim()) || elements().some((e) => (e.kind === 'IMG_ANIM' || (e.kind === 'LOOP' && e.loop && e.show !== 'aod')) && e.visible !== false); }
// does its code play a .loop movie? Then every waking has an opening worth showing
function faceWakes() { return !!(project.userCode || '').trim() && loopRecords().length > 0; }
// frames: the scenes' frames, `per` of them per scene. fx: { fade: cross-fade steps between scenes, fadeMs: length of the whole fade, aod: the always-on frame
// (shown last, held holdMs), loop: also fade from the last frame back to the first, wake: every scene is a waking, which begins with a cut }. The console
// takes less than 1 MB: what gives way is a list of tries, [scenes, frames of each, fade steps, tol], from the best to the smallest.
function fitGif(frames, dt, per = 1, fx = {}) {
  const d = dev(), LIM = 980000, F = fx.fade || 0, S = Math.ceil(frames.length / per);
  const P = gifPalette(fx.aod ? [...frames, fx.aod] : frames), known = new Map();
  const pic = (f, ms) => { if (!known.has(f)) known.set(f, gifIndex(f, P)); return { idx: known.get(f), ms }; };
  const blend = (x, y, t) => { const o = new ImageData(x.width, x.height), X = x.data, Y = y.data, O = o.data; for (let i = 0; i < O.length; i++) O[i] = X[i] + (Y[i] - X[i]) * t; return o; };
  // the final sequence: n frames of every scene, a cross-fade between neighbours, the always-on frame last
  const assemble = (scenes, n, fadeN) => {
    const clips = [], out = [];
    for (let s = 0; s < scenes; s++) clips.push(frames.slice(s * per, s * per + n).map((f) => ({ f, ms: dt })));
    if (fx.wake) out.push(pic(clips[scenes - 1][n - 1].f, 1000));   // the face may be empty when it wakes: the picture a list shows is a finished one
    if (fx.aod) clips.push([{ f: fx.aod, ms: fx.holdMs || dt }]);
    clips.forEach((c, i) => {
      for (const x of c) out.push(pic(x.f, x.ms));
      if (!fadeN || (i + 1 === clips.length && !fx.loop)) return;
      for (let k = 1; k <= fadeN; k++) out.push({ idx: gifIndex(blend(c[c.length - 1].f, clips[(i + 1) % clips.length][0].f, k / (fadeN + 1)), P), ms: (fx.fadeMs || 240) / fadeN });   // the whole fade takes fadeMs, in however many steps fit
    });
    return out;
  };
  const cut = (k) => Math.max(1, Math.round(per * k)), two = Math.min(S, 2);
  const tries = fx.wake
    ? [[S, per, 0, 0], [S, per, 0, 8], [S, per, 0, 15], [S, per, 0, 20], [S, cut(0.89), 0, 22], [two, per, 0, 15], [two, per, 0, 20], [two, cut(0.89), 0, 20], [two, cut(0.89), 0, 26], [two, cut(0.7), 0, 28], [two, cut(0.5), 0, 34], [1, cut(0.7), 0, 34]]
    : [[S, per, F, 0], [S, per, F, 8], [S, per, F, 15], [S, cut(0.8), F, 15], [S, cut(0.65), F, 20], [S, cut(0.5), F, 20], [S, cut(0.5), Math.min(F, 1), 26], [S, cut(0.5), 0, 34], [Math.ceil(S / 2), cut(0.5), 0, 34], [two, cut(0.5), 0, 34]];
  // the first try that fits, by halves (each one is smaller than the one before); the last one is taken as it is
  let gif = null, pics = null, used = null;
  for (let lo = 0, hi = tries.length - 1; lo <= hi;) {
    const mid = gif ? (lo + hi) >> 1 : 0, t = tries[mid], p = assemble(t[0], t[1], t[2]), g = gifEncode(p, d.w, d.h, P, t[3]), fits = g.length <= LIM;
    if (fits || mid === tries.length - 1 || !gif) { gif = g; pics = p; used = t; }
    if (fits) hi = mid - 1; else lo = mid + 1;
  }
  let s = ''; for (let i = 0; i < gif.length; i += 0x8000) s += String.fromCharCode.apply(null, gif.subarray(i, i + 0x8000));
  return { base64: btoa(s), frames: pics.length, scenes: used[0], bytes: gif.length, delay: dt, fade: used[2], tol: used[3], aod: !!fx.aod };
}

// ---- showcase GIF: the face's features in a loop: times of day, dates, colour themes, languages, complication choices ----
// Every frame is a scene; the dimensions advance together, so a face with 5 themes and 6 languages shows each of them once within ~10 frames.
const SHOWCASE_TIMES = [{ h: 6, m: 42, s: 10 }, { h: 9, m: 15, s: 20 }, { h: 12, m: 30, s: 30 }, { h: 15, m: 48, s: 40 }, { h: 18, m: 27, s: 50 }, { h: 21, m: 5, s: 15 }, { h: 23, m: 58, s: 25 }];
// Plausible readings for a time of day, the same on every build (seeded by the scene number): steps and calories grow through the day, the heart
// rate is calm at night, the battery drains, the temperature follows the day's curve, the sun times belong to the scene's date and place.
function showcaseData(k, clk, date) {
  let a = (k + 1) * 0x9E3779B9 >>> 0;
  const rnd = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const between = (lo, hi) => lo + (hi - lo) * rnd();
  const minutes = clk.h * 60 + clk.m, hours = minutes / 60;
  const day = Math.min(1, Math.max(0, (hours - 6) / 17));            // 0 at 06:00, 1 at 23:00
  const sun = solarTimes(new Date(date.year, date.month - 1, date.day, 12), sunPlace.lat, sunPlace.lon);
  const night = sun ? (minutes < sun.rise || minutes >= sun.set) : (hours < 6.5 || hours >= 20);
  const d = {};
  const steps = Math.round(Math.min(13500, (150 + 12000 * day) * between(0.85, 1.15)) / 10) * 10;
  d.STEP = steps;
  d.CAL = Math.round(steps * between(0.036, 0.046));
  d.DISTANCE = Math.round(steps * 0.00072 * 10) / 10;
  d.STAND = Math.min(12, Math.max(0, Math.floor(hours - 7 + between(0, 1.2))));
  d.FLOOR = Math.round(steps / between(900, 1500));
  d.HEART = Math.round(night ? between(54, 68) : between(64, 112));
  d.SPO2 = Math.round(between(95, 99));
  d.STRESS = Math.round(night ? between(10, 28) : between(18, 72));
  d.PAI_DAILY = Math.round(Math.min(100, day * between(60, 110)));
  d.BATTERY = Math.max(9, Math.round(100 - 84 * day + between(-3, 3)));
  const temp = 9 + 10 * Math.max(0, Math.sin(((hours - 8.5) / 14) * Math.PI)) + between(-1, 1);   // 9° at dawn, ~19° mid-afternoon
  d.WEATHER_CURRENT = Math.round(temp);
  d.WEATHER_LOW = Math.round(8 + between(-1, 1));
  d.WEATHER_HIGH = Math.round(19 + between(-1, 2));
  d.HUMIDITY = Math.round(Math.min(95, Math.max(30, 90 - 3.2 * temp + between(-6, 6))));
  d.UVI = night ? 0 : Math.round(Math.max(0, 7 * Math.sin(((hours - 7) / 12) * Math.PI)));
  d.AQI = Math.round(between(14, 58));
  d.WIND = Math.round(between(1, 6));
  const dayIcons = [3, 3, 0, 4, 5, 1], nightIcons = [28, 28, 26];
  d.WEATHER = night ? nightIcons[Math.floor(rnd() * nightIcons.length)] : dayIcons[Math.floor(rnd() * dayIcons.length)];
  const t = sun;
  if (t) {
    const fmt = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
    d.SUN_RISE = fmt(t.rise); d.SUN_SET = fmt(t.set);
    d.SUN_CURRENT = minutes >= t.rise && minutes < t.set ? fmt(t.set) : fmt(t.rise);
  }
  return d;
}
function showcaseScenes() {
  const themes = project.themes && Array.isArray(project.themes.list) ? project.themes.list.length : 0;
  const langs = extraLanguages();
  const slots = elements().filter((e) => e.kind === 'EDIT_SLOT' && e.visible !== false && (e.optionalTypes || []).length > 1);
  const n = Math.max(6, Math.min(12, Math.max(themes + 1, langs.length + 1, ...slots.map((x) => x.optionalTypes.length))));
  const langCycle = ['', ...langs];
  const out = [];
  for (let k = 0; k < n; k++) {
    const picks = {};
    for (const sl of slots) picks[sl.editId] = sl.optionalTypes[k % sl.optionalTypes.length].type;
    const day = 17 + k;
    const clk = SHOWCASE_TIMES[k % SHOWCASE_TIMES.length];
    const date = { day: ((day - 1) % 28) + 1, month: REF_DATE.month, year: REF_DATE.year, weekday: ((REF_DATE.weekday - 1 + k) % 7) + 1 };
    out.push({
      clock: clk,
      date,
      data: showcaseData(k, clk, date),
      lang: langCycle[k % langCycle.length],
      theme: themes ? k % (themes + 1) : 0,
      picks,
    });
  }
  return out;
}
// The showcase: every scene (time of day, date, theme, language, complication choices, readings) runs the face's own code on its own virtual clock
// and contributes a short smooth clip (about 13 fps, so motion reads as motion, not as a slideshow); a face that does not move contributes one still.
// (the opening after a waking is the show of a face that plays a movie in its code: those give a few wakings, each from its first moment, at the movie's 16 fps)
function captureShowcaseGif(sceneMs = 1500) {
  const moving = faceMoves(), movie = faceWakes();
  if (movie) sceneMs = 4500;
  const dt = movie ? 62.5 : moving ? 75 : sceneMs, per = moving ? Math.round(sceneMs / dt) : 1, warm = moving && !movie ? 2000 : 0;
  const scenes = showcaseScenes().filter((_, k) => !movie || (k < 8 && k % 2 === 0)).map((view) => ({
    start: new Date(view.date.year, view.date.month - 1, view.date.day, view.clock.h, view.clock.m, view.clock.s),
    warm, frames: per, dt, restart: true, view,
  }));
  const frames = recordScenes(scenes);
  // a face with its own always-on design ends with it (the last scene's time and data), so the loop shows what the watch dims to
  const d = dev(), hasAod = elements().some((e) => e.visible !== false && (e.show === 'aod' || e.show === 'both'));
  const aod = hasAod ? composePreviewCanvas(true, { ...scenes[scenes.length - 1].view, state: 'aod' }).getContext('2d').getImageData(0, 0, d.w, d.h) : null;
  return fitGif(frames, dt, per, { fade: movie ? 0 : 3, fadeMs: 240, aod, holdMs: 1500, loop: true, wake: movie });
}

// ----------------------------------------------------------------- layers --
function groupName(gid) { return (project.groups && project.groups[gid]) || `Group ${String(gid).replace(/^g/, '')}`; }
// Rename a group: the name is a designer label (groups are a designer concept —
// the watch sees the layers, not the grouping), so it is only stored in the
// project file.
function renameGroup(gid, name) {
  if (!project || !gid) return;
  pushHistory();
  project.groups = project.groups || {};
  const n = String(name == null ? '' : name).trim();
  if (n) project.groups[gid] = n; else delete project.groups[gid];
  refreshPanels(); render(); scheduleCode();
}
// the group every selected layer belongs to, when the whole selection is one
function commonGroup(sel) {
  const g = sel.length > 1 && sel[0] ? sel[0].group : null;
  return g && sel.every((e) => e.group === g) ? g : null;
}
// inline rename in the layers panel (double-click the group name)
function startGroupRename(gid, span) {
  const inp = document.createElement('input');
  inp.type = 'text';
  inp.className = 'gname-edit';
  inp.value = groupName(gid);
  span.replaceWith(inp);
  inp.focus();
  inp.select();
  let closed = false;
  const done = (save) => {
    if (closed) return;
    closed = true;
    const v = inp.value;
    if (inp.parentNode) inp.replaceWith(span);
    if (save && v.trim() !== groupName(gid)) renameGroup(gid, v);
  };
  inp.onkeydown = (ev) => {
    ev.stopPropagation();
    if (ev.key === 'Enter') done(true);
    else if (ev.key === 'Escape') done(false);
  };
  inp.onblur = () => done(true);
  inp.onclick = (ev) => ev.stopPropagation();
  inp.ondblclick = (ev) => ev.stopPropagation();
}
// the same rename, as a Properties row (a whole group is selected)
function groupNameInput(gid) {
  const inp = document.createElement('input');
  inp.type = 'text';
  inp.value = groupName(gid);
  inp.placeholder = 'Group name';
  inp.onchange = () => renameGroup(gid, inp.value);
  inp.onkeydown = (ev) => { if (ev.key === 'Enter') inp.blur(); else if (ev.key === 'Escape') { inp.value = groupName(gid); inp.blur(); } };
  return inp;
}
const ICON = {
  grip: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="9" cy="6" r="1.6"/><circle cx="15" cy="6" r="1.6"/><circle cx="9" cy="12" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="9" cy="18" r="1.6"/><circle cx="15" cy="18" r="1.6"/></svg>',
  eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/></svg>',
  eyeOff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 3l18 18"/><path d="M10.6 5.2A9.6 9.6 0 0 1 12 5c6 0 10 7 10 7a17 17 0 0 1-2.4 3.2M6.3 6.3A17 17 0 0 0 2 12s4 7 10 7a9.6 9.6 0 0 0 3-.5"/></svg>',
  lock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>',
  unlock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 7.5-2"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 7h16M9 7V5h6v2M6 7l1 13h10l1-13"/></svg>',
  img: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 16l5-5 4 4 3-2 6 6"/><circle cx="9" cy="9" r="1.4"/></svg>',
  clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  data: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 19V5M4 19h16"/><path d="M8 19v-6M12 19V9M16 19v-4"/></svg>',
  shape: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="6" width="18" height="12" rx="2"/></svg>',
  text: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 6V4h16v2M12 4v16M8 20h8"/></svg>',
  dup: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="8.5" y="8.5" width="12" height="12" rx="2.6"/><path d="M15.5 5.4A2.6 2.6 0 0 0 12.9 3H5.6A2.6 2.6 0 0 0 3 5.6v7.3A2.6 2.6 0 0 0 5.4 15.5"/></svg>',
  group: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="2.5" y="2.5" width="19" height="19" rx="3.2" stroke-dasharray="3.4 2.6"/><rect x="6" y="6" width="7" height="7" rx="1.7" fill="currentColor" stroke="none"/><rect x="11.5" y="11.5" width="7" height="7" rx="1.7" fill="currentColor" stroke="none"/></svg>',
  upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4m0 0L7 9m5-5 5 5"/><path d="M4 20h16"/></svg>',
  x: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  toFront: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h14"/><path d="M12 20V9m0 0-4 4m4-4 4 4"/></svg>',
  forward: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V6m0 0-5 5m5-5 5 5"/></svg>',
  backward: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v13m0 0-5-5m5 5 5-5"/></svg>',
  toBack: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 20h14"/><path d="M12 4v11m0 0-4-4m4 4 4-4"/></svg>',
  folder: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
  chevron: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
  ungroup: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M2.5 8.5V5.7A3.2 3.2 0 0 1 5.7 2.5h2.8M15.5 2.5h2.8a3.2 3.2 0 0 1 3.2 3.2v2.8M21.5 15.5v2.8a3.2 3.2 0 0 1-3.2 3.2h-2.8M8.5 21.5H5.7a3.2 3.2 0 0 1-3.2-3.2v-2.8"/><rect x="5.5" y="5.5" width="6.5" height="6.5" rx="1.7" fill="currentColor" stroke="none"/><rect x="13.5" y="13.5" width="5.5" height="5.5" rx="1.6" fill="currentColor" stroke="none"/></svg>',
};
function kindIcon(kind) {
  const k = kindById(kind);
  const g = k ? k.group : 'Image';
  return g === 'Time' || g === 'Clock' ? ICON.clock : g === 'Data' ? ICON.data : g === 'Shape' ? ICON.shape : g === 'Text' ? ICON.text : ICON.img;
}
// what a tap shortcut opens, without the "(tap)" the shortcut-only entries carry
function clickTarget(e) {
  const k = e.dataType || 'OUTDOOR_RUNNING', d = (DATA_TYPES || []).find((x) => x.key === k);
  return String(d ? d.label : k).replace(/\s*\(tap\)\s*$/i, '');
}
function aodBadge(e) {
  if (e.show === 'aod') return 'AOD';
  if (e.show === 'both') return 'BOTH';
  if (e.show === 'edit') return 'EDIT';
  return null;
}
function layerLabel(e) {
  return e.name || (kindById(e.kind) ? kindById(e.kind).label : e.kind);
}
// dimmed in the layers list: the focused view (Normal / AOD) doesn't draw it
// the Edit view lists what belongs to customising: masks, complication slots and their choice layers
const editRelated = (e) => e.show === 'edit' || e.kind === 'EDIT_SLOT' || (e.editSlot != null && e.editSlot !== '');
const offView = (e) => layerFocus && (previewMode === 'edit' ? !editRelated(e) : !showAllowed(e.show, previewMode));
// double-click a layer's name in the Layers panel to rename it in place (Enter saves, Escape cancels)
function startLayerRename(e, span) {
  const inp = document.createElement('input');
  inp.type = 'text';
  inp.className = 'gname-edit';
  inp.value = layerLabel(e);
  span.replaceWith(inp);
  inp.focus();
  inp.select();
  let closed = false;
  const done = (save) => {
    if (closed) return;
    closed = true;
    const v = inp.value.trim();
    if (inp.parentNode) inp.replaceWith(span);
    if (save && v && v !== layerLabel(e)) { pushHistory(); e.name = v; refreshPanels(); scheduleCode(); }
  };
  inp.onkeydown = (ev) => {
    ev.stopPropagation();
    if (ev.key === 'Enter') done(true);
    else if (ev.key === 'Escape') done(false);
  };
  inp.onblur = () => done(true);
  inp.onclick = (ev) => ev.stopPropagation();
  inp.ondblclick = (ev) => ev.stopPropagation();
}
function layerRow(e) {
  const row = document.createElement('div');
  row.className = 'layer' + (e.id === selectedId ? ' sel' : '') + (multiSel.has(e.id) && e.id !== selectedId ? ' multi' : '')
    + (e.visible === false ? ' hid' : '') + (e.locked ? ' locked' : '') + (offView(e) ? ' offview' : '');
  row.dataset.id = e.id;
  if (offView(e)) row.title = `${previewMode === 'edit' ? 'Not part of the customise screen' : `Not drawn in ${previewMode === 'aod' ? 'AOD' : 'the normal face'}`} — switch the filter to All to edit it`;
  const left = document.createElement('span');
  left.className = 'lname';
  const grip = document.createElement('span');
  grip.className = 'grip'; grip.innerHTML = ICON.grip;
  const icon = document.createElement('span');
  icon.className = 'licon'; icon.innerHTML = kindIcon(e.kind);
  const nm = document.createElement('span');
  nm.className = 'nname'; nm.textContent = layerLabel(e);
  const badge = aodBadge(e);
  left.appendChild(grip); left.appendChild(icon);
  if (e.showWhen) {
    const w = document.createElement('span');
    w.className = 'grp when'; w.textContent = e.showWhen.toUpperCase();
    w.title = { am: 'Visible before noon only', pm: 'Visible after noon only', sunset: 'Visible while the next sun event is the sunset (from sunrise until sunset)', sunrise: 'Visible while the next sun event is the sunrise (from sunset until sunrise)' }[e.showWhen] || '';
    left.appendChild(w);
  }
  if (badge) { const b = document.createElement('span'); b.className = 'grp ' + badge.toLowerCase(); b.textContent = badge; b.title = 'Shown in: ' + badge.toLowerCase(); left.appendChild(b); }
  if (e.kind === 'IMG_CLICK' || e.kind === 'TAP') {
    const t = document.createElement('span');
    t.className = 'grp tap'; t.textContent = 'TAP';
    t.title = e.kind === 'IMG_CLICK' ? `Tap shortcut: tapping it on the watch opens ${clickTarget(e)}` : 'Tap zone: does something when tapped';
    left.appendChild(t);
  }
  left.appendChild(nm);
  nm.title = 'Double-click to rename this layer';
  const right = document.createElement('span');
  right.className = 'lrow-r';
  const mk = (cls, html, title, fn) => {
    const b = document.createElement('button');
    b.className = 'lb ' + cls; b.innerHTML = html; b.title = title;
    b.onclick = (ev) => { ev.stopPropagation(); fn(); };
    return b;
  };
  right.appendChild(mk('vis', e.visible === false ? ICON.eyeOff : ICON.eye, e.visible === false ? 'Show' : 'Hide', () => {
    pushHistory(); e.visible = e.visible === false ? true : false; refreshPanels(); render();
  }));
  right.appendChild(mk('lock' + (e.locked ? ' on' : ''), e.locked ? ICON.lock : ICON.unlock, e.locked ? 'Unlock' : 'Lock', () => {
    pushHistory(); e.locked = !e.locked; refreshPanels(); render();
  }));
  right.appendChild(mk('trash', ICON.trash, 'Delete', () => { deleteElements([e]); }));
  row.appendChild(left); row.appendChild(right);
  row.onclick = (ev) => {
    if (offView(e)) return;   // not part of this view: disabled until the filter is All
    if (ev.ctrlKey || ev.metaKey || ev.shiftKey) {
      if (multiSel.has(e.id)) multiSel.delete(e.id); else multiSel.add(e.id);
      selectedId = e.id;
    } else { selectedId = e.id; multiSel = new Set([e.id]); }
    refreshPanels(); render();
  };
  return row;
}
// A group in the Layers panel: a header that selects the whole group (and
// drags it as one unit), with its own show / lock switches acting on every
// member, and an indented body holding the members.
function groupBlock(gid, members) {
  const collapsed = groupCollapsed.has(gid);
  const allSel = members.length > 0 && members.every((m) => multiSel.has(m.id));
  const someSel = !allSel && members.some((m) => multiSel.has(m.id));
  const allHidden = members.every((m) => m.visible === false);
  const allLocked = members.every((m) => m.locked);
  const wrap = mkEl('div', 'group-block' + (collapsed ? ' collapsed' : '') + (allSel ? ' sel' : ''));
  const head = mkEl('div', 'group-row' + (collapsed ? ' collapsed' : '') + (allSel ? ' sel' : someSel ? ' part' : '')
    + (allHidden ? ' hid' : '') + (members.every(offView) ? ' offview' : ''));
  const grip = mkEl('span', 'grip'); grip.innerHTML = ICON.grip;
  grip.title = 'Drag to move the whole group';
  const chev = mkEl('button', 'gchev'); chev.type = 'button'; chev.innerHTML = ICON.chevron;
  chev.title = collapsed ? 'Expand' : 'Collapse';
  chev.onclick = (ev) => {
    ev.stopPropagation();
    if (groupCollapsed.has(gid)) groupCollapsed.delete(gid); else groupCollapsed.add(gid);
    refreshPanels();
  };
  const icon = mkEl('span', 'gicon'); icon.innerHTML = ICON.folder;
  const nm = mkEl('span', 'gname', groupName(gid));
  nm.title = 'Double-click to rename this group';
  nm.ondblclick = (ev) => { ev.stopPropagation(); startGroupRename(gid, nm); };
  head.dataset.gid = gid;
  const cnt = mkEl('span', 'gcount', String(members.length));
  cnt.title = `${members.length} layer${members.length === 1 ? '' : 's'}`;
  const right = mkEl('span', 'lrow-r');
  const btn = (cls, html, title, fn) => {
    const b = mkEl('button', 'lb ' + cls); b.type = 'button'; b.innerHTML = html; b.title = title;
    b.onclick = (ev) => { ev.stopPropagation(); fn(); };
    return b;
  };
  right.appendChild(btn('vis', allHidden ? ICON.eyeOff : ICON.eye, allHidden ? 'Show the group' : 'Hide the group', () => {
    pushHistory(); for (const m of members) m.visible = allHidden; refreshPanels(); render(); scheduleCode();
  }));
  right.appendChild(btn('lock' + (allLocked ? ' on' : ''), allLocked ? ICON.lock : ICON.unlock, allLocked ? 'Unlock the group' : 'Lock the group', () => {
    pushHistory(); for (const m of members) m.locked = !allLocked; refreshPanels(); render();
  }));
  head.appendChild(grip); head.appendChild(chev); head.appendChild(icon); head.appendChild(nm); head.appendChild(cnt); head.appendChild(right);
  head.onclick = () => {
    const live = members.filter((m) => !offView(m));
    if (!live.length) return;
    selectedId = live[0].id;
    multiSel = new Set(live.map((m) => m.id));
    refreshPanels(); render();
  };
  const body = mkEl('div', 'group-body');
  body.dataset.gid = gid;
  for (const m of members) body.appendChild(layerRow(m));
  wrap.appendChild(head); wrap.appendChild(body);
  return wrap;
}
// Rows drag from anywhere (the buttons excepted). A group block drags as one
// unit in the top-level list; a group body takes layers but never another
// group, so groups stay one level deep.
function makeSortable(container, { root = false } = {}) {
  if (typeof Sortable === 'undefined') return;
  Sortable.create(container, {
    group: root ? { name: 'wf-layers' } : { name: 'wf-layers', put: (_to, _from, dragEl) => !dragEl.classList.contains('group-block') },
    draggable: root ? '.layer, .group-block' : '.layer',
    filter: '.lb, .gchev, .gname-edit, input, .offview', preventOnFilter: false,
    animation: 120, fallbackTolerance: 4,
    ghostClass: 'sortable-ghost', chosenClass: 'sortable-chosen', fallbackClass: 'sortable-fallback',
    fallbackOnBody: true,
    onEnd: applyLayerOrder,
  });
}
// The panel lists layers top (front) to bottom (back); read it back in exactly
// that order — a group block contributes its members where it sits — and
// store the reverse as the paint order.
function applyLayerOrder() {
  const rootList = document.querySelector('#layers .layers-list');
  if (!rootList || !project) return;
  const order = [];
  const usedGroups = new Set();
  const take = (row, gid) => {
    const e = elementById(row.dataset.id);
    if (!e) return;
    e.group = gid;
    order.push(e);
  };
  for (const child of rootList.children) {
    if (child.classList.contains('layer')) take(child, null);
    else if (child.classList.contains('group-block')) {
      const body = child.querySelector('.group-body');
      const gid = body && body.dataset.gid;
      if (!gid) continue;
      body.querySelectorAll(':scope > .layer').forEach((row) => { take(row, gid); usedGroups.add(gid); });
    }
  }
  if (order.length !== elements().length) { refreshPanels(); return; }   // never lose a layer to a stray drop
  const before = snapshot();
  for (const gid of Object.keys(project.groups || {})) {
    if (!usedGroups.has(gid)) delete project.groups[gid];
  }
  project.elements = order.reverse();
  commitHistory(before);
  refreshPanels(); render(); scheduleCode();
}
// Paint order as the panel shows it: top-level units (a layer, or a whole
// group) from front to back, a group's members in their own order.
function layerUnits() {
  const units = [];
  const byGroup = new Map();
  for (const e of [...elements()].reverse()) {
    if (e.group) {
      if (!byGroup.has(e.group)) { const u = { gid: e.group, members: [] }; byGroup.set(e.group, u); units.push(u); }
      byGroup.get(e.group).members.push(e);
    } else units.push({ el: e });
  }
  return units;
}
function unitsToElements(units) {
  const front = [];
  for (const u of units) front.push(...(u.members || [u.el]));
  return front.reverse();
}
// move the marked items of a front-to-back list: front / back / forward / backward
function moveMarked(list, marked, how) {
  const on = list.map((x) => marked(x));
  if (how === 'front') return [...list.filter((_, i) => on[i]), ...list.filter((_, i) => !on[i])];
  if (how === 'back') return [...list.filter((_, i) => !on[i]), ...list.filter((_, i) => on[i])];
  const out = list.slice(), flags = on.slice();
  if (how === 'forward') {
    for (let i = 1; i < out.length; i++) {
      if (flags[i] && !flags[i - 1]) { [out[i - 1], out[i]] = [out[i], out[i - 1]]; [flags[i - 1], flags[i]] = [flags[i], flags[i - 1]]; }
    }
  } else {
    for (let i = out.length - 2; i >= 0; i--) {
      if (flags[i] && !flags[i + 1]) { [out[i + 1], out[i]] = [out[i], out[i + 1]]; [flags[i + 1], flags[i]] = [flags[i], flags[i + 1]]; }
    }
  }
  return out;
}
// Bring forward / send backward / to front / to back. Part of one group moves
// inside that group; anything else moves whole units (a selected member takes
// its group along), so the panel and the paint order never disagree.
function reorderSelection(how) {
  const sel = selection();
  if (!project || !sel.length) return;
  const ids = new Set(sel.map((e) => e.id));
  const before = snapshot();
  const units = layerUnits();
  const gid = sel[0].group;
  const unit = gid ? units.find((u) => u.gid === gid) : null;
  if (unit && sel.every((e) => e.group === gid) && sel.length < unit.members.length) {
    unit.members = moveMarked(unit.members, (e) => ids.has(e.id), how);
    project.elements = unitsToElements(units);
  } else {
    const hit = (u) => (u.members ? u.members.some((e) => ids.has(e.id)) : ids.has(u.el.id));
    project.elements = unitsToElements(moveMarked(units, hit, how));
  }
  if (!commitHistory(before)) {
    status(`Already at the ${how === 'front' || how === 'forward' ? 'front' : 'back'}.`);
    return;
  }
  refreshPanels(); render(); scheduleCode();
}
// Double-click on a layer's name renames it. A click selects the layer and rebuilds the panel, so the browser never sends
// a dblclick for it; the panel listens for the second click (detail 2) instead.
{
  const host = document.getElementById('layers');
  if (host) host.addEventListener('click', (ev) => {
    if (ev.detail !== 2) return;   // the second click of a double-click: the browser sends no dblclick once the panel was rebuilt between the clicks
    const gspan = ev.target.closest && ev.target.closest('.group-row .gname');
    if (gspan) {
      // a group's name: its header click selects the members and rebuilds the panel too
      const gid = gspan.closest('.group-row').dataset.gid;
      if (!gid) return;
      ev.preventDefault();
      ev.stopPropagation();
      startGroupRename(gid, gspan);
      return;
    }
    const span = ev.target.closest && ev.target.closest('.layer .nname');
    if (!span) return;
    const row = span.closest('.layer');
    const e = row && elements().find((x) => x.id === row.dataset.id || String(x.id) === row.dataset.id);
    if (!e) return;
    ev.preventDefault();
    ev.stopPropagation();   // the row's own click would rebuild the panel and detach the name being edited
    startLayerRename(e, span);
  }, true);
}
function renderLayers() {
  const host = $('layers');
  host.innerHTML = '';
  if (!project) return;
  const top = [...elements()].reverse();
  const byGroup = new Map();
  for (const e of top) {
    if (!e.group) continue;
    if (!byGroup.has(e.group)) byGroup.set(e.group, []);
    byGroup.get(e.group).push(e);
  }
  const rootList = document.createElement('div');
  rootList.className = 'layers-list';
  rootList.dataset.gid = '';
  const emitted = new Set();
  for (const e of top) {
    if (e.group) {
      if (emitted.has(e.group)) continue;
      emitted.add(e.group);
      rootList.appendChild(groupBlock(e.group, byGroup.get(e.group)));
      continue;
    }
    rootList.appendChild(layerRow(e));
  }
  host.appendChild(rootList);
  $('wcount').textContent = String(elements().length);
  makeSortable(rootList, { root: true });
  host.querySelectorAll('.group-body').forEach((b) => makeSortable(b));
}

// ------------------------------------------------------------ number fields --
// Number fields work the way design tools do:
//   wheel        over a focused field steps it (Shift ×10) instead of scrolling
//   ↑ / ↓        step it, Shift ×10
//   drag label   scrub: drag a row's label — or the X / Y / W / H prefix — left
//                or right, 1 unit per pixel (Shift ×10); a click still focuses
// A whole drag or wheel burst is one undo step (holdHistory / releaseHistory).
const NUM_SCOPE = '#props, #fontModal';
function scopedNumber(el) {
  return el && el.matches && el.matches('input[type="number"]') && el.closest(NUM_SCOPE) ? el : null;
}
function setNumber(inp, v) {
  const step = +inp.step || 1;
  if (inp.min !== '') v = Math.max(+inp.min, v);
  if (inp.max !== '') v = Math.min(+inp.max, v);
  v = +(Math.round(v / step) * step).toFixed(4);
  if (String(v) === inp.value) return;
  inp.value = String(v);
  inp.dispatchEvent(new Event('input', { bubbles: true }));
}
function stepNumber(inp, steps) { setNumber(inp, (+inp.value || 0) + steps * (+inp.step || 1)); }
let wheelTimer = null;
document.addEventListener('wheel', (ev) => {
  const inp = scopedNumber(ev.target);
  if (!inp || document.activeElement !== inp) return;   // unfocused: the panel scrolls
  ev.preventDefault();                                   // also stops the native step
  const d = ev.deltaY || ev.deltaX;                      // Shift+wheel turns into deltaX on macOS
  if (!d) return;
  holdHistory();
  stepNumber(inp, (d < 0 ? 1 : -1) * (ev.shiftKey ? 10 : 1));
  clearTimeout(wheelTimer);
  wheelTimer = setTimeout(releaseHistory, 500);
}, { passive: false });
document.addEventListener('keydown', (ev) => {
  const inp = scopedNumber(ev.target);
  if (!inp || (ev.key !== 'ArrowUp' && ev.key !== 'ArrowDown') || ev.metaKey || ev.ctrlKey) return;
  ev.preventDefault();
  stepNumber(inp, (ev.key === 'ArrowUp' ? 1 : -1) * (ev.shiftKey ? 10 : 1));
});
// the number field a label scrubs: a prefix's own field, or the only one in its row
function scrubTarget(lbl) {
  if (lbl.classList.contains('pfx')) return lbl.parentElement.querySelector('input[type="number"]');
  const all = lbl.parentElement.querySelectorAll('input[type="number"]');
  return all.length === 1 ? all[0] : null;
}
document.addEventListener('pointerdown', (ev) => {
  if (ev.button !== 0 || !ev.target.closest) return;
  if (ev.target.closest('.help-i')) return;
  const lbl = ev.target.closest('#props .pfx, #props .row > .lbl, #fontModal .row > .lbl');
  const inp = lbl && scrubTarget(lbl);
  if (!inp) return;
  ev.preventDefault();
  const start = +inp.value || 0, x0 = ev.clientX;
  let moved = false;
  try { lbl.setPointerCapture(ev.pointerId); } catch (e) { /* the window listeners still follow */ }
  const move = (e) => {
    const dx = e.clientX - x0;
    if (!moved && Math.abs(dx) < 3) return;
    if (!moved) { moved = true; holdHistory(); document.body.classList.add('scrubbing'); }
    setNumber(inp, start + Math.round(dx) * (e.shiftKey ? 10 : 1) * (+inp.step || 1));
  };
  const end = () => {
    window.removeEventListener('pointermove', move);
    window.removeEventListener('pointerup', end);
    window.removeEventListener('pointercancel', end);
    document.body.classList.remove('scrubbing');
    if (moved) { releaseHistory(); refreshPanels(); }
    else { inp.focus(); inp.select(); }
  };
  window.addEventListener('pointermove', move);
  window.addEventListener('pointerup', end);
  window.addEventListener('pointercancel', end);
});

// ----------------------------------------------------------------- properties --
// What each property does, shown by the ⓘ next to its label. Keyed by
// "<KIND>:<label>" for a kind-specific meaning, else by the label alone; a row
// built with an explicit title uses that instead.
const PROP_HELP = {
  'Name': 'The layer’s name in the designer and in the generated code comments. The watch never shows it.',
  'Visible when': 'Tie the layer to the time of day: AM only before noon, PM only from noon on. Use it for a lit AM / PM label drawn over a dim one — the preview follows the clock, and the exported code switches it on the watch by the hour.',
  'Show in': 'Which face variant draws this layer: Normal (screen on), AOD (always-on display, screen off), Both, or Edit (only while the wearer customises the face). Applies to every selected layer. Shortcuts: Shift+N / Shift+A / Shift+B.',
  'Alpha': 'Opacity from 0 (invisible) to 255 (solid).',
  'Code handle': 'Names this layer for your own code (Project ▸ Code): its widget is W.<handle>, and a variants layer’s picture list is F.<handle>. Letters, digits and _ only.',
  'Position': 'Top-left corner of the layer, in screen pixels from the top-left of the display. Drag the X / Y letters to scrub; the wheel steps a focused field (Shift ×10).',
  'Box': 'Width and height of the layer box, in pixels.',
  'IMG:Box': 'Size of the widget area. The watch draws the picture at its own pixel size — this does not stretch it. “Use image size” matches the two.',
  'Center': 'Centre point on the screen, in pixels.',
  'TIME_POINTER:Center': 'The point every hand turns around — normally the middle of the screen.',
  'IMG_POINTER:Center': 'Where the needle’s pivot sits on the screen.',
  'Pivot': 'The rotation centre inside the pointer image (from its top-left corner) — the point that sits on Center.',
  'Pivot X': 'Rotation centre inside the hand image, from its left edge. Usually half the image width.',
  'Pivot Y': 'Rotation centre inside the hand image, from its top edge. Usually near the bottom of the hand.',
  'Radius': 'Radius of the circle / arc in pixels — also draggable with the dot on the canvas.',
  'Helpers': 'Quick layout actions for this layer.',
  'Angle': 'Rotation in degrees, clockwise. 0 points at 12 o’clock.',
  'Pos X': 'Horizontal offset of the picture inside the widget box.',
  'Pos Y': 'Vertical offset of the picture inside the widget box.',
  'Image': 'The PNG this layer draws. Click to pick from the project with previews, or upload a new one.',
  'Pointer': 'The needle image, drawn pointing at 12 o’clock.',
  'Data': 'The sensor reading that drives this widget on the watch. The canvas previews it with the value from Test data.',
  'Level': 'A fixed value from 0 to 100, used when no data is bound.',
  'Spread': 'Horizontal distance between the progress images, in pixels.',
  'Part': 'Which part of the time this layer shows. A clock is usually an hour layer, a colon image and a minute layer.',
  'Leading 0': 'Draw 09 instead of 9.',
  'Space': 'Extra gap between digits, in pixels (negative tightens).',
  'Spacing': 'Extra gap between digits, in pixels.',
  'Align': 'Where the value sits inside its fixed-width box: left, centred or right. The box stays put while the value grows or shrinks.',
  'Follow': 'Draw this value right after the previous part (hour → minute, month → day), using its spacing and alignment.',
  'Unit': 'An image drawn right after the value — °, %, km, bpm.',
  'Decimal': 'The image used for the decimal point (distance: 5.30).',
  'Negative': 'The image used for the minus sign (temperature below zero).',
  'AM': 'Image shown before noon in the 12-hour form.',
  'PM': 'Image shown after noon in the 12-hour form.',
  'Character': 'Show the month as a name (JAN, IANUARIE) instead of digits.',
  'Text': 'The text to draw. Use a new line for several lines.',
  'Size': 'The height the glyphs are drawn at, in pixels.',
  'TEXT:Size': 'Font size in pixels.',
  'Fill': 'How the glyphs are painted: a flat colour, a 2-colour gradient, a CSS gradient or a hollow outline.',
  'Color': 'Fill colour.',
  'Outline': 'Colour of the outline ring.',
  'Outline width': 'Thickness of the outline in pixels.',
  'From': 'Gradient start colour.',
  'To': 'Gradient end colour.',
  'Angle°': 'Gradient direction in CSS degrees: 0 = up, 90 = right, 180 = down.',
  'Gradient': 'A CSS gradient, e.g. linear-gradient(180deg, #ffd400, #ff2d55).',
  'Bold': 'Thicker glyphs. The watch has no bold, so a bold layer is shipped as an image.',
  'Italic': 'Slanted glyphs. Shipped as an image, like bold.',
  'Font': 'The typeface. “composes” = letters the font lacks are built from its own glyphs; “lacks” = a system font would fill in.',
  'Weight': 'Font weight. Only fonts with several weights change; otherwise use Bold.',
  'Align H': 'Horizontal alignment of the text inside its box.',
  'Align V': 'Vertical alignment of the text inside its box.',
  'Line space': 'Extra space between lines, in pixels.',
  'Char space': 'Extra space between characters, in pixels.',
  'Status': 'The system state that shows this icon (Bluetooth disconnected, do-not-disturb, alarm, lock).',
  'Action': 'The app the watch opens when this area is tapped.',
  'Icon': 'The image shown for this widget.',
  'Line width': 'Stroke thickness in pixels.',
  'Start': 'Start angle in degrees (0 = 12 o’clock, clockwise).',
  'End': 'End angle in degrees. The value fills from Start towards End.',
  'Background': 'An image drawn behind the arc — the empty track.',
  'Cover': 'An image drawn on top of the hands’ pivot (the centre cap).',
  'FPS': 'Frames per second.',
  'Repeat': 'How many times the animation plays; 0 loops forever.',
  'Step': 'Advance this many frames per tick (2 = every other frame).',
  'Symbol': 'Type a character (°, :, ♥, A) and the image is drawn from the font below instead of picked.',
  'Redraw': 'Rasterise the images again with the style above (it also happens by itself a moment after a change).',
  'Names': 'The wording of the names: short (MON), full (MONDAY) or narrow (M).',
  'Case': 'UPPERCASE, the language’s own casing, Capitalize or lowercase.',
  'Language': 'The language the names are written in, as a tag like ro-RO or de-DE. Empty uses the project language.',
  'Label align': 'Every name sits in one cell as wide as the longest; this places each name inside it, so the label never jumps.',
  'Group name': 'A designer label for the group. The watch never sees groups.',
};
let propsHelpKind = null;      // the kind whose Properties are being built
function helpFor(label) {
  return PROP_HELP[`${propsHelpKind}:${label}`] || PROP_HELP[label] || '';
}
function mkRow(lbl, title) {
  const r = document.createElement('div');
  r.className = 'row';
  const s = document.createElement('span');
  s.className = 'lbl'; s.textContent = lbl;
  const help = title || helpFor(lbl);
  if (help) {
    // the ⓘ is drawn by CSS, so the label's text stays just the label
    const i = document.createElement('span');
    i.className = 'help-i';
    i.dataset.help = help;
    i.setAttribute('aria-label', help);
    s.appendChild(i);
  }
  r.appendChild(s);
  return r;
}
// One tooltip for every ⓘ: shown on hover, kept inside the window.
{
  const tip = document.createElement('div');
  tip.className = 'help-tip';
  tip.hidden = true;
  document.body.appendChild(tip);
  document.addEventListener('mouseover', (ev) => {
    const i = ev.target.closest && ev.target.closest('.help-i');
    if (!i) return;
    tip.textContent = i.dataset.help;
    tip.hidden = false;
    const r = i.getBoundingClientRect();
    const w = tip.offsetWidth, h = tip.offsetHeight;
    const left = Math.max(8, Math.min(r.left - 10, window.innerWidth - w - 8));
    const top = r.bottom + 6 + h > window.innerHeight - 8 ? r.top - h - 6 : r.bottom + 6;
    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  });
  document.addEventListener('mouseout', (ev) => {
    if (ev.target.closest && ev.target.closest('.help-i')) tip.hidden = true;
  });
}
// Rows about the layer as a whole (Show in, Alpha) write to every selected
// layer — the primary first, so the panel still shows that layer's values.
function commonTargets(e) {
  const sel = selection();
  return sel.length > 1 ? [e, ...sel.filter((x) => x.id !== e.id)] : [e];
}
// Multi-layer editing: when several layers (or a whole group) are selected the
// style controls write to every one of them, not just to the primary layer.
function asList(obj) { return Array.isArray(obj) ? obj : [obj]; }
function targetsFor(e, kinds) {
  const sel = selection();
  if (sel.length <= 1) return [e];
  const pool = kinds ? sel.filter((x) => kinds.has(x.kind)) : sel;
  return pool.length ? pool : [e];
}
// same idea for predicates the kind alone cannot answer (a glyph layer is one
// whose images come from the design's glyph pipeline)
function targetsWhere(e, pred) {
  const sel = selection();
  if (sel.length <= 1) return [e];
  const pool = sel.filter(pred);
  return pool.length ? pool : [e];
}
function selectOnly(e) { selectedId = e.id; multiSel = new Set([e.id]); }
function setOn(targets, key, value) { for (const t of targets) t[key] = value; }

function ctlNum(obj, key, { min, max, step = 1 } = {}) {
  const targets = asList(obj);
  const first = targets[0] || {};
  const inp = document.createElement('input');
  inp.type = 'number'; inp.step = step;
  if (min != null) inp.min = min;
  if (max != null) inp.max = max;
  inp.value = Number.isFinite(+first[key]) ? +first[key] : 0;
  inp.oninput = () => { pushHistory(); setOn(targets, key, +inp.value || 0); render(); scheduleCode(); };
  return inp;
}
function ctlText(obj, key, placeholder) {
  const targets = asList(obj);
  const first = targets[0] || {};
  const inp = document.createElement('input');
  inp.type = 'text'; inp.value = first[key] == null ? '' : first[key];
  if (placeholder) inp.placeholder = placeholder;
  // refreshPanels() rebuilds this field, so carry the focus and caret across
  inp.dataset.keepFocus = `text:${key}`;
  inp.oninput = () => { pushHistory(); setOn(targets, key, inp.value); withFocusKept(() => refreshPanels()); render(); scheduleCode(); };
  return inp;
}
function ctlColor(obj, key) {
  const targets = asList(obj);
  const first = targets[0] || {};
  const inp = document.createElement('input');
  inp.type = 'color'; inp.value = first[key] || '#ffffff';
  inp.oninput = () => { pushHistory(); setOn(targets, key, inp.value); render(); scheduleCode(); };
  return inp;
}
function ctlSelect(value, options, onChange) {
  const sel = document.createElement('select');
  for (const o of options) {
    const opt = document.createElement('option');
    opt.value = o.value; opt.textContent = o.label;
    if (o.group) { opt.disabled = true; }
    sel.appendChild(opt);
  }
  sel.value = value;
  sel.onchange = () => { pushHistory(); onChange(sel.value); refreshPanels(); render(); scheduleCode(); };
  return sel;
}
function ctlCheck(obj, key, title) {
  const targets = asList(obj);
  const first = targets[0] || {};
  const inp = document.createElement('input');
  inp.type = 'checkbox'; inp.checked = !!first[key];
  if (title) inp.title = title;
  inp.onchange = () => { pushHistory(); setOn(targets, key, inp.checked); render(); scheduleCode(); };
  return inp;
}
function ctlButton(label, title, fn) {
  const b = document.createElement('button');
  b.textContent = label;
  if (title) b.title = title;
  b.onclick = fn;
  return b;
}
function imageOptions(includeEmpty) {
  const out = includeEmpty ? [{ value: '', label: '— none —' }] : [];
  for (const im of project.images) out.push({ value: im.name, label: im.name });
  return out;
}
// ------------------------------------------------------------ image fields --
// One image control for every picture a layer points at (an Image's src, a
// unit, AM/PM, hands, icons …): a thumbnail on a checkerboard, the file name
// and size, and Choose / Upload / Clear. Choosing opens a grid of the
// project's images with previews instead of a bare list of file names.
function mkEl(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}
const IMAGE_KEYS = ['src', 'unit', 'dot', 'negative', 'hour', 'minute', 'second', 'cover', 'bg', 'am', 'pm', 'tipsBg', 'selectImage', 'unSelectImage'];
function imageUseCount(name) {
  if (!name) return 0;
  return elements().filter((x) => IMAGE_KEYS.some((k) => x[k] === name)
    || ['images', 'frames'].some((k) => (x[k] || []).includes(name))
    || (x.sets && Object.values(x.sets).some((l) => (l || []).includes(name)))).length;
}
function thumbEl(name, cls = 'thumb') {
  const t = mkEl('span', cls);
  const meta = name ? imgMeta(name) : null;
  if (meta) { const im = document.createElement('img'); im.src = meta.url; im.alt = name; t.appendChild(im); }
  else t.classList.add(name ? 'missing' : 'none');
  return t;
}
function imageField(obj, key, { onChange } = {}) {
  const name = obj[key] || '';
  const meta = name ? imgMeta(name) : null;
  const wrap = mkEl('div', 'imgfield' + (!name ? ' empty' : meta ? '' : ' missing'));
  const set = (v) => {
    if ((obj[key] || '') === v) return;
    pushHistory();
    obj[key] = v;
    if (onChange) onChange(v);
    refreshPanels(); render(); scheduleCode();
  };
  const pick = mkEl('button', 'if-pick');
  pick.type = 'button';
  pick.title = name ? `${name} — click to choose another image` : 'Choose a project image';
  pick.appendChild(thumbEl(name, 'if-thumb'));
  const txt = mkEl('span', 'if-text');
  txt.appendChild(mkEl('span', 'if-name', name || 'None'));
  const uses = imageUseCount(name);
  txt.appendChild(mkEl('span', 'if-sub', meta
    ? `${meta.width}×${meta.height}${uses > 1 ? ` · ${uses} layers` : ''}`
    : name ? 'not in the project' : 'choose…'));
  pick.appendChild(txt);
  pick.onclick = () => openImagePicker(pick, { value: name, onPick: set });
  wrap.appendChild(pick);
  const up = mkEl('button', 'if-btn');
  up.type = 'button'; up.title = 'Upload an image for this';
  up.innerHTML = ICON.upload;
  up.onclick = async () => {
    const imgs = await API.pickImages();
    if (!imgs || !imgs.length) return;
    const it = await importOneImage(imgs[0]);
    if (it) set(it.name);
  };
  wrap.appendChild(up);
  if (name) {
    const clr = mkEl('button', 'if-btn');
    clr.type = 'button'; clr.title = 'Clear';
    clr.innerHTML = ICON.x;
    clr.onclick = () => set('');
    wrap.appendChild(clr);
  }
  return wrap;
}
// An image set (digits, weekdays, levels, frames): every picture in order as a
// strip of thumbnails with its index, the count against what the widget
// expects, and the editor one click away.
function imageSetField(e, { buttons = [] } = {}) {
  const field = setFieldOf(e);
  // while the preview shows another language, the strip shows that language's pictures (read-only; Edit… still edits the default set)
  const langSet = field === 'images' && labelKind(e) && previewLang && e.sets && e.sets[previewLang] && e.sets[previewLang].length ? e.sets[previewLang] : null;
  const list = langSet || e[field] || [];
  const wrap = mkEl('div', 'setfield');
  const strip = mkEl('div', 'sf-strip');
  const shown = list.slice(0, 40);
  const labels = langSet ? localeNames(labelKind(e), previewLang, e.labelForm || 'short').map((n) => applyLabelCase(n, labelCaseOf(e)))
    : e.kind === 'IMG_WEEK' ? weekNames(e) : labelKind(e) === 'month' ? monthNames(e) : null;
  shown.forEach((n, i) => {
    const c = thumbEl(n, 'sf-cell');
    c.dataset.i = String(i);
    // a wide picture (a weekday name) gets a wide cell, so it stays readable
    const m = imgMeta(n);
    if (m && m.height) c.style.width = `${Math.min(110, Math.max(24, Math.round(34 * m.width / m.height)))}px`;
    c.title = `${i}${labels && labels[i] ? ` · ${labels[i]}` : ''} · ${n}${imgMeta(n) ? '' : ' (missing)'}`;
    c.onclick = () => openImageSet(e);
    strip.appendChild(c);
  });
  if (list.length > shown.length) strip.appendChild(mkEl('span', 'sf-more', `+${list.length - shown.length}`));
  if (!list.length) {
    const none = mkEl('button', 'sf-empty', 'No images yet — add or generate a set');
    none.type = 'button';
    none.onclick = () => openImageSet(e);
    strip.appendChild(none);
  }
  wrap.appendChild(strip);
  const foot = mkEl('div', 'sf-foot');
  const first = list.map(imgMeta).find(Boolean);
  foot.appendChild(mkEl('span', 'sf-count', `${list.length} image${list.length === 1 ? '' : 's'}${first ? ` · ${first.width}×${first.height}` : ''}`));
  const hint = langSet ? `${trLabelOf(previewLang)} · preview language` : setHint(e.kind, e);
  if (hint) foot.appendChild(mkEl('span', 'sf-hint', hint));
  foot.appendChild(mkEl('span', 'flex-1'));
  for (const b of buttons) foot.appendChild(b);
  const edit = ctlButton('Edit…', 'Reorder, add, remove or generate the images', () => openImageSet(e));
  foot.appendChild(edit);
  wrap.appendChild(foot);
  return wrap;
}
// a titled section inside Properties
function section(host, title) {
  const h = mkEl('div', 'psec', title);
  host.appendChild(h);
  return h;
}
// a row whose control takes the full width under its label
function stackRow(label, control, title) {
  const r = ctlRow(label, control, title);
  r.classList.add('stack');
  return r;
}

// ------------------------------------------------------------ image picker --
// A popover grid of the project's images with previews. Single mode picks one
// (or None); multi mode collects several, in click order, for an image set.
let pickerEl = null;
function closeImagePicker() {
  if (!pickerEl) return;
  pickerEl.remove();
  pickerEl = null;
  document.removeEventListener('mousedown', pickerOutside, true);
  document.removeEventListener('keydown', pickerKey, true);
}
function pickerOutside(ev) { if (pickerEl && !pickerEl.contains(ev.target)) closeImagePicker(); }
function pickerKey(ev) { if (ev.key === 'Escape') { ev.stopPropagation(); closeImagePicker(); } }
function openImagePicker(anchor, { value = '', multi = false, onPick } = {}) {
  closeImagePicker();
  const box = mkEl('div', 'imgpicker');
  const head = mkEl('div', 'ip-head');
  const search = document.createElement('input');
  search.type = 'text';
  search.placeholder = `Search ${project.images.length} images`;
  head.appendChild(search);
  box.appendChild(head);
  const grid = mkEl('div', 'ip-grid');
  box.appendChild(grid);
  const foot = mkEl('div', 'ip-foot');
  const upload = ctlButton('Upload…', 'Import images from disk', async () => {
    closeImagePicker();
    const imgs = await API.pickImages();
    if (!imgs || !imgs.length) return;
    const added = await importImages(multi ? imgs : imgs.slice(0, 1));
    if (added.length) onPick(multi ? added.map((a) => a.name) : added[0].name);
  });
  foot.appendChild(upload);
  foot.appendChild(mkEl('span', 'flex-1'));
  const chosen = [];
  let addBtn = null;
  if (multi) {
    addBtn = ctlButton('Add', '', () => { const v = chosen.slice(); closeImagePicker(); if (v.length) onPick(v); });
    addBtn.className = 'primary';
    foot.appendChild(addBtn);
  }
  box.appendChild(foot);
  const sync = () => {
    if (!addBtn) return;
    addBtn.disabled = !chosen.length;
    addBtn.textContent = chosen.length ? `Add ${chosen.length}` : 'Add';
    grid.querySelectorAll('.ip-cell[data-name]').forEach((c) => {
      const at = chosen.indexOf(c.dataset.name);
      c.classList.toggle('on', at >= 0);
      c.dataset.order = at >= 0 ? String(at + 1) : '';
    });
  };
  const cell = (name) => {
    const b = mkEl('button', 'ip-cell' + (!multi && name === value ? ' on' : ''));
    b.type = 'button';
    if (name) b.dataset.name = name;
    b.appendChild(thumbEl(name, 'ip-thumb'));
    const meta = name ? imgMeta(name) : null;
    b.appendChild(mkEl('span', 'ip-name', name || 'None'));
    b.appendChild(mkEl('span', 'ip-sub', meta ? `${meta.width}×${meta.height}` : name ? '' : 'no image'));
    b.title = name || 'No image';
    b.onclick = () => {
      if (!multi) { closeImagePicker(); onPick(name); return; }
      const at = chosen.indexOf(name);
      if (at >= 0) chosen.splice(at, 1); else chosen.push(name);
      sync();
    };
    return b;
  };
  const fill = () => {
    const q = search.value.trim().toLowerCase();
    grid.innerHTML = '';
    if (!multi && !q) grid.appendChild(cell(''));
    const list = project.images.filter((i) => !q || i.name.toLowerCase().includes(q));
    for (const im of list) grid.appendChild(cell(im.name));
    if (!list.length) grid.appendChild(mkEl('div', 'ip-empty', project.images.length ? 'No image matches.' : 'The project has no images yet — upload some.'));
    sync();
  };
  search.oninput = fill;
  search.onkeydown = (ev) => {
    if (ev.key !== 'Enter') return;
    const firstCell = grid.querySelector('.ip-cell[data-name]');
    if (firstCell) firstCell.click();
  };
  fill();
  document.body.appendChild(box);
  pickerEl = box;
  // below the anchor, kept inside the window (above it when there is no room)
  const r = anchor.getBoundingClientRect();
  const bw = box.offsetWidth, bh = box.offsetHeight;
  const left = Math.max(8, Math.min(r.left, window.innerWidth - bw - 8));
  const below = r.bottom + 6 + bh <= window.innerHeight - 8;
  box.style.left = `${left}px`;
  box.style.top = `${below ? r.bottom + 6 : Math.max(8, r.top - bh - 6)}px`;
  setTimeout(() => search.focus(), 0);
  document.addEventListener('mousedown', pickerOutside, true);
  document.addEventListener('keydown', pickerKey, true);
}
function setHint(kind, e) {
  const n = (e.images || []).length;
  if (kind === 'IMG_WEEK') return n === 7 ? '' : `weekday sets use 7 images (have ${n})`;
  if (kind === 'TEXT_IMG' || kind === 'IMG_TIME' || kind === 'IMG_DATE') return n === 10 ? '' : `digit sets use 10 images, 0-9 (have ${n})`;
  if (e.dataType === 'WEATHER') return n === 29 ? '' : `the weather set uses 29 icons in the spec order (have ${n})`;
  if (kind === 'IMG_LEVEL' || kind === 'IMG_PROGRESS') return n ? '' : 'add an image per level';
  return '';
}
function dtOptions(forClick, forText = false) {
  const groups = [];
  const out = [];
  // a tap shortcut's type is what it opens: the shortcut-only entries (Moon, Outdoor running …) and
  // every reading (HEART opens the heart-rate screen, STEP the activity one …), shortcuts listed first
  const list = forClick ? [...DATA_TYPES.filter((d) => d.clickOnly), ...DATA_TYPES.filter((d) => !d.clickOnly)] : DATA_TYPES;
  for (const d of list) {
    if (!forClick && d.clickOnly) continue;
    if (d.textOnly && !forText) continue;   // a time string like “9:07 pm” has no digit pictures
    if (d.preview == null && !d.bound) continue;
    if (d.key === 'TIME' || d.key === 'DATE' || d.key === 'WEEK') continue;
    let g = groups.find((x) => x.label === d.group);
    if (!g) { g = { label: d.group, value: `__${d.group}` }; groups.push(g); out.push(g); }
    out.push({ value: d.key, label: d.label });
  }
  return out.map((o) => o.value.startsWith('__') ? { value: o.value, label: o.label, group: true } : o);
}
function groupBox(title) {
  const box = document.createElement('div');
  box.className = 'group-box';
  const head = document.createElement('div');
  head.className = 'gb-head'; head.textContent = title;
  box.appendChild(head);
  return box;
}
// The top of Properties: what this layer is, its box, and a link to the Zepp
// docs page of the widget it becomes.
function propsHeader(e) {
  const k = kindById(e.kind);
  const b = elBox(e);
  const h = mkEl('div', 'phdr');
  const ic = mkEl('span', 'ph-icon'); ic.innerHTML = kindIcon(e.kind);
  const main = mkEl('div', 'ph-main');
  main.appendChild(mkEl('div', 'ph-kind', k ? k.label : e.kind));
  main.appendChild(mkEl('div', 'ph-sub', `${Math.round(b.x)}, ${Math.round(b.y)} · ${Math.round(b.w)}×${Math.round(b.h)}${e.locked ? ' · locked' : ''}${e.visible === false ? ' · hidden' : ''}`));
  const docs = mkEl('button', 'ph-docs', `${(k && k.docs) || e.kind} ↗`);
  docs.type = 'button';
  docs.title = `Open the Zepp OS docs for hmUI.widget.${(k && k.docs) || e.kind}`;
  docs.onclick = () => API.openExternal(`https://docs.zepp.com/docs/watchface/api/hmUI/widget/${(k && k.docs) || e.kind}/`);
  h.appendChild(ic); h.appendChild(main); h.appendChild(docs);
  return h;
}
// a row with two short number fields side by side (X / Y, W / H)
function pairRow(label, parts, title) {
  const wrap = mkEl('div', 'pair');
  for (const [pfx, ctl] of parts) {
    const f = mkEl('label', 'pf');
    f.appendChild(mkEl('span', 'pfx', pfx));
    f.appendChild(ctl);
    wrap.appendChild(f);
  }
  return ctlRow(label, wrap, title);
}
// Which face variant a layer belongs to — Normal (screen on), AOD (screen off),
// both, or Edit (only while the wearer customises the face) — as one-click
// segments that set every selected layer at once. A mixed selection lights no
// segment and says how it splits.
const SHOW_SEGMENTS = [
  ['normal', 'Normal', 'Only while the screen is on'],
  ['aod', 'AOD', 'Only on the always-on (screen-off) display'],
  ['both', 'Both', 'In the normal face and in AOD (exported as two widgets)'],
  ['edit', 'Edit', 'Only while the wearer customises the face'],
];
function ctlShowIn(targets) {
  const wrap = mkEl('div', 'seg');
  const cur = new Set(targets.map((t) => t.show || 'normal'));
  for (const [key, label, tip] of SHOW_SEGMENTS) {
    const b = mkEl('button', 'seg-b' + (cur.size === 1 && cur.has(key) ? ' on' : ''), label);
    b.type = 'button';
    b.dataset.show = key;
    b.title = targets.length > 1 ? `${tip} — all ${targets.length} selected layers` : tip;
    b.onclick = () => setShowIn(targets, key);
    wrap.appendChild(b);
  }
  if (cur.size > 1) {
    const counts = SHOW_SEGMENTS.map(([k, l]) => [l, targets.filter((t) => (t.show || 'normal') === k).length]).filter(([, n]) => n);
    wrap.title = `Mixed: ${counts.map(([l, n]) => `${n} ${l}`).join(', ')}`;
    wrap.classList.add('mixed');
  }
  return wrap;
}
const WHEN_SEGMENTS = [
  ['', 'Always', 'Drawn at any time of day'],
  ['am', 'AM', 'Only before noon — e.g. a lit “AM” label. The watch switches it by the hour.'],
  ['pm', 'PM', 'Only from noon on — e.g. a lit “PM” label. The watch switches it by the hour.'],
  ['sunset', 'Sunset', 'Only while the next sun event is the sunset (from sunrise until sunset). The watch reads today\'s sunrise and sunset from the weather data.'],
  ['sunrise', 'Sunrise', 'Only while the next sun event is the sunrise (from sunset until sunrise). The watch reads today\'s sunrise and sunset from the weather data.'],
];
function ctlWhen(targets) {
  const wrap = mkEl('div', 'seg');
  wrap.style.gridTemplateColumns = 'repeat(3, 1fr)';
  const cur = new Set(targets.map((t) => t.showWhen || ''));
  for (const [key, label, tip] of WHEN_SEGMENTS) {
    const b = mkEl('button', 'seg-b' + (cur.size === 1 && cur.has(key) ? ' on' : ''), label);
    b.type = 'button'; b.title = tip;
    b.onclick = () => {
      if (targets.every((t) => (t.showWhen || '') === key)) return;
      pushHistory();
      for (const t of targets) { if (key) t.showWhen = key; else delete t.showWhen; }
      refreshPanels(); render(); scheduleCode();
      status(key ? (key === 'sunset' || key === 'sunrise' ? `Shown while the next sun event is the ${key} — the preview assumes sunrise 06:30 and sunset 18:30; the watch uses today's real times.` : `Shown ${key === 'am' ? 'before' : 'after'} noon only — the preview follows the clock (${String(clock.h).padStart(2, '0')}:${String(clock.m).padStart(2, '0')}).`) : 'Shown at any time of day.');
    };
    wrap.appendChild(b);
  }
  return wrap;
}
function setShowIn(targets, key) {
  if (!targets.length || targets.every((t) => (t.show || 'normal') === key)) return;
  pushHistory();
  setOn(targets, 'show', key);
  refreshPanels(); render(); scheduleCode();
  const name = SHOW_SEGMENTS.find(([k]) => k === key)[1];
  status(`${targets.length === 1 ? `“${layerLabel(targets[0])}”` : `${targets.length} layers`} → ${name === 'Both' ? 'Normal + AOD' : name}.`);
}
// opacity as a slider with its number beside it
function ctlAlpha(targets) {
  const first = targets[0] || {};
  const v0 = Number.isFinite(+first.alpha) ? +first.alpha : 255;
  const wrap = mkEl('div', 'rowctl');
  const range = document.createElement('input');
  range.type = 'range'; range.min = 0; range.max = 255; range.value = v0;
  const n = document.createElement('input');
  n.type = 'number'; n.min = 0; n.max = 255; n.value = v0; n.className = 'num-sm';
  const set = (v) => {
    v = Math.max(0, Math.min(255, Math.round(+v || 0)));
    pushHistory(); setOn(targets, 'alpha', v);
    range.value = v; n.value = v;
    render(); scheduleCode();
  };
  range.oninput = () => set(range.value);
  n.oninput = () => set(n.value);
  wrap.appendChild(range); wrap.appendChild(n);
  return wrap;
}
// Quick layout actions: centre on the screen, match the picture's own size.
function geoHelpers(e) {
  const d = dev();
  const wrap = mkEl('div', 'rowctl wrap');
  const center = (axis) => {
    pushHistory();
    if (e.kind === 'TIME_POINTER' || e.kind === 'IMG_POINTER' || e.kind === 'DATE_POINTER') {
      if (axis !== 'y') e.centerX = Math.round(d.w / 2);
      if (axis !== 'x') e.centerY = Math.round(d.h / 2);
    } else {
      const b = elBox(e);
      moveEl(e, axis !== 'y' ? Math.round(d.w / 2 - (b.x + b.w / 2)) : 0, axis !== 'x' ? Math.round(d.h / 2 - (b.y + b.h / 2)) : 0);
    }
    refreshPanels(); render(); scheduleCode();
  };
  wrap.appendChild(ctlButton('Center ↔', 'Centre horizontally on the screen', () => center('x')));
  wrap.appendChild(ctlButton('Center ↕', 'Centre vertically on the screen', () => center('y')));
  const pic = ['IMG', 'IMG_STATUS', 'IMG_CLICK', 'IMG_LEVEL'].includes(e.kind)
    ? imgMeta(e.kind === 'IMG_LEVEL' ? (e.images || [])[0] : e.src) : null;
  if (pic && (+e.w !== pic.width || +e.h !== pic.height)) {
    wrap.appendChild(ctlButton('Use image size', `Set W×H to the picture's ${pic.width}×${pic.height}`, () => {
      pushHistory(); e.w = pic.width; e.h = pic.height; refreshPanels(); render(); scheduleCode();
    }));
  }
  return wrap;
}
// Rebuilding the panel empties it for a moment, which clamps the panel's own
// scroll to the top — remember where it was and put it back, so typing in a
// field (the Symbol field especially: the font rows come and go) does not jump.
function renderProps() {
  const host = $('props');
  const keepTop = host.scrollTop;
  renderPropsBody(host);
  if (host.scrollTop !== keepTop) host.scrollTop = keepTop;
}
function renderPropsBody(host) {
  host.innerHTML = '';
  if (!project) return;
  const e = selEl();
  const sel = selection();
  if (sel.length > 1) {
    const gb = groupBox(`${sel.length} layers selected`);
    // the face variant helper sits first: picking which layers stay on in AOD
    // is the usual reason to select several at once
    gb.appendChild(stackRow('Show in', ctlShowIn(sel), `Applies to all ${sel.length} selected layers`));
    gb.appendChild(propNote('Show in, Alpha and the styles below apply to every selected layer.'));
    host.appendChild(gb);
    const gid = commonGroup(sel);
    if (gid) host.appendChild(ctlRow('Group name', groupNameInput(gid), 'Rename this group (double-clicking its name in the layers panel works too)'));
    host.appendChild(propsGroupTools(sel));
  }
  if (!e) {
    if (sel.length <= 1) host.innerHTML = '<p class="muted">Select a layer.</p>';
    return;
  }
  propsHelpKind = e.kind;
  host.appendChild(propsHeader(e));
  // common
  const many = sel.length > 1;
  const targets = commonTargets(e);
  section(host, 'Layer');
  host.appendChild(ctlRow('Name', ctlText(e, 'name', layerLabel(e))));
  if (!many) host.appendChild(stackRow('Show in', ctlShowIn(targets)));
  host.appendChild(stackRow('Visible when', ctlWhen(targets)));
  if (!many && e.kind !== 'EDIT_SLOT' && e.show !== 'edit') {
    const choices = [{ value: '', label: 'Any choice (not tied to a slot)' }];
    for (const s of elements().filter((x) => x.kind === 'EDIT_SLOT')) for (const o of s.optionalTypes || []) choices.push({ value: `${s.editId}:${o.type}`, label: `${s.name || 'Slot'} is ${o.type}` });
    if (choices.length > 1 || e.editSlot != null) {
      const cur = e.editSlot != null ? `${e.editSlot}:${e.editType}` : '';
      if (cur && !choices.some((c) => c.value === cur)) choices.push({ value: cur, label: `${cur} (slot missing)` });
      host.appendChild(ctlRow('Complication', ctlSelect(cur, choices, (v) => {
        pushHistory();
        if (!v) { delete e.editSlot; delete e.editType; } else { const [sl, ...t] = v.split(':'); e.editSlot = Number.isNaN(+sl) ? sl : +sl; e.editType = t.join(':'); }
        refreshPanels(); render(); scheduleCode();
      }), '“Any choice” draws the layer whatever the wearer picked. Pick “Complication 1 is STEP” to draw it only while that slot shows Steps — e.g. a steps number. Draw this layer only while the chosen complication slot shows that type — the way a Maker face adds a steps number only when the wearer picks “Steps”'));
    }
  }
  host.appendChild(ctlRow('Alpha', ctlAlpha(targets),
    many ? `Applies to all ${sel.length} selected layers` : ''));
  if (!many) {
    host.appendChild(ctlRow('Code handle', ctlText(e, 'handle', 'e.g. beer'), 'Names this layer for your own code (Project ▸ Code): its widget is W.<handle>, and a variants layer’s picture list is F.<handle>. Letters, digits and _ only.'));
    host.appendChild(ctlRow('Preview only', ctlCheck(e, 'previewOnly', 'Drawn in the editor and the preview pictures, left out of the exported watchface — a still of what your code draws'), 'Drawn here, left out of the export'));
  }

  section(host, 'Position & size');
  if (CENTER_KINDS.has(e.kind)) {
    host.appendChild(pairRow('Center', [['X', ctlNum(e, 'centerX')], ['Y', ctlNum(e, 'centerY')]]));
    if (e.kind !== 'TIME_POINTER' && e.kind !== 'DATE_POINTER') host.appendChild(ctlRow('Radius', ctlNum(e, 'radius', { min: 0 })));
  } else if (e.kind === 'IMG_POINTER') {
    host.appendChild(pairRow('Center', [['X', ctlNum(e, 'centerX')], ['Y', ctlNum(e, 'centerY')]]));
    host.appendChild(pairRow('Pivot', [['X', ctlNum(e, 'x')], ['Y', ctlNum(e, 'y')]]));
  } else if (WH_KINDS.has(e.kind)) {
    host.appendChild(pairRow('Position', [['X', ctlNum(e, 'x')], ['Y', ctlNum(e, 'y')]]));
    host.appendChild(pairRow('Box', [['W', ctlNum(e, 'w', { min: 0 })], ['H', ctlNum(e, 'h', { min: 0 })]]));
  } else {
    host.appendChild(pairRow('Position', [['X', ctlNum(e, 'x')], ['Y', ctlNum(e, 'y')]]));
  }
  host.appendChild(ctlRow('Helpers', geoHelpers(e)));
  host.appendChild(propsKind(e));
  const del = ctlButton('Delete layer', '', () => deleteElements([e]));
  del.className = 'row-btn';
  host.appendChild(del);
}
function ctlRow(label, control, title) {
  const row = mkRow(label, title);
  row.appendChild(control);
  return row;
}
// full-width explanatory line inside the properties panel
function propNote(text) {
  const p = document.createElement('p');
  p.className = 'prop-note';
  p.textContent = text;
  return p;
}
// ---------------------------------------------------------------------------
// Glyph styling
//
// A digit / weekday / data layer draws PNG images, not text, so hmUI has no
// text_size or color parameter for it: both were baked when the glyphs were
// rasterised. Every such layer carries a spec (`e.glyph`) that the rows below
// edit, and changing anything re-renders the layer's *own* images in place —
// the reference designer's per-layer font box, wired to this project's glyph
// pipeline.
//
// Three cases are special, because the watchface format fixes their file names
// (so the file is shared between layers instead of owned by one):
//   * separators — colon.png, degree.png, dot.png, negative.png, percent.png,
//     slash.png, am/pm.png. A clock colon is a single IMG layer pointing at
//     colon.png; a temperature reading carries its degree (and minus) glyph as
//     the layer's `unit` / `negative` image, so the ° follows the digits;
//   * a blinking colon is a frame list: the `…_off` frames are rendered blank,
//     so the blink keeps working while the colon itself takes the new style;
//   * imported sets (weather icons, month names) are never re-rendered.
const DIGIT_SET_KINDS = new Set(['IMG_TIME', 'IMG_DATE', 'IMG_LEVEL', 'IMG_PROGRESS', 'TEXT_IMG']);
const GLYPH_ATTACHED = ['unit', 'dot', 'negative', 'am', 'pm'];
const IMPORTED_FONT = 'Imported Font';   // not a typeface: the pictures the face came with, recoloured and scaled
const IMPORTED_FILLS = [{ value: 'original', label: 'Original colours' }];
const GLYPH_FILLS = [
  { value: 'solid', label: 'Solid' },
  { value: 'gradient', label: 'Gradient (2 stops)' },
  { value: 'css', label: 'Gradient from CSS' },
  { value: 'outline', label: 'Outline' },
];
const DIGIT_FILE_RE = /^font_\d+_\d+\.png$/;
// a weekday / month set is owned by its layer (week_w1…, week2_w1… for a second
// layer in another language or style), so two layers never overwrite each other
const WEEK_FILE_RE = /^week\d*_w\d+\.png$/;
const MONTH_FILE_RE = /^month\d*_m\d+\.png$/;
const LABEL_FILE_RE = { week: /^(week\d*)_w\d+\.png$/, month: /^(month\d*)_m\d+\.png$/ };
const DIGIT_METRICS = ['0123456789'];
// weekday and month pictures reserve room for the tallest accent and the deepest tail any language needs, so the
// layer keeps one height when the language changes (SÂM, ŞTE … would otherwise make the box taller).
// The date numbers (day, month as digits) use the very same metrics: at the same font size every date picture then has one
// cell height and one baseline, so a weekday and a day placed at the same Y line up in any font (SAT 17 no longer sits a pixel
// or more apart). Time digits keep DIGIT_METRICS, so existing clocks do not move.
const DATE_METRICS = ['ÂÉÖÜ', 'ÇȘȚ', 'âéöÜ', 'çșțgjpqy', '0123456789'];
function labelMetrics(e) {
  return DATE_METRICS;
}
const WEEK_CHARS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'];
const SEPARATOR_CHARS = { colon: ':', dot: '.', percent: '%', negative: '-', degree: '°', slash: '/', am: 'A', pm: 'P' };
const SEPARATOR_FILE_RE = /^(colon|dot|percent|negative|degree|slash|am|pm)(_\w+)?\.png$/i;
const DEFAULT_GLYPH_CSS = 'linear-gradient(180deg, #ffd400, #ff2d55)';

// ------------------------------------------------------------ localization --
// Weekday and month names are asked of the browser instead of being written down
// here, so a watchface can be generated in any language: `project.language` is
// the project default and one layer may override it. The wording (Mon / Monday /
// M) and its casing are per layer as well — both end up baked into the images.
const LABEL_FORMS = [
  { value: 'short', label: 'Short (Mon)' },
  { value: 'long', label: 'Full (Monday)' },
  { value: 'narrow', label: 'Narrow (M)' },
];
const LABEL_CASES = [
  { value: 'upper', label: 'UPPERCASE' },
  { value: '', label: 'As generated' },
  { value: 'capitalize', label: 'Capitalize' },
  { value: 'lower', label: 'lowercase' },
];
// a familiar list for the picker — any BCP-47 tag can simply be typed in
const LANGUAGE_SUGGESTIONS = ['en-US', 'en-GB', 'ro-RO', 'de-DE', 'fr-FR', 'es-ES', 'it-IT', 'pt-BR', 'nl-NL', 'pl-PL', 'cs-CZ', 'sk-SK', 'hu-HU', 'sv-SE', 'da-DK', 'fi-FI', 'nb-NO', 'tr-TR', 'ru-RU', 'uk-UA', 'el-GR', 'ja-JP', 'ko-KR', 'zh-CN', 'zh-TW', 'th-TH', 'vi-VN', 'id-ID', 'hi-IN', 'ar-EG', 'he-IL'];
// a usable language tag: "enUS" / "zh_CN" are mended, anything that still is not a locale is dropped
function cleanLangTag(raw) {
  let t = String(raw || '').trim().replace(/_/g, '-');
  if (/^[a-z]{2,3}[A-Z]{2}$/.test(t)) t = `${t.slice(0, -2)}-${t.slice(-2)}`;
  try { return Intl.getCanonicalLocales(t)[0] || ''; } catch (err) { return ''; }
}
function projectLanguage() {
  return cleanLangTag(project && project.language) || 'en-US';
}
function languageOf(e) {
  return cleanLangTag(e && e.language) || projectLanguage();
}
function localeKnown(tag) {
  if (!tag) return false;
  try { return Intl.DateTimeFormat.supportedLocalesOf([tag]).length > 0; }
  catch (err) { return false; }
}
function applyLabelCase(text, mode) {
  if (mode === 'upper') return text.toLocaleUpperCase();
  if (mode === 'lower') return text.toLocaleLowerCase();
  if (mode === 'capitalize') return text.charAt(0).toLocaleUpperCase() + text.slice(1);
  return text;
}
// an unset case means UPPERCASE: that is what the designer has always drawn for
// weekday sets, so existing faces keep their look and the option can relax it
function labelCaseOf(e) {
  const c = e && e.labelCase;
  return c == null ? 'upper' : c;
}
// ---- translations: the project's other languages and the names the user typed ----
// project.i18n = { languages: ['ro-RO', …]   the languages besides the project language (Zepp codes)
//                  names:  { 'week.short': { 'ro-RO': ['', 'Mar', …] } }   only what was edited ('' = the built-in name)
//                  strings: { <layer id>: { 'ro-RO': 'text' } }            translated fixed texts
//                  meta:   { appName: { lang: '…' }, description: { lang: '…' } }   store info per language }
function i18nOf() {
  const i = project.i18n || (project.i18n = {});
  i.languages = Array.isArray(i.languages) ? i.languages : [];
  i.names = i.names || {}; i.strings = i.strings || {}; i.meta = i.meta || {};
  return i;
}
// 'en-GB' / 'ro-RO' / 'he-IL' → the Zepp language entry it belongs to (by code, by browser tag, then by the language part)
function zeppLanguage(tag) {
  const list = (META && META.languages) || [];
  const t = String(tag || '').trim().toLowerCase();
  if (!t) return null;
  return list.find((l) => l.code.toLowerCase() === t) || list.find((l) => l.intl.toLowerCase() === t)
    || list.find((l) => l.code.split('-')[0].toLowerCase() === t.split('-')[0]) || null;
}
function defaultLangCode() { const z = zeppLanguage(projectLanguage()); return z ? z.code : projectLanguage(); }
function extraLanguages() {
  const d = defaultLangCode();
  return ((project && project.i18n && project.i18n.languages) || []).filter((c, i, a) => c && c !== d && zeppLanguage(c) && a.indexOf(c) === i);
}
function intlTagOf(code) { const z = zeppLanguage(code); return z ? z.intl : (cleanLangTag(code) || 'en-US'); }
const I18N_COUNT = { week: 7, month: 12 };
// the typed names of one row (kind week / month, form short / long / narrow) for a language; '' = not edited
function editedNames(kind, form, code) {
  const row = project && project.i18n && project.i18n.names && project.i18n.names[`${kind}.${form || 'short'}`];
  const z = zeppLanguage(code);
  const arr = row && row[z ? z.code : code];
  return Array.isArray(arr) ? arr : [];
}
// 2024-01-01 is a Monday and the 15th sits mid-month: walking from those two
// gives the seven weekdays and the twelve months in the order the widget wants.
// short names come with a full stop in many languages (ro "lun.", fr "janv."): a label on a watch looks better without it
const noStop = (t) => String(t).replace(/\.$/, '');
function localeNames(kind, tag, form) {
  const it = intlTagOf(tag);
  const loc = localeKnown(it) ? it : (localeKnown(tag) ? tag : 'en-US');
  // names the user typed in the Translations table replace the built-in ones, cell by cell
  const typed = editedNames(kind, form, tag);
  if (typed.some((x) => x)) {
    const base = builtInNames(kind, loc, form);
    return base.map((d, i) => (typed[i] ? String(typed[i]) : d));
  }
  return builtInNames(kind, loc, form);
}
function builtInNames(kind, loc, form) {
  try {
    if (kind === 'week') {
      const fmt = new Intl.DateTimeFormat(loc, { weekday: form || 'short', timeZone: 'UTC' });
      const days = Array.from({ length: 7 }, (_, i) => fmt.format(new Date(Date.UTC(2024, 0, 1 + i, 12))));
      return (form || 'short') === 'short' ? days.map(noStop) : days;
    }
    const fmt = new Intl.DateTimeFormat(loc, { month: form || 'short', timeZone: 'UTC' });
    const months = Array.from({ length: 12 }, (_, i) => fmt.format(new Date(Date.UTC(2024, i, 15, 12))));
    return (form || 'short') === 'short' ? months.map(noStop) : months;
  } catch (err) { /* fall back below */ }
  return kind === 'week' ? WEEK_CHARS.slice() : [];
}
function weekNames(e) {
  return localeNames('week', languageOf(e), (e && e.labelForm) || 'short')
    .map((s) => applyLabelCase(s, labelCaseOf(e)));
}
function monthNames(e) {
  return localeNames('month', languageOf(e), (e && e.labelForm) || 'short')
    .map((s) => applyLabelCase(s, labelCaseOf(e)));
}

// colon.png → { : }, colon_off.png → a blank frame, degree.png → { ° }
function separatorGlyphFor(name) {
  const stem = String(name || '').replace(/\.png$/i, '');
  if (!stem) return null;
  const off = /(_off|_empty|_blank)$/i.test(stem);
  const base = stem.replace(/(_off|_empty|_blank|_\d+)$/i, '');
  const ch = SEPARATOR_CHARS[base];
  if (ch == null) return null;
  return { tag: stem.replace(/[^\w\-]+/g, '_'), char: off ? ' ' : ch, name: String(name) };
}
// a glyph layer is a digit/weekday/data layer, or an image layer whose file is
// one of the fixed separators (the clock colon, a blink frame list)
// a readable file name for an image generated from a symbol: 'A' → symbol_A.png,
// '°' → symbol_u00b0.png (never a spec separator name — those are shared files)
function symbolFileName(char) {
  const c = String(char == null ? '' : char).trim();
  if (!c) return 'symbol.png';
  if (/^[A-Za-z0-9]$/.test(c)) return `symbol_${c}.png`;
  return `symbol_${[...c].map((ch) => 'u' + ch.codePointAt(0).toString(16).padStart(4, '0')).join('_')}.png`;
}
// the symbol a layer's image is drawn from: an explicit one (any image layer can
// be generated from a character), or the separator its file name implies
function layerSymbol(e) {
  // an explicit choice wins, even an empty one (that is how Symbol is cleared
  // back to a regular image layer); otherwise a separator file name implies it
  if (e.symbol) return e.symbol.char ? e.symbol : null;
  const sep = e.kind === 'IMG' ? separatorGlyphFor(e.src) : null;
  return sep ? { char: sep.char, name: sep.name } : null;
}
function isGlyphLayer(e) {
  if (!e) return false;
  if (DIGIT_SET_KINDS.has(e.kind) || e.kind === 'IMG_WEEK') return true;
  if (e.kind === 'IMG') return !!layerSymbol(e);
  if (e.kind === 'IMG_ANIM') {
    const f = e.frames || [];
    return f.length > 0 && f.every((n) => !!separatorGlyphFor(n));
  }
  return false;
}
// what the panel edits, with the values the layer's images were drawn with
function glyphStyle(e) {
  const sepOnly = (e.kind === 'IMG' || e.kind === 'IMG_ANIM') && isGlyphLayer(e) && !(e.symbol && e.symbol.char);
  // a colon / blink layer with no style of its own draws like the clock digits
  // next to it, so restyling it keeps it in step with them
  const g = e.glyph || (sepOnly ? ((digitLayerFor(e) || {}).glyph) : null) || {};
  // an imported set carries no style of its own: offer the size its pictures are
  // drawn at, so the first re-render keeps their proportions
  const font = g.font || (importedGlyphSet(e) && !g.glyphs ? IMPORTED_FONT : glyphFont);
  const isImp = font === IMPORTED_FONT;
  const keep = (!g.size && !isImp && glyphSpecForLayer(e)) ? importedGlyphHeight(e) : 0;
  const size = +g.size || (isImp ? sourceHeightOf(e) : 0) || keep || (labelKind(e) ? 40 : +glyphOpts.size) || 48;
  return {
    font,
    size: Math.max(8, Math.round(size)),
    weight: g.weight == null ? +glyphOpts.weight : +g.weight,
    variations: g.variations == null ? glyphOpts.variations : g.variations,
    fill: g.fill || (isImp ? 'original' : 'solid'),
    color: g.color || '#ffffff',
    from: g.from || '#ffd400',
    to: g.to || '#ff2d55',
    angle: g.angle == null ? 180 : +g.angle,
    css: g.css || DEFAULT_GLYPH_CSS,
    outlineColor: g.outlineColor || '#ffffff',
    outlineWidth: Math.max(1, Math.round(+g.outlineWidth || 2)),
    bold: !!g.bold,
    italic: !!g.italic,
    borderColor: g.borderColor || '#000000',
    borderWidth: Math.max(0, Math.round(+g.borderWidth || 0)),
    shadowColor: g.shadowColor || '#000000',
    shadowX: Math.round(+g.shadowX || 0),
    shadowY: Math.round(+g.shadowY || 0),
    shadowBlur: Math.max(0, Math.round(+g.shadowBlur || 0)),
  };
}
// the glyph list this layer's images stand for, or null when the designer must
// not touch them (imported sets, month names, an unknown picture)
function glyphSpecForLayer(e) {
  const g = e.glyph || {};
  if (g.glyphs && g.glyphs.length) return g.glyphs.map((x) => ({ ...x }));
  const imgs = e.images || [];
  if (e.kind === 'IMG_WEEK') {
    const labels = weekNames(e);
    // a set the designer drew (week_w1.png …) and a whole imported one are both
    // the seven weekdays in order, so either can be restyled
    if (imgs.length >= 7) return imgs.slice(0, 7).map((n, i) => ({ tag: `w${i + 1}`, char: labels[i], name: n }));
    if (!imgs.length) return labels.map((l, i) => ({ tag: `w${i + 1}`, char: l }));
    return null;
  }
  if (e.kind === 'IMG' || e.kind === 'IMG_ANIM') {
    if (e.kind === 'IMG' && e.symbol && e.symbol.char) {
      return [{ tag: 'symbol', char: e.symbol.char, name: e.symbol.name || e.src || null }];
    }
    const files = e.kind === 'IMG_ANIM' ? (e.frames || []) : (e.src ? [e.src] : []);
    const seps = files.map(separatorGlyphFor);
    return seps.length && seps.every(Boolean) ? seps : null;
  }
  if (!DIGIT_SET_KINDS.has(e.kind)) return null;
  if (e.kind === 'IMG_DATE' && e.isCharacter) {
    const labels = monthNames(e);
    if (imgs.length >= 12) return imgs.slice(0, 12).map((n, i) => ({ tag: `m${i + 1}`, char: labels[i], name: n }));
    if (!imgs.length) return labels.map((l, i) => ({ tag: `m${i + 1}`, char: l }));
    return null;
  }
  if (imgs.length >= 10 && imgs.slice(0, 10).every((n) => DIGIT_FILE_RE.test(n))) {
    return imgs.slice(0, 10).map((n, i) => ({ tag: String(i), char: String(i), name: n }));
  }
  // The widget's own parameters say what its images are: a time/date/data part
  // is the digits 0-9 in that order (the docs require it), so a set that came
  // from another watchface can be restyled too. Level and progress sets are
  // pictures of a level, not characters, so they stay untouched.
  const digits = e.kind === 'IMG_TIME' || e.kind === 'TEXT_IMG' || (e.kind === 'IMG_DATE' && !e.isCharacter);
  if (digits && imgs.length >= 10) {
    return imgs.slice(0, 10).map((n, i) => ({ tag: String(i), char: String(i), name: n }));
  }
  if (!imgs.length) return '0123456789'.split('').map((c, i) => ({ tag: String(i), char: c }));
  return null;   // hand-picked images are left alone
}
// true when this layer still draws the pictures it came with, so Properties can
// say out loud that a style change will replace them
function importedGlyphSet(e) {
  const g = e.glyph || {};
  if (g.glyphs && g.glyphs.length) return false;
  if (e.kind === 'IMG' && layerSymbol(e)) return false;
  const files = glyphLayerFiles(e);
  if (!files.length) return false;
  return !files.some((n) => DIGIT_FILE_RE.test(n) || WEEK_FILE_RE.test(n) || MONTH_FILE_RE.test(n) || SEPARATOR_FILE_RE.test(n));
}
// the em size that would draw a glyph cell as tall as these pictures are — the
// cell is ascent + descent + padding (see genGlyphImages), so measuring a digit
// at a probe size is enough to invert it. Best effort: a font that is not
// loaded yet is measured in the fallback face, which is close enough to start.
function importedGlyphHeight(e) {
  const n = (e.images || [])[0] || (e.frames || [])[0];
  const meta = n ? imgMeta(n) : null;
  if (!meta || !meta.height) return 0;
  const g = e.glyph || {};
  const probe = 100;
  let cell = 0;
  try {
    const ctx = document.createElement('canvas').getContext('2d');
    setFontOn(ctx, g.font || glyphFont, probe,
      g.weight == null ? glyphOpts.weight : g.weight,
      g.variations == null ? glyphOpts.variations : g.variations);
    const m = ctx.measureText('0');
    const pad = Math.max(1, Math.round(probe / 28));
    cell = Math.ceil((m.actualBoundingBoxAscent || probe * 0.8) + Math.ceil(m.actualBoundingBoxDescent || 0)) + pad * 2;
  } catch (err) { cell = 0; }
  return Math.max(8, Math.round(meta.height * (cell > 0 ? probe / cell : 1)));
}
// separator images attached to a layer (the temperature ° / −, a decimal dot,
// AM/PM) — they are re-rendered with the layer, keeping their design names
function attachedSepGlyphs(e) {
  const out = [];
  for (const key of GLYPH_ATTACHED) {
    const g = separatorGlyphFor(e[key]);
    if (g) out.push(g);
  }
  return out;
}
function glyphLayerFiles(e) {
  const out = [];
  for (const n of (e.images || [])) out.push(n);
  for (const n of (e.frames || [])) out.push(n);
  if (e.src) out.push(e.src);
  for (const key of GLYPH_ATTACHED) if (e[key]) out.push(e[key]);
  return out.filter(Boolean);
}
// other layers that point at the same glyph files
function glyphUsersOf(names, ...except) {
  const set = new Set(names.filter(Boolean));
  return elements().filter((x) => !except.includes(x) && glyphLayerFiles(x).some((n) => set.has(n)));
}
function labelKind(e) {
  if (!e) return null;
  if (e.kind === 'IMG_WEEK') return 'week';
  if (e.kind === 'IMG_DATE' && e.isCharacter) return 'month';
  return null;
}
// week, week2, week3 … — the first whose files are not in the project yet
function nextLabelPrefix(kind) {
  const taken = new Set(project.images.map((i) => i.name));
  const first = kind === 'week' ? 'w1' : 'm1';
  for (let n = 1; ; n++) {
    const p = n === 1 ? kind : `${kind}${n}`;
    if (!taken.has(`${p}_${first}.png`)) return p;
  }
}
// the prefix of a label set this layer owns alone (null: none, or shared)
function ownLabelPrefix(e, kind) {
  const imgs = (e && e.images) || [];
  const m = imgs.length ? LABEL_FILE_RE[kind].exec(imgs[0]) : null;
  if (!m) return null;
  return glyphUsersOf(imgs, e).length ? null : m[1];
}
function freshPrefixFor(e) {
  const lk = labelKind(e);
  return lk ? nextLabelPrefix(lk) : nextDigitPrefix();
}
function glyphPrefixFor(e, spec) {
  const first = (spec[0] && spec[0].name) || (e.images || [])[0] || e.src || '';
  const m = /^(font_\d+)_\d+\.png$/.exec(first);
  if (m) return m[1];
  const lk = labelKind(e);
  if (lk) {
    const lm = LABEL_FILE_RE[lk].exec(first);
    return lm ? lm[1] : nextLabelPrefix(lk);
  }
  return nextDigitPrefix();
}
// names the design owns (colon.png, degree.png …): layers share them on
// purpose, so they are never forked into a private copy
function designFixedName(n) {
  return SEPARATOR_FILE_RE.test(n);
}
// The clock digits a separator belongs to: a digit layer in the same group,
// else the nearest one on the canvas.
function digitLayerFor(e) {
  if (!project || !e) return null;
  const digits = elements().filter((x) => x !== e && (x.kind === 'IMG_TIME' || x.kind === 'IMG_DATE' || x.kind === 'TEXT_IMG')
    && (x.images || []).length);
  if (!digits.length) return null;
  const mates = e.group ? digits.filter((x) => x.group === e.group) : [];
  const pool = mates.length ? mates : digits;
  const b = elBox(e);
  const dist = (x) => { const o = elBox(x); return Math.hypot(o.x + o.w / 2 - b.x - b.w / 2, o.y + o.h / 2 - b.y - b.h / 2); };
  return pool.slice().sort((a, c) => dist(a) - dist(c))[0];
}
// the style a digit set was drawn with — the layer that owns it, else the
// font library defaults those sets are generated from
function digitStyleOf(names) {
  const first = (names || []).find(Boolean);
  const owner = first ? elements().find((x) => x.glyph && (x.images || []).includes(first)) : null;
  return glyphStyle(owner || { kind: 'IMG_TIME', glyph: { font: glyphFont, size: +glyphOpts.size || 48, color: glyphOpts.color,
    weight: glyphOpts.weight, variations: glyphOpts.variations, fill: 'solid' } });
}
// what a layer stores as its glyph spec: the style, nothing derived
function glyphSpecFrom(st) {
  const { font, size, weight, variations, fill, color, from, to, angle, css, outlineColor, outlineWidth, bold, italic,
    borderColor, borderWidth, shadowColor, shadowX, shadowY, shadowBlur } = st;
  return { font, size, weight, variations, fill, color, from, to, angle, css, outlineColor, outlineWidth, bold, italic,
    borderColor, borderWidth, shadowColor, shadowX, shadowY, shadowBlur };
}

// ---------------------------------------------------------- Imported Font --
// A set that came from another watchface is a set of pictures, not a typeface.
// “Imported Font” keeps those pictures as the source (copies named …__src.png,
// hidden and never exported) and draws the layer from them: Size scales them,
// the fill paints over them — flat colour, a gradient or a CSS gradient — through
// their own alpha, so the shapes stay and only the colour and scale change.
function sourceHeightOf(e) {
  const g = e.glyph || {};
  const src = (g.sourceNames || []).find(Boolean);
  const n = src || (e.images || [])[0] || (e.frames || [])[0] || e.src;
  const m = n ? imgMeta(n) : null;
  return m && m.height ? m.height : 0;
}
// copy `name` to its hidden source name (once)
function keepSource(name) {
  if (!name) return null;
  const sName = name.replace(/\.png$/i, '__src.png');
  if (!imgMeta(sName)) {
    const m = imgMeta(name);
    if (!m) return null;
    project.images.push({ name: sName, width: m.width, height: m.height, url: m.url });
    const im = imgCache.get(name);
    if (im) imgCache.set(sName, im);
  }
  return sName;
}
function ensureSources(e, spec) {
  e.glyph = e.glyph || glyphSpecFrom(glyphStyle(e));
  const g = e.glyph;
  if (g.sourceNames && g.sourceNames.length === spec.length) return;
  g.sourceNames = spec.map((x) => keepSource(x.name));
  g.sourceAttached = {};
  for (const key of GLYPH_ATTACHED) if (e[key]) g.sourceAttached[key] = keepSource(e[key]);
}
// a picture scaled and painted over: the output keeps the source's alpha
function styleImage(srcName, scale, st) {
  const im = imgCache.get(srcName);
  if (!im) return null;
  const w = Math.max(1, Math.round((im.naturalWidth || im.width) * scale));
  const h = Math.max(1, Math.round((im.naturalHeight || im.height) * scale));
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  const c = cv.getContext('2d', { willReadFrequently: true });
  c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
  c.drawImage(im, 0, 0, w, h);
  const t = st.fill || 'original';
  if (t === 'original' || t === 'outline') return cv;
  const box = { x: 0, y: 0, w, h };
  const paintFill = (cx) => {
    if (t === 'gradient') cx.fillStyle = linearFill(cx, box, st.angle == null ? 90 : +st.angle, [[st.from || st.color, 0], [st.to || '#000000', 1]]);
    else if (t === 'css') cx.fillStyle = cssGradientFill(cx, { cssGradient: st.css, color: st.color }, box);
    else cx.fillStyle = st.color || '#ffffff';
    cx.fillRect(0, 0, w, h);
  };
  // Maker pictures are often opaque artwork on a black ground, not cut-outs: there the
  // brightness is the shape, so the fill is multiplied by it and the ground stays black
  const px = c.getImageData(0, 0, w, h);
  const d = px.data;
  let clear = 0, peak = 1;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 250) clear++;
    peak = Math.max(peak, d[i], d[i + 1], d[i + 2]);
  }
  if (clear < (w * h) * 0.02) {
    const f = document.createElement('canvas');
    f.width = w; f.height = h;
    const fc = f.getContext('2d', { willReadFrequently: true });
    paintFill(fc);
    const fd = fc.getImageData(0, 0, w, h).data;
    for (let i = 0; i < d.length; i += 4) {
      const m = Math.min(1, Math.max(d[i], d[i + 1], d[i + 2]) / peak);
      d[i] = Math.round(fd[i] * m); d[i + 1] = Math.round(fd[i + 1] * m); d[i + 2] = Math.round(fd[i + 2] * m);
    }
    c.putImageData(px, 0, 0);
    return cv;
  }
  c.globalCompositeOperation = 'source-in';
  paintFill(c);
  return cv;
}
async function regenerateImported(e, spec, st, targets) {
  const g = e.glyph;
  const srcs = g.sourceNames || [];
  const srcH = sourceHeightOf(e) || st.size;
  const scale = Math.max(0.05, st.size / srcH);
  // a set another layer draws too is copied first, as a font-drawn set is
  const cur = spec.map((x) => x.name).filter(Boolean);
  const shared = glyphUsersOf(cur, e).filter((x) => !targets.includes(x)).length > 0;
  const fork = shared && cur.length > 0 && !cur.every(designFixedName);
  const pre = fork ? freshPrefixFor(e) : null;
  const names = [];
  for (let i = 0; i < spec.length; i++) {
    const s = srcs[i];
    const want = (fork || !spec[i].name) ? `${pre || glyphPrefixFor(e, spec)}_${spec[i].tag}.png` : spec[i].name;
    const cv = s ? styleImage(s, scale, st) : null;
    if (!cv) { names.push(spec[i].name || want); continue; }
    const out = fork ? uniqImageName(want) : want;
    addProjectImage(out, cv, { replace: !fork });
    names.push(out);
  }
  if (e.kind === 'IMG') e.src = names[0];
  else if (e.kind === 'IMG_ANIM') e.frames = names;
  else e.images = names;
  for (const key of GLYPH_ATTACHED) {
    const s = g.sourceAttached && g.sourceAttached[key];
    if (!s || !e[key]) continue;
    const cv = styleImage(s, scale, st);
    if (cv) addProjectImage(e[key], cv, { replace: true });
  }
  await loadAllImages();
  return names;
}
// back to the pictures the layer came with
async function restoreImportedSet(e) {
  const g = e.glyph || {};
  if (!g.sourceNames) return false;
  const spec = glyphSpecForLayer(e) || [];
  spec.forEach((x, i) => {
    const s = g.sourceNames[i], m = s ? imgMeta(s) : null, cur = x.name ? imgMeta(x.name) : null;
    if (m && cur) { cur.url = m.url; cur.width = m.width; cur.height = m.height; }
  });
  for (const key of GLYPH_ATTACHED) {
    const s = g.sourceAttached && g.sourceAttached[key], m = s ? imgMeta(s) : null, cur = e[key] ? imgMeta(e[key]) : null;
    if (m && cur) { cur.url = m.url; cur.width = m.width; cur.height = m.height; }
  }
  delete e.glyph;
  await loadAllImages();
  return true;
}

// ------------------------------------------------- level / progress recolour --
// A level set (the ring that fills up, a row of dots) is pictures of a state, not characters: it can
// be painted over like an Imported Font set, never rasterised from a typeface.
function isTintLayer(e) {
  if (!e) return false;
  if (e.kind === 'IMG_LEVEL' || e.kind === 'IMG_PROGRESS') return (e.images || []).filter(Boolean).length >= 2;
  // a single picture — an icon: the image layers, status icons, tap icons (not one drawn from a symbol, nor a variants layer)
  if (e.kind === 'IMG' || e.kind === 'IMG_STATUS' || e.kind === 'IMG_CLICK') {
    return !!e.src && !!imgMeta(e.src) && !(e.kind === 'IMG' && (isGlyphLayer(e) || variantList(e)));
  }
  return false;
}
// a layer the palette's "Apply to all" repaints: levels, and icons — not a full-screen background
function isThemeTint(e) {
  if (!isTintLayer(e)) return false;
  if (e.kind === 'IMG_LEVEL' || e.kind === 'IMG_PROGRESS') return true;
  const m = imgMeta(e.src);
  return !!m && m.width <= 160 && m.height <= 160;
}
const tintNames = (e) => ((e.kind === 'IMG_LEVEL' || e.kind === 'IMG_PROGRESS') ? (e.images || []).filter(Boolean) : [e.src]);
function tintStyle(e) {
  const t = e.tint || {};
  return {
    fill: t.fill || 'original', color: t.color || '#ffffff', from: t.from || '#ffd400', to: t.to || '#ff2d55',
    angle: t.angle == null ? 180 : +t.angle, css: t.css || DEFAULT_GLYPH_CSS,
  };
}
async function regenerateTint(e, targets) {
  const names = tintNames(e);
  if (!names.length || !names[0]) return null;
  e.tint = e.tint || tintStyle(e);
  if (!e.tint.sourceNames || e.tint.sourceNames.length !== names.length) e.tint.sourceNames = names.map(keepSource);
  const st = tintStyle(e);
  const shared = glyphUsersOf(names, e).filter((x) => !targets.includes(x)).length > 0;
  const out = [];
  e.tint.sourceNames.forEach((s, i) => {
    const cv = s ? styleImage(s, 1, st) : null;
    if (!cv) { out.push(names[i]); return; }
    const to = shared ? uniqImageName(names[i].replace(/\.png$/i, '_c.png')) : names[i];
    addProjectImage(to, cv, { replace: !shared });
    out.push(to);
  });
  if (e.kind === 'IMG_LEVEL' || e.kind === 'IMG_PROGRESS') e.images = out; else e.src = out[0];
  await loadAllImages();
  return out;
}
async function restoreTint(e) {
  const t = e.tint;
  if (!t || !t.sourceNames) return false;
  tintNames(e).forEach((n, i) => {
    const s = t.sourceNames[i], m = s ? imgMeta(s) : null, cur = imgMeta(n);
    if (m && cur) { cur.url = m.url; cur.width = m.width; cur.height = m.height; }
  });
  delete e.tint;
  await loadAllImages();
  return true;
}
function tintRows(frag, add, e) {
  const T = selection().filter(isTintLayer);
  const st = tintStyle(e);
  section(frag, 'Colour');
  const apply = (key, value) => {
    for (const t of T) { const g = (t.tint = t.tint || tintStyle(t)); g[key] = value; }
    scheduleGlyphGen(T);
  };
  const color = (key) => {
    const inp = document.createElement('input');
    inp.type = 'color'; inp.value = st[key];
    inp.oninput = () => { pushHistory(); apply(key, inp.value); render(); scheduleCode(); };
    return inp;
  };
  add('Fill', ctlSelect(st.fill, IMPORTED_FILLS.concat(GLYPH_FILLS.filter((f) => f.value !== 'outline')), (v) => { pushHistory(); apply('fill', v); refreshPanels(); render(); scheduleCode(); }),
    'Paint the level pictures over: the lit part takes the colour, the dim part stays dim');
  if (st.fill === 'solid') add('Color', color('color'));
  if (st.fill === 'gradient') { add('From', color('from')); add('To', color('to')); }
  if (st.fill === 'solid' || st.fill === 'gradient') paletteRows(add, st, apply, T);
  const btns = mkEl('div', 'rowctl wrap');
  if (e.tint && e.tint.sourceNames) {
    btns.appendChild(ctlButton('Restore originals', 'Put the pictures the face came with back', async () => {
      pushHistory();
      for (const t of T) await restoreTint(t);
      refreshPanels(); render(); scheduleCode();
      status('Restored the pictures the face came with.');
    }));
  }
  btns.appendChild(ctlButton('Redraw now', 'Paint the pictures again now', () => { pushHistory(); rerenderGlyphLayers(T); }));
  add('Redraw', btns);
}
// ------------------------------------------------------------ palettes --
// Well-known palettes: pick one and its colours become the fill — a solid
// colour, or the two ends of a gradient.
const COLOR_PALETTES = [
  { name: 'Teenage Engineering', colors: ['#ff4a1c', '#ffc700', '#5ab0ff', '#3ddc84', '#ff7aa8', '#a6a6a6'] },
  { name: 'Dracula', colors: ['#bd93f9', '#ff79c6', '#50fa7b', '#8be9fd', '#f1fa8c', '#ffb86c'] },
  { name: 'Nord', colors: ['#88c0d0', '#81a1c1', '#5e81ac', '#a3be8c', '#ebcb8b', '#bf616a'] },
  { name: 'Solarized', colors: ['#b58900', '#cb4b16', '#dc322f', '#d33682', '#268bd2', '#2aa198', '#859900'] },
  { name: 'Gruvbox', colors: ['#fabd2f', '#fe8019', '#fb4934', '#b8bb26', '#83a598', '#d3869b'] },
  { name: 'Monokai', colors: ['#f92672', '#fd971f', '#e6db74', '#a6e22e', '#66d9ef', '#ae81ff'] },
  { name: 'Catppuccin Mocha', colors: ['#f5c2e7', '#cba6f7', '#f38ba8', '#fab387', '#a6e3a1', '#89b4fa'] },
  { name: 'Tokyo Night', colors: ['#7aa2f7', '#bb9af7', '#7dcfff', '#9ece6a', '#e0af68', '#f7768e'] },
  { name: 'One Dark', colors: ['#61afef', '#c678dd', '#e06c75', '#98c379', '#e5c07b', '#56b6c2'] },
  { name: 'Material', colors: ['#f44336', '#e91e63', '#9c27b0', '#3f51b5', '#2196f3', '#009688', '#ffc107'] },
  { name: 'Cyberpunk', colors: ['#fcee0a', '#00f0ff', '#ff003c', '#7a00ff', '#00ff9c'] },
  { name: 'Synthwave', colors: ['#ff2975', '#f222ff', '#8c1eff', '#00f0ff', '#ffd319'] },
  { name: 'Sunset', colors: ['#ff5e5b', '#ff9a3c', '#ffd166', '#ef476f', '#a06cd5'] },
  { name: 'Ocean', colors: ['#0096c7', '#00b4d8', '#48cae4', '#90e0ef', '#caf0f8'] },
  { name: 'Forest', colors: ['#52b788', '#74c69d', '#95d5b2', '#b7e4c7', '#d8f3dc'] },
  { name: 'Pastel', colors: ['#ffadad', '#ffd6a5', '#fdffb6', '#caffbf', '#9bf6ff', '#a0c4ff', '#bdb2ff'] },
  { name: 'Rainbow', colors: ['#e40303', '#ff8c00', '#ffed00', '#00b140', '#2f6bff', '#a020f0'] },
  { name: 'Game Boy', colors: ['#9bbc0f', '#8bac0f', '#c4cfa1', '#306230'] },
  { name: 'Monochrome', colors: ['#ffffff', '#d9d9d9', '#a6a6a6', '#737373', '#505050'] },
  { name: 'Neon', colors: ['#ff00ff', '#00ffff', '#39ff14', '#ff073a', '#fff200'] },
];
// Rasterise this layer's images again, in place, with its current style.
// A digit set shared with a layer we are *not* restyling is copied first (the
// reference does the same): the other layers keep the glyphs they were drawn
// with, this one gets a set of its own.
// ---- presets place layers on their INK, measured over every picture of a set, never on boxes or one sample --------------------
// A picture cell carries padding (side bearings, right-aligned names, the reserved accent room), so laying layers out on their boxes
// or on one sample value leaves the long names glued to the numbers (WED25) and colons off the digits' middle. The placed layer keeps
// a link (e.link) and is placed again whenever one of the layers is restyled; a horizontal move by hand ends the link, except that a
// clock colon is always kept centred vertically on its digits.
const inkRectCache = new Map();
function inkRect(name) {   // painted columns and rows of one picture: { l, r, t, b } (inclusive), null when blank / not loaded
  const im = imgFor(name);
  if (!im || !im.width) return null;
  const k = `${name}:${im.width}x${im.height}:${im.src && im.src.length}`;
  if (inkRectCache.has(k)) return inkRectCache.get(k);
  const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height;
  const c = cv.getContext('2d'); c.drawImage(im, 0, 0);
  let l = 1e9, r = -1, t = 1e9, b = -1;
  try {
    const d = c.getImageData(0, 0, im.width, im.height).data;
    for (let y = 0; y < im.height; y++) for (let x = 0; x < im.width; x++) if (d[(y * im.width + x) * 4 + 3] > 40) { if (x < l) l = x; if (x > r) r = x; if (y < t) t = y; if (y > b) b = y; }
  } catch (err) { return null; }
  const out = r >= 0 ? { l, r, t, b } : null;
  inkRectCache.set(k, out);
  return out;
}
// the ink a layer can ever show, relative to its x / y: every weekday name, every digit; a digit layer adds its cells before the last
function layerPics(e) {
  if (e.kind === 'IMG_WEEK' || (e.kind === 'IMG_DATE' && e.isCharacter)) return labelPics(e).filter(Boolean);
  if (e.kind === 'IMG' || e.kind === 'IMG_CLICK' || e.kind === 'IMG_STATUS') return [pictureOf(e)].filter(Boolean);
  if (e.kind === 'IMG_ANIM') return (e.frames || []).filter(Boolean).slice(0, 1);
  return (e.images || []).filter(Boolean);
}
function layerInk(e) {
  const rs = layerPics(e).map(inkRect).filter(Boolean);
  if (!rs.length) return null;
  const u = { l: Math.min(...rs.map((q) => q.l)), r: Math.max(...rs.map((q) => q.r)), t: Math.min(...rs.map((q) => q.t)), b: Math.max(...rs.map((q) => q.b)) };
  // a digit layer: the left digit starts at x, the last one sits n-1 cells further (the time always shows its zero, a day may not)
  if (e.kind === 'IMG_TIME' || (e.kind === 'IMG_DATE' && !e.isCharacter)) {
    const cell = imgMeta(layerPics(e)[0]); const n = e.kind === 'IMG_TIME' ? 2 : 2;
    if (cell) u.r += (n - 1) * (cell.width + (+e.space || 0));
  }
  return u;
}
const sameGlyph = (a, b) => { const x = a.glyph || {}, y = b.glyph || {}; return !!x.font && x.font === y.font && +x.size === +y.size && (+x.weight || 400) === (+y.weight || 400); };
function rowGap(a) { return Math.max(6, Math.round((+((a.glyph || {}).size) || 40) * 0.25)); }
// e beside anchor on one line: 'after' = right of it, 'before' = left of it; the visible gap is the smallest the row will ever show
function placeBeside(e, a, side, gap = rowGap(a)) {
  const ia = layerInk(a), ie = layerInk(e);
  if (!ia || !ie) return false;
  if (e.kind === 'IMG_DATE') e.alignH = 'LEFT';                       // the run starts at x, so a one-digit day keeps the gap
  e.x = Math.round(side === 'after' ? (+a.x || 0) + ia.r + 1 + gap - ie.l : (+a.x || 0) + ia.l - 1 - gap - ie.r);
  // the same font and size share one cell and baseline (DATE_METRICS): the same Y is the exact line; otherwise the ink bottoms meet
  e.y = Math.round(sameGlyph(e, a) ? +a.y || 0 : (+a.y || 0) + ia.b - ie.b);
  e.link = { kind: 'beside', id: a.id, side, gap, x: e.x, y: e.y };
  return true;
}
// a colon (or an icon) centred between two layers: vertically on their ink middle, horizontally halfway between their facing ink edges
// With `relayout` (a clock restyled) the row is laid out again around its centre: colon `gap` after a, b `gap` after the colon, so
// bigger digits never run over the colon.
function placeBetween(e, a, b, { horiz = true, relayout = false, gap = null } = {}) {
  const ia = layerInk(a), ib = layerInk(b), ie = layerInk(e);
  if (!ia || !ib || !ie) return false;
  if (horiz && relayout && gap != null) {
    const mid = ((+a.x || 0) + ia.l + (+b.x || 0) + ib.r) / 2;                 // keep the row's centre where it was
    const w = (ia.r - ia.l + 1) + gap + (ie.r - ie.l + 1) + gap + (ib.r - ib.l + 1);
    // the middle of a chain (the minute of h:m:s) was placed by the colon before it: it stays, the row grows to the right
    const chained = elements().some((o) => o !== e && o.link && o.link.kind === 'between' && o.link.b === a.id);
    if (!chained) a.x = Math.round(mid - w / 2) - ia.l;
    e.x = Math.round(a.x + ia.r + 1 + gap - ie.l);
    b.x = Math.round(e.x + ie.r + 1 + gap - ib.l);
  }
  const top = Math.min((+a.y || 0) + ia.t, (+b.y || 0) + ib.t), bot = Math.max((+a.y || 0) + ia.b, (+b.y || 0) + ib.b);
  e.y = Math.round((top + bot) / 2 - (ie.t + ie.b) / 2);
  if (horiz && !relayout) e.x = Math.round(((+a.x || 0) + ia.r + (+b.x || 0) + ib.l) / 2 - (ie.l + ie.r) / 2);
  const g = gap != null ? gap : Math.round(((+b.x || 0) + ib.l - ((+a.x || 0) + ia.r) - (ie.r - ie.l + 1)) / 2) - 1;
  e.link = { kind: 'between', a: a.id, b: b.id, gap: g, x: e.x, y: e.y };
  return true;
}
// an icon left of its reading, on the reading's ink middle
function placeIcon(ic, e, gap) {
  const ie = layerInk(e), ii = layerInk(ic);
  if (!ie || !ii) return false;
  ic.x = Math.round((+e.x || 0) + ie.l - 1 - gap - ii.r);
  ic.y = Math.round((+e.y || 0) + (ie.t + ie.b) / 2 - (ii.t + ii.b) / 2);
  ic.link = { kind: 'icon', id: e.id, gap, x: ic.x, y: ic.y };
  return true;
}
// after a restyle: place the linked layers again, in chain order (weekday → day → month), so a row follows its first member
function replaceLinked(list) {
  const ids = new Set(list.map((t) => t.id));
  const done = new Set();
  let n = 0;
  for (let pass = 0; pass < 3; pass++) {
    for (const d of elements().slice().sort((p, q) => (+p.x || 0) - (+q.x || 0))) {   // left to right: a row follows its first member
      const L = d.link;
      if (!L) continue;
      const refs = L.kind === 'between' ? [L.a, L.b] : [L.id];
      const others = refs.map(elementById);
      if (others.some((o) => !o)) { delete d.link; continue; }
      const touched = ids.has(d.id) || refs.some((r) => ids.has(r));
      if (!touched || done.has(d.id)) continue;
      done.add(d.id);
      const movedX = +d.x !== L.x, movedY = +d.y !== L.y;
      if (L.kind === 'between') {   // the colon stays centred vertically on its digits always; across (and the row), unless moved by hand
        const hand = movedX && L.x != null;
        if (placeBetween(d, others[0], others[1], { horiz: !hand, relayout: !hand && L.gap != null, gap: L.gap })) {
          if (hand) d.link.x = null;
          ids.add(d.id); ids.add(L.b); n++;
        }
        continue;
      }
      if (movedX || movedY) { delete d.link; continue; }                  // moved by hand: the user's place wins
      const ok = L.kind === 'beside' ? placeBeside(d, others[0], L.side, L.gap) : placeIcon(d, others[0], L.gap);
      if (ok) { ids.add(d.id); n++; }
    }
  }
  return n;
}
// the clock's colons: each one between the digit layers either side of it (hour : minute, minute : second)
function centreClockColons(els) {
  const parts = els.filter((x) => x.kind === 'IMG_TIME').sort((p, q) => (+p.x || 0) - (+q.x || 0));
  for (const c of els.filter((x) => x.kind !== 'IMG_TIME')) {
    const a = parts.filter((p) => (+p.x || 0) < (+c.x || 0)).pop(), b = parts.find((p) => (+p.x || 0) > (+c.x || 0));
    if (a && b) placeBetween(c, a, b);
  }
}
async function regenerateGlyphs(e, { targets = [e] } = {}) {
  if (isTintLayer(e)) return regenerateTint(e, targets);
  const spec = glyphSpecForLayer(e);
  if (!spec || !spec.length) return null;
  const st = glyphStyle(e);
  // keep the pictures the layer came with before anything draws over them
  if (spec.some((g) => g.name) && (importedGlyphSet(e) || st.font === IMPORTED_FONT)) ensureSources(e, spec);
  if (st.font === IMPORTED_FONT) return regenerateImported(e, spec, st, targets);
  // An image drawn from a symbol gets a file of its own the first time
  // (symbol_<char>.png) — it never overwrites the picture (or the shared
  // separator file) the layer was pointing at. Later edits re-render that file
  // in place, and the symbol is remembered on the layer.
  const sym = e.kind === 'IMG' ? layerSymbol(e) : null;
  if (sym && !(e.symbol && e.symbol.name)) {
    const name = uniqImageName(symbolFileName(sym.char));
    e.symbol = { char: sym.char, name };
    spec[0].name = name;
  }
  const cur = spec.map((g) => g.name).filter(Boolean);
  let pre = glyphPrefixFor(e, spec);
  // A set another layer draws too is copied first, so that layer keeps the
  // glyphs it was designed with: that covers a generated digit set and a set the
  // project imported, but never separators or weekday/month names, which carry
  // design-fixed names (colon.png, week_w1.png) that layers share on purpose.
  const shared = glyphUsersOf(cur, e).filter((x) => !targets.includes(x)).length > 0;
  const fork = shared && cur.length > 0 && !cur.every(designFixedName);
  if (fork) pre = freshPrefixFor(e);
  // digits and separators share one cell height and baseline (DIGIT_METRICS), so
  // a colon generated beside a digit set lines up with it at the same Y
  const digitLike = DIGIT_SET_KINDS.has(e.kind) || (!e.symbol || !e.symbol.char) && spec.every((g) => separatorGlyphFor(g.name));
  const names = await genGlyphImages(
    spec.map((g) => ({ tag: g.tag, char: g.char, name: (fork || !g.name) ? `${pre}_${g.tag}.png` : g.name })),
    { prefix: pre, mono: spec.length > 1, replace: true, size: st.size,
      family: st.font, weight: st.weight, variations: st.variations, style: st,
      metricsRef: labelKind(e) || e.kind === 'IMG_DATE' ? DATE_METRICS : digitLike ? DIGIT_METRICS : null,
      align: e.labelAlign || 'center' },
  );
  if (e.kind === 'IMG') e.src = names[0];
  else if (e.kind === 'IMG_ANIM') e.frames = names;
  else e.images = names;
  // names in the project's other languages follow the style the layer was just given
  if (labelKind(e) && (e.sets || extraLanguages().length)) await regenLanguageSets(e);
  // the extra room a border / shadow needs is invisible: pull the layer back so the ink stays where it
  // was, and tighten the digit spacing by the same amount (each picture grew on both sides)
  {
    const extra = glyphAidExtra(st), had = +e.aidPad || 0, d = extra - had;
    if (d) {
      e.x = (+e.x || 0) - d; e.y = (+e.y || 0) - d;
      if (DIGIT_SET_KINDS.has(e.kind)) { const k = spaceKey(e); e[k] = (+e[k] || 0) - 2 * d; }
      e.aidPad = extra;
    }
  }
  for (const key of GLYPH_ATTACHED) {
    const g = separatorGlyphFor(e[key]);
    if (!g) continue;
    // the same size and the digits' cell height and baseline: a font draws its
    // ° high and its − at the digits' mid-height, so they land where the
    // typeface designer put them next to these digits
    const [n] = await genGlyphImages([{ tag: g.tag, char: g.char, name: g.name }],
      { prefix: g.tag, mono: false, replace: true, size: st.size, metricsRef: e.kind === 'IMG_DATE' ? DATE_METRICS : DIGIT_METRICS,
        family: st.font, weight: st.weight, variations: st.variations, style: st });
    e[key] = n;
  }
  return names;
}
// Editing a control re-renders 10-40 PNGs per layer, so it is batched: the
// canvas updates at once, the images follow a moment after the last change.
let glyphGenTimer = null;
let glyphGenQueue = [];
function scheduleGlyphGen(targets) {
  for (const t of targets) if (!glyphGenQueue.includes(t.id)) glyphGenQueue.push(t.id);
  clearTimeout(glyphGenTimer);
  glyphGenTimer = setTimeout(glyphGenNow, 400);
}
async function glyphGenNow() {
  const ids = glyphGenQueue;
  glyphGenQueue = [];
  const list = ids.map(elementById).filter(Boolean);
  if (list.length && project) await rerenderGlyphLayers(list, { quiet: true });
}
async function rerenderGlyphLayers(targets, { quiet } = {}) {
  const list = targets.filter(Boolean);
  let done = 0;
  for (const el of list) {
    try { if (await regenerateGlyphs(el, { targets: list })) done++; }
    catch (err) { status('Could not re-render the glyphs: ' + (err.message || err), true); }
  }
  if (!done) {
    if (!quiet) status('Nothing to re-render on these layers — they use imported images.', true);
    return 0;
  }
  await loadAllImages();
  replaceLinked(list);
  withFocusKept(() => refreshPanels());
  render(); scheduleCode();
  status(`Re-rendered ${done} image layer${done === 1 ? '' : 's'} at the new size / colour.`);
  return done;
}
function glyphFamilyOptions() {
  const out = [];
  const seen = new Set();
  const push = (fam, label) => { if (!fam || seen.has(fam)) return; seen.add(fam); out.push({ value: fam, label }); };
  for (const f of customFonts) push(f.family, `${f.family} · imported`);
  for (const f of BUNDLED_FONTS) push(f.family, `${f.family} · bundled`);
  const cur = glyphStyle(selEl() || {}).font;
  push(cur, cur);
  return out;
}
// The character an image is drawn from. Works for any image layer: type a symbol
// and the PNG is rasterised from the font and set as this layer's image (a
// separator layer keeps its design name, a fresh one gets symbol_*.png).
function symbolInput(e) {
  const inp = document.createElement('input');
  inp.type = 'text';
  inp.maxLength = 4;
  inp.placeholder = '° ♥ A';
  inp.dataset.keepFocus = 'symbol';
  const sym = layerSymbol(e);
  inp.value = sym ? sym.char : '';
  const had = !!layerSymbol(e);
  inp.oninput = () => {
    pushHistory();
    const char = inp.value.trim();
    // a fresh symbol gets a file of its own when it is generated; an existing
    // generated file is re-rendered in place. Clearing it makes this a regular
    // image layer again (the picture it already has stays).
    e.symbol = char ? { char, name: (e.symbol && e.symbol.name) || null } : { char: '' };
    // the font rows appear/disappear with the symbol, so rebuild when that changes
    if (!!char === had) render(); else refreshPanels();
    scheduleGlyphGen([e]);
    scheduleCode();
  };
  return inp;
}
// Regenerating glyphs rebuilds the Properties panel; put the caret back where it
// was so typing a symbol or a size does not lose focus mid-edit.
function withFocusKept(fn) {
  const act = document.activeElement;
  const key = act && act.dataset ? act.dataset.keepFocus : null;
  const pos = key && act.selectionStart != null ? act.selectionStart : null;
  fn();
  if (!key) return;
  const next = document.querySelector(`[data-keep-focus="${key}"]`);
  if (next && next.focus) {
    next.focus();
    if (pos != null && next.setSelectionRange) next.setSelectionRange(pos, pos);
  }
}
// ------------------------------------------------- names & language rows ----
// Weekday / month names are baked into images, so the layer picks the wording,
// the casing and — if it differs from the project — the language.
function labelRows(add, e, kind) {
  add('Names', ctlSelect(e.labelForm || 'short', LABEL_FORMS, (v) => { e.labelForm = v; relabelGlyphs(e); }),
    kind === 'week'
      ? 'Mon, Monday or M — written in the language below and rasterised as images'
      : 'Jan, January or J — written in the language below and rasterised as images');
  add('Case', ctlSelect(labelCaseOf(e), LABEL_CASES, (v) => { e.labelCase = v; relabelGlyphs(e); }),
    'UPPERCASE (the default), the language’s own casing, Capitalize or lowercase');
  add('Label align', ctlSelect(e.labelAlign || 'center', [
    { value: 'left', label: 'Left' }, { value: 'center', label: 'Center' }, { value: 'right', label: 'Right' },
  ], (v) => { e.labelAlign = v; relabelGlyphs(e); }),
  'Every name is drawn in one cell as wide as the longest; this places each name inside it, so the label never jumps between days');
}
// names are baked into images: a set the designer drew is redrawn right away, an
// imported one waits for “Re-render” so nobody loses their artwork by accident
function relabelGlyphs(e) {
  if (!glyphSpecForLayer(e)) { status('Names apply to a generated weekday or month set.', true); return; }
  const first = (e.images || [])[0] || '';
  if (WEEK_FILE_RE.test(first) || MONTH_FILE_RE.test(first)) scheduleGlyphGen([e]);
  else status('The images take the new names on the next “Re-render” — until then the layer keeps its own pictures.');
}
function rememberGlyphStyle(e, size) {
  e.glyph = {
    ...(e.glyph || {}),
    font: glyphFont, size, color: glyphOpts.color,
    weight: glyphOpts.weight, variations: glyphOpts.variations, fill: (e.glyph && e.glyph.fill) || 'solid',
  };
}
// Month names are their own 12-image set (the widget has no "month name" array to
// fill with digits), so switching the mode on draws one straight away.
function characterCheck(e) {
  const inp = document.createElement('input');
  inp.type = 'checkbox';
  inp.checked = !!e.isCharacter;
  inp.title = 'Month name instead of digits';
  inp.onchange = async () => {
    pushHistory();
    e.isCharacter = !!inp.checked;
    if (e.isCharacter) {
      e.part = 'month';
      if (!(e.images || []).length) {
        try { rememberGlyphStyle(e, 40); e.images = await genLabelSet(e, 'month'); }
        catch (err) { status('Could not generate the month names: ' + (err.message || err), true); }
      }
    }
    refreshPanels(); render(); scheduleCode();
  };
  return inp;
}
// Properties rows for one glyph layer; every control writes to *all* selected
// glyph layers, so selecting a group restyles the whole clock in one go.
// Text layers can sit on a box (opacity, text width or full width, padding) so they stay readable.
function boxRows(frag, add, e) {
  if (!hasBox({ ...e, boxOn: true })) return;
  const T = targetsWhere(e, (x) => isGlyphLayer(x) || x.kind === 'TEXT');
  const cb = ctlCheck(T, 'boxOn', 'A filled box behind the text so it stays readable');
  const was = cb.onchange;
  cb.onchange = () => { was(); refreshPanels(); };
  add('Box behind', cb);
  if (!e.boxOn) return;
  add('Box color', ctlColor(T, 'boxColor'));
  add('Box opacity', ctlNum(T, 'boxOpacity', { min: 0, max: 100 }), '0–100 %');
  add('Box width', ctlSelect(e.boxWidth || 'text', [{ value: 'text', label: 'Text width' }, { value: 'full', label: 'Full width' }], (v) => setOn(T, 'boxWidth', v)), 'Text width = this layer’s box; Full width = the whole screen');
  add('Box padding', ctlNum(T, 'boxPad', { min: 0, max: 80 }), 'px added on every side');
  add('Box radius', ctlNum(T, 'boxRadius', { min: 0, max: 80 }));
}
function glyphStyleRows(frag, add, e) {
  if (isTintLayer(e)) { tintRows(frag, add, e); if (e.kind !== 'IMG') return; }
  const spec = glyphSpecForLayer(e);
  const files = glyphLayerFiles(e);
  // any image layer can be *generated* from a symbol (a character drawn with a
  // font); kinds that only draw imported sets cannot
  const canSymbol = e.kind === 'IMG';
  const sym = canSymbol ? layerSymbol(e) : null;
  const sepOnly = (e.kind === 'IMG' || e.kind === 'IMG_ANIM') && !!spec && !(e.symbol && e.symbol.char);
  // the widget's own parameters say what the images are, so a set that came from
  // another watchface is editable — but the style rows will redraw it
  const imported = !!spec && importedGlyphSet(e);
  if (!spec && !canSymbol) {
    if (files.length) {
      frag.appendChild(propNote(`These ${files.length} images were imported or picked by hand, so the designer leaves them alone — size and colour are in the pictures themselves.`));
    }
    return;
  }
  section(frag, spec ? 'Glyph style' : 'Draw from a symbol');
  const T = targetsWhere(e, isGlyphLayer);
  const st = glyphStyle(e);
  const apply = (key, value) => {
    for (const t of T) { const g = (t.glyph = t.glyph || glyphSpecFrom(glyphStyle(t))); g[key] = value; }
    scheduleGlyphGen(T);
  };
  const num = (key, { min = null, max = null } = {}) => {
    const inp = document.createElement('input');
    inp.type = 'number';
    if (min != null) inp.min = min;
    if (max != null) inp.max = max;
    inp.value = st[key];
    inp.oninput = () => {
      pushHistory();
      let v = +inp.value || 0;
      if (min != null) v = Math.max(min, v);
      if (max != null) v = Math.min(max, v);
      apply(key, v);
      render(); scheduleCode();
    };
    return inp;
  };
  const color = (key) => {
    const inp = document.createElement('input');
    inp.type = 'color';
    inp.value = st[key];
    inp.oninput = () => { pushHistory(); apply(key, inp.value); render(); scheduleCode(); };
    return inp;
  };
  const text = (key, placeholder) => {
    const inp = document.createElement('input');
    inp.type = 'text';
    inp.value = st[key] || '';
    if (placeholder) inp.placeholder = placeholder;
    inp.oninput = () => { pushHistory(); apply(key, inp.value); render(); scheduleCode(); };
    return inp;
  };
  const check = (key, title) => {
    const inp = document.createElement('input');
    inp.type = 'checkbox';
    inp.checked = !!st[key];
    if (title) inp.title = title;
    inp.onchange = () => { pushHistory(); apply(key, inp.checked); render(); scheduleCode(); };
    return inp;
  };
  if (canSymbol) {
    add('Symbol', symbolInput(e), 'The character this image is drawn from — a letter, a separator like ° or :, an emoji. Fill it in and the image is rasterised from the font below, into a file of its own');
  }
  if (spec) {
    // the characters this layer draws decide which fonts can draw it natively
    const need = spec.map((g) => g.char).join('');
    const offerImported = files.length > 0 || st.font === IMPORTED_FONT;
    const isImp = st.font === IMPORTED_FONT;
    const fontOpts = (offerImported ? [{ value: IMPORTED_FONT, label: 'Imported Font · the pictures this face came with' }] : []).concat(glyphFamilyOptions()).map((o) => {
      if (o.value === IMPORTED_FONT) return o;
      const cov = coverageReport(o.value, need);
      const tag = cov.system.length ? ` · lacks ${cov.system.join('')}`
        : (cov.composed.length || cov.alternate.length) ? ` · composes ${[...cov.composed, ...cov.alternate].join('')}`
          : cov.plain.length ? ` · plain ${cov.plain.map((c) => `${c}→${plainLetterOf(c)}`).join(' ')}` : '';
      return { value: o.value, label: o.label + tag };
    });
    add('Font', ctlSelect(st.font, fontOpts, (v) => {
      if (v !== IMPORTED_FONT && st.fill === 'original') apply('fill', 'solid');
      // keep the face's own pictures before a typeface draws over them
      if (v !== IMPORTED_FONT && (imported || st.font === IMPORTED_FONT)) for (const t of T) { const sp = glyphSpecForLayer(t); if (sp && sp.some((x) => x.name)) ensureSources(t, sp); }
      if (v === IMPORTED_FONT) for (const t of T) { const g = (t.glyph = t.glyph || glyphSpecFrom(glyphStyle(t))); if (!g.size || g.font !== IMPORTED_FONT) g.size = 0; if (g.fill === 'solid' && !g.sourceNames) g.fill = 'original'; }
      apply('font', v);
      if (v === IMPORTED_FONT) { refreshPanels(); return; }
      ensureFont(v, st.weight).then(() => render());
    }), isImp ? 'The pictures the face came with: Size scales them, the fill paints over them' : 'Typeface these images are rasterised from');
    const cov = isImp ? { native: true } : coverageSummary(st.font, need);
    if (!cov.native) {
      const n = propNote(`${st.font}: ${cov.text}.${cov.system.length ? ' Pick a font marked without “lacks” to keep one typeface.' : ''}${cov.plain.length ? ' The plain letters come from the fallback table: change them in the Language row → Letters tab.' : ''}`);
      n.classList.add(cov.system.length ? 'warn' : 'info');
      frag.appendChild(n);
    }
    add('Size', num('size', { min: 8 }), isImp ? 'Height the pictures are scaled to, in px (they came at ' + (sourceHeightOf(e) || '?') + ' px)' : 'Height the glyphs are rasterised at, in px');
    add('Fill', ctlSelect(st.fill, isImp ? IMPORTED_FILLS.concat(GLYPH_FILLS.filter((f) => f.value !== 'outline')) : GLYPH_FILLS, (v) => { apply('fill', v); refreshPanels(); }));
    if (st.fill === 'solid') add('Color', color('color'));
    if (st.fill === 'solid' || st.fill === 'gradient') paletteRows(add, st, apply, T);
    if (st.fill === 'outline') {
      // the outline is a hollow ring: the fill colour is not used
      add('Outline', color('outlineColor'), 'Colour of the outline ring');
      add('Outline width', num('outlineWidth', { min: 1, max: 24 }));
    }
    if (st.fill === 'gradient') {
      add('From', color('from'));
      add('To', color('to'));
      add('Angle°', num('angle'), '0 = up, 90 = right (CSS degrees)');
    }
    if (st.fill === 'css') {
      add('Gradient', text('css', 'linear-gradient(180deg, #ffd400, #ff2d55)'));
      frag.appendChild(propNote(parseCssGradient(st.css)
        ? 'linear / radial / conic, e.g. linear-gradient(180deg, #ffd400 0%, #ff2d55 100%)'
        : 'not parsed — the glyphs fall back to the flat colour'));
    }
    if (!isImp) {
      add('Bold', check('bold', 'Thickens every glyph — works with single-weight fonts too'));
      add('Italic', check('italic', 'Slants every glyph 12°'));
    }
    if (st.fill !== 'outline') {
      add('Border', color('borderColor'), 'Colour of the border drawn around every glyph (0 width = none)');
      add('Border width', num('borderWidth', { min: 0, max: 24 }), 'px; 0 = no border');
      add('Shadow', color('shadowColor'), 'Colour of the drop shadow (all three of X, Y and blur at 0 = no shadow)');
      add('Shadow X', num('shadowX', { min: -40, max: 40 }));
      add('Shadow Y', num('shadowY', { min: -40, max: 40 }));
      add('Shadow blur', num('shadowBlur', { min: 0, max: 40 }));
    }
    const btns = mkEl('div', 'rowctl wrap');
    if (isImp && (e.glyph || {}).sourceNames) {
      btns.appendChild(ctlButton('Restore originals', 'Put the pictures the face came with back, at their own size and colour', async () => {
        pushHistory();
        for (const t of T) await restoreImportedSet(t);
        refreshPanels(); render(); scheduleCode();
        status('Restored the pictures the face came with.');
      }));
    }
    btns.appendChild(ctlButton(files.length ? 'Redraw now' : (spec.length > 1 ? 'Generate images' : 'Generate image'),
      files.length ? 'Rasterise these images again now' : 'Rasterise from this style now', () => {
        pushHistory();
        rerenderGlyphLayers(T);
      }));
    const digitsSrc = sepOnly ? digitLayerFor(e) : null;
    if (digitsSrc) {
      btns.appendChild(ctlButton('Match digits', `Take the font, size and fill of “${digitsSrc.name}”`, () => {
        pushHistory();
        e.glyph = glyphSpecFrom(glyphStyle(digitsSrc));
        refreshPanels();
        rerenderGlyphLayers([e], { quiet: true });
      }));
    }
    add('Redraw', btns);
  }
  // one line on what the images are and what a change does to them
  const notes = [];
  if (imported) notes.push(`Restyling redraws the ${files.length} pictures this layer came with.`);
  else if (canSymbol && sym) notes.push(`Draws “${sym.char}” into ${sym.name || 'a file of its own'}.`);
  else if (canSymbol) notes.push('A regular image layer — type a character in Symbol to draw it from a font instead.');
  const attached = attachedSepGlyphs(e);
  if (attached.length) notes.push(`${attached.map((a) => a.name).join(', ')} follow${attached.length === 1 ? 's' : ''} this style.`);
  if (e.kind === 'IMG_ANIM' && (e.frames || []).some((n) => /(_off|_empty|_blank)\.png$/i.test(n))) notes.push('The …_off blink frames stay blank.');
  const shared = glyphUsersOf((spec || []).map((g) => g.name).filter(Boolean), e);
  if (shared.length) notes.push(`Shared with ${shared.length} other layer${shared.length === 1 ? '' : 's'} — restyling gives this one its own copy.`);
  const nT = T.filter((t) => !!glyphSpecForLayer(t)).length;
  if (nT > 1) notes.push(`Styles are applied to all ${nT} selected image layers.`);
  if (notes.length) frag.appendChild(propNote(notes.join(' ')));
}
// A palette picker under a solid / gradient fill: choosing one fills the colours at once (solid: its
// first colour; gradient: first → second), a swatch sets one colour (a click: Color / From, shift+click: To).
function paletteRows(add, st, apply, T) {
  const wrap = mkEl('div', 'rowctl wrap palette-row');
  const sel = document.createElement('select');
  const none = document.createElement('option'); none.value = ''; none.textContent = 'Pick a palette…'; sel.appendChild(none);
  COLOR_PALETTES.forEach((p, i) => { const o = document.createElement('option'); o.value = String(i); o.textContent = p.name; sel.appendChild(o); });
  sel.value = paletteIdxByLayer.get(selectedId) ?? '';
  const strip = mkEl('div', 'palette-strip');
  const paint = (i) => {
    strip.innerHTML = '';
    const p = COLOR_PALETTES[i];
    if (!p) return;
    p.colors.forEach((col) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'palette-sw'; b.style.background = col;
      b.title = st.fill === 'gradient' ? `${col} — click: From · shift+click: To` : col;
      b.onclick = (ev) => {
        pushHistory();
        if (st.fill === 'gradient') apply(ev.shiftKey ? 'to' : 'from', col); else apply('color', col);
        refreshPanels(); render(); scheduleCode();
      };
      strip.appendChild(b);
    });
  };
  sel.onchange = () => {
    const i = sel.value === '' ? null : +sel.value;
    if (i == null) { paletteIdxByLayer.delete(selectedId); paint(null); return; }
    paletteIdxByLayer.set(selectedId, String(i));
    const p = COLOR_PALETTES[i];
    pushHistory();
    if (st.fill === 'gradient') { apply('from', p.colors[0]); apply('to', p.colors[1] || p.colors[0]); } else apply('color', p.colors[0]);
    refreshPanels(); render(); scheduleCode();
  };
  wrap.appendChild(sel);
  paint(sel.value === '' ? null : +sel.value);
  add('Palette', wrap, 'Famous colour palettes: picking one fills the colours — solid takes its first colour, a gradient its first two. Click a swatch to set one colour (shift+click sets the gradient end)');
  add('', strip);
  const all = ctlButton('Apply to all text layers', 'Give every digit, weekday and level layer of the project this palette\'s colour — a quick theme', () => {
    const i = sel.value === '' ? null : +sel.value;
    if (i == null) { status('Pick a palette first.', true); return; }
    const p = COLOR_PALETTES[i];
    pushHistory();
    const layers = elements().filter((x) => isGlyphLayer(x) || isThemeTint(x));
    layers.forEach((t) => {
      const g = isTintLayer(t) ? (t.tint = t.tint || tintStyle(t)) : (t.glyph = t.glyph || glyphSpecFrom(glyphStyle(t)));
      g.fill = st.fill === 'gradient' ? 'gradient' : 'solid';
      if (g.fill === 'gradient') { g.from = p.colors[0]; g.to = p.colors[1] || p.colors[0]; } else g.color = p.colors[0];
    });
    scheduleGlyphGen(layers);
    refreshPanels(); render(); scheduleCode();
    status(`${p.name}: applied to ${layers.length} layer${layers.length === 1 ? '' : 's'} — the pictures redraw in a moment.`);
  });
  add('', all);
}
const paletteIdxByLayer = new Map();
function propsGroupTools(sel) {
  const D = dev();
  const tools = (title, defs) => {
    const box = groupBox(title);
    const wrap = document.createElement('div');
    wrap.className = 'aligntools';
    for (const [label, tip, fn] of defs) {
      const b = document.createElement('button');
      b.textContent = label;
      if (tip) b.title = tip;
      b.onclick = fn;
      wrap.appendChild(b);
    }
    box.appendChild(wrap);
    return box;
  };
  const ALIGN = [
    ['Left', 'Align left edges', 'left'],
    ['Center', 'Centre horizontally', 'hcenter'],
    ['Right', 'Align right edges', 'right'],
    ['Top', 'Align top edges', 'top'],
    ['Middle', 'Centre vertically', 'vcenter'],
    ['Bottom', 'Align bottom edges', 'bottom'],
  ];
  const frag = document.createDocumentFragment();
  frag.appendChild(tools('Align to box', ALIGN.map(([label, tip, mode]) => [
    label, `${tip} — relative to the selection's bounding box`, () => alignSel(sel, mode, D, 'box'),
  ])));
  frag.appendChild(tools('Align to device', ALIGN.map(([label, tip, mode]) => [
    label, `${tip.replace(/ edges$/, '')} — moves the whole selection as one block, relative to the device screen`, () => alignSel(sel, mode, D, 'device'),
  ])));
  // Distribute mirrors the reference designer's row: Even spaces the gaps *and*
  // the device margins, Spread puts the first and last on the device edges,
  // Start/End pack the row against that edge.
  const DIST = [
    ['Even', 'Space evenly across the device: equal gaps and equal device margins', 'evenly'],
    ['Spread', 'First layer on the left device edge, last on the right edge', 'between'],
    ['Start', 'Pack the row against the left device edge', 'start'],
    ['End', 'Pack the row against the right device edge', 'end'],
  ];
  const dist = (axis, [label, tip, mode]) => [label, tip, () => distributeSel(sel, axis, mode, D)];
  frag.appendChild(tools('Distribute across', DIST.map((d) => dist('x', d))));
  frag.appendChild(tools('Distribute down', DIST.map((d) => dist('y', d))));
  return frag;
}
// Align the selection: `ref` is the selection's bounding box (default) or the
// whole device screen.
function alignSel(sel, mode, D, ref = 'box') {
  if (sel.length < 2) return;
  pushHistory();
  const boxes = sel.map((e) => ({ e, b: elBox(e) }));
  const U = unionBox(boxes.map((x) => x.b));
  // to the device the selection moves as one block, keeping its inner layout;
  // to its own box each layer lines up individually
  const group = ref === 'device';
  const R = group ? { x: 0, y: 0, w: D.w, h: D.h } : U;
  for (const { e, b: own } of boxes) {
    const b = group ? U : own;
    let dx = 0, dy = 0;
    if (mode === 'left') dx = R.x - b.x;
    else if (mode === 'right') dx = R.x + R.w - (b.x + b.w);
    else if (mode === 'hcenter') dx = R.x + R.w / 2 - (b.x + b.w / 2);
    else if (mode === 'top') dy = R.y - b.y;
    else if (mode === 'bottom') dy = R.y + R.h - (b.y + b.h);
    else if (mode === 'vcenter') dy = R.y + R.h / 2 - (b.y + b.h / 2);
    moveEl(e, Math.round(dx), Math.round(dy));
  }
  refreshPanels(); render(); scheduleCode();
  status(`Aligned ${sel.length} layers to the ${ref === 'device' ? 'device' : 'selection box'}.`);
}
// Distribute the selection along one axis, in *layers-panel order* (top of the
// list first) so a jumbled layout — hour, colon, minute — is never scrambled:
//   evenly  = equal gaps and equal device margins (the row centres on the device)
//   between = first layer on one device edge, last on the other
//   start   = pack against the low edge (left / top)
//   end     = pack against the high edge (right / bottom)
function distributeSel(sel, axis, mode, D) {
  if (sel.length < 2) return;
  const span = axis === 'x' ? D.w : D.h;
  const sizeOf = (b) => (axis === 'x' ? b.w : b.h);
  const posOf = (b) => (axis === 'x' ? b.x : b.y);
  const order = new Map([...elements()].reverse().map((e, i) => [e.id, i]));
  const items = sel.map((e) => ({ e, b: elBox(e) })).sort((a, b) => order.get(a.e.id) - order.get(b.e.id));
  const total = items.reduce((a, o) => a + sizeOf(o.b), 0);
  const slack = span - total;
  const targets = new Map();
  if (mode === 'start') {
    let p = 0;
    for (const o of items) { targets.set(o, Math.round(p)); p += sizeOf(o.b); }
  } else if (mode === 'end') {
    let p = span;
    for (let i = items.length - 1; i >= 0; i--) { p -= sizeOf(items[i].b); targets.set(items[i], Math.round(p)); }
  } else if (mode === 'between') {
    const gap = slack / (items.length - 1);
    let p = 0;
    for (const o of items) { targets.set(o, Math.round(p)); p += sizeOf(o.b) + gap; }
  } else {
    const gap = slack / (items.length + 1);   // n layers → n+1 shares
    let p = gap;
    for (const o of items) { targets.set(o, Math.round(p)); p += sizeOf(o.b) + gap; }
  }
  const moved = items.filter((o) => posOf(o.b) !== targets.get(o)).length;
  if (!moved) {
    status(`Nothing to do — already distributed ${axis === 'x' ? 'across' : 'down'} the device.`);
    return;
  }
  pushHistory();
  for (const [o, p] of targets) {
    const d = p - posOf(o.b);
    moveEl(o.e, axis === 'x' ? Math.round(d) : 0, axis === 'x' ? 0 : Math.round(d));
  }
  refreshPanels(); render(); scheduleCode();
  status(`Distributed ${items.length} layers ${axis === 'x' ? 'across' : 'down'} the device (${moved} moved).`);
}
// kind-specific rows
function propsKind(e) {
  const frag = document.createElement('div');
  const add = (label, ctl, title) => frag.appendChild(ctlRow(label, ctl, title));
  const img = (label, key, title) => add(label, imageField(e, key), title);
  const set = (title, label, opts) => { section(frag, title); frag.appendChild(stackRow(label, imageSetField(e, opts))); };
  const k = kindById(e.kind);
  if (!['IMG', 'TIME_POINTER', 'IMG_WEEK'].includes(e.kind)) section(frag, k ? k.label : 'Widget');
  switch (e.kind) {
    case 'BAR':
      add('Data', ctlSelect(e.dataType || 'BATTERY', dtOptions(false), (v) => { e.dataType = v; }),
        'The reading the bar fills with: it is full when the value reaches the maximum of that reading (steps: the target, battery: 100 …)');
      add('Length', ctlNum(e, 'length', { min: 1 }), 'Length of the bar when it is full, in pixels');
      add('Thickness', ctlNum(e, 'lineWidth', { min: 1 }), 'Width of the bar, in pixels');
      add('Color', ctlColor(e, 'color'));
      add('Vertical', ctlCheck(e, 'vertical'), 'Fill upwards-downwards instead of left-right');
      add('Inverted', ctlCheck(e, 'inversion'), 'Fill from the far end instead of the start');
      add('Mirror', ctlCheck(e, 'mirror'), 'Fill outwards from the middle of the bar');
      add('Rounded', ctlCheck(e, 'rounded'), 'Round ends');
      frag.appendChild(propNote('The bar draws only its fill — the frame or track is part of the background picture. On the watch it grows with the reading; here it follows the value in Test data.'));
      break;
    case 'EDIT_SLOT': {
      add('Edit id', ctlNum(e, 'editId', { min: 1 }), 'The slot\'s number: every slot on the face needs its own');
      const typeOpts = (EDIT_TYPES || []).map((t) => ({ value: t, label: t }));
      add('Default', ctlSelect(e.defaultType || 'STEP', typeOpts, (v) => { e.defaultType = v; render(); scheduleCode(); }), 'What the slot shows until the wearer changes it');
      section(frag, 'Choices');
      const list = mkEl('div', 'edit-opts');
      (e.optionalTypes || []).forEach((o, i) => {
        const row = mkEl('div', 'edit-opt');
        row.appendChild(ctlSelect(o.type, typeOpts, (v) => { pushHistory(); o.type = v; refreshPanels(); render(); scheduleCode(); }));
        row.appendChild(imageField(o, 'preview', { onChange: () => { scheduleCode(); } }));
        row.appendChild(ctlButton('✕', 'Remove this choice', () => { pushHistory(); e.optionalTypes.splice(i, 1); refreshPanels(); render(); scheduleCode(); }));
        list.appendChild(row);
      });
      frag.appendChild(list);
      const used = new Set((e.optionalTypes || []).map((o) => o.type));
      const addSel = ctlSelect('', [{ value: '', label: 'Add a choice…' }, ...(EDIT_TYPES || []).filter((t) => !used.has(t)).map((t) => ({ value: t, label: t }))], (v) => {
        if (!v) return;
        pushHistory(); e.optionalTypes = [...(e.optionalTypes || []), { type: v, preview: '' }];
        refreshPanels(); render(); scheduleCode();
      });
      frag.appendChild(addSel);
      frag.appendChild(propNote('Each choice has a preview picture the wearer sees in the picker. Give a layer “Complication → this slot is …” to draw it for one choice only, and use the selector under the face to preview each choice.'));
      section(frag, 'Picker tips');
      img('Tips background', 'tipsBg');
      add('Tips X', ctlNum(e, 'tipsX')); add('Tips Y', ctlNum(e, 'tipsY'));
      add('Tips width', ctlNum(e, 'tipsWidth', { min: 0 })); add('Tips margin', ctlNum(e, 'tipsMargin', { min: 0 }));
      add('Tips text size', ctlNum(e, 'tipsFontSize', { min: 8, max: 80 }));
      add('Tips text align', ctlSelect(e.tipsAlign || 'LEFT', [{ value: 'LEFT', label: 'Left' }, { value: 'CENTER_H', label: 'Centre' }, { value: 'RIGHT', label: 'Right' }], (v) => { e.tipsAlign = v; }));
      break;
    }
    case 'POLYLINE':
      add('Data', ctlSelect(e.dataType === 'SLEEP' ? 'SLEEP' : 'HEART', [{ value: 'HEART', label: 'Heart rate' }, { value: 'SLEEP', label: 'Sleep' }], (v) => { e.dataType = v; render(); scheduleCode(); }),
        'The watch draws the line itself; the docs support only heart rate and sleep');
      frag.appendChild(propNote('A gradient line chart drawn by the firmware (GRADKIENT_POLYLINE). The preview shows a sample curve.'));
      break;
    case 'SLEEP_CHART':
      add('Deep', ctlColor(e, 'colorDeep')); add('Light', ctlColor(e, 'colorLight'));
      add('REM', ctlColor(e, 'colorRem')); add('Awake', ctlColor(e, 'colorWake'));
      frag.appendChild(propNote('The watch fills this box with the night\'s sleep stages (awake on the top row, deep sleep at the bottom). The preview shows a sample night.'));
      break;
    case 'PAI_CHART':
      add('Bars', ctlColor(e, 'color')); add('Today', ctlColor(e, 'colorToday'));
      add('Weekday labels', ctlCheck(e, 'labels', 'Show'));
      add('Label colour', ctlColor(e, 'labelColor')); add('Label size', ctlNum(e, 'labelSize', { min: 8, max: 60 }));
      frag.appendChild(propNote('The watch draws the last 7 days of PAI (oldest left, today right) from the PAI sensor. Labels are weekday initials. The preview shows sample values.'));
      break;
    case 'TAP': {
      add('Action', ctlSelect(e.action || 'none', [
        { value: 'variant', label: 'Cycle background variants' },
        { value: 'theme', label: 'Next colour theme' },
        { value: 'sysapp', label: 'Open a system app' },
        { value: 'app', label: 'Open a Zepp screen (by name)' },
        { value: 'none', label: 'Nothing' },
      ], (v) => { e.action = v; refreshPanels(); render(); scheduleCode(); }));
      if (e.action === 'sysapp') {
        add('App', ctlSelect(e.sysApp || '', [{ value: '', label: 'Pick an app…' }, ...(META.systemApps || []).map((a) => ({ value: a.key, label: a.label }))],
          (v) => { e.sysApp = v; render(); scheduleCode(); }),
          'The documented system apps (launchApp from @zos/router, API 3.0+). Not yet tried on a watch');
        frag.appendChild(propNote('Needs Zepp OS API 3.0 or newer. The export imports launchApp from @zos/router — if a face ever shows a black screen after adding this, remove the tap zone.'));
      }
      if ((e.action || 'none') === 'app') {
        const inp = document.createElement('input');
        inp.type = 'text'; inp.value = e.appUrl || ''; inp.placeholder = 'ScheduleCalScreen';
        inp.setAttribute('list', 'tapApps');
        inp.onchange = () => { pushHistory(); e.appUrl = inp.value.trim(); render(); scheduleCode(); };
        const dl = document.createElement('datalist');
        dl.id = 'tapApps';
        for (const a of META.tapApps || []) { const o = document.createElement('option'); o.value = a.key; o.label = a.label; dl.appendChild(o); }
        const wrap = mkEl('div', 'rowctl'); wrap.appendChild(inp); wrap.appendChild(dl);
        add('Screen', wrap, 'The native Zepp screen to open, e.g. ScheduleCalScreen (calendar), SportListScreen (workouts), PowerSaveHintScreen');
      }
      // the long press (700 ms): a second action on the same zone (BUTTON longpress_func)
      section(frag, 'Long press (optional)');
      add('On long press', ctlSelect(e.longAction || 'none', [
        { value: 'none', label: 'Nothing' },
        { value: 'variant', label: 'Cycle background variants' },
        { value: 'theme', label: 'Next colour theme' },
        { value: 'sysapp', label: 'Open a system app' },
        { value: 'app', label: 'Open a Zepp screen (by name)' },
      ], (v) => { e.longAction = v; refreshPanels(); render(); scheduleCode(); }), 'A second action when the zone is held for 700 ms, for example tap = calendar, long press = to-do list (BUTTON longpress_func)');
      if (e.longAction === 'sysapp') {
        add('Long: app', ctlSelect(e.longSysApp || '', [{ value: '', label: 'Pick an app…' }, ...(META.systemApps || []).map((a) => ({ value: a.key, label: a.label }))],
          (v) => { e.longSysApp = v; render(); scheduleCode(); }), 'System apps need Zepp OS API 3.0 or newer');
      }
      if (e.longAction === 'app') {
        const inp = document.createElement('input');
        inp.type = 'text'; inp.value = e.longAppUrl || ''; inp.placeholder = 'todoListScreen';
        inp.setAttribute('list', 'tapAppsLong');
        inp.onchange = () => { pushHistory(); e.longAppUrl = inp.value.trim(); render(); scheduleCode(); };
        const dl2 = document.createElement('datalist'); dl2.id = 'tapAppsLong';
        for (const a of META.tapApps || []) { const o = document.createElement('option'); o.value = a.key; o.label = a.label; dl2.appendChild(o); }
        const wrap = mkEl('div', 'rowctl'); wrap.appendChild(inp); wrap.appendChild(dl2);
        add('Long: screen', wrap, 'The native Zepp screen to open on a long press, e.g. todoListScreen');
      }
      section(frag, 'Look (optional)');
      add('Label', ctlText(e, 'text', 'empty = invisible zone'), 'Give the zone a label and/or colours and it becomes a visible BUTTON');
      add('Label color', ctlColor(e, 'textColor'));
      add('Label size', ctlNum(e, 'textSize', { min: 0 }));
      add('Fill', ctlColor(e, 'normalColor'), 'normal_color — setting it makes a filled button');
      add('Pressed', ctlColor(e, 'pressColor'), 'press_color');
      add('Radius', ctlNum(e, 'radius', { min: 0 }));
      if (e.note) frag.appendChild(propNote(`The original ran custom code here, which the designer does not keep: ${e.note}`));
      frag.appendChild(propNote((e.text || e.normalColor) ? 'A visible button: it draws its label and fill on the watch.' : 'Without a label or fill, a tap zone draws nothing — it is the area of the face that reacts to a tap. Shown dashed in the editor only.'));
      break;
    }
    case 'IMG':
      section(frag, 'Image');
      img('Image', 'src');
      {
        // two or more pictures turn the layer into a variants layer (colour schemes, backgrounds)
        section(frag, 'Variants');
        frag.appendChild(stackRow('Pictures', imageSetField(e)));
        const names = document.createElement('input');
        names.type = 'text'; names.placeholder = 'Yellow, Green, Blue …';
        names.value = (e.variantNames || []).join(', ');
        names.onchange = () => { pushHistory(); e.variantNames = names.value.split(',').map((t) => t.trim()).filter(Boolean); scheduleCode(); syncVariantSel(); };
        add('Names', names, 'The name shown as a toast on the watch for each variant, comma separated');
        const hrs = document.createElement('input');
        hrs.type = 'text'; hrs.placeholder = 'e.g. 22, 4.5, 7, 16.5, 18.5, 20';
        hrs.value = (e.variantHours || []).join(', ');
        hrs.onchange = () => { pushHistory(); const a = hrs.value.split(',').map((t) => t.trim()).filter(Boolean).map(Number); if (a.length && a.every((x) => Number.isFinite(x))) e.variantHours = a; else delete e.variantHours; scheduleCode(); render(); };
        add('Start hours', hrs, 'Optional: the hour (0–24, fractions allowed) each picture starts at, in picture order. The layer then follows the time of day on the watch and with the preview clock, instead of the Variant selector.');
        frag.appendChild(propNote(variantList(e)
          ? 'This layer has variants: a Tap zone set to “Cycle background variants” steps through them on the watch. Pick the one to preview with the Variant selector under the face.'
          : 'Add two or more pictures to make this a variants layer (e.g. one background per colour).'));
      }
      add('Angle', ctlNum(e, 'angle', { min: -360, max: 360 }));
      add('Pos X', ctlNum(e, 'posX'));
      add('Pos Y', ctlNum(e, 'posY'));
      add('Pivot X', ctlNum(e, 'centerX'), 'Where the picture turns (the Angle, or setProperty(ANGLE) from your code), counted from the picture’s own top-left corner as the watch does: half the picture’s width to turn around its middle. Use an Angle other than 0 (for example 1) as the starting angle. Left at 0 the watch picks its own pivot, which is not the middle.');
      add('Pivot Y', ctlNum(e, 'centerY'), 'Counted from the picture’s own top-left corner: half the picture’s height to turn around its middle');
      // every image layer gets the helper: the Symbol field is how an image is
      // generated from a font (the font rows follow it, see glyphStyleRows)
      glyphStyleRows(frag, add, e);
      break;
    case 'LOOP': loopRows(frag, add, e); break;
    case 'IMG_ANIM':
      add('FPS', ctlNum(e, 'fps', { min: 1, max: 60 }));
      add('Repeat', ctlNum(e, 'repeat', { min: 0 }), '0 = forever');
      add('Step', ctlNum(e, 'step', { min: 1 }));
      add('Restart', ctlCheck(e, 'displayOnRestart'), 'display_on_restart: play again when the watchface comes back to the screen');
      if ((e.frames || []).some((n) => /(_off|_empty|_blank)\.png$/i.test(n))) {
        const cb = document.createElement('input');
        cb.type = 'checkbox'; cb.checked = e.blink !== false;
        cb.onchange = () => { pushHistory(); e.blink = cb.checked; if (cb.checked) e.fps = 2; refreshPanels(); render(); scheduleCode(); };
        add('Blink', cb, 'On: flashes every 500 ms (2 frames per second, on / off). Off: stays lit — the first frame only');
      }
      add('Still frame', ctlNum(e, 'defaultFrame', { min: 0 }), 'default_frame_index: the frame shown in power-saving mode, and in the preview pictures');
      // a run of PNGs, or an animated GIF/WebP that is split for you
      set('Frames', 'Frames', { buttons: [ctlButton('Import…',
        'Pick several PNGs to use as frames — or pick an animated GIF / WebP and it is split into one PNG per frame, with the frame rate taken from the file', () => pickAnimFrames(e))] });
      // a blinking colon is a frame list of separator glyphs
      if (isGlyphLayer(e)) glyphStyleRows(frag, add, e);
      break;
    case 'IMG_LEVEL':
    case 'IMG_PROGRESS':
      add('Data', ctlSelect(e.dataType || '', [{ value: '', label: '— static level —' }, ...dtOptions(false)], (v) => {
        e.dataType = v || null;
      }));
      if (!e.dataType) add('Level', ctlNum(e, 'level', { min: 0, max: 100 }));
      if (e.kind === 'IMG_PROGRESS' && Array.isArray(e.positions) && e.positions.length) {
        add('Positions', ctlButton('Even row', 'This face places each picture by hand; make them an even row again', () => { pushHistory(); e.x = e.positions[0][0]; e.y = e.positions[0][1]; delete e.positions; refreshPanels(); render(); scheduleCode(); }),
          `${e.positions.length} pictures at their own positions (kept from the import)`);
      } else if (e.kind === 'IMG_PROGRESS') add('Spread', ctlNum(e, 'spread', { min: 0 }));
      set('Images', 'One image per level');
      glyphStyleRows(frag, add, e);
      break;
    case 'IMG_POINTER':
      add('Data', ctlSelect(e.dataType || '', [{ value: '', label: '— fixed angle —' }, ...dtOptions(false)], (v) => { e.dataType = v || null; }));
      add('Angle', ctlNum(e, 'angle', { min: -360, max: 360 }));
      add('Start', ctlNum(e, 'startAngle', { min: -360, max: 360 }));
      add('End', ctlNum(e, 'endAngle', { min: -360, max: 360 }));
      section(frag, 'Image');
      img('Pointer', 'src', 'The needle, drawn pointing at 12 o’clock; Pivot X/Y is its rotation centre inside this image');
      break;
    case 'IMG_TIME': {
      add('Part', ctlSelect(e.part || 'hour', [
        { value: 'hour', label: 'Hour' }, { value: 'hour12', label: 'Hour (12h)' },
        { value: 'minute', label: 'Minute' }, { value: 'second', label: 'Second' },
      ], (v) => { e.part = v; }));
      const src = followSource(e);
      add('Leading 0', ctlCheck(e, 'zero'));
      if (!src) {
        add('Space', ctlSpace(e));
        add('Align', ctlAlignSeg(e, 'Where the value sits inside the widget box (hour/minute/second/day/month are 2 digits, a reading is as wide as its data type): Left, centred, or Right — the box stays put, the value moves inside it'));
      }
      add('Follow', ctlCheck(e, 'follow'),
        'Follow the previous time part: the watch draws this value directly after it, with its spacing and alignment — so the export sends no startX, space or align for this layer');
      if (src) {
        frag.appendChild(propNote(`Follows “${src.name || src.part}”: placed right after it, with its spacing and alignment.`));
      }
      frag.appendChild(propNote(digitPreviewNote(e)));
      set('Digits', 'Digits 0-9');
      img('Unit', 'unit');
      if ((e.part || 'hour') === 'hour12') {
        img('AM', 'am');
        add('AM X', ctlNum(e, 'amX'));
        add('AM Y', ctlNum(e, 'amY'));
        img('PM', 'pm');
        add('PM X', ctlNum(e, 'pmX'));
        add('PM Y', ctlNum(e, 'pmY'));
      }
      glyphStyleRows(frag, add, e);
      break;
    }
    case 'IMG_DATE':
      add('Part', ctlSelect(e.part || 'day', [{ value: 'day', label: 'Day' }, { value: 'month', label: 'Month' }, { value: 'year', label: 'Year (2 digits)' }], (v) => {
        e.part = v;
        if (v !== 'month') e.isCharacter = false;   // only months have names
      }));
      add('Leading 0', ctlCheck(e, 'zero'));
      if (!followSource(e)) add('Space', ctlSpace(e));
      add('Follow', ctlCheck(e, 'follow'),
        'Follow the previous date part (month → day, the spec\'s 12/04 order): the watch draws this value directly after it, with its spacing and alignment');
      add('Character', characterCheck(e), 'Month name instead of digits');
      if (!followSource(e)) add('Align', ctlAlignSeg(e, 'Where the value sits inside the widget box: Left, centred, or Right — the box stays put, the value moves inside it'));
      frag.appendChild(propNote(digitPreviewNote(e)));
      if (e.isCharacter) {
        set('Month names', '12 images, January first');
        labelRows(add, e, 'month');
      } else {
        set('Digits', 'Digits 0-9');
      }
      glyphStyleRows(frag, add, e);
      break;
    case 'IMG_WEEK':
      set('Weekdays', '7 images, Monday first');
      labelRows(add, e, 'week');
      glyphStyleRows(frag, add, e);
      break;
    case 'TEXT_IMG':
      add('Data', ctlSelect(e.dataType || 'STEP', dtOptions(false), (v) => { e.dataType = v; }));
      add('Fixed text', ctlText(e, 'text', 'digits only — empty follows the reading'), 'A fixed number drawn with these digits; the reading is then not used (the docs: type is disabled when text is set)');
      add('Spacing', ctlSpace(e));
      add('Align', ctlAlignSeg(e, 'Where the value sits inside the widget box: Left, centred, or Right — the box stays put, the value moves inside it'));
      set('Digits', 'Digits 0-9');
      img('Unit', 'unit');
      img('Imperial unit', 'unitImperial');
      img('Decimal', 'dot');
      img('Negative', 'negative');
      img('Invalid', 'invalid');
      add('Angle', ctlNum(e, 'angle', { min: -360, max: 360 }), 'Rotates the reading clockwise around its top-left corner (x, y), in degrees — angle on the widget. Checked on a Bip 6; not in the public docs');
      add('Zero padding', ctlCheck(e, 'padding'), 'The watch fills the reading with leading zeros: the alarm 07:03 instead of 7:3, the battery 058% instead of 58% (padding: true on the widget)');
      glyphStyleRows(frag, add, e);
      break;
    case 'TEXT': {
      // Every row here writes to all selected Text layers, so selecting a group
      // restyles the whole group (its children) in one go.
      const T = targetsFor(e, TEXT_KINDS);
      const fill = textFillType(e);
      const addNote = (txt) => frag.appendChild(propNote(txt));
      add('Reading', ctlSelect(e.dataType || '', [{ value: '', label: 'None — fixed text' }, ...dtOptions(false, true)], (v) => { setOn(T, 'dataType', v || ''); refreshPanels(); render(); scheduleCode(); }),
        'Show a reading (moonrise, steps, battery …) as text with the font, instead of a fixed text. On the watch it is a TEXT_FONT widget.');
      if (!e.dataType) add('Text', ctlText(T, 'text', 'MONDAY'));
      add('Size', ctlNum(T, 'size', { min: 1 }));
      add('Fill', ctlSelect(fill, TEXT_FILL_TYPES, (v) => setOn(T, 'fillType', v)));
      if (fill === 'solid') add('Color', ctlColor(T, 'color'));
      if (fill === 'outline') {
        add('Color', ctlColor(T, 'color'));
        add('Outline', ctlColor(T, 'outlineColor'));
        add('Outline width', ctlNum(T, 'outlineWidth', { min: 1, max: 24 }));
      }
      if (fill === 'gradient') {
        add('From', ctlColor(T, 'color'));
        add('To', ctlColor(T, 'color2'));
        add('Angle°', ctlNum(T, 'gradAngle', { min: -360, max: 360 }), '0 = up, 90 = right');
      }
      if (fill === 'css') {
        add('Gradient', ctlText(T, 'cssGradient', 'linear-gradient(90deg, #fff, #f0f)'));
        addNote(parseCssGradient(e.cssGradient)
          ? 'linear / radial / conic, e.g. linear-gradient(180deg, #ffd400 0%, #ff2d55 100%)'
          : 'not parsed — the export falls back to the flat colour above');
      }
      add('Bold', ctlCheck(T, 'bold'), 'Picks the boldest face of the font and, on watch, is baked into an image');
      add('Italic', ctlCheck(T, 'italic'), 'Slanted 11°; on watch it is baked into an image');
      add('Font', ctlSelect(e.fontFile || '', fontFileOptions(), (v) => {
        setOn(T, 'fontFile', v);
        const fam = familyForFontFile(v);
        if (fam) ensureFont(fam, e.weight).then(() => render());
        else render();
      }));
      const missing = textMissingChars(e);
      if (missing) {
        const n = propNote(`${familyForFontFile(e.fontFile)} has no ${missing} — ${needsTextBake(e)
          ? 'they are drawn from a system font in the baked image.'
          : 'the export writes the plain letter from the fallback table instead (Ș→S). Pick a font that has them to keep the accents.'}`);
        n.classList.add('warn');
        frag.appendChild(n);
      }
      add('Weight', ctlSelect(String(e.weight || 400), [
        { value: '300', label: '300 light' }, { value: '400', label: '400 regular' },
        { value: '500', label: '500 medium' }, { value: '600', label: '600 semi bold' },
        { value: '700', label: '700 bold' }, { value: '900', label: '900 black' },
      ], (v) => { setOn(T, 'weight', +v); render(); }));
      add('Align H', ctlSelect(e.alignH || 'CENTER_H', alignOptions(), (v) => setOn(T, 'alignH', v)));
      add('Align V', ctlSelect(e.alignV || 'CENTER_V', [
        { value: 'TOP', label: 'Top' }, { value: 'CENTER_V', label: 'Middle' }, { value: 'BOTTOM', label: 'Bottom' },
      ], (v) => setOn(T, 'alignV', v)));
      add('Line space', ctlNum(T, 'lineSpace'));
      add('Char space', ctlNum(T, 'charSpace'));
      add('Overflow', ctlSelect(e.textStyle || 'NONE', [{ value: 'NONE', label: 'None — runs on' }, { value: 'WRAP', label: 'Wrap onto more lines' }, { value: 'ELLIPSIS', label: 'Cut with …' }],
        (v) => { setOn(T, 'textStyle', v === 'NONE' ? undefined : v); refreshPanels(); render(); scheduleCode(); }),
        'text_style: what the watch does with text wider than the box');
      if (T.length > 1) addNote(`Styles are applied to all ${T.length} selected Text layers.`);
      const tm = textMetrics(e);
      const fits = tm.w <= (+e.w || 0) + 1 && tm.h <= (+e.h || 0) + 1;
      addNote(`Text draws ${Math.round(tm.w)}×${Math.round(tm.h)} in a ${Math.round(+e.w || 0)}×${Math.round(+e.h || 0)} box`
        + (fits ? '.' : ' — it is clipped.'));
      if (needsTextBake(e)) {
        addNote(`The watch TEXT widget cannot draw ${bakeReason(e)}: this layer is baked into ${bakedTextName(e)} and emitted as an IMG.`);
      }
      break;
    }
    case 'IMG_STATUS':
      add('Status', ctlSelect(e.status || 'DISCONNECT', SYSTEM_STATUS.map((s) => ({ value: s.key, label: s.label })), (v) => { e.status = v; }));
      img('Icon', 'src');
      glyphStyleRows(frag, add, e);
      break;
    case 'IMG_CLICK':
      frag.appendChild(propNote(`Tap shortcut: tapping this picture on the watch opens the ${clickTarget(e)} screen (the watch's own action for that reading; no code).`));
      {
        const opts = dtOptions(true);
        // a type this editor does not list (a newer firmware's) is kept and shown as it is
        if (e.dataType && !opts.some((o) => o.value === e.dataType)) opts.unshift({ value: e.dataType, label: e.dataType });
        add('Opens on tap', ctlSelect(e.dataType || 'OUTDOOR_RUNNING', opts, (v) => { e.dataType = v; refreshPanels(); render(); }));
      }
      img('Icon', 'src');
      glyphStyleRows(frag, add, e);
      break;
    case 'FILL_RECT':
    case 'STROKE_RECT':
      add('Color', ctlColor(e, 'color'));
      add('Radius', ctlNum(e, 'radius', { min: 0 }));
      if (e.kind === 'STROKE_RECT') add('Line width', ctlNum(e, 'lineWidth', { min: 1 }));
      add('Angle', ctlNum(e, 'angle', { min: -360, max: 360 }));
      break;
    case 'CIRCLE':
      add('Color', ctlColor(e, 'color'));
      break;
    case 'ARC':
      add('Color', ctlColor(e, 'color'));
      add('Start', ctlNum(e, 'startAngle', { min: -360, max: 360 }));
      add('End', ctlNum(e, 'endAngle', { min: -360, max: 360 }));
      add('Line width', ctlNum(e, 'lineWidth', { min: 1 }));
      break;
    case 'ARC_PROGRESS':
      add('Data', ctlSelect(e.dataType || '', [{ value: '', label: '— static level —' }, ...dtOptions(false)], (v) => { e.dataType = v || null; }));
      add('Level', ctlNum(e, 'level', { min: 0, max: 100 }));
      add('Color', ctlColor(e, 'color'));
      add('Start', ctlNum(e, 'startAngle', { min: -360, max: 360 }));
      add('End', ctlNum(e, 'endAngle', { min: -360, max: 360 }));
      add('Line width', ctlNum(e, 'lineWidth', { min: 1 }));
      img('Background', 'bg');
      break;
    case 'DATE_POINTER': {
      add('Follows', ctlSelect(e.dateType || 'WEEK', [{ value: 'WEEK', label: 'Day of the week' }, { value: 'DAY', label: 'Day of the month' }, { value: 'MONTH', label: 'Month' }], (v) => { e.dateType = v; render(); scheduleCode(); }),
        'The date unit the pointer turns with, from the start angle to the end angle');
      section(frag, 'Pointer');
      img('Image', 'src');
      add('Pivot X', ctlNum(e, 'posX'), 'Where, inside the pointer picture, it turns around');
      add('Pivot Y', ctlNum(e, 'posY'));
      add('Start angle', ctlNum(e, 'startAngle', { min: -360, max: 360 }), '0 = 12 o\'clock, clockwise');
      add('End angle', ctlNum(e, 'endAngle', { min: -360, max: 360 }));
      section(frag, 'Scale (dial behind)');
      img('Scale', 'scale');
      add('Scale X', ctlNum(e, 'scaleX'));
      add('Scale Y', ctlNum(e, 'scaleY'));
      section(frag, 'Cover (cap above)');
      img('Cover', 'cover');
      add('Cover X', ctlNum(e, 'coverX'));
      add('Cover Y', ctlNum(e, 'coverY'));
      break;
    }
    case 'TIME_POINTER': {
      for (const [key, label] of [['hour', 'Hour'], ['minute', 'Minute'], ['second', 'Second']]) {
        section(frag, `${label} hand`);
        img('Image', key);
        add('Pivot X', ctlNum(e, `${key}PivotX`));
        add('Pivot Y', ctlNum(e, `${key}PivotY`));
      }
      section(frag, 'Centre cap');
      img('Cover', 'cover');
      img('Minute cap', 'minuteCover');
      img('Second cap', 'secondCover');
      break;
    }
    default: break;
  }
  boxRows(frag, add, e);
  return frag;
}
function alignOptions() {
  return [
    { value: 'LEFT', label: 'Left' },
    { value: 'CENTER_H', label: 'Center' },
    { value: 'RIGHT', label: 'Right' },
  ];
}
// --------------------------------------------------------------- test data --
function renderTestData() {
  const host = $('testData');
  if (!host) return;
  host.innerHTML = '';
  const tg = document.createElement('div');
  tg.className = 'td-group'; tg.textContent = 'Time and date';
  host.appendChild(tg);
  const pad = (n) => String(n).padStart(2, '0');
  const trow = mkRow('Time', 'The time the preview shows (off while Live clock is on)');
  const ti = document.createElement('input');
  ti.type = 'time'; ti.step = 1; ti.id = 'tdTime'; ti.value = `${pad(clock.h)}:${pad(clock.m)}:${pad(clock.s)}`;
  ti.oninput = () => {
    const m = /^(\d{2}):(\d{2})(?::(\d{2}))?$/.exec(ti.value);
    if (!m) return;
    clock = { h: +m[1], m: +m[2], s: +(m[3] || 0) };
    renderProps(); render();
  };
  trow.appendChild(ti); host.appendChild(trow);
  const drow = mkRow('Date', 'The date the preview shows (off while Live clock is on)');
  const di = document.createElement('input');
  di.type = 'date'; di.id = 'tdDate'; di.value = `${dateParts.year}-${pad(dateParts.month)}-${pad(dateParts.day)}`;
  di.oninput = () => {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(di.value);
    if (!m) return;
    const d = new Date(+m[1], +m[2] - 1, +m[3]);
    dateParts = { day: d.getDate(), month: d.getMonth() + 1, year: d.getFullYear(), weekday: ((d.getDay() + 6) % 7) + 1 };
    render();
  };
  drow.appendChild(di); host.appendChild(drow);
  ti.disabled = di.disabled = liveClock;
  for (const [key, label, lim] of [['lat', 'Latitude', 90], ['lon', 'Longitude', 180]]) {
    const r = mkRow(label, 'Where the Live clock takes real sunrise and sunset from (the watch uses its weather location)');
    const inp = document.createElement('input');
    inp.type = 'text'; inp.id = 'tdPlace_' + key; inp.value = (+sunPlace[key]).toFixed(2);
    inp.oninput = () => {
      const v = parseFloat(inp.value.replace(',', '.'));
      if (!isFinite(v) || Math.abs(v) > lim) return;
      sunPlace[key] = v; sunPlace.guessed = false; saveSunPlace();
      if (liveClock) { applyLiveSun(); syncTestDataInputs(); render(); clearTimeout(inp._wx); inp._wx = setTimeout(fetchLiveWeather, 800); }
    };
    r.appendChild(inp); host.appendChild(r);
  }
  const applyPlace = (lat, lon, name) => {
    sunPlace = { lat, lon }; saveSunPlace();
    for (const k of ['lat', 'lon']) { const i = $('tdPlace_' + k); if (i) i.value = sunPlace[k].toFixed(2); }
    if (liveClock) { applyLiveSun(); syncTestDataInputs(); render(); fetchLiveWeather(); }
    status(`Location set to ${name} (${lat.toFixed(2)}, ${lon.toFixed(2)}).`);
  };
  const crow = mkRow('Set location', 'Type a city and press Enter or Set: its coordinates are looked up once (open-meteo.com geocoding) and used for sunrise / sunset');
  const ci = document.createElement('input');
  ci.type = 'text'; ci.placeholder = 'City, e.g. Cluj-Napoca';
  const cb = document.createElement('button');
  cb.textContent = 'Set';
  const findCity = async () => {
    const q = ci.value.trim();
    if (!q) return;
    cb.disabled = true;
    try {
      const j = await (await fetch('https://geocoding-api.open-meteo.com/v1/search?count=1&language=en&name=' + encodeURIComponent(q))).json();
      const r = j && j.results && j.results[0];
      if (!r) throw new Error(`no place called "${q}"`);
      applyPlace(r.latitude, r.longitude, [r.name, r.admin1, r.country].filter(Boolean).join(', '));
    } catch (e) { status('Could not set the location: ' + (e.message || e), true); }
    cb.disabled = false;
  };
  cb.onclick = findCity;
  ci.onkeydown = (ev) => { if (ev.key === 'Enter') findCity(); };
  const cw = document.createElement('div');
  cw.className = 'rowctl'; cw.append(ci, cb);
  crow.appendChild(cw); host.appendChild(crow);
  const lrow = mkRow('Location', 'Looks up your approximate position from your IP address (one request to ipwho.is, only when you click)');
  const lb = document.createElement('button');
  lb.textContent = 'Find my location';
  lb.onclick = async () => {
    lb.disabled = true; lb.textContent = 'Looking…';
    try {
      const j = await (await fetch('https://ipwho.is/')).json();
      if (!j || !isFinite(j.latitude) || !isFinite(j.longitude)) throw new Error('no position returned');
      applyPlace(j.latitude, j.longitude, [j.city, j.country].filter(Boolean).join(', '));
    } catch (e) { status('Could not find the location: ' + (e.message || e) + ' — type the latitude and longitude instead.', true); }
    lb.disabled = false; lb.textContent = 'Find my location';
  };
  lrow.appendChild(lb); host.appendChild(lrow);
  const sg = document.createElement('div');
  sg.className = 'td-group'; sg.textContent = 'System status';
  host.appendChild(sg);
  for (const s of SYSTEM_STATUS) {
    const row = mkRow(s.label, 'Status icons draw only while their state is on — like on the watch');
    const cb = document.createElement('input');
    cb.type = 'checkbox'; cb.checked = !!sysStatus[s.key]; cb.dataset.sys = s.key;
    cb.onchange = () => { sysStatus[s.key] = cb.checked; render(); };
    row.appendChild(cb);
    host.appendChild(row);
  }
  let group = null;
  for (const d of DATA_TYPES) {
    if (d.preview == null) continue;
    if (d.group !== group) {
      group = d.group;
      const g = document.createElement('div');
      g.className = 'td-group'; g.textContent = group;
      host.appendChild(g);
    }
    const v = testData[d.key];
    const row = mkRow(d.label, d.note || '');
    const inp = document.createElement('input');
    inp.type = 'text';
    inp.value = v == null ? '' : v;
    inp.dataset.td = d.key;
    inp.oninput = () => {
      const raw = inp.value;
      testData[d.key] = /^-?\d+(\.\d+)?$/.test(raw.trim()) ? Number(raw) : raw;
      render();
    };
    row.appendChild(inp);
    host.appendChild(row);
  }
}
function syncTestDataInputs() {
  const pad = (n) => String(n).padStart(2, '0');
  const ti = $('tdTime'), di = $('tdDate');
  if (ti) { ti.disabled = liveClock; if (document.activeElement !== ti) ti.value = `${pad(clock.h)}:${pad(clock.m)}:${pad(clock.s)}`; }
  if (di) { di.disabled = liveClock; if (document.activeElement !== di) di.value = `${dateParts.year}-${pad(dateParts.month)}-${pad(dateParts.day)}`; }
  document.querySelectorAll('#testData input[data-td]').forEach((inp) => {
    const k = inp.dataset.td;
    const v = testData[k] == null ? '' : String(testData[k]);
    if (document.activeElement !== inp && inp.value !== v) inp.value = v;
  });
}
// Real sunrise / sunset (NOAA solar equations) for the Live clock. The editor has no weather data, so it needs a place:
// the Test data panel keeps a latitude / longitude, first guessed from the computer's time zone, then from the system location.
let sunPlace = (() => {
  try { const v = JSON.parse(localStorage.getItem('dialcraft.sunPlace')); if (v && isFinite(v.lat) && isFinite(v.lon)) return v; } catch (e) {}
  return { lat: 45, lon: -new Date().getTimezoneOffset() / 4, guessed: true };
})();
function saveSunPlace() { try { localStorage.setItem('dialcraft.sunPlace', JSON.stringify({ lat: sunPlace.lat, lon: sunPlace.lon })); } catch (e) {} }
// -> { rise, set } in local minutes since midnight; null on a polar day or night
function solarTimes(date, lat, lon) {
  const rad = Math.PI / 180;
  const n = Math.floor((Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) - Date.UTC(date.getFullYear(), 0, 0)) / 864e5);
  const g = (2 * Math.PI / 365) * (n - 1 + 0.5);
  const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const c = (Math.cos(90.833 * rad) - Math.sin(lat * rad) * Math.sin(decl)) / (Math.cos(lat * rad) * Math.cos(decl));
  if (c < -1 || c > 1) return null;
  const ha = Math.acos(c) / rad, tz = -date.getTimezoneOffset();
  const at = (sign) => Math.round((((720 - 4 * (lon + sign * ha) - eqt + tz) % 1440) + 1440) % 1440);
  return { rise: at(1), set: at(-1) };
}
// Live clock: today's real times go into the Sunrise / Sunset / Next readings the preview shows
function applyLiveSun() {
  const t = solarTimes(new Date(), sunPlace.lat, sunPlace.lon);
  if (!t) return;
  const fmt = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const now = clock.h * 60 + clock.m;
  testData.SUN_RISE = fmt(t.rise);
  testData.SUN_SET = fmt(t.set);
  testData.SUN_CURRENT = now >= t.rise && now < t.set ? fmt(t.set) : fmt(t.rise);
}
// Live weather for the location (open-meteo.com, no key): the real readings replace the sample ones while Live clock is on
let wxTimer = null, wxSeq = 0;
async function fetchLiveWeather() {
  if (!liveClock) return;
  const seq = ++wxSeq;
  try {
    const u = `https://api.open-meteo.com/v1/forecast?latitude=${sunPlace.lat.toFixed(3)}&longitude=${sunPlace.lon.toFixed(3)}`
      + '&current=temperature_2m,relative_humidity_2m&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=1';
    const j = await (await fetch(u)).json();
    if (seq !== wxSeq || !liveClock || !j || !j.current) return;
    testData.WEATHER_CURRENT = Math.round(j.current.temperature_2m);
    testData.HUMIDITY = Math.round(j.current.relative_humidity_2m);
    if (j.daily) {
      testData.WEATHER_HIGH = Math.round(j.daily.temperature_2m_max[0]);
      testData.WEATHER_LOW = Math.round(j.daily.temperature_2m_min[0]);
    }
    syncTestDataInputs(); render();
  } catch (e) { status('Could not load the live temperature: ' + (e.message || e), true); }
}
function tickClock() {
  const now = new Date();
  clock = { h: now.getHours(), m: now.getMinutes(), s: now.getSeconds() };
  dateParts = { day: now.getDate(), month: now.getMonth() + 1, year: now.getFullYear(), weekday: ((now.getDay() + 6) % 7) + 1 };
  applyLiveSun();
}
function setLiveClock(on) {
  liveClock = !!on;
  $('tdCurrent').checked = liveClock;
  $('btnPreviewLive').classList.toggle('on', liveClock);
  if (liveClock) {
    if (sunPlace.guessed && !sunPlace.asked && navigator.geolocation) {
      sunPlace.asked = true;
      navigator.geolocation.getCurrentPosition((pos) => {
        sunPlace = { lat: pos.coords.latitude, lon: pos.coords.longitude }; saveSunPlace();
        for (const k of ['lat', 'lon']) { const i = $('tdPlace_' + k); if (i) i.value = sunPlace[k].toFixed(2); }
        if (liveClock) { applyLiveSun(); syncTestDataInputs(); render(); fetchLiveWeather(); }
      }, () => {}, { timeout: 8000 });
    }
    tickClock();
    fetchLiveWeather();
    if (!wxTimer) wxTimer = setInterval(fetchLiveWeather, 10 * 60 * 1000);
    if (!clockTimer) clockTimer = setInterval(() => { tickClock(); syncTestDataInputs(); render(); }, 1000);
  } else if (clockTimer) {
    clearInterval(wxTimer); wxTimer = null; wxSeq++;
    clearInterval(clockTimer); clockTimer = null;
  }
  syncTestDataInputs();
  if (project) renderProps();     // the digit notes say "the live time" or quote the sample
  render();
}
$('tdCurrent').onchange = () => setLiveClock($('tdCurrent').checked);

// -------------------------------------------------------------- code panel --
let codeTimer = null;
function scheduleCode() {
  clearTimeout(codeTimer);
  codeTimer = setTimeout(refreshCode, 260);
}
async function refreshCode() {
  if (!project) return;
  try {
    await bakedTextImages();      // gives codegen the baked names for styled text
    const res = await API.generateCode({ project: projectForCode() });
    $('code').textContent = res.code || '// (no code)';
    const w = $('codeWarn');
    if (res.warnings && res.warnings.length) {
      w.hidden = false;
      w.textContent = `${res.warnings.length} warning${res.warnings.length === 1 ? '' : 's'}: ${res.warnings.join(' · ')}`;
    } else { w.hidden = true; w.textContent = ''; }
  } catch (e) {
    $('code').textContent = '// code generation failed: ' + (e.message || e);
  }
}
$('btnCopyCode').onclick = async () => {
  try { await navigator.clipboard.writeText($('code').textContent || ''); status('Copied the generated watchface JS.'); }
  catch (e) { status('Could not copy: ' + (e.message || e), true); }
};

// ---------------------------------------------------------------- panels API --
function refreshPanels() {
  renderProjectPanel();
  renderLayers();
  renderProps();
  renderTestData();
  renderImagesPanel();
  syncLayersToolbar();
  syncVariantSel();
  if (typeof syncRunButton === 'function') syncRunButton();
  if (typeof updateFontDetectButton === 'function') updateFontDetectButton();
  const has = !!project;
  ['btnCode', 'btnComponents', 'btnPresets', 'btnGlyphs', 'btnUpload', 'btnSave', 'btnExportZeus', 'btnBuild', 'btnInstall', 'btnFonts'].forEach((id) => { if ($(id)) $(id).disabled = !has; });
}
// the toolbar's language switch: shown only when the project has more than one language
function syncPreviewLang() {
  const sel = $('previewLangSel'); if (!sel) return;
  const langs = extraLanguages();
  if (previewLang && !langs.includes(previewLang)) previewLang = '';
  sel.hidden = !project;
  sel.innerHTML = '';
  for (const c of [''].concat(langs)) { const o = document.createElement('option'); o.value = c; o.textContent = c ? trLabelOf(c) : `${trLabelOf(defaultLangCode())}${langs.length ? ' (default)' : ''}`; sel.appendChild(o); }
  // the last entry opens the Languages dialog, where more languages are added
  const more = document.createElement('option'); more.value = '__more'; more.textContent = '＋ Add more…'; sel.appendChild(more);
  sel.value = previewLang;
}
// a readable name for a language tag: en-US → English (United States), ro-RO → Romanian (Romania)
function friendlyLanguage(tag) {
  const t = cleanLangTag(tag);
  if (!t || !localeKnown(t)) return '';
  try { return new Intl.DisplayNames(['en'], { type: 'language', languageDisplay: 'standard' }).of(t) || t; } catch (e) { return t; }
}
function renderProjectPanel() {
  if (!project) return;
  $('inpName').value = project.name || '';
  $('wfSummary').textContent = `${project.name || 'Untitled'} · ${dev().name}`;
  $('inpDesc').value = project.description || '';
  $('inpAppId').value = project.appId || '';
  const dv = dev();
  $('projDeviceName').textContent = dv.name;
  $('projDevice').title = `${dv.label || dv.name} — click to retarget the project to another watch (scales the layout)`;
  {
    // one line: the project language by name, then the languages added to it
    const ex = extraLanguages();
    const def = (zeppLanguage(projectLanguage()) || {}).label || friendlyLanguage(projectLanguage()) || projectLanguage();
    const names = ex.map((c) => (zeppLanguage(c) || { label: c }).label);
    $('trLabel').textContent = def + (ex.length ? ` +${ex.length}` : '');
    $('btnTranslate').title = ex.length ? `${[def, ...names].join(', ')} — the face follows the language the watch is set to. Click to edit the names, texts and store info of each language.` : `${def}. Add languages and the face follows the language the watch is set to (weekday and month names, texts, store info).`;
    syncPreviewLang();
  }
  const d = dev();
  $('screenInfo').textContent = `${d.w}×${d.h} px · designWidth ${d.designWidth} · ${d.shape === 'r' ? 'round' : d.shape === 's' ? 'square' : 'band'}`;
  $('targetInfo').textContent = `Zeus target ${d.target} · assets/${d.assetDir} · Zepp OS ${d.api}+`;
}
function renderImagesPanel() {
  if (!project) return;
  const host = $('images');
  host.innerHTML = '';
  const used = new Set();
  collectUsedImages(used);
  for (const im of project.images) {
    if (HIDDEN_IMG_RE.test(im.name)) continue;      // colour-theme copies and kept originals live with their picture
    const cell = document.createElement('div');
    cell.className = 'img' + (used.has(im.name) ? '' : ' unused');
    const thumb = document.createElement('img');
    thumb.src = im.url; thumb.alt = im.name;
    const cap = document.createElement('div');
    cap.className = 'cap'; cap.textContent = im.name;
    cap.title = `${im.name} · ${im.width}×${im.height}`;
    if (!used.has(im.name)) {
      const t = document.createElement('span');
      t.className = 'unused-tag'; t.textContent = 'unused';
      cap.appendChild(t);
    }
    const del = document.createElement('button');
    del.className = 'del'; del.textContent = '×'; del.title = 'Delete image';
    del.onclick = (ev) => { ev.stopPropagation(); deleteImage(im.name); };
    cell.appendChild(thumb); cell.appendChild(cap); cell.appendChild(del);
    host.appendChild(cell);
  }
  $('icount').textContent = String(project.images.length);
}
function collectUsedImages(set) {
  for (const e of elements()) {
    for (const key of ['src', 'unit', 'unitImperial', 'invalid', 'dot', 'negative', 'hour', 'minute', 'second', 'cover', 'minuteCover', 'secondCover', 'scale', 'bg', 'am', 'pm']) {
      if (e[key]) set.add(e[key]);
    }
    for (const key of ['images', 'frames']) {
      if (Array.isArray(e[key])) for (const n of e[key]) if (n) set.add(typeof n === 'string' ? n : n.name);
    }
    // the weekday / month names in the other languages of the project
    if (e.sets && typeof e.sets === 'object') for (const list of Object.values(e.sets)) for (const n of list || []) if (n) set.add(n);
    // a complication slot's pictures: the picker previews, the tips background and the select marks
    for (const key of ['tipsBg', 'selectImage', 'unSelectImage']) if (e[key]) set.add(e[key]);
    if (Array.isArray(e.optionalTypes)) for (const o of e.optionalTypes) if (o && o.preview) set.add(o.preview);
  }
}
function deleteImage(name) {
  pushHistory();
  project.images = project.images.filter((i) => i.name !== name);
  const scrub = (e) => {
    for (const key of ['src', 'unit', 'dot', 'negative', 'hour', 'minute', 'second', 'cover', 'bg', 'am', 'pm']) if (e[key] === name) e[key] = '';
    for (const key of ['images', 'frames']) if (Array.isArray(e[key])) e[key] = e[key].filter((n) => (typeof n === 'string' ? n : n.name) !== name);
    if (e.sets) for (const c of Object.keys(e.sets)) e.sets[c] = (e.sets[c] || []).filter((n) => n !== name);
  };
  for (const e of elements()) scrub(e);
  imgCache.delete(name);
  setDirty(true);
  undoToast(`Deleted ${name} (and cleared the layers that used it).`);
  refreshPanels(); render(); scheduleCode();
}
$('btnPruneImages').onclick = () => {
  const used = new Set();
  collectUsedImages(used);
  const unused = project.images.filter((i) => !used.has(i.name) && !HIDDEN_IMG_RE.test(i.name));
  if (!unused.length) { status('No unused images.'); return; }
  pushHistory();
  project.images = project.images.filter((i) => used.has(i.name) || HIDDEN_IMG_RE.test(i.name));
  setDirty(true);
  undoToast(`Removed ${unused.length} unused image${unused.length === 1 ? '' : 's'}.`);
  refreshPanels(); render(); scheduleCode();
};

// ---------------------------------------------------------------- selection --
function deleteElements(list) {
  if (!list.length) return;
  const ids = new Set(list.map((e) => e.id));
  pushHistory();
  project.elements = project.elements.filter((e) => !ids.has(e.id));
  if (ids.has(selectedId)) selectedId = null;
  multiSel = new Set([...multiSel].filter((id) => !ids.has(id)));
  setDirty(true);
  const names = list.map(layerLabel).join(', ');
  undoToast(`Deleted ${list.length} layer${list.length === 1 ? '' : 's'} (${names}).`);
  refreshPanels(); render(); scheduleCode();
}
function deleteSelection() { deleteElements(selection()); }
// A duplicated clock owns its separator images. `colon.png` (and dot / negative /
// percent / degree / am / pm) are fixed design names shared by every layer that
// points at them, so a copy that kept sharing them could not be restyled on its
// own; the copy gets its own file (`colon_2.png`). Digit sets stay shared — they
// fork by themselves when they are restyled (see regenerateGlyphs).
function duplicateSeparatorImages(el) {
  const map = new Map();
  const fresh = (name) => {
    if (!name) return name;
    if (map.has(name)) return map.get(name);
    const meta = imgMeta(name);
    if (!meta || !separatorGlyphFor(name)) return name;      // not a separator: keep sharing
    const copyName = uniqImageName(name);
    project.images.push({ name: copyName, width: meta.width, height: meta.height, url: meta.url });
    map.set(name, copyName);
    return copyName;
  };
  for (const key of ['src', 'unit', 'dot', 'negative', 'am', 'pm']) if (el[key]) el[key] = fresh(el[key]);
  for (const key of ['images', 'frames']) if (Array.isArray(el[key])) el[key] = el[key].map(fresh);
  return [...map.values()];
}
function duplicateSelection() {
  const sel = selection();
  if (!sel.length) return;
  pushHistory();
  const taken = new Set(elements().map((e) => e.name));
  // duplicating a whole group gives the copies a group of their own, named
  // "<group> copy", so the two can be moved and restyled independently
  const gid = commonGroup(sel);
  let newGid = null;
  if (gid) {
    newGid = `g${Date.now().toString(36)}`;
    project.groups = project.groups || {};
    project.groups[newGid] = uniqName(`${groupName(gid)} copy`, new Set(Object.values(project.groups)));
  }
  const newImages = [];
  const copies = sel.map((e) => {
    const copy = JSON.parse(JSON.stringify(e));
    copy.id = `el${Date.now().toString(36)}${Math.floor(Math.random() * 1e4).toString(36)}`;
    copy.name = uniqName(`${e.name} copy`, taken);
    taken.add(copy.name);
    moveEl(copy, 12, 12);
    copy.group = newGid;
    newImages.push(...duplicateSeparatorImages(copy));
    project.elements.push(copy);
    return copy;
  });
  selectedId = copies[copies.length - 1].id;
  multiSel = new Set(copies.map((c) => c.id));
  refreshPanels(); render(); scheduleCode();
  const parts = [];
  if (gid) parts.push(`group “${project.groups[newGid]}”`);
  if (newImages.length) parts.push(newImages.join(', '));
  status(`Duplicated ${copies.length} layer${copies.length === 1 ? '' : 's'}${parts.length ? ' — ' + parts.join(' · ') : ''}.`);
}
function uniqName(base, taken) {
  taken = taken || new Set(elements().map((e) => e.name));
  if (!taken.has(base)) return base;
  let n = 2;
  while (taken.has(`${base} ${n}`)) n++;
  return `${base} ${n}`;
}
function groupSelection() {
  const sel = selection();
  if (sel.length < 2) { status('Select two or more layers to group them.'); return; }
  pushHistory();
  const gid = `g${Date.now().toString(36)}`;
  project.groups = project.groups || {};
  project.groups[gid] = `Group ${Object.keys(project.groups).length + 1}`;
  for (const e of sel) e.group = gid;
  refreshPanels(); render(); scheduleCode();
}
function ungroup() {
  const sel = selection();
  const targets = sel.length ? sel : [];
  if (!targets.length) return;
  pushHistory();
  for (const e of targets) e.group = null;
  for (const gid of Object.keys(project.groups || {})) {
    if (!elements().some((e) => e.group === gid)) delete project.groups[gid];
  }
  refreshPanels(); render(); scheduleCode();
}
// the layers toolbar mirrors what the current selection can do
function syncLayersToolbar() {
  if (!$('btnDup')) return;
  const sel = selection();
  for (const id of ['btnToFront', 'btnForward', 'btnBackward', 'btnToBack', 'btnDup', 'btnDelLayers']) $(id).disabled = !sel.length;
  $('btnGroup').disabled = sel.length < 2;
  $('btnUngroup').disabled = !sel.some((e) => e.group);
  $('layersSelInfo').textContent = sel.length > 1 ? `${sel.length} selected` : sel.length ? layerLabel(sel[0]) : 'No selection';
}
{
  const mod = /Mac/i.test(navigator.platform) ? '⌘' : 'Ctrl+';
  const tools = [
    ['btnToFront', ICON.toFront, `Bring to front (${mod}Shift+])`, () => reorderSelection('front')],
    ['btnForward', ICON.forward, `Bring forward (${mod}])`, () => reorderSelection('forward')],
    ['btnBackward', ICON.backward, `Send backward (${mod}[)`, () => reorderSelection('backward')],
    ['btnToBack', ICON.toBack, `Send to back (${mod}Shift+[)`, () => reorderSelection('back')],
    ['btnDup', ICON.dup, `Duplicate (${mod}D)`, duplicateSelection],
    ['btnGroup', ICON.group, `Group (${mod}G)`, groupSelection],
    ['btnUngroup', ICON.ungroup, `Ungroup (${mod}Shift+G)`, ungroup],
    ['btnDelLayers', ICON.trash, 'Delete (Delete / Backspace)', deleteSelection],
  ];
  for (const [id, icon, title, fn] of tools) {
    const b = $(id);
    b.innerHTML = icon;
    b.title = title;
    b.setAttribute('aria-label', title);
    b.onclick = fn;
  }
}

// ---------------------------------------------------------------- new element --
// Mirror of core/kinds.js newElement() — the renderer has no require(), so the
// kind defaults come from the metadata the main process sends.
function newElement(kindId, patch = {}) {
  const k = kindById(kindId);
  return {
    id: `el${Date.now().toString(36)}${Math.floor(Math.random() * 1e4).toString(36)}`,
    kind: kindId,
    name: k ? k.label : kindId,
    x: 0, y: 0,
    // a component added from the menu starts in Normal only; AOD is opt-in
    // (presets too — Show in / Shift+B opts the selection into AOD)
    show: 'normal',
    visible: true, locked: false, group: null, alpha: 255,
    ...(k ? k.defaults : {}),
    ...patch,
  };
}
async function addElement(kindId, patch = {}) {
  if (!project) return null;
  const k = kindById(kindId);
  if (!k) return null;
  pushHistory();
  const e = newElement(kindId, patch);
  e.name = uniqName(k.label, new Set(elements().map((x) => x.name)));
  const d = dev();
  const n = elements().length;
  // stagger so successive widgets do not stack exactly
  if (kindId === 'IMG_POINTER') {
    e.centerX = Math.round(d.w / 2);
    e.centerY = Math.round(d.h / 2);
  } else if (CENTER_KINDS.has(kindId)) {
    e.centerX = Math.round(d.w / 2) + (n % 3) * 10;
    e.centerY = Math.round(d.h / 2) + (n % 4) * 10;
  } else {
    e.x = Math.round(d.w / 4) + (n % 3) * 12;
    e.y = Math.round(d.h / 3) + (n % 5) * 14;
  }
  project.elements.push(e);
  selectedId = e.id;
  multiSel = new Set([e.id]);
  // digit-driven widgets get a usable set straight away
  if (kindId === 'IMG_TIME' || kindId === 'IMG_DATE' || kindId === 'TEXT_IMG' || kindId === 'IMG_LEVEL' || kindId === 'IMG_PROGRESS' || kindId === 'IMG_WEEK') {
    await attachDigitSet(e);
  }
  refreshPanels(); render(); scheduleCode();
  return e;
}
async function attachDigitSet(e) {
  try {
    if (labelKind(e)) {
      rememberGlyphStyle(e, 40);
      e.images = await genLabelSet(e, labelKind(e));
      if (extraLanguages().length) await regenLanguageSets(e);
    } else {
      const prefix = nextDigitPrefix();
      const names = await genGlyphImages('0123456789'.split('').map((c, i) => ({ tag: String(i), char: c })), { prefix });
      if (e.kind === 'IMG_LEVEL' || e.kind === 'IMG_PROGRESS') e.images = names.slice(0, 10);
      else e.images = names;
      // remember what the set was drawn with, so Properties shows the real values
      rememberGlyphStyle(e, +glyphOpts.size);
    }
  } catch (err) {
    status('Could not generate a digit set: ' + (err.message || err), true);
  }
}
// -------------------------------------------------------------------- menus --
let componentsOpen = false, presetsOpen = false, glyphsOpen = false;
function toggleComponents(open) {
  componentsOpen = open == null ? !componentsOpen : open;
  $('componentsMenu').hidden = !componentsOpen;
  $('btnComponents').classList.toggle('on', componentsOpen);
  if (componentsOpen) openSearchMenu('components');
}
function togglePresets(open) {
  presetsOpen = open == null ? !presetsOpen : open;
  $('presetsMenu').hidden = !presetsOpen;
  $('btnPresets').classList.toggle('on', presetsOpen);
  if (presetsOpen) openSearchMenu('presets');
}
// a menu with a search box: the list under it scrolls, group titles hide when nothing in them matches
function filterMenu(listId, emptyId, text) {
  const q = text.trim().toLowerCase();
  const list = $(listId);
  let title = null, shown = 0, any = false;
  const flush = () => { if (title) title.hidden = !shown; };
  for (const n of list.children) {
    if (n.classList.contains('pm-title')) { flush(); title = n; shown = 0; continue; }
    const hit = !q || n.textContent.toLowerCase().includes(q);
    n.hidden = !hit;
    if (hit) { shown++; any = true; }
  }
  flush();
  $(emptyId).hidden = any;
}
function buildSearchMenu(menu, prefix, placeholder, close) {
  menu.classList.add('searchable');
  menu.innerHTML = `<input id="${prefix}Search" class="pm-search" type="search" placeholder="${placeholder}" autocomplete="off" spellcheck="false"><div id="${prefix}List" class="pm-list"></div><div id="${prefix}Empty" class="pm-empty" hidden>Nothing matches.</div>`;
  const search = $(`${prefix}Search`), list = $(`${prefix}List`);
  search.oninput = (ev) => filterMenu(`${prefix}List`, `${prefix}Empty`, ev.target.value);
  search.onkeydown = (ev) => {
    if (ev.key === 'Escape') close();
    if (ev.key === 'Enter') { const b = list.querySelector('button:not([hidden])'); if (b) b.click(); }
  };
  return list;
}
function openSearchMenu(prefix) {
  const q = $(`${prefix}Search`);
  if (q) { q.value = ''; filterMenu(`${prefix}List`, `${prefix}Empty`, ''); q.focus(); }
}
function toggleGlyphs(open) { glyphsOpen = open == null ? !glyphsOpen : open; $('glyphsMenu').hidden = !glyphsOpen; $('btnGlyphs').classList.toggle('on', glyphsOpen); }
document.addEventListener('click', (e) => {
  if (componentsOpen && !e.target.closest('#btnComponents') && !e.target.closest('#componentsMenu')) toggleComponents(false);
  if (presetsOpen && !e.target.closest('#btnPresets') && !e.target.closest('#presetsMenu')) togglePresets(false);
  if (glyphsOpen && !e.target.closest('#btnGlyphs') && !e.target.closest('#glyphsMenu')) toggleGlyphs(false);
});
function buildComponentsMenu() {
  const m = buildSearchMenu($('componentsMenu'), 'components', 'Search widgets…', () => toggleComponents(false));
  let group = null;
  for (const k of KINDS) {
    if (k.group !== group) {
      group = k.group;
      const t = document.createElement('div');
      t.className = 'pm-title'; t.textContent = group;
      m.appendChild(t);
    }
    const b = document.createElement('button');
    b.type = 'button';
    const nm = document.createElement('span');
    nm.textContent = k.label;
    const sub = document.createElement('span');
    sub.className = 'pm-sub'; sub.textContent = `hmUI.${k.id}`;
    b.appendChild(nm); b.appendChild(sub);
    b.onclick = () => { toggleComponents(false); addElement(k.id); };
    m.appendChild(b);
  }
}
$('btnComponents').onclick = (e) => { e.stopPropagation(); toggleComponents(); };
$('btnPresets').onclick = (e) => { e.stopPropagation(); togglePresets(); };
$('btnGlyphs').onclick = (e) => { e.stopPropagation(); toggleGlyphs(); };

// glyph helpers ------------------------------------------------------------
// Weekday / month names, drawn with the layer's own glyph style. The seven (or
// twelve) images share one cell — as wide as the widest name, as tall as the
// tallest accent — with each name placed by the layer's label alignment, so
// switching days never makes the label jump. A layer that owns its set
// redraws it in place; otherwise it gets a set of its own (week2_w1.png …).
// `code` (a Zepp language code) draws the same set in another language of the project: the names come from the Translations
// table (or the built-in ones), the style is the layer's own, and the files are `<prefix>_<lang>_<w|m><n>.png`
async function genLabelSet(e, kind, code = null) {
  const el = e || { kind: kind === 'week' ? 'IMG_WEEK' : 'IMG_DATE', isCharacter: kind === 'month' };
  const t = kind === 'week' ? 'w' : 'm';
  let labels = kind === 'week' ? weekNames(el) : monthNames(el);
  let pre = ownLabelPrefix(el, kind) || nextLabelPrefix(kind);
  let key = '';
  if (code) {
    labels = localeNames(kind, code, el.labelForm || 'short').map((n) => applyLabelCase(n, labelCaseOf(el)));
    const m = LABEL_FILE_RE[kind].exec((el.images || [])[0] || '');
    if (m) pre = m[1];
    key = '_' + String(code).replace(/[^A-Za-z0-9]+/g, '_');
  }
  const st = glyphStyle(el);
  return genGlyphImages(labels.map((l, i) => ({ tag: `${t}${i + 1}${key}`, char: l, name: `${pre}${key}_${t}${i + 1}.png` })), {
    prefix: pre, mono: true, replace: true, size: st.size, family: st.font, weight: st.weight,
    variations: st.variations, style: st, align: el.labelAlign || 'center', metricsRef: labelMetrics(el),
  });
}
// A name with its accents folded (SÂM = SAM, ȚARĂ = TARA) through the fallback table, upper case: how names are compared
function foldName(s) {
  return [...String(s)].map((ch) => {
    if (ch.codePointAt(0) <= 0x7e || !/\p{L}/u.test(ch)) return ch;
    return plainLetterOf(ch) || ch;
  }).join('').normalize('NFD').replace(/\p{M}/gu, '').toLocaleUpperCase();
}
// The pictures a face brought along cannot be redrawn: there is no font behind them. For another language a name that reads the
// same as one of the face's own pictures (accents ignored, SAM = SÂM) takes that picture; every other name is drawn with a
// fallback font sized and coloured to match what the face's letters look like (their height and colour are measured from the
// pictures). `reuseReport` says how many names were reused and how many drawn.
let reuseReport = [];
const importedLabels = (e) => glyphStyle(e).font === IMPORTED_FONT || !glyphSpecForLayer(e);
// the letters of a picture set: the typical ink height and the colour of the strokes
function importedLook(e) {
  const heights = []; const sum = [0, 0, 0]; let weight = 0;
  for (const name of (e.images || []).filter(Boolean)) {
    const im = imgFor(name);
    if (!im || !im.naturalWidth) continue;
    const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
    const g = c.getContext('2d'); g.drawImage(im, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let top = c.height, bot = -1;
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
      const a = d[(y * c.width + x) * 4 + 3];
      if (a < 128) continue;
      if (y < top) top = y; if (y > bot) bot = y;
      sum[0] += d[(y * c.width + x) * 4] * a; sum[1] += d[(y * c.width + x) * 4 + 1] * a; sum[2] += d[(y * c.width + x) * 4 + 2] * a; weight += a;
    }
    if (bot >= top) heights.push(bot - top + 1);
  }
  heights.sort((a, b) => a - b);
  const inkH = heights.length ? heights[heights.length >> 1] : 24;
  const hex = (v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0');
  const color = weight ? `#${hex(sum[0] / weight)}${hex(sum[1] / weight)}${hex(sum[2] / weight)}` : '#ffffff';
  return { inkH, color };
}
// The font that draws the names a face's own pictures cannot give: the project's
// Glyph font when it is one of the bundled or imported typefaces (the detector
// sets it to the original face's font), otherwise Open Sans Bold, a plain sans
// that carries every Latin accent.
const FALLBACK_LABEL_FONT = 'Open Sans';
function fallbackFontFor(e) {
  const own = e && e.labelFont;
  if (own && fontFamilies().includes(own)) return own;
  return project.font && fontFamilies().includes(project.font) ? project.font : FALLBACK_LABEL_FONT;
}
// true when this component (or the project) has a font chosen on purpose
function fontChosenFor(e) {
  return !!(e && e.labelFont && fontFamilies().includes(e.labelFont)) || projectFontChosen();
}
// true when the project font was picked on purpose (by the user or the font
// detector), not the default that fresh faces start with
function projectFontChosen() {
  return !!(project && project.font && (project.fontChosen || project.font !== DEFAULT_GLYPH_FONT));
}
async function reuseLabelSet(e, kind, code) {
  const form = e.labelForm || 'short', imgs = e.images || [];
  const have = localeNames(kind, languageOf(e), form).map(foldName);
  const names = localeNames(kind, code, form).map((n) => applyLabelCase(n, labelCaseOf(e)));
  const want = names.map(foldName);
  const out = imgs.slice(), todo = [];
  for (let i = 0; i < imgs.length; i++) {
    const j = have.indexOf(want[i]);
    if (j >= 0 && imgs[j]) out[i] = imgs[j]; else todo.push(i);
  }
  if (todo.length) {
    const look = importedLook(e), fam = fallbackFontFor(e), t = kind === 'week' ? 'w' : 'm';

    const size = Math.max(10, Math.min(200, Math.round(look.inkH / 0.72)));   // a capital is about 72% of the font size
    const key = '_' + String(code).replace(/[^A-Za-z0-9]+/g, '_'), pre = `${kind}${String(e.id || '').slice(-4)}`;
    const drawn = await genGlyphImages(todo.map((i) => ({ tag: `${t}${i + 1}${key}`, char: names[i], name: `${pre}${key}_${t}${i + 1}.png` })), {
      prefix: pre, mono: true, replace: true, size, family: fam, weight: 700, style: { fill: 'solid', color: look.color, size },
      align: e.labelAlign || 'center', metricsRef: labelMetrics(e),
    });
    todo.forEach((i, k) => { out[i] = drawn[k]; });
  }
  reuseReport.push({ layer: e.name || (kind === 'week' ? 'Weekday' : 'Month'), code, reused: imgs.length - todo.length, drawn: todo.length, total: imgs.length, font: todo.length ? fallbackFontFor(e) : '', intentional: fontChosenFor(e) });
  return out;
}
// the weekday / month pictures of a layer in every other language of the project (e.sets)
async function regenLanguageSets(e) {
  const kind = labelKind(e);
  if (!kind || !(e.images || []).length) return;
  const langs = extraLanguages();
  if (!langs.length) { delete e.sets; return; }
  const imported = importedLabels(e);
  const sets = {};
  for (const c of langs) sets[c] = imported ? await reuseLabelSet(e, kind, c) : await genLabelSet(e, kind, c);
  e.sets = sets;
}
// A separator (colon.png, degree.png …) drawn with the digits' style and in
// their exact cell: same font size, same cell height, same baseline. Placed at
// the digits' Y it sits where the typeface puts it — no guessed offsets.
async function genUnit(tag, char, { style = null } = {}) {
  const st = style || digitStyleOf([]);
  const names = await genGlyphImages([{ tag, char, name: `${tag.replace(/[^\w\-]+/g, '_')}.png` }], {
    mono: false, size: st.size, family: st.font, weight: st.weight, variations: st.variations,
    style: st, metricsRef: DIGIT_METRICS,
  });
  return names[0];
}
async function ensureDigitNames() {
  const existing = project.images.filter((i) => /^font_\d+_\d+\.png$/.test(i.name));
  const byTag = new Map();
  for (const i of existing) {
    const m = /^font_(\d+)_(\d+)\.png$/.exec(i.name);
    byTag.set(m[2], i.name);
  }
  if (byTag.size === 10) return Array.from({ length: 10 }, (_, i) => byTag.get(String(i)));
  const prefix = nextDigitPrefix();
  return genGlyphImages('0123456789'.split('').map((c, i) => ({ tag: String(i), char: c })), { prefix });
}
async function ensureHands() {
  const specs = [
    ['hour_hand.png', 16, 150, '#ffffff'],
    ['minute_hand.png', 12, 210, '#ffffff'],
    ['second_hand.png', 6, 220, '#e5484d'],
  ];
  const out = {};
  for (const [name, w, h, color] of specs) {
    if (imgMeta(name)) { out[name] = name; continue; }
    const c = drawHandCanvas(w, h, h - 10, color, w);
    addProjectImage(name, c, { replace: false });
    out[name] = name;
  }
  await loadAllImages();
  return out;
}
async function ensureDial() {
  if (imgMeta('dial.png')) return 'dial.png';
  const d = dev();
  const size = Math.round(Math.min(d.w, d.h) * 0.86);
  const c = document.createElement('canvas');
  c.width = size; c.height = size;
  const g = c.getContext('2d');
  const cx = size / 2, cy = size / 2;
  g.strokeStyle = '#ffffff'; g.lineWidth = 2;
  g.beginPath(); g.arc(cx, cy, size / 2 - 2, 0, Math.PI * 2); g.stroke();
  for (let i = 0; i < 12; i++) {
    const a = (i * 30 - 90) * Math.PI / 180;
    const r1 = size / 2 - 4, r2 = size / 2 - (i % 3 === 0 ? 18 : 11);
    g.lineWidth = i % 3 === 0 ? 4 : 2;
    g.beginPath();
    g.moveTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
    g.lineTo(cx + Math.cos(a) * r2, cy + Math.sin(a) * r2);
    g.stroke();
  }
  addProjectImage('dial.png', c, { replace: false });
  await loadAllImages();
  return 'dial.png';
}

// build the Glyphs menu ----------------------------------------------------
function glyphMenuItem(m, label, sub, fn) {
  const b = document.createElement('button');
  b.type = 'button';
  const nm = document.createElement('span'); nm.textContent = label;
  b.appendChild(nm);
  if (sub) { const s = document.createElement('span'); s.className = 'pm-sub'; s.textContent = sub; b.appendChild(s); }
  b.onclick = async () => { toggleGlyphs(false); try { await fn(); } catch (e) { status(String(e.message || e), true); } };
  m.appendChild(b);
}
function buildGlyphsMenu() {
  const m = $('glyphsMenu');
  m.innerHTML = '';
  glyphMenuItem(m, 'Font library & glyphs…', `${BUNDLED_FONTS.length} bundled · ${customFonts.length} imported`, async () => {
    openFontModal();
  });
  glyphMenuItem(m, 'Digit set 0-9', `the selected layer, else a loose set`, async () => {
    const t = selection().find((x) => x.kind === 'IMG_TIME' || x.kind === 'TEXT_IMG' || x.kind === 'IMG_DATE' || x.kind === 'IMG_LEVEL' || x.kind === 'IMG_PROGRESS');
    const prefix = nextDigitPrefix();
    const names = await genGlyphImages('0123456789'.split('').map((c, i) => ({ tag: String(i), char: c, name: `${prefix}_${i}.png` })),
      { prefix, replace: true });
    if (t) {
      pushHistory();
      t.images = names.slice(0, 10);
      rememberGlyphStyle(t, +glyphOpts.size);
      selectedId = t.id; multiSel = new Set([t.id]);
      status(`Generated the 0-9 set of “${t.name}” from ${glyphFont}.`);
    } else {
      status(`Generated ${names.length} loose digit images from ${glyphFont} — pick them under a layer's Images.`);
    }
    refreshPanels(); render(); scheduleCode();
  });
  glyphMenuItem(m, 'Weekday set', 'the selected layer, else a loose set', async () => {
    const t = selection().find((x) => x.kind === 'IMG_WEEK');
    const names = await genLabelSet(t || null, 'week');
    if (t) {
      pushHistory();
      t.images = names;
      rememberGlyphStyle(t, 40);
      selectedId = t.id; multiSel = new Set([t.id]);
      status(`Generated “${t.name}”'s ${names.length} weekday images (${languageOf(t)}).`);
    } else {
      status(`Generated the ${names.length} loose weekday images (${projectLanguage()}).`);
    }
    refreshPanels(); render(); scheduleCode();
  });
  glyphMenuItem(m, 'Separators (: . % - ° /)', 'one image each', async () => {
    const entries = [['colon', ':'], ['dot', '.'], ['percent', '%'], ['negative', '-'], ['degree', '°'], ['slash', '/']];
    // in the style of the selected digit layer, so they match it out of the box
    const src = selection().find((x) => DIGIT_SET_KINDS.has(x.kind) && (x.images || []).length);
    const style = src ? glyphStyle(src) : null;
    for (const [tag, ch] of entries) await genUnit(tag, ch, { style });
    status('Generated the separator images (colon, dot, percent, negative, degree, slash).'); refreshPanels();
  });
  glyphMenuItem(m, 'Analog hands', 'hour / minute / second', async () => {
    await ensureHands(); status('Generated hour/minute/second hand images.'); refreshPanels();
  });
  glyphMenuItem(m, 'Analog dial', 'ticks + rim', async () => {
    await ensureDial(); status('Generated dial.png.'); refreshPanels();
  });
}

// ------------------------------------------------------------------ presets --
const PRESETS = [
  { group: 'Canvas' },
  { id: 'bg', label: 'Black background', sub: 'full-screen fill' },
  { group: 'Living backgrounds' },
  { id: 'loop:lamp', label: 'Lava lamp', sub: 'wax rising in a glass lamp' },
  { id: 'loop:fire', label: 'Fireplace', sub: 'flames behind the logs, sparks' },
  { id: 'loop:blob', label: 'Blob', sub: 'a soft shape that changes colour' },
  { id: 'loop:snow', label: 'Snowfall', sub: 'a cabin in the snow, every flake by chance' },
  { id: 'loop:rain', label: 'Rain', sub: 'an old street at night, splashes' },
  { id: 'loop:own', label: 'Own clip…', sub: 'a short video, GIF or .loop file' },
  { group: 'Time' },
  { id: 'clock', label: 'Digital clock', sub: 'hour : minute' },
  { id: 'clocksec', label: 'Digital clock + seconds', sub: 'hh:mm:ss' },
  { id: 'blinkcolon', label: 'Blinking colon', sub: 'flashes every 500 ms · Blink on / off' },
  { id: 'analog', label: 'Analog clock', sub: 'dial + hands' },
  { id: 'smoothsec', label: 'Smooth second hand', sub: 'a hand the watch turns by itself, no ticking · adds code' },
  { id: 'weekday', label: 'Weekday', sub: 'MON…SUN images' },
  { id: 'day', label: 'Day of month', sub: 'IMG_DATE' },
  { id: 'month', label: 'Month', sub: 'IMG_DATE' },
  { group: 'Data' },
  { id: 'steps', label: 'Steps', sub: 'TEXT_IMG' },
  { id: 'hr', label: 'Heart rate', sub: 'bpm' },
  { id: 'cal', label: 'Calories', sub: 'kcal' },
  { id: 'battery', label: 'Battery', sub: '%' },
  { id: 'temp', label: 'Temperature', sub: '° + minus' },
  { id: 'distance', label: 'Distance', sub: 'km with dot' },
  { id: 'spo2', label: 'Blood oxygen', sub: '%' },
  { id: 'stress', label: 'Stress', sub: 'score' },
  { id: 'weather', label: 'Weather icon', sub: '29-icon level' },
  { group: 'Progress & shapes' },
  { id: 'arcprogress', label: 'Step progress arc', sub: 'ARC_PROGRESS' },
  { id: 'bar', label: 'Progress bar', sub: 'linear, follows a reading' },
  { id: 'sleepchart', label: 'Sleep chart', sub: 'last night, by stage' },
  { id: 'paichart', label: 'PAI chart', sub: 'last 7 days, daily bars' },
  { id: 'polyline', label: 'Line chart', sub: 'heart rate / sleep, gradient' },
  { id: 'editslot', label: 'Complication slot', sub: 'the wearer picks what it shows' },
  { id: 'editbackdrop', label: 'Watch placeholder (Edit screen)', sub: 'the face, dimmed, behind the complications · apply again to refresh' },
  { id: 'level', label: 'Battery image level', sub: 'IMG_LEVEL' },
  { id: 'canvas', label: 'Canvas', sub: 'CANVAS — your code draws on it by its code handle' },
  { id: 'rect', label: 'Filled rectangle', sub: 'FILL_RECT' },
  { id: 'stroke', label: 'Stroked rectangle', sub: 'STROKE_RECT' },
  { id: 'circle', label: 'Circle', sub: 'CIRCLE' },
  { id: 'arc', label: 'Arc', sub: 'ARC' },
  { group: 'Text & misc' },
  { id: 'text', label: 'Text', sub: 'TEXT widget' },
  { id: 'datatext', label: 'Any reading as images', sub: 'TEXT_IMG' },
  { id: 'sun', label: 'Sun time (SUN_CURRENT)', sub: 'one reading; some watches keep it on a sun event that has passed' },
  { id: 'suntimes', label: 'Next sunrise / sunset (swapped by time)', sub: 'SUN_RISE and SUN_SET in one place, the next one shown' },
  { id: 'status', label: 'Bluetooth status', sub: 'IMG_STATUS' },
  { id: 'click', label: 'Tap shortcut', sub: 'IMG_CLICK' },
  { id: 'tap', label: 'Tap zone', sub: 'opens a screen / cycles variants' },
];
function buildPresetsMenu() {
  const m = buildSearchMenu($('presetsMenu'), 'presets', 'Search presets…', () => togglePresets(false));
  for (const p of PRESETS) {
    if (p.group) {
      const t = document.createElement('div');
      t.className = 'pm-title'; t.textContent = p.group;
      m.appendChild(t);
      continue;
    }
    const b = document.createElement('button');
    b.type = 'button';
    const nm = document.createElement('span'); nm.textContent = p.label;
    b.appendChild(nm);
    if (p.sub) { const s = document.createElement('span'); s.className = 'pm-sub'; s.textContent = p.sub; b.appendChild(s); }
    b.onclick = async () => {
      togglePresets(false);
      try { await applyPreset(p.id); } catch (e) { status(String(e.message || e), true); }
    };
    m.appendChild(b);
  }
}
async function addPresetElement(kindId, patch) {
  const before = project.elements.length;
  const e = await addElement(kindId, patch);
  // addElement pushed history + refreshed; keep it silent for composite presets
  return e;
}
// The customise screen shows only the complications and the edit masks, so the
// wearer edits them over black. This puts the face itself behind them, dimmed: the
// normal face (reference time, without the slots and the layers of their choices,
// which stay live) drawn at low opacity on black, as an Edit-only background
// picture (exported as WATCHFACE_EDIT_MASK). Applying it again redraws it from
// the current face; the opacity is the picture's, so the layer's Alpha can
// darken it further.
const EDIT_BACKDROP_FILE = 'edit_backdrop.png';
async function editBackdropPreset(opacity = 0.3) {
  const d = dev();
  pushHistory();
  let face;
  backdropRender = true;
  try { face = composePreviewCanvas(); } finally { backdropRender = false; }
  const cv = document.createElement('canvas');
  cv.width = d.w; cv.height = d.h;
  const c = cv.getContext('2d');
  c.fillStyle = '#000000'; c.fillRect(0, 0, d.w, d.h);
  c.globalAlpha = opacity;
  c.drawImage(face, 0, 0);
  const { name } = addProjectImage(EDIT_BACKDROP_FILE, cv);
  let e = elements().find((x) => x.editBackdrop);
  const fresh = !e;
  if (!e) {
    e = newElement('IMG', { src: name, show: 'edit', x: 0, y: 0, w: d.w, h: d.h, name: 'Watch placeholder', locked: true, editBackdrop: true });
    project.elements.unshift(e);   // the very back
  } else e.src = name;
  await loadAllImages();
  selectedId = e.id; multiSel = new Set([e.id]);
  setPreviewMode('edit');
  status(fresh
    ? `Added a watch placeholder: the face at ${Math.round(opacity * 100)}% behind the complications, shown only on the customise screen. Apply the preset again after changing the face to refresh it.`
    : 'Watch placeholder redrawn from the current face.');
  setDirty(true); refreshPanels(); render(); scheduleCode();
}
async function applyPreset(id) {
  if (!project) return;
  if (id === 'loop:own') return pickLoopFile();
  if (id.startsWith('loop:')) return loopPreset(id.slice(5));
  const d = dev();
  const cx = Math.round(d.w / 2), cy = Math.round(d.h / 2);
  switch (id) {
    case 'bg': {
      pushHistory();
      const e = newElement('FILL_RECT', { x: 0, y: 0, w: d.w, h: d.h, color: '#000000', radius: 0, name: 'Background', locked: true, show: 'normal' });
      project.elements.unshift(e);
      status('Added a black background (locked).');
      break;
    }
    case 'clock': return clockPreset(false);
    case 'clocksec': return clockPreset(true);
    case 'blinkcolon': return blinkColonPreset();
    case 'analog': return analogPreset();
    case 'smoothsec': return smoothSecondPreset();
    case 'weekday': return weekdayPreset();
    case 'day':
    case 'month': {
      pushHistory();
      const digits = await ensureDigitNames();
      const e = newElement('IMG_DATE', { part: id, images: digits, zero: 0, show: 'normal', x: cx - 30, y: cy, name: id === 'month' ? 'Month' : 'Day' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      // beside a weekday: the weekday's style (font, size, colour) and its Y, right after it. Date pictures share one cell and
      // baseline (DATE_METRICS), so the day lands on the weekday's line in any font instead of a pixel or more off
      // after the last layer of a date row already on the face (weekday, day …): its style, its line, a gap measured on the ink
      const row = elements().filter((x) => x !== e && x.glyph && (x.kind === 'IMG_WEEK' || x.kind === 'IMG_DATE'));
      const tail = row.sort((p, q) => (+p.x || 0) - (+q.x || 0)).pop();
      if (tail) {
        e.glyph = { ...tail.glyph };
        // weekday names right-aligned in their cell: every name then ends where the day starts, one gap for all seven days
        if (tail.kind === 'IMG_WEEK' && tail.labelAlign !== 'right') { tail.labelAlign = 'right'; await regenerateGlyphs(tail); }
        await regenerateGlyphs(e);
        await loadAllImages();
        placeBeside(e, tail, 'after');
        refreshPanels(); render(); scheduleCode();
      }
      break;
    }
    case 'steps': return dataTextPreset('STEP', 'Steps', null);
    case 'hr': return dataTextPreset('HEART', 'Heart rate', ['bpm', 'bpm']);
    case 'cal': return dataTextPreset('CAL', 'Calories', null);
    case 'battery': return dataTextPreset('BATTERY', 'Battery', ['percent', '%']);
    case 'temp': return dataTextPreset('WEATHER_CURRENT', 'Temperature', ['degree', '°'], ['negative', '-']);
    case 'distance': return dataTextPreset('DISTANCE', 'Distance', null, null, true);
    case 'spo2': return dataTextPreset('SPO2', 'Blood oxygen', ['percent', '%']);
    case 'stress': return dataTextPreset('STRESS', 'Stress', null);
    case 'weather': {
      pushHistory();
      const names = weatherNamesIfAny();
      const e = newElement('IMG_LEVEL', { dataType: 'WEATHER', images: names, show: 'normal', x: cx - 40, y: cy, w: 0, h: 0, name: 'Weather icon' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      if (!names.length) status('Weather icon added — assign the 29 weather images in Properties (Images…).', true);
      break;
    }
    case 'arcprogress': {
      pushHistory();
      const e = newElement('ARC_PROGRESS', { dataType: 'STEP', show: 'normal', centerX: cx, centerY: cy, radius: Math.round(Math.min(d.w, d.h) * 0.32), startAngle: -220, endAngle: 40, lineWidth: 14, color: '#34e073', name: 'Step arc' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'level': {
      pushHistory();
      const digits = await ensureDigitNames();
      const e = newElement('IMG_LEVEL', { dataType: 'BATTERY', images: digits, show: 'normal', w: 0, h: 0, x: cx - 40, y: cy, name: 'Battery level' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'canvas': await addElement('CANVAS', { x: 0, y: 0, w: d.w, h: d.h, show: 'normal', handle: 'canvas' }); break;
    case 'rect': await addElement('FILL_RECT', { x: cx - 90, y: cy - 30, w: 180, h: 60, color: '#101522', radius: 14, show: 'normal' }); break;
    case 'stroke': await addElement('STROKE_RECT', { x: cx - 90, y: cy - 30, w: 180, h: 60, color: '#5b8cff', radius: 14, lineWidth: 3, show: 'normal' }); break;
    case 'circle': await addElement('CIRCLE', { centerX: cx, centerY: cy, radius: 70, color: '#5b8cff', show: 'normal' }); break;
    case 'arc': await addElement('ARC', { x: cx - 100, y: cy - 100, w: 200, h: 200, radius: 90, startAngle: -90, endAngle: 90, lineWidth: 12, color: '#34e073', show: 'normal' }); break;
    case 'text': await addElement('TEXT', { text: 'MONDAY', size: 32, x: cx - 90, y: cy - 20, w: 180, h: 40, color: '#ffffff', alignH: 'CENTER_H', alignV: 'CENTER_V', show: 'normal' }); break;
    case 'datatext': return dataTextPreset('STEP', 'Reading', null);
    case 'sun': return sunPreset();
    case 'suntimes': return sunTimesPreset();
    case 'status': {
      pushHistory();
      const e = newElement('IMG_STATUS', { status: 'DISCONNECT', show: 'normal', x: 40, y: 40, w: 0, h: 0, name: 'Bluetooth off icon' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'click': {
      pushHistory();
      const e = newElement('IMG_CLICK', { dataType: 'OUTDOOR_RUNNING', show: 'normal', x: cx - 20, y: cy + 90, w: 40, h: 40, name: 'Run shortcut' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'editbackdrop': return editBackdropPreset();
    case 'editslot': {
      pushHistory();
      const nextId = Math.max(0, ...elements().filter((x) => x.kind === 'EDIT_SLOT').map((x) => +x.editId || 0)) + 1;
      const e = newElement('EDIT_SLOT', { show: 'normal', editId: nextId, x: cx - 40, y: cy - 20, w: 80, h: 40, name: `Complication ${nextId}`, defaultType: 'STEP', optionalTypes: [{ type: 'STEP', preview: '' }, { type: 'HEART', preview: '' }] });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'polyline': {
      pushHistory();
      const e = newElement('POLYLINE', { show: 'normal', x: cx - 100, y: cy + 40, w: 200, h: 80, name: 'Heart-rate chart' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'sleepchart': {
      pushHistory();
      const e = newElement('SLEEP_CHART', { show: 'normal', x: cx - 108, y: cy + 60, w: 215, h: 69, name: 'Sleep chart' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'paichart': {
      pushHistory();
      const e = newElement('PAI_CHART', { show: 'normal', x: cx - 108, y: cy + 60, w: 215, h: 80, name: 'PAI chart' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'bar': {
      pushHistory();
      const e = newElement('BAR', { dataType: 'BATTERY', show: 'normal', x: cx - 80, y: cy + 100, length: 160, lineWidth: 12, rounded: true, color: '#34e073', name: 'Battery bar' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    case 'tap': {
      pushHistory();
      const hasVariants = elements().some((x) => variantList(x));
      const e = newElement('TAP', { action: hasVariants ? 'variant' : 'app', appUrl: hasVariants ? '' : 'ScheduleCalScreen', show: 'normal', x: cx - 60, y: 20, w: 120, h: 50, name: hasVariants ? 'Tap: next variant' : 'Tap: open screen' });
      project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
      break;
    }
    default: break;
  }
  refreshPanels(); render(); scheduleCode();
}
function weatherNamesIfAny() {
  const out = [];
  for (let i = 0; i < 29; i++) {
    const m = project.images.find((x) => new RegExp(`(^|[^0-9])0*${i}(\\D|$)`).test(x.name) && /weather|icon|w_/i.test(x.name));
    if (!m) return [];
    out.push(m.name);
  }
  return out;
}
// Put layers in one named group (a name already taken gets a number).
function groupElements(els, name) {
  const gid = `g${Date.now().toString(36)}${Math.floor(Math.random() * 1000).toString(36)}`;
  project.groups = project.groups || {};
  const taken = new Set(Object.values(project.groups));
  let n = name, i = 2;
  while (taken.has(n)) n = `${name} ${i++}`;
  project.groups[gid] = n;
  for (const e of els) e.group = gid;
  return gid;
}
// The next sunrise or sunset as a time (the watch shows whichever comes next: sunset until it has passed, then sunrise),
// with a small sun-on-the-horizon icon and a colon picture drawn in the digits' own style.
// A watch shows SUN_CURRENT as the next event on paper, but on a real Bip 6 it stayed on today's sunset after sunset had passed, so the
// 'suntimes' preset gives the two plain readings instead (SUN_RISE and SUN_SET), each with its own icon, which are always right.
async function sunPreset(dataType = 'SUN_CURRENT', name = 'Sun time', arrow = null, group = true) {
  await dataTextPreset(dataType, name, null, null, false);
  const e = elements().find((x) => x.id === selectedId);
  if (!e) return;
  e.dot = await genUnit('colon', ':', { style: digitStyleOf(e.images) });
  const c = document.createElement('canvas'); c.width = 44; c.height = 34;
  const g = c.getContext('2d'); g.translate(22, 26);
  let q = g.createRadialGradient(0, -2, 1, 0, -2, 22); q.addColorStop(0, 'rgba(255,210,120,0.55)'); q.addColorStop(1, 'rgba(255,210,120,0)'); g.fillStyle = q; g.fillRect(-22, -24, 44, 26);
  g.strokeStyle = '#ffd37a'; g.lineWidth = 2; g.lineCap = 'round';
  for (let i = 0; i < 5; i++) { const a = Math.PI + (i + 0.5) * Math.PI / 5; g.beginPath(); g.moveTo(Math.cos(a) * 12, Math.sin(a) * 12); g.lineTo(Math.cos(a) * 17, Math.sin(a) * 17); g.stroke(); }
  q = g.createRadialGradient(-2, -6, 1, 0, 0, 10); q.addColorStop(0, '#fff3c0'); q.addColorStop(1, '#ffb347'); g.fillStyle = q; g.beginPath(); g.arc(0, 0, 10, Math.PI, 0); g.fill();
  g.strokeStyle = '#cfe8ff'; g.lineWidth = 2; g.beginPath(); g.moveTo(-20, 2); g.lineTo(20, 2); g.stroke();
  if (arrow) { g.strokeStyle = '#ffd37a'; g.lineWidth = 2.4; g.lineJoin = 'round'; const up = arrow === 'up'; g.beginPath(); g.moveTo(17, up ? -8 : -20); g.lineTo(17, up ? -20 : -8); g.moveTo(13, up ? -16 : -12); g.lineTo(17, up ? -21 : -7); g.lineTo(21, up ? -16 : -12); g.stroke(); }
  const icon = addProjectImage(arrow ? `sun${arrow}_icon.png` : 'sun_icon.png', c, { replace: true });
  await loadAllImages();
  const cell = imgMeta((e.images || []).find(Boolean));
  const ic = newElement('IMG', { src: icon.name, show: 'normal', w: 0, h: 0, x: (+e.x || 0) - 54, y: (+e.y || 0) + Math.round(((cell ? cell.height : 44) - 34) / 2), name: `${name} icon` });
  project.elements.push(ic);
  await loadAllImages();
  placeIcon(ic, e, Math.max(6, Math.round((cell ? cell.height : 44) * 0.15)));   // on the reading's ink middle, a measured gap before it
  if (group) groupElements([ic, e], arrow ? name : 'Sunrise / sunset');
  selectedId = e.id; multiSel = new Set([e.id, ic.id]);
  refreshPanels(); render(); scheduleCode();
  return { e, ic };
}
// The two plain readings (SUN_RISE, SUN_SET), each with its icon, in one place. The watch shows the one that is next: the sunset from
// sunrise until sunset, the sunrise otherwise (the generated code reads today's times from the weather data). See core/codegen.js.
async function sunTimesPreset() {
  pushHistory();
  const rise = await sunPreset('SUN_RISE', 'Sunrise', 'up', false);
  const set = await sunPreset('SUN_SET', 'Sunset', 'down', false);
  set.e.x = rise.e.x; set.e.y = rise.e.y; set.ic.x = rise.ic.x; set.ic.y = rise.ic.y; placeIcon(set.ic, set.e, set.ic.link ? set.ic.link.gap : 8);
  for (const l of [rise.e, rise.ic]) l.showWhen = 'sunrise';
  for (const l of [set.e, set.ic]) l.showWhen = 'sunset';
  groupElements([rise.ic, rise.e, set.ic, set.e], 'Sunrise / sunset');
  selectedId = set.e.id; multiSel = new Set([rise.e.id, rise.ic.id, set.e.id, set.ic.id]);
  refreshPanels(); render(); scheduleCode();
  status('Added the sunrise and sunset readings in one place: the watch shows the next one (sunset from sunrise until sunset, then sunrise).');
}
async function clockPreset(withSeconds) {
  pushHistory();
  const d = dev();
  const digits = await ensureDigitNames();
  const style = digitStyleOf(digits);
  const colon = await genUnit('colon', ':', { style });
  const cell = imgMeta(digits.find(Boolean));
  const cw = cell ? cell.width : 40, ch = cell ? cell.height : 60;
  const colonMeta = imgMeta(colon);
  const colonW = colonMeta ? colonMeta.width : Math.round(cw * 0.5);
  const colonH = colonMeta ? colonMeta.height : ch;
  const gap = Math.round(ch * 0.2);
  const digitW = cw * 2;
  // lay the parts out in order, then centre the whole row
  const seq = [{ t: 'hour', w: digitW }, { t: 'colon', w: colonW }, { t: 'minute', w: digitW }];
  if (withSeconds) seq.push({ t: 'colon', w: colonW }, { t: 'second', w: digitW });
  const total = seq.reduce((s, x) => s + x.w, 0) + gap * (seq.length - 1);
  let x = Math.round((d.w - total) / 2);
  const y = Math.round((d.h - ch) / 2);
  const els = [];
  let colonCount = 0;
  for (const part of seq) {
    if (part.t === 'colon') {
      colonCount++;
      els.push(newElement('IMG', { src: colon, show: 'normal', x, y: Math.round((d.h - colonH) / 2), w: 0, h: 0, name: colonCount === 1 ? 'Colon' : 'Colon 2', glyph: glyphSpecFrom(style) }));
    } else {
      els.push(newElement('IMG_TIME', { part: part.t, images: digits, zero: 1, space: 0, show: 'normal', x, y, name: part.t.charAt(0).toUpperCase() + part.t.slice(1), glyph: glyphSpecFrom(style) }));
    }
    x += part.w + gap;
  }
  // the layers panel lists the top layer first, so the parts go in last-to-first to read hour, colon, minute from top to bottom
  project.elements.push(...els.slice().reverse());
  // the colon on the digits' ink: centred vertically on them and halfway between the hour's and the minute's facing edges
  await loadAllImages();
  centreClockColons(els);
  groupElements(els, 'Clock');
  selectedId = els[0].id; multiSel = new Set(els.map((e) => e.id));
  status(`Added a digital clock from ${glyphFont} glyphs.`);
  refreshPanels(); render(); scheduleCode();
}
// A colon that flashes: an IMG_ANIM of two separator glyphs (the colon, then a blank of the same cell), played at 2 fps = 500 ms on, 500 ms off.
// It is a glyph layer, so it carries every font property (font, size, weight, fill, colour, border, shadow …) and always draws a colon;
// `blink` switches the flashing off (the export then plays only the first frame, so the colon just stays lit).
async function blinkColonPreset() {
  pushHistory();
  const d = dev();
  const digits = await ensureDigitNames();
  const style = digitStyleOf(digits);
  const on = await genUnit('colon_1', ':', { style });
  const off = await genUnit('colon_off', ' ', { style });
  const m = imgMeta(on);
  const e = newElement('IMG_ANIM', {
    frames: [on, off], fps: 2, repeat: 0, step: 1, animPrefix: 'blink_colon', blink: true,
    show: 'normal', glyph: glyphSpecFrom(style), name: 'Blinking colon',
    x: Math.round((d.w - (m ? m.width : 20)) / 2), y: Math.round((d.h - (m ? m.height : 60)) / 2),
  });
  project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
  // with an hour and a minute on the face: between them, centred vertically on the digits' ink
  const hr = elements().find((x) => x.kind === 'IMG_TIME' && x.part === 'hour'), mi = elements().find((x) => x.kind === 'IMG_TIME' && x.part === 'minute');
  if (hr && mi) { await loadAllImages(); placeBetween(e, hr, mi); }
  status(`Added a blinking colon (${style.font}): flashes every 500 ms; turn Blink off in Properties to keep it lit.`);
  refreshPanels(); render(); scheduleCode();
}
async function analogPreset() {
  pushHistory();
  const d = dev();
  const hands = await ensureHands();
  const dial = await ensureDial();
  const e = newElement('TIME_POINTER', {
    centerX: Math.round(d.w / 2), centerY: Math.round(d.h / 2),
    hour: hands['hour_hand.png'], minute: hands['minute_hand.png'], second: hands['second_hand.png'],
    cover: dial,
    name: 'Analog clock',
  });
  e.show = 'normal';
  // pivots sit at the tail of each hand image
  for (const [key, file] of [['hour', 'hour_hand.png'], ['minute', 'minute_hand.png'], ['second', 'second_hand.png']]) {
    const m = imgMeta(file);
    e[`${key}PivotX`] = m ? Math.round(m.width / 2) : 0;
    e[`${key}PivotY`] = m ? m.height - 10 : 0;
  }
  project.elements.push(e);
  selectedId = e.id; multiSel = new Set([e.id]);
  status('Added an analog clock (hands + dial).');
  refreshPanels(); render(); scheduleCode();
}
// Smooth second hand: one full-screen picture (the hand drawn from the dial centre, so its pivot is the screen centre however the watch counts
// it) and a block of code that starts the watch's own angle animation (setProperty(prop.ANIM, {anim_steps: [{anim_prop: prop.ANGLE ...}]})).
// Measured on a Bip 6: the hand sweeps smoothly; the pivot must be written to the export (centerX / centerY on the layer), or the hand wanders.
// The Zepp docs list only X, Y, W, H and ALPHA as animatable, so this is undocumented behaviour: the code falls back to one step a second.
const SMOOTH_SEC_BEGIN = '// <smooth-second-hand>', SMOOTH_SEC_END = '// </smooth-second-hand>';
const SMOOTH_SEC_CODE = `${SMOOTH_SEC_BEGIN}
// Generated by the "Smooth second hand" preset: the watch turns the hand (anim_steps on prop.ANGLE). Each animation runs from the current angle
// to the next SPAN mark (60 s: the end of the minute; its length is exactly the time left) and the next one starts just after it, from the real time, so the hand can
// never run more than a few seconds off. The running animation is stopped (ANIM_STATUS) before another starts and when the screen goes off:
// two animations on one hand fight each other (measured on a Bip 6: the hand jumped back a few seconds, and after wake-up it showed a stale angle).
// If the animation is refused, the hand moves once a second instead. Do not edit between the markers; apply the preset again to refresh.
{
  const G = globalThis, SPAN = 60000;     // 10000 was the length that worked on a Bip 6; 60000 is being compared (one restart a minute)
  let aid = null;
  const kill = () => {
    try { if (aid != null && W.smoothsec && ui.anim_status) W.smoothsec.setProperty(ui.prop.ANIM_STATUS, { anim_id: aid, anim_status: ui.anim_status.STOP }); } catch (e) {}
    aid = null;
  };
  const turn = () => {
    const h = W.smoothsec; if (!h) return 1000;
    const d = new Date(), ms = d.getSeconds() * 1000 + d.getMilliseconds(), left = SPAN - (ms % SPAN);
    kill();
    try {
      if (!ui.prop.ANIM) throw new Error('no ANIM');
      aid = h.setProperty(ui.prop.ANIM, { anim_steps: [{ anim_prop: ui.prop.ANGLE, anim_from: ms * 0.006, anim_to: (ms + left) * 0.006, anim_rate: 'linear', anim_duration: left, anim_offset: 0 }], anim_fps: 25, anim_repeat: 0 });     // 60 looked the same on a Bip 6, so the default stays
      return left + 3;
    } catch (e) {
      h.setProperty(ui.prop.ANGLE, Math.round(ms / 1000) * 6 % 360);
      return 1000 - (Date.now() % 1000) + 2;
    }
  };
  const loop = (g) => { if (g !== G.__ssGen) return; let n = 1000; try { n = turn(); } catch (e) {} try { setTimeout(() => loop(g), n); } catch (e) {} };
  G.__ssHooks = [];            // other code blocks (e.g. background animations) add { start, stop } here: they run with the screen, like the hand
  const each = (f) => { for (const k of G.__ssHooks) { try { k[f] && k[f](); } catch (e) {} } };
  const stop = () => { G.__ssGen = (G.__ssGen || 0) + 1; kill(); each('stop'); };
  const start = () => { stop(); loop(G.__ssGen); each('start'); };
  start();
  ui.createWidget(ui.widget.WIDGET_DELEGATE, { pause_call: stop, resume_call: start });
}
${SMOOTH_SEC_END}`;
function drawSmoothHand(d, color) {
  const c = document.createElement('canvas'); c.width = d.w; c.height = d.h;
  const g = c.getContext('2d'), cx = d.w / 2, cy = d.h / 2, s = Math.min(d.w, d.h);
  const len = Math.round(s * 0.42), tail = Math.round(s * 0.08), lw = Math.max(2, Math.round(s * 0.008)), cap = Math.round(s * 0.018);
  g.strokeStyle = color; g.fillStyle = color; g.lineWidth = lw; g.lineCap = 'round';
  g.beginPath(); g.moveTo(cx, cy + tail); g.lineTo(cx, cy - len); g.stroke();
  g.beginPath(); g.arc(cx, cy, cap, 0, Math.PI * 2); g.fill();
  return c;
}
async function smoothSecondPreset() {
  pushHistory();
  const d = dev();
  const cx = Math.round(d.w / 2), cy = Math.round(d.h / 2);
  const old = elements().find((x) => x.handle === 'smoothsec');
  const img = addProjectImage('smooth_second.png', drawSmoothHand(d, '#e5484d'), { replace: true });
  await loadAllImages();
  let e = old;
  if (!e) {
    e = newElement('IMG', { src: img.name, name: 'Smooth second hand', x: 0, y: 0, show: 'normal' });
    project.elements.push(e);
  }
  // angle 1, not 0: the starting angle only sets where the hand rests before the code turns it; the pivot is what matters
  Object.assign(e, { handle: 'smoothsec', src: img.name, x: 0, y: 0, w: 0, h: 0, angle: 1, centerX: cx, centerY: cy });
  const code = project.userCode || '';
  const a = code.indexOf(SMOOTH_SEC_BEGIN), b = code.indexOf(SMOOTH_SEC_END);
  project.userCode = a >= 0 && b > a ? code.slice(0, a) + SMOOTH_SEC_CODE + code.slice(b + SMOOTH_SEC_END.length)
    : (code.trim() ? code.replace(/\s*$/, '\n\n') : '') + SMOOTH_SEC_CODE + '\n';
  selectedId = e.id; multiSel = new Set([e.id]);
  status('Added a smooth second hand: a full-screen picture turned about the screen centre by the watch, plus its code (Code button). Keep the picture full-screen with the hand drawn from the centre.');
  setDirty(true); refreshPanels(); render(); scheduleCode();
}
async function weekdayPreset() {
  pushHistory();
  const d = dev();
  const e = newElement('IMG_WEEK', { images: [], show: 'normal', y: Math.round(d.h * 0.2), name: 'Weekday' });
  rememberGlyphStyle(e, 40);
  // a day / month already on the face: the weekday takes its style and goes left of it, names right-aligned so the gap holds
  const head = elements().filter((x) => x.kind === 'IMG_DATE' && x.glyph).sort((p, q) => (+p.x || 0) - (+q.x || 0))[0];
  if (head) { e.glyph = { ...head.glyph }; e.labelAlign = 'right'; }
  e.images = await genLabelSet(e, 'week');
  const m = imgMeta(e.images[0]);
  e.x = Math.round(d.w / 2) - (m ? Math.round(m.width / 2) : 30);
  project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
  if (head) {
    await loadAllImages();
    if (placeBeside(e, head, 'before')) { e.link = null; delete e.link; placeBeside(head, e, 'after'); }   // the day follows the weekday from now on
  }
  refreshPanels(); render(); scheduleCode();
}
async function dataTextPreset(dataType, label, unit, negative, useDot) {
  pushHistory();
  const d = dev();
  const digits = await ensureDigitNames();
  const cell = imgMeta(digits.find(Boolean));
  const cw = cell ? cell.width : 30, ch = cell ? cell.height : 44;
  // separators are generated after the digits, at the digits' cell height, so a
  // colon/degree keeps the reading's proportions (a [tag, char] spec defers the
  // rasterisation until the height is known; a plain string is an existing file)
  const style = digitStyleOf(digits);
  const asUnit = async (spec) => (Array.isArray(spec) ? genUnit(spec[0], spec[1], { style }) : spec);
  const unitName = await asUnit(unit);
  const negativeName = await asUnit(negative);
  const dotName = useDot ? await genUnit('dot', '.', { style }) : '';
  const e = newElement('TEXT_IMG', {
    dataType, images: digits, hSpace: Math.max(1, Math.round(cw * 0.06)),
    unit: unitName || '', negative: negativeName || '', dot: dotName,
    alignH: 'LEFT', show: 'normal',
    // stack successive readings under the centre so presets do not pile up
    x: Math.round(d.w / 2) - cw,
    y: Math.round(d.h / 2) + 40 + project.elements.filter((x) => x.kind === 'TEXT_IMG').length * (ch + 14),
    name: label,
  });
  project.elements.push(e); selectedId = e.id; multiSel = new Set([e.id]);
  refreshPanels(); render(); scheduleCode();
}

// ------------------------------------------------------- image set dialog --
let ismState = null;   // { e, field, entries, ismSortable }
function setFieldOf(e) { return e.kind === 'IMG_ANIM' ? 'frames' : 'images'; }
function openImageSet(e) {
  const field = setFieldOf(e);
  ismState = { e, field, entries: [...(e[field] || [])] };
  const k = kindById(e.kind);
  $('ismTitle').textContent = `${k ? k.label : e.kind} · ${field}`;
  $('ismSub').textContent = e.kind === 'IMG_WEEK'
    ? `Seven images, index 0 = Monday (the watch picks one per weekday) · ${languageOf(e)}`
    : 'Drag the handle to reorder · index 0 is the first frame (digit 0, weather icon 0 …)';
  // the generator buttons belong to the layer this dialog was opened from
  const months = e.kind === 'IMG_DATE' && !!e.isCharacter;
  $('ismGenDigits').textContent = months ? 'Month names' : 'Digits 0-9';
  $('ismGenDigits').hidden = e.kind === 'IMG_WEEK';
  $('ismGenWeek').hidden = e.kind !== 'IMG_WEEK';
  const hint = setHint(e.kind, { ...e, images: ismState.entries });
  $('ismHint').hidden = !hint;
  $('ismHint').textContent = hint || '';
  ismRender();
  $('imgSetModal').hidden = false;
}
function ismRender() {
  const host = $('ismList');
  host.innerHTML = '';
  ismState.entries.forEach((name, i) => {
    const row = document.createElement('div');
    row.className = 'ilm-row';
    row.dataset.name = name;
    const grip = document.createElement('span');
    grip.className = 'grip'; grip.innerHTML = ICON.grip;
    const idx = document.createElement('span');
    idx.className = 'idx'; idx.textContent = String(i);
    const thumb = document.createElement('img');
    const im = imgFor(name);
    if (im) thumb.src = im.src;
    const nm = document.createElement('span');
    nm.className = 'nm'; nm.textContent = name;
    nm.title = name;
    const meta = imgMeta(name);
    const dims = mkEl('span', 'dims', meta ? `${meta.width}×${meta.height}` : 'missing');
    if (!meta) row.classList.add('missing');
    const rm = document.createElement('button');
    rm.className = 'rm'; rm.textContent = '×'; rm.title = 'Remove';
    rm.onclick = () => { ismState.entries.splice(i, 1); ismRender(); };
    row.appendChild(grip); row.appendChild(idx); row.appendChild(thumb); row.appendChild(nm); row.appendChild(dims); row.appendChild(rm);
    host.appendChild(row);
  });
  $('ismCount').textContent = `${ismState.entries.length}`;
  if (typeof Sortable !== 'undefined') {
    if (ismState.sortable) ismState.sortable.destroy();
    ismState.sortable = Sortable.create(host, {
      handle: '.grip', animation: 120, ghostClass: 'sortable-ghost', fallbackClass: 'sortable-fallback', fallbackOnBody: true,
      onEnd: () => {
        const names = [...host.querySelectorAll('.ilm-row')].map((r) => r.dataset.name);
        ismState.entries = names;
        ismRender();
      },
    });
  }
}
$('ismAdd').onclick = () => {
  openImagePicker($('ismAdd'), {
    multi: true,
    onPick: (names) => { if (!ismState) return; ismState.entries.push(...names); ismRender(); },
  });
};
$('ismUpload').onclick = () => $('ismUploadFile').click();
$('ismUploadFile').onchange = async (ev) => {
  const files = [...ev.target.files];
  ev.target.value = '';
  for (const f of files) {
    const url = URL.createObjectURL(f);
    const img = await loadImgEl(url);
    if (!img) continue;
    const mode = await openFitDialog(img, f.name);
    if (!mode) continue;
    const canvas = composeFit(img, mode.mode, mode.fx, mode.fy, dev().w, dev().h);
    const name = uniqImageName(f.name.replace(/\.[^.]+$/, '').replace(/[^\w\-]+/g, '_') + '.png');
    addProjectImage(name, canvas, { replace: false });
    await loadAllImages();
    ismState.entries.push(name);
  }
  ismRender(); refreshPanels();
};
$('ismGenDigits').onclick = async () => {
  try {
    const e = ismState.e;
    if (e.kind === 'IMG_DATE' && e.isCharacter) {
      ismState.entries = await genLabelSet(e, 'month');
      status(`Generated the 12 month names in ${languageOf(e)} ${e.labelForm || 'short'} form.`);
    } else {
      const prefix = nextDigitPrefix();
      const names = await genGlyphImages('0123456789'.split('').map((c, i) => ({ tag: String(i), char: c, name: `${prefix}_${i}.png` })),
        { prefix, replace: true });
      ismState.entries = names;
      status(`Generated a 0-9 set from ${glyphFont} (${prefix}).`);
    }
    ismRender(); refreshPanels();
  } catch (err) { status(String(err.message || err), true); }
};
$('ismGenWeather').onclick = () => {
  const names = weatherNamesIfAny();
  if (!names.length) { status('No 29-icon weather set found. Import images named like weather_0.png … weather_28.png first.', true); return; }
  ismState.entries = names; ismRender();
};
$('ismGenWeek').onclick = async () => {
  const e = ismState.e;
  try {
    ismState.entries = await genLabelSet(e, 'week');
    ismRender(); refreshPanels();
    status(`Generated the 7 weekday names in ${languageOf(e)} ${e.labelForm || 'short'} form.`);
  } catch (err) { status(String(err.message || err), true); }
};
$('ismCancel').onclick = () => { $('imgSetModal').hidden = true; ismState = null; };
$('ismSave').onclick = () => {
  if (!ismState) return;
  pushHistory();
  ismState.e[ismState.field] = ismState.entries.slice();
  $('imgSetModal').hidden = true;
  ismState = null;
  refreshPanels(); render(); scheduleCode();
};
// ---------------------------------------------- frame sequences / GIF split --
// One row in Properties: a run of PNGs becomes the frame list, and an animated
// GIF (or WebP) is split into one PNG per frame with the browser's own decoder,
// so the frame rate comes from the file's own delays. A still picture — even one
// saved as .gif — is simply a single frame.
let framesTarget = null;
function pickAnimFrames(e) {
  framesTarget = e;
  $('framesInput').click();
}
$('framesInput').onchange = async (ev) => {
  const files = [...(ev.target.files || [])];
  ev.target.value = '';
  const e = framesTarget;
  framesTarget = null;
  if (!files.length || !e) return;
  try {
    const one = files.length === 1 ? files[0] : null;
    const animated = !!one && (/^image\/(gif|webp|avif)/i.test(one.type || '') || /\.(gif|webp|avif)$/i.test(one.name || ''));
    // an animated file splits itself; anything else is used as-is
    if (!(animated && await splitGifInto(e, one))) await addFrameFiles(e, files);
  } catch (err) { status('Could not import those frames: ' + (err.message || err), true); }
};
function animPrefixForLayer(e) {
  return (e.animPrefix || String(e.name || 'anim')).toLowerCase().replace(/[^\w]+/g, '_') || 'anim';
}
// returns the number of frames it split out, 0 when the file holds a single one
async function splitGifInto(e, file) {
  if (typeof ImageDecoder === 'undefined') throw new Error('this build cannot decode animations');
  const data = new Uint8Array(await file.arrayBuffer());
  const dec = new ImageDecoder({ data, type: file.type || 'image/gif' });
  await dec.tracks.ready;
  const track = dec.tracks.selectedTrack;
  const count = track ? track.frameCount : 0;
  if (!count || count < 2) {
    if (dec.close) dec.close();
    return 0;                       // not an animation: the caller adds it as one frame
  }
  pushHistory();
  const prefix = animPrefixForLayer(e);
  // frames this layer had before: those names are its own, so replace them in place
  const prev = new Set(e.frames || []);
  const frames = [];
  let total = 0;
  for (let i = 0; i < count; i++) {
    const { image } = await dec.decode({ frameIndex: i });
    total += +image.duration || 0;
    const c = document.createElement('canvas');
    c.width = image.displayWidth; c.height = image.displayHeight;
    c.getContext('2d').drawImage(image, 0, 0);
    if (image.close) image.close();
    const name = `anim/${prefix}_${i}.png`;
    frames.push(addProjectImage(name, c, { replace: prev.has(name) }).name);
  }
  if (dec.close) dec.close();
  await loadAllImages();
  e.animPrefix = prefix;
  e.frames = frames;
  const ms = total / count / 1000;
  if (ms > 0) e.fps = Math.max(1, Math.min(60, Math.round(1000 / ms)));
  selectedId = e.id;
  refreshPanels(); render(); scheduleCode();
  status(`Split ${file.name} into ${frames.length} frames · ${e.fps || 30} fps from the file's delays.`);
  return frames.length;
}
async function addFrameFiles(e, files) {
  const prefix = animPrefixForLayer(e);
  const canvases = [];
  for (const f of files) {
    if (!/^image\//i.test(f.type || '')) continue;
    const url = URL.createObjectURL(f);
    const img = await loadImgEl(url);
    URL.revokeObjectURL(url);
    if (!img) continue;
    canvases.push(composeFit(img, 'asis', 0.5, 0.5, dev().w, dev().h));
  }
  if (!canvases.length) { status('Those files are not images the designer can read.', true); return; }
  pushHistory();
  const prev = new Set(e.frames || []);
  const frames = canvases.map((c, i) => {
    const name = `anim/${prefix}_${i}.png`;
    return addProjectImage(name, c, { replace: prev.has(name) }).name;
  });
  await loadAllImages();
  e.animPrefix = prefix;
  e.frames = frames;
  selectedId = e.id;
  refreshPanels(); render(); scheduleCode();
  status(`“${e.name}” now has ${frames.length} frame${frames.length === 1 ? '' : 's'}.`);
}

// --------------------------------------------------------- import / fit dialog --
function loadImgEl(src) {
  return new Promise((resolve) => {
    const im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => resolve(null);
    im.src = src;
  });
}
// compose an imported image for the screen: asis keeps every pixel, cover fills
// the screen (crop via the drag offsets), contain fits inside it
function composeFit(img, mode, fx, fy, W, H) {
  if (mode === 'asis') {
    const c = document.createElement('canvas');
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    c.getContext('2d').drawImage(img, 0, 0);
    return c;
  }
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  const iw = img.naturalWidth, ih = img.naturalHeight;
  const scale = mode === 'cover' ? Math.max(W / iw, H / ih) : Math.min(W / iw, H / ih);
  const dw = iw * scale, dh = ih * scale;
  const dx = mode === 'cover' ? (W - dw) * fx : (W - dw) / 2;
  const dy = mode === 'cover' ? (H - dh) * fy : (H - dh) / 2;
  g.imageSmoothingEnabled = true;
  g.imageSmoothingQuality = 'high';
  g.drawImage(img, dx, dy, dw, dh);
  return c;
}
function fitResultSize(img, mode, W, H) {
  if (mode === 'asis') return { w: img.naturalWidth, h: img.naturalHeight };
  return { w: W, h: H };
}
let cropState = null;
function openFitDialog(img, name, defaultMode = 'asis') {
  return new Promise((resolve) => {
    const stage = $('cropStage');
    const cv = $('cropCv');
    const modes = document.querySelectorAll('input[name="cropMode"]');
    const mode = defaultMode || 'asis';
    for (const r of modes) r.checked = r.value === mode;
    const d = dev();
    const stageW = 300;
    const scale = Math.min(stageW / d.w, 220 / d.h, 1);
    const vw = Math.round(d.w * scale), vh = Math.round(d.h * scale);
    stage.style.width = vw + 'px';
    stage.style.height = vh + 'px';
    cv.width = vw; cv.height = vh;
    cropState = { img, mode, fx: 0.5, fy: 0.5, drag: null, resolve, vw, vh };
    $('cropName').textContent = name || '';
    const draw = () => {
      const s = cropState;
      const g = cv.getContext('2d');
      g.clearRect(0, 0, vw, vh);
      g.fillStyle = '#05070c';
      g.fillRect(0, 0, vw, vh);
      const iw = img.naturalWidth, ih = img.naturalHeight;
      const sc = s.mode === 'cover' ? Math.max(vw / iw, vh / ih) : s.mode === 'contain' ? Math.min(vw / iw, vh / ih) : scale;
      const dw = iw * sc, dh = ih * sc;
      let dx, dy;
      if (s.mode === 'cover') { dx = (vw - dw) * s.fx; dy = (vh - dh) * s.fy; }
      else { dx = (vw - dw) / 2; dy = (vh - dh) / 2; }
      g.drawImage(img, dx, dy, dw, dh);
      const out = fitResultSize(img, s.mode, d.w, d.h);
      $('cropSize').textContent = `${out.w}×${out.h}`;
      const info = $('cropInfo');
      info.classList.toggle('warn', s.mode !== 'asis' && (out.w < iw || out.h < ih));
      info.textContent = s.mode === 'asis'
        ? 'The image is kept at its own size — good for icons and digits.'
        : s.mode === 'cover' ? 'Fills the screen; drag the image to choose what stays visible.'
          : 'Fits inside the screen, centred, keeping the aspect ratio.';
      stage.classList.toggle('can-drag', s.mode === 'cover');
    };
    cropState.draw = draw;
    const onMove = (e) => {
      if (!cropState || !cropState.drag) return;
      const r = stage.getBoundingClientRect();
      const iw = img.naturalWidth, ih = img.naturalHeight;
      const sc = Math.max(vw / iw, vh / ih);
      cropState.fx = clamp01(cropState.drag.fx - (e.clientX - cropState.drag.x) / (vw - iw * sc));
      cropState.fy = clamp01(cropState.drag.fy - (e.clientY - cropState.drag.y) / (vh - ih * sc));
      draw();
    };
    const onUp = () => { if (cropState) { cropState.drag = null; stage.classList.remove('dragging'); } };
    stage.onmousedown = (e) => {
      if (!cropState || cropState.mode !== 'cover') return;
      cropState.drag = { x: e.clientX, y: e.clientY, fx: cropState.fx, fy: cropState.fy };
      stage.classList.add('dragging');
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
    for (const r of modes) r.onchange = () => { if (cropState) { cropState.mode = r.value; draw(); } };
    $('cropOk').onclick = () => {
      const res = { mode: cropState.mode, fx: cropState.fx, fy: cropState.fy };
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      $('cropModal').hidden = true;
      const r = cropState.resolve; cropState = null; r(res);
    };
    $('cropCancel').onclick = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      $('cropModal').hidden = true;
      const r = cropState.resolve; cropState = null; r(null);
    };
    $('cropModal').hidden = false;
    draw();
  });
}
async function importOneImage(item, opts = {}) {
  const url = 'data:image/png;base64,' + item.dataBase64;
  const img = await loadImgEl(url);
  if (!img) return null;
  const fit = await openFitDialog(img, (item.name || 'image') + '.png', opts.defaultMode || 'asis');
  if (!fit) return null;
  const canvas = composeFit(img, fit.mode, fit.fx, fit.fy, dev().w, dev().h);
  const base = String(item.name || 'image').replace(/\.[^.]+$/, '').replace(/[^\w\-]+/g, '_') + '.png';
  const name = uniqImageName(base);
  addProjectImage(name, canvas, { replace: false });
  await loadAllImages();
  return { name, width: canvas.width, height: canvas.height };
}
async function importImages(items, opts = {}) {
  const added = [];
  for (const it of items) {
    const r = await importOneImage(it, opts);
    if (r) added.push(r);
  }
  if (added.length) {
    pushHistory();
    refreshPanels(); render();
    status(`Imported ${added.length} image${added.length === 1 ? '' : 's'}.`);
  }
  return added;
}
$('btnUpload').onclick = async () => {
  const imgs = await API.pickImages();
  if (imgs && imgs.length) await importImages(imgs);
};
$('fileUpload').onchange = async (ev) => {
  const files = [...ev.target.files];
  ev.target.value = '';
  const items = [];
  for (const f of files) items.push({ name: f.name, dataBase64: (await fileToBase64(f)) });
  if (items.length) await importImages(items);
};
function fileToBase64(file) {
  return new Promise((resolve) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(',')[1] || '');
    r.readAsDataURL(file);
  });
}
// -------------------------------------------------------------------- canvas input --
// contextBridge exposes `window.api` as a non-configurable global, so binding it
// to a `const api` would throw "Identifier has already been declared".
const API = window.api;
function eventDevPos(ev) {
  const cv = $('cv');
  const r = cv.getBoundingClientRect();
  const sc = cv.width / (r.width || 1);
  return { x: (ev.clientX - r.left) * sc, y: (ev.clientY - r.top) * sc };
}
// align/snap targets from the other widgets — `exclude` is an id, or every id
// of a group being dragged (a group must never snap to its own members)
function alignTargets(exclude) {
  const skip = new Set(Array.isArray(exclude) ? exclude : (exclude == null ? [] : [exclude]));
  const xs = [], ys = [];
  for (const e of elements()) {
    if (skip.has(e.id) || e.visible === false) continue;
    const b = elBox(e);
    xs.push(b.x, b.x + b.w / 2, b.x + b.w);
    ys.push(b.y, b.y + b.h / 2, b.y + b.h);
  }
  return { xs, ys };
}
function snapAxis(value, size, targets, snapTo) {
  const refs = [value, value + size / 2, value + size];
  let best = null;
  for (const t of targets) {
    for (let k = 0; k < 3; k++) {
      const d = Math.abs(refs[k] - t);
      if (d <= SNAP_PX && (!best || d < best.d)) best = { d, delta: t - refs[k], at: t, snapTo };
    }
  }
  return best;
}
// snap a box against the other widgets, the screen centre and the grid
function snapBox(boxX, boxY, boxW, boxH, exclude) {
  const d = dev();
  const cx = d.w / 2, cy = d.h / 2;
  const al = alignTargets(exclude);
  const gx = [], gy = [];
  for (let x = GRID_PX; x < d.w; x += GRID_PX) gx.push(x);
  for (let y = GRID_PX; y < d.h; y += GRID_PX) gy.push(y);
  const bx = snapAxis(boxX, boxW, [...al.xs, cx], 'align') || snapAxis(boxX, boxW, gx, 'grid');
  const by = snapAxis(boxY, boxH, [...al.ys, cy], 'align') || snapAxis(boxY, boxH, gy, 'grid');
  const v = [], h = [];
  let nX = boxX, nY = boxY;
  if (bx) { nX = Math.round(boxX + bx.delta); if (bx.snapTo === 'align' || bx.at === cx) v.push(bx.at); }
  if (by) { nY = Math.round(boxY + by.delta); if (by.snapTo === 'align' || by.at === cy) h.push(by.at); }
  guides = { v, h };
  return { x: nX, y: nY };
}
const SELECT_THROUGH_KINDS = new Set(['TAP', 'IMG_CLICK']);
function hitElementsAt(ev, opts = {}) {
  const p = eventDevPos(ev);
  const list = elements();
  const out = [];
  for (let i = list.length - 1; i >= 0; i--) {
    const e = list[i];
    if (e.visible === false || e.locked || offView(e) || !whenAllows(e) || statusOff(e) || !editAllows(e)) continue;
    if (opts.throughZones && SELECT_THROUGH_KINDS.has(e.kind)) continue;
    const b = elBox(e);
    if (p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h) out.push(e);
  }
  return out;
}
function hitElement(ev, opts = {}) {
  return hitElementsAt(ev, opts)[0] || null;
}
// with Alt held, step through the layers stacked at the click point (tap zones
// are skipped while a real component is there, so they never hide it)
function cycleHitAt(ev) {
  const all = hitElementsAt(ev);
  if (!all.length) return null;
  const nonZones = all.filter((e) => !SELECT_THROUGH_KINDS.has(e.kind));
  const pool = nonZones.length ? nonZones : all;
  const at = pool.findIndex((e) => e.id === selectedId || multiSel.has(e.id));
  const index = at < 0 ? 0 : (at + 1) % pool.length;
  return { el: pool[index], index, total: pool.length };
}
function hitElementForEvent(ev) {
  if (!ev.altKey) return hitElement(ev);
  return hitElement(ev, { throughZones: true }) || hitElement(ev);
}
function handleAt(ev) {
  const e = selEl();
  if (!e) return null;
  const p = eventDevPos(ev);
  const b = elBox(e);
  const tol = Math.max(5, Math.round(9 * (cv_scale())));
  if (selection().length === 1) {
    const hp = spaceHandlePos(e);
    if (hp && Math.abs(p.x - hp.x) <= tol && Math.abs(p.y - hp.y) <= tol + 4) return 'space';
  }
  if (e.kind === 'CIRCLE' || e.kind === 'ARC_PROGRESS') {
    if (Math.hypot(p.x - (b.x + b.w), p.y - (b.y + b.h / 2)) <= tol) return 'radius';
    return null;
  }
  if (!WH_KINDS.has(e.kind)) return null;
  const pts = { nw: [b.x, b.y], ne: [b.x + b.w, b.y], sw: [b.x, b.y + b.h], se: [b.x + b.w, b.y + b.h] };
  for (const k of Object.keys(pts)) {
    if (Math.abs(p.x - pts[k][0]) <= tol && Math.abs(p.y - pts[k][1]) <= tol) return k;
  }
  return null;
}
function cv_scale() {
  const cv = $('cv');
  const r = cv.getBoundingClientRect();
  return r.width ? cv.width / r.width : 1;
}
let drag = null;
$('cv').addEventListener('mousedown', (ev) => {
  if (!project) return;
  if (codeRun && codeRun.buttons && codeRun.buttons.length) {
    const q = eventDevPos(ev), b = codeRun.buttons.find((bt) => q.x >= bt.x && q.x <= bt.x + bt.w && q.y >= bt.y && q.y <= bt.y + bt.h);
    if (b) { b.fn({ x: Math.round(q.x), y: Math.round(q.y) }); ev.preventDefault(); return; }
  }
  const handle = ev.altKey ? null : handleAt(ev);
  const p = eventDevPos(ev);
  if (handle === 'space' && selEl()) {
    const e = selEl();
    drag = { mode: 'space', before: snapshot(), e, px: p.x, key: spaceKey(e), start: +e[spaceKey(e)] || 0 };
    return;
  }
  if (handle && selEl()) {
    const e = selEl();
    const b = elBox(e);
    drag = { mode: 'resize', before: snapshot(), handle, e, px: p.x, py: p.y, startX: +e.x || 0, startY: +e.y || 0, startW: b.w, startH: b.h, startRadius: +e.radius || 60, cx: +e.centerX || 0, cy: +e.centerY || 0 };
    return;
  }
  let altCycle = null;
  const hit = ev.altKey ? (() => {
    const c = cycleHitAt(ev);
    if (c) { altCycle = c; return c.el; }
    return null;
  })() : hitElement(ev);
  const additive = ev.ctrlKey || ev.metaKey || ev.shiftKey;
  if (!hit) {
    if (additive) return;   // a slipped Ctrl-click must not drop the selection
    selectedId = null; multiSel = new Set();
    refreshPanels(); render();
    return;
  }
  if (additive) {
    // Ctrl / ⌘ / Shift-click toggles the layer in the selection
    if (multiSel.has(hit.id)) {
      multiSel.delete(hit.id);
      if (selectedId === hit.id) selectedId = [...multiSel].pop() || null;
    } else { multiSel.add(hit.id); selectedId = hit.id; }
    refreshPanels(); render();
    return;
  }
  if (!(selectedId === hit.id || multiSel.has(hit.id))) { selectedId = hit.id; multiSel = new Set([hit.id]); }
  else selectedId = hit.id;
  refreshPanels(); render();
  drag = {
    mode: 'move', before: snapshot(), e: hit, px: p.x, py: p.y,
    startBox: elBox(hit),
    mates: selection().filter((m) => m.id !== hit.id && !m.locked).map((m) => ({ el: m, box: elBox(m) })),
  };
  if (altCycle && altCycle.total > 1) {
    status(`Selected “${hit.name || hit.kind}” (${altCycle.index + 1}/${altCycle.total}) — Alt+click again for the next layer at this spot.`);
  }
});
window.addEventListener('mousemove', (ev) => {
  if (!drag || !project) return;
  const p = eventDevPos(ev);
  if (drag.mode === 'space') {
    const v = drag.start + Math.round(p.x - drag.px) * (ev.shiftKey ? 1 : 1);
    if (drag.e[drag.key] !== v) { drag.e[drag.key] = v; render(); }
    return;
  }
  if (drag.mode === 'move') {
    const rawDx = p.x - drag.px, rawDy = p.y - drag.py;
    // A group (or any multi-selection) is dragged *and snapped* as one box, so
    // the snap aid belongs to the group's bounding box, not to the layer that
    // happens to be under the cursor.
    const mates = drag.mates.filter((m) => !m.locked);
    const group = mates.length ? unionBox([drag.startBox, ...mates.map((m) => m.box)]) : drag.startBox;
    let boxX = group.x + rawDx, boxY = group.y + rawDy;
    if (showGrid) {
      const skip = [drag.e.id, ...mates.map((m) => m.el.id)];
      const s = snapBox(boxX, boxY, group.w, group.h, skip);
      boxX = s.x; boxY = s.y;
    } else guides = { v: [], h: [] };
    const dx = Math.round(boxX - group.x), dy = Math.round(boxY - group.y);
    if (drag.dx !== dx || drag.dy !== dy) {
      moveEl(drag.e, dx - (drag.dx || 0), dy - (drag.dy || 0));
      for (const m of mates) moveEl(m.el, dx - (drag.dx || 0), dy - (drag.dy || 0));
      drag.dx = dx; drag.dy = dy;
      render();
    }
    return;
  }
  // resize
  const e = drag.e;
  const dx = p.x - drag.px, dy = p.y - drag.py;
  if (drag.handle === 'radius') {
    e.radius = Math.max(4, Math.round(Math.hypot(p.x - drag.cx, p.y - drag.cy)));
    render(); return;
  }
  let { startX: x, startY: y, startW: w, startH: h } = drag;
  if (drag.handle.includes('e')) w = drag.startW + dx;
  if (drag.handle.includes('s')) h = drag.startH + dy;
  if (drag.handle.includes('w')) { x = drag.startX + dx; w = drag.startW - dx; }
  if (drag.handle.includes('n')) { y = drag.startY + dy; h = drag.startH - dy; }
  if (e.kind === 'TEXT') { w = Math.max(20, w); h = Math.max(16, h); }
  if (w < 2) { w = 2; }
  if (h < 2) { h = 2; }
  e.x = Math.round(x); e.y = Math.round(y); e.w = Math.round(w); e.h = Math.round(h);
  render();
});
window.addEventListener('mouseup', () => {
  if (!drag) return;
  const before = drag.before;
  drag = null;
  if (project) commitHistory(before);
  guides = { v: [], h: [] };
  if (project) { refreshPanels(); render(); scheduleCode(); }
});
$('cv').addEventListener('mousemove', (ev) => {
  if (drag || !project) return;
  const h = ev.altKey ? null : handleAt(ev);
  const cursor = h === 'space' ? 'ew-resize' : h === 'radius' ? 'nwse-resize' : h ? (h === 'nw' || h === 'se' ? 'nwse-resize' : 'nesw-resize') : (hitElementForEvent(ev) ? 'move' : 'default');
  $('cv').style.cursor = cursor;
});
$('cv').addEventListener('dblclick', (ev) => {
  const hit = hitElementForEvent(ev);
  if (hit && hit.group) {
    selectedId = hit.id; multiSel = new Set([hit.id]);
    refreshPanels(); render();
  }
});
// a click on the empty workspace around the device deselects (the side panels
// act on the selection, so they never do)
document.querySelector('main').addEventListener('mousedown', (ev) => {
  if (!project || ev.target.closest('#cv, .panel-c, button, input, select, textarea, a, .meta-status') || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button !== 0) return;
  if (!selectedId && !multiSel.size) return;
  selectedId = null; multiSel = new Set();
  refreshPanels(); render();
});
// drop files onto the preview to import them
window.addEventListener('dragover', (e) => e.preventDefault());
window.addEventListener('drop', async (e) => {
  e.preventDefault();
  if (!project) return;
  const items = [];
  for (const f of [...(e.dataTransfer.files || [])]) {
    if (f.path && API.readImage) {
      const r = await API.readImage(f.path);
      if (r) items.push(r);
    } else {
      items.push({ name: f.name, dataBase64: await fileToBase64(f) });
    }
  }
  if (items.length) await importImages(items);
});
// preview-state buttons
function setPreviewMode(mode) {
  previewMode = mode;
  $('btnPreviewNormal').classList.toggle('on', mode === 'normal');
  $('btnPreviewAod').classList.toggle('on', mode === 'aod');
  $('btnPreviewEdit').classList.toggle('on', mode === 'edit');
  if (project) { render(); renderLayers(); }
  syncLayerView();
  // an empty AOD is why a watch shows its own AOD face instead of yours
  if (project && mode === 'aod' && !elements().some((e) => e.visible !== false && showAllowed(e.show, 'aod'))) {
    status('Nothing is shown in AOD — the watch would use its own default AOD face. Set the layers that should stay on to “Both” (or “AOD only”).');
  }
}
function syncLayerView() {
  const cur = layerFocus ? previewMode : 'all';
  document.querySelectorAll('#layersView button').forEach((b) => b.classList.toggle('on', b.dataset.view === cur));
}
document.querySelectorAll('#layersView button').forEach((b) => {
  b.onclick = () => {
    const v = b.dataset.view;
    layerFocus = v !== 'all';
    if (layerFocus) {
      // layers outside the view become unselectable: drop them from the selection
      setPreviewMode(v);
      multiSel = new Set([...multiSel].filter((id) => { const e = elementById(id); return e && !offView(e); }));
      if (selectedId && !multiSel.has(selectedId)) selectedId = [...multiSel].pop() || null;
      refreshPanels(); render();
    }
    else { syncLayerView(); if (project) renderLayers(); }
  };
});
$('variantSel').onchange = (ev) => { variantIdx = +ev.target.value || 0; if (project) render(); };
$('btnPreviewNormal').onclick = () => setPreviewMode('normal');
$('btnPreviewAod').onclick = () => setPreviewMode('aod');
$('btnPreviewEdit').onclick = () => setPreviewMode('edit');
$('btnPreviewLive').onclick = () => setLiveClock(!liveClock);


// ---------------------------------------------------------------- colour themes --
// One face, several colours. The accent colour of the face (found from its
// pictures) is moved to each palette colour — hue, saturation and brightness —
// in every picture that has it; pictures without it stay shared. The copies are
// ordinary project images named <name>__t<N>.png, the export switches between
// them (a Tap zone set to “Next colour theme” rebuilds the face).
function rgbToHsv(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
  let h = 0;
  if (d) {
    if (mx === r) h = ((g - b) / d) % 6; else if (mx === g) h = (b - r) / d + 2; else h = (r - g) / d + 4;
    h *= 60; if (h < 0) h += 360;
  }
  return [h, mx ? d / mx : 0, mx];
}
function hsvToRgb(h, s, v) {
  h = ((h % 360) + 360) % 360;
  const c = v * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = v - c;
  let r = 0, g = 0, b = 0;
  if (h < 60) [r, g, b] = [c, x, 0]; else if (h < 120) [r, g, b] = [x, c, 0]; else if (h < 180) [r, g, b] = [0, c, x];
  else if (h < 240) [r, g, b] = [0, x, c]; else if (h < 300) [r, g, b] = [x, 0, c]; else [r, g, b] = [c, 0, x];
  return [(r + m) * 255, (g + m) * 255, (b + m) * 255];
}
const hueDiff = (a, b) => { let d = a - b; while (d > 180) d -= 360; while (d < -180) d += 360; return d; };
// the dominant saturated hue across a set of RGBA buffers
function detectAccent(buffers) {
  const bins = new Array(36).fill(0);
  for (const data of buffers) {
    for (let i = 0; i < data.length; i += 4) {
      if (data[i + 3] < 200) continue;
      const [h, s, v] = rgbToHsv(data[i], data[i + 1], data[i + 2]);
      if (s > 0.4 && v > 0.35) bins[Math.floor(h / 10) % 36] += s * v;
    }
  }
  let best = 0;
  for (let i = 1; i < 36; i++) if (bins[i] > bins[best]) best = i;
  if (!bins[best]) return null;
  const centre = best * 10 + 5;
  let sS = 0, sV = 0, n = 0;
  for (const data of buffers) {
    for (let i = 0; i < data.length; i += 4) {
      if (data[i + 3] < 200) continue;
      const [h, s, v] = rgbToHsv(data[i], data[i + 1], data[i + 2]);
      if (s > 0.4 && v > 0.35 && Math.abs(hueDiff(h, centre)) <= 20) { sS += s; sV += v; n++; }
    }
  }
  const [r, g, b] = hsvToRgb(centre, n ? sS / n : 1, n ? sV / n : 1);
  return { h: centre, s: n ? sS / n : 1, v: n ? sV / n : 1, color: '#' + [r, g, b].map((x) => Math.round(x).toString(16).padStart(2, '0')).join('') };
}
// Recolour `data` (RGBA) in place; returns how many pixels were of the accent. Soft edges blend by saturation.
function recolorData(data, accent, target, tol = 32) {
  const [th, ts, tv] = rgbToHsv(parseInt(target.slice(1, 3), 16), parseInt(target.slice(3, 5), 16), parseInt(target.slice(5, 7), 16));
  const sRatio = ts / Math.max(0.2, accent.s), vRatio = tv / Math.max(0.2, accent.v);
  let hits = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] === 0) continue;
    const [h, s, v] = rgbToHsv(data[i], data[i + 1], data[i + 2]);
    const dh = hueDiff(h, accent.h);
    if (Math.abs(dh) > tol || s < 0.08 || v < 0.1) continue;
    const w = Math.min(1, (s - 0.08) / 0.17);
    const [r, g, b] = hsvToRgb(th + dh * 0.6, Math.min(1, s * sRatio), Math.min(1, v * vRatio));
    data[i] = Math.round(data[i] + (r - data[i]) * w);
    data[i + 1] = Math.round(data[i + 1] + (g - data[i + 1]) * w);
    data[i + 2] = Math.round(data[i + 2] + (b - data[i + 2]) * w);
    if (w > 0.5) hits++;
  }
  return hits;
}
function imageToCanvas(name) {
  const im = imgCache.get(name);
  if (!im) return null;
  const cv = document.createElement('canvas');
  cv.width = im.naturalWidth || im.width; cv.height = im.naturalHeight || im.height;
  if (!cv.width || !cv.height) return null;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  cx.drawImage(im, 0, 0);
  return { cv, cx };
}
function clearThemeImages() {
  project.images = project.images.filter((i) => !/__t\d+\.png$/i.test(i.name));
  for (const k of [...imgCache.keys()]) if (/__t\d+\.png$/i.test(k)) imgCache.delete(k);
  delete project.themes;
  themeIdx = 0;
}
async function generateThemes(list, accentHex) {
  if (!project || !list.length) return { error: 'Pick at least one colour.' };
  clearThemeImages();
  const bases = project.images.map((i) => i.name);
  const loaded = bases.map((n) => ({ n, c: imageToCanvas(n) })).filter((x) => x.c);
  let accent = null;
  if (accentHex && /^#[0-9a-f]{6}$/i.test(accentHex)) {
    const [h, s, v] = rgbToHsv(parseInt(accentHex.slice(1, 3), 16), parseInt(accentHex.slice(3, 5), 16), parseInt(accentHex.slice(5, 7), 16));
    accent = { h, s, v, color: accentHex };
  } else {
    accent = detectAccent(loaded.map((x) => x.c.cx.getImageData(0, 0, x.c.cv.width, x.c.cv.height).data));
  }
  if (!accent) return { error: 'No accent colour found in the pictures (the face is black / white / grey).' };
  const recolored = [];
  list.forEach((t, k) => {
    for (const { n, c } of loaded) {
      const img = c.cx.getImageData(0, 0, c.cv.width, c.cv.height);
      const hits = recolorData(img.data, accent, t.color);
      if (!hits) continue;
      const out = document.createElement('canvas');
      out.width = c.cv.width; out.height = c.cv.height;
      out.getContext('2d').putImageData(img, 0, 0);
      addProjectImage(themedName(n, k + 1), out);
      if (!recolored.includes(n)) recolored.push(n);
    }
  });
  project.themes = { accent: accent.color, list: list.map((t) => ({ name: t.name, color: t.color })), recolored };
  await loadAllImages();
  setDirty(true);
  return { accent: accent.color, themes: list.length, recolored: recolored.length };
}
function syncThemeSel() {
  const sel = $('themeSel');
  if (!sel) return;
  const t = project && project.themes;
  sel.hidden = !(t && t.list && t.list.length);
  if (sel.hidden) { themeIdx = 0; return; }
  sel.innerHTML = '';
  [t.baseName || 'Original', ...t.list.map((x) => x.name)].forEach((name, i) => {
    const o = document.createElement('option'); o.value = String(i); o.textContent = `Theme: ${name}`; sel.appendChild(o);
  });
  themeIdx = Math.min(themeIdx, t.list.length);
  sel.value = String(themeIdx);
}
// a readable name for a colour (the toast on the watch and the Theme selector show it)
function colorName(hex) {
  const [h, s, v] = rgbToHsv(parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16));
  if (v < 0.2) return 'Black';
  if (s < 0.14) return v > 0.85 ? 'White' : v > 0.5 ? 'Grey' : 'Charcoal';
  const names = [[11, 'Red'], [40, 'Orange'], [70, 'Yellow'], [160, 'Green'], [195, 'Teal'], [250, 'Blue'], [290, 'Purple'], [350, 'Pink'], [361, 'Red']];
  return names.find(([max]) => h < max)[1];
}
let themeChips = [];                 // { name, color, checked, custom }
function uniqueThemeName(name, chips) {
  let n = name, k = 2;
  while (chips.some((c) => c.name === n)) n = `${name} ${k++}`;
  return n;
}
function renderThemeChips() {
  const host = $('themePalette');
  host.innerHTML = '';
  for (const c of themeChips) {
    const lab = document.createElement('label');
    lab.className = 'theme-chip';
    const cb = document.createElement('input');
    cb.type = 'checkbox'; cb.checked = !!c.checked;
    cb.onchange = () => { c.checked = cb.checked; };
    const dot = document.createElement('span'); dot.className = 'theme-dot'; dot.style.background = c.color;
    lab.appendChild(cb); lab.appendChild(dot); lab.appendChild(document.createTextNode(c.name));
    lab.title = c.color;
    if (c.custom) {
      const x = document.createElement('button');
      x.type = 'button'; x.className = 'theme-x'; x.textContent = '✕'; x.title = 'Remove this colour';
      x.onclick = (ev) => { ev.preventDefault(); themeChips = themeChips.filter((k) => k !== c); renderThemeChips(); };
      lab.appendChild(x);
    }
    host.appendChild(lab);
  }
}
function themeChipsFromPalette(p) {
  const out = [];
  for (const col of p.colors) out.push({ name: uniqueThemeName(colorName(col), out), color: col, checked: true, custom: false });
  return out;
}
function openThemes() {
  if (!project) return;
  const sel = $('themePaletteSel');
  if (!sel.options.length) {
    const none = document.createElement('option'); none.value = ''; none.textContent = 'Custom colours only'; sel.appendChild(none);
    COLOR_PALETTES.forEach((p, i) => { const o = document.createElement('option'); o.value = String(i); o.textContent = p.name; sel.appendChild(o); });
    sel.onchange = () => {
      const keep = themeChips.filter((c) => c.custom);
      const pal = sel.value === '' ? [] : themeChipsFromPalette(COLOR_PALETTES[+sel.value]);
      themeChips = pal.concat(keep.map((c) => ({ ...c, name: uniqueThemeName(c.name, pal) })));
      renderThemeChips();
    };
  }
  const existing = (project.themes && project.themes.list) || [];
  if (existing.length) {
    // what the project already has: kept as editable colours
    themeChips = existing.map((t) => ({ name: t.name, color: t.color, checked: true, custom: true }));
    sel.value = '';
  } else {
    sel.value = '0';
    themeChips = themeChipsFromPalette(COLOR_PALETTES[0]);
  }
  renderThemeChips();
  $('themeAccent').value = (project.themes && project.themes.accent) || '';
  $('themeMsg').textContent = project.themes ? `${project.themes.list.length} theme(s), ${project.themes.recolored.length} pictures recoloured. Generating again replaces them.` : '';
  $('btnThemeRemove').hidden = !project.themes;
  $('themeModal').hidden = false;
}
$('themeCustomAdd').onclick = () => {
  const color = $('themeCustomColor').value;
  const name = $('themeCustomName').value.trim() || colorName(color);
  themeChips.push({ name: uniqueThemeName(name, themeChips), color, checked: true, custom: true });
  $('themeCustomName').value = '';
  renderThemeChips();
};
$('themeAccentPick').oninput = (ev) => { $('themeAccent').value = ev.target.value; };
$('themeAccentAuto').onclick = () => { $('themeAccent').value = ''; };
$('btnThemes').onclick = openThemes;
// Code of your own: project.userImports (top of the file) and project.userCode (end of initView)
$('btnCode').onclick = () => {
  if (!project) return;
  $('codeImports').value = project.userImports || '';
  $('codeBody').value = project.userCode || '';
  $('codeModal').hidden = false;
  $('codeBody').focus();
};
$('codeClose').onclick = () => { $('codeModal').hidden = true; };
$('codeSave').onclick = () => {
  if (!project) return;
  const imp = $('codeImports').value, body = $('codeBody').value;
  if (imp !== (project.userImports || '') || body !== (project.userCode || '')) {
    pushHistory();
    project.userImports = imp; project.userCode = body;
    setDirty(true); scheduleCode();
  }
  $('codeModal').hidden = true;
  stopCodeRun(); syncRunButton();
  status(body.trim() ? 'Code saved — it runs on the watch after the layers are built. Use ▶ Run code above the preview to try it here.' : 'Code cleared.');
};
// Tab inserts two spaces in the code boxes
for (const id of ['codeImports', 'codeBody']) $(id).addEventListener('keydown', (ev) => {
  if (ev.key !== 'Tab' || ev.shiftKey) return;
  ev.preventDefault();
  const t = ev.target, a = t.selectionStart;
  t.value = t.value.slice(0, a) + '  ' + t.value.slice(t.selectionEnd);
  t.selectionStart = t.selectionEnd = a + 2;
});

// ------------------------------------------------------- run the code in the preview --
// "Run code" executes project.userImports / userCode against a stand-in for the watch API: W.<handle> is the layer itself, so
// setProperty(Y / X / W / H / SRC / VISIBLE / ALPHA / TEXT / MORE) moves or swaps it on the canvas, and the timers are real.
// It is the user's own code running in the editor, so it only starts on a click; Stop puts every layer back as it was, and
// nothing that runs here is ever saved or exported.
let codeRun = null;          // { touched: Map(element → {key: original}), picks: Map(id → picture), timers: Set, raf }
const CODE_PROPS = { X: 'x', Y: 'y', W: 'w', H: 'h', ALPHA: 'alpha', ANGLE: 'angle', POS_Y: 'posY' };
function codeRunPick(e) { return codeRun && codeRun.picks.has(e.id) ? codeRun.picks.get(e.id) : undefined; }
function codeRunTouch(e, key) {
  let t = codeRun.touched.get(e);
  if (!t) { t = {}; codeRun.touched.set(e, t); }
  if (!(key in t)) t[key] = Object.prototype.hasOwnProperty.call(e, key) ? e[key] : undefined;
}
function codeRunSet(e, key, value) { codeRunTouch(e, key); if (value === undefined) delete e[key]; else e[key] = value; codeRunRender(); }
function codeRunRender() {
  if (!codeRun || codeRun.raf) return;
  codeRun.raf = requestAnimationFrame(() => { if (codeRun) { codeRun.raf = 0; render(); } });
}
function codeRunPicture(e, v) {
  const name = String(v).replace(/^images\//, '');
  if (variantList(e)) { codeRun.picks.set(e.id, name); codeRunRender(); return; }
  codeRunSet(e, 'src', name);
}
// setProperty(prop.ANIM, { anim_steps: [{ anim_prop, anim_from, anim_to, anim_rate, anim_duration, anim_offset }], anim_repeat }): the watch's own
// animation, played here from the clock so the preview shows what the watch does. A new animation on a layer replaces the one running there.
// (anim_prop is one of X, Y, W, H, ALPHA, and, measured on a Bip 6, ANGLE.)
const CODE_EASE = {
  linear: (t) => t, easein: (t) => t * t, easeout: (t) => 1 - (1 - t) * (1 - t), easeinout: (t) => (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t)),
  bounce: (t) => { const n = 7.5625, d = 2.75; if (t < 1 / d) return n * t * t; if (t < 2 / d) { t -= 1.5 / d; return n * t * t + 0.75; } if (t < 2.5 / d) { t -= 2.25 / d; return n * t * t + 0.9375; } t -= 2.625 / d; return n * t * t + 0.984375; },
};
function codeRunAnimate(e, cfg) {
  const run = codeRun;
  if (!run || !cfg || !Array.isArray(cfg.anim_steps)) return 0;
  run.anims = run.anims || new Map();
  const prev = run.anims.get(e); if (prev) prev.stop = true;
  const steps = cfg.anim_steps.map((st) => ({
    key: CODE_PROPS[String(st.anim_prop).toUpperCase()], from: +st.anim_from || 0, to: +st.anim_to || 0, ease: CODE_EASE[st.anim_rate] || CODE_EASE.linear,
    dur: Math.max(1, +st.anim_duration || 1), off: +st.anim_offset || 0,
  })).filter((st) => st.key);
  const total = Math.max(0, ...steps.map((st) => st.off + st.dur));
  const rep = cfg.anim_repeat == null ? 0 : +cfg.anim_repeat;                 // 0 once, -1 for ever, n = n more times
  const a = { stop: false, t0: performance.now() };
  run.anims.set(e, a);
  const frame = () => {
    if (a.stop || codeRun !== run) return;
    const el = performance.now() - a.t0, lap = total ? Math.floor(el / total) : 0;
    const done = rep >= 0 && lap > rep, t = done ? total : el - lap * total;
    for (const st of steps) {
      const k = Math.min(1, Math.max(0, (t - st.off) / st.dur));
      if (t >= st.off || done) codeRunSet(e, st.key, st.from + (st.to - st.from) * st.ease(k));
    }
    if (!done) requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
  return 1;
}
// a watch widget as the code sees it, backed by a layer (or by nothing, for widgets the code makes itself)
function codeRunStub(e, ov) {
  const store = {};
  const apply = (k, v) => {
    if (k === 'MORE' && v && typeof v === 'object') { for (const key of Object.keys(v)) apply(key, v[key]); return; }
    const key = String(k);
    if (!e) { store[key] = v; return; }
    const up = key.toUpperCase();
    if (up === 'ANIM') return codeRunAnimate(e, v);
    if (up === 'ANIM_STATUS') { const an = codeRun && codeRun.anims && codeRun.anims.get(e); if (an && v && String(v.anim_status) === 'STOP') an.stop = true; return; }
    if (CODE_PROPS[up]) codeRunSet(e, CODE_PROPS[up], +v);
    else if (up === 'SRC') codeRunPicture(e, v);
    else if (up === 'VISIBLE') codeRunSet(e, 'visible', !!v);
    else if (up === 'TEXT') codeRunSet(e, 'text', String(v));
    else store[key] = v;
  };
  const read = (k) => {
    const up = String(k).toUpperCase();
    if (e && CODE_PROPS[up]) return e[CODE_PROPS[up]] == null ? 0 : e[CODE_PROPS[up]];
    if (e && up === 'VISIBLE') return e.visible !== false;
    if (e && up === 'SRC') return e.src;
    return store[String(k)];
  };
  const w = {
    setProperty: apply,
    getProperty: read,
    // widget.setAlpha (API 2.1+): the opacity for widgets without an alpha property, e.g. a CANVAS (blends on a real Bip 6)
    setAlpha(v) { apply('ALPHA', v); },
    addEventListener() {},
    removeEventListener() {},
    createWidget(type, opts) { return codeRunStub(null); },
    __layer: e, __ov: ov || null,
  };
  // anything else the code calls on a widget (a CANVAS's drawRect / drawPoly / clear / setPaint …) is accepted and does nothing here:
  // the editor does not draw widgets made in code, but the code must keep running past them
  return new Proxy(w, { get: (t, k) => (k in t ? t[k] : typeof k === 'string' && k !== 'then' && k !== 'toJSON' ? () => undefined : undefined) });
}
// ---- code-made CANVAS and TEXT widgets, drawn over the preview while the code runs ----
// The canvas follows what was measured on a real Bip 6: fills and strokes, clear() makes a transparent hole, widget.setAlpha blends the
// whole canvas, setProperty(ALPHA) and ARGB colours stay opaque, no transform / rotation. Taps (CLICK_UP / CLICK_DOWN) reach the code.
function codeRunHex(c) { return '#' + ('00000' + ((+c || 0) & 0xffffff).toString(16)).slice(-6); }
function codeRunCanvas(run, opts, guard) {
  const ov = { under: run.phase === 'before', kind: 'canvas', x: +opts.x || 0, y: +opts.y || 0, w: Math.max(1, +opts.w || 1), h: Math.max(1, +opts.h || 1), alpha: 1, visible: true };
  ov.c = document.createElement('canvas'); ov.c.width = ov.w; ov.c.height = ov.h; const g = ov.c.getContext('2d');
  if (opts.layer) { ov.layer = opts.layer; (run.layerCanvases = run.layerCanvases || new Map()).set(opts.layer, ov); }   // a Canvas layer: drawn at its place in the stack
  else (run.overlays = run.overlays || []).push(ov);
  let paint = { color: 0xffffff, line_width: 1 };
  const poly = (o) => { const p = (o && o.data_array) || []; g.beginPath(); p.forEach((q, i) => (i ? g.lineTo(q.x, q.y) : g.moveTo(q.x, q.y))); g.closePath(); };
  const done = (f) => (o) => { f(o || {}); codeRunRender(); };
  const fillCol = (o, def) => codeRunHex(o.color != null ? o.color : def != null ? def : paint.color);     // an omitted colour is the setPaint brush (drawPoly: white), as on the watch
  const ell = (o, rx, ry) => { g.beginPath(); g.ellipse(o.center_x, o.center_y, Math.max(0, rx), Math.max(0, ry), 0, 0, Math.PI * 2); };
  const arc = (o, pie) => { const a0 = (+o.start_angle || 0) * Math.PI / 180, a1 = (+o.end_angle || 0) * Math.PI / 180; g.beginPath(); if (pie) g.moveTo(o.center_x, o.center_y); g.ellipse(o.center_x, o.center_y, Math.max(0, o.radius_x), Math.max(0, o.radius_y), 0, a0, a1); if (pie) g.closePath(); };
  const edge = run.movie ? 1 : 0;   // the watch paints the last column and row of a rectangle too, and a movie counts on it
  const w = {
    __ov: ov,
    setPaint: (p) => { paint = { ...paint, ...(p || {}) }; },
    drawRect: done((o) => { g.fillStyle = fillCol(o); g.fillRect(o.x1, o.y1, o.x2 - o.x1 + edge, o.y2 - o.y1 + edge); }),
    strokeRect: done((o) => { g.strokeStyle = codeRunHex(o.color != null ? o.color : paint.color); g.lineWidth = paint.line_width; g.strokeRect(o.x1, o.y1, o.x2 - o.x1, o.y2 - o.y1); }),
    drawCircle: done((o) => { g.fillStyle = fillCol(o); g.beginPath(); g.arc(o.center_x, o.center_y, Math.max(0, o.radius), 0, Math.PI * 2); g.fill(); }),
    strokeCircle: done((o) => { g.strokeStyle = codeRunHex(o.color != null ? o.color : paint.color); g.lineWidth = paint.line_width; g.beginPath(); g.arc(o.center_x, o.center_y, Math.max(0, o.radius), 0, Math.PI * 2); g.stroke(); }),
    drawLine: done((o) => { g.strokeStyle = codeRunHex(o.color != null ? o.color : paint.color); g.lineWidth = paint.line_width; g.lineCap = 'butt'; g.beginPath(); g.moveTo(o.x1, o.y1); g.lineTo(o.x2, o.y2); g.stroke(); }),
    drawPoly: done((o) => { g.fillStyle = fillCol(o, 0xffffff); poly(o); g.fill(); }),
    drawPixel: done((o) => { g.fillStyle = fillCol(o); g.fillRect(o.x, o.y, 1, 1); }),
    drawEllipse: done((o) => { g.fillStyle = fillCol(o); ell(o, o.radius_x, o.radius_y); g.fill(); }),
    strokeEllipse: done((o) => { g.strokeStyle = fillCol(o); g.lineWidth = paint.line_width; ell(o, o.radius_x, o.radius_y); g.stroke(); }),
    drawArc: done((o) => { g.fillStyle = fillCol(o); arc(o, true); g.fill(); }),
    strokeArc: done((o) => { g.strokeStyle = fillCol(o); g.lineWidth = paint.line_width; arc(o, false); g.stroke(); }),
    // the watch draws a text line from its top-left corner in its sans-serif; the editor uses the computer's
    drawText: done((o) => { const sz = +o.text_size || 16; g.fillStyle = fillCol(o, 0xffffff); g.font = `${sz}px system-ui, sans-serif`; g.textBaseline = 'top'; g.fillText(String(o.text == null ? '' : o.text), o.x, o.y); }),
    // a picture from the project (the code reads its path from F.<handle>, `images/<name>`), scaled to w x h, with the optional alpha 0-255 (as on the watch)
    drawImage: done((o) => {
      const im = imgFor(String(o.image == null ? '' : o.image).replace(/^images\//, '')); if (!im) return;
      g.save(); g.globalAlpha = o.alpha == null ? 1 : Math.max(0, Math.min(255, +o.alpha || 0)) / 255;
      g.drawImage(im, +o.x || 0, +o.y || 0, +o.w || im.naturalWidth || im.width, +o.h || im.naturalHeight || im.height); g.restore();
    }),
    drawFill: done((o) => { g.fillStyle = fillCol(o); g.fillRect(0, 0, ov.w, ov.h); }),
    strokePoly: done((o) => { g.strokeStyle = codeRunHex(o.color != null ? o.color : paint.color); g.lineWidth = paint.line_width; poly(o); g.stroke(); }),
    clear: done((o) => { g.clearRect(o.x || 0, o.y || 0, o.w || ov.w, o.h || ov.h); }),
    setAlpha: (v) => { ov.alpha = Math.max(0, Math.min(255, +v || 0)) / 255; codeRunRender(); },
    setProperty: (k, v) => {
      const up = String(k).toUpperCase();
      if (up === 'MORE' && v && typeof v === 'object') { for (const key of Object.keys(v)) w.setProperty(key, v[key]); return; }
      if (up === 'X' || up === 'Y') ov[up.toLowerCase()] = +v || 0;
      else if (up === 'VISIBLE') ov.visible = !!v;              // (ALPHA via setProperty stays opaque on the watch: ignored here too)
      codeRunRender();
    },
    getProperty: (k) => { const up = String(k).toUpperCase(); return up === 'X' ? ov.x : up === 'Y' ? ov.y : up === 'W' ? ov.w : up === 'H' ? ov.h : undefined; },
    addEventListener: (ev, fn) => { if (typeof fn === 'function' && /CLICK/.test(String(ev))) run.buttons.push({ get x() { return ov.x; }, get y() { return ov.y; }, w: ov.w, h: ov.h, fn: guard(fn, 'canvas tap') }); },
    removeEventListener() {},
  };
  return new Proxy(w, { get: (t, k) => (k in t ? t[k] : typeof k === 'string' && k !== 'then' && k !== 'toJSON' ? () => undefined : undefined) });
}
function codeRunText(run, opts) {
  const ov = { under: run.phase === 'before', kind: 'text', x: +opts.x || 0, y: +opts.y || 0, w: +opts.w || 100, h: +opts.h || 30, text: String(opts.text == null ? '' : opts.text),
    color: +opts.color || 0xffffff, size: +opts.text_size || 24, align: String(opts.align_h || ''), visible: true };
  (run.overlays = run.overlays || []).push(ov);
  const w = {
    setProperty: (k, v) => {
      const up = String(k).toUpperCase();
      if (up === 'MORE' && v && typeof v === 'object') { for (const key of Object.keys(v)) w.setProperty(key, v[key]); return; }
      if (up === 'TEXT') ov.text = String(v); else if (up === 'X' || up === 'Y') ov[up.toLowerCase()] = +v || 0; else if (up === 'VISIBLE') ov.visible = !!v; else if (up === 'COLOR') ov.color = +v || 0;
      codeRunRender();
    },
    getProperty: (k) => (String(k).toUpperCase() === 'TEXT' ? ov.text : undefined),
    addEventListener() {}, removeEventListener() {},
  };
  return new Proxy(w, { get: (t, k) => (k in t ? t[k] : typeof k === 'string' && k !== 'then' && k !== 'toJSON' ? () => undefined : undefined) });
}
function codeRunOverlays(ctx, under, mode) {
  const run = codeRun; if (!run || !run.overlays || !run.overlays.length || (mode || previewMode) !== 'normal') return;
  for (const ov of run.overlays) {
    if (ov.kind === 'layer') { if (!under && ov.e.visible !== false) { ctx.save(); try { drawElement(ctx, ov.e); } catch (err) { /* as for the layers */ } ctx.restore(); } continue; }
    if (!ov.visible || !!ov.under !== !!under) continue;
    if (ov.kind === 'canvas') { ctx.save(); ctx.globalAlpha = ov.alpha; ctx.drawImage(ov.c, ov.x, ov.y); ctx.restore(); continue; }
    ctx.save(); ctx.fillStyle = codeRunHex(ov.color); ctx.font = `${ov.size}px system-ui, sans-serif`; ctx.textBaseline = 'top';
    const c = /CENTER/.test(ov.align), r = /RIGHT/.test(ov.align);
    ctx.textAlign = c ? 'center' : r ? 'right' : 'left';
    ctx.fillText(ov.text, ov.x + (c ? ov.w / 2 : r ? ov.w : 0), ov.y + Math.max(0, (ov.h - ov.size * 1.2) / 2));
    ctx.restore();
  }
}
// beside a movie: a picture, time or date widget the code makes itself, as a layer that lies over what was made before it
function codeRunWidget(type, o) {
  const pic = (v) => String(v).replace(/^images\//, ''), at = (x, y) => ({ x: Math.round(+x || 0), y: Math.round(+y || 0), codeMade: true });
  if (type === 'IMG' && o.src) return newElement('IMG', { ...at(o.x, o.y), src: pic(o.src) });
  if (type === 'IMG_WEEK' && o.week_en) return newElement('IMG_WEEK', { ...at(o.x, o.y), images: o.week_en.map(pic) });
  for (const part of type === 'IMG_TIME' ? ['hour', 'minute', 'second'] : type === 'IMG_DATE' ? ['day', 'month'] : []) {
    const list = o[part + '_array'] || o[part + '_en_array'];
    if (list) return newElement(type, { ...at(o[part + '_startX'], o[part + '_startY']), part, images: list.map(pic), zero: o[part + '_zero'] ? 1 : 0, space: +o[part + '_space'] || 0, alignH: 'LEFT' });
  }
  return null;
}
// the files of the package as the code reads them: loops/<name>.bin is the movie of the .loop file (core/loops.js watchLoopName)
function codeRunFiles() {
  const open = new Map(), nameOf = (r) => 'loops/' + r.name.replace(/\.loop$/i, '').replace(/[^\w-]+/g, '_') + '.bin';
  let id = 0;
  return {
    openAssetsSync: ({ path }) => { const r = [...projectLoops.values()].find((x) => nameOf(x) === path); if (!r) return -1; open.set(++id, r.bytes); return id; },
    readSync: ({ fd, buffer, options: o = {} }) => { const at = o.position || 0, b = open.get(fd).subarray(at, at + (o.length == null ? buffer.byteLength : o.length)); new Uint8Array(buffer, o.offset || 0, b.length).set(b); return b.length; },
    closeSync: ({ fd }) => { open.delete(fd); return 0; },
  };
}
// what a few watch modules give the code in the editor
function codeRunModule(name) {
  const quiet = new Proxy(function () {}, { get: () => quiet, apply: () => 0, construct: () => quiet });
  const real = !codeRun || !codeRun.movie ? null : name === '@zos/fs' ? codeRunFiles() : name === './loop-decoder' ? loopLib : null;
  if (real) return new Proxy(real, { get: (t, k) => (k in t ? t[k] : quiet) });
  if (name === '@zos/sensor') {
    class Time {
      getSeconds() { return new Date().getSeconds(); } getMinutes() { return new Date().getMinutes(); } getHours() { return new Date().getHours(); } getFormatHour() { return new Date().getHours(); }
      getDate() { return new Date().getDate(); } getDay() { return new Date().getDay(); } getMonth() { return new Date().getMonth() + 1; } getFullYear() { return new Date().getFullYear(); }
      onPerMinute() {} onPerSecond() {} onPerDay() {}
    }
    return new Proxy({ Time }, { get: (t, k) => (k in t ? t[k] : quiet) });
  }
  return new Proxy({}, { get: () => quiet });
}
function codeRunImports(src) {
  // import { A as B, C } from 'mod'  →  const { A: B, C } = __mod('mod');   import X from 'mod'  →  const X = __mod('mod')
  return String(src || '').split('\n').map((line) => {
    let m = /^\s*import\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"]\s*;?\s*$/.exec(line);
    if (m) return `const { ${m[1].split(',').map((s) => s.trim()).filter(Boolean).map((s) => s.replace(/\s+as\s+/, ': ')).join(', ')} } = __mod(${JSON.stringify(m[2])});`;
    m = /^\s*import\s+([\w$]+)\s+from\s*['"]([^'"]+)['"]\s*;?\s*$/.exec(line);
    if (m) return `const ${m[1]} = __mod(${JSON.stringify(m[2])});`;
    m = /^\s*import\s*\*\s*as\s+([\w$]+)\s+from\s*['"]([^'"]+)['"]\s*;?\s*$/.exec(line);   // import * as ns from 'mod'
    if (m) return `const ${m[1]} = __mod(${JSON.stringify(m[2])});`;
    return line;
  }).join('\n');
}
// LAYOUT.<handle> for the code, the same table the export writes (core/codegen.js codeLayout)
function codeLayout() {
  const n = (v) => Math.round(+v || 0), out = { screen: { w: dev().w, h: dev().h } };
  for (const e of elements()) {
    if (!/^[A-Za-z_$][\w$]*$/.test(e.handle || '') || ['W', 'F'].includes(e.handle)) continue;
    const m = imgMeta(e.src || (e.images || []).find(Boolean) || (e.frames || []).find(Boolean)) || {};
    out[e.handle] = { x: n(e.x), y: n(e.y), w: n(e.w) || n(m.width), h: n(e.h) || n(m.height), imgW: n(m.width), imgH: n(m.height) };
  }
  return out;
}
// A face that plays a .loop movie gets the real movie, and its preview-only layers are missing as on the watch; stand: it did not start, show those instead.
function startCodeRun(stand) {
  if (!project || codeRun) return;
  const before = project.userCodeBefore || '', code = project.userCode || '';
  if (!code.trim() && !before.trim()) { status('There is no code to run: add some under Watchface ▸ Code of your own…', true); return; }
  // userCodeBefore runs first on the watch (before the layers), so what it makes is drawn under the layers here too
  codeRun = { touched: new Map(), picks: new Map(), timers: new Set(), made: new Set(), buttons: [], raf: 0, phase: before.trim() ? 'before' : 'main', movie: stand !== true && loopRecords().length > 0 };
  const run = codeRun;
  const report = (where, e) => { status(`Code (${where}): ${e && e.message ? e.message : e}`, true); try { console.error('[code]', where, e); } catch (x) { /* no console */ } };
  const guard = (f, where) => (...a) => { if (codeRun !== run) return; try { return f(...a); } catch (e) { report(where, e); } };
  const names = (obj) => new Proxy(obj, { get: (t, k) => (k in t ? t[k] : String(k)) });
  const W = {}, F = {}, LAYOUT = codeLayout();
  // a preview-only still of what the code draws would sit under the real thing: hide it while the code runs
  for (const e of elements()) if (e.previewOnly) codeRunSet(e, 'visible', false);
  for (const e of elements()) {
    if (!/^[A-Za-z_$][\w$]*$/.test(e.handle || '') || ['W', 'F'].includes(e.handle) || (run.movie && e.previewOnly)) continue;
    W[e.handle] = e.kind === 'CANVAS' ? codeRunCanvas(run, { x: e.x, y: e.y, w: e.w, h: e.h, layer: e }, guard) : codeRunStub(e);
    const v = variantList(e);
    if (v) F[e.handle] = v.map((n) => `images/${n}`);
  }
  const ui = {
    prop: names({ MORE: 'MORE' }), widget: names({}), align: names({}), show_level: names({}), anim_status: names({}),
    event: names({}), data_type: names({}), text_style: names({}), system_status: names({}), edit_type: names({}),
    createWidget(type, opts) {
      if (type === 'WIDGET_DELEGATE' && opts && run.movie) { run.wake = opts; return codeRunStub(null); }
      if (type === 'WIDGET_DELEGATE' && opts) { setTimeout(guard(() => opts.resume_call && opts.resume_call(), 'resume_call'), 0); return codeRunStub(null); }
      // a tap zone / button: remember where it is, a click on the preview runs its click_func
      if (type === 'BUTTON' && opts && opts.click_func) { run.buttons.push({ x: +opts.x || 0, y: +opts.y || 0, w: +opts.w || 0, h: +opts.h || 0, fn: guard(opts.click_func, 'click_func') }); return codeRunStub(null); }
      // a CANVAS or TEXT the code makes itself is drawn on top of the preview (render ▸ codeRunOverlays), gone again on Stop
      if (type === 'CANVAS' && opts) return codeRunCanvas(run, opts, guard);
      if (type === 'TEXT' && opts) return codeRunText(run, opts);
      if (run.movie) { const e = codeRunWidget(type, opts || {}); if (e) { const ov = { kind: 'layer', e }; (run.overlays = run.overlays || []).push(ov); codeRunRender(); return codeRunStub(e, ov); } }
      // a picture the code makes itself (a game's tiles and sprites) is drawn as a temporary layer on top, gone again on Stop
      if (type === 'IMG' && opts && opts.src) {
        const e = newElement('IMG', { name: 'Code picture', x: Math.round(+opts.x || 0), y: Math.round(+opts.y || 0), src: String(opts.src).replace(/^images\//, ''), codeMade: true });
        project.elements.push(e);
        run.made.add(e);
        codeRunRender();
        return codeRunStub(e);
      }
      return codeRunStub(null);
    },
    deleteWidget(w) {
      const ov = w && w.__ov;
      if (ov) { run.overlays = (run.overlays || []).filter((x) => x !== ov); if (ov.layer) run.layerCanvases.delete(ov.layer); codeRunRender(); return; }
      const e = w && w.__layer;
      if (e && run.movie) { codeRunSet(e, 'visible', false); return; }   // a layer of the face: back again on Stop
      if (!e || !run.made.has(e)) return;
      run.made.delete(e);
      const i = project.elements.indexOf(e);
      if (i >= 0) project.elements.splice(i, 1);
      codeRunRender();
    },
  };
  const timers = {
    setInterval: (f, ms) => { const id = setInterval(guard(f, 'setInterval'), ms); run.timers.add(id); return id; },
    setTimeout: (f, ms) => { const id = setTimeout(guard(f, 'setTimeout'), ms); run.timers.add(id); return id; },
    clearInterval: (id) => { clearInterval(id); run.timers.delete(id); },
    clearTimeout: (id) => { clearTimeout(id); run.timers.delete(id); },
  };
  const px = (n) => n, pxv = (n) => Math.round(n), A = (p) => `images/${p}`;
  const say = (level) => (...a) => {
    const text = a.map((x) => (typeof x === 'string' ? x : (() => { try { return JSON.stringify(x); } catch (e) { return String(x); } })())).join(' ');
    try { console[level]('[code]', text); } catch (e) { /* no console */ }
    if (codeRun === run) status(`Code: ${text}`, level === 'error');
  };
  const codeConsole = { log: say('log'), info: say('log'), warn: say('warn'), error: say('error') };
  try {
    // wrapped in its own function: the code may declare any name (e.g. its own `timer`) without clashing with the stand-ins passed in
    const body = '(function () {\n' + codeRunImports(project.userImports) + '\n' + (before.trim() ? before + '\n;__dcMain();\n' : '') + code + '\n})()';
    const fn = new Function('ui', 'px', 'pxv', 'A', 'W', 'F', 'LAYOUT', 'setInterval', 'setTimeout', 'clearInterval', 'clearTimeout', '__mod', 'timer', 'hmUI', 'console', '__dcMain', body);
    fn(ui, px, pxv, A, W, F, LAYOUT, timers.setInterval, timers.setTimeout, timers.clearInterval, timers.clearTimeout, codeRunModule, undefined, undefined, codeConsole, () => { run.phase = 'main'; });
    // a movie starts as at a waking of the watch: out of view, then in view again
    if (run.wake) { guard(() => run.wake.pause_call && run.wake.pause_call(), 'pause_call')(); guard(() => run.wake.resume_call && run.wake.resume_call(), 'resume_call')(); }
  } catch (e) { report('start', e); if (run.movie) { stopCodeRun(); startCodeRun(true); return; } }
  syncRunButton();
  status('Code is running in the preview. Stop it to get your layers back as they were.');
}
function stopCodeRun() {
  if (!codeRun) return;
  const run = codeRun;
  codeRun = null;
  for (const id of run.timers) { clearInterval(id); clearTimeout(id); }
  if (run.raf) cancelAnimationFrame(run.raf);
  if (project && run.made.size) project.elements = project.elements.filter((e) => !run.made.has(e));
  for (const [e, t] of run.touched) for (const [k, v] of Object.entries(t)) { if (v === undefined) delete e[k]; else e[k] = v; }
  syncRunButton();
  if (project) render();
}
function syncRunButton() {
  const b = $('btnRunCode');
  if (!b) return;
  const has = !!(project && ((project.userCode || '').trim() || (project.userCodeBefore || '').trim()));
  b.disabled = !has && !codeRun;
  b.classList.toggle('on', !!codeRun);
  b.textContent = codeRun ? '■ Stop code' : '▶ Run code';
}
$('btnRunCode').onclick = () => { if (codeRun) { stopCodeRun(); status('Code stopped; layers restored.'); } else startCodeRun(); };

$('themeClose').onclick = () => { $('themeModal').hidden = true; };
$('btnThemeRemove').onclick = () => {
  pushHistory();
  clearThemeImages();
  refreshPanels(); render(); scheduleCode();
  $('themeModal').hidden = true;
  status('Colour themes removed.');
};
$('themeGo').onclick = async () => {
  const list = themeChips.filter((c) => c.checked).map((c) => ({ name: c.name, color: c.color }));
  const acc = $('themeAccent').value.trim();
  $('themeMsg').textContent = 'Working…';
  pushHistory();
  const res = await generateThemes(list, acc);
  if (res.error) { $('themeMsg').textContent = res.error; return; }
  themeIdx = 1;
  // the wearer needs something to tap: a zone over the top of the face, easy to move
  let added = false;
  if (!elements().some((e) => e.kind === 'TAP' && e.action === 'theme')) {
    const d = dev();
    elements().push(newElement('TAP', { action: 'theme', show: 'normal', x: Math.round(d.w / 2 - 60), y: 20, w: 120, h: 50, name: 'Tap: next colour theme' }));
    added = true;
  }
  refreshPanels(); render(); scheduleCode();
  $('themeModal').hidden = true;
  status(`Made ${res.themes} colour theme(s) from the accent ${res.accent}: ${res.recolored} pictures recoloured.${added ? ' A Tap zone “next colour theme” was added — move it where the wearer should tap.' : ''}`);
};
$('themeSel').onchange = (ev) => { themeIdx = +ev.target.value || 0; if (project) render(); };

// -------------------------------------------------------------- project lifecycle --
function freshProject(name, target) {
  return {
    version: 1,
    name: name || 'My watchface',
    device: target,
    appId: 2000000 + Math.floor(Math.random() * 900000),
    vender: 'dialcraft',
    description: '',
    font: glyphFont,
    language: 'en-US',
    i18n: { languages: [], names: {}, strings: {}, meta: {} },
    fonts: [],
    groups: {},
    elements: [],
    images: [],
    savePath: null,
  };
}
function resetTestData() {
  testData = {};
  editPick = {};
  sysStatus = { ...SYS_STATUS_DEFAULT };
  for (const d of DATA_TYPES) {
    if (d.preview != null) testData[d.key] = d.preview;
  }
  clock = { ...REF_CLOCK };
  dateParts = { ...REF_DATE };
}
let newFaceMode = 'new';
function fillDeviceSelect(sel) {
  sel.innerHTML = '';
  const groups = {};
  for (const d of DEVICES) {
    const label = d.shape === 'r' ? 'Round' : d.shape === 's' ? 'Square' : 'Band';
    if (!groups[label]) { groups[label] = document.createElement('optgroup'); groups[label].label = label; sel.appendChild(groups[label]); }
    const o = document.createElement('option');
    o.value = d.target; o.textContent = d.label;
    groups[label].appendChild(o);
  }
}
function openNewFaceDialog() {
  newFaceMode = 'new';
  $('newFaceModal').querySelector('h3').textContent = 'New watchface';
  $('newFaceName').value = '';
  $('newFaceCreate').textContent = 'Create';
  $('newFaceTemplate').closest('.row').style.display = '';
  if (!project) $('newFaceDevice').value = DEVICES[0].target;
  $('newFaceModal').hidden = false;
  $('newFaceName').focus();
}
function openConvertDialog() {
  if (!project) return;
  newFaceMode = 'convert';
  $('newFaceModal').querySelector('h3').textContent = 'Change device';
  $('newFaceName').value = project.name || '';
  $('newFaceCreate').textContent = 'Convert';
  $('newFaceTemplate').closest('.row').style.display = 'none';
  $('newFaceDevice').value = project.device;
  $('newFaceModal').hidden = false;
}
$('btnNew').onclick = async () => { if (await guardUnsaved()) openNewFaceDialog(); };
$('btnEmptyNew').onclick = openNewFaceDialog;
$('btnEmptyOpenProject').onclick = () => $('btnOpen').click();
$('projDevice').onclick = openConvertDialog;
$('newFaceCancel').onclick = () => { $('newFaceModal').hidden = true; };
$('newFaceCreate').onclick = async () => {
  const name = $('newFaceName').value.trim() || 'My watchface';
  const target = $('newFaceDevice').value;
  $('newFaceModal').hidden = true;
  if (newFaceMode === 'convert') { await convertProject(target, name); return; }
  const template = $('newFaceTemplate').value;
  await createProject(name, target, template);
};
async function createProject(name, target, template) {
  project = freshProject(name, target);
  project.font = glyphFont;
  project.images = [];
  imgCache.clear();
  clearBakeCache();
  selectedId = null; multiSel = new Set();
  past = []; future = []; updateHistoryButtons(); setDirty(true);
  resetTestData();
  glyphFont = project.font;
  $('projFont').value = glyphFont;
  setEmptyState(); refreshPanels(); render();
  if (template === 'digital') { await clockPreset(false); }
  else if (template === 'analog') { await analogPreset(); }
  else if (template === 'health') {
    await dataTextPreset('STEP', 'Steps', null);
    await dataTextPreset('HEART', 'Heart rate', ['bpm', 'bpm']);
    await dataTextPreset('BATTERY', 'Battery', ['percent', '%']);
  }
  status(`New watchface “${name}” on ${dev().name}.`);
  refreshPanels(); render(); scheduleCode();
}
// ---- Change device ----
// The face is scaled as ONE picture: a single factor for every position, size and image, centred on the new screen. That keeps each layer where it sits on the
// artwork (digits inside a painted display, hands on their dial) and circles round, even when the two screens have slightly different proportions
// (390×450 → 432×514 is 1.108 across, 1.142 down). The few px this leaves free on two sides are filled by growing whatever ran to the edge of the old screen.
const CONVERT_LEN = {                                   // lengths: scaled, never moved
  '*': ['w', 'h', 'aidPad', 'boxPad', 'boxRadius'],
  IMG: ['posX', 'posY', 'centerX', 'centerY'],          // posX/Y and the pivot are counted inside the picture
  IMG_LEVEL: ['posX', 'posY'], IMG_CLICK: ['posX', 'posY'],
  IMG_POINTER: ['x', 'y'],                              // the pivot inside the pointer picture
  DATE_POINTER: ['posX', 'posY'],
  TIME_POINTER: ['hourPivotX', 'hourPivotY', 'minutePivotX', 'minutePivotY', 'secondPivotX', 'secondPivotY'],
  TEXT: ['size', 'lineSpace', 'charSpace', 'outlineWidth'],
  TAP: ['radius', 'textSize'], BAR: ['length', 'lineWidth'], PAI_CHART: ['labelSize'],
  EDIT_SLOT: ['tipsX', 'tipsY', 'tipsWidth', 'tipsMargin', 'tipsFontSize'],
  FILL_RECT: ['radius'], STROKE_RECT: ['radius', 'lineWidth'], CIRCLE: ['radius'],
  ARC: ['radius', 'lineWidth'], ARC_PROGRESS: ['radius', 'lineWidth'],
};
const CONVERT_POS = {                                   // points on the screen: [x field, y field]
  '*': [['x', 'y']],
  IMG_POINTER: [['centerX', 'centerY']],
  TIME_POINTER: [['x', 'y'], ['centerX', 'centerY']],
  DATE_POINTER: [['x', 'y'], ['centerX', 'centerY'], ['scaleX', 'scaleY'], ['coverX', 'coverY']],
  CIRCLE: [['x', 'y'], ['centerX', 'centerY']], ARC_PROGRESS: [['x', 'y'], ['centerX', 'centerY']],
  IMG_TIME: [['x', 'y'], ['amX', 'amY'], ['pmX', 'pmY']],
};
const CONVERT_GLYPH = ['size', 'outlineWidth', 'borderWidth', 'shadowX', 'shadowY', 'shadowBlur'];
function fitDevice(from, to) {
  const k = Math.min(to.w / from.w, to.h / from.h);
  const ox = (to.w - from.w * k) / 2, oy = (to.h - from.h * k) / 2;
  return {
    k, ox, oy,
    px: (v) => Math.round(+v * k + ox), py: (v) => Math.round(+v * k + oy),
    // a length that was there never disappears (a 1-px line stays 1 px)
    len: (v) => { const n = Math.round(+v * k); return n === 0 && +v ? Math.sign(+v) : n; },
  };
}
// the four screen edges a box ran up to, only counting an edge when the box spans the whole screen along it (a background, a strip, a footer)
function screenEdges(b, D) {
  const l = b.x <= 1, t = b.y <= 1, r = b.x + b.w >= D.w - 1, bt = b.y + b.h >= D.h - 1;
  return { l: l && t && bt, r: r && t && bt, t: t && l && r, b: bt && l && r };
}
// a picture resampled to w×h, with its outermost pixels carried on for `pad` px on each side (mirrored artwork would repeat a logo near the edge)
function resampleImage(im, w, h, pad) {
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  const c = cv.getContext('2d');
  c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
  c.drawImage(im, 0, 0, w, h);
  if (!pad || !(pad.l || pad.r || pad.t || pad.b)) return cv;
  const out = document.createElement('canvas');
  out.width = w + pad.l + pad.r; out.height = h + pad.t + pad.b;
  const o = out.getContext('2d');
  // [from, length, to, length] for the near strip, the picture and the far strip
  const cols = [[0, 1, 0, pad.l], [0, w, pad.l, w], [w - 1, 1, pad.l + w, pad.r]];
  const rows = [[0, 1, 0, pad.t], [0, h, pad.t, h], [h - 1, 1, pad.t + h, pad.b]];
  o.imageSmoothingEnabled = false;
  for (const [sx, sw, x, dw] of cols) for (const [sy, sh, y, dh] of rows) if (dw && dh) o.drawImage(cv, sx, sy, sw, sh, x, y, dw, dh);
  return out;
}
function convertPictures(e) {
  if (e.kind === 'IMG') return [...new Set([e.src, ...(e.images || [])].filter(Boolean))];
  if (e.kind === 'IMG_ANIM') return (e.frames || []).filter(Boolean);
  if (e.kind === 'IMG_LEVEL') return (e.images || []).filter(Boolean);
  return null;
}
// Which edge-to-edge picture layers grow, and by how much: Map(layer → pad). A wide gap (square → band) stays empty: that much smeared artwork would show.
function planEdgePads(from, to, F) {
  const plan = new Map(), byName = new Map();
  for (const e of elements()) {
    const names = convertPictures(e);
    if (!names || !names.length || +e.angle || +e.posX || +e.posY || e.solarDial?.role === 'marker') continue;
    const m = imgMeta(names[0]);
    if (!m || names.some((n) => { const q = imgMeta(n); return !q || q.width !== m.width || q.height !== m.height; })) continue;
    const b = elBox(e);
    const edge = screenEdges({ x: b.x, y: b.y, w: Math.min(b.w, m.width), h: Math.min(b.h, m.height) }, from);
    const x = F.px(b.x), y = F.py(b.y), w = F.len(m.width), h = F.len(m.height);
    const side = (on, gap, full) => (on && gap > 0 && gap <= full * 0.1 ? gap : 0);
    const pad = { l: side(edge.l, x, to.w), t: side(edge.t, y, to.h), r: side(edge.r, to.w - x - w, to.w), b: side(edge.b, to.h - y - h, to.h) };
    if (pad.l || pad.r || pad.t || pad.b) { plan.set(e, pad); for (const n of names) byName.set(n, pad); }
  }
  // a picture drawn elsewhere too, without the same growth, keeps its plain size everywhere
  const same = (a, b) => a && b && ['l', 'r', 't', 'b'].every((s) => a[s] === b[s]);
  for (let again = true; again;) {
    again = false;
    for (const [e, pad] of plan) {
      const names = convertPictures(e);
      if (names.every((n) => same(byName.get(n), pad) && glyphUsersOf([n], e).every((u) => same(plan.get(u), pad)))) continue;
      plan.delete(e); again = true;
    }
  }
  return plan;
}
function convertElement(e, from, to, F, pad) {
  const box = elBox(e), hadW = +e.w, hadH = +e.h;
  // digits: the step from one digit to the next is what has to scale, so rounding each cell never adds up along the value
  const spKey = e.kind === 'TEXT_IMG' ? 'hSpace' : (e.kind === 'IMG_TIME' || e.kind === 'IMG_DATE') ? 'space' : null;
  const cell = spKey ? setCell(e) : null;
  if (cell && cell.any && e[spKey] != null) e[spKey] = Math.round((cell.w + (+e[spKey] || 0)) * F.k) - F.len(cell.w);
  if (e.kind === 'IMG_PROGRESS' && e.spread != null) e.spread = F.len(e.spread);
  if (Array.isArray(e.positions)) e.positions = e.positions.map((q) => [F.px(q[0]), F.py(q[1]), ...q.slice(2)]);
  const link = e.link ? { x: e.link.x != null ? e.link.x === e.x : null, y: e.link.y != null ? e.link.y === e.y : null } : null;
  for (const [kx, ky] of CONVERT_POS[e.kind] || CONVERT_POS['*']) {
    if (e[kx] != null) e[kx] = F.px(e[kx]);
    if (e[ky] != null) e[ky] = F.py(e[ky]);
  }
  for (const key of [...CONVERT_LEN['*'], ...(CONVERT_LEN[e.kind] || [])]) if (+e[key]) e[key] = F.len(e[key]);
  if (e.link) {   // a linked layer remembers where it was put; a different place means "moved by hand"
    if (link.x != null) e.link.x = link.x ? e.x : F.px(e.link.x);
    if (link.y != null) e.link.y = link.y ? e.y : F.py(e.link.y);
    if (+e.link.gap) e.link.gap = F.len(e.link.gap);
  }
  if (e.glyph) for (const key of CONVERT_GLYPH) if (+e.glyph[key]) e.glyph[key] = F.len(e.glyph[key]);
  if (e.solarDial && e.solarDial.radius) {
    const d = e.solarDial;
    d.centerX = +d.centerX * F.k + F.ox; d.centerY = +d.centerY * F.k + F.oy;
    d.radius = F.len(d.radius); if (d.trackRadius) d.trackRadius = F.len(d.trackRadius);
  }
  if (pad) {
    e.x = F.px(box.x) - pad.l; e.y = F.py(box.y) - pad.t;
    if (hadW) e.w += pad.l + pad.r;
    if (hadH) e.h += pad.t + pad.b;
    if (+e.centerX) e.centerX += pad.l;
    if (+e.centerY) e.centerY += pad.t;
  }
  if (pad || e.kind === 'IMG') {   // a picture cut by its box at the screen edge still reaches the new edge
    const names = convertPictures(e) || [], m = imgMeta(names[0]), edge = screenEdges(box, from);
    if (m && hadW && edge.r) e.w = Math.max(e.w, Math.min(to.w - e.x, F.len(m.width)));
    if (m && hadH && edge.b) e.h = Math.max(e.h, Math.min(to.h - e.y, F.len(m.height)));
  } else if (e.kind === 'FILL_RECT' || e.kind === 'STROKE_RECT' || e.kind === 'TAP' || e.kind === 'CANVAS' || e.kind === 'LOOP') {
    const edge = screenEdges(box, from);
    const r = Math.max(e.x + e.w, edge.r ? to.w : -Infinity), b = Math.max(e.y + e.h, edge.b ? to.h : -Infinity);
    if (edge.l) e.x = Math.min(e.x, 0);
    if (edge.t) e.y = Math.min(e.y, 0);
    e.w = r - e.x; e.h = b - e.y;
  }
}
async function convertProject(target, name) {
  const from = dev();
  const to = DEVICES.find((d) => d.target === target);
  if (!to) return;
  stopCodeRun();
  pushHistory();
  project.name = name || project.name;
  const resized = to.w !== from.w || to.h !== from.h;
  const notes = [];
  if (resized) {
    const F = fitDevice(from, to);
    const pads = planEdgePads(from, to, F);
    const padOf = new Map();
    for (const [e, pad] of pads) for (const n of convertPictures(e)) padOf.set(n, pad);
    // the layers first: their boxes are measured on the pictures at their old size
    for (const e of elements()) convertElement(e, from, to, F, pads.get(e));
    let missed = 0;
    for (const it of project.images) {
      const im = imgCache.get(it.name);
      if (!im) { missed++; continue; }
      const cv = resampleImage(im, Math.max(1, F.len(it.width)), Math.max(1, F.len(it.height)), padOf.get(it.name.replace(/__t\d+\.png$/i, '.png')));
      it.url = cv.toDataURL('image/png'); it.width = cv.width; it.height = cv.height;
    }
    clearBakeCache();
    // the pictures were resampled: Save must not write them over the original project
    project.savePath = null;
    project.device = target;
    await loadAllImages();
    notes.push(`Layout and pictures scaled ×${F.k.toFixed(3)}; Save asks for a new folder, so the original stays as it is.`);
    if (missed) notes.push(`${missed} picture(s) could not be read and kept their size.`);
    const own = `${project.userCodeBefore || ''}\n${project.userCode || ''}`;
    if (own.trim() && !/\bLAYOUT\b/.test(own)) {
      notes.push(`This face has its own code: numbers written in it (positions, sizes) are still for ${from.w}×${from.h} — adjust them, or read them from LAYOUT.<handle> so they follow the layers.`);
    }
  }
  project.device = target;
  refreshPanels(); render(); scheduleCode();
  status(`Converted “${project.name}” from ${from.name} to ${to.name}. ${notes.join(' ')}`.trim());
}
$('btnCloseProject').onclick = async () => {
  if (!await guardUnsaved()) return;
  stopCodeRun();
  project = null; selectedId = null; multiSel = new Set();
  imgCache.clear();
  past = []; future = []; updateHistoryButtons();
  setEmptyState(); refreshPanels(); renderRecents(); updateTitle();
  status('');
};
$('btnCloseProjectHead').onclick = (ev) => { ev.stopPropagation(); $('btnCloseProject').onclick(); };
$('inpName').oninput = (ev) => { if (!project) return; project.name = ev.target.value; setDirty(true); scheduleCode(); };
$('inpDesc').oninput = (ev) => { if (!project) return; project.description = ev.target.value; setDirty(true); scheduleCode(); };
$('inpAppId').oninput = (ev) => { if (!project) return; project.appId = +ev.target.value || 0; setDirty(true); scheduleCode(); };
// The language decides how weekday and month names are written when a glyph set
// is generated (Intl, so every locale the browser knows works — no table here).
// ----------------------------------------------------------- translations --
// A dialog with one table per kind of text: store info, weekday names, month names and the texts of the layers. Every column is a
// language (the project language first); every cell shows the built-in value until it is typed over. Nothing changes until Apply.
let trDraft = null, trTab = 'week';
const TR_FORMS = [{ id: 'short', label: 'Short' }, { id: 'long', label: 'Full' }];
function trClone() {
  const i = i18nOf();
  return JSON.parse(JSON.stringify({ defaultLang: defaultLangCode(), languages: extraLanguages(), names: i.names, strings: i.strings, meta: i.meta, fallback: i.fallback || {}, missing: i.missing || 'compose' }));
}
function trDefault() { return (trDraft && trDraft.defaultLang) || defaultLangCode(); }
function trLanguages() { return [trDefault(), ...trDraft.languages.filter((c) => c !== trDefault())]; }
function trLabelOf(code) { const z = zeppLanguage(code); return z ? z.label : code; }
function trTextLayers() { return elements().filter((e) => e.kind === 'TEXT' && !e.dataType && String(e.text || '').trim()); }
function trBakedLayers() { return elements().filter((e) => (e.kind === 'TEXT' && !e.dataType && e.bakedImage) || (e.kind === 'IMG' && /^symbol_/.test(e.src || ''))); }
function trCell(value, placeholder, onInput) {
  const td = document.createElement('td');
  const inp = document.createElement('input');
  inp.type = 'text'; inp.value = value || ''; inp.placeholder = placeholder || '';
  inp.className = value ? 'edited' : '';
  inp.oninput = () => { inp.classList.toggle('edited', inp.value !== ''); onInput(inp.value); };
  td.appendChild(inp);
  return td;
}
function trHead(table, firstLabel) {
  const tr = document.createElement('tr');
  const th0 = document.createElement('th'); th0.textContent = firstLabel; tr.appendChild(th0);
  for (const c of trLanguages()) { const th = document.createElement('th'); th.textContent = (zeppLanguage(c) ? zeppLanguage(c).label : c) + (c === trDefault() ? ' (default)' : ''); th.title = c; th.title = trLabelOf(c); tr.appendChild(th); }
  table.appendChild(tr);
}
function trNamesTable(kind) {
  const host = document.createElement('div');
  for (const f of TR_FORMS) {
    const sec = document.createElement('div'); sec.className = 'i18n-sec'; sec.textContent = f.label + (kind === 'week' ? ' weekday names' : ' month names');
    host.appendChild(sec);
    const table = document.createElement('table'); table.className = 'i18n-table';
    trHead(table, kind === 'week' ? 'Day' : 'Month');
    const en = builtInNames(kind, 'en-US', f.id);
    const keyName = `${kind}.${f.id}`;
    for (let i = 0; i < I18N_COUNT[kind]; i++) {
      const tr = document.createElement('tr');
      const k = document.createElement('td'); k.className = 'key'; k.textContent = en[i] || String(i + 1); tr.appendChild(k);
      for (const c of trLanguages()) {
        const row = (trDraft.names[keyName] = trDraft.names[keyName] || {});
        const arr = (row[c] = row[c] || []);
        const built = builtInNames(kind, localeKnown(intlTagOf(c)) ? intlTagOf(c) : 'en-US', f.id)[i] || '';
        tr.appendChild(trCell(arr[i] || '', built, (v) => { arr[i] = v; }));
      }
      table.appendChild(tr);
    }
    host.appendChild(table);
  }
  return host;
}
function trStoreTable() {
  const table = document.createElement('table'); table.className = 'i18n-table';
  trHead(table, 'Store info');
  for (const [key, label, ph, max] of [['appName', 'Name', project.name || 'Watchface', 60], ['description', 'Description (120 characters)', project.description || '', 120]]) {
    const tr = document.createElement('tr');
    const k = document.createElement('td'); k.className = 'key'; k.textContent = label; tr.appendChild(k);
    for (const c of trLanguages()) {
      const m = (trDraft.meta[key] = trDraft.meta[key] || {});
      const td = trCell(m[c] || '', ph, (v) => { m[c] = v.slice(0, max); });
      td.querySelector('input').maxLength = max;
      tr.appendChild(td);
    }
    table.appendChild(tr);
  }
  return table;
}
function trLabelsTable() {
  const host = document.createElement('div');
  const layers = trTextLayers();
  if (!layers.length) {
    const p = document.createElement('div'); p.className = 'muted'; p.textContent = 'No text layers with a fixed text yet. Add a Text layer and type its text: it appears here so every language can have its own wording.';
    host.appendChild(p);
  } else {
    const table = document.createElement('table'); table.className = 'i18n-table';
    trHead(table, 'Text layer');
    for (const e of layers) {
      const tr = document.createElement('tr');
      const k = document.createElement('td'); k.className = 'key'; k.textContent = e.name || 'Text'; tr.appendChild(k);
      for (const c of trLanguages()) {
        if (c === trDefault()) {
          const td = document.createElement('td'); const inp = document.createElement('input'); inp.type = 'text'; inp.value = e.text || ''; inp.readOnly = true; inp.title = 'The text of the layer itself (edit it in Properties)'; td.appendChild(inp); tr.appendChild(td);
        } else {
          const m = (trDraft.strings[e.id] = trDraft.strings[e.id] || {});
          tr.appendChild(trCell(m[c] || '', e.text || '', (v) => { m[c] = v; }));
        }
      }
      table.appendChild(tr);
    }
    host.appendChild(table);
  }
  const baked = trBakedLayers();
  if (baked.length) {
    const p = document.createElement('div'); p.className = 'muted'; p.style.marginTop = '8px';
    p.textContent = `${baked.length} layer${baked.length === 1 ? ' is' : 's are'} text drawn as a picture (${baked.map((e) => e.name).slice(0, 4).join(', ')}${baked.length > 4 ? '…' : ''}): the watch cannot translate those. Use a plain Text layer for words that need translating.`;
    host.appendChild(p);
  }
  return host;
}
function trFontFamily() {
  const l = elements().find((e) => labelKind(e) && glyphSpecForLayer(e));
  if (l) {
    if (l.labelFont && fontFamilies().includes(l.labelFont)) return l.labelFont;
    const f = glyphStyle(l).font;
    if (f && f !== IMPORTED_FONT) return f;
  }
  return (project && project.font) || glyphFont;
}
// every non-ASCII letter the project's languages and typed texts need, with the plain letter it falls back to
function trLetters() {
  const set = new Set();
  const add = (t) => { for (const ch of String(t || '')) if (ch.codePointAt(0) > 0x7e && /\p{L}/u.test(ch)) set.add(ch); };
  for (const c of trLanguages()) { add(languageChars(intlTagOf(c))); add(languageChars(c)); }
  for (const row of Object.values(trDraft.names)) for (const arr of Object.values(row)) for (const t of arr || []) add(t);
  for (const m of Object.values(trDraft.strings)) for (const t of Object.values(m)) add(t);
  return [...set].sort((a, b) => a.codePointAt(0) - b.codePointAt(0));
}
function trLettersTable() {
  const host = document.createElement('div');
  const fam = trFontFamily();
  const intro = document.createElement('div'); intro.className = 'muted';
  intro.textContent = `Some fonts have no Ț, Ș, Ă, Ł … Those letters are drawn another way, never with a different typeface. Font used for the names: ${fam}.`;
  host.appendChild(intro);
  const row = document.createElement('div'); row.className = 'i18n-bar';
  const lab = document.createElement('span'); lab.textContent = 'When the font lacks a letter:'; row.appendChild(lab);
  const sel = document.createElement('select');
  for (const [v, t] of [['compose', 'Draw the font\'s letter + accent; the plain letter below if that is not possible (recommended)'], ['plain', 'Always use the plain letter from the table'], ['system', 'Let a system font fill in (two typefaces in one word)']]) { const o = document.createElement('option'); o.value = v; o.textContent = t; sel.appendChild(o); }
  sel.value = trDraft.missing || 'compose';
  sel.onchange = () => { trDraft.missing = sel.value; trRender(); };
  row.appendChild(sel); host.appendChild(row);
  const letters = trLetters();
  if (!letters.length) { const p = document.createElement('div'); p.className = 'muted'; p.textContent = 'The languages you chose only use plain letters.'; host.appendChild(p); return host; }
  const table = document.createElement('table'); table.className = 'i18n-table';
  const hr = document.createElement('tr');
  for (const t of ['Letter', 'Plain letter (editable)', `In ${fam}`]) { const th = document.createElement('th'); th.textContent = t; hr.appendChild(th); }
  table.appendChild(hr);
  for (const ch of letters) {
    const tr = document.createElement('tr');
    const k = document.createElement('td'); k.className = 'key'; k.textContent = ch; k.style.fontSize = '16px'; tr.appendChild(k);
    const auto = plainLetterOf(ch, false);
    tr.appendChild(trCell((trDraft.fallback || (trDraft.fallback = {}))[ch] || '', auto, (v) => { trDraft.fallback[ch] = v; trRender(); }));
    const st = document.createElement('td'); st.className = 'key';
    const own = (trDraft.fallback || {})[ch] || auto;
    st.textContent = fontHas(fam, ch) ? '✓ the font draws it' : (own ? `✕ not in the font → ${own}` : '✕ not in the font');
    st.style.color = fontHas(fam, ch) ? '#6fcf97' : '#ffb454';
    tr.appendChild(st); table.appendChild(tr);
  }
  host.appendChild(table);
  return host;
}
function trRender() {
  if (!trDraft) return;
  const langs = trLanguages();
  $('i18nCount').textContent = `· ${langs.length} language${langs.length === 1 ? '' : 's'}`;
  const chips = $('i18nChips'); chips.innerHTML = '';
  for (const c of langs) {
    const chip = document.createElement('span'); chip.className = 'i18n-chip' + (c === trDefault() ? ' def' : ''); chip.title = c;
    chip.appendChild(document.createTextNode(`${trLabelOf(c)}${c === trDefault() ? ' · default' : ''}`));
    if (c !== trDefault()) { const x = document.createElement('button'); x.type = 'button'; x.textContent = '×'; x.title = 'Remove this language'; x.onclick = () => { trDraft.languages = trDraft.languages.filter((l) => l !== c); trRender(); }; chip.appendChild(x); }
    chips.appendChild(chip);
  }
  const def = $('i18nDefault'); def.innerHTML = '';
  for (const l of (META && META.languages) || []) { const o = document.createElement('option'); o.value = l.code; o.textContent = `${l.label} (${l.code})`; def.appendChild(o); }
  def.value = trDefault();
  def.onchange = () => { trDraft.defaultLang = def.value; trDraft.languages = trDraft.languages.filter((c) => c !== def.value); trRender(); };
  const sel = $('i18nAdd'); sel.innerHTML = '';
  const first = document.createElement('option'); first.value = ''; first.textContent = 'Add a language…'; sel.appendChild(first);
  for (const l of (META && META.languages) || []) { if (langs.includes(l.code)) continue; const o = document.createElement('option'); o.value = l.code; o.textContent = `${l.label} (${l.code})`; sel.appendChild(o); }
  const tabs = $('i18nTabs'); tabs.innerHTML = '';
  for (const [id, label] of [['week', 'Weekdays'], ['month', 'Months'], ['labels', 'Texts'], ['letters', 'Letters'], ['store', 'Store info']]) {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.className = trTab === id ? 'on' : ''; b.onclick = () => { trTab = id; trRender(); }; tabs.appendChild(b);
  }
  const body = $('i18nBody'); const top = body.scrollTop; body.innerHTML = '';
  body.appendChild(trTab === 'week' ? trNamesTable('week') : trTab === 'month' ? trNamesTable('month') : trTab === 'labels' ? trLabelsTable() : trTab === 'letters' ? trLettersTable() : trStoreTable());
  body.scrollTop = top;
  const imported = elements().filter((e) => labelKind(e) && (e.images || []).length && importedLabels(e)).length;
  $('i18nNote').textContent = trTab === 'week' || trTab === 'month'
    ? 'The pictures of every weekday / month layer are redrawn in each language with the layer\'s own font and size (Names and Case in Properties apply). A language the watch is not set to is never shown.' + (imported ? ` ${imported} layer${imported === 1 ? '' : 's'} came with ${imported === 1 ? 'its' : 'their'} own pictures: a name that matches one of them (accents ignored) reuses it, the others are drawn with Open Sans (or your imported font), sized and coloured like the face's letters.` : '')
    : trTab === 'letters' ? 'The table is used only for letters the chosen font does not have. Letters the font draws itself are never replaced.'
    : trTab === 'labels' ? 'Texts the watch shows by itself (data readings) follow the watch language already. A layer without a translation keeps its own text in every language.'
      : 'The name and description the Zepp app shows for the watchface, in each language.';
}
function openTranslations() {
  if (!project) return;
  trDraft = trClone(); trTab = trTab || 'week';
  trRender();
  $('i18nModal').hidden = false;
}
async function applyTranslations() {
  const d = trDraft; if (!d) return;
  // a name row nobody edited, and a text nobody translated, are not worth keeping
  for (const k of Object.keys(d.names)) { for (const c of Object.keys(d.names[k])) if (!(d.names[k][c] || []).some((x) => x)) delete d.names[k][c]; if (!Object.keys(d.names[k]).length) delete d.names[k]; }
  for (const id of Object.keys(d.strings)) { for (const c of Object.keys(d.strings[id])) if (!d.strings[id][c]) delete d.strings[id][c]; if (!Object.keys(d.strings[id]).length) delete d.strings[id]; }
  for (const k of Object.keys(d.meta)) { for (const c of Object.keys(d.meta[k])) if (!d.meta[k][c]) delete d.meta[k][c]; if (!Object.keys(d.meta[k]).length) delete d.meta[k]; }
  pushHistory();
  if (d.defaultLang && d.defaultLang !== defaultLangCode()) { project.language = d.defaultLang; d.languages = d.languages.filter((c) => c !== d.defaultLang); }
  for (const k of Object.keys(d.fallback || {})) if (!d.fallback[k]) delete d.fallback[k];
  project.i18n = { languages: d.languages, names: d.names, strings: d.strings, meta: d.meta, fallback: d.fallback || {}, missing: d.missing || 'compose' };
  $('i18nModal').hidden = true; trDraft = null;
  const layers = elements().filter((e) => labelKind(e) && glyphSpecForLayer(e) && (e.images || []).length && !importedLabels(e));
  const all = elements().filter((e) => labelKind(e) && (e.images || []).length);
  reuseReport = [];
  status(all.length ? 'Drawing the names in every language…' : 'Translations saved.');
  try {
    if (layers.length) await rerenderGlyphLayers(layers, { quiet: true });
    // layers whose default set is not drawn again still need their other languages; a face's own pictures are reused, never redrawn
    for (const e of all) if (importedLabels(e) || (extraLanguages().length ? !e.sets : e.sets)) await regenLanguageSets(e);
  } catch (err) { status('Could not draw the translations: ' + (err.message || err), true); return; }
  await loadAllImages();
  setDirty(true); refreshPanels(); render(); scheduleCode();
  const n = extraLanguages().length;
  // tell the user which letters had to fall back to a plain letter
  const need = new Set();
  for (const e of layers) { const fam = glyphStyle(e).font; for (const ch of languageChars(languageOf(e))) need.add(`${fam}\u0000${ch}`); for (const c of extraLanguages()) for (const ch of languageChars(intlTagOf(c))) need.add(`${fam}\u0000${ch}`); }
  const plain = new Map();
  for (const key of need) { const [fam, ch] = key.split('\u0000'); if (!fontHas(fam, ch)) { const pl = glyphPlan(fam, ch); if (pl.how === 'plain') plain.set(`${ch}→${pl.ch}`, fam); } }
  const fb = plain.size ? ` ${[...plain.keys()].join(' ')} drawn as plain letters (${[...new Set(plain.values())].join(', ')} has no such letters). Change them in Letters.` : '';
  // pictures that came with the face: how many names could reuse one
  const used = reuseReport.filter((r) => r.total);
  const ru = used.length ? ` ${[...new Set(used.map((r) => r.layer))].map((name) => `“${name}” came with its own pictures: ${used.filter((r) => r.layer === name).map((r) => `${r.code} ${r.reused} reused, ${r.drawn} drawn`).join(', ')} (drawn with ${used[0].font}, sized and coloured like the face's letters)`).join('; ')}.` : '';
  status((n ? `Translations applied: ${n + 1} languages. The watch shows the one it is set to.` : 'Back to one language.') + fb + ru);
  // the face has no font of its own and names had to be drawn: tell the user, once per Apply
  // (a font you imported into the project is the one meant to match, so it needs no notice)
  const fallback = used.filter((r) => r.drawn > 0 && !r.intentional && !customFont(r.font));
  if (n && fallback.length) showFontInfo(fallback);
}
// After a language is added to a face that came with only its pictures: say what was drawn with which font, and how to match the style
function showFontInfo(used) {
  const fonts = [...new Set(used.map((r) => r.font))];
  const drawn = used.reduce((n, r) => n + r.drawn, 0), reused = used.reduce((n, r) => n + r.reused, 0);
  const layers = [...new Set(used.map((r) => r.layer))];
  const langs = [...new Set(used.map((r) => (zeppLanguage(r.code) || { label: r.code }).label))];
  const esc = (t) => String(t).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  $('trFontInfoBody').innerHTML =
    `<p>This face came with its own pictures for ${layers.map((l) => `<b>${esc(l)}</b>`).join(', ')}, but not with the font they were made with, so Dialcraft cannot draw ${esc(langs.join(', '))} in the same letters.</p>`
    + `<ul><li>${reused ? `${reused} name${reused === 1 ? '' : 's'} reuse${reused === 1 ? 's' : ''} the face's own pictures (they read the same, accents ignored).` : 'None of the names read the same as one of the face\'s own pictures, so none could be reused.'}</li>`
    + `<li>${drawn} name${drawn === 1 ? ' is' : 's are'} drawn with the fallback font <b>${esc(fonts.join(', '))}</b>, at the height and in the colour of the face's letters.</li></ul>`
    + `<p>To match the style, use <b>Detect the font…</b> to find the typeface of each component's pictures (or import the font the original face used), then open Languages and press Apply again.</p>`;
  $('trFontInfo').hidden = false;
}
$('trFontInfoOk').onclick = () => { $('trFontInfo').hidden = true; };
$('trFontInfoFonts').onclick = () => { $('trFontInfo').hidden = true; if (project) openFontModal(); };
$('btnTranslate').onclick = openTranslations;
$('previewLangSel').onchange = () => {
  const v = $('previewLangSel').value;
  if (v === '__more') { $('previewLangSel').value = previewLang; openTranslations(); return; }
  previewLang = v; refreshPanels(); render();
};
$('i18nCancel').onclick = () => { $('i18nModal').hidden = true; trDraft = null; };
$('i18nSave').onclick = applyTranslations;
$('i18nAdd').onchange = () => { const v = $('i18nAdd').value; if (v && trDraft && !trDraft.languages.includes(v)) { trDraft.languages.push(v); } trRender(); };
$('i18nReset').onclick = () => {
  if (!trDraft) return;
  if (trTab === 'week' || trTab === 'month') { for (const k of Object.keys(trDraft.names)) if (k.startsWith(trTab + '.')) trDraft.names[k] = {}; }
  else if (trTab === 'labels') trDraft.strings = {};
  else if (trTab === 'letters') { trDraft.fallback = {}; trDraft.missing = 'compose'; }
  else trDraft.meta = {};
  trRender();
};
function languageSample() {
  const w = localeNames('week', projectLanguage(), 'short');
  const m = localeNames('month', projectLanguage(), 'short');
  return `Mon → ${w[0]}, January → ${m[0]}, Sunday → ${localeNames('week', projectLanguage(), 'long')[6]}`;
}
$('projFont').onchange = (ev) => {
  glyphFont = ev.target.value || DEFAULT_GLYPH_FONT;
  if (project) { project.font = ev.target.value; project.fontChosen = !!ev.target.value; scheduleCode(); buildGlyphsMenu(); }
  if (typeof updateFontDetectButton === 'function') updateFontDetectButton();
};

// ------------------------------------------------------------ open / save / recents --
function setEmptyState() {
  const empty = !project;
  document.querySelector('main').classList.toggle('empty', empty);
  $('emptyState').hidden = !empty;
  if (empty) renderRecents();
}
async function loadProject(res) {
  stopCodeRun();
  project = res.project;
  project.groups = project.groups || {};
  project.elements = project.elements || [];
  project.images = (res.images || []).map((i) => ({
    name: i.name, width: i.width, height: i.height,
    url: 'data:image/png;base64,' + i.dataBase64,
  }));
  project.savePath = res.savePath || null;
  clearBakeCache();
  customFonts.length = 0;
  for (const f of res.fonts || []) await registerCustomFont(f, { quiet: true });
  resetLoops(res.loops);
  fillFontSelect($('projFont'));
  buildFontList();
  glyphFont = project.font && fontFamilies().includes(project.font) ? project.font : DEFAULT_GLYPH_FONT;
  $('projFont').value = project.font && fontFamilies().includes(project.font) ? project.font : '';
  selectedId = null; multiSel = new Set(); groupCollapsed = new Set();
  past = []; future = []; updateHistoryButtons(); setDirty(false);
  resetTestData();
  await loadAllImages();
  setEmptyState(); refreshPanels(); render(); scheduleCode();
  if (res.imported) {
    // An imported Zeus CLI / Watchface Maker folder keeps its source untouched:
    // no save path, so Save asks where to put the designer project.
    setDirty(true);
    const src = res.source || '';
    status(`Imported “${project.name}” — ${project.elements.length} layers, ${project.images.length} images.`);
    openLogModal(`Imported “${project.name}”`, src,
      `${dev().name} · the source folder was not changed`);
    appendLog((res.report || []).join('\n'));
    return;
  }
  status(`Opened “${project.name}” (${project.elements.length} layers, ${project.images.length} images).`);
}
$('btnOpen').onclick = async () => {
  if (!await guardUnsaved()) return;
  const res = await API.openProjectDialog();
  if (!res) return;
  if (res.error) { status(res.error, true); return; }
  await loadProject(res);
};
// Import… is the same door with an import-shaped dialog; Open already accepts a
// watchface folder, this just makes the feature findable.
async function importFaceDialog() {
  if (!await guardUnsaved()) return;
  const res = await API.openProjectDialog({
    title: 'Import a watchface (.zip or folder)',
    buttonLabel: 'Import',
    message: 'Pick a watchface .zip, or a Zepp OS project folder (app.json + watchface/ + assets/)',
    force: true,
  });
  if (!res) return;
  if (res.error) { status(res.error, true); return; }
  await loadProject(res);
}
if ($('btnImport')) $('btnImport').onclick = importFaceDialog;
if ($('btnEmptyImport')) $('btnEmptyImport').onclick = importFaceDialog;
async function doSave() {
  if (!project) return false;
  stopCodeRun();
  await settleLoops();
  const payload = {
    // bakedImage/bakedKey are derived at export time and must not be persisted
    project: { ...project, fonts: projectFontsPayload(), elements: elements().map(stripBakeKeys) },
    images: projectImagesPayload(),
    fonts: fontRecords(),
    loops: loopRecords(),
    savePath: project.savePath || null,
    previewBase64: composePreviewB64(),
  };
  const res = await API.saveProject(payload);
  if (!res) return false;
  project.savePath = res.savePath;
  setDirty(false);
  status(`Saved → ${res.savePath}`);
  renderRecents();
  return true;
}
$('btnSave').onclick = doSave;
async function renderRecents() {
  const wrap = $('recentWrap'), list = $('recentList');
  if (!wrap || project) { if (wrap) wrap.hidden = true; return; }
  let items = [];
  try { items = (await API.recentList()) || []; } catch (e) { items = []; }
  list.innerHTML = '';
  wrap.hidden = !items.length;
  for (const r of items) {
    const d = document.createElement('div');
    d.className = 'recent-item' + (r.exists ? '' : ' missing');
    d.title = r.path;
    const ico = document.createElement('span');
    ico.className = 'ri-ico ' + r.kind; ico.innerHTML = ICON.folder;
    const main = document.createElement('div');
    main.className = 'ri-main';
    const top = document.createElement('div');
    top.className = 'ri-top';
    const nm = document.createElement('span');
    nm.className = 'ri-name'; nm.textContent = r.name || String(r.path).split(/[\\/]/).pop();
    const badge = document.createElement('span');
    badge.className = 'ri-badge ' + (r.exists ? r.kind : 'gone');
    badge.textContent = !r.exists ? 'Missing' : r.kind === 'project' ? 'Project' : 'Imported';
    badge.title = !r.exists ? 'The folder was moved or deleted'
      : r.kind === 'project' ? 'A saved designer project (.wfproj.json) on disk'
        : 'A Zepp OS / Watchface Maker folder opened as-is — Save it to keep it as a project';
    top.appendChild(nm); top.appendChild(badge);
    const pth = document.createElement('div');
    pth.className = 'ri-path';
    const dv = DEVICES.find((x) => x.target === r.device);
    const shown = r.home && String(r.path).startsWith(r.home) ? '~' + String(r.path).slice(r.home.length) : r.path;
    pth.textContent = [dv && dv.name, r.at && ago(r.at), shown].filter(Boolean).join(' · ');
    main.appendChild(top); main.appendChild(pth);
    const rm = document.createElement('button');
    rm.type = 'button'; rm.className = 'ri-x'; rm.innerHTML = ICON.x;
    rm.title = 'Remove from this list (the folder is not deleted)';
    rm.onclick = async (ev) => { ev.stopPropagation(); await API.recentRemove(r.path); renderRecents(); };
    d.appendChild(ico); d.appendChild(main); d.appendChild(rm);
    const open = async () => {
      const res = await API.openProjectPath(r.path);
      if (res && res.error) { status(res.error, true); return; }
      if (res) await loadProject(res);
    };
    // a folder that was moved or deleted stays listed: say what is wrong instead
    // of leaving a dead row behind
    d.onclick = r.exists ? open : () => status(`That project folder is gone: ${r.path}`, true);
    list.appendChild(d);
  }
}
// "3 min ago", "2 days ago"
function ago(t) {
  const m = Math.max(0, Math.round((Date.now() - t) / 60000));
  if (m < 1) return 'just now';
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  const dd = Math.round(h / 24);
  return dd < 30 ? `${dd} day${dd === 1 ? '' : 's'} ago` : new Date(t).toLocaleDateString();
}
$('recentClear').onclick = async () => { await API.recentClear(); renderRecents(); };

// ------------------------------------------------------------------- updates --
// The main process checks GitHub releases (core/updater.js); this only shows what it reports.
let updateLaterVersion = null;
function renderUpdate(st) {
  if (!st) return;
  const ver = `Dialcraft ${st.current || ''}`.trim();
  for (const id of ['appVersion', 'emptyVersion']) if ($(id)) $(id).textContent = id === 'appVersion' ? ver : `Dialcraft ${st.current || ''}`;
  if ($('updateAuto') && st.auto != null) $('updateAuto').checked = !!st.auto;
  const bar = $('updateBar');
  const say = (text, { dl = false, install = false, skip = false } = {}) => {
    $('updateText').textContent = text;
    $('updateDownload').hidden = !dl; $('updateInstall').hidden = !install; $('updateSkip').hidden = !skip;
    $('updateDownload').textContent = st.mode === 'auto' ? 'Download' : 'Open release page';
    bar.hidden = false;
  };
  if (st.status === 'available' && st.version && st.version !== updateLaterVersion) {
    say(`Dialcraft ${st.version} is available (you have ${st.current}).` + (st.mode === 'manual' ? ' This install updates by hand.' : ''), { dl: true, skip: true });
  } else if (st.status === 'downloading') {
    say(`Downloading Dialcraft ${st.version || ''}… ${st.progress || 0}%`);
  } else if (st.status === 'ready') {
    say(`Dialcraft ${st.version || ''} is downloaded.`, { install: true });
  } else if (st.status === 'error') {
    say(`Could not check for updates: ${st.error || 'unknown error'}`, { dl: false });
  } else bar.hidden = true;
  if (st.status === 'none' && st.manual) status('You have the latest version of Dialcraft.');
}
async function checkUpdates() {
  if ($('btnUpdateCheck')) $('btnUpdateCheck').disabled = true;
  status('Checking for updates…');
  const st = await API.updateCheck();
  if ($('btnUpdateCheck')) $('btnUpdateCheck').disabled = false;
  if (st && st.mode === 'off') status('Updates are checked in the installed app only (this is a development run).');
  else if (st && st.status === 'none') status('You have the latest version of Dialcraft.');
  else if (st && st.status === 'error') status('Could not check for updates: ' + st.error, true);
  else if (st && st.status === 'available') status(`Dialcraft ${st.version} is available.`);
}
$('btnUpdateCheck').onclick = checkUpdates;
$('emptyUpdateCheck').onclick = (ev) => { ev.preventDefault(); checkUpdates(); };
$('updateAuto').onchange = (ev) => API.updateAuto(ev.target.checked);
$('updateDownload').onclick = () => API.updateDownload();
$('updateInstall').onclick = () => API.updateInstall();
$('updateSkip').onclick = () => API.updateSkip();
$('updateLater').onclick = async () => { const st = await API.updateState(); updateLaterVersion = st.version; $('updateBar').hidden = true; };
API.onUpdateState((st) => API.updateState().then(renderUpdate));
setTimeout(() => API.updateState().then(renderUpdate), 400);

// ------------------------------------------------------------ build tools --
// Node + npx are needed to build; the Zeus CLI is global when installed, else npx fetches it each time
async function refreshTools() {
  const info = $('toolsInfo'), btn = $('btnInstallZeus');
  if (!info) return null;
  info.textContent = 'checking…';
  let t;
  try { t = await API.toolsStatus(); } catch (e) { info.textContent = 'could not check'; return null; }
  let text, ok = true;
  if (!t.node || !t.npx) { text = 'Node.js / npx not found — install Node.js from nodejs.org to build'; ok = false; }
  else if (t.zeus) text = `Node ${t.node.replace(/^v/, '')} · Zeus ${t.zeus} (installed)`;
  else text = `Node ${t.node.replace(/^v/, '')} · Zeus not installed — npx fetches it on each build`;
  info.textContent = text;
  info.classList.toggle('bad', !ok);
  btn.hidden = !(t.node && t.npx && !t.zeus);
  return t;
}
$('btnToolsCheck').onclick = () => refreshTools();
$('btnInstallZeus').onclick = async () => {
  $('btnInstallZeus').disabled = true;
  openLogModal('Install Zeus CLI', '', 'npm install -g @zeppos/zeus-cli');
  const res = await API.installZeus();
  $('btnInstallZeus').disabled = false;
  appendLog(res.ok ? `\nInstalled${res.zeus ? ': ' + res.zeus : ''}.` : `\n${res.error}`);
  refreshTools();
};
setTimeout(() => { refreshTools(); }, 600);

// ------------------------------------------------------------------- export --
let lastLogPath = null;
function openLogModal(title, path, sub) {
  $('logTitle').textContent = title;
  $('logPath').textContent = path || '';
  $('logSub').textContent = sub || '';
  $('logBox').textContent = '';
  lastLogPath = path || null;
  $('logModal').hidden = false;
}
function appendLog(line) {
  const box = $('logBox');
  box.textContent += line + '\n';
  box.scrollTop = box.scrollHeight;
}
$('logClose').onclick = () => { $('logModal').hidden = true; };
$('logFolder').onclick = () => { if (lastLogPath) API.showInFolder(lastLogPath); };
$('btnExportZeus').onclick = async () => {
  if (!project) return;
  stopCodeRun();
  const payload = { project: projectForCode(), images: await exportImagesPayload(), fonts: fontRecords(), loops: loopRecords(), previewBase64: composePreviewB64() };
  const res = await API.exportZeus(payload);
  if (!res) return;
  if (res.ok === false) { openLogModal('Zeus export failed', '', res.error); return; }
  lastLogPath = res.outDir;
  openLogModal('Zeus project exported', res.outDir,
    `${res.target} · assets/${res.assetDir} · watchface/${res.target}/index.js`);
  appendLog('app.json, app.js, README.md and the watchface code were written.');
  if (res.warnings && res.warnings.length) appendLog('\nWarnings:\n- ' + res.warnings.join('\n- '));
  appendLog('\nNext:\n  cd ' + JSON.stringify(res.outDir) + '\n  npm i @zeppos/zeus-cli -g\n  zeus preview   # QR for the Zepp app (developer mode)\n  zeus build     # installable .zab in dist/');
  status(`Exported the Zeus project → ${res.outDir}`);
};
$('btnBuild').onclick = async () => {
  if (!project) return;
  stopCodeRun();
  openLogModal('Zeus build', '', 'running the Zeus CLI…');
  appendLog('Exporting the project first…');
  const payload = { project: projectForCode(), images: await exportImagesPayload(), fonts: fontRecords(), loops: loopRecords(), previewBase64: composePreviewB64(), storePreviewBase64: composePreviewB64(true), storeShotBase64: composeStoreShotB64() };
  // one store preview per language: the weekday / month names and translated texts in that language, at the reference time
  if (extraLanguages().length) {
    payload.langPreviews = {};
    const keepLang = previewLang;
    try {
      for (const c of extraLanguages()) { previewLang = c; payload.langPreviews[c] = composePreviewB64(true); }
    } finally { previewLang = keepLang; }
  }
  try {   // the feature showcase: times of day, themes, languages, complications
    appendLog('Recording the showcase GIF…');
    await new Promise((r) => setTimeout(r, 50));   // the line shows before the work begins
    const g = captureShowcaseGif();
    payload.showcaseBase64 = g.base64;
    appendLog(`  ${g.scenes} scenes, ${g.frames} pictures, ${Math.round(g.bytes / 1024)} KB`);
  } catch (err) { appendLog('  could not record the showcase: ' + (err && err.message ? err.message : err)); }
  const res = await API.buildZeus(payload);
  lastLogPath = res.outDir || null;
  if (res.error && res.error !== 'cancelled') {
    $('logSub').textContent = res.error;
    appendLog('\n' + res.error);
    return;
  }
  $('logPath').textContent = res.outDir || '';
  $('logSub').textContent = res.ok
    ? `build finished · ${(res.artifacts || []).length} artifact(s) in dist/`
    : `the Zeus CLI exited with code ${res.code}`;
  if (res.ok) {
    appendLog('\nArtifacts:');
    for (const a of res.artifacts || []) appendLog('  ' + a);
    if (res.storeDir) appendLog('\nStore images (preview at the screen size, description): ' + res.storeDir);
    status('Build finished — see the log for the .zab path.');
  } else {
    status('Build failed — see the log.', true);
  }
};

// -------------------------------------------------------------------- lint --
// The AOD pixel budget, measured rather than estimated: draw the screen-off
// state and count the pixels that are not (near) black. Summing layer boxes
// double-counted overlaps and dark pictures (a face could read "156% lit").
function aodLitFraction() {
  const d = dev();
  const cv = document.createElement('canvas');
  cv.width = d.w; cv.height = d.h;
  const c = cv.getContext('2d', { willReadFrequently: true });
  const prev = exportRender;
  exportRender = true;
  drawScene(c, d.w, d.h, 'aod', false);
  exportRender = prev;
  const px = c.getImageData(0, 0, d.w, d.h).data;
  let lit = 0;
  for (let i = 0; i < px.length; i += 4) if (Math.max(px[i], px[i + 1], px[i + 2]) > 40) lit++;
  return lit / (d.w * d.h);
}
function lintProject() {
  const out = [];
  const d = dev();
  const add = (level, message) => out.push({ level, message });
  if (!project.name || !project.name.trim()) add('warn', 'The watchface has no name — the store requires one.');
  if (!project.appId || project.appId < 1) add('error', 'Set an App id (1 … 9999999) before exporting.');
  if (!project.elements.length) add('warn', 'There are no layers yet.');
  const taken = new Set();
  for (const e of project.elements) {
    const b = elBox(e);
    const label = e.name || e.kind;
    if (e.handle && !/^[A-Za-z_$][\w$]*$/.test(e.handle)) add('warn', `“${label}”: the code handle “${e.handle}” is not a plain name (letters, digits, _) — it is ignored.`);
    if (e.handle && ['W', 'F'].includes(e.handle)) add('warn', `“${label}”: the code handle cannot be W or F.`);
    if (taken.has(label)) add('warn', `Duplicate layer name “${label}” — rename one of them.`);
    taken.add(label);
    const fullscreen = b.w >= d.w - 1 && b.h >= d.h - 1;
    if (b.x < -1 || b.y < -1 || b.x + b.w > d.w + 1 || b.y + b.h > d.h + 1) {
      add('error', `“${label}” is off-screen (box ${Math.round(b.x)},${Math.round(b.y)} ${Math.round(b.w)}×${Math.round(b.h)} on ${d.w}×${d.h}).`);
    } else if (!fullscreen && (b.x < SAFE_PX || b.y < SAFE_PX || b.x + b.w > d.w - SAFE_PX || b.y + b.h > d.h - SAFE_PX)) {
      add('info', `“${label}” touches the 2px safe edge — the bezel may clip it.`);
    }
    if (e.visible === false) continue;
    if (SET_KINDS.has(e.kind)) {
      const n = (e.images || []).length;
      if (!n) add('warn', `“${label}” has no images — it will not draw.`);
      else if (e.kind === 'IMG_TIME' || e.kind === 'IMG_DATE' || e.kind === 'TEXT_IMG') {
        if (e.kind !== 'IMG_DATE' && n !== 10) add('warn', `“${label}” is a digit set with ${n} images — the spec uses 10 (0-9).`);
      } else if (e.kind === 'IMG_WEEK' && n !== 7) {
        add('error', `“${label}” is a weekday set with ${n} images — it must have exactly 7.`);
      } else if (e.kind === 'IMG_LEVEL' && e.dataType === 'WEATHER' && n !== 29) {
        add('warn', `“${label}” uses a weather level with ${n} icons — the spec defines 29 (0-28).`);
      }
    }
    for (const key of ['src', 'unit', 'dot', 'negative', 'hour', 'minute', 'second', 'cover', 'bg', 'am', 'pm']) {
      if (e[key] && !imgMeta(e[key])) add('error', `“${label}” references a missing image: ${e[key]}.`);
    }
    for (const key of ['images', 'frames']) {
      for (const n of (e[key] || [])) {
        const nm = typeof n === 'string' ? n : n.name;
        if (nm && !imgMeta(nm)) add('error', `“${label}” references a missing image: ${nm}.`);
      }
    }
    if (e.kind === 'TEXT' && !(+(e.size || 0) > 0)) add('error', `“${label}” has a text size of 0.`);
    if (e.kind === 'TEXT' && needsTextBake(e)) {
      add('info', `“${label}”: ${bakeReason(e)} is baked into images/${bakedTextName(e)} — the watch TEXT widget can only draw a flat colour.`);
      const m = textMetrics(e);
      if (m.w > (+e.w || 0) + 1 || m.h > (+e.h || 0) + 1) {
        add('warn', `“${label}”: the text needs ${Math.round(m.w)}×${Math.round(m.h)} but the layer box is ${Math.round(+e.w || 0)}×${Math.round(+e.h || 0)} — the baked image clips it.`);
      }
    }
    if (e.kind === 'TEXT' && textFillType(e) === 'css' && !parseCssGradient(e.cssGradient)) {
      add('warn', `“${label}”: the CSS gradient could not be read — the flat colour is used instead.`);
    }
    if (e.kind === 'TEXT' && e.fontFile) {
      const fam = familyForFontFile(e.fontFile);
      const known = customFonts.some((f) => f.name === e.fontFile) || BUNDLED_FONTS.some((f) => baseName(f.file) === e.fontFile);
      if (!known) add('error', `“${label}” uses the font ${e.fontFile}, which is not in the project — re-import it.`);
      else if (!fam) add('info', `“${label}”: ${e.fontFile} will be copied into assets/${d.assetDir}/fonts/ for the build.`);
    }
    if (e.kind === 'TEXT' && textMissingChars(e)) {
      add('info', `“${label}”: ${familyForFontFile(e.fontFile)} has no ${textMissingChars(e)} — ${needsTextBake(e)
        ? 'a system font fills them in in the baked image' : 'the export uses the plain letter from the fallback table (Ș→S)'}.`);
    }
    if (e.kind === 'IMG_ANIM' && showAllowed(e.show, 'aod')) add('warn', `“${label}” is an animation shown in AOD — the spec discourages that.`);
    if (e.kind === 'TIME_POINTER' && e.second && showAllowed(e.show, 'aod')) {
      add('error', `“${label}” shows the second hand in AOD — the spec forbids it.`);
    }
    if (e.kind === 'ARC_PROGRESS' && e.dataType && !(dtByKey(e.dataType) && dtByKey(e.dataType).reader)) {
      add('info', `“${label}”: ${e.dataType} has no automatic reader instance in the generated code — set the level by hand.`);
    }
  }
  // the watch takes four canvases on a face; a living background uses one, and one more for its sparks, snow or rain
  const canvases = project.elements.filter((e) => e.visible !== false && e.show !== 'aod').reduce((n, e) => {
    if (e.kind === 'CANVAS') return n + 1;
    const r = e.kind === 'LOOP' && projectLoops.get(e.loop);
    return r ? n + (r.set.n ? 1 : 0) + (r.set.drops || (e.extras !== false && r.set.sparks) ? 1 : 0) : n;
  }, 0);
  if (canvases > 4) add('error', `This face uses ${canvases} canvases; the watch takes four at most. Remove a Canvas layer or a living background, or switch its sparks off.`);
  for (const e of project.elements) if (e.kind === 'LOOP' && e.visible !== false && !projectLoops.has(e.loop)) add('warn', `“${e.name}” has no background file: pick one in Properties.`);
  const ratio = aodLitFraction();
  if (ratio > 0.10) add('warn', `${Math.round(ratio * 100)}% of the screen is lit in AOD — the spec asks for under 10%.`);
  // Digit / reading layers that overlap: the usual cause is a glyph size raised
  // after the preset placed the layers, so each cell grew and the parts now run
  // into each other — which reads as stray strokes from the neighbouring glyph.
  const glyphish = (e) => DIGIT_SET_KINDS.has(e.kind) || e.kind === 'IMG_WEEK' || (e.kind === 'IMG' && isGlyphLayer(e));
  const shown = project.elements.filter((e) => e.visible !== false && glyphish(e) && e.show !== 'edit');
  const clash = [];
  for (let i = 0; i < shown.length; i++) {
    for (let j = i + 1; j < shown.length; j++) {
      const a = shown[i], b = shown[j];
      const bothNormal = showAllowed(a.show, 'normal') && showAllowed(b.show, 'normal');
      const bothAod = showAllowed(a.show, 'aod') && showAllowed(b.show, 'aod');
      if (!bothNormal && !bothAod) continue;
      const ba = elBox(a), bb = elBox(b);
      const ox = Math.min(ba.x + ba.w, bb.x + bb.w) - Math.max(ba.x, bb.x);
      const oy = Math.min(ba.y + ba.h, bb.y + bb.h) - Math.max(ba.y, bb.y);
      if (ox > 2 && oy > 2) clash.push({ a, b, ox: Math.round(ox), oy: Math.round(oy) });
    }
  }
  for (const c of clash.slice(0, 3)) {
    add('warn', `“${c.a.name}” and “${c.b.name}” overlap by ${c.ox}×${c.oy} px — images run into each other (raise the glyph size before placing a clock, or select the row and use Distribute ▸ Start to pack it).`);
  }
  // Without a single layer that draws in the screen-off state the watch has
  // nothing to show and falls back to its own AOD face.
  if (!elements().some((e) => e.visible !== false && showAllowed(e.show, 'aod'))) {
    add('warn', 'Nothing is shown in AOD — the watch will fall back to its own default AOD face. Set the layers that should stay on to “Both” (or “AOD only”).');
  }
  const used = new Set();
  collectUsedImages(used);
  const unused = project.images.filter((i) => !used.has(i.name) && !HIDDEN_IMG_RE.test(i.name));
  if (unused.length) add('info', `${unused.length} image${unused.length === 1 ? '' : 's'} in the project are unused.`);
  for (const m of (project.font ? [] : [])) add('info', m);
  if (!glyphFont) add('info', 'Pick a glyph font to generate digit images.');
  return out;
}
function showLint() {
  if (!project) return;
  const items = lintProject();
  const host = $('lintList');
  host.innerHTML = '';
  const order = { error: 0, warn: 1, info: 2 };
  items.sort((a, b) => order[a.level] - order[b.level]);
  $('lintCount').textContent = items.length ? `${items.length} item${items.length === 1 ? '' : 's'}` : 'all clear';
  if (!items.length) {
    const d = document.createElement('div');
    d.className = 'lint-item info';
    d.textContent = 'No problems found. The project matches the Zepp watchface design rules we check.';
    host.appendChild(d);
  }
  for (const it of items) {
    const d = document.createElement('div');
    d.className = 'lint-item ' + it.level;
    d.textContent = it.message;
    host.appendChild(d);
  }
  $('lintModal').hidden = false;
}
$('btnLint').onclick = showLint;
$('lintClose').onclick = () => { $('lintModal').hidden = true; };

// ------------------------------------------------------------------ panels --
document.querySelectorAll('[data-panel-head]').forEach((head) => {
  head.onclick = () => {
    const panel = head.closest('[data-panel]');
    if (panel) panel.classList.toggle('collapsed');
  };
});

// ------------------------------------------------------------ font library --
let fontSelFamily = null;
// The layers the font modal generates for: the selection, when it can carry
// glyphs. Generation is per component — a digit set belongs to the layer it was
// drawn for, never to the project as a whole.
function glyphTargets() {
  return selection().filter((e) => e.kind === 'IMG' || isGlyphLayer(e));
}
function updateFontTarget() {
  const el = $('fontTarget');
  if (!el) return;
  const targets = glyphTargets();
  el.className = 'row small';
  if (!targets.length) {
    el.textContent = 'Select a layer first — glyphs are generated for the selected component.';
    return;
  }
  const first = targets[0];
  const k = kindById(first.kind);
  const label = targets.length === 1
    ? `“${first.name}” (${k ? k.label : first.kind})`
    : `${targets.length} selected layers`;
  const names = first.kind === 'IMG_WEEK'
    ? ` · names ${(first.labelForm || 'short')}, case ${labelCaseOf(first)}, language ${languageOf(first)}`
    : (first.kind === 'IMG_DATE' && first.isCharacter ? ` · month names in ${languageOf(first)}` : '');
  el.textContent = `Generating for ${label}${names}.`;
}
// weekday / month wording lives on the layer, so the modal offers it too, and the
// generator button says what it will draw for this particular component
function syncFontTargetRows() {
  if (!$('fontNames')) return;
  const targets = glyphTargets();
  const t = targets[0];
  const isWeek = !!t && t.kind === 'IMG_WEEK';
  const isMonth = !!t && t.kind === 'IMG_DATE' && t.isCharacter;
  const labeling = isWeek || isMonth;
  // .row is a grid, so the `hidden` attribute cannot do this
  $('fontNamesRow').style.display = labeling ? '' : 'none';
  $('fontCaseRow').style.display = labeling ? '' : 'none';
  $('fontGenWeek').style.display = isWeek ? '' : 'none';
  $('fontGenSet').style.display = isWeek ? 'none' : '';
  const setBtn = $('fontGenSet');
  if (isMonth) { setBtn.textContent = 'Month names'; setBtn.title = 'Rasterize the 12 month names in the wording above'; }
  else if (t && DIGIT_SET_KINDS.has(t.kind)) { setBtn.textContent = 'Digits 0-9'; setBtn.title = "Rasterize this set's 0-9 images from the typeface above"; }
  else if (t) { setBtn.textContent = 'Redraw images'; setBtn.title = "Rasterize this layer's images (symbols, separators) from the typeface above"; }
  else { setBtn.textContent = 'Digits 0-9'; setBtn.title = 'Select a layer first'; }
  if (!labeling) return;
  $('fontNames').value = t.labelForm || 'short';
  $('fontCase').value = labelCaseOf(t);
}
function applyTargetLabels(patch) {
  const targets = glyphTargets().filter((t) => t.kind === 'IMG_WEEK' || (t.kind === 'IMG_DATE' && t.isCharacter));
  if (!targets.length) return;
  pushHistory();
  for (const t of targets) Object.assign(t, patch);
  const first = (targets[0].images || [])[0] || '';
  updateFontTarget();
  refreshPanels(); render(); scheduleCode();
  if (WEEK_FILE_RE.test(first) || MONTH_FILE_RE.test(first)) {
    rerenderGlyphLayers(targets, { quiet: true }).then((n) => {
      updateFontTarget(); refreshPanels(); render();
      status(`Redrew ${n} layer${n === 1 ? '' : 's'} with the new names (${labelCaseOf(targets[0]) || 'as generated'}).`);
    });
  } else {
    status('These images are kept until you press “Weekdays” — then they are drawn with the new names.');
  }
}
function openFontModal() {
  $('fontModal').hidden = false;
  const targets = glyphTargets();
  const first = targets[0];
  // seed the form with the component's own glyph style, so pressing a generator
  // button reproduces what the layer already looks like
  if (first) {
    const st = glyphStyle(first);
    $('fontSize').value = String(st.size);
    $('fontColor').value = st.color;
    if (fontWeightOption(st.weight)) $('fontWeight').value = String(st.weight);
    $('fontVariation').value = st.variations || '';
    if (fontFamilies().includes(st.font)) fontSelFamily = st.font;
  }
  fontSelFamily = (fontSelFamily && fontFamilies().includes(fontSelFamily)) ? fontSelFamily : glyphFont;
  buildFontList();
  renderFontPreview();
  updateFontTarget();
  syncFontTargetRows();
}
function fontWeightOption(w) {
  const sel = $('fontWeight');
  return [...sel.options].some((o) => +o.value === +w);
}
function buildFontTargetSelects() {
  const fill = (id, options) => {
    const sel = $(id);
    if (!sel) return;
    sel.innerHTML = '';
    for (const o of options) {
      const opt = document.createElement('option');
      opt.value = o.value; opt.textContent = o.label;
      sel.appendChild(opt);
    }
  };
  fill('fontNames', LABEL_FORMS);
  fill('fontCase', LABEL_CASES);
}
buildFontTargetSelects();
function buildFontList() {
  const wrap = $('fontList');
  wrap.innerHTML = '';
  $('fontCount').textContent = `${BUNDLED_FONTS.length} bundled · ${customFonts.length} imported`;
  const group = (label) => {
    const h = document.createElement('div');
    h.className = 'font-group';
    h.textContent = label;
    wrap.appendChild(h);
  };
  // how each font copes with the letters of the project language (ă ș ț …)
  const lang = projectLanguage();
  const need = project ? languageChars(lang) : '';
  const row = (family, meta) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'font-row' + (family === fontSelFamily ? ' on' : '');
    const n = document.createElement('span'); n.className = 'f-name'; n.textContent = family;
    const s = document.createElement('span'); s.className = 'f-meta'; s.textContent = meta;
    b.appendChild(n); b.appendChild(s);
    if (need) {
      const cov = coverageSummary(family, need);
      const badge = mkEl('span', 'f-cov ' + (cov.native ? 'ok' : cov.system.length ? 'miss' : 'comp'),
        cov.native ? '✓' : cov.system.length ? '✕' : '≈');
      badge.title = cov.native ? `Draws every ${lang} letter (${need})` : `${lang}: ${cov.text}`;
      b.appendChild(badge);
    }
    ensureFont(family).then((ok) => { if (ok) n.style.fontFamily = `"${family}"`; });
    b.onclick = () => { fontSelFamily = family; buildFontList(); renderFontPreview(); };
    wrap.appendChild(b);
  };
  if (customFonts.length) {
    group('Project fonts');
    for (const f of customFonts) row(f.family, `${f.name} · ${String(f.ext || '').replace('.', '')}`);
  }
  const cats = [];
  for (const f of BUNDLED_FONTS) if (!cats.includes(f.cat || 'Bundled')) cats.push(f.cat || 'Bundled');
  for (const cat of cats) {
    group(cat);
    for (const f of BUNDLED_FONTS.filter((x) => (x.cat || 'Bundled') === cat)) row(f.family, baseName(f.file));
  }
}
function fontForm() {
  return {
    size: Math.max(6, Math.min(400, +$('fontSize').value || 48)),
    color: $('fontColor').value || '#ffffff',
    weight: +$('fontWeight').value || 400,
    variations: $('fontVariation').value.trim(),
  };
}
function renderFontPreview() {
  const cv = $('fontPreview');
  const c = cv.getContext('2d');
  const { size, color, weight, variations } = fontForm();
  c.clearRect(0, 0, cv.width, cv.height);
  c.fillStyle = '#0b0f14';
  c.fillRect(0, 0, cv.width, cv.height);
  const family = fontSelFamily || glyphFont;
  const wasLoaded = fontCache.has(family);
  if (!wasLoaded) ensureFont(family, weight).then((ok) => { if (ok) renderFontPreview(); });
  const active = wasLoaded || fontCache.has(family);
  // the canvas is a fixed 460×230 window, so clamp the specimen sizes
  const big = Math.min(size, 104);
  const row = Math.min(Math.round(size * 0.55), 48);
  const small = Math.min(Math.round(size * 0.38), 32);
  // header
  c.fillStyle = active ? '#7cc4ff' : '#ff9f9f';
  c.font = '12px -apple-system, sans-serif';
  c.textAlign = 'left'; c.textBaseline = 'top';
  c.fillText(`${family} · ${size}px · ${weight}${active ? '' : ' · not loaded'}`, 14, 9);
  // the clock
  c.fillStyle = color;
  c.textBaseline = 'middle';
  setFontOn(c, family, big, weight, variations);
  c.fillText('10:09', 14, 64);
  const w1 = c.measureText('10:09').width;      // in the specimen font, before the label font
  c.font = '11px -apple-system, sans-serif';
  c.fillStyle = '#5b6b80';
  c.fillText(`← ${Math.round(w1)}px wide`, Math.min(14 + w1 + 10, cv.width - 110), 64);
  // digit row + accents
  c.fillStyle = color;
  setFontOn(c, family, row, weight, variations);
  c.fillText('0123456789', 14, 128);
  // the project's own weekday / month words, drawn the way the glyph images
  // will be (letters the font lacks composed from its own glyphs)
  setFontOn(c, family, small, weight, variations);
  c.textBaseline = 'alphabetic';
  const lang = projectLanguage();
  const wk = weekNames({}), mo = monthNames({});
  const longDay = applyLabelCase(localeNames('week', lang, 'long')[5] || '', 'upper');
  const line1 = `${wk[5]} 17 ${mo[9]} · ${longDay}`;
  const need = languageChars(lang);
  const line2 = `${need ? need + '  ' : ''}: . % - ° /  75%`;
  runFill(c, layoutRun(c, family, line1), 14, 172 + small * 0.35);
  runFill(c, layoutRun(c, family, line2), 14, 206 + small * 0.35);
  const cov = need ? coverageSummary(family, need) : { native: true };
  $('fontInfo').textContent = !active
    ? `${family} could not be loaded in this session.`
    : cov.native
      ? `Rasterizing glyphs with ${family}${need ? ` — every ${lang} letter is in the font` : ''}. A Text layer can also ship this file so the watch draws live text with it.`
      : `${family} · ${lang}: ${cov.text}.`;
  $('fontInfo').classList.toggle('warn', !cov.native);
}
function useGlyphFont(family) {
  glyphFont = family || fontSelFamily || glyphFont;
  if (project) { project.font = glyphFont; project.fontChosen = true; scheduleCode(); }
  fillFontSelect($('projFont'));
  buildGlyphsMenu();
}
async function importFonts() {
  const picked = await API.pickFont();
  if (!picked || !picked.length) return;
  for (const rec of picked) {
    const entry = await registerCustomFont(rec);
    if (entry) status(`Imported “${entry.family}” from ${entry.name}.`);
  }
  fillFontSelect($('projFont'));
  if (picked[0]) {
    const first = customFonts.find((f) => f.name === picked[0].name);
    fontSelFamily = first ? first.family : fontSelFamily;
  }
  buildFontList();
  renderFontPreview();
  refreshPanels();
}
$('btnFonts').onclick = () => { if (project) openFontModal(); };
$('fontImport').onclick = () => importFonts();
$('fontClose').onclick = () => { $('fontModal').hidden = true; };
$('fontRemove').onclick = () => {
  const rec = customFont(fontSelFamily);
  if (!rec) { status('Only imported fonts can be removed — bundled ones ship with the designer.', true); return; }
  const used = (project ? project.elements : []).filter((e) => e.fontFile === rec.name);
  for (const e of used) e.fontFile = '';
  customFonts.splice(customFonts.indexOf(rec), 1);
  fontCache.delete(rec.family);
  if (glyphFont === rec.family) useGlyphFont(DEFAULT_GLYPH_FONT);
  if (used.length) status(`Removed “${rec.family}” and unlinked it from ${used.length} layer(s).`);
  else status(`Removed “${rec.family}”.`);
  fillFontSelect($('projFont'));
  buildFontList(); renderFontPreview(); refreshPanels(); render(); scheduleCode();
};
$('fontUseGlyph').onclick = async () => {
  const targets = glyphTargets();
  if (targets.length) {
    // per component: the selected layers draw their glyphs with this typeface
    pushHistory();
    for (const t of targets) t.glyph = { ...(t.glyph || {}), font: fontSelFamily };
    const done = await rerenderGlyphLayers(targets, { quiet: true });
    updateFontTarget(); refreshPanels(); render(); scheduleCode();
    status(done ? `“${targets[0].name}” now draws its glyphs with ${fontSelFamily}.` : `${fontSelFamily} is set for ${targets.length} layer(s).`,
      !done);
    return;
  }
  useGlyphFont(fontSelFamily);
  status(`Glyphs now come from ${glyphFont}.`);
};
for (const id of ['fontSize', 'fontColor', 'fontWeight', 'fontVariation']) {
  // remember the settings so the loose-set actions reuse them
  $(id).oninput = () => { glyphOpts = fontForm(); renderFontPreview(); };
  $(id).onchange = () => { glyphOpts = fontForm(); renderFontPreview(); };
}
$('fontNames').onchange = () => applyTargetLabels({ labelForm: $('fontNames').value });
$('fontCase').onchange = () => applyTargetLabels({ labelCase: $('fontCase').value });
async function fontGen(what) {
  if (!fontSelFamily) return;
  const o = fontForm();
  // Analog hands and the dial are project artwork that a pointer links by name,
  // so they stay project-wide. Everything else is drawn for the component.
  if (what === 'hands') { await ensureHands(); status('Generated hour/minute/second hand images.'); refreshPanels(); render(); return; }
  if (what === 'dial') { await ensureDial(); status('Generated dial.png.'); refreshPanels(); render(); return; }
  const targets = glyphTargets();
  if (!targets.length) {
    status('Select a layer first — glyphs are generated for the selected component.', true);
    return;
  }
  pushHistory();
  for (const t of targets) {
    // keep whatever else the layer's glyph style carries (outline, gradient …)
    t.glyph = { ...(t.glyph || {}), font: fontSelFamily, size: o.size, color: o.color, weight: o.weight, variations: o.variations };
    if (t.kind === 'IMG_WEEK' && !t.labelForm) t.labelForm = 'short';
  }
  try {
    const done = await rerenderGlyphLayers(targets, { quiet: true });
    updateFontTarget(); syncFontTargetRows(); refreshPanels(); render(); scheduleCode();
    const what2 = targets[0].kind === 'IMG_WEEK' ? 'weekday images' : (targets[0].kind === 'IMG_DATE' && targets[0].isCharacter) ? 'month names' : 'glyphs';
    status(done
      ? `Drew ${targets.length === 1 ? `“${targets[0].name}”'s` : `${targets.length} layers'`} ${what2} from ${fontSelFamily} at ${o.size}px.`
      : 'Nothing to draw here — a layer needs a digit/weekday set, a separator or a Symbol before glyphs can be rasterised for it.', !done);
  } catch (e) { status(String(e.message || e), true); }
}
$('fontGenSet').onclick = () => fontGen('set');
$('fontGenWeek').onclick = () => fontGen('week');
$('fontGenHands').onclick = () => fontGen('hands');
$('fontGenDial').onclick = () => fontGen('dial');

// ------------------------------------------------------- install over Wi-Fi --
let instQrWhat = 'install';
let instLast = null;
let instBusy = false;

function instLogLine(line) {
  const box = $('instLog');
  box.textContent += line + '\n';
  box.scrollTop = box.scrollHeight;
}
function copyText(text) {
  const done = () => status('Copied to the clipboard.');
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(done).catch(() => fallback());
    return;
  }
  fallback();
  function fallback() {
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (e) { status('Could not copy — select the URL manually.', true); }
    ta.remove();
  }
}
function fillInstallAddresses(list) {
  const sel = $('instAddress');
  const cur = sel.value;
  const addrs = (list && list.length) ? list : (META.addresses || []);
  sel.innerHTML = '';
  for (const a of addrs) {
    const o = document.createElement('option');
    o.value = a.address;
    o.textContent = `${a.address}${a.iface ? ' · ' + a.iface : ''}`;
    sel.appendChild(o);
  }
  if (!addrs.length) {
    const o = document.createElement('option');
    o.value = '127.0.0.1'; o.textContent = '127.0.0.1 · no LAN address found';
    sel.appendChild(o);
  }
  if (cur && [...sel.options].some((o) => o.value === cur)) sel.value = cur;
}
function packageRoute(st) {
  const files = (st && st.files) || [];
  const pkg = files.find((f) => /\.zab$/i.test(f.label || '')) || files.find((f) => /\.zab$/i.test(f.route || ''));
  return pkg ? pkg.route : null;
}
function instUrlFor(st) {
  if (!st || !st.running) return null;
  const host = st.host || (META.addresses && META.addresses[0] && META.addresses[0].address) || '127.0.0.1';
  const base = `http://${host}:${st.port}`;
  if (instQrWhat === 'page') return base + '/';
  const route = packageRoute(st);
  return route ? `${base}/${encodeURIComponent(route)}` : base + '/';
}
// The Zepp App's Developer-Mode scanner does not take a plain web URL: the QR
// payload is the same host/path with the scheme swapped for `zpkd1://`. Checked
// against a QR the community tools hand out —
//   zpkd1://amazfitwatchfaces.com/dl/bip/zip/45655/x.zip?zpk=…&comp=Bip_6
// The app puts a fetchable scheme back and pulls the file; a plain-HTTP LAN
// address with a port installs fine on the watch (verified with the official
// app). Zepp's own Watchface Maker uses a cloud scheme instead:
//   watchface://api-mifit-cn2.huami.com/custom/tools/app-dial/download/<token>
function zpkdUrl(url) { return url ? String(url).replace(/^https?:\/\//i, 'zpkd1://') : null; }
// what the QR actually encodes: package → zpkd1://, landing page → plain http
function instQrPayload(st) {
  const url = instUrlFor(st);
  if (!url) return null;
  return instQrWhat === 'install' ? zpkdUrl(url) : url;
}
async function updateInstallQr() {
  const st = instLast;
  const payload = instQrPayload(st);
  const img = $('instQr');
  const enc = $('instEncoded');
  if (!payload) {
    img.hidden = true;
    $('instQrEmpty').hidden = false;
    $('instQrEmpty').textContent = st && st.port ? 'No package on the server yet — press “Build & serve”.' : 'Start the server to get a QR code';
    $('instQrHint').textContent = '';
    if (enc) enc.textContent = '—';
    syncInstallButtons();
    return;
  }
  const data = await API.qr({ text: payload, width: 400 });
  if (data && img.src !== data) img.src = data;
  img.hidden = !data;
  $('instQrEmpty').hidden = !!data;
  if (!data) $('instQrEmpty').textContent = 'Could not render the QR code';
  $('instQrHint').textContent = instQrWhat === 'install'
    ? 'Zepp App → Developer Mode → scan.'
    : 'Any camera: opens the download page.';
  if (enc) enc.textContent = payload;
  syncInstallButtons();
}
function syncInstallButtons() {
  const running = !!(instLast && instLast.running);
  $('instStop').disabled = !running || instBusy;
  $('instBuild').disabled = instBusy || !project;
  $('instServe').disabled = instBusy || !project;
  const url = instUrlFor(instLast);
  $('instCopy').disabled = !url;
  $('instOpen').disabled = !url;
  const enc = $('instCopyEncoded');
  if (enc) enc.disabled = !instQrPayload(instLast);
}
async function refreshInstall(status) {
  instLast = status || await API.installStatus();
  $('instState').textContent = instLast.running ? `serving · port ${instLast.port}` : 'stopped';
  fillInstallAddresses(instLast.addresses);
  if (instLast.host && [...$('instAddress').options].some((o) => o.value === instLast.host)) $('instAddress').value = instLast.host;
  if (instLast.port) $('instPort').value = instLast.port;
  const files = $('instFiles');
  files.innerHTML = '';
  if (!instLast.files || !instLast.files.length) {
    const d = document.createElement('div');
    d.className = 'muted small';
    d.textContent = 'No package built yet — press “Build & serve”.';
    files.appendChild(d);
  } else {
    for (const f of instLast.files) {
      const d = document.createElement('div');
      d.className = 'inst-file' + (/\.[zZ][aA][bB]$/.test(f.label) ? ' pkg' : '');
      const n = document.createElement('span');
      n.className = 'if-name'; n.textContent = f.label;
      const m = document.createElement('span');
      m.className = 'if-meta'; m.textContent = `${f.kind} · ${fmtBytes(f.size)}`;
      d.appendChild(n); d.appendChild(m);
      files.appendChild(d);
    }
  }
  await updateInstallQr();
  $('instUrl').textContent = instUrlFor(instLast) || '—';
  syncInstallButtons();
}
function fmtBytes(n) {
  const v = Number(n) || 0;
  if (v >= 1048576) return (v / 1048576).toFixed(2) + ' MB';
  if (v >= 1024) return (v / 1024).toFixed(1) + ' KB';
  return v + ' B';
}
async function installPayload() {
  stopCodeRun();
  return {
    project: { ...projectForCode(), fonts: projectFontsPayload() },
    images: await exportImagesPayload(),
    fonts: fontRecords(),
    loops: loopRecords(),
    previewBase64: composePreviewB64(),
    port: +$('instPort').value || 7331,
    address: $('instAddress').value,
  };
}
async function doInstall(mode) {
  if (!project || instBusy) return;
  instBusy = true;
  $('instLog').textContent = '';
  syncInstallButtons();
  const d = dev();
  if (mode === 'build') {
    instLogLine(`Exporting and building for ${d.name} (${d.target}), API level ${d.api}…`);
    const br = await API.installBuild(await installPayload());
    if (!br || br.ok === false) {
      instLogLine(`build failed: ${(br && br.error) || 'unknown error'}`);
      $('instState').textContent = 'build failed';
      instBusy = false;
      syncInstallButtons();
      renderRecents();
      return;
    }
    instLogLine(`build ok · ${(br.artifacts || []).length} artifact(s) in ${br.outDir}`);
  }
  instLogLine('starting the server…');
  const res = await API.installStart(await installPayload());
  instBusy = false;
  if (res && res.ok === false) instLogLine('server error: ' + res.error);
  else instLogLine(`serving ${res.installUrl || res.pageUrl}`);
  await refreshInstall(res);
}
async function openInstallModal() {
  if (!project) return;
  $('installModal').hidden = false;
  $('instLog').textContent = '';
  fillInstallAddresses(null);
  await refreshInstall();
  if (instLast.running) {
    instLogLine(`serving ${instUrlFor(instLast) || ''}`);
    instLogLine('waiting for the watch to fetch the package…');
  } else {
    instLogLine('Press “Build & serve” to package the watchface and start the server.');
  }
}
$('btnInstall').onclick = openInstallModal;
$('instClose').onclick = () => { $('installModal').hidden = true; };
$('instBuild').onclick = () => doInstall('build');
$('instServe').onclick = () => doInstall('serve');
$('instStop').onclick = async () => {
  instLogLine('stopping the server…');
  const st = await API.installStop();
  await refreshInstall(st);
};
$('instFolder').onclick = () => API.installOpenFolder();
$('instCopy').onclick = () => { const u = instUrlFor(instLast); if (u) copyText(u); };
$('instCopyEncoded').onclick = () => { const p = instQrPayload(instLast); if (p) copyText(p); };
$('instOpen').onclick = () => { const u = instUrlFor(instLast); if (u) API.openExternal(u); };
$('instAddress').onchange = async () => {
  // the server binds every interface, only the advertised URL changes
  if (instLast) instLast = { ...instLast, host: $('instAddress').value };
  await updateInstallQr();
  const u = instUrlFor(instLast);
  $('instUrl').textContent = u || '—';
  syncInstallButtons();
};
$('instPort').onchange = () => {
  const p = +$('instPort').value;
  if (!Number.isInteger(p) || p < 1024 || p > 65535) { status('Port must be between 1024 and 65535.', true); $('instPort').value = (instLast && instLast.port) || 7331; return; }
  if (instLast && instLast.running && instLast.port !== p) instLogLine(`port ${p} applies the next time you start the server (still on ${instLast.port}).`);
};
for (const r of document.querySelectorAll('input[name="instQrWhat"]')) {
  r.onchange = async () => {
    if (!r.checked) return;
    instQrWhat = r.value;
    await updateInstallQr();
    const u = instUrlFor(instLast);
    $('instUrl').textContent = u || '—';
    syncInstallButtons();
  };
}

// --------------------------------------------------------------------- init --
async function init() {
  META = await API.meta();
  DEVICES = META.devices;
  DATA_TYPES = META.dataTypes;
  KINDS = META.kinds;
  SHOW_LEVELS = META.showLevels;
  WEATHER_ICONS = META.weatherIcons;
  SYSTEM_STATUS = META.systemStatus;
  DT_MAX = META.dtMax || {};
  EDIT_TYPES = META.editTypes || [];
  BUNDLED_FONTS = META.fonts || [];
  FONT_VARIATIONS = META.fontVariations || {};
  for (const d of DATA_TYPES) DT_BY_KEY[d.key] = d;
  for (const k of KINDS) KIND_BY_ID[k.id] = k;
  fillFontSelect($('projFont'));
  fillDeviceSelect($('newFaceDevice'));
  $('newFaceDevice').value = DEVICES[0].target;
  glyphFont = $('projFont').value || DEFAULT_GLYPH_FONT;
  buildComponentsMenu();
  buildPresetsMenu();
  buildGlyphsMenu();
  resetTestData();
  renderTestData();
  setPreviewMode('normal');
  setLiveClock(true);
  setEmptyState();
  API.onCloseRequest(async () => {
    // a failure in the prompt must never leave the window impossible to close
    let ok = true;
    try { ok = await guardUnsaved(); } catch (e) { ok = true; }
    if (ok) API.closeConfirmed(); else API.closeCancelled();
  });
  API.onBuildLog((line) => { appendLog(line); if (!$('installModal').hidden) instLogLine(line); });
  API.onLanRequest((req) => {
    if ($('installModal').hidden) return;
    instLogLine(`${req.method} ${req.url} → ${req.status} ${req.label || ''}${req.ip ? '  (' + String(req.ip).replace(/^::ffff:/, '') + ')' : ''}`);
  });
  // Animation preview: the draw code reads animTick in 1/30 s units, so advance
  // it from the wall clock and sample at ~30 Hz. (Sampling at 120 ms made a
  // 30 fps animation look like ~8 fps, next to nothing like the export.)
  let animClock = 0;
  setInterval(() => {
    if (exportRender || !project) return;
    const now = performance.now();
    const dt = animClock ? Math.min(0.5, (now - animClock) / 1000) : 0;
    animClock = now;
    loopClock += dt;
    if (!elements().some((e) => e.kind === 'IMG_ANIM' && e.visible !== false) && !(previewMode === 'normal' && loopsMove())) return;
    animTick += dt * 30;
    render();
  }, 33);
}
init().catch((e) => {
  document.body.innerHTML = `<pre style="padding:24px;color:#ffb4b4">Failed to start: ${e && e.message ? e.message : e}</pre>`;
});

