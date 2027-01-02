// Sky Windows. From below: the card, the date, W.sky0 .. 3 (still sky), W.cloud0 .. 3 (canvases), W.hour and W.minute (card with the digits cut out).
// If anything fails here the still sky shows through the digits: the time is drawn by the watch itself and can always be read.
const swTime = new SwTime(), swData = __DATA__, swCell = { x: 0, y: 0, w: 176, h: 206 }, swTable = new Array(16).fill(0)
let swFilm = null, swTimer = null, swOn = false, swDue = 0, swLate = 0, swPace = 0, swGrace = 0, swSky = -1, swDyed = 0, swFresh = false, swNight = false, swDay = 0, swWish = null, swTail = []
const swSay = (e) => console.log('sky: ' + ((e && e.message) || e))
const swDelete = (w) => { if (w) try { ui.deleteWidget(w) } catch (e) { swSay(e) } }
const swDrop = () => { swFilm = null; swWish = null; swTail = []; for (let i = 0; i < 4; i++) { const w = W['cloud' + i]; W['cloud' + i] = null; swDelete(w) } }
const swStop = () => { swOn = false; if (swTimer) clearTimeout(swTimer); swTimer = null }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movie go, an app that paints needs that memory.
const swRelease = () => { swStop(); swDrop() }

// The nearest of the 4096 colours of a canvas. A little too bright or too dark is no harm, a wrong tint is: white clouds must not turn green.
const swStep = (r, g, b) => {
  let least = 1e9, out = 0
  for (let k = 0; k < 8; k++) {
    const R = Math.min(15, Math.floor(r / 17) + (k & 1)) * 17, G = Math.min(15, Math.floor(g / 17) + (k >> 1 & 1)) * 17, B = Math.min(15, Math.floor(b / 17) + (k >> 2)) * 17, x = R - r, y = G - g, z = B - b
    const e = (x + y + z) * (x + y + z) / 9 + (x - y) * (x - y) * 2 + (y - z) * (y - z) + Math.max(0, y - (x + z) / 2) ** 2 * 3
    if (e < least) { least = e; out = R * 65536 + G * 256 + B }
  }
  return out
}
// The still sky and the colours of the clouds for this minute. Gives true when something is different.
const swDress = () => {
  const m = swTime.getHours() * 60 + swTime.getMinutes(), K = swData.keys
  let k = 0, s = 0, other = false
  while (k < K.length - 2 && K[k + 1][0] <= m) k++
  const a = K[k], b = K[k + 1], u = (m - a[0]) / (b[0] - a[0]), mix = (i) => a[1][i] * (1 - u) + b[1][i] * u
  for (let i = 0; i < 16; i++) { const c = swStep(mix(i * 3), mix(i * 3 + 1), mix(i * 3 + 2)); if (swTable[i] !== c) { swTable[i] = c; other = true } }
  while (s < swData.change.length && m >= swData.change[s]) s++
  s %= swData.sky.length
  if (s !== swSky) { swSky = s; other = true; for (let i = 0; i < 4; i++) W['sky' + i].setProperty(ui.prop.MORE, { x: i % 2 ? 216 : 40, y: i > 1 ? 282 : 26, src: swData.sky[s][i] }) }
  swNight = s === 0
  swDyed = Date.now()
  return other
}

// A shooting star: about once a minute at night, on a path where the movie has open sky for that long. Its tail is wiped again, the still sky is under it.
const swStar = () => {
  const p = swWish, c = W['cloud' + p[1]], n = swFilm.frame - p[0]
  if (n < 0) return
  for (const t of swTail) c.clear(t)
  swTail = []
  for (let k = 3; k >= 0; k--) {
    const at = n - k
    if (at < 0 || at > 8) continue
    const size = k ? 2 : 3, x = p[2] + at * p[4], y = p[3] + at * p[5]
    for (let q = k ? 1 : 0; q >= 0; q--) { // two dots for each step of the tail
      const X = x - (q * p[4] >> 1), Y = y - (q * p[5] >> 1)
      c.drawRect({ x1: X, y1: Y, x2: X + size - 1, y2: Y + size - 1, color: swData.glow[k] }); swTail.push({ x: X, y: Y, w: size, h: size })
    }
  }
  if (!swTail.length) swWish = null
}

