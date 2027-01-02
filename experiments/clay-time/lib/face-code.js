// Clay Time: W.ball0 .. W.ball3 are four Canvas layers with the clay balls, W.digit0 .. W.digit3 the clay digits over them. Every place has its own colour of clay, so the code puts the digits there.
const ckTime = new CTime(), ckData = __DATA__, ckWatch = typeof ckTime.getFormatHour === 'function', ckCell = { x: 0, y: 0, w: 216, h: 240 }
let ckFilm = null, ckTimer = null, ckOn = false, ckDue = 0, ckLate = 0, ckPace = 0, ckN = 0, ckShown = ['', '', '', '']
const ckDelete = (w) => { if (w) try { ui.deleteWidget(w) } catch (e) { console.log('clay: ' + ((e && e.message) || e)) } }
const ckDigits = () => {
  const h = ckWatch ? ckTime.getFormatHour() : ckTime.getHours(), m = ckTime.getMinutes(), s = (h < 10 ? '0' : '') + h + (m < 10 ? '0' : '') + m
  for (let i = 0; i < 4; i++) if (ckShown[i] !== s[i]) { ckShown[i] = s[i]; W['digit' + i].setProperty(ui.prop.SRC, ckData.src[i][+s[i]]) }
}
const ckStop = () => { ckOn = false; if (ckTimer) clearTimeout(ckTimer); ckTimer = null }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movie go, an app that paints needs that memory.
const ckDrop = () => { ckFilm = null; for (let i = 0; i < 4; i++) { const w = W['ball' + i]; W['ball' + i] = null; ckDelete(w) } }
const ckRelease = () => { ckStop(); ckDrop() }
const ckTick = () => {
  ckTimer = null
  if (!ckOn) return
  const now = Date.now()
  let wait = ckFilm ? 62 : 1000 // without the movie only the time is kept
  if (!ckFilm || ckN++ % 8 === 0) ckDigits()
  if (ckFilm) try { wait = ckFilm.step() } catch (e) { console.log('clay: ' + ((e && e.message) || e)); ckDrop() }
  const late = now - ckDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  ckLate += ((late ? 1 : 0) - ckLate) * 0.05
  if (ckLate > 0.3 && ckPace < 125) { ckPace += 4; ckLate = 0 }
  wait = Math.max(wait, ckPace)
  ckDue = late ? now + wait : ckDue + wait
  ckTimer = setTimeout(ckTick, Math.max(1, ckDue - Date.now()))
}
const ckOpen = () => {
  ckDigits()
  if (W.ballPreview) { W.ballPreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, this layer shows it instead
  if (ckFilm) return
  try {
    let fresh = false
    const places = []
    for (let i = 0; i < 4; i++) {
      const k = 'ball' + i
      if (!W[k]) { W[k] = ui.createWidget(ui.widget.CANVAS, { x: i % 2 ? 216 : 0, y: i > 1 ? 240 : 0, w: 216, h: 240, show_level: ui.show_level.ONLY_NORMAL }); fresh = true }
      W[k].clear(ckCell); places.push({ x: 0, y: 0, c: W[k] })
    }
    if (fresh) { // new canvases lie on top of everything: digits and date are laid over them again, and only then the old ones go
      for (let i = 0; i < 4; i++) { const k = 'digit' + i, old = W[k]; W[k] = ui.createWidget(ui.widget.IMG, { x: ckData.at[i][0], y: ckData.at[i][1], src: ckData.src[i][+ckShown[i]], show_level: ui.show_level.ONLY_NORMAL }); ckDelete(old) }
      let old = W.week; W.week = ui.createWidget(ui.widget.IMG_WEEK, { ...ckData.week, show_level: ui.show_level.ONLY_NORMAL }); ckDelete(old)
      old = W.day; W.day = ui.createWidget(ui.widget.IMG_DATE, { ...ckData.day, day_align: ui.align.LEFT, show_level: ui.show_level.ONLY_NORMAL }); ckDelete(old)
    }
    const file = tfFile('loops/peek.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    const film = createDigits(file, set, 8 + len, null, places, Math.random)
    for (let i = 0; i < 4; i++) film.show(i, '' + i, 0) // each place plays its own part of one scene, all in step
    ckFilm = film
  } catch (e) { console.log('clay: ' + ((e && e.message) || e)); ckDrop() }
}
const ckStart = () => { if (ckOn) return; ckOn = true; ckDue = Date.now(); ckTimer = setTimeout(ckTick, 1) }
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { ckOpen(); ckStart() }, pause_call: ckRelease })
ckOpen()
ckStart()
