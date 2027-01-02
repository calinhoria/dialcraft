// Balloon digits. The four Canvas layers W.sky0 .. W.sky3 show the balloons, W.digit0 .. W.digit3 are still balloons that stand in if the movie cannot be read. Every waking: other colours, other balloons printed, another small show.
const blData = __DATA__, blClock = new TfTime(), blSeen = ['', '', '', ''], blHue = [-1, -1, -1, -1], blFx = []
let blPlay = null, blTimer = null, blOn = false, blDue = 0, blCount = 0, blLate = 0, blPace = 0, blShow = -1
const blSay = (e) => console.log('balloons: ' + ((e && e.message) || e))
const blPad = (n) => (n < 10 ? '0' + n : '' + n)
const blHour = () => { if (blClock.getFormatHour) return blClock.getFormatHour(); return blClock.getHours() } // 12 or 24 hours, as the watch is set
const blAny = (n) => Math.floor(Math.random() * n)
const blStill = (on) => { for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, on) }
const blText = () => blPad(blHour()) + blPad(blClock.getMinutes())
/** A colour for place i: none that another balloon has, not the one this place had, and not red beside pink. */
const blColour = (i) => {
  const a = []
  for (let h = 0; h < blData.hues; h++) { let ok = h !== blHue[i]; for (let j = 0; j < 4; j++) if (j !== i && (blHue[j] === h || (h === blData.red && blHue[j] === blData.pink) || (h === blData.pink && blHue[j] === blData.red))) ok = false; if (ok) a.push(h) }
  return a[blAny(a.length)]
}
// ---- the small shows: ten little pictures over the balloons, moved by the code
const blHide = (a, w) => { a.on = false; w.setProperty(ui.prop.VISIBLE, false) }
const blPut = (j, src, w, h, x, y, vx, vy, g, wait, kind) => { const a = blFx[j]; a.src = src; a.w = w; a.h = h; a.x = x; a.y = y; a.vx = vx; a.vy = vy; a.g = g; a.wait = wait; a.kind = kind; a.age = 0; a.ph = Math.random() * 6; a.on = true; a.seen = false }
const blBurst = (from, n, x, y, up) => { for (let k = 0; k < n; k++) blPut(from + k, 'confetti_' + ((from + k) % blData.confetti) + '_0', 14, 14, x, y, (Math.random() - 0.5) * 15, -up * (0.6 + Math.random() * 0.45), 1.25, k >> 2, 0) }
const blParty = () => { // another one than last time
  blShow = blShow < 0 ? blAny(3) : (blShow + 1 + blAny(2)) % 3
  if (blShow === 0) { blBurst(0, 5, blData.gifts[0], blData.gifts[1], 27); blBurst(5, 5, blData.gifts[2], blData.gifts[1], 27) } // the gifts throw confetti
  if (blShow === 1) for (let k = 0, s = blAny(5); k < 4; k++) blPut(k, 'mini_' + ((s + k) % blData.minis), 34, 76, [18, 200, 384, 196][k], 520, 0, -(14 + Math.random() * 3), 0, [0, 3, 6, 11][k], 1) // little balloons got away
  if (blShow === 2) for (let k = 0; k < 8; k++) { const i = k & 3, s = blData.spots[blSeen[i]], n = blAny(s.length / 2) * 2; blPut(k, 'star_0', 27, 27, blData.left[i] + s[n] - 13, blData.top[i] + s[n + 1] - 13, 0, 0, 0, k * 4 + blAny(3), 2) } // the balloons sparkle
}
const blMove = () => {
  for (let j = 0; j < blFx.length; j++) {
    const a = blFx[j], w = W['fx' + j]
    if (!a.on) continue
    if (a.wait > 0) { a.wait--; continue }
    a.age++
    if (a.kind === 0) { a.vy = Math.min(a.vy + a.g, 10); a.vx *= 0.97; a.x += a.vx + Math.sin(a.age * 0.5 + a.ph) * 1.2; a.y += a.vy } else if (a.kind === 1) { a.y += a.vy; a.x += Math.sin(a.age * 0.17 + a.ph) * 0.9 }
    if (a.y > 520 || a.y < -a.h || (a.kind === 2 && a.age > 9)) { blHide(a, w); continue }
    if (a.kind === 0 && a.seen && ((j ^ blCount) & 1)) continue // confetti moves by turns: half of it in every picture
    const src = a.kind === 0 ? a.src.slice(0, -1) + (((a.age >> 1) + j) % 3) : a.kind === 2 ? 'star_' + [0, 1, 2, 2, 2, 1, 1, 0, 0][a.age - 1] : a.src
    w.setProperty(ui.prop.MORE, { x: Math.round(a.x), y: Math.round(a.y), w: a.w, h: a.h, src: 'images/' + src + '.png' })
    if (!a.seen) { a.seen = true; w.setProperty(ui.prop.VISIBLE, true) }
  }
}
/** Balloons of this time. all: at waking, every one comes up; otherwise only those whose digit has changed. */
const blDigits = (all) => {
  const s = blText()
  let n = 0, turn = 0
  for (let i = 0; i < 4; i++) if (blSeen[i] !== s[i]) n++
  if (n === 4) all = true // a new hour like 10:00: as at waking
  for (let i = 0; i < 4; i++) {
    if (!all && blSeen[i] === s[i]) continue
    blSeen[i] = s[i]
    W['digit' + i].setProperty(ui.prop.MORE, { x: blData.x[i], y: blData.y[i], src: 'images/digit_p' + i + '_' + s[i] + '.png' })
    if (!blPlay) continue
    blHue[i] = blColour(i)
    const printed = all ? blData.prints[i] : Math.random() < 0.5
    blPlay.show(i, s[i], blHue[i] * 2 + (printed ? 1 : 0), all, all ? 0 : 13 * turn++) // one after the other: two that rise together are too much work
    if (!all && blFx.length) { blBurst((i & 1) * 5, 5, blData.left[i] + 73, blData.top[i] + 80, 9) } // the old balloon goes off in confetti
  }
}
const blStop = () => { blOn = false; if (blTimer) clearTimeout(blTimer); blTimer = null }
// Out of view (screen off, an app open) the face holds nothing: the canvases and the movies go, an app that paints needs that memory.
const blRelease = () => { blStop(); blPlay = null; for (let i = 0; i < 4; i++) { const w = W['sky' + i]; W['sky' + i] = null; if (w) try { ui.deleteWidget(w) } catch (e) { blSay(e) } } }
const blQuiet = () => { for (let j = 0; j < blFx.length; j++) blHide(blFx[j], W['fx' + j]) }
const blTick = () => {
  blTimer = null
  if (!blOn) return
  const now = Date.now()
  let wait = 250
  try {
    if (blCount++ % 4 === 0) blDigits(false)
    if (blPlay) { wait = blPlay.step(); if (blCount === blData.party) blParty(); blMove() }
  } catch (e) { blSay(e); blRelease(); blQuiet(); blStill(true); blOn = true; wait = 250 } // without the movie the still balloons go on
  const late = now - blDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  blLate += ((late ? 1 : 0) - blLate) * 0.05
  if (blLate > 0.3 && blPace < 125) { blPace += 4; blLate = 0 }
  wait = Math.max(wait, blPace)
  blDue = late ? now + wait : blDue + wait
  blTimer = setTimeout(blTick, Math.max(1, blDue - Date.now()))
}
const blOpen = () => {
  if (W.hourPreview) { blStill(false); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, still balloons show instead
  if (blOn) return
  try {
    const c = [], sizes = []
    blStill(false)
    for (let i = 0; i < 4; i++) {
      const k = 'sky' + i
      if (W[k]) ui.deleteWidget(W[k])
      W[k] = ui.createWidget(ui.widget.CANVAS, { x: blData.x[i], y: blData.y[i], w: blData.w, h: blData.h[i], show_level: ui.show_level.ONLY_NORMAL })
      c.push(W[k]); sizes.push([blData.w, blData.h[i]])
    }
    for (let j = 0; j < blData.fx; j++) { const k = 'fx' + j; if (W[k]) ui.deleteWidget(W[k]); W[k] = ui.createWidget(ui.widget.IMG, { x: 0, y: 0, w: 27, h: 27, src: 'images/star_0.png', show_level: ui.show_level.ONLY_NORMAL }); blFx[j] = {}; blHide(blFx[j], W[k]) } // what lies over the canvases has to be made after them
    const file = tfFile('loops/balloons.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    blPlay = createBalloons(file, set, 8 + len, c, sizes)
    const a = blAny(4), b = (a + 1 + blAny(3)) % 4, more = blAny(3) === 0 ? blAny(4) : a; blData.prints = [0, 1, 2, 3].map((i) => i === a || i === b || i === more) // two balloons printed, sometimes three
    blDigits(true)
  } catch (e) { blSay(e); blRelease(); blStill(true); blDigits(true) }
  blOn = true; blCount = 0; blDue = Date.now(); blTimer = setTimeout(blTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: blOpen, pause_call: blRelease })
blOpen()
