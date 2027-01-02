// Village: W.sky (Canvas under the houses: snow and smoke), W.caps (Canvas: the snow that lies on the roofs), W.dark (Canvas over all: rooms whose lamp is still off).
// The people are small pictures that are moved. Nothing of this is needed to read the time: if it fails, the houses stay.
const V = __DATA__
const vSky = 0x000222, vTime = new VTime(), vAll = { x: 0, y: 0, w: 432, h: 514 }, vR = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, vC = { x: 0, y: 0, w: 0, h: 0 }, vO = { center_x: 0, center_y: 0, radius: 1, color: 0 }
let vOn = false, vTimer = null, vDue = 0, vN = 0, vLate = 0, vPace = 62, vOpen = false
let vPlaces = [], vFlakes = [], vFolk = [], vShown = []
const vWatch = typeof vTime.getFormatHour === 'function', vEnd = vWatch ? 1 : 0 // the preview of Dialcraft has no getFormatHour and leaves out the last row and column of a rectangle
const vRnd = (a, b) => a + Math.random() * (b - a)
const vDelete = (w) => { if (w) try { ui.deleteWidget(w) } catch (e) { console.log('village: ' + ((e && e.message) || e)) } }
const vStop = () => { vOn = false; if (vTimer) clearTimeout(vTimer); vTimer = null }
// Out of view (screen off, an app open) nothing is held: canvases and people go, an app that paints needs that memory.
const vRelease = () => { vStop(); vOpen = false; for (const k of ['sky', 'caps', 'dark']) { const w = W[k]; W[k] = null; vDelete(w) } for (const f of vFolk) { vDelete(f.w); f.w = null; f.src = '' } vPlaces = [] }
const vCanvas = (k) => { const c = ui.createWidget(ui.widget.CANVAS, { x: 0, y: 0, w: 432, h: 514, show_level: ui.show_level.ONLY_NORMAL }); W[k] = c; return c }
const vBox = (c, x, y, w, h) => { vC.x = x; vC.y = y; vC.w = w; vC.h = h; c.clear(vC) }
const vFill = (c, x, y, w, h, color) => { vR.x1 = x; vR.y1 = y; vR.x2 = x + w - vEnd; vR.y2 = y + h - vEnd; vR.color = color; c.drawRect(vR) }
const vDigits = () => { const h = vWatch ? vTime.getFormatHour() : vTime.getHours(), m = vTime.getMinutes(); return (h < 10 ? '0' : '') + h + (m < 10 ? '0' : '') + m }

