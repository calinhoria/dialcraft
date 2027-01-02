// Tide Pools. From below: the beach, W.water0 .. 3 (small pictures of real water), W.fish0 .. 3 (canvases), W.sand0 .. 3 (the digits: sand with a groove through which the water shows), the date.
const tpTime = new CTime(), tpData = __DATA__, tpWatch = typeof tpTime.getFormatHour === 'function'
let tpFilm = null, tpTimer = null, tpOn = false, tpDue = 0, tpLate = 0, tpPace = 0, tpN = 0, tpShown = ['', '', '', '']
const tpSay = (e) => console.log('pools: ' + ((e && e.message) || e))
const tpDelete = (w) => { if (w) try { ui.deleteWidget(w) } catch (e) { tpSay(e) } }
const tpFishGo = () => { tpFilm = null; for (let i = 0; i < 4; i++) { const w = W['fish' + i]; W['fish' + i] = null; tpDelete(w) } }
const tpWave = (i) => tpData.water[((tpN >> 1) + i * tpData.apart) % tpData.water.length]
// The orange fish swims out of a digit, under the sand, and comes up in the digit beside it: both play movies of the same length, in step with one beat. The minutes are a little ahead of the hours.
let tpBeat = 0, tpHaste = 0
const tpSwim = (i) => tpFilm.show(i, 'ab'[i & 1] + tpShown[i], 0)
const tpBehind = (i) => {
  const p = tpFilm.places[i], s = tpFilm.set, g = s.digits[p.digit]
  if (!g) return 0
  const a = s.n[g.arrive], all = s.n[g.next[0]]
  return (tpBeat + (i > 1 ? 40 : 0) - (p.branch === g.arrive ? p.frame : p.frame + a) + all * 2) % all
}
const tpPlay = () => {
  let wait = 62, extra = true
  if (tpHaste > 0) tpHaste--
  for (let i = 0; i < 4; i++) { // a digit that has just come hurries or dawdles until it is in step again
    const b = tpBehind(i)
    if (b > 96 && tpN % 2) continue
    wait = tpFilm.step(i, i + 1)
    if (b > 0 && b <= 96 && extra) { tpFilm.step(i, i + 1); extra = false; tpHaste = 2 } // one digit at a time
  }
  tpBeat++
  return wait
}
const tpDigits = () => {
  const h = tpWatch ? tpTime.getFormatHour() : tpTime.getHours(), m = tpTime.getMinutes(), s = (h < 10 ? '0' : '') + h + (m < 10 ? '0' : '') + m, fresh = []
  for (let i = 0; i < 4; i++) if (tpShown[i] !== s[i]) { tpShown[i] = s[i]; W['sand' + i].setProperty(ui.prop.SRC, tpData.sand[+s[i]]); fresh.push(i) }
  if (tpFilm && fresh.length) try { fresh.forEach(tpSwim) } catch (e) { tpSay(e); tpFishGo() }
}
const tpStop = () => { tpOn = false; if (tpTimer) clearTimeout(tpTimer); tpTimer = null }
// Out of view (screen off, an app open) the face holds nothing: canvases, movie and water go, an app that paints needs that memory.
const tpRelease = () => { tpStop(); tpFishGo(); for (let i = 0; i < 4; i++) { const w = W['water' + i]; W['water' + i] = null; tpDelete(w) } }
const tpTick = () => {
  tpTimer = null
  if (!tpOn) return
  const now = Date.now()
  let wait = 62
  if (tpN % 8 === 0) tpDigits()
  for (let i = 0; i < 4; i++) if ((i === 0 || i === 3) === (tpN % 2 === 0) && W['water' + i]) W['water' + i].setProperty(ui.prop.SRC, tpWave(i)) // two places now, two in the next picture
  if (tpFilm) try { wait = tpPlay() } catch (e) { tpSay(e); tpFishGo() }
  tpN++
  const late = now - tpDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  if (!tpHaste) tpLate += ((late ? 1 : 0) - tpLate) * 0.05 // the extra work of a digit that hurries says nothing about the watch
  if (tpLate > 0.3 && tpPace < 125) { tpPace = Math.max(tpPace, 62) + 4; tpLate = 0 }
  wait = Math.max(wait, tpPace)
  tpDue = late ? now + wait : tpDue + wait
  tpTimer = setTimeout(tpTick, Math.max(1, tpDue - Date.now()))
}
const tpOpen = () => {
  tpDigits()
  if (W.fishPreview) { W.fishPreview.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movie, this layer shows fish instead
  if (tpFilm) return
  let fresh = false
  try {
    for (let i = 0; i < 4; i++) if (!W['water' + i]) { W['water' + i] = ui.createWidget(ui.widget.IMG, { x: tpData.pool[i][0], y: tpData.pool[i][1], src: tpWave(i), show_level: ui.show_level.ONLY_NORMAL }); fresh = true }
  } catch (e) { tpSay(e) }
  try {
    const places = []
    for (let i = 0; i < 4; i++) {
      const k = 'fish' + i
      if (!W[k]) { W[k] = ui.createWidget(ui.widget.CANVAS, { x: tpData.pool[i][0], y: tpData.pool[i][1], w: tpData.size[0], h: tpData.size[1], show_level: ui.show_level.ONLY_NORMAL }); fresh = true }
      W[k].clear({ x: 0, y: 0, w: tpData.size[0], h: tpData.size[1] }); places.push({ x: 0, y: 0, c: W[k] })
    }
    const file = tfFile('loops/fish.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len))
    tpFilm = createDigits(file, set, 8 + len, null, places, Math.random)
    tpBeat = 0
    for (let i = 0; i < 4; i++) tpSwim(i)
  } catch (e) { tpSay(e); tpFishGo() }
  if (!fresh) return // new widgets lie on top of everything: sand and date are laid over them again, and only then the old ones go
  for (let i = 0; i < 4; i++) { const k = 'sand' + i, old = W[k]; W[k] = ui.createWidget(ui.widget.IMG, { x: tpData.at[i][0], y: tpData.at[i][1], src: tpData.sand[+tpShown[i]], show_level: ui.show_level.ONLY_NORMAL }); tpDelete(old) }
  let old = W.week; W.week = ui.createWidget(ui.widget.IMG_WEEK, { ...tpData.week, show_level: ui.show_level.ONLY_NORMAL }); tpDelete(old)
  old = W.day; W.day = ui.createWidget(ui.widget.IMG_DATE, { ...tpData.day, day_align: ui.align.LEFT, show_level: ui.show_level.ONLY_NORMAL }); tpDelete(old)
}
const tpStart = () => { if (tpOn) return; tpOn = true; tpDue = Date.now(); tpTimer = setTimeout(tpTick, 1) }
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { tpOpen(); tpStart() }, pause_call: tpRelease })
tpOpen()
tpStart()
