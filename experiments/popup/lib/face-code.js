// While the paper unfolds, the four canvases hold the whole digit: folds, light and shadow. When it stands, the movie sweeps its canvas clean and in the same moment the sharp paper picture W.digit0 .. W.digit3 shows. Every waking has other papers and another way to unfold. Anything that fails leaves the plain paper clock.
const puData = __DATA__, puClock = new TfTime(), puCell = { x: 0, y: 0, w: puData.w, h: puData.h }
let puPlay = null, puTimer = null, puOn = false, puDue = 0, puCount = 0, puLate = 0, puPace = 0, puHue = [-1, -1, -1, -1], puSeen = ['', '', '', ''], puKind = -1, puStep = [-1, -1, -1, -1], puSky = [-1, -1, -1, -1]
const puSay = (e) => console.log('pop-up: ' + ((e && e.message) || e))
const puPad = (n) => (n < 10 ? '0' + n : '' + n)
const puHour = () => { if (puClock.getFormatHour) return puClock.getFormatHour(); return puClock.getHours() } // 12 or 24 hours, as the watch is set
const puSee = (i, on) => W['digit' + i].setProperty(ui.prop.VISIBLE, on)
const puPick = (i) => { // a paper that no other digit has, not the one from before, and only one of coral and pink at a time
  const free = []
  for (let h = 0; h < puData.hues; h++) { let ok = h !== puHue[i]; for (let j = 0; j < 4; j++) if (j !== i && (puHue[j] === h || (puData.reds.indexOf(h) >= 0 && puData.reds.indexOf(puHue[j]) >= 0))) ok = false; if (ok) free.push(h) }
  puHue[i] = free[Math.floor(Math.random() * free.length)]
}
const puDigits = (all) => {
  const s = puPad(puHour()) + puPad(puClock.getMinutes())
  for (let i = 0; i < 4; i++) {
    if (!all && puSeen[i] === s[i]) continue
    if (!all) puPick(i) // at waking all four are already chosen
    puSeen[i] = s[i]; W['digit' + i].setProperty(ui.prop.MORE, { x: puData.x[i], y: puData.y[i], src: 'images/paper_' + puHue[i] + '_' + s[i] + '.png' })
    if (!puPlay) continue
    puSee(i, false); W['shade' + i].setProperty(ui.prop.VISIBLE, false); puStep[i] = 0
    puPlay.paint(i, puHue[i]); puPlay.show(i, s[i], [puKind], all ? i : 1) // at waking one after the other, a picture apart
  }
}
const puStand = () => { // the soft shadow comes in three steps while the paper settles; then the sharp paper, which has its own
  for (let i = 0; i < 4; i++) {
    if (puStep[i] > 3) continue
    const f = puPlay.places[i].frame - 1, n = f >= puData.end ? 4 : Math.max(0, 4 - Math.ceil((puData.end - f) / 4))
    if (n === puStep[i]) continue
    const w = W['shade' + i]
    if (n > 3) { puSee(i, true); w.setProperty(ui.prop.VISIBLE, false) } else { w.setProperty(ui.prop.MORE, { x: puData.x[i], y: puData.y[i], src: 'images/shade_' + puSeen[i] + '_' + (n - 1) + '.png' }); if (!puStep[i]) w.setProperty(ui.prop.VISIBLE, true) }
    puStep[i] = n
  }
}
const puClouds = () => { // two paper clouds wander slowly to and fro
  for (let j = 0; j < 2; j++) {
    const a = puData.clouds[j], t = puCount / 16, x = Math.round(a[0] + a[2] * (1 - Math.cos(t / 3.2)) / 2), y = Math.round(a[1] + 3 * Math.sin(t * 1.3 + j * 2))
    if (puSky[j] !== x || puSky[j + 2] !== y) { puSky[j] = x; puSky[j + 2] = y; W['cloud' + j].setProperty(ui.prop.MORE, { x, y }) }
  }
}
const puStop = () => { puOn = false; if (puTimer) clearTimeout(puTimer); puTimer = null }
const puPlain = () => { for (let i = 0; i < 4; i++) { puSee(i, true); W['shade' + i].setProperty(ui.prop.VISIBLE, false) } }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movies go, an app that paints needs that memory.
const puRelease = () => { puStop(); puPlay = null; for (let i = 0; i < 4; i++) { const w = W['fold' + i]; W['fold' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { puSay(e) } } }
const puTick = () => {
  puTimer = null
  if (!puOn) return
  const now = Date.now()
  let wait = 62
  try {
    if (puCount % 4 === 0) puDigits(false)
    if (puPlay) { wait = puPlay.step(); puStand(); if (puCount % 2) puClouds() } else wait = 250
  } catch (e) { puSay(e); puRelease(); puPlain(); puOn = true; wait = 250 }
  puCount++
  const late = now - puDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  puLate += ((late ? 1 : 0) - puLate) * 0.05
  if (puLate > 0.3 && puPace < 125) { puPace += 4; puLate = 0 }
  wait = Math.max(wait, puPace)
  puDue = late ? now + wait : puDue + wait
  puTimer = setTimeout(puTick, Math.max(1, puDue - Date.now()))
}
const puOpen = () => {
  if (W.hourPreview) { puPlain(); for (let i = 0; i < 4; i++) puSee(i, false); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie
  if (puOn) return
  try {
    for (let i = 0; i < 4; i++) puPick(i)
    puKind = puKind < 0 ? Math.floor(Math.random() * puData.kinds) : (puKind + 1 + Math.floor(Math.random() * (puData.kinds - 1))) % puData.kinds // never the same fold twice in a row
    const c = []
    for (let i = 0; i < 4; i++) {
      const k = 'fold' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: puData.x[i], y: puData.y[i], w: puData.w, h: puData.h, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(puCell); c.push(W[k])
    }
    const file = tfFile('loops/' + puData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    puPlay = createGlow(file, set, 8 + len, 0, c, Math.random)
  } catch (e) { puSay(e); puRelease() }
  puDigits(true); if (!puPlay) puPlain()
  puOn = true; puCount = 0; puDue = Date.now(); puTimer = setTimeout(puTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: puOpen, pause_call: puRelease })
puOpen()