/** A digit moves in: its people, its bare roof, its lamps (on waking they come on one after another). */
function vMoveIn(i, d, lamps) {
  if (vShown[i]) vShown[i].setProperty(ui.prop.SRC, V.front[0][2].hour_array[+d])
  const x = V.X[i % 2], y = V.Y[i >> 1], D = V.digits[d], folk = vFolk.slice(i * 3, i * 3 + 3)
  vBox(W.caps, x, y, 176, 232)
  if (W.dark) vBox(W.dark, x, y, 176, 232) // a new digit while the lamps still come on: the old rooms must not stay dark over it
  vPlaces[i] = { d, x, y, D, cap: 0, capAt: vN + 14, lamps: null }
  folk.forEach((f, j) => {
    const p = D.folk[j]
    f.p = p || null; f.t = Math.floor(Math.random() * 90); f.x = x; f.y = y; f.src = ''
    if (!p) f.w.setProperty(ui.prop.MORE, { x: 600, y: 0, src: V.sheet.cat.r[0] })
  })
  if (lamps) { const o = D.rooms.map((_, k) => k).sort(() => Math.random() - 0.5); vPlaces[i].lamps = o.map((k, j) => ({ r: D.rooms[k], at: vN + 3 + j * 5 + i * 2 + Math.floor(Math.random() * 4), s: -1 })); for (const l of vPlaces[i].lamps) vRoom(l.r, x, y, false) }
}
function vRoom(r, x, y, on) { for (let k = 0; k < r.length; k += 4) if (on) vBox(W.dark, x + r[k], y + r[k + 1], r[k + 2], r[k + 3]); else vFill(W.dark, x + r[k], y + r[k + 1], r[k + 2], r[k + 3], 0x000618) }
function vLamps() {
  let left = 0
  for (const p of vPlaces) { if (!p.lamps) continue
    for (const l of p.lamps) { const a = vN - l.at, s = a < 0 ? 0 : a === 0 ? 1 : a < 3 ? 0 : 1; if (s !== l.s) { if (l.s >= 0 || s) vRoom(l.r, p.x, p.y, s === 1); l.s = s } if (a < 4) left++ }
  }
  if (!left) { const w = W.dark; W.dark = null; vDelete(w); for (const p of vPlaces) p.lamps = null }
}
/** One person, one step. Walkers turn round at the ends and stand still for a moment, climbers go up and down, the dancer turns and rests. */
function vAct(f) {
  const p = f.p, t = f.t++, S = V.sheet[p[0]]
  let x = p[1], y = 0, k = 0, back = false
  if (p[0] === 'walk' || p[0] === 'cat') {
    const a = p[1], b = p[2], v = p[0] === 'cat' ? 1.1 : 1.35, go = (b - a) / v, rest = p[0] === 'cat' ? 34 : 22, u = t % (2 * (go + rest))
    y = p[3]
    if (u < go) x = a + u * v; else if (u < go + rest) x = b; else if (u < 2 * go + rest) { x = b - (u - go - rest) * v; back = true } else { x = a; back = true }
    k = u < go || (u >= go + rest && u < 2 * go + rest) ? (t / 2.6 | 0) % 6 : 1
  } else if (p[0] === 'climb') {
    const n = (p[3] - p[2]) / 0.95, u = t % (2 * n + 50), on = u < n || (u >= n + 25 && u < 2 * n + 25)
    y = u < n ? p[3] - u * 0.95 : u < n + 25 ? p[2] : u < 2 * n + 25 ? p[2] + (u - n - 25) * 0.95 : p[3]
    k = on ? V.climb[(t / 3.2 | 0) % 6] : 0; back = on && (t / 9.6 | 0) % 2 === 1
  } else if (p[0] === 'dance') { y = p[2]; k = t % 78 < 48 ? (t / 2.2 | 0) % 6 : 0; if (k) y -= (t % 4) >> 1 } else { y = p[2]; k = Math.round(2.5 + 2.5 * Math.sin(t / 5.5)) }
  const src = (back ? S.l : S.r)[k], X = Math.round(f.x + x - S.w / 2), Y = Math.round(f.y + y - S.h)
  if (src !== f.src) { f.src = src; f.X = X; f.Y = Y; f.w.setProperty(ui.prop.MORE, { x: X, y: Y, src }) } else if (X !== f.X || Y !== f.Y) { f.X = X; f.Y = Y; f.w.setProperty(ui.prop.MORE, { x: X, y: Y, src }) }
}
function vSnow() {
  const c = W.sky
  for (const f of vFlakes) {
    vBox(c, f.a, f.b, f.s, f.s)
    f.y += f.v; if (f.y > 508) { f.y = 1; f.x = vRnd(2, 428) }
    f.a = Math.max(1, Math.min(428, Math.round(f.x + 7 * Math.sin(vN / 15 + f.p)))); f.b = Math.round(f.y)
    vFill(c, f.a, f.b, f.s, f.s, f.s > 2 ? 0xddeeff : f.s > 1 ? 0xaabbee : 0x7788bb)
  }
  for (let i = 0; i < 4; i++) { const p = vPlaces[i] // smoke: every puff rises, grows and fades into the night; one chimney a picture is enough, smoke is slow
    if (i !== vN % 4) continue
    const x = p.x + p.D.chimney, y0 = p.y + p.D.top, top = Math.max(0, y0 - 34), low = i > 1 // over the upper houses there is little sky: their smoke blows to the side
    vBox(c, x - 8, top, 56, y0 + 5 - top)
    for (let j = 0; j < 4; j++) { const u = ((vN + i * 9 + j * 13) % 52) / 52, r = Math.round(2 + (low ? 4 : 3) * u), y = Math.max(r, Math.round(y0 - 2 - u * (low ? 25 : 6))); vO.center_x = Math.round(x + (low ? 14 : 34) * u + 2 * Math.sin(u * 7 + j)); vO.center_y = y; vO.radius = r; vO.color = V.smoke[u * 4 | 0]; c.drawCircle(vO) }
  }
}
function vCaps() { // the snow on the roofs grows by a layer now and then, one house at a time
  for (const p of vPlaces) { const L = p.D.caps; if (p.cap < L.length && vN >= p.capAt) { const a = L[p.cap++]; p.capAt = vN + 11; for (let k = 0; k < a.length; k += 4) vFill(W.caps, p.x + a[k], p.y + a[k + 1], a[k + 2], 1, V.white[a[k + 3]]); return } }
}
const vTick = () => {
  vTimer = null
  if (!vOn) return
  const now = Date.now()
  try {
    if (vN % 8 === 0) { const s = vDigits(); for (let i = 0; i < 4; i++) if (vPlaces[i].d !== s[i]) vMoveIn(i, s[i], false) }
    vSnow(); vCaps(); if (W.dark) vLamps()
    for (const f of vFolk) if (f.p) vAct(f)
    vN++
  } catch (e) { console.log('village: ' + ((e && e.message) || e)); vRelease(); return }
  const late = now - vDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  vLate += ((late ? 1 : 0) - vLate) * 0.05
  if (vLate > 0.3 && vPace < 125) { vPace += 4; vLate = 0 }
  vDue = late ? now + vPace : vDue + vPace
  vTimer = setTimeout(vTick, Math.max(1, vDue - Date.now()))
}
const vBegin = () => {
  if (vOpen) return
  try {
    let fresh = false
    for (const k of ['sky', 'caps']) { if (!W[k]) { vCanvas(k); fresh = true } W[k].clear(vAll) }
    if (fresh) for (const [k, type, o] of V.front) { const old = W[k]; W[k] = ui.createWidget(ui.widget[type], { ...o, ...(type === 'IMG_TIME' ? { [k + '_align']: ui.align.LEFT } : type === 'IMG_DATE' ? { day_align: ui.align.LEFT } : {}), show_level: ui.show_level.ONLY_NORMAL }); vDelete(old) } // new canvases lie on top: houses and sign are laid over them again, and only then the old ones go
    if (!vWatch && !vShown.length) { W.hour.setProperty(ui.prop.VISIBLE, false); W.minute.setProperty(ui.prop.VISIBLE, false); for (let i = 0; i < 4; i++) vShown.push(ui.createWidget(ui.widget.IMG, { x: V.X[i % 2], y: V.Y[i >> 1], src: V.front[0][2].hour_array[0] })) } // only in the preview of Dialcraft: its houses follow the test time, the people follow the real one
    if (!vFolk.length) for (let i = 0; i < 12; i++) vFolk.push({ w: null, p: null, t: 0, x: 0, y: 0, X: 0, Y: 0, src: '' })
    for (const f of vFolk) f.w = ui.createWidget(ui.widget.IMG, { x: 600, y: 0, src: V.sheet.cat.r[0], show_level: ui.show_level.ONLY_NORMAL })
    vCanvas('dark').setAlpha(205)
    W.dark.clear(vAll)
    vFlakes = Array.from({ length: 34 }, (_, i) => ({ x: vRnd(2, 428), y: vRnd(1, 508), v: 1.5 + (i % 3) * 0.8 + vRnd(0, 0.5), s: 1 + (i % 3), p: vRnd(0, 6), a: 1, b: 1 }))
    vN = 0; const s = vDigits(); for (let i = 0; i < 4; i++) vMoveIn(i, s[i], true)
    vOpen = true
  } catch (e) { console.log('village: ' + ((e && e.message) || e)); vRelease() }
}
const vStart = () => { if (vOn || !vOpen) return; vOn = true; vDue = Date.now(); vTimer = setTimeout(vTick, 1) }
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { vBegin(); vStart() }, pause_call: vRelease })
vBegin()
vStart()
