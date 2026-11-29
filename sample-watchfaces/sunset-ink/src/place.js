// ===== Sunset Ink: placement, measured from the reference (the 1199x1312 image cropped to its screen, 390x450) =====
const ART = /*ART*/{};
const nm = (n) => E(n) || (() => { throw new Error('no layer ' + n); })();
const loadB64 = (b64) => new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.src = 'data:image/png;base64,' + b64; });
const canvasOf = async (k) => { const im = await loadB64(ART[k]); const c = mk(im.width, im.height); c.getContext('2d').drawImage(im, 0, 0); return c; };
const pimg = async (k) => addProjectImage('s_' + k + '.png', await canvasOf(k), {}).name;
const INK = '#14100d';
await document.fonts.load('700 26px "Libre Caslon Text"'); await document.fonts.load('italic 700 22px "Libre Baskerville Italic"');

// --- scene and ornaments (static pictures under every reading) ---
let z = 1;
const put = async (key, name, cx, cy, show) => {
  const c = await canvasOf(key); const e = await addImg('s_' + key, c, cx - c.width / 2, cy - c.height / 2, name, show || 'normal'); under(e, z++); return e;
};
{ const c = await canvasOf('scene'); const e = await addImg('s_scene', c, 0, 0, 'Scene', 'normal'); under(e, z++); }

