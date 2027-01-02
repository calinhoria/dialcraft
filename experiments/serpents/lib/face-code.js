// Every digit is a snake: the four canvases hold only the colours of its body, the see-through pictures W.scale0 .. 3 over them the dark gaps of the scales in eight steps, so that sharp scales glide over any colour. Eyes ride on the noses while the snakes come in; then one of them lifts its head. Anything that fails leaves the plain snakes W.digit0 .. 3, which do not move.
const snData = __DATA__, snClock = new TfTime(), snCell = { x: 0, y: 0, w: snData.w, h: snData.h }, SN_LICK = [0, 1, 2, 3, 2, 3, 3, 2, 1, 0]
let snPlay = null, snTimer = null, snOn = false, snDue = 0, snCount = 0, snLate = 0, snPace = 0, snHue = [-1, -1, -1, -1], snSeen = ['', '', '', ''], snStep = ['', '', '', ''], snEyes = [false, false, false, false], snWho = -1, snLift = -1, snFace = ''
const snSay = (e) => console.log('serpents: ' + ((e && e.message) || e))
const snPad = (n) => (n < 10 ? '0' + n : '' + n)
const snHour = () => { if (snClock.getFormatHour) return snClock.getFormatHour(); return snClock.getHours() } // 12 or 24 hours, as the watch is set
const snShow = (k, on) => { if (W[k]) W[k].setProperty(ui.prop.VISIBLE, on) }
const snPick = (i) => { // a snake that no other digit has and not the one from before
  const free = []
  for (let h = 0; h < snData.hues; h++) if (snHue.indexOf(h) < 0) free.push(h)
  snHue[i] = free[Math.floor(Math.random() * free.length)]
}
const snHead = () => { // who lifts its head: not one whose head would lie on the date, and another place than before if there is one
  const may = []
  for (let i = 0; i < 4; i++) if ('247'.indexOf(snSeen[i]) < 0) may.push(i)
  const other = may.filter((i) => i !== snWho), from = other.length ? other : may.length ? may : [0, 1]
  snWho = from[Math.floor(Math.random() * from.length)]; snLift = -1; snFace = ''; snShow('head', false)
}
const snScale = (i, f) => { // the scales of place i as they lie in picture f
  const k = snSeen[i] + '_' + snData.step[+snSeen[i]][snHue[i] % 4][f]
  if (k === snStep[i]) return
  snStep[i] = k; W['scale' + i].setProperty(ui.prop.MORE, { x: snData.x[i], y: snData.y[i], src: 'images/scale_' + k + '.png' })
}
const snDigits = (all) => {
  const s = snPad(snHour()) + snPad(snClock.getMinutes())
  let other = all
  for (let i = 0; i < 4; i++) {
    if (!all && snSeen[i] === s[i]) continue
    if (!all) snPick(i) // at waking all four are already chosen
    snSeen[i] = s[i]; W['digit' + i].setProperty(ui.prop.MORE, { x: snData.x[i], y: snData.y[i], src: 'images/plain_' + s[i] + '.png' })
    if (!snPlay) continue
    if (i === snWho) other = true
    snPlay.paint(i, snHue[i]); snPlay.show(i, s[i], [snHue[i] % 4], all ? snData.late[i] : 1); snScale(i, 0)
  }
  if (other && snPlay) snHead()
}
const snRide = () => { // after every picture: scales, eyes, head
  for (let i = 0; i < 4; i++) {
    const f = snPlay.places[i].frame - 1
    if (f >= 0 && (snCount + i) % 2 === 0) snScale(i, f) // two places in every picture
    const e = f >= 0 && f < snData.show ? snData.eyes[+snSeen[i]][f] : null, on = !!(e && e.length === 4)
    if (on) for (let j = 0; j < 2; j++) W['eye' + (i * 2 + j)].setProperty(ui.prop.MORE, { x: snData.x[i] + e[j * 2] - 5, y: snData.y[i] + e[j * 2 + 1] - 5 })
    if (on !== snEyes[i]) { snEyes[i] = on; snShow('eye' + i * 2, on); snShow('eye' + (i * 2 + 1), on) }
  }
  if (snWho < 0 || snPlay.places[snWho].frame < snData.show) return
  const n = ++snLift, k = Math.min(7, Math.floor(n / 1.45)), z = (n - 12) / 16, q = Math.floor(((n - 12) % 27) / 1.25), t = z > 0 && q < 10 ? SN_LICK[q] : 0, size = snData.size[k], end = snData.end[+snSeen[snWho]]
  const x = Math.max(0, Math.min(432 - size[0], Math.round(snData.x[snWho] + end[0] - size[0] / 2 + (z > 0 ? 5 * Math.sin(z * 2.1) : 0)))), y = Math.max(0, Math.round(snData.y[snWho] + end[1] - size[1] / 2 + 8 + (6 * k) / 7 + (z > 0 ? 1.5 * Math.sin(z * 3.3) : 0))), key = [x, y, k + t].join()
  if (key === snFace) return
  W.head.setProperty(ui.prop.MORE, { x, y, src: 'images/head_' + snHue[snWho] + '_' + (k + t) + '.png' }); if (!snFace) snShow('head', true)
  snFace = key
}
const snStop = () => { snOn = false; if (snTimer) clearTimeout(snTimer); snTimer = null }
const snPlain = () => { for (let i = 0; i < 4; i++) { snShow('digit' + i, true); snShow('scale' + i, false); snShow('eye' + i, false); snShow('eye' + (i + 4), false); snEyes[i] = false } snShow('head', false) }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movies go, an app that paints needs that memory.
const snRelease = () => { snStop(); snPlay = null; for (let i = 0; i < 4; i++) { const w = W['body' + i]; W['body' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { snSay(e) } } }
const snTick = () => {
  snTimer = null
  if (!snOn) return
  const now = Date.now()
  let wait = 62
  try {
    if (snCount % 4 === 0) snDigits(false)
    if (snPlay) { wait = snPlay.step(); snRide() } else wait = 250
  } catch (e) { snSay(e); snRelease(); snPlain(); snOn = true; wait = 250 }
  snCount++
  const late = now - snDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  snLate += ((late ? 1 : 0) - snLate) * 0.05
  if (snLate > 0.3 && snPace < 125) { snPace += 4; snLate = 0 }
  wait = Math.max(wait, snPace)
  snDue = late ? now + wait : snDue + wait
  snTimer = setTimeout(snTick, Math.max(1, snDue - Date.now()))
}
const snOver = (k, src) => { // what lies over the canvases has to be made after them
  if (W[k]) ui.deleteWidget(W[k])
  W[k] = ui.createWidget(ui.widget.IMG, { x: 0, y: 0, src: 'images/' + src, show_level: ui.show_level.ONLY_NORMAL })
}
const snOpen = () => {
  if (W.hourPreview) { snPlain(); for (let i = 0; i < 4; i++) snShow('digit' + i, false); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie
  if (snOn) return
  try {
    const was = snHue, c = []
    snHue = [-1, -1, -1, -1]
    for (let i = 0; i < 4; i++) { const n = []; for (let h = 0; h < snData.hues; h++) if (h !== was[i] && snHue.indexOf(h) < 0) n.push(h); snHue[i] = n[Math.floor(Math.random() * n.length)] }
    for (let i = 0; i < 4; i++) {
      const k = 'body' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: snData.x[i], y: snData.y[i], w: snData.w, h: snData.h, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(snCell); c.push(W[k])
    }
    for (let i = 0; i < 4; i++) { snOver('scale' + i, 'scale_0_0.png'); snStep[i] = ''; snEyes[i] = false }
    for (let i = 0; i < 8; i++) { snOver('eye' + i, 'eye.png'); snShow('eye' + i, false) }
    snOver('head', 'head_0_0.png'); snShow('head', false)
    const file = tfFile('loops/' + snData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    snPlay = createGlow(file, set, 8 + len, 0, c, Math.random)
    for (let i = 0; i < 4; i++) snShow('digit' + i, false)
  } catch (e) { snSay(e); snRelease() }
  snDigits(true); if (!snPlay) snPlain()
  snOn = true; snCount = 0; snDue = Date.now(); snTimer = setTimeout(snTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: snOpen, pause_call: snRelease })
snOpen()
