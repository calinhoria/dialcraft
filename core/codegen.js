'use strict';
// Zeus CLI project generator: designer model -> app.json + app.js + watchface JS.
//
// The generated watchface follows the v3 shape used by the official samples
// (zepp-health/zeppos-samples, watchface/3.0/timer): `WatchFace({...})` with
// `@zos/ui` widgets, `px()` scaled coordinates (designWidth = screen width) and
// `show_level` per widget for the normal / AOD / edit states.
//
// Widget parameters are documented at https://docs.zepp.com/docs/watchface/api/hmUI/widget/
const { watchLoopName } = require('./loops');
const path = require('path');
const { deviceByKey, platformsFor } = require('./devices');
const { dataType, DT_MAX } = require('./datatypes');
const { apiVersionFor } = require('./fonts');

function hexToNum(hex) {
  const s = String(hex || '#ffffff').replace('#', '');
  const v = parseInt(s.length === 3 ? s.split('').map((c) => c + c).join('') : s, 16);
  return Number.isFinite(v) ? v : 0xffffff;
}
function num(n) { return Number.isFinite(+n) ? Math.round(+n) : 0; }
function p(n) { return `px(${num(n)})`; }
function ident(s) { return String(s || 'x').replace(/[^\w]+/g, '_').replace(/^(\d)/, '_$1'); }
// IMG_ANIM finds its frames by name: <anim_path>/<anim_prefix>_<index>.<anim_ext>.
// The prefix is therefore also the frame file's stem, so keep it [\w] and stable
// for a given layer; writeZeusProject() names the exported frames with it.
function animPrefixFor(el) { return ident((el && el.animPrefix) || (el && el.name)).toLowerCase(); }
// hmUI.show_level is a bitmask: ONLY_NORMAL 1, ONLY_AOD 2, ONLY_EDIT 4 (the docs
// also spell the AOD bit ONAL_AOD — same value, the watchface typedefs and every
// shipping face use ONLY_AOD)
function showLevel(show) {
  switch (show) {
    case 'aod': return 'ui.show_level.ONLY_AOD';
    case 'edit': return 'ui.show_level.ONLY_EDIT';
    case 'normal': return 'ui.show_level.ONLY_NORMAL';
    default: return 'ui.show_level.ONLY_NORMAL | ui.show_level.ONLY_AOD';
  }
}
// image names are stored as `images/<name>` in the model; the watch reads them
// relative to the target asset root, so the code uses a tiny path helper
// image names come from uploads and imported faces, so they are quoted as JS
// string literals — a stray quote must never break the generated code
function q(s) { return `'${String(s).replace(/[\\']/g, '\\$&').replace(/\r/g, '\\r').replace(/\n/g, '\\n')}'`; }
function A(name) { return `A(${q(name)})`; }
function asset(el, key) {
  const name = el[key];
  return name ? A(name) : null;
}
function validHandle(h) { return typeof h === 'string' && /^[A-Za-z_$][\w$]*$/.test(h) && !['W', 'F'].includes(h); }
// LAYOUT, for code of your own: where each layer with a code handle sits and how big it is on THIS device, so the code needs no fixed numbers and
// "Change device" keeps it right. x, y, w, h (a picture layer without a size: its picture's), imgW, imgH (its first picture); LAYOUT.screen = the
// screen. Plain design px: scale them with pxv() like any computed number. The editor's Run code builds the same table (renderer.js codeLayout).
function codeLayout(project, device) {
  const size = new Map((project.images || []).map((i) => [i.name, i]));
  const out = { screen: { w: device.w, h: device.h } };
  for (const e of project.elements || []) {
    if (!validHandle(e.handle)) continue;
    const m = size.get(e.src || (e.images || []).find(Boolean) || (e.frames || []).find(Boolean)) || {};
    out[e.handle] = { x: num(e.x), y: num(e.y), w: num(e.w) || num(m.width), h: num(e.h) || num(m.height), imgW: num(m.width), imgH: num(m.height) };
  }
  return out;
}
// The access codes of the @zos/sensor classes (docs.zepp.com, the "permission code" of each class page). Without its code in app.json the watch
// answers "permission denied" to `new X()`. Classes that are not here (Time, Battery, Weather, Screen, Wear, Vibrator) need none.
const SENSOR_PERM = {
  Step: 'data:user.hd.step', Calorie: 'data:user.hd.calorie', HeartRate: 'data:user.hd.heart_rate', Stand: 'data:user.hd.stand', FatBurning: 'data:user.hd.fat_burning',
  Pai: 'data:user.hd.pai', Sleep: 'data:user.hd.sleep', Stress: 'data:user.hd.stress', BloodOxygen: 'data:user.hd.spo2', Distance: 'data:user.hd.distance',
  BodyTemperature: 'data:user.hd.body_temp', Workout: 'data:user.hd.workout', Accelerometer: 'device:os.accelerometer', Gyroscope: 'device:os.gyroscope',
  Compass: 'device:os.compass', Barometer: 'device:os.barometer', Geolocation: 'device:os.geolocation',
};
// The sensor classes a face's own code uses: imported from '@zos/sensor' (also renamed with `as`, or through `import * as ns`) and named in the code.
function codeSensors(project) {
  const plain = (s) => String(s || '').replace(/\/\*[\s\S]*?\*\//g, ' ').replace(/(^|[^:'"`\\])\/\/.*$/gm, '$1');
  const imports = plain(project.userImports), code = `${plain(project.userCodeBefore)}\n${plain(project.userCode)}`, found = [];
  const word = (name) => new RegExp(`(^|[^\\w$.])${name.replace(/\$/g, '\\$')}(?![\\w$])`).test(code);
  for (const m of imports.matchAll(/import\s*\{([^}]*)\}\s*from\s*['"]@zos\/sensor['"]/g)) {
    for (const part of m[1].split(',')) {
      const [cls, local] = part.trim().split(/\s+as\s+/);
      if (cls && word(local || cls)) found.push(cls);
    }
  }
  for (const m of imports.matchAll(/import\s*\*\s*as\s+([\w$]+)\s+from\s*['"]@zos\/sensor['"]/g)) {
    for (const cls of Object.keys(SENSOR_PERM)) if (word(`${m[1]}.${cls}`.replace('.', '\\.'))) found.push(cls);
  }
  return found;
}
// The face's own imports without the names the generated file already imports from the same place (a layer and the code both reading Step gave
// "Identifier 'Step' has already been declared" and the build stopped). Only exact doubles go; every other import stays as it was written.
const IMPORT_RE = /^([ \t]*)import\s+([^'";]+?)\s*from\s*(['"])([^'"]+)\3[ \t]*(;?)/gm;
function importNames(clause) {
  const braces = /\{([^}]*)\}/.exec(clause), star = /\*\s*as\s+([\w$]+)/.exec(clause), def = /^([\w$]+)\s*(?:,|$)/.exec(clause.trim());
  const named = braces ? braces[1].split(',').map((s) => s.trim()).filter(Boolean).map((text) => { const [name, local] = text.split(/\s+as\s+/); return { text, name, local: local || name }; }) : [];
  return { def: def && def[1], star: star && star[1], named, plain: !/\/[/*]/.test(clause) };
}
function withoutDoubleImports(userImports, generated) {
  const have = new Set();
  for (const m of generated.matchAll(IMPORT_RE)) {
    const n = importNames(m[2]);
    if (n.def) have.add(`${m[4]}|default|${n.def}`);
    if (n.star) have.add(`${m[4]}|*|${n.star}`);
    for (const x of n.named) have.add(`${m[4]}|${x.name}|${x.local}`);
  }
  return userImports.replace(IMPORT_RE, (all, pad, clause, q, mod, end) => {
    const n = importNames(clause);
    if (!n.plain) return all;                                    // a comment inside the braces: leave the line alone
    const def = n.def && !have.has(`${mod}|default|${n.def}`) ? n.def : '', star = n.star && !have.has(`${mod}|*|${n.star}`) ? n.star : '';
    const named = n.named.filter((x) => !have.has(`${mod}|${x.name}|${x.local}`));
    if (def === (n.def || '') && star === (n.star || '') && named.length === n.named.length) return all;
    const parts = [def, star && `* as ${star}`, named.length && `{ ${named.map((x) => x.text).join(', ')} }`].filter(Boolean);
    return parts.length ? `${pad}import ${parts.join(', ')} from ${q}${mod}${q}${end}` : '';
  }).trim();
}
const usesLayout = (code) => /\bLAYOUT\b/.test(code) && !/\b(?:const|let|var|function|class)\s+LAYOUT\b/.test(code);
function arrName(el) { return `img_${ident(el.name)}_${el.id.slice(-4)}`; }

// ---- translations ----
// A layer's pictures for the other languages (project.i18n / el.sets): { 'ro-RO': [names] }. Only languages the project lists are used.
const { LANGUAGES, forTag } = require('./languages');
const langList = (project) => ((project && project.i18n && project.i18n.languages) || []).filter((c) => LANGUAGES.some((l) => l.code === c));
const defaultLangCode = (project) => { const l = forTag(project && project.language); return l ? l.code : 'en-US'; };
const hasLanguages = (project) => langList(project).some((c) => c !== defaultLangCode(project));
const setsOf = (el, project) => {
  const out = {};
  if (!el || !el.sets || !hasLanguages(project)) return out;
  for (const c of langList(project)) if (c !== defaultLangCode(project) && Array.isArray(el.sets[c]) && el.sets[c].filter(Boolean).length) out[c] = el.sets[c];
  return out;
};
const langId = (c) => LANGUAGES.find((l) => l.code === c).id;
// app.json `i18n`: with one language it stays as it always was; with more, one entry per language (the store name and description)
const i18nFor = (project) => {
  const name = project.name || 'Watchface';
  if (!hasLanguages(project)) return { 'en-US': { appName: name, icon: 'images/preview.png' } };
  const meta = (project.i18n && project.i18n.meta) || {};
  const out = {};
  for (const c of [defaultLangCode(project), ...langList(project).filter((x) => x !== defaultLangCode(project))]) {
    const e = { appName: ((meta.appName || {})[c] || name), icon: 'images/preview.png' };
    const d = (meta.description || {})[c];
    if (d) e.description = String(d).slice(0, 120);
    out[c] = e;
  }
  return out;
};
const textStrings = (el, project) => {   // translated texts of a TEXT layer: { 'ro-RO': 'Pași' }
  const t = project && project.i18n && project.i18n.strings && project.i18n.strings[el.id];
  const out = {};
  if (!t || !hasLanguages(project)) return out;
  for (const c of langList(project)) if (c !== defaultLangCode(project) && typeof t[c] === 'string' && t[c] !== '') out[c] = t[c];
  return out;
};
// every language the generated code has to tell apart (the layers' sets and texts), plus the default one
const usedLangs = (project, els) => {
  const set = new Set();
  for (const el of els) {
    for (const c of Object.keys(setsOf(el, project))) set.add(c);
    if (el.kind === 'TEXT') for (const c of Object.keys(textStrings(el, project))) set.add(c);
  }
  if (set.size) set.add(defaultLangCode(project));
  return [...set];
};
const arrLang = (el, code) => `${arrName(el)}__${code.replace(/[^A-Za-z0-9]+/g, '_')}`;

// A widget that has lost its picture would be built with a reference to an
// image the package does not contain — the watch then fails to initialise the
// face, taking every widget after it down as well. Those layers are reported
// and left out of the code instead.
function missingPicture(el) {
  switch (el.kind) {
    case 'IMG': return !el.src && !variantsOf(el);
    case 'IMG_POINTER': case 'DATE_POINTER': return !el.src;
    case 'IMG_ANIM': return !(el.frames || []).length;
    case 'IMG_LEVEL': case 'IMG_PROGRESS': case 'TEXT_IMG': return !(el.images || []).length;
    default: return false;
  }
}

// The TEXT widget only takes a flat `color` (plus text_size / font / spacing —
// see the docs link above). A gradient fill, an outline, bold or italic exist
// only in the designer, so those layers are rasterised by the renderer into a
// transparent PNG and emitted as an IMG instead. Keep in sync with
// needsTextBake() in renderer.js.
function needsTextBake(el) {
  if (!el || el.kind !== 'TEXT') return false;
  const fill = el.fillType || 'solid';
  return fill !== 'solid' || !!el.bold || !!el.italic || (+el.borderWidth || 0) > 0 || !!(+el.shadowX || +el.shadowY || +el.shadowBlur);
}
function bakeReason(el) {
  const why = [];
  if ((el.fillType || 'solid') === 'gradient') why.push('gradient fill');
  else if ((el.fillType || 'solid') === 'css') why.push('CSS gradient fill');
  else if ((el.fillType || 'solid') === 'outline') why.push('outline fill');
  if (el.bold) why.push('bold');
  if (el.italic) why.push('italic');
  if ((+el.borderWidth || 0) > 0) why.push('border');
  if (+el.shadowX || +el.shadowY || +el.shadowBlur) why.push('shadow');
  return why.join(' + ') || 'styled text';
}

// one line of `key: value,` when the value is present
function kv(lines, key, value, when = true) {
  if (!when || value === null || value === undefined || value === '') return;
  lines.push(`    ${key}: ${value},`);
}

// an Image layer with two or more pictures is a variants layer: a Tap zone cycles them
function variantsOf(el) {
  return el && el.kind === 'IMG' && Array.isArray(el.images) && el.images.filter(Boolean).length >= 2 ? el.images.filter(Boolean) : null;
}
// a variants layer can follow the time of day: variantHours holds the hour (0-24, fractions allowed) each picture starts at
function hoursOf(el) {
  const v = variantsOf(el);
  const h = el && el.variantHours;
  return v && Array.isArray(h) && h.length === v.length && h.every((x) => Number.isFinite(+x)) ? h.map(Number) : null;
}
function emitElement(el, ctx, out) {
  const { arrays } = ctx;
  const variants = variantsOf(el);
  if (variants && el.show === 'aod') el = { ...el, src: variants[0] };   // AOD keeps the first picture
  const L = [];
  const sl = `show_level: ${showLevel(el.show)}`;
  const alpha = el.alpha != null && el.alpha < 255 ? `alpha: ${Math.max(0, num(el.alpha))},` : null;

  // a box behind the text (its rectangle is stamped by the designer at export time)
  if (el.boxOn && el.boxRect) {
    const r = el.boxRect, B = [];
    B.push(`  // box behind ${ident(el.name)}`);
    B.push('  ui.createWidget(ui.widget.FILL_RECT, {');
    kv(B, 'x', p(r.x)); kv(B, 'y', p(r.y)); kv(B, 'w', p(r.w)); kv(B, 'h', p(r.h));
    if (+el.boxRadius) kv(B, 'radius', p(el.boxRadius));
    kv(B, 'color', `0x${hexToNum(el.boxColor || '#000000').toString(16).padStart(6, '0')}`);
    const op = Math.max(0, Math.min(100, el.boxOpacity == null ? 60 : +el.boxOpacity));
    if (op < 100) kv(B, 'alpha', Math.round(op * 2.55));
    kv(B, 'show_level', showLevel(el.show));
    out.push(B.join('\n') + '\n  })');
  }

  switch (el.kind) {
    case 'POLYLINE': {
      // the firmware draws the line for the reading (docs: only HEART and SLEEP are supported); the
      // docs spell the widget GRADKIENT_POLYLINE
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(el.w || 200)); kv(L, 'h', p(el.h || 80));
      kv(L, 'type', `ui.data_type.${el.dataType === 'SLEEP' ? 'SLEEP' : 'HEART'}`);
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  try { ui.createWidget(ui.widget.GRADKIENT_POLYLINE, {\n${L.join('\n')}\n  }) } catch (e) {}`);
      break;
    }
    case 'SLEEP_CHART': {
      // A GROUP the face fills with one FILL_RECT per sleep stage (the Maker's sleep chart).
      // Everything sensor-related sits in try/catch: a missing API must not stop the face.
      ctx.sensors.add('Sleep');
      const k = ctx.sleepCharts = (ctx.sleepCharts || 0) + 1;
      const v = `sleepChart_${k}`;
      const hex = (c) => `0x${hexToNum(c).toString(16).padStart(6, '0')}`;
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(el.w || 215)); kv(L, 'h', p(el.h || 69));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  const ${v} = ui.createWidget(ui.widget.GROUP, {\n${L.join('\n')}\n  })`);
      out.push(`  try {`);
      out.push(`    const sleep = new Sleep()`);
      out.push(`    if (sleep.updateInfo) sleep.updateInfo()`);
      out.push(`    const stages = sleep.getStage ? sleep.getStage() : []`);
      out.push(`    const M = sleep.getStageConstantObj ? sleep.getStageConstantObj() : {}`);
      out.push(`    if (stages && stages.length) {`);
      out.push(`      const colors = [${hex(el.colorDeep)}, ${hex(el.colorLight)}, ${hex(el.colorRem)}, ${hex(el.colorWake)}]`);
      out.push(`      const t0 = stages[0].start`);
      out.push(`      const total = Math.max(1, stages[stages.length - 1].stop + 1 - t0)`);
      out.push(`      const sx = px(${num(el.w) || 215}) / total`);
      out.push(`      const sy = px(${num(el.h) || 69}) / 4`);
      out.push(`      for (const s of stages) {`);
      out.push(`        const row = s.model === M.WAKE_STAGE ? 0 : s.model === M.REM_STAGE ? 1 : s.model === M.LIGHT_STAGE ? 2 : 3`);
      out.push(`        ${v}.createWidget(ui.widget.FILL_RECT, { x: (s.start - t0) * sx, y: row * sy, w: Math.max(2, (s.stop + 1 - s.start) * sx), h: sy, radius: 5, color: colors[3 - row] })`);
      out.push(`      }`);
      out.push(`    }`);
      out.push(`  } catch (e) {}`);
      break;
    }
    case 'PAI_CHART': {
      // A GROUP the face fills with one FILL_RECT per day: the last 7 PAI values, oldest left, today right.
      // getLastWeek() is index 0 = today; a missing API leaves the group empty rather than stopping the face.
      ctx.sensors.add('Pai');
      const k = ctx.paiCharts = (ctx.paiCharts || 0) + 1;
      const v = `paiChart_${k}`;
      const hex = (c) => `0x${hexToNum(c).toString(16).padStart(6, '0')}`;
      const W = num(el.w) || 215, Hh = num(el.h) || 80;
      const ls = Math.max(8, num(el.labelSize) || 18);
      const lh = el.labels === false ? 0 : ls + 4;
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(W)); kv(L, 'h', p(Hh));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  const ${v} = ui.createWidget(ui.widget.GROUP, {\n${L.join('\n')}\n  })`);
      out.push(`  try {`);
      out.push(`    const pai = new Pai()`);
      out.push(`    let vals = []`);
      out.push(`    try { vals = pai.getLastWeek ? pai.getLastWeek() : [] } catch (e1) { vals = [] }`);
      out.push(`    if (!vals || !vals.length) vals = [pai.getToday()]`);
      out.push(`    vals = Array.prototype.slice.call(vals || []).slice(0, 7)`);
      out.push(`    while (vals.length < 7) vals.push(0)`);
      out.push(`    const max = Math.max(10, ...vals)`);
      out.push(`    const slot = px(${W}) / 7, bw = Math.max(2, slot * 0.6), ch = px(${Hh - lh})`);
      out.push(`    const today = new Date().getDay()`);
      out.push(`    for (let i = 0; i < 7; i++) {`);
      out.push(`      const val = Math.max(0, +vals[6 - i] || 0)`);
      out.push(`      const bh = Math.max(2, Math.round(ch * val / max))`);
      out.push(`      ${v}.createWidget(ui.widget.FILL_RECT, { x: Math.round(i * slot + (slot - bw) / 2), y: ch - bh, w: Math.round(bw), h: bh, radius: Math.min(6, Math.round(bw / 2)), color: i === 6 ? ${hex(el.colorToday)} : ${hex(el.color)} })`);
      if (lh) {
        out.push(`      try { ${v}.createWidget(ui.widget.TEXT, { x: Math.round(i * slot), y: ch + px(2), w: Math.round(slot), h: px(${lh}), text: 'SMTWTFS'.charAt((today - (6 - i) + 14) % 7), text_size: px(${ls}), color: ${hex(el.labelColor)}, align_h: ui.align.CENTER_H }) } catch (e3) {}`);
      }
      out.push(`    }`);
      out.push(`  } catch (e) {`);
      out.push(`    try { ${v}.createWidget(ui.widget.TEXT, { x: 0, y: 0, w: px(${W}), h: px(${Hh}), text: 'PAI: ' + (e && e.message ? e.message : e), text_size: px(16), color: 0xff5555, align_h: ui.align.CENTER_H, text_style: ui.text_style.WRAP }) } catch (e2) {}`);
      out.push(`  }`);
      break;
    }
    case 'BAR': {
      // The Maker's "linear scale": a FILL_RECT the code resizes with the reading (there is no
      // framework binding for it, so a sensor updater sets its length, like the arcs' LEVEL).
      const dt = dataType(el.dataType);
      const len = Math.max(1, num(el.length) || 100), lw = Math.max(1, num(el.lineWidth) || 10);
      const k = ctx.bars = (ctx.bars || 0) + 1;
      const v = `bar_${k}`;
      const colour = `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`;
      const x0 = num(el.x), y0 = num(el.y);
      kv(L, 'x', p(x0)); kv(L, 'y', p(y0));
      kv(L, 'w', el.vertical ? p(lw) : 'px(0)'); kv(L, 'h', el.vertical ? 'px(0)' : p(lw));
      if (el.rounded) kv(L, 'radius', p(Math.round(lw / 2)));
      kv(L, 'color', colour);
      if (el.alpha != null && el.alpha < 255) kv(L, 'alpha', Math.max(0, num(el.alpha)));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  const ${v} = ui.createWidget(ui.widget.FILL_RECT, {\n${L.join('\n')}\n  })`);
      // the fraction of the bar to fill, from the reading
      let frac = '0';
      const lines = [];
      if (dt && dt.reader) {
        const { cls, get } = dt.reader;
        ctx.sensors.add(cls);
        const sv = `s_${ident(el.dataType).toLowerCase()}`;
        (ctx.sensorDecl || (ctx.sensorDecl = new Map())).set(sv, cls)   // declared once at the top of the view (see generateWatchface): a layer inside a complication choice sits in its own block
        const isTarget = /Target$/.test(el.dataType) || /getTarget/.test(get);
        const targetBased = /STEP|CAL|STAND|FAT_BURNING/.test(el.dataType) && !isTarget;
        frac = targetBased ? `${sv}.getCurrent() / (${sv}.getTarget() || 1)` : `${sv}.${get}() / ${DT_MAX[el.dataType] || 100}`;
        const upd = `upd_${v}`;
        const total = `px(${len})`;
        const fill = `Math.round(${total} * Math.max(0, Math.min(1, ${frac})))`;
        const place = [];
        // On the watch a MORE with only some of the four geometry values is accepted and ignored (the bar never moved),
        // so every update sends x, y, w and h together.
        if (el.vertical) {
          const off = el.mirror ? `Math.round((${total} - fill) / 2)` : el.inversion ? `${total} - fill` : '0';
          place.push(`x: px(${x0})`, `y: px(${y0}) + ${off}`, `w: px(${lw})`, 'h: fill');
        } else {
          const off = el.mirror ? `Math.round((${total} - fill) / 2)` : el.inversion ? `${total} - fill` : '0';
          place.push(`x: px(${x0}) + ${off}`, `y: px(${y0})`, 'w: fill', `h: px(${lw})`);
        }
        lines.push(`  const ${upd} = () => {`, `    const fill = ${fill}`, `    ${v}.setProperty(ui.prop.MORE, { ${place.join(', ')} })`, '  }', ...onSensorChange(cls, sv, upd), `  refreshers.push(${upd})`, `  ${upd}()`);
      } else ctx.warnings.push(`${el.name}: ${el.dataType || 'no reading'} has no automatic reader — the bar stays empty on the watch`);
      for (const l of lines) out.push(l);
      break;
    }
    case 'TAP': {
      if (el.show === 'aod') break;   // the always-on display takes no taps
      // the code that one action runs: the tap, and the long press (the docs' BUTTON click_func / longpress_func, 700 ms)
      const actionBody = (act, sysApp, appUrl, which) => {
        let b = null;
        const lbl = which === 'long' ? `${el.name} (long press)` : el.name;
        if (act === 'variant') b = 'cycleVariants()';
        else if (act === 'theme') {
          if (ctx.themed) b = 'cycleTheme()';
          else ctx.warnings.push(`${lbl}: no colour themes yet — generate them from the project panel first (left out)`);
        }
        else if (act === 'sysapp' && ctx.api && ctx.api < 3) ctx.warnings.push(`${lbl}: system apps need Zepp OS API 3.0 or newer (this device is ${ctx.api}) — left out`);
        else if (act === 'sysapp' && /^SYSTEM_APP_\w+$/.test(sysApp || '')) {
          // the documented launchApp + SYSTEM_APP_* of @zos/router (API 3.0+); the import is added only when used
          (ctx.routerApps = ctx.routerApps || new Set()).add(sysApp);
          b = `try { launchApp({ appId: ${sysApp}, native: true }) } catch (e) {}`;
          ctx.warnings.push(`${lbl}: opens a system app with launchApp from @zos/router — not yet tried on a watch; if the face shows a black screen, remove this tap zone`);
        } else if (act === 'sysapp') ctx.warnings.push(`${lbl}: no system app chosen — left out`);
        else if (act === 'app' && appUrl) {
          b = `if (typeof hmApp !== 'undefined') hmApp.startApp({ url: ${JSON.stringify(String(appUrl))}, native: true })`;
        } else if (act === 'app') ctx.warnings.push(`${lbl}: no screen chosen — left out`);
        else if (which === 'tap') ctx.warnings.push(`${lbl}: this tap zone has no action here (${el.note ? 'the original ran custom code' : 'none set'}) — left out`);
        if (b && act === 'variant' && !ctx.variants.length) ctx.warnings.push(`${lbl}: no image layer with variants to cycle`);
        return b;
      };
      const body = actionBody(el.action, el.sysApp, el.appUrl, 'tap');
      const longBody = el.longAction && el.longAction !== 'none' ? actionBody(el.longAction, el.longSysApp, el.longAppUrl, 'long') : null;
      if (!body && !longBody) break;
      const fn = (b) => `() => { ${b || ''} }`;
      const longLine = longBody ? `\n    longpress_func: ${fn(longBody)},` : '';
      ctx.usesTap = true;
      if (el.text || el.normalColor) {
        // a visible button: label and/or background colours (the docs' BUTTON text / color / press_color / normal_color / radius)
        const hex = (v) => `0x${hexToNum(v).toString(16).padStart(6, '0')}`;
        const B = [`    x: ${p(el.x)}, y: ${p(el.y)}, w: ${p(el.w)}, h: ${p(el.h)},`, `    text: ${JSON.stringify(String(el.text || ''))},`];
        if (el.textColor) B.push(`    color: ${hex(el.textColor)},`);
        if (el.textSize) B.push(`    text_size: ${p(el.textSize)},`);
        if (el.normalColor) { B.push(`    normal_color: ${hex(el.normalColor)},`, `    press_color: ${hex(el.pressColor || el.normalColor)},`); }
        if (el.radius) B.push(`    radius: ${p(el.radius)},`);
        out.push(`  ui.createWidget(ui.widget.BUTTON, {\n${B.join('\n')}\n    click_func: ${fn(body)},${longLine}\n    show_level: ${showLevel(el.show)},\n  })`);
      } else out.push(`  ui.createWidget(ui.widget.BUTTON, {\n    x: ${p(el.x)}, y: ${p(el.y)}, w: ${p(el.w)}, h: ${p(el.h)},\n    text: '',\n    normal_src: A('tapzone.png'),\n    press_src: A('tapzone.png'),\n    click_func: ${fn(body)},${longLine}\n    show_level: ${showLevel(el.show)},\n  })`);
      break;
    }
    case 'IMG': {
      if (variants) {
        const k = ctx.variants.length;
        const list = `variants_${k}`;
        out.push(`  const ${list} = [${variants.map((n) => A(n)).join(', ')}]`);
        const hours = hoursOf(el);
        if (hours) {
          out.push(`  const hours_${k} = ${JSON.stringify(hours)}`);
          out.push(`  const tod_${k} = () => { const t = new Time(); const h = t.getHours() + t.getMinutes() / 60; let b = -1, mx = 0; for (let i = 0; i < hours_${k}.length; i++) { if (hours_${k}[i] > hours_${k}[mx]) mx = i; if (hours_${k}[i] <= h && (b < 0 || hours_${k}[i] > hours_${k}[b])) b = i } return b < 0 ? mx : b }`);
        }
        out.push(`  const variant_${k} = ui.createWidget(ui.widget.IMG, {`);
        kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
        if (el.w) kv(L, 'w', p(el.w));
        if (el.h) kv(L, 'h', p(el.h));
        L.push(`    src: ${hours ? `${list}[tod_${k}()]` : `${list}[variantIdx % ${list}.length]`},`);
        kv(L, 'show_level', showLevel(el.show));
        out.push(L.join('\n').replace(/,(\s*)$/, '$1') + '\n  })');
        ctx.variants.push({ list, widget: `variant_${k}`, tod: hours ? `tod_${k}` : null, names: Array.isArray(el.variantNames) ? el.variantNames : [] });
        break;
      }
      // A picture for the customise screen is a mask widget: a plain IMG with ONLY_EDIT
      // would also be drawn over the normal face on the watch.
      const maskW = el.show === 'edit' ? (el.editMask === 'fg' || /foreground/i.test(el.name || '') ? 'WATCHFACE_EDIT_FG_MASK' : 'WATCHFACE_EDIT_MASK') : null;
      L.push(maskW ? `  try { const H = (typeof hmUI !== 'undefined' && hmUI.widget && hmUI.widget.${maskW}) ? hmUI : ui; H.createWidget(H.widget.${maskW}, {` : '  ui.createWidget(ui.widget.IMG, {');
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      if (el.w) kv(L, 'w', p(el.w));
      if (el.h) kv(L, 'h', p(el.h));
      if (el.posX) kv(L, 'pos_x', p(el.posX));
      if (el.posY) kv(L, 'pos_y', p(el.posY));
      // A turned picture needs its pivot written. A picture the code turns later (angle 0 now, a pivot set) needs it too: without a
      // pivot the watch picks its own and a turned picture wanders around the dial (measured on a Bip 6 with the ANIM angle probe).
      if (el.angle || el.centerX || el.centerY) {
        if (el.angle) kv(L, 'angle', num(el.angle));
        kv(L, 'center_x', p(el.centerX));
        kv(L, 'center_y', p(el.centerY));
      }
      kv(L, 'src', asset(el, 'src'));
      kv(L, 'show_level', maskW ? 'H.show_level.ONLY_EDIT' : showLevel(el.show));
      out.push(L.join('\n').replace(/,(\s*)$/, '$1') + '\n  })' + (maskW ? ' } catch (e) {}' : ''));
      break;
    }
    case 'TEXT': {
      // A gradient/outline fill, bold or italic cannot be expressed with the
      // TEXT widget (docs: only `color`, `text_size`, `font`, spacing), so those
      // layers are rasterised by the designer and shipped as a picture.
      if (el.dataType && needsTextBake(el)) {
        ctx.warnings.push(`${el.name}: a reading shown as text cannot carry ${bakeReason(el)} — exported with a flat colour`);
      } else if (needsTextBake(el)) {
        if (!el.bakedImage) {
          ctx.warnings.push(`${el.name}: ${bakeReason(el)} — re-export to refresh the baked image`);
        } else {
          L.push(`  // baked by the designer: ${bakeReason(el)}`);
          L.push('  ui.createWidget(ui.widget.IMG, {');
          kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
          kv(L, 'w', p(el.w || 200)); kv(L, 'h', p(el.h || 40));
          kv(L, 'src', asset(el, 'bakedImage'));
          kv(L, 'show_level', showLevel(el.show));
          out.push(L.join('\n') + '\n  })');
          break;
        }
      }
      L.push(`  ui.createWidget(ui.widget.${el.dataType ? 'TEXT_FONT' : 'TEXT'}, {`);
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      kv(L, 'w', p(el.w || 200)); kv(L, 'h', p(el.h || 40));
      kv(L, 'color', `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`);
      kv(L, 'text_size', p(el.size || 32));
      kv(L, 'align_h', `ui.align.${el.alignH || 'CENTER_H'}`);
      kv(L, 'align_v', `ui.align.${el.alignV || 'CENTER_V'}`);
      if (el.lineSpace) kv(L, 'line_space', p(el.lineSpace));
      if (el.charSpace) kv(L, 'char_space', p(el.charSpace));
      if (el.textStyle && el.textStyle !== 'NONE') kv(L, 'text_style', `ui.text_style.${el.textStyle}`);
      if (el.dataType) kv(L, 'type', `ui.data_type.${el.dataType}`);
      else {
        // a fixed text with translations: the watch shows the one in its own language, the original everywhere else
        const tr = textStrings(el, ctx.project), orig = JSON.stringify(el.text == null ? '' : String(el.text));
        if (Object.keys(tr).length) { ctx.usesLang = true; kv(L, 'text', `byLang({ ${Object.entries(tr).map(([c, t]) => `'${c}': ${JSON.stringify(t)}`).join(', ')} }, ${orig})`); }
        else kv(L, 'text', orig);
      }
      if (el.alpha != null && el.alpha < 255) kv(L, 'alpha', Math.max(0, num(el.alpha)));
      // custom typeface: the file is exported next to the images as
      // assets/<target>/fonts/<file> and referenced relative to that folder.
      if (el.fontFile) kv(L, 'font', JSON.stringify(`fonts/${path.basename(String(el.fontFile))}`));
      kv(L, 'show_level', showLevel(el.show));
      out.push(L.join('\n') + '\n  })');
      break;
    }
    case 'TEXT_IMG': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      if (el.w) kv(L, 'w', p(el.w));
      // a fixed text replaces the reading (the docs: `type` is disabled when `text` is set)
      if (el.text) kv(L, 'text', JSON.stringify(String(el.text).replace(/[^0-9]/g, '')));
      else if (el.dataType) kv(L, 'type', `ui.data_type.${el.dataType}`);
      kv(L, 'font_array', arrays[arrName(el)]);
      if (el.hSpace) kv(L, 'h_space', p(el.hSpace));
      // zero padding: the watch fills the reading with leading zeros (alarm 07:03 instead of 7:3, battery 058%)
      if (num(el.padding)) kv(L, 'padding', 'true');
      // a rotated reading (clockwise around x, y)
      if (num(el.angle)) kv(L, 'angle', num(el.angle));
      kv(L, 'align_h', `ui.align.${el.alignH || 'LEFT'}`);
      if (el.unit) { kv(L, 'unit_en', asset(el, 'unit')); kv(L, 'unit_sc', asset(el, 'unit')); kv(L, 'unit_tc', asset(el, 'unit')); }
      // the unit shown when the watch is set to imperial (mi, °F …)
      if (el.unitImperial) { kv(L, 'imperial_unit_en', asset(el, 'unitImperial')); kv(L, 'imperial_unit_sc', asset(el, 'unitImperial')); kv(L, 'imperial_unit_tc', asset(el, 'unitImperial')); }
      if (el.invalid) kv(L, 'invalid_image', asset(el, 'invalid'));
      if (el.dot) kv(L, 'dot_image', asset(el, 'dot'));
      if (el.negative) kv(L, 'negative_image', asset(el, 'negative'));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.TEXT_IMG, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_TIME': {
      const part = el.part || 'hour';
      const pre = part === 'hour12' ? 'hour' : part;
      const follow = num(el.follow) ? 1 : 0;
      // a following part is placed by the watch next to the previous one, so it
      // sends no startX / space / align (same as Zepp's own tool)
      if (!follow) {
        kv(L, `${pre}_startX`, p(el.x)); kv(L, `${pre}_startY`, p(el.y));
      }
      if (pre !== 'hour12') {
        kv(L, `${pre}_zero`, num(el.zero) ? 1 : 0);
        if (!follow) {
          kv(L, `${pre}_space`, p(el.space || 0));
          kv(L, `${pre}_align`, `ui.align.${el.alignH || 'LEFT'}`);
        }
      }
      kv(L, `${pre}_array`, arrays[arrName(el)]);
      if (el.unit) {
        kv(L, `${pre}_unit_en`, asset(el, 'unit'));
        kv(L, `${pre}_unit_sc`, asset(el, 'unit'));
        kv(L, `${pre}_unit_tc`, asset(el, 'unit'));
      }
      kv(L, `${pre}_follow`, num(el.follow) ? 1 : 0);
      // am/pm are optional: only emit them when an AM or PM image was set
      if (part === 'hour12' && (el.am || el.pm)) {
        kv(L, 'am_x', p(el.amX)); kv(L, 'am_y', p(el.amY));
        kv(L, 'am_en_path', asset(el, 'am'));
        kv(L, 'am_sc_path', asset(el, 'am'));
        kv(L, 'am_tc_path', asset(el, 'am'));
        kv(L, 'pm_x', p(el.pmX)); kv(L, 'pm_y', p(el.pmY));
        kv(L, 'pm_en_path', asset(el, 'pm'));
        kv(L, 'pm_sc_path', asset(el, 'pm'));
        kv(L, 'pm_tc_path', asset(el, 'pm'));
      }
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_TIME, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_WEEK': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      const wk = arrays[arrName(el)], wl = (ctx.langArrays || {})[arrName(el)];
      if (wl && wl.length) {
        // the names in the watch's own language; the zh-CN / zh-TW sets also go to the native _sc / _tc slots
        const map = `{ ${wl.map((x) => `'${x.code}': ${x.id}`).join(', ')} }`;
        ctx.usesLang = true;
        kv(L, 'week_en', `byLang(${map}, ${wk})`);
        kv(L, 'week_sc', wl.some((x) => x.code === 'zh-CN') ? `${wl.find((x) => x.code === 'zh-CN').id}` : `byLang(${map}, ${wk})`);
        kv(L, 'week_tc', wl.some((x) => x.code === 'zh-TW') ? `${wl.find((x) => x.code === 'zh-TW').id}` : `byLang(${map}, ${wk})`);
      } else {
        kv(L, 'week_en', wk);
        kv(L, 'week_sc', wk);
        kv(L, 'week_tc', wk);
      }
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_WEEK, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_DATE': {
      const part = el.part || 'day';
      const follow = num(el.follow) ? 1 : 0;
      if (!follow) {
        kv(L, `${part}_startX`, p(el.x)); kv(L, `${part}_startY`, p(el.y));
      }
      kv(L, `${part}_zero`, num(el.zero) ? 1 : 0);
      if (!follow) {
        kv(L, `${part}_space`, p(el.space || 0));
        kv(L, `${part}_align`, `ui.align.${el.alignH || 'LEFT'}`);
      }
      kv(L, `${part}_follow`, follow);
      if (el.isCharacter) kv(L, `${part}_is_character`, 'true');
      const dk = arrays[arrName(el)], dl = (ctx.langArrays || {})[arrName(el)];
      if (dl && dl.length && el.isCharacter) {
        const map = `{ ${dl.map((x) => `'${x.code}': ${x.id}`).join(', ')} }`;
        ctx.usesLang = true;
        kv(L, `${part}_en_array`, `byLang(${map}, ${dk})`);
        kv(L, `${part}_sc_array`, dl.some((x) => x.code === 'zh-CN') ? dl.find((x) => x.code === 'zh-CN').id : `byLang(${map}, ${dk})`);
        kv(L, `${part}_tc_array`, dl.some((x) => x.code === 'zh-TW') ? dl.find((x) => x.code === 'zh-TW').id : `byLang(${map}, ${dk})`);
      } else {
        kv(L, `${part}_en_array`, dk);
        kv(L, `${part}_sc_array`, dk);
        kv(L, `${part}_tc_array`, dk);
      }
      if (el.unit) {
        kv(L, `${part}_unit_en`, asset(el, 'unit'));
        kv(L, `${part}_unit_sc`, asset(el, 'unit'));
        kv(L, `${part}_unit_tc`, asset(el, 'unit'));
      }
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_DATE, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'DATE_POINTER': {
      // hmUI.date.WEEK / DAY / MONTH — the date unit the pointer turns with
      kv(L, 'type', `(typeof hmUI !== 'undefined' && hmUI.date ? hmUI.date : ui.date).${el.dateType || 'WEEK'}`);
      kv(L, 'center_x', p(el.centerX)); kv(L, 'center_y', p(el.centerY));
      kv(L, 'src', asset(el, 'src'));
      kv(L, 'posX', p(el.posX)); kv(L, 'posY', p(el.posY));
      if (el.scale) {
        kv(L, 'scale_x', p(el.scaleX)); kv(L, 'scale_y', p(el.scaleY));
        kv(L, 'scale_en', asset(el, 'scale')); kv(L, 'scale_sc', asset(el, 'scale')); kv(L, 'scale_tc', asset(el, 'scale'));
      }
      if (el.cover) { kv(L, 'cover_path', asset(el, 'cover')); kv(L, 'cover_x', p(el.coverX)); kv(L, 'cover_y', p(el.coverY)); }
      kv(L, 'start_angle', num(el.startAngle || 0));
      kv(L, 'end_angle', num(el.endAngle == null ? 180 : el.endAngle));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.DATE_POINTER, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'TIME_POINTER': {
      const hands = [['hour', el.hour, el.hourPivotX, el.hourPivotY], ['minute', el.minute, el.minutePivotX, el.minutePivotY], ['second', el.second, el.secondPivotX, el.secondPivotY]];
      for (const [name, src, px_, py] of hands) {
        if (!src) continue;
        kv(L, `${name}_centerX`, p(el.centerX)); kv(L, `${name}_centerY`, p(el.centerY));
        kv(L, `${name}_posX`, p(px_)); kv(L, `${name}_posY`, p(py));
        kv(L, `${name}_path`, A(src));
      }
      if (el.cover) { kv(L, 'hour_cover_path', A(el.cover)); kv(L, 'hour_cover_x', p(el.centerX)); kv(L, 'hour_cover_y', p(el.centerY)); }
      // a hand of its own can carry its own cap too (minute_cover_* / second_cover_*)
      for (const name of ['minute', 'second']) {
        if (el[`${name}Cover`]) { kv(L, `${name}_cover_path`, A(el[`${name}Cover`])); kv(L, `${name}_cover_x`, p(el.centerX)); kv(L, `${name}_cover_y`, p(el.centerY)); }
      }
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.TIME_POINTER, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_POINTER': {
      kv(L, 'src', asset(el, 'src'));
      kv(L, 'center_x', p(el.centerX)); kv(L, 'center_y', p(el.centerY));
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      kv(L, 'angle', num(el.angle || 0));
      if (el.startAngle) kv(L, 'start_angle', num(el.startAngle));
      if (el.endAngle) kv(L, 'end_angle', num(el.endAngle));
      if (el.dataType) { kv(L, 'type', `ui.data_type.${el.dataType}`); kv(L, 'invalid_visible', 0); }
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_POINTER, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_LEVEL': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      if (el.w) kv(L, 'w', p(el.w));
      if (el.h) kv(L, 'h', p(el.h));
      kv(L, 'image_array', arrays[arrName(el)]);
      kv(L, 'image_length', `${arrays[arrName(el)]}.length`);
      if (el.dataType) kv(L, 'type', `ui.data_type.${el.dataType}`);
      else kv(L, 'level', num(el.level || 0));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_LEVEL, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_PROGRESS': {
      const arr = arrays[arrName(el)];
      const n = (el.images || []).length || 1;
      const spread = num(el.spread || 24);
      const pos = Array.isArray(el.positions) && el.positions.length === n ? el.positions : null;
      kv(L, 'x', `[${Array.from({ length: n }, (_, i) => p(pos ? pos[i][0] : num(el.x) + i * spread)).join(', ')}]`);
      kv(L, 'y', `[${Array.from({ length: n }, (_, i) => p(pos ? pos[i][1] : el.y)).join(', ')}]`);
      kv(L, 'image_array', arr);
      kv(L, 'image_length', `${arr}.length`);
      if (el.dataType) kv(L, 'type', `ui.data_type.${el.dataType}`);
      else kv(L, 'level', num(el.level || 1));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_PROGRESS, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'ARC_PROGRESS': {
      kv(L, 'center_x', p(el.centerX)); kv(L, 'center_y', p(el.centerY));
      kv(L, 'radius', p(el.radius));
      // ARC_PROGRESS on a Bip 6 measures angles from 12 o'clock, clockwise (checked with a test face: an arc set 0..90 filled the top-right quarter),
      // not from 3 o'clock as the docs and the editor do (-90 = the top there), so the export adds 90 and the watch matches the editor
      kv(L, 'start_angle', num(el.startAngle) + 90);
      kv(L, 'end_angle', num(el.endAngle) + 90);
      kv(L, 'line_width', p(el.lineWidth));
      kv(L, 'color', `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`);
      if (el.bg) kv(L, 'src_bg', A(el.bg));
      kv(L, 'level', num(el.level || 0));
      kv(L, 'show_level', showLevel(el.show));
      const needsVar = readerFor(el, ctx);
      out.push(`  ${needsVar ? `const ${needsVar.varName} = ` : ''}ui.createWidget(ui.widget.ARC_PROGRESS, {\n${L.join('\n')}\n  })`);
      if (needsVar) { out.push(needsVar.code); ctx.declared.add(needsVar.sensorVar); }
      break;
    }
    case 'ARC': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      kv(L, 'w', p(el.w)); kv(L, 'h', p(el.h));
      if (el.radius) kv(L, 'radius', p(el.radius));
      kv(L, 'start_angle', num(el.startAngle));
      kv(L, 'end_angle', num(el.endAngle));
      kv(L, 'line_width', p(el.lineWidth));
      kv(L, 'color', `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`);
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.ARC, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'CIRCLE': {
      kv(L, 'center_x', p(el.centerX)); kv(L, 'center_y', p(el.centerY));
      kv(L, 'radius', p(el.radius));
      kv(L, 'color', `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`);
      if (el.alpha != null && el.alpha < 255) kv(L, 'alpha', Math.max(0, num(el.alpha)));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.CIRCLE, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'LOOP': {
      // the still picture first: it is what shows on the always-on screen, before the movie runs, and if the movie cannot run
      if (el.src) {
        kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(el.w)); kv(L, 'h', p(el.h));
        kv(L, 'src', A(el.src));
        kv(L, 'show_level', showLevel(el.show));
        out.push(`  ui.createWidget(ui.widget.IMG, {\n${L.join('\n')}\n  })`);
      }
      if (el.show === 'aod' || !el.loop) break;
      const id = `living_${ctx.loopN = (ctx.loopN || 0) + 1}`;
      const o = [`file: 'loops/${watchLoopName(el.loop)}'`, `x: ${p(el.x)}`, `y: ${p(el.y)}`, `w: ${p(el.w)}`, `h: ${p(el.h)}`,
        `speed: ${Math.max(0.3, Math.min(1.25, +el.speed || 1))}`, `colour: ${Number.isInteger(+el.colour) ? +el.colour : -1}`, `extras: ${el.extras !== false}`,
        `alpha: ${el.alpha != null ? Math.max(0, Math.min(255, Math.round(+el.alpha))) : 255}`];
      out.push(`  const ${id} = playLoop({ ${o.join(', ')} })`);
      break;
    }
    case 'CANVAS': {
      // an empty see-through drawing surface: the user code draws on it through its code handle (W.<handle>.drawRect / drawPoly / clear …).
      // The layer's opacity is the canvas's setAlpha (a CANVAS has no alpha property); it is a normal-screen widget only.
      if (el.show === 'aod') break;
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(el.w)); kv(L, 'h', p(el.h));
      kv(L, 'show_level', showLevel('normal'));
      const cv = `canvas_${ctx.canvasN = (ctx.canvasN || 0) + 1}`;
      out.push(`  const ${cv} = ui.createWidget(ui.widget.CANVAS, {\n${L.join('\n')}\n  })`);
      if (el.alpha != null && el.alpha < 255) out.push(`  ${cv}.setAlpha(${Math.max(0, Math.round(+el.alpha))})`);
      break;
    }
    case 'FILL_RECT': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(el.w)); kv(L, 'h', p(el.h));
      if (el.radius) kv(L, 'radius', p(el.radius));
      if (el.angle) kv(L, 'angle', num(el.angle));
      kv(L, 'color', `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`);
      if (el.alpha != null && el.alpha < 255) kv(L, 'alpha', Math.max(0, num(el.alpha)));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.FILL_RECT, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'STROKE_RECT': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y)); kv(L, 'w', p(el.w)); kv(L, 'h', p(el.h));
      kv(L, 'radius', p(el.radius || 0));
      kv(L, 'line_width', p(el.lineWidth || 2));
      if (el.angle) kv(L, 'angle', num(el.angle));
      kv(L, 'color', `0x${hexToNum(el.color).toString(16).padStart(6, '0')}`);
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.STROKE_RECT, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_STATUS': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      if (el.w) kv(L, 'w', p(el.w));
      if (el.h) kv(L, 'h', p(el.h));
      kv(L, 'type', `ui.system_status.${el.status || 'DISCONNECT'}`);
      kv(L, 'src', asset(el, 'src'));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_STATUS, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_CLICK': {
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      kv(L, 'w', p(el.w)); kv(L, 'h', p(el.h));
      kv(L, 'src', asset(el, 'src'));
      kv(L, 'type', `ui.data_type.${el.dataType || 'OUTDOOR_RUNNING'}`);
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_CLICK, {\n${L.join('\n')}\n  })`);
      break;
    }
    case 'IMG_ANIM': {
      const frames = el.frames || [];
      if (!frames.length) break;
      const prefix = animPrefixFor(el);
      kv(L, 'x', p(el.x)); kv(L, 'y', p(el.y));
      // anim_path is the *folder*, the widget composes <anim_path>/<prefix>_<i>.<ext>
      // (https://docs.zepp.com/docs/watchface/api/hmUI/widget/IMG_ANIM/), which is
      // why writeZeusProject() puts the frames in images/anim/ under these names.
      kv(L, 'anim_path', `'images/anim'`);
      kv(L, 'anim_prefix', `'${prefix}'`);
      kv(L, 'anim_ext', `'png'`);
      kv(L, 'anim_fps', num(el.fps || 30));
      // Blink off on a blink frame list (a blank …_off frame): play the first frame only, so the picture just stays lit
      kv(L, 'anim_size', el.blink === false ? 1 : frames.length);
      kv(L, 'repeat_count', num(el.repeat != null ? el.repeat : 0));
      kv(L, 'step', num(el.step || 1));
      kv(L, 'anim_status', 'ui.anim_status.START');
      if (el.displayOnRestart) kv(L, 'display_on_restart', 'true');
      if (el.defaultFrame) kv(L, 'default_frame_index', num(el.defaultFrame));
      kv(L, 'show_level', showLevel(el.show));
      out.push(`  ui.createWidget(ui.widget.IMG_ANIM, {\n${L.join('\n')}\n  })`);
      break;
    }
    default:
      break;
  }
  return out;
}

// Hand-written updater for widgets that have no framework `type` binding
// (ARC_PROGRESS): read the matching @zos/sensor class and push the level.
// The line that makes a ring / bar follow its sensor. The classes do not share one event (docs.zepp.com, checked for every class with a reader): HeartRate
// has onCurrentChange and Pai has none. Calling a missing one threw while the face was being built: a black screen (Terminal ASCII on a Bip Max, Dec 2026).
// Without an event the reading is refreshed on wake-up and every 30 s with the others.
const SENSOR_EVENT = { HeartRate: 'onCurrentChange', Pai: null };
function onSensorChange(cls, sensorVar, fn) {
  const ev = cls in SENSOR_EVENT ? SENSOR_EVENT[cls] : 'onChange';
  return ev ? [`  ${sensorVar}.${ev}(${fn})`] : [];
}
function readerFor(el, ctx) {
  if (!el.dataType) return null;
  const dt = dataType(el.dataType);
  if (!dt || !dt.reader) return null;
  const { cls, get } = dt.reader;
  const suffix = `${ident(el.name)}_${el.id.slice(-4)}${el._emitState ? `_${el._emitState}` : ''}`;
  const varName = `w_${suffix}`;
  const updName = `upd_${suffix}`;
  const sensorVar = `s_${ident(el.dataType).toLowerCase()}`;
  ctx.sensors.add(cls);
  const targetCls = cls;
  const isTarget = /Target$/.test(el.dataType) || /getTarget/.test(get);
  const pct = /STEP|CAL|STAND|FAT_BURNING/.test(el.dataType) && !isTarget;
  const body = pct
    ? `    const value = ${sensorVar}.getCurrent()\n    const target = ${sensorVar}.getTarget() || 1\n    ${varName}.setProperty(ui.prop.LEVEL, Math.min(100, Math.round((value / target) * 100)))`
    : `    ${varName}.setProperty(ui.prop.LEVEL, Math.min(100, ${sensorVar}.${get}()))`;
  // One sensor instance per data type: a layer shown in both states (or two
  // layers on the same reading) shares it, since a second `const` with the same
  // name is a syntax error that takes the whole face down.
  // the instance is declared once at the top of the view (a layer inside a complication choice sits in its own block, so a `const` made there
  // is not visible to the same reading in another choice: "cannot read property 'onChange' of undefined" on a Bip 6)
  (ctx.sensorDecl || (ctx.sensorDecl = new Map())).set(sensorVar, targetCls);
  const lines = [`  // ${dt.label} progress (${targetCls}.${get})`];
  lines.push(
    `  const ${updName} = () => {`,
    body,
    '  }',
    ...onSensorChange(cls, sensorVar, updName),
    `  refreshers.push(${updName})`,
    `  ${updName}()`,
  );
  return { varName, code: lines.join('\n'), sensorVar };
}

function generateWatchface(project, device = deviceByKey(project.device)) {
  const ctx = { sensors: new Set(), declared: new Set(), arrays: {}, warnings: [], variants: [], usesTap: false, project };
  // colour themes: pictures with a recoloured copy per theme; the face rebuilds itself on a switch
  const th = project.themes;
  const themed = !!(th && Array.isArray(th.list) && th.list.length && Array.isArray(th.recolored) && th.recolored.length);
  ctx.themed = themed;
  ctx.api = parseFloat(device && device.api) || 0;
  const els = (project.elements || []).filter((e) => e.visible !== false && !e.previewOnly);
  const wantLangs = usedLangs(project, els);   // the languages the face has to tell apart (empty = single-language face)
  // ---- declare the image arrays the widgets reference ----
  const decls = [];
  const fills = [];                   // themed faces: the arrays are filled again after a switch
  const arrayByContent = new Map();   // identical sets share one const
  for (const el of els) {
    let names = null;
    if (el.kind === 'IMG_TIME' || el.kind === 'IMG_WEEK' || el.kind === 'IMG_DATE' || el.kind === 'TEXT_IMG' || el.kind === 'IMG_LEVEL' || el.kind === 'IMG_PROGRESS') {
      names = (el.images || []).map((n) => (typeof n === 'string' ? n : n.name)).filter(Boolean);
    }
    if (!names || !names.length) {
      if (['TEXT_IMG', 'IMG_LEVEL', 'IMG_PROGRESS'].includes(el.kind)) ctx.warnings.push(`${el.name}: no images assigned`);
      continue;
    }
    // the same weekday / month names in the project's other languages (picked at run time by the watch language)
    if (el.kind === 'IMG_WEEK' || el.kind === 'IMG_DATE') {
      for (const [code, list] of Object.entries(setsOf(el, project))) {
        const lid = arrLang(el, code), ln = list.map((n) => (typeof n === 'string' ? n : n.name)).filter(Boolean);
        (ctx.langArrays = ctx.langArrays || {})[arrName(el)] = (ctx.langArrays[arrName(el)] || []).concat({ code, id: lid });
        if (themed) { decls.push(`let ${lid} = []`); fills.push(`  ${lid} = [\n${ln.map((n) => `    ${A(n)}`).join(',\n')},\n  ]`); }
        else decls.push(`const ${lid} = [\n${ln.map((n) => `  ${A(n)}`).join(',\n')},\n]`);
      }
    }
    const key = names.join('\u0000');
    if (arrayByContent.has(key)) { ctx.arrays[arrName(el)] = arrayByContent.get(key); continue; }
    const id = arrName(el);
    arrayByContent.set(key, id);
    ctx.arrays[id] = id;
    if (themed) {
      decls.push(`let ${id} = []`);
      fills.push(`  ${id} = [\n${names.map((n) => `    ${A(n)}`).join(',\n')},\n  ]`);
    } else decls.push(`const ${id} = [\n${names.map((n) => `  ${A(n)}`).join(',\n')},\n]`);
  }
  // the import line is written before the layers, so every sensor a layer will construct has to be known now
  for (const el of els) {
    if (el.kind === 'BAR') { const dt = dataType(el.dataType); if (dt && dt.reader) ctx.sensors.add(dt.reader.cls); }
    else if (el.kind === 'SLEEP_CHART') ctx.sensors.add('Sleep');
    else if (el.kind === 'PAI_CHART') ctx.sensors.add('Pai');
  }
  for (const el of els) {
    if (el.kind !== 'ARC_PROGRESS') continue;
    const r = readerFor(el, ctx);
    if (!r && el.dataType) ctx.warnings.push(`${el.name}: ${el.dataType} has no automatic reader — level stays static on the watch`);
  }

  const out = [];
  out.push('// ---------------------------------------------------------------------------');
  out.push(`// ${project.name || 'watchface'} — generated by Dialcraft`);
  out.push(`// target: ${device.name} (${device.target}, ${device.w}×${device.h}, ${device.shape})`);
  out.push('//');
  out.push('// Built against the Zepp OS watchface API:');
  out.push('//   widgets  https://docs.zepp.com/docs/watchface/api/hmUI/widget/');
  out.push('//   layout   px() scales from app.json designWidth = ' + device.designWidth);
  out.push('//   states   show_level = normal / AOD / edit');
  out.push('// Design-spec reminders: preview time 10:09:36, 2px safe edge, AOD keeps');
  out.push('// the pixel budget under 10% with a black background and no second hand.');
  out.push('// ---------------------------------------------------------------------------');
  if (els.some((e) => e.showWhen && !missingPicture(e)) || els.some((e) => hoursOf(e) && e.show !== 'aod')) ctx.sensors.add('Time');
  const hasVariants = els.some((e) => variantsOf(e) && e.show !== 'aod');
  const hasSunWhen = els.some((e) => (e.showWhen === 'sunrise' || e.showWhen === 'sunset') && !missingPicture(e));
  out.push("import ui from '@zos/ui'");
  // the watch language: getLanguage() of @zos/settings (API 2.0+, checked on a Bip 6). hmSetting is not a global on newer watches.
  if (wantLangs.length && ctx.api >= 2) out.push("import * as zosSettings from '@zos/settings'");
  if ((themed || hasVariants) && ctx.api >= 3) out.push("import * as zosFs from '@zos/fs'");

  if (ctx.sensors.size) {
    out.push(`import { ${[...ctx.sensors].sort().join(', ')} } from '@zos/sensor'`);
  }
  if (els.some((e) => e.kind === 'LOOP' && e.loop && e.show !== 'aod')) out.push("import { playLoop } from './loop-player'");
  if (hasSunWhen) out.push("import * as zosSensors from '@zos/sensor'   // Weather is read from here: a watch without it gives undefined, it never stops the face loading");
  // the import line comes before the widgets, so the system apps the tap zones use are collected here
  for (const e of els) {
    if (e.kind === 'TAP' && e.show !== 'aod' && ctx.api >= 3) {
      if (e.action === 'sysapp' && /^SYSTEM_APP_\w+$/.test(e.sysApp || '')) (ctx.routerApps = ctx.routerApps || new Set()).add(e.sysApp);
      if (e.longAction === 'sysapp' && /^SYSTEM_APP_\w+$/.test(e.longSysApp || '')) (ctx.routerApps = ctx.routerApps || new Set()).add(e.longSysApp);
    }
  }
  const routerImport = ctx.routerApps && ctx.routerApps.size ? `import { launchApp, ${[...ctx.routerApps].sort().join(', ')} } from '@zos/router'` : '';
  // code of your own (a game, a custom sensor): project.userImports sits with the imports, project.userCode runs at the end of initView
  if (typeof project.userImports === 'string' && project.userImports.trim()) {
    const own = withoutDoubleImports(project.userImports.trim(), [...out, routerImport].join('\n'));
    if (own) out.push(own);
  }
  if (routerImport) out.push(routerImport);
  out.push('');
  if (themed) {
    out.push(`// colour themes: ${th.list.map((t) => t.name).join(', ')} (pictures with a recoloured copy are listed in THEMED)`);
    out.push(`const THEME_NAMES = ${JSON.stringify(['Original', ...th.list.map((t) => t.name)])}`);
    out.push(`const THEMED = ${JSON.stringify(Object.fromEntries(th.recolored.map((n) => [n, 1])))}`);
    out.push('let themeIdx = 0');
    out.push("const A = (p) => `images/${themeIdx && THEMED[p] ? p.replace(/\\.png$/i, '__t' + themeIdx + '.png') : p}`");
  } else out.push('const A = (p) => `images/${p}`');
  out.push('');
  // the watch language: weekday / month pictures and fixed texts in more than one language are picked once, when the face is built
  if (wantLangs.length) {
    out.push('// ---- the watch language: the face picks the weekday / month pictures and texts of the language the watch is set to ----');
    out.push(`const LANG_IDS = { ${wantLangs.map((c) => `${langId(c)}: '${c}'`).join(', ')} }`);
    out.push(`const DEFAULT_LANG = '${defaultLangCode(project)}'`);
    out.push("const detectLang = () => {");
    out.push("  let id");
    out.push("  try { if (typeof zosSettings !== 'undefined' && zosSettings.getLanguage) id = zosSettings.getLanguage() } catch (e) {}");
    out.push("  try { if (id === undefined && typeof hmSetting !== 'undefined' && hmSetting.getLanguage) id = hmSetting.getLanguage() } catch (e) {}");
    out.push("  return LANG_IDS[id] || DEFAULT_LANG");
    out.push("}");
    out.push('const LANG = detectLang()');
    out.push('const byLang = (m, d) => (m && m[LANG]) || d');
    out.push('');
  }
  if (decls.length) {
    out.push('// ---- image arrays (frame order matters: digits 0-9, week 1-7) ----');
    out.push(decls.join('\n\n'));
    out.push('');
    if (themed) { out.push('const initArrays = () => {'); out.push(fills.join('\n')); out.push('}'); out.push(''); }
  }
  if (themed || hasVariants) {
    // hmFS is no global on newer watches, so a saved choice was lost and every start (the always-on screen too) began on the default.
    // @zos/fs works there (checked on a Bip 6, API 4): the choice is a small file. hmFS stays as the fallback. Every call is guarded.
    out.push('// ---- saved choices (theme / variant): survive a restart and reach the always-on screen ----');
    out.push('const dcGet = (k) => {');
    if (ctx.api >= 3) out.push("  try { const v = Number(zosFs.readFileSync({ path: 'dc_' + k + '.txt', options: { encoding: 'utf8' } })); if (v) return v } catch (e) {}");
    out.push("  try { if (typeof hmFS !== 'undefined') return Number(hmFS.SysProGetInt(k)) || 0 } catch (e) {}");
    out.push('  return 0');
    out.push('}');
    out.push('const dcSet = (k, v) => {');
    if (ctx.api >= 3) out.push("  try { zosFs.writeFileSync({ path: 'dc_' + k + '.txt', data: String(v), options: { encoding: 'utf8' } }) } catch (e) {}");
    out.push("  try { if (typeof hmFS !== 'undefined') hmFS.SysProSetInt(k, v) } catch (e) {}");
    out.push('}');
    out.push('');
  }
  out.push('WatchFace({');
  out.push('  initView() {');
  // project.userCodeBefore runs FIRST, before any layer is made, so what it creates (e.g. CANVAS widgets) sits UNDER the layers
  // (widgets stack in creation order). Same scope as project.userCode, which can use what it made.
  const hasBefore = typeof project.userCodeBefore === 'string' && project.userCodeBefore.trim();
  const hasUser = typeof project.userCode === 'string' && project.userCode.trim();
  if (hasBefore || hasUser) {
    out.push('    // px() only takes a literal number (the build replaces it, there is no px at run time); pxv() scales a computed one');
    out.push('    const pxv = (n) => Math.round(n * px(1000) / 1000)');
    if (usesLayout(`${project.userCodeBefore || ''}\n${project.userCode || ''}`)) {
      out.push('    // LAYOUT.<handle>: position and size of the layers with a code handle, LAYOUT.screen: the screen (design px, use with pxv)');
      out.push(`    const LAYOUT = ${JSON.stringify(codeLayout(project, device))}`);
    }
  }
  if (hasBefore) {
    out.push('    // ---- user code, before the layers (project.userCodeBefore): what it creates sits under every layer ----');
    out.push(project.userCodeBefore.trim().split('\n').map((l) => (l ? '    ' + l : l)).join('\n'));
    out.push('');
  }
  const whenVars = [];
  const sunVars = [];
  if (!els.length) {
    out.push('    // no visible elements yet');
  }
  if (hasVariants) {
    // Guarded on purpose: a missing API must never stop the face from drawing.
    out.push('    // the picked variant survives a restart (when the watch offers storage)');
    out.push('    let variantIdx = 0');
    out.push("    variantIdx = dcGet('dialcraft_variant')");
    out.push('');
  }
  if (themed) {
    out.push('    // the picked colour theme survives a restart (when the watch offers storage)');
    out.push("    themeIdx = dcGet('dialcraft_theme') % THEME_NAMES.length");
    out.push('');
  }
  if (els.some((e) => validHandle(e.handle) && !missingPicture(e))) {
    out.push('    // layers with a code handle: W.<handle> is the widget, F.<handle> the picture list of a variants layer');
    out.push('    const W = {}');
    out.push('    const F = {}');
  }
  const bodyStart = out.length;
  const slotEls = els.filter((e) => e.kind === 'EDIT_SLOT');
  const slotOf = (e) => (e.editSlot != null && e.editSlot !== '' ? slotEls.find((sl) => String(sl.editId) === String(e.editSlot)) : null);
  // one layer (or two, when it shows in both states) as widget code, indented by `pad` extra spaces
  const emitLayer = (el, pad) => {
    if (missingPicture(el)) {
      ctx.warnings.push(`${el.name}: no picture — left out of the export`);
      return;
    }
    if (el.kind === 'EDIT_SLOT') { emitSlot(el, pad); return; }
    // A layer shown in both states becomes two widgets — one ONLY_NORMAL, one
    // ONLY_AOD — because the watch's AOD path only picks up widgets that carry
    // the AOD bit on its own (the combined bitmask is not honoured). This is the
    // structure every shipping watchface uses.
    const both = (el.show || 'both') === 'both';
    const states = both ? ['normal', 'aod'] : [el.show || 'normal'];
    for (const state of states) {
      out.push(`${pad}    // ${el.name} (${el.kind})${both ? ` — ${state === 'aod' ? 'AOD (screen-off)' : 'normal state'}` : ''}`);
      const chunk = [];
      emitElement({ ...el, show: state, _emitState: both ? state : null }, ctx, chunk);
      // a layer tied to AM / PM keeps a handle so the hour can show or hide it
      if ((el.showWhen === 'sunrise' || el.showWhen === 'sunset') && chunk.length && /ui\.createWidget\(/.test(chunk[chunk.length - 1])) {
        const v = `sun_${sunVars.length}`;
        chunk[chunk.length - 1] = chunk[chunk.length - 1].replace(/(^|\n)(\s*)ui\.createWidget\(/, `$1$2${v} = ui.createWidget(`);
        sunVars.push({ v, set: el.showWhen === 'sunset' });
      } else if (el.showWhen && chunk.length && /ui\.createWidget\(/.test(chunk[chunk.length - 1])) {
        const v = `when_${whenVars.length}`;
        chunk[chunk.length - 1] = chunk[chunk.length - 1].replace(/(^|\n)(\s*)ui\.createWidget\(/, `$1$2${v} = ui.createWidget(`);
        whenVars.push({ v, pm: el.showWhen === 'pm' });
      }
      // a layer with a code handle is reachable from user code as W.<handle> (and F.<handle> for its picture list)
      if (el.kind === 'LOOP') {   // W.<handle>.roll() starts it anew by chance
        const lv = state === states[0] && validHandle(el.handle) && /const (living_\d+) = /.exec(chunk.join('\n'));
        if (lv) chunk.push(`  W.${el.handle} = ${lv[1]}`);
      } else if (state === states[0] && validHandle(el.handle) && chunk.length) {
        const last = chunk[chunk.length - 1], named = [...chunk.join('\n').matchAll(/const (\w+) = ui\.createWidget\(/g)].pop();
        const list = /const (variants_\d+) = /.exec(chunk.join('\n'));
        if (named) chunk.push(`  W.${el.handle} = ${named[1]}`);
        else if (/(^|\n)\s*ui\.createWidget\(/.test(last)) chunk[chunk.length - 1] = last.replace(/(^|\n)(\s*)ui\.createWidget\(/, `$1$2W.${el.handle} = ui.createWidget(`);
        else if (/(^|\n)\s*((?:sun|when)_\d+) = ui\.createWidget\(/.test(last)) chunk.push(`  W.${el.handle} = ${/(?:^|\n)\s*((?:sun|when)_\d+) = ui\.createWidget\(/.exec(last)[1]}`);   // a layer the sun / hour logic already holds in a variable
        else ctx.warnings.push(`${el.name}: code handle "${el.handle}" skipped — this layer's widget cannot be named`);
        if (list) chunk.push(`  F.${el.handle} = ${list[1]}`);
      }
      // the emitters are written at a 2-space base indent; shift them inside initView
      for (const line of chunk.join('\n').split('\n')) out.push(line ? pad + '  ' + line : line);
      out.push('');
    }
  };
  // A complication slot: the group widget, then a switch on what the wearer picked that creates
  // the layers of that choice. try/catch: the edit APIs must never stop the rest of the face.
  const emitSlot = (slot, pad) => {
    if (slot.show === 'aod') return;
    const k = ctx.slots = (ctx.slots || 0) + 1;
    const opts = (slot.optionalTypes || []).filter((o) => o && o.type);
    const ty = (t) => `H.edit_type.${t}`;
    out.push(`${pad}    // ${slot.name || 'Complication'} (the wearer picks what it shows)`);
    out.push(`${pad}    try {`);
    out.push(`${pad}      // the edit API lives on the legacy global in every shipping face; fall back to the import`);
    out.push(`${pad}      const H = (typeof hmUI !== 'undefined' && hmUI.edit_type) ? hmUI : ui`);
    out.push(`${pad}      const slot_${k} = H.createWidget(H.widget.WATCHFACE_EDIT_GROUP, {`);
    const Ls = [];
    kv(Ls, 'edit_id', num(slot.editId) || k);
    kv(Ls, 'x', p(slot.x)); kv(Ls, 'y', p(slot.y)); kv(Ls, 'w', p(slot.w)); kv(Ls, 'h', p(slot.h));
    kv(Ls, 'select_image', slot.selectImage ? A(slot.selectImage) : "''");
    kv(Ls, 'un_select_image', slot.unSelectImage ? A(slot.unSelectImage) : "''");
    kv(Ls, 'default_type', ty(slot.defaultType || (opts[0] && opts[0].type) || 'STEP'));
    kv(Ls, 'optional_types', `[${opts.map((o) => `{ type: ${ty(o.type)}${o.preview ? `, preview: ${A(o.preview)}` : ''} }`).join(', ')}]`);
    kv(Ls, 'count', opts.length);
    kv(Ls, 'select_list', '{ title_font_size: px(34), title_align_h: H.align.CENTER_H, list_item_vspace: px(8), list_tips_text_font_size: px(' + (num(slot.tipsFontSize) || 32) + '), list_tips_text_align_h: H.align.' + (['LEFT', 'CENTER_H', 'RIGHT'].includes(slot.tipsAlign) ? slot.tipsAlign : 'LEFT') + ' }');
    if (slot.tipsBg) {
      kv(Ls, 'tips_BG', A(slot.tipsBg)); kv(Ls, 'tips_x', p(slot.tipsX)); kv(Ls, 'tips_y', p(slot.tipsY));
      kv(Ls, 'tips_width', p(slot.tipsWidth || slot.w)); kv(Ls, 'tips_margin', p(slot.tipsMargin || 10));
    }
    // no show_level: the group has to exist in the customise state too, or nothing can be picked
    for (const l of Ls) out.push(`${pad}    ${l}`);
    out.push(`${pad}      })`);
    out.push(`${pad}      switch (slot_${k}.getProperty(H.prop.CURRENT_TYPE)) {`);
    for (const o of opts) {
      out.push(`${pad}        case ${ty(o.type)}: {`);
      for (const ch of els.filter((e) => e.editSlot != null && String(e.editSlot) === String(slot.editId) && e.editType === o.type)) emitLayer(ch, pad + '        ');
      out.push(`${pad}          break`);
      out.push(`${pad}        }`);
    }
    out.push(`${pad}      }`);
    // never stops the face, but says why the slot is missing (a toast on the watch)
    out.push(`${pad}    } catch (e) {`);
    out.push(`${pad}      try { ui.createWidget(ui.widget.TEXT, { x: 0, y: px(150), w: px(${device.w}), h: px(150), text: 'Edit slot: ' + (e && e.message ? e.message : e), text_size: px(22), color: 0xff5555, align_h: ui.align.CENTER_H, text_style: ui.text_style.WRAP }) } catch (e2) {}`);
    out.push(`${pad}    }`);
    out.push('');
  };
  for (const el of els) {
    if (slotOf(el)) continue;      // emitted inside its slot's switch
    emitLayer(el, '');
  }
  if (ctx.variants.length) {
    const names = (ctx.variants.find((v) => v.names.length) || { names: [] }).names;
    out.push('    // a Tap zone set to "Cycle variants" calls this');
    if (names.length) out.push(`    const variantNames = ${JSON.stringify(names)}`);
    out.push('    const cycleVariants = () => {');
    const total = ctx.variants.map((v) => `${v.list}.length`).join(', ');
    out.push(`      variantIdx = (variantIdx + 1) % Math.max(${total})`);
    out.push("      dcSet('dialcraft_variant', variantIdx)");
    if (names.length) out.push("      try { if (variantNames[variantIdx] && typeof hmUI !== 'undefined') hmUI.showToast({ text: variantNames[variantIdx] }) } catch (e) {}");
    for (const v of ctx.variants) if (!v.tod) out.push(`      ${v.widget}.setProperty(ui.prop.SRC, ${v.list}[variantIdx % ${v.list}.length])`);
    out.push('    }');
    const todV = ctx.variants.filter((v) => v.tod);
    if (todV.length) {
      out.push('    // time-of-day variants follow the clock');
      out.push('    const updateTod = () => {');
      for (const v of todV) out.push(`      ${v.widget}.setProperty(ui.prop.SRC, ${v.list}[${v.tod}()])`);
      out.push('    }');
      out.push('    const todClock = new Time()');
      out.push('    todClock.onPerMinute(updateTod)');
      out.push('    ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: updateTod })');
    }
  } else if (ctx.usesTap && els.some((e) => e.kind === 'TAP' && e.action === 'variant')) {
    out.push('    const cycleVariants = () => {}');
  }
  // the handles are declared up front: a layer can be built inside a branch (a complication choice), and the updates below sit outside it
  if (ctx.sensorDecl && ctx.sensorDecl.size) {
    out.splice(bodyStart, 0, ...[...ctx.sensorDecl].map(([v, cls]) => `    const ${v} = new ${cls}()`), '    const refreshers = []   // the ring / bar updaters');
    // the sensors' onChange does not fire reliably on the watch (a ring stayed where it was until the face was rebuilt): refresh the rings
    // when the screen wakes and every 30 s as well
    out.push('    // refresh the rings / bars: on wake-up and every 30 s (onChange alone left them stale)');
    out.push('    const refreshAll = () => { for (const f of refreshers) { try { f() } catch (e) {} } }');
    out.push('    ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: refreshAll })');
    out.push('    setInterval(refreshAll, 30000)');
  }
  if (whenVars.length || sunVars.length) out.splice(bodyStart, 0, `    let ${[...whenVars, ...sunVars].map((w) => w.v).join(', ')}   // layers shown by the hour or the sun; unset when their choice is not on screen`);
  if (whenVars.length) {
    out.push('    // lit AM / PM layers follow the hour');
    out.push('    const clockNow = new Time()');
    out.push('    const updateWhen = () => {');
    out.push('      const pm = clockNow.getHours() >= 12');
    for (const w of whenVars) out.push(`      if (${w.v}) ${w.v}.setProperty(ui.prop.VISIBLE, ${w.pm ? 'pm' : '!pm'})`);
    out.push('    }');
    out.push('    updateWhen()');
    out.push('    clockNow.onPerMinute(updateWhen)');
    out.push('    ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: updateWhen })');
  }
  if (sunVars.length) {
    out.push('    // Sunrise / sunset swap. The watch has no "next sunrise" reading: SUN_CURRENT stays on today\'s sunset once it has passed.');
    out.push('    // So the plain SUN_RISE and SUN_SET readings sit in the same place and this shows the one that comes next:');
    out.push('    // the sunset from sunrise until sunset, the sunrise otherwise (after sunset it is today\'s sunrise time, within a minute or two of tomorrow\'s).');
    out.push('    const sunClock = new Time()');
    out.push('    const sunTimes = () => {   // today\'s [sunrise, sunset] in minutes since midnight, from the weather data; null when the watch has none');
    out.push('      try {');
    out.push('        const WeatherCls = zosSensors && zosSensors.Weather');
    out.push('        const wx = WeatherCls ? new WeatherCls() : null');
    out.push('        const f = wx ? (wx.getForecastWeather ? wx.getForecastWeather() : wx.getForecast()) : null');
    out.push('        const t = f && f.tideData && f.tideData.data && f.tideData.data[0]');
    out.push('        if (t && t.sunrise && t.sunset) return [t.sunrise.hour * 60 + t.sunrise.minute, t.sunset.hour * 60 + t.sunset.minute]');
    out.push('      } catch (e) {}');
    out.push('      return null');
    out.push('    }');
    out.push('    const updateSun = () => {');
    out.push('      const m = sunClock.getHours() * 60 + sunClock.getMinutes()');
    out.push('      const t = sunTimes() || [360, 1080]   // without weather data: 06:00 to 18:00 counts as day');
    out.push('      const nextIsSunset = m >= t[0] && m < t[1]');
    for (const w of sunVars) out.push(`      if (${w.v}) ${w.v}.setProperty(ui.prop.VISIBLE, ${w.set ? 'nextIsSunset' : '!nextIsSunset'})`);
    out.push('    }');
    out.push('    updateSun()');
    out.push('    sunClock.onPerMinute(updateSun)');
    out.push('    ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: updateSun })');
  }
  if (themed) {
    // Everything above becomes buildFace(): a theme switch deletes the widgets it made and builds again
    const body = out.splice(bodyStart).join('\n')
      .replace(/ui\.createWidget\(/g, 'mk(')
      .replace(/\bH\.createWidget\(/g, 'mkH(H, ')
      .replace(/\.(onChange|onCurrentChange|onPerMinute|onPerSecond)\(([\w$]+)\)/g, '.$1(guard($2, g))');
    const ind = (t) => t.split('\n').map((l) => (l ? '  ' + l : l)).join('\n');
    out.push('    let gen = 0');
    out.push('    const made = []');
    out.push('    const mk = (t, o) => { const w = ui.createWidget(t, o); made.push(w); return w }');
    out.push('    const mkH = (h, t, o) => { const w = h.createWidget(t, o); made.push(w); return w }');
    out.push('    // a timer or sensor callback of an old build must not touch its deleted widgets');
    out.push('    const guard = (f, g) => (...a) => { if (g === gen) return f(...a) }');
    out.push('    const buildFace = () => {');
    out.push('      const g = ++gen');
    if (decls.length) out.push('      initArrays()');
    out.push(ind(body));
    out.push('    }');
    out.push('    const rebuild = () => {');
    out.push('      for (const w of made) { try { if (ui.deleteWidget) ui.deleteWidget(w); else if (typeof hmUI !== \'undefined\') hmUI.deleteWidget(w) } catch (e) {} }');
    out.push('      made.length = 0');
    out.push('      buildFace()');
    out.push('    }');
    out.push('    // a Tap zone calls this; the rebuild runs after the tap handler returns (it deletes the tap zone itself)');
    out.push('    const cycleTheme = () => {');
    out.push('      themeIdx = (themeIdx + 1) % THEME_NAMES.length');
    out.push("      dcSet('dialcraft_theme', themeIdx)");
    out.push("      try { if (typeof hmUI !== 'undefined' && hmUI.showToast) hmUI.showToast({ text: THEME_NAMES[themeIdx] }) } catch (e) {}");
    out.push("      if (typeof setTimeout === 'function') setTimeout(rebuild, 0); else rebuild()");
    out.push('    }');
    out.push('    buildFace()');
  }
  if (typeof project.userCode === 'string' && project.userCode.trim()) {
    out.push('');
    out.push('    // ---- user code (project.userCode) ----');
    out.push(project.userCode.trim().split('\n').map((l) => (l ? '    ' + l : l)).join('\n'));
  }
  // Rounded-rectangle screens: the face switcher shows the live face, drawn square, for a moment. Four black corner pieces on top (the screen's own
  // rounding, so nothing is lost on the watch itself) make that card rounded too. Round screens are covered by the system's own circle.
  if (device && device.shape !== 'r' && device.radius > 0 && project.roundCorners !== false) {
    const r = Math.round(device.radius), W = device.w, H = device.h;
    out.push('');
    out.push('    // ---- screen corners (the face switcher draws the live face square) ----');
    for (const [n, x, y] of [['tl', 0, 0], ['tr', W - r, 0], ['bl', 0, H - r], ['br', W - r, H - r]]) {
      out.push(`    ui.createWidget(ui.widget.IMG, { x: ${p(x)}, y: ${p(y)}, w: ${p(r)}, h: ${p(r)}, src: A('corner_${n}.png'), show_level: ui.show_level.ONLY_NORMAL | ui.show_level.ONLY_AOD })`);
    }
  }
  out.push('  },');
  out.push('');
  out.push('  build() {');
  out.push('    this.initView()');
  out.push('  },');
  out.push('})');
  out.push('');
  return { code: out.join('\n'), warnings: [...new Set(ctx.warnings)] };
}

function generateAppJson(project, device, opts = {}) {
  const appId = Number(opts.appId) || 20000 + Math.floor(Math.random() * 9000);
  // `lockscreen` tells the system the face brings its own AOD (lock screen)
  // design: without it (the default is 0 = none) the watch shows its own AOD
  // face and the widgets' show_level never gets a chance.
  const hasAod = (project.elements || []).some((e) => e.visible !== false && (e.show === 'aod' || e.show === 'both'));
  // a face with complication slots has to say it can be edited on the watch
  const hasEdit = (project.elements || []).some((e) => e.visible !== false && e.kind === 'EDIT_SLOT');
  const doc = {
    configVersion: 'v3',
    app: {
      appId,
      appName: project.name || 'Watchface',
      appType: 'watchface',
      version: { code: 1, name: '1.0.0' },
      icon: 'images/preview.png',
      // the Watchface Maker lists the preview as the face's cover too; store faces use it in the face switcher
      cover: ['images/preview.png'],
      vender: opts.vender || 'dialcraft',
      description: (project.description || `${project.name || 'watchface'} watchface`).slice(0, 120),
    },
    // reading the PAI sensor needs its permission (the PAI chart failed with "permission denied" without it); custom code that uses the
    // motion sensors needs theirs (Accelerometer / Gyroscope from @zos/sensor, checked on a Bip 6 with these permissions, Nov 2026)
    permissions: (() => {
      const p = [], code = `${project.userImports || ''}\n${project.userCodeBefore || ''}\n${project.userCode || ''}`;
      if ((project.elements || []).some((e) => e.visible !== false && (e.kind === 'PAI_CHART' || /^PAI_/.test(e.dataType || '')))) p.push('data:user.hd.pai');
      // the sensor readers behind ARC_PROGRESS / BAR rings (Step, Calorie, Stand, FatBurning, HeartRate) throw "permission denied" on the watch without
      // their codes (documented on docs.zepp.com, checked for each class page); a layer in a complication choice counts too
      for (const e of project.elements || []) {
        if (e.visible === false || (e.kind !== 'ARC_PROGRESS' && e.kind !== 'BAR')) continue;
        const dt = dataType(e.dataType), perm = dt && dt.reader && SENSOR_PERM[dt.reader.cls];
        if (perm && !p.includes(perm)) p.push(perm);
      }
      if (/\bAccelerometer\b/.test(code)) p.push('device:os.accelerometer');
      if (/\bGyroscope\b/.test(code)) p.push('device:os.gyroscope');
      // the sensors the face's own code reads (Terminal ASCII showed 0 steps on a Bip Max without these)
      for (const cls of codeSensors(project)) if (SENSOR_PERM[cls] && !p.includes(SENSOR_PERM[cls])) p.push(SENSOR_PERM[cls]);
      return p;
    })(),
    runtime: { apiVersion: apiVersionFor(device.api), type: 0 },
    targets: {
      [device.target]: {
        module: { watchface: { path: `watchface/${device.target}/index`, main: 1, editable: hasEdit ? 1 : 0, lockscreen: hasAod ? 1 : 0 } },
        platforms: platformsFor(device),
        designWidth: device.designWidth,
      },
    },
    i18n: i18nFor(project),
    defaultLanguage: hasLanguages(project) ? defaultLangCode(project) : 'en-US',
    debug: false,
  };
  return JSON.stringify(doc, null, 2) + '\n';
}

function generateAppJs() {
  return [
    "import { log } from '@zos/utils'",
    '',
    "const logger = log.getLogger('app')",
    '',
    'App({',
    '  globalData: {},',
    '  onCreate() {',
    "    logger.log('app on create invoke')",
    '  },',
    '  onDestroy() {',
    "    logger.log('app on destroy invoke')",
    '  },',
    '})',
    '',
  ].join('\n');
}

function generateProjectReadme(project, device) {
  const usedFonts = [...new Set((project.elements || [])
    .map((e) => e && e.fontFile)
    .filter(Boolean)
    .map((f) => path.basename(String(f))))];
  const lines = [
    `# ${project.name || 'Watchface'}`,
    '',
    `Zeus CLI watchface project exported by **Dialcraft**.`,
    '',
    `- Target: ${device.name} (\`${device.target}\`, ${device.w}×${device.h})`,
    `- designWidth: ${device.designWidth}`,
    `- Assets: \`assets/${device.assetDir}/images/\``,
    `- Code: \`watchface/${device.target}/index.js\``,
  ];
  if (usedFonts.length) {
    lines.push(`- Fonts: \`assets/${device.assetDir}/fonts/${usedFonts.join('`, `')}\` — referenced by Text widgets as \`font: 'fonts/<file>'\``);
  }
  lines.push(
    '',
    '## Build / preview',
    '',
    '```bash',
    'npm i @zeppos/zeus-cli -g',
    'zeus dev        # live preview in the Zepp OS simulator',
    'zeus preview    # QR code for the Zepp app (developer mode)',
    'zeus build      # installable package in dist/',
    '```',
    '',
    'Add more devices by copying the `targets` block in `app.json` (the key must',
    'match the `assets/<key>.<st>` folder) — see the device list in the docs:',
    'https://docs.zepp.com/docs/reference/related-resources/device-list/',
    '',
  );
  return lines.join('\n');
}

module.exports = { generateWatchface, generateAppJson, generateAppJs, generateProjectReadme, hexToNum, animPrefixFor };