// --- the time: hour, colon, minute from the owner's digit sheet (the two sides are 7 px apart in height in the reference) ---
const DIGS = []; for (let i = 0; i < 10; i++) DIGS.push(await pimg('d_' + i));
const DIGA = []; for (let i = 0; i < 10; i++) DIGA.push(await pimg('da_' + i));
const COL = await pimg('d_colon'), COLA = await pimg('da_colon');
{
  const h = nm('Hour'), m = nm('Minute'), c = nm('Colon');
  h.images = DIGS.slice(); m.images = DIGS.slice(); h.space = HOUR_SPACE; m.space = MIN_SPACE; c.src = COL;
  await loadAllImages();
  await align(['Hour'], { l: HOUR_L, cy: HOUR_CY });
  await align(['Minute'], { l: MIN_L, cy: MIN_CY });
  await align(['Colon'], { cx: COLON_C[0], cy: COLON_C[1] });
}
// --- the always-on clock: the same digits in one dim colour, centred ---
{
  const before = new Set(project.elements);
  await applyPreset('clock');
  const added = project.elements.filter((e) => !before.has(e));
  const ao = {};
  for (const e of added) { const b = e.name.replace(/ ?\d+$/, ''); ao[b] = e; e.name = b + ' AOD'; e.show = 'aod'; }
    const h = ao.Hour, m = ao.Minute, c = ao.Colon;
  h.images = DIGA.slice(); m.images = DIGA.slice(); h.space = HOUR_SPACE; m.space = MIN_SPACE; c.src = COLA;
  await loadAllImages();
  const cy = 225, gap = 14;
  await align(['Hour AOD'], { l: 0, cy }, 'aod'); await align(['Minute AOD'], { l: 0, cy }, 'aod');
  const bh = await inkBox(['Hour AOD'], 'aod'), bm = await inkBox(['Minute AOD'], 'aod'), bc = await inkBox(['Colon AOD'], 'aod');
  const x0 = 195 - (bh.w + gap + bc.w + gap + bm.w) / 2;
  await align(['Hour AOD'], { l: x0, cy }, 'aod'); await align(['Colon AOD'], { l: x0 + bh.w + gap, cy }, 'aod');
  await align(['Minute AOD'], { l: x0 + bh.w + gap + bc.w + gap, cy }, 'aod');
  project.groups = project.groups || {}; project.groups.gClockA = 'Clock AOD';
  for (const n of ['Hour AOD', 'Colon AOD', 'Minute AOD']) { const e = E(n); if (e) e.group = 'gClockA'; }
}
// --- date: "Tue, Jan 21" in the owner's italic serif; weekday names carry the comma (translations) ---
{
  const wd = nm('Weekday'), mo = nm('Month'), dd = nm('Day');
  wd.labelAlign = 'right'; mo.labelAlign = 'left'; mo.labelCase = ''; wd.labelCase = '';
  glyphFont = 'Libre Baskerville Italic'; glyphOpts.color = INK; mo.isCharacter = true; mo.part = 'month'; rememberGlyphStyle(mo, 23); glyphFont = 'Libre Caslon Text'; mo.images = await genLabelSet(mo, 'month');   // month NAMES (Jan), not the number
  dd.space = DAY_SPACE;
  await rerenderGlyphLayers([wd, mo, dd], { quiet: true }); await loadAllImages();
  park(['Weekday', 'Month', 'Day']);
  await align(['Day'], { l: DATE_DAY_L, b: DATE_BASE });          // lining digits: the ink bottom is the baseline
  wd.y = dd.y; mo.y = dd.y;                                        // the three pictures share one cell and baseline
  await align(['Weekday'], { r: DATE_WD_R }); await align(['Month'], { l: DATE_MO_L });
}
// --- readings: ink centred on the reference's boxes ---
{
  const t = nm('Temperature'), b = nm('Battery'), s = nm('Steps'), h = nm('Heart rate');
  park(['Temperature', 'Battery', 'Steps', 'Heart rate']);
  // the readings use the reference-style italic digits (cut from the owner's sheet), one cell size, one baseline.
  // inkBox() only sees non-black pixels, and this ink is black: measure with white copies of the same pictures, then swap the black ones in
  const whiteOf = async (k) => { const c = await canvasOf(k), g = c.getContext('2d'); g.globalCompositeOperation = 'source-in'; g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); return addProjectImage('s_w_' + k + '.png', c, {}).name; };
  const NK = []; for (let i = 0; i < 10; i++) NK.push('n_' + i);
  const NIMG = [], NW = [];
  for (const k of NK) { NIMG.push(await pimg(k)); NW.push(await whiteOf(k)); }
  const NDEG = await pimg('n_degc'), NPCT = await pimg('n_pct'), WDEG = await whiteOf('n_degc'), WPCT = await whiteOf('n_pct');
  for (const e of [t, b, s, h]) { e.images = NW.slice(); e.alignH = 'CENTER_H'; e.hSpace = READ_SPACE; e.unit = ''; }
  t.unit = WDEG; b.unit = WPCT;
  await loadAllImages();
  await align(['Temperature'], { cx: TEMP_C[0], cy: TEMP_C[1] });
  await align(['Battery'], { cx: BAT_C[0], cy: BAT_C[1] });
  await align(['Steps'], { cx: STEP_C[0], cy: STEP_C[1] });
  await align(['Heart rate'], { cx: HR_C[0], cy: HR_C[1] });
  for (const e of [t, b, s, h]) e.images = NIMG.slice();
  t.unit = NDEG; b.unit = NPCT;
  await loadAllImages();
}
for (const n of ['Hour', 'Colon', 'Minute', 'Temperature', 'Battery', 'Steps', 'Heart rate', 'Weekday', 'Month', 'Day']) { const e = E(n); if (e) e.alpha = INK_ALPHA; }
// --- groups ---
project.groups = project.groups || {};
const grp = (id, label, names) => { project.groups[id] = label; for (const n of names) { const e = E(n); if (e) e.group = id; } };
grp('gDate', 'Date', ['Weekday', 'Month', 'Day']);
grp('gTemp', 'Temperature', ['Temperature']);
grp('gBat', 'Battery', ['Battery']);
grp('gSteps', 'Steps', ['Steps']);
grp('gHr', 'Heart rate', ['Heart rate']);
// measured ink boxes of the live layers, kept in project.inkMeasure for src/ink.py (not in the description)
{ const out = {}; for (const n of ['Hour', 'Colon', 'Minute', 'Weekday', 'Month', 'Day', 'Temperature', 'Battery', 'Steps', 'Heart rate', 'Hour AOD', 'Colon AOD', 'Minute AOD']) { const b = await inkBox([n], /AOD/.test(n) ? 'aod' : 'normal'); out[n] = [b.x, b.r, b.y, b.b]; } project.inkMeasure = out; }
return 'done';
