/*L*/
// ---- measured layout (Bip 6, 390x450) ----
const MCX = 194, CLOCK_CY = 354, ROW_CY = 411, GG = 7
park(['Hour', 'Colon', 'Minute', 'Weekday', 'Month', 'Day', 'Battery'])
await seqRow(['Hour', 'Colon', 'Minute'], MCX, CLOCK_CY, 12)
project.groups = project.groups || {}
// weekday names (comma included) right-aligned in their cell, so the gap to the month is the same for every name
const wd = E('Weekday'); wd.labelAlign = 'right'; rerenderGlyphLayers(); await loadAllImages()
const WB = [], MB = []
for (let d = 1; d <= 7; d++) WB.push(await inkBox(['Weekday'], 'normal', d))
const saveM = REF_DATE.month
for (let m = 1; m <= 12; m++) { REF_DATE.month = m; MB.push(await inkBox(['Month'])) }
REF_DATE.month = saveM
// ink offsets and widths of every possible weekday, month and day label (relative to the layer's x), for the watch code that
// closes the gaps of the date row ("Wed, Jan 29" has one width, "Fri, Jul 5" another)
const tab = (bs, e) => bs.map((b) => [b.x - e.x, b.w])
wd.labelAlign = 'left'; rerenderGlyphLayers(); await loadAllImages()
const WB2 = []; for (let d = 1; d <= 7; d++) WB2.push(await inkBox(['Weekday'], 'normal', d))
E('Day').alignH = 'LEFT'
const DB = []; { const sd = REF_DATE.day; for (const dv of [5, 29]) { REF_DATE.day = dv; DB.push(await inkBox(['Day'])) } REF_DATE.day = sd }
const wB = tab(WB2, E('Weekday')), mB = tab(MB, E('Month')), dBt = tab(DB, E('Day'))
const GAPX = 7, DIVG = 14, bcw = 40, bgap = 11, bw = (await inkBox(['Battery'])).w
// the chip (icon + reading) and the divider are fixed; the date block ends 14 px before the divider and starts where its words need
const dateW = wB[2][1] + GAPX + mB[0][1] + GAPX + dBt[1][1]       // Wed, Jan 29 : the reference's date
const chipW = bcw + bgap + bw, whole = dateW + DIVG + 2 + DIVG + chipW
const left = Math.round(MCX - whole / 2)
const endX = left + dateW                                          // right ink edge of the day
const xDiv = endX + DIVG
E('Weekday').x = left - wB[2][0]
E('Month').x = left + wB[2][1] + GAPX - mB[0][0]
E('Day').x = endX - dBt[1][1] - dBt[1][0]
await align(['Day'], { cy: ROW_CY })
E('Weekday').y = E('Day').y; E('Month').y = E('Day').y                  // same font and size: one shared baseline
E('Weekday').handle = 'wd'; E('Month').handle = 'mo'; E('Day').handle = 'dy'
globalThis.__TAB = { wd: wB, mo: mB, dd: dBt, endX, gap: GAPX, cy: ROW_CY }
if (/*MEASURE*/false) project.description = 'TAB:' + JSON.stringify(globalThis.__TAB)
{ const c = document.createElement('canvas'); c.width = 2; c.height = 28; const g = c.getContext('2d'); g.fillStyle = 'rgba(235,238,240,0.85)'; g.fillRect(0, 0, 2, 28); await addImg('uc_divider', c, xDiv, ROW_CY - 14, 'Divider') }
await batChipAt('Battery', 0, ROW_CY, bcw, 24, ['#2adfd5', '#2adfd5', '#ff5a4f'], '#ffffff', bgap)
{ const ic = E('Battery level'); ic.x = xDiv + 2 + DIVG; ic.y = ROW_CY - 12 }
await align(['Battery'], { l: xDiv + 2 + DIVG + bcw + bgap, cy: ROW_CY })
for (const [g, ns] of [['gClock', ['Minute', 'Colon', 'Hour']], ['gDate', ['Day', 'Month', 'Weekday']], ['gBat', ['Battery', 'Battery level']], ['gCanvas', ['Point, arm and angle', 'Unit circle']]]) { project.groups[g] = { gClock: 'Clock', gDate: 'Date', gBat: 'Battery', gCanvas: 'Canvas' }[g]; for (const n of ns) { const e = E(n); if (e) e.group = g } }
const r = {}; for (const n of ['Hour', 'Colon', 'Minute', 'Weekday', 'Month', 'Day', 'Battery', 'Battery level']) { const b = await inkBox([n]); r[n] = [b.x, b.y, b.r, b.b] }
return JSON.stringify({ TAB: globalThis.__TAB, left, xDiv, r })
