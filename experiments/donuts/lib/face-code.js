// The finished donuts W.digit0 .. W.digit3 are sharp pictures; the four canvases over them hold the bare dough and the edge of the glaze that runs down. Every waking has other glazes and another way down. Anything that fails leaves the plain donut clock.
const gdData = __DATA__, gdClock = new TfTime(), gdCell = { x: 0, y: 0, w: gdData.w, h: gdData.h }
let gdPlay = null, gdTimer = null, gdOn = false, gdDue = 0, gdCount = 0, gdLate = 0, gdPace = 0, gdHue = [-1, -1, -1, -1], gdSeen = ['', '', '', ''], gdAir = [-1, -1, -1, -1]
const gdSay = (e) => console.log('donuts: ' + ((e && e.message) || e))
const gdPad = (n) => (n < 10 ? '0' + n : '' + n)
const gdHour = () => { if (gdClock.getFormatHour) return gdClock.getFormatHour(); return gdClock.getHours() } // 12 or 24 hours, as the watch is set
const gdSee = (on) => { for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, on) }
const gdPick = (i) => { // a glaze that no other digit has, not the one from before, and only one of strawberry and cherry at a time
  const free = []
  for (let h = 0; h < gdData.hues; h++) { let ok = h !== gdHue[i]; for (let j = 0; j < 4; j++) if (j !== i && (gdHue[j] === h || (gdData.reds.indexOf(h) >= 0 && gdData.reds.indexOf(gdHue[j]) >= 0))) ok = false; if (ok) free.push(h) }
  gdHue[i] = free[Math.floor(Math.random() * free.length)]
}
const gdDigits = (all) => {
  const s = gdPad(gdHour()) + gdPad(gdClock.getMinutes())
  for (let i = 0; i < 4; i++) {
    if (!all && gdSeen[i] === s[i]) continue
    if (!all) gdPick(i) // at waking all four are already chosen
    gdSeen[i] = s[i]; W['digit' + i].setProperty(ui.prop.MORE, { x: gdData.x[i], y: gdData.y[i], src: 'images/donut_' + gdHue[i] + '_' + s[i] + '.png' })
    if (gdPlay) { gdPlay.paint(i, gdHue[i]); gdPlay.show(i, s[i]) }
  }
}
const gdFall = () => { // the sprinkles: for every digit one at a time falls onto the glaze; the picture in which it lands is the one that opens the finished donut there
  for (let i = 0; i < 4; i++) {
    const p = gdPlay.places[i], f = p.frame - 1, n = +p.digit, land = gdData.land[n][p.show], w = W['candy' + i]
    let k = -1
    if (f < gdData.last) for (let j = 0; j < land.length; j++) if (f < land[j] && f >= land[j] - gdData.fall) { k = j; break }
    if (k < 0) { if (gdAir[i] >= 0) { gdAir[i] = -1; w.setProperty(ui.prop.VISIBLE, false) } continue }
    const a = gdData.spots[n][k], u = (f - land[k] + gdData.fall) / gdData.fall, y = gdData.y[i] + a[1] - 12, high = Math.min(74, y)
    w.setProperty(ui.prop.MORE, { x: gdData.x[i] + a[0] - 12, y: Math.round(y - high * (1 - u * u)), src: 'images/candy_' + gdData.col[gdHue[i]][n][k] + '_' + a[2] + '.png' })
    if (gdAir[i] < 0) w.setProperty(ui.prop.VISIBLE, true)
    gdAir[i] = k
  }
}
const gdStop = () => { gdOn = false; if (gdTimer) clearTimeout(gdTimer); gdTimer = null }
const gdBare = () => { for (let i = 0; i < 4; i++) { gdAir[i] = -1; if (W['candy' + i]) W['candy' + i].setProperty(ui.prop.VISIBLE, false) } }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movies go, an app that paints needs that memory.
const gdRelease = () => { gdStop(); gdPlay = null; for (let i = 0; i < 4; i++) { const w = W['dough' + i]; W['dough' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { gdSay(e) } } }
const gdTick = () => {
  gdTimer = null
  if (!gdOn) return
  const now = Date.now()
  let wait = 62
  try {
    if (gdCount % 4 === 0) gdDigits(false)
    if (gdPlay) { wait = gdPlay.step(); if (!gdCount) gdSee(true); gdFall() } else wait = 250
  } catch (e) { gdSay(e); gdRelease(); gdBare(); gdSee(true); gdOn = true; wait = 250 }
  gdCount++
  const late = now - gdDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  gdLate += ((late ? 1 : 0) - gdLate) * 0.05
  if (gdLate > 0.3 && gdPace < 125) { gdPace += 4; gdLate = 0 }
  wait = Math.max(wait, gdPace)
  gdDue = late ? now + wait : gdDue + wait
  gdTimer = setTimeout(gdTick, Math.max(1, gdDue - Date.now()))
}
const gdOpen = () => {
  if (W.hourPreview) { gdSee(false); gdBare(); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie
  if (gdOn) return
  try {
    for (let i = 0; i < 4; i++) gdPick(i)
    const c = []
    for (let i = 0; i < 4; i++) {
      const k = 'dough' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: gdData.x[i], y: gdData.y[i], w: gdData.w, h: gdData.h, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(gdCell); c.push(W[k])
    }
    for (let i = 0; i < 4; i++) { // what lies over the canvases has to be made after them
      const k = 'candy' + i
      if (W[k]) ui.deleteWidget(W[k])
      W[k] = ui.createWidget(ui.widget.IMG, { x: 0, y: 0, src: 'images/candy_0_0.png', show_level: ui.show_level.ONLY_NORMAL }); W[k].setProperty(ui.prop.VISIBLE, false); gdAir[i] = -1
    }
    const file = tfFile('loops/' + gdData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    gdPlay = createGlow(file, set, 8 + len, 0, c, Math.random)
  } catch (e) { gdSay(e); gdRelease() }
  gdDigits(true); gdSee(!gdPlay) // the donuts show together with the dough over them, never before it
  gdOn = true; gdCount = 0; gdDue = Date.now(); gdTimer = setTimeout(gdTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: gdOpen, pause_call: gdRelease })
gdOpen()
