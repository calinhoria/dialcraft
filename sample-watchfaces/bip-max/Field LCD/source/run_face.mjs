// Runs an exported index.js in Node with stand-in Zepp APIs. Sensors have ONLY their documented methods; reading any other member, widget, property or data type throws.
//   node run_face.mjs out/field-lcd/watchface/bip-max/index.js
import fs from 'fs'; import vm from 'vm'; import path from 'path'
const file = path.resolve(process.argv[2]), root = path.resolve(path.dirname(file), '../..')
const strict = (name, o) => new Proxy(o, { get: (t, k) => { if (typeof k === 'symbol' || k in t) return t[k]; throw new Error(`${name}.${String(k)} is not documented`) } })
const names = (label, list) => strict(label, Object.fromEntries(list.split(' ').map((k, i) => [k, i + 1])))
const API = { Time: 'getTime getFullYear getMonth getDate getHours getMinutes getSeconds getDay getFormatHour onPerMinute onPerHourEnd onPerDay onSunrise onSunset onPhoneTimeSetting', Step: 'getCurrent getTarget onChange offChange', Battery: 'getCurrent onChange offChange',
  HeartRate: 'getCurrent getLast getToday getResting onCurrentChange offCurrentChange onLastChange offLastChange onRestingChange' }
const sensor = strict('@zos/sensor', Object.fromEntries(Object.entries(API).map(([c, m]) => [c, class { constructor () { return strict(c, Object.fromEntries(m.split(' ').map((k) => [k, () => (k.startsWith('on') ? undefined : 50)]))) } }])))
const store = {}, files = {}, timers = [], problems = []; let made = [], deleted = 0
const pictures = (v) => typeof v === 'string' ? (/\.png$/.test(v) ? [v.replace(/^images\//, 'images/')] : []) : Array.isArray(v) ? v.flatMap(pictures) : v && typeof v === 'object' ? Object.values(v).flatMap(pictures) : []
const pic = (p) => { for (const d of [root + '/assets', ...fs.readdirSync(root + '/assets').map((x) => root + '/assets/' + x)]) if (fs.existsSync(d + '/' + p)) return; problems.push('missing picture ' + p) }
const ui = strict('ui', { widget: names('ui.widget', 'IMG IMG_TIME IMG_DATE IMG_WEEK IMG_LEVEL TEXT_IMG FILL_RECT BUTTON WIDGET_DELEGATE TEXT GROUP'), prop: names('ui.prop', 'MORE VISIBLE X Y W H SRC'), event: names('ui.event', 'CLICK_UP CLICK_DOWN MOVE MOVE_IN MOVE_OUT SELECT'),
  align: names('ui.align', 'LEFT RIGHT CENTER_H TOP BOTTOM CENTER_V'), data_type: names('ui.data_type', 'BATTERY STEP HEART'), show_level: strict('ui.show_level', { ONLY_NORMAL: 1, ONLY_AOD: 2, ONAL_AOD: 2, ALL: 3, ONLY_EDIT: 4 }),
  deleteWidget: () => { deleted++ }, createWidget: (kind, o = {}) => {
    for (const [k, v] of Object.entries(o)) if (typeof v === 'number' && Number.isNaN(v)) problems.push('NaN in ' + k)
    pictures(o).forEach(pic); const w = { kind, o, heard: {}, setProperty (k, v) { if (k === undefined) problems.push('setProperty without a property'); pictures(v).forEach(pic); if (v && v.src) w.o = { ...w.o, src: v.src } }, getProperty: () => ({}), addEventListener: (e, f) => { w.heard[e] = f }, removeEventListener () {} }; made.push(w); return w } })
const storage = { localStorage: { getItem: (k, d) => (k in store ? store[k] : d), setItem: (k, v) => { store[k] = v }, removeItem: (k) => { delete store[k] } } }
storage.LocalStorage = class { constructor () { return storage.localStorage } }
const mods = { '@zos/ui': { default: ui, ...ui }, '@zos/sensor': sensor, '@zos/utils': { px: (n) => n, log: { getLogger: () => console } }, '@zos/storage': storage, '@zos/fs': strict('@zos/fs', { readFileSync: ({ path: f }) => files[f], writeFileSync: ({ path: f, data }) => { files[f] = data } }), '@zos/router': { launchApp () {}, push () {} }, '@zos/display': {}, '@zos/interaction': { showToast () {} } }
const src = fs.readFileSync(file, 'utf8'), seen = []
const code = src.replace(/^\s*import\s+([\s\S]*?)\s+from\s+['"]([^'"]+)['"];?/gm, (_, what, mod) => {
  seen.push(mod); if (!mods[mod]) throw new Error('unexpected module ' + mod); const m = `__M[${JSON.stringify(mod)}]`
  if (what.startsWith('*')) return `const ${what.split(/\s+/)[2]} = ${m};`
  if (what.startsWith('{')) return `const ${what.replace(/\s+as\s+/g, ': ')} = ${m};`
  return `const ${what} = ${m}.default;` })
const run = (label) => {
  made = []; deleted = 0; let face
  vm.runInNewContext(code, { __M: mods, px: (n) => n, console, WatchFace: (o) => { face = o }, setTimeout: (f) => timers.push(f), clearTimeout () {}, setInterval: () => 1, clearInterval () {} })
  if (face.onInit) face.onInit(); face.build(); console.log(`${label}: ${made.length} widgets built`); return face }
const inverted = () => made.some((w) => pictures(w.o).some((p) => /__t1\.png$/.test(p)))
run('first start'); if (inverted()) problems.push('starts inverted')
const tap = () => { const before = made.slice(); let n = 0; made = []; for (const w of before) { const f = w.o.click_func || w.heard[ui.event.CLICK_UP] || w.heard[ui.event.CLICK_DOWN]; if (f) { f({}); n++ } } while (timers.length) timers.shift()(); if (!n) problems.push('nothing to tap'); return n }
tap(); console.log(`after a tap: ${deleted} widgets removed, ${made.length} built, inverted ${inverted()}`); if (!inverted()) problems.push('the tap did not invert')
const f2 = run('restart, style remembered'); if (!inverted()) problems.push('style not remembered')
tap(); console.log(`after another tap: inverted ${inverted()}`); if (inverted()) problems.push('did not return to normal')
if (f2.onDestroy) f2.onDestroy()
console.log('modules:', [...new Set(seen)].join(' ')); console.log(problems.length ? 'PROBLEMS\n' + [...new Set(problems)].join('\n') : 'no errors'); process.exit(problems.length ? 1 : 0)
