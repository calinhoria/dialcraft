// The flower digits W.digit0 .. W.digit3 are sharp pictures; the four canvases over them hold the hedge, and its holes grow: that is how the blossoms open. Every waking has other colours and another order. Anything that fails leaves the plain flower clock.
const bmData = __DATA__, bmClock = new TfTime(), bmCell = { x: 0, y: 0, w: bmData.w, h: bmData.h }
let bmPlay = null, bmTimer = null, bmOn = false, bmDue = 0, bmCount = 0, bmLate = 0, bmPace = 0, bmHue = [-1, -1, -1, -1], bmSeen = ['', '', '', ''], bmLeaf = []
const bmSay = (e) => console.log('bloom: ' + ((e && e.message) || e))
const bmPad = (n) => (n < 10 ? '0' + n : '' + n)
const bmHour = () => { if (bmClock.getFormatHour) return bmClock.getFormatHour(); return bmClock.getHours() } // 12 or 24 hours, as the watch is set
const bmSee = (on) => { for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, on) }
const bmPick = (i) => { // a colour that no other digit has, not the one from before, and only one of pink, red and rose at a time
  const free = []
  for (let h = 0; h < bmData.hues; h++) { let ok = h !== bmHue[i]; for (let j = 0; j < 4; j++) if (j !== i && (bmHue[j] === h || (bmData.reds.indexOf(h) >= 0 && bmData.reds.indexOf(bmHue[j]) >= 0))) ok = false; if (ok) free.push(h) }
  bmHue[i] = free[Math.floor(Math.random() * free.length)]
}
const bmDigits = (all) => {
  const s = bmPad(bmHour()) + bmPad(bmClock.getMinutes())
  for (let i = 0; i < 4; i++) {
    if (!all && bmSeen[i] === s[i]) continue
    if (!all) bmPick(i) // at waking all four are already chosen
    bmSeen[i] = s[i]; W['digit' + i].setProperty(ui.prop.MORE, { x: bmData.x[i], y: bmData.y[i], src: 'images/flower_' + bmHue[i] + '_' + s[i] + '.png' })
    if (bmPlay) bmPlay.show(i, s[i])
  }
}
const bmWind = () => { // loose petals: each begins on a digit of its colour, sways down and comes again after a while
  for (let j = bmCount % 2; j < bmData.petals; j += 2) {
    const a = bmLeaf[j], w = W['petal' + j]
    if (a.t < 0) { if (++a.t < 0) continue; const i = Math.floor(Math.random() * 4); a.hue = bmHue[i]; a.x = bmData.x[i] + 30 + Math.random() * 110; a.y = bmData.y[i] + 20 + Math.random() * 120; a.p = Math.random() * 6; a.v = 48 + Math.random() * 20; a.d = Math.random() < 0.5 ? -1 : 1 } else a.t++
    const u = a.t / 8, x = Math.round(a.x + 16 * (Math.sin(u * 2.2 + a.p) - Math.sin(a.p)) + a.d * 12 * u), y = Math.round(a.y + a.v * u)
    if (y > 492 || x < 2 || x > 408) { a.t = -4 - Math.floor(Math.random() * 20); w.setProperty(ui.prop.VISIBLE, false); continue }
    w.setProperty(ui.prop.MORE, { x, y, src: 'images/petal_' + a.hue + '_' + (Math.floor(u * 2.5 + a.p) % 8) + '.png' }); if (!a.t) w.setProperty(ui.prop.VISIBLE, true)
  }
}
const bmStop = () => { bmOn = false; if (bmTimer) clearTimeout(bmTimer); bmTimer = null }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movies go, an app that paints needs that memory.
const bmRelease = () => { bmStop(); bmPlay = null; for (let i = 0; i < 4; i++) { const w = W['hedge' + i]; W['hedge' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { bmSay(e) } } }
const bmTick = () => {
  bmTimer = null
  if (!bmOn) return
  const now = Date.now()
  let wait = 62
  try {
    if (bmCount % 4 === 0) bmDigits(false)
    if (bmPlay) { wait = bmPlay.step(); if (!bmCount) bmSee(true); bmWind() } else wait = 250
  } catch (e) { bmSay(e); bmRelease(); bmSee(true); bmOn = true; wait = 250 }
  bmCount++
  const late = now - bmDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  bmLate += ((late ? 1 : 0) - bmLate) * 0.05
  if (bmLate > 0.3 && bmPace < 125) { bmPace += 4; bmLate = 0 }
  wait = Math.max(wait, bmPace)
  bmDue = late ? now + wait : bmDue + wait
  bmTimer = setTimeout(bmTick, Math.max(1, bmDue - Date.now()))
}
const bmOpen = () => {
  if (W.hourPreview) { bmSee(false); for (let j = 0; j < bmData.petals; j++) W['petal' + j].setProperty(ui.prop.VISIBLE, false); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie
  if (bmOn) return
  try {
    for (let i = 0; i < 4; i++) bmPick(i)
    const c = []
    for (let i = 0; i < 4; i++) {
      const k = 'hedge' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: bmData.x[i], y: bmData.y[i], w: bmData.w, h: bmData.h, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(bmCell); c.push(W[k])
    }
    for (let j = 0; j < bmData.petals; j++) { // what lies over the canvases has to be made after them
      const k = 'petal' + j
      if (W[k]) ui.deleteWidget(W[k])
      W[k] = ui.createWidget(ui.widget.IMG, { x: 0, y: 0, src: 'images/petal_0_0.png', show_level: ui.show_level.ONLY_NORMAL }); W[k].setProperty(ui.prop.VISIBLE, false); bmLeaf[j] = { t: -15 - j * 5, x: 0, y: 0, p: 0, v: 0, d: 0, hue: 0 }
    }
    const file = tfFile('loops/' + bmData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    bmPlay = createGlow(file, set, 8 + len, 0, c, Math.random)
  } catch (e) { bmSay(e); bmRelease() }
  bmDigits(true); bmSee(!bmPlay) // the flowers show together with the hedge over them, never before it
  bmOn = true; bmCount = 0; bmDue = Date.now(); bmTimer = setTimeout(bmTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: bmOpen, pause_call: bmRelease })
bmOpen()
