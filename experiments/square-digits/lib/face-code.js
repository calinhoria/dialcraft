// The digits live: W.glow0 .. W.glow3 (the four Canvas layers) lie over the plain digits W.digit0 .. W.digit3. Every waking begins a new show by chance, in another colour if the face has more than one. Anything that fails here leaves the plain clock.
const lgData = __DATA__, lgClock = new TfTime(), lgCell = { x: 0, y: 0, w: lgData.w, h: lgData.h }
let lgPlay = null, lgTimer = null, lgOn = false, lgDue = 0, lgCount = 0, lgLate = 0, lgPace = 0, lgHue = 0, lgBag = [], lgSide = 0, lgSeen = ['', '', '', '']
const lgSay = (e) => console.log('glow: ' + ((e && e.message) || e))
const lgPad = (n) => (n < 10 ? '0' + n : '' + n)
const lgHour = () => { if (lgClock.getFormatHour) return lgClock.getFormatHour(); return lgClock.getHours() } // 12 or 24 hours, as the watch is set
const lgBare = (on) => { if (lgData.metal || (lgData.mirror && !lgData.pairs)) for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, on) } // the metal rises out of an empty floor: the finished digits show only where a digit changed, or without the movie
const lgCover = (i) => ({ x: lgData.x[i] - (lgData.rim || 0), y: lgData.y[i] - (lgData.rim || 0), src: 'images/cover_' + (lgData.pairs ? lgHue + '_' : '') + lgSeen[i] + '.png' }), lgStars = [] // mirrors: the joints over the canvas, and small stars on mirrors that flash
const lgTwinkle = () => { // one star a picture at most begins, grows, shrinks and goes
  const half = lgData.star || 21
  let spot = lgPlay.stat.spot
  if (lgData.spots) { const i = Math.floor(Math.random() * 4), a = lgData.spots[lgSeen[i]], n = Math.floor(Math.random() * a.length / 2) * 2; spot = { i, x: a[n], y: a[n + 1] } } // or on one of the grains of the glitter
  for (let j = 0; j < lgData.stars; j++) {
    const a = lgStars[j], k = lgCount % 2 === 0 ? 1 : 0
    if (a.t < 0) { if (spot && --a.rest < 0 && lgCount % lgData.stars === j) { a.t = 0; a.x = lgData.x[spot.i] + spot.x - half; a.y = lgData.y[spot.i] + spot.y - half; a.rest = 2 + Math.floor(Math.random() * 6) } else continue } else { if (!k) continue; a.t++ }
    const w = W['star' + j]
    if (a.t > 4) { a.t = -1; w.setProperty(ui.prop.VISIBLE, false); continue }
    w.setProperty(ui.prop.MORE, { x: a.x, y: a.y, src: 'images/star_' + (a.t > 2 ? 4 - a.t : a.t) + '.png' }); if (!a.t) w.setProperty(ui.prop.VISIBLE, true)
  }
}
const lgDigits = (all) => { // the plain digits: of this time, in this colour
  const s = lgPad(lgHour()) + lgPad(lgClock.getMinutes())
  if (!all && lgData.metal && lgPlay && lgPlay.places[0].frame < lgData.metal) return // the blob still climbs: a new minute waits until it stands
  for (let i = 0; i < 4; i++) {
    if (!all && lgSeen[i] === s[i]) continue
    lgSeen[i] = s[i]; W['digit' + i].setProperty(ui.prop.MORE, { x: lgData.x[i] + (lgData.swap || lgData.mirror ? lgData.dx[i] : lgData.dx), y: lgData.y[i] + (lgData.swap || lgData.mirror ? lgData.dy[i] : lgData.dy), src: 'images/digit_' + (lgData.swap || (lgData.mirror && !lgData.pairs) ? 0 : lgHue) + (lgData.metal && !lgData.swap ? '_p' + i : '') + '_' + s[i] + '.png' })
    if (lgData.mirror) { W['cover' + i].setProperty(ui.prop.MORE, lgCover(i)); if (lgPlay && lgPlay.show(i, s[i], [i], 0, 0) && !all) lgPlay.places[i].jump = lgData.lead[i]; continue } // the joints of the new digit; its wave of light comes at once
    if (lgPlay && lgData.metal) { if (!all && !lgData.swap) W['digit' + i].setProperty(ui.prop.VISIBLE, true); lgPlay.show(i, s[i], [all || !lgData.swap ? i : i + lgData.swap], 0, all || lgData.swap ? 0 : lgPlay.set.show); continue } // every place has its own movie of a digit; swap: and a second one that paints it finished
    if (lgPlay && lgData.erupt) { lgPlay.show(i, s[i], all && i === lgSide ? [i ? 1 : 2] : [0, 3]); continue } // one of the two hour digits erupts at waking, to its outer side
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
    if (lgPlay && lgData.stars) lgTwinkle()
  } catch (e) { lgSay(e); lgRelease(); lgBare(true); for (let j = 0; j < (lgData.stars || 0); j++) W['star' + j].setProperty(ui.prop.VISIBLE, false); lgOn = true; wait = 250 } // without the movie the plain clock goes on
  const late = now - lgDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  lgLate += ((late ? 1 : 0) - lgLate) * 0.05
  if (lgLate > 0.3 && lgPace < 125) { lgPace += 4; lgLate = 0 }
  wait = Math.max(wait, lgPace)
  lgDue = late ? now + wait : lgDue + wait
  lgTimer = setTimeout(lgTick, Math.max(1, lgDue - Date.now()))
}
const lgOpen = () => {
  if (W.hourPreview) { if (lgData.mirror) { for (let i = 0; i < 4; i++) W['cover' + i].setProperty(ui.prop.VISIBLE, false); for (let j = 0; j < lgData.stars; j++) W['star' + j].setProperty(ui.prop.VISIBLE, false) } for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, false); W.hourPreview.setProperty(ui.prop.VISIBLE, true); W.minutePreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, still pictures show instead
  if (lgOn) return
  try {
    lgSide = Math.floor(Math.random() * (lgData.erupt ? 2 : 3)); lgNext(); lgBare(false); lgDigits(true)
    const c = [], over = lgData.cover && !W.glow0, fresh = lgData.mirror && !W.glow0
    for (let i = 0; i < 4; i++) {
      const k = 'glow' + i
      if (!W[k]) W[k] = ui.createWidget(ui.widget.CANVAS, { x: lgData.x[i], y: lgData.y[i], w: lgData.w, h: lgData.h, show_level: ui.show_level.ONLY_NORMAL })
      W[k].clear(lgCell); c.push(W[k])
    }
    if (over) { if (W.cover) ui.deleteWidget(W.cover); W.cover = ui.createWidget(ui.widget.IMG, { x: 0, y: 0, src: 'images/' + lgData.cover, show_level: ui.show_level.ONLY_NORMAL }) } // what lies over the canvases has to be made after them
    if (fresh) { // the same for the joints and the stars
      const put = (k, o) => { if (W[k]) ui.deleteWidget(W[k]); o.show_level = ui.show_level.ONLY_NORMAL; W[k] = ui.createWidget(ui.widget.IMG, o) }
      for (let i = 0; i < 4; i++) put('cover' + i, lgCover(i))
      for (let j = 0; j < lgData.stars; j++) { put('star' + j, { x: 0, y: 0, src: 'images/star_0.png' }); W['star' + j].setProperty(ui.prop.VISIBLE, false); lgStars[j] = { t: -1, rest: 2 + j * 3, x: 0, y: 0 } }
    }
    if (lgData.live) lgPlay = createWindows(lgData.live, [lgData.w, lgData.h], c, Math.random)
    else { const file = tfFile('loops/' + lgData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    lgPlay = createGlow(file, set, 8 + len, lgHue, c, Math.random) }
    lgDigits(true)
  } catch (e) { lgSay(e); lgRelease(); lgBare(true) }
  lgOn = true; lgCount = 0; lgDue = Date.now(); lgTimer = setTimeout(lgTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: lgOpen, pause_call: lgRelease })
lgOpen()
