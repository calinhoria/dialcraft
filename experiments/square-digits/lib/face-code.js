// The digits live: W.glow0 .. W.glow3 (the four Canvas layers) lie over the plain digits W.digit0 .. W.digit3. Every waking begins a new show by chance, in another colour if the face has more than one. Anything that fails here leaves the plain clock.
const lgData = __DATA__, lgClock = new TfTime(), lgCell = { x: 0, y: 0, w: lgData.w, h: lgData.h }
let lgPlay = null, lgTimer = null, lgOn = false, lgDue = 0, lgCount = 0, lgLate = 0, lgPace = 0, lgHue = 0, lgBag = [], lgSide = 0, lgSeen = ['', '', '', '']
const lgSay = (e) => console.log('glow: ' + ((e && e.message) || e))
const lgPad = (n) => (n < 10 ? '0' + n : '' + n)
const lgHour = () => { if (lgClock.getFormatHour) return lgClock.getFormatHour(); return lgClock.getHours() } // 12 or 24 hours, as the watch is set
const lgDigits = (all) => { // the plain digits: of this time, in this colour
  const s = lgPad(lgHour()) + lgPad(lgClock.getMinutes())
  for (let i = 0; i < 4; i++) {
    if (!all && lgSeen[i] === s[i]) continue
    lgSeen[i] = s[i]; W['digit' + i].setProperty(ui.prop.MORE, { x: lgData.x[i] + lgData.dx, y: lgData.y[i] + lgData.dy, src: 'images/digit_' + lgHue + '_' + s[i] + '.png' })
    if (lgPlay) lgData.sweep && all ? lgPlay.show(i, s[i], lgSide, lgSide === 2 ? (i < 2 ? 6 + i : 0) : i % 2 === lgSide ? 0 : 6 + (i >> 1)) : lgPlay.show(i, s[i]) // a sweep runs over the screen from one side: left, right or below; no two late digits begin in the same picture, a first picture is the heaviest
  }
}
const lgNext = () => { // every colour once before one comes again, and never the same twice in a row
  if (lgData.hues < 2) return
  if (!lgBag.length) { for (let i = 0; i < lgData.hues; i++) lgBag.push(i); for (let i = lgBag.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)), t = lgBag[i]; lgBag[i] = lgBag[j]; lgBag[j] = t } if (lgBag[lgBag.length - 1] === lgHue) lgBag.unshift(lgBag.pop()) }
  lgHue = lgBag.pop(); W.back.setProperty(ui.prop.MORE, { x: 0, y: 0, src: 'images/back_' + lgHue + '.png' })
}
const lgStop = () => { lgOn = false; if (lgTimer) clearTimeout(lgTimer); lgTimer = null }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movies go, an app that paints needs that memory.
const lgRelease = () => { lgStop(); lgPlay = null; for (let i = 0; i < 4; i++) { const w = W['glow' + i]; W['glow' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { lgSay(e) } } }
const lgTick = () => {
  lgTimer = null
  if (!lgOn) return
  const now = Date.now()
  let wait = 62
  try {
    if (lgCount++ % 4 === 0) lgDigits(false)
    if (lgPlay) wait = lgPlay.step(); else wait = 250
  } catch (e) { lgSay(e); lgRelease(); lgOn = true; wait = 250 } // without the movie the plain clock goes on
  const late = now - lgDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  lgLate += ((late ? 1 : 0) - lgLate) * 0.05
  if (lgLate > 0.3 && lgPace < 125) { lgPace += 4; lgLate = 0 }
  wait = Math.max(wait, lgPace)
  lgDue = late ? now + wait : lgDue + wait
  lgTimer = setTimeout(lgTick, Math.max(1, lgDue - Date.now()))
}
const lgOpen = () => {
  if (W.hourPreview) { for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, false); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, still pictures show instead
  if (lgOn) return
  try {
    lgSide = Math.floor(Math.random() * 3); lgNext(); lgDigits(true)
    const c = []
    for (let i = 0; i < 4; i++) {
      const k = 'glow' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: lgData.x[i], y: lgData.y[i], w: lgData.w, h: lgData.h, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(lgCell); c.push(W[k])
    }
    const file = tfFile('loops/' + lgData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    lgPlay = createGlow(file, set, 8 + len, lgHue, c, Math.random); lgDigits(true)
  } catch (e) { lgSay(e); lgRelease() }
  lgOn = true; lgCount = 0; lgDue = Date.now(); lgTimer = setTimeout(lgTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: lgOpen, pause_call: lgRelease })
lgOpen()
