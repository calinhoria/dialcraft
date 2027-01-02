// PROBE 3: every variant as fast as the watch can, 5 seconds each. W.c0 .. W.c3: a canvas for each digit
const TFM = ['1 light, old way', '2 light, ready', '3 full, ready', '4 ready, no wood', '5 ready, in turn', '6 240 same rects', '7 240 clears', '8 pictures'], tfRes = TFM.map(() => '')
const tfClock = new TfTime(), tfSets = {}
let tfMode = 0, tfDone = false, tfRest = false, tfN = 0, tfMax = 0, tfSpent = 0, tfSkip = 4, tfOn = false, tfTimer = null, tfLast = 0, tfCount = 0, tfTurn = 0
const tfLine = ui.createWidget(ui.widget.TEXT, { x: 66, y: 478, w: 300, h: 32, text: '', text_size: 20, color: 0xffff00, align_h: ui.align.CENTER_H, align_v: ui.align.CENTER_V, text_style: ui.text_style.NONE, show_level: ui.show_level.ONLY_NORMAL })
const tfList = ui.createWidget(ui.widget.TEXT, { x: 0, y: 510, w: 432, h: 2, text: '', text_size: 24, color: 0xffff00, align_h: ui.align.CENTER_H, align_v: ui.align.CENTER_V, text_style: ui.text_style.WRAP, show_level: ui.show_level.ONLY_NORMAL })
const tfCv = [W.c0, W.c1, W.c2, W.c3], tfCell = { x: 0, y: 0, w: 180, h: 214 }, tfPics = [0, 1, 2, 3].map((i) => ui.createWidget(ui.widget.IMG, { x: 500, y: i > 1 ? 226 : 12, src: 'images/flame_0.png', show_level: ui.show_level.ONLY_NORMAL }))
const tfUse = () => {
  const m = tfMode
  tfOpenAll()
  for (const k in tfSets) tfSets[k].clear()
  for (let i = 0; i < 4; i++) { tfCv[i].clear(tfCell); tfCv[i].setProperty(ui.prop.X, m === 7 ? 500 : i % 2 ? 216 : 36); tfPics[i].setProperty(ui.prop.X, m === 7 ? (i % 2 ? 216 : 36) : 500) }
  const wood = m !== 3 && m !== 7
  W.hour.setProperty(ui.prop.VISIBLE, wood); W.minute.setProperty(ui.prop.VISIBLE, wood)
  tfN = 0; tfMax = 0; tfSpent = 0; tfSkip = 4; tfCount = 0; tfLast = 0
  tfLine.setProperty(ui.prop.MORE, { text: TFM[m] + (tfRes[m] ? '  ' + tfRes[m] : ' ...') })
}
const tfShowList = (on) => { tfRest = on; tfList.setProperty(ui.prop.MORE, { x: 0, y: on ? 60 : 510, w: 432, h: on ? 380 : 2, text: on ? TFM.map((t, i) => t + '  ' + tfRes[i]).join('\n') + '\nDONE - tap to look' : '' }) }
const tfMeasure = (gap) => {
  if (tfSkip > 0) { tfSkip--; return }
  tfN++; tfSpent += gap; if (gap > tfMax) tfMax = gap
  if (tfSpent < 5000) return
  tfRes[tfMode] = (1000 * tfN / tfSpent).toFixed(1) + ' / ' + tfMax
  if (tfDone) { tfLine.setProperty(ui.prop.MORE, { text: TFM[tfMode] + '  ' + tfRes[tfMode] }); tfN = 0; tfMax = 0; tfSpent = 0; return }
  if (tfMode < TFM.length - 1) { tfMode++; tfUse(); return }
  tfDone = true; tfMode = 0; tfUse(); tfRelease(); tfShowList(true)
}
const tfStop = () => { tfOn = false; if (tfTimer) clearTimeout(tfTimer); tfTimer = null }
const tfSame = Array.from({ length: 60 }, (_, j) => ({ x1: (j % 10) * 17, y1: Math.floor(j / 10) * 34, x2: (j % 10) * 17 + 7, y2: Math.floor(j / 10) * 34 + 7, color: 0 })), tfHoles = tfSame.map((r) => ({ x: r.x1, y: r.y1, w: 8, h: 8 }))
const tfTick = () => {
  tfTimer = null
  if (!tfOn || tfRest) return
  const now = Date.now(), m = tfMode
  try {
    if (tfLast) tfMeasure(now - tfLast)
    if (m !== tfMode || tfRest) { if (!tfRest) tfTimer = setTimeout(tfTick, 60); return }
    if (m === 7) { tfCount++; for (let i = 0; i < 4; i++) tfPics[i].setProperty(ui.prop.MORE, { src: 'images/flame_' + (tfCount + i * 3) % 12 + '.png' }) } else if (m > 4) {
      tfCount++
      for (let i = 0; i < 4; i++) { const c = tfCv[i], l = m === 5 ? tfSame : tfHoles; if (m === 5) { const k = tfCount % 2 ? 0xff8800 : 0xffcc00; for (let j = 0; j < 60; j++) { l[j].color = k; c.drawRect(l[j]) } } else for (let j = 0; j < 60; j++) c.clear(l[j]) }
    } else {
      const d = tfSets[['old', 'light', 'full', 'light', 'light'][m]]
      if (tfCount++ % 8 === 0) { const t = '' + (100 + tfClock.getFormatHour()) + (100 + tfClock.getMinutes()), s = t[1] + t[2] + t[4] + t[5]; for (let i = 0; i < 4; i++) d.show(i, s[i], 0) }
      if (m === 4) { tfTurn = 2 - tfTurn; d.step(tfTurn, tfTurn + 2) } else d.step()
    }
  } catch (e) { tfLine.setProperty(ui.prop.MORE, { text: 'error ' + ((e && e.message) || e) }); console.log('fire: ' + ((e && e.message) || e)); tfStop(); return }
  tfLast = now
  tfTimer = setTimeout(tfTick, 1)
}
// Out of view the probe holds nothing: canvases and fire data go, and are made anew when it is in view again
const tfRelease = () => { tfStop(); for (const k in tfSets) delete tfSets[k]; for (let i = 0; i < 4; i++) { const w = tfCv[i]; tfCv[i] = W['c' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { console.log('fire: ' + ((e && e.message) || e)) } } }
const tfOpenAll = () => {
  if (tfSets.old) return
  for (let i = 0; i < 4; i++) if (!tfCv[i]) tfCv[i] = ui.createWidget(ui.widget.CANVAS, { x: i % 2 ? 216 : 36, y: i > 1 ? 226 : 12, w: 180, h: 214, show_level: ui.show_level.ONLY_NORMAL })
  const P4 = tfCv.map((c) => ({ x: 0, y: 0, c }))
  const open = (f) => { const file = tfFile('loops/' + f + '.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len)); return createDigits(file, set, 8 + len, null, P4, Math.random) }
  tfSets.light = open('ready60'); tfSets.full = open('ready90'); tfSets.old = open('timber-fire60')
}
const tfWake = () => { if (tfOn || tfRest) return; try { tfUse(); tfStart() } catch (e) { tfRelease(); tfLine.setProperty(ui.prop.MORE, { text: 'error ' + ((e && e.message) || e) }) } }
const tfStart = () => { if (tfOn) return; tfOn = true; tfLast = 0; tfSkip = 4; tfTimer = setTimeout(tfTick, 1) }
try {
  for (const t of [tfLine, tfList]) t.addEventListener(ui.event.CLICK_UP, () => { if (!tfDone) return; if (tfRest) tfShowList(false); else tfMode = (tfMode + 1) % TFM.length; tfStop(); tfWake() })
  ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: tfWake, pause_call: tfRelease })
  tfWake()
} catch (e) { console.log('fire: ' + ((e && e.message) || e)); tfLine.setProperty(ui.prop.MORE, { text: 'error ' + ((e && e.message) || e) }) }