const swPlay = () => {
  if (swFilm.frame === 0) { // between two rounds: new colours, and then the whole picture at once, never a patchwork
    if (swFresh || (Date.now() - swDyed > 240000 && swDress())) { swFilm.dye(swTable); swFilm.whole(); swFresh = false; swGrace = 2; return }
    swWish = swNight && Math.random() < swData.chance ? swData.stars[Math.floor(Math.random() * swData.stars.length)] : null
  }
  swFilm.step()
  if (swWish) swStar()
}
const swTick = () => {
  swTimer = null
  if (!swOn || !swFilm) return
  const now = Date.now()
  try { swPlay() } catch (e) { swSay(e); swRelease(); return }
  const late = now - swDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  if (swGrace) swGrace--; else swLate += ((late ? 1 : 0) - swLate) * 0.05
  if (swLate > 0.3 && swPace < 125) { swPace = Math.max(swPace, 62) + 4; swLate = 0 }
  const wait = Math.max(62, swPace)
  swDue = late ? now + wait : swDue + wait
  swTimer = setTimeout(swTick, Math.max(1, swDue - Date.now()))
}
// SAT is shorter than MON: on a new day the date is put in the middle again.
const swDate = () => {
  if (W.cloudsCool) return // the preview shows a date of its own
  const n = swTime.getDate(), k = swTime.getDay() % 7, v = swData.date // 1 Monday .. 7 Sunday
  if (!(n > 0 && k >= 0) || swDay === n * 8 + k) return
  const x = Math.round(216 - (v.right[n % 10] - v.left[(k + 6) % 7]) / 2)
  swDay = n * 8 + k
  let old = W.week
  W.week = ui.createWidget(ui.widget.IMG_WEEK, { ...v.week, x: x - v.back, show_level: ui.show_level.ONLY_NORMAL }); swDelete(old)
  old = W.day
  W.day = ui.createWidget(ui.widget.IMG_DATE, { ...v.day, day_startX: x, day_align: ui.align.LEFT, show_level: ui.show_level.ONLY_NORMAL }); swDelete(old)
}
const swOpen = () => {
  try { swDate() } catch (e) { swSay(e) }
  try { swDress() } catch (e) { swSay(e) }
  if (W.cloudsCool) { const t = swTime.getHours() * 60 + swTime.getMinutes(), w = swData.warm.some((p) => t >= p[0] && t < p[1]); W.cloudsCool.setProperty(ui.prop.VISIBLE, !w); W.cloudsWarm.setProperty(ui.prop.VISIBLE, w); return } // only in the preview of Dialcraft: it cannot read the movie, these layers show it instead
  if (swFilm) return
  let fresh = false
  try {
    const c = []
    for (let i = 0; i < 4; i++) {
      const k = 'cloud' + i
      if (!W[k]) { W[k] = ui.createWidget(ui.widget.CANVAS, { x: i % 2 ? 216 : 40, y: i > 1 ? 282 : 26, w: 176, h: 206, show_level: ui.show_level.ONLY_NORMAL }); fresh = true }
      W[k].clear(swCell); c.push(W[k])
    }
    const file = swFile('loops/clouds.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    swFilm = createClouds(file, set, 8 + len, c)
    swFresh = true
  } catch (e) { swSay(e); swDrop() }
  if (fresh) for (const k of ['hour', 'minute']) { // new canvases lie on top of everything: the card is laid over them again, and only then the old one goes
    const old = W[k]
    W[k] = ui.createWidget(ui.widget.IMG_TIME, { ...swData.digits[k], [k + '_align']: ui.align.LEFT, show_level: ui.show_level.ONLY_NORMAL })
    swDelete(old)
  }
}
const swStart = () => { if (swOn || !swFilm) return; swOn = true; swDue = Date.now(); swTimer = setTimeout(swTick, 1) }
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { swOpen(); swStart() }, pause_call: swRelease })
swOpen()
swStart()
