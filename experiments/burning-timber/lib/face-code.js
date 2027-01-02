// The fire over the time: a canvas for each digit, W.fire0 .. W.fire3 (the four Canvas layers). Anything that fails here leaves the plain timber clock.
const tfClock = new TfTime(), tfCell = { x: 0, y: 0, w: 180, h: 214 }
let tfDigits = null, tfTimer = null, tfOn = false, tfDue = 0, tfCount = 0, tfLate = 0, tfPace = 0
const tfPad = (n) => (n < 10 ? '0' + n : '' + n)
const tfShow = () => { // the hour in the format of the watch (12 or 24), like the time pictures under the fire
  const s = tfPad(tfClock.getFormatHour()) + tfPad(tfClock.getMinutes())
  for (let i = 0; i < 4; i++) tfDigits.show(i, s[i], 0) // all at once and in full flames
}
const tfStop = () => { tfOn = false; if (tfTimer) clearTimeout(tfTimer); tfTimer = null }
const tfTick = () => {
  tfTimer = null
  if (!tfOn) return
  const now = Date.now()
  let wait = 62
  try {
    if (tfCount++ % 4 === 0) tfShow()
    wait = tfDigits.step()
  } catch (e) { console.log('fire: ' + ((e && e.message) || e)); tfRelease(); return }
  const late = now - tfDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  tfLate += ((late ? 1 : 0) - tfLate) * 0.05
  if (tfLate > 0.3 && tfPace < 125) { tfPace += 4; tfLate = 0 }
  wait = Math.max(wait, tfPace)
  tfDue = late ? now + wait : tfDue + wait
  tfTimer = setTimeout(tfTick, Math.max(1, tfDue - Date.now()))
}
const tfStart = () => { if (tfOn || !tfDigits) return; tfOn = true; tfCount = 0; tfDue = Date.now(); tfTimer = setTimeout(tfTick, 1) }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the fire data go, an app that paints needs that memory. In view again they are made anew and the clock burns from the first picture on.
const tfDrop = (k) => { const w = W[k]; W[k] = null; if (w) try { ui.deleteWidget(w) } catch (e) { console.log('fire: ' + ((e && e.message) || e)) } }
const tfRelease = () => { tfStop(); tfDigits = null; for (let i = 0; i < 4; i++) tfDrop('fire' + i) }
const tfOpenFire = () => {
  if (W.hourPreview) { W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, still flames show instead
  if (tfDigits) return
  try {
    const places = []
    for (let i = 0; i < 4; i++) {
      const k = 'fire' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: i % 2 ? 216 : 36, y: i > 1 ? 226 : 12, w: 180, h: 214, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(tfCell); places.push({ x: 0, y: 0, c: W[k] })
    }
    const file = tfFile('loops/timber-fire.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    tfDigits = createDigits(file, set, 8 + len, null, places, Math.random)
  } catch (e) { console.log('fire: ' + ((e && e.message) || e)); tfRelease() }
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { tfOpenFire(); tfStart() }, pause_call: tfRelease })
tfOpenFire()
tfStart()
