// Ink under paper: W.ink0 .. W.ink3 are the four Canvas layers, the paper digits lie over them. If anything fails here the digits are dark holes in the paper: the time can still be read.
const iwCell = { x: 0, y: 0, w: 176, h: 206 }, iwPaper = __PAPER__
let iwInk = null, iwTimer = null, iwOn = false, iwDue = 0, iwLate = 0, iwPace = 0
const iwStop = () => { iwOn = false; if (iwTimer) clearTimeout(iwTimer); iwTimer = null }
const iwDelete = (w) => { if (w) try { ui.deleteWidget(w) } catch (e) { console.log('ink: ' + ((e && e.message) || e)) } }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movie go, an app that paints needs that memory.
const iwRelease = () => { iwStop(); iwInk = null; for (let i = 0; i < 4; i++) { const w = W['ink' + i]; W['ink' + i] = null; iwDelete(w) } }
const iwTick = () => {
  iwTimer = null
  if (!iwOn) return
  const now = Date.now()
  let wait = 62
  try { wait = iwInk.step() } catch (e) { console.log('ink: ' + ((e && e.message) || e)); iwRelease(); return }
  const late = now - iwDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  iwLate += ((late ? 1 : 0) - iwLate) * 0.05
  if (iwLate > 0.3 && iwPace < 125) { iwPace += 4; iwLate = 0 }
  wait = Math.max(wait, iwPace)
  iwDue = late ? now + wait : iwDue + wait
  iwTimer = setTimeout(iwTick, Math.max(1, iwDue - Date.now()))
}
const iwOpen = () => {
  if (W.inkPreview) { W.inkPreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, this layer shows it instead
  if (iwInk) return
  try {
    let fresh = false
    const places = []
    for (let i = 0; i < 4; i++) {
      const k = 'ink' + i
      if (!W[k]) { W[k] = ui.createWidget(ui.widget.CANVAS, { x: i % 2 ? 216 : 40, y: i > 1 ? 282 : 26, w: 176, h: 206, show_level: ui.show_level.ONLY_NORMAL }); fresh = true }
      W[k].clear(iwCell); places.push({ x: 0, y: 0, c: W[k] })
    }
    if (fresh) for (const k of ['hour', 'minute']) { // new canvases lie on top of everything: the paper is laid over them again, and only then the old one goes
      const old = W[k]
      W[k] = ui.createWidget(ui.widget.IMG_TIME, { ...iwPaper[k], [k + '_align']: ui.align.LEFT, show_level: ui.show_level.ONLY_NORMAL })
      iwDelete(old)
    }
    const file = tfFile('loops/ink.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    const ink = createDigits(file, set, 8 + len, null, places, Math.random)
    for (let i = 0; i < 4; i++) ink.show(i, '' + i, 0) // each place plays its own part of one scene, all in step
    iwInk = ink
  } catch (e) { console.log('ink: ' + ((e && e.message) || e)); iwRelease() }
}
const iwStart = () => { if (iwOn || !iwInk) return; iwOn = true; iwDue = Date.now(); iwTimer = setTimeout(iwTick, 1) }
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { iwOpen(); iwStart() }, pause_call: iwRelease })
iwOpen()
iwStart()
