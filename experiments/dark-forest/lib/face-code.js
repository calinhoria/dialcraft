// Dark Forest. From below: W.scene (the forest as a still picture: night, or for a moment lit), W.hour and W.minute (black card with the digits cut out, drawn by the watch itself), the date.
// Above them, made here and only while the face is seen: four canvases, and the trees in front and the card once more, so that what the canvases show stays behind trees and inside the digits.
// If anything fails these go, and the still forest with the time remains.
const dfTime = new DfTime(), dfData = __DATA__, dfX = [40, 216, 40, 216], dfY = [26, 26, 282, 282], dfStep = 62
const dfRect = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, dfHole = { x: 0, y: 0, w: 0, h: 0 }, dfCell = { x: 0, y: 0, w: 176, h: 206 }, dfBlack = { x1: 0, y1: 0, x2: 175, y2: 205, color: 0 }
let dfFilm = null, dfTop = null, dfRun = [null, null, null, null], dfStorm = null, dfSwap = null, dfTimer = null, dfOn = false, dfDue = 0, dfLate = 0, dfPace = 0
let dfNext = 0, dfStormAt = 0, dfTurn = 0, dfLast = '', dfFirst = false, dfFlashed = false, dfSeen = '', dfScene = 'night', dfDay = 0
const dfSay = (e) => console.log('forest: ' + ((e && e.message) || e))
const dfDelete = (w) => { if (w) try { ui.deleteWidget(w) } catch (e) { dfSay(e) } }
const dfAny = (a) => a[Math.floor(Math.random() * a.length)], dfFrom = (a, b) => a + Math.random() * (b - a)
const dfLight = (name) => { if (dfScene === name) return; dfScene = name; W.scene.setProperty(ui.prop.MORE, { x: 40, y: 26, src: 'images/scene_' + name + '.png' }) }
// ---- the time as the watch shows it, four digits
const dfDigits = () => { const h = dfTime.getFormatHour ? dfTime.getFormatHour() : dfTime.getHours(), m = dfTime.getMinutes(); return '' + Math.floor(h / 10) + h % 10 + Math.floor(m / 10) + m % 10 }
const dfChanging = () => { // the places that are different in the next minute
  const t = dfDigits(), h = dfTime.getHours(), m = dfTime.getMinutes()
  if (m % 10 < 9) return [3]
  if (m < 59) return [2, 3]
  if (h === 12) return [0, 1, 2, 3] // 13 or 01
  const twelve = +t.slice(0, 2) !== h, n = (h + 1) % 24, s = twelve ? n % 12 || 12 : n, o = [2, 3]
  if (Math.floor(s / 10) !== +t[0]) o.push(0)
  if (s % 10 !== +t[1]) o.push(1)
  return o
}
const dfSetTurn = () => { // when to begin with the next minute. Date.now() counts whole minutes as the clock does; where it does not, the seconds of the clock say how far off it is
  const n = Date.now(), at = n % 60000, off = (((at - dfTime.getSeconds() * 1000) % 60000) + 60000) % 60000, edge = off < 1100 || off > 59900 ? 0 : off - 1000
  let wait = (((edge - at) % 60000) + 60000) % 60000
  if (wait < 1) wait = 60000
  dfTurn = n + (wait > 5 * dfStep ? wait - 4 * dfStep : wait + 30) // just awake and the minute is nearly over: then right after it
}
// ---- movies: ready rectangles of five bytes, x1 y1 x2 y2 colour, moved by dx, dy and kept inside the cell
const dfOpenFilm = () => {
  const file = dfFile('loops/dark.bin'), len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len)), total = set.n[0] + 1, at = 8 + len
  return { file, ev: set.ev, keep: {}, col: new Uint32Array(file.read(new ArrayBuffer(1024), at, 1024)), offs: new Uint32Array(file.read(new ArrayBuffer((total + 1) * 4), at + 1024, (total + 1) * 4)), data: at + 1024 + (total + 1) * 4 }
}
const dfMovie = (name) => {
  const f = dfFilm
  if (!f.keep[name]) { const e = f.ev[name], from = f.offs[e[0]], size = f.offs[e[0] + e[1]] - from; f.keep[name] = { name, first: e[0], n: e[1], from, bytes: new Uint8Array(f.file.read(new ArrayBuffer(size), f.data + from, size)) } }
  return f.keep[name]
}
const dfPaint = (i, r) => {
  const m = r.m, D = m.bytes, c = dfTop.c[i], col = dfFilm.col, p = dfRect, h = dfHole, dx = r.dx, dy = r.dy
  let q = dfFilm.offs[m.first + r.k] - m.from
  const end = q + 2 + (D[q] + D[q + 1] * 256) * 5
  for (q += 2; q < end; q += 5) {
    let a = D[q] + dx, b = D[q + 1] + dy, x = D[q + 2] + dx, y = D[q + 3] + dy
    if (a < 0) a = 0
    if (b < 0) b = 0
    if (x > 175) x = 175
    if (y > 205) y = 205
    if (x < a || y < b) continue
    if (D[q + 4] === 255) { h.x = a; h.y = b; h.w = x - a + 1; h.h = y - b + 1; c.clear(h) } else { p.x1 = a; p.y1 = b; p.x2 = x; p.y2 = y; p.color = col[D[q + 4]]; c.drawRect(p) }
  }
}
// ---- one movie at a place. hold: the last picture stays until dfEnd. over: it lies on top of trees and card (claws)
const dfCover = (i, on) => { const t = dfTop; if (t.on[i] === on) return; t.on[i] = on; t.tree[i].setProperty(ui.prop.VISIBLE, on); t.card[i].setProperty(ui.prop.VISIBLE, on) }
const dfCard = (i, glass) => { const src = 'images/' + (glass ? 'glass_' : 'window_') + dfSeen[i] + '.png'; if (dfTop.src[i] === src) return; dfTop.src[i] = src; dfTop.card[i].setProperty(ui.prop.MORE, { x: dfX[i], y: dfY[i], src }) }
const dfEnd = (i) => { const r = dfRun[i]; if (!r) return; dfRun[i] = null; dfTop.c[i].clear(dfCell); dfCover(i, true); if (r.glass) dfTop.tree[i].setProperty(ui.prop.VISIBLE, true); dfCard(i, false); if (!dfStorm && !dfRun.some((q) => q && q.m === r.m)) delete dfFilm.keep[r.m.name] }
const dfBegin = (i, name, o) => { dfEnd(i); const m = dfMovie(name); dfTop.c[i].clear(dfCell); if (o && o.over) dfCover(i, false); if (o && o.glass) { dfCard(i, true); dfTop.tree[i].setProperty(ui.prop.VISIBLE, false) } dfRun[i] = { m, k: 0, dx: (o && o.dx) || 0, dy: (o && o.dy) || 0, hold: !!(o && o.hold), glass: !!(o && o.glass), fast: !!(o && o.fast) } }
const dfPlay = () => { for (let i = 0; i < 4; i++) { const r = dfRun[i]; if (!r) continue; if (r.k < r.m.n) { dfPaint(i, r); r.k++; if (r.fast && r.k % 3 === 2 && r.k < r.m.n) { dfPaint(i, r); r.k++ } } else if (!r.hold) dfEnd(i) } }
// ---- shows. Nobody looks at a watch for longer than about five seconds: with every waking one whole show runs at once, drawn by lot, and is over before the arm goes down
const dfSpot = (i) => dfData.spots[i + dfSeen[i]]
const dfMix = (a) => { const o = a.slice(); for (let i = o.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)), t = o[i]; o[i] = o[j]; o[j] = t } return o }
const dfBody = (i) => { const w = dfSpot(i).fig.who; return w.length < 2 ? w[0] : Math.random() < 0.65 ? 'beast' : 'tall' }
const dfPlan = (len) => {
  const P = { len, k: 0, at: {}, need: {} }, on = (k, f) => { (P.at[k] = P.at[k] || []).push(f) }
  P.play = (k, i, name, o) => { P.need[name] = 1; on(k, () => dfBegin(i, name, o)) }
  P.sky = (k, name) => on(k, () => dfLight(name))
  P.end = (k, places) => on(k, () => places.forEach(dfEnd))
  P.flicker = (k) => { P.sky(k, 'far1'); P.sky(k + 2, 'far2'); P.sky(k + 3, 'night') }
  P.body = (k, i, who, near) => { const g = dfSpot(i).fig[who], n = near ? 2 : 0; P.play(k, i, who + (near ? '_near' : '_far'), { dx: g[n], dy: g[n + 1], hold: true }) }
  P.strike = (k, bolts, who) => { // the whole forest in bright light: bolts, and far away someone: [place, who]
    for (const i of bolts) { const b = dfSpot(i).bolt; P.play(k - 1, i, b[0], { dx: b[1], hold: true }) }
    for (const w of who) P.body(k, w[0], w[1], false)
    P.sky(k, 'lit'); P.end(k + 4, bolts.concat(who.map((w) => w[0]))); P.sky(k + 4, 'glow2'); P.sky(k + 6, 'glow3'); P.sky(k + 8, 'night')
  }
  P.near = (k, who) => { // half light, half a second: now they stand right in front
    who.forEach((w, n) => P.body(n > 1 ? k : k - 1, w[0], w[1], true))
    P.sky(k, 'weak'); P.end(k + 8, who.map((w) => w[0])); P.sky(k + 8, 'glow1'); P.sky(k + 10, 'glow2'); P.sky(k + 12, 'glow3'); P.sky(k + 14, 'night')
  }
  P.eyes = (k, i, big) => { const all = dfSpot(i).eyes, l = all.filter((e) => e[0] === 'y15' || e[0] === 'r14'), e = dfAny(big && l.length ? l : all); P.play(k, i, e[0], { dx: e[1], dy: e[2] }) }
  P.stare = (k, i, who) => { const g = dfSpot(i).fig[who]; if (who === 'beast') P.play(k, i, 'stare', { dx: g[0], dy: g[1] + dfData.head }) }
  return P
}
const dfAll = [0, 1, 2, 3]
const dfShows = {
  hunt: () => { // a bolt, someone far away, the light runs around the digits, eyes, and there it stands
    const P = dfPlan(68), b = dfAny(dfAll), f = dfAny(dfAll.filter((i) => i !== b)), who = dfBody(f), ring = [0, 1, 3, 2], a = ring.indexOf(b)
    P.flicker(0); P.strike(6, [b], [[f, who]])
    for (let n = 0; n < 4; n++) { const i = ring[(a + n) % 4]; P.play(15 + n * 5, i, 'run' + dfSeen[i], { glass: true }) }
    P.stare(39, f, who); P.near(53, [[f, who]]); return P
  },
  watchers: () => { // eyes open in every digit. In the flash they are gone, and two stand there
    const P = dfPlan(66), o = dfMix(dfAll), w = [[o[0], dfBody(o[0])], [o[1], dfBody(o[1])]]
    o.forEach((i, n) => P.eyes(n * 4, i, true))
    P.end(37, dfAll); P.strike(38, [o[2]], w); P.stare(48, o[0], w[0][1]); P.stare(50, o[1], w[1][1]); return P
  },
  claws: () => { // hands close around three digits, and in the fourth stands who they belong to
    const P = dfPlan(72), o = dfMix(dfAll.filter((i) => dfSpot(i).claws.length)), h = o.slice(0, 3), r = dfAny(dfAll.filter((i) => h.indexOf(i) < 0))
    h.forEach((i, n) => { const e = dfAny(dfSpot(i).claws); P.play(n, i, 'claw_' + e[0], { dx: e[1], dy: e[2], over: true }) })
    P.flicker(20); P.near(38, [[r, dfBody(r)]]); return P
  },
  walker: () => { // it walks through the lower digits, something looks down at it, and then it is above
    const P = dfPlan(74), u = dfMix([0, 1])
    P.flicker(0); P.play(1, 2, 'walk2', { fast: true }); P.play(1, 3, 'walk3', { fast: true }); P.eyes(14, u[1], true); P.near(60, [[u[0], dfBody(u[0])]]); return P
  },
  peekers: () => { // heads look around the edge, one digit after the other, until the bolt strikes
    const P = dfPlan(66), o = dfMix(dfAll)
    o.slice(0, 3).forEach((i, n) => { const e = dfSpot(i).peek; if (e.length) { const q = dfAny(e); P.play(n * 8, i, q[0], { dx: q[1], dy: q[2] }) } else P.eyes(n * 8, i, true) })
    P.end(54, dfAll); P.strike(55, [o[3]], [[o[1], dfBody(o[1])]]); return P
  },
  storm: () => { // bolt after bolt, and the light runs around all digits at once
    const P = dfPlan(62), o = dfMix(dfAll)
    P.strike(2, [o[0]], []); P.strike(20, [o[1]], [[o[2], dfBody(o[2])]]); P.strike(38, [o[3], o[2]], [])
    dfAll.forEach((i, n) => P.play(47 + n, i, 'run' + dfSeen[i], { glass: true })); return P
  },
  closer: () => { // with every flash there are more of them, and they are nearer
    const P = dfPlan(60), o = dfMix(dfAll), w = o.map((i) => [i, dfBody(i)])
    P.strike(3, [], [w[0]]); P.strike(19, [], [w[1], w[2]])
    w.forEach((q, n) => P.stare(28 + n, q[0], q[1])); P.near(44, w); return P
  },
}
const dfFlash = () => { const P = dfPlan(11), o = dfMix(dfAll); P.strike(2, [o[0]], [[o[1], dfBody(o[1])]]); return P } // all there is time for before a new minute
const dfNames = Object.keys(dfShows); let dfBag = []
const dfKin = { watchers: 'eyes', claws: 'claw', walker: 'walk', peekers: 'peek' } // not the same again right after its show
const dfLong = (len) => len * Math.max(dfStep, dfPace) + 300
const dfShow = (left) => { // every show comes once before one comes again, in an order by lot
  if (!dfBag.length) { dfBag = dfMix(dfNames); if (dfBag[0] === dfLast) dfBag.push(dfBag.shift()) }
  if (!dfFirst && dfKin[dfBag[0]] === dfLast) return false
  const P = dfShows[dfBag[0]]()
  if (left < dfLong(P.len)) return false
  dfLast = dfBag.shift(); dfStorm = P; dfFirst = false
  for (const n in P.need) dfMovie(n)
  return true
}
const dfStormStep = () => {
  const s = dfStorm, f = s.at[s.k]
  if (f) for (const g of f) g()
  if (++s.k > s.len) { dfCalm(); for (const n in dfFilm.keep) delete dfFilm.keep[n]; dfNext = dfFirst ? dfTurn + 1500 : Date.now() + dfFrom(3000, 6000); dfStormAt = Date.now() + dfFrom(12000, 20000) }
}
const dfCalm = () => { dfStorm = null; for (let i = 0; i < 4; i++) dfEnd(i); dfLight('night') }
// ---- what comes next. Nothing starts at a place whose digit changes before it would be over
const dfFree = (name, left, soon) => [0, 1, 2, 3].filter((i) => !dfRun[i] && (soon.indexOf(i) < 0 || dfFilm.ev[name][1] * dfStep + 400 < left))
const dfQuiet = (left, soon) => { const k = dfAny(['mist', 'sway']), p = dfFree(k + 0, left, soon); if (p.length) { const i = dfAny(p); dfBegin(i, k + i) } return p.length ? k : '' }
const dfMake = {
  eyes: (left, soon) => { const p = dfFree('y15', left, soon); if (!p.length) return false; const i = dfAny(p), e = dfAny(dfSpot(i).eyes); dfBegin(i, e[0], { dx: e[1], dy: e[2] }); return true },
  peek: (left, soon) => { const p = dfFree('pd', left, soon).filter((i) => dfSpot(i).peek.length); if (!p.length) return false; const i = dfAny(p), e = dfAny(dfSpot(i).peek); dfBegin(i, e[0], { dx: e[1], dy: e[2] }); return true },
  claw: (left, soon) => { const p = dfFree('claw_d', left, soon).filter((i) => dfSpot(i).claws.length); if (!p.length) return false; const i = dfAny(p), e = dfAny(dfSpot(i).claws); dfBegin(i, 'claw_' + e[0], { dx: e[1], dy: e[2], over: true }); return true },
  walk: (left, soon) => { if (dfFree('walk2', left, soon).filter((i) => i > 1).length < 2) return false; dfBegin(2, 'walk2'); dfBegin(3, 'walk3'); return true },
  mist: (left, soon) => { const p = dfFree('mist0', left, soon); if (!p.length) return false; const i = dfAny(p); dfBegin(i, 'mist' + i); return true },
  sway: (left, soon) => { const p = dfFree('sway0', left, soon); if (!p.length) return false; const i = dfAny(p); dfBegin(i, 'sway' + i); return true },
}
const dfOdds = ['eyes', 'eyes', 'eyes', 'eyes', 'eyes', 'peek', 'peek', 'peek', 'claw', 'claw', 'claw', 'mist', 'mist', 'sway', 'walk', 'walk']
const dfChoose = (now) => {
  const left = dfTurn - now, soon = dfChanging()
  if (dfFirst) { // just woken: a whole show, or when the minute is nearly over one flash, and the show right after the new digit
    if (dfShow(left)) return
    if (left > dfLong(11) && !dfFlashed) { dfFlashed = true; dfStorm = dfFlash(); for (const n in dfStorm.need) dfMovie(n); return }
    dfNext = dfTurn + 1500; return
  }
  if (now >= dfStormAt && dfShow(left)) return
  let odds = dfOdds.filter((k) => k !== dfLast && k !== dfKin[dfLast])
  while (odds.length) {
    const k = dfAny(odds)
    if (!dfMake[k](left, soon)) { odds = odds.filter((q) => q !== k); continue }
    dfLast = k
    if ((k === 'eyes' || k === 'peek' || k === 'claw') && Math.random() < 0.35) dfQuiet(left, soon)
    return
  }
  dfNext = Math.min(now + 2500, dfTurn + 1500)
}
// ---- a new minute: the forest in the changing digits goes dark, the watch puts the new digit there, its line and then the forest come out of the dark
const dfSwapStep = (now) => {
  const s = dfSwap, all = (f) => { for (const i of s.p) f(i) }
  if (s.k === 0) { if (dfStorm) dfCalm(); all((i) => { dfBegin(i, 'dim' + i + 'out', { hold: true }) }) }
  if (s.k === 2) { all((i) => { dfEnd(i); dfCover(i, false); dfTop.c[i].drawRect(dfBlack) }); s.black = now }
  if (s.k >= 2 && !s.seen) { const t = dfDigits(); if (t !== dfSeen || now - s.black > 1800) { s.seen = s.k; if (t !== dfSeen) { dfSeen = t; for (let i = 0; i < 4; i++) if (s.p.indexOf(i) < 0 && !dfRun[i]) dfCard(i, false) } } }
  if (s.seen && s.k === s.seen + 2) all((i) => { dfCard(i, false); dfCover(i, true); dfRun[i] = { m: dfMovie('dim' + i + 'in'), k: 0, dx: 0, dy: 0, hold: false } })
  if (s.seen && s.k > s.seen + 2 && !s.p.some((i) => dfRun[i])) { dfSwap = null; dfSetTurn(); dfNext = dfFirst ? now + 130 : Math.max(dfNext, now + 900) }
  s.k++
}
const dfBusy = () => !!(dfStorm || dfSwap || dfRun[0] || dfRun[1] || dfRun[2] || dfRun[3])
const dfWork = (now) => {
  if (!dfSwap) {
    const t = dfDigits()
    if (t !== dfSeen) { dfCalm(); dfSwap = { p: [0, 1, 2, 3].filter((i) => t[i] !== dfSeen[i]), k: 2 } } // the clock was set, or the turn was missed
    else if (now >= dfTurn - 8) dfSwap = { p: dfChanging(), k: 0 }
  }
  const was = dfBusy()
  if (dfSwap) dfSwapStep(now)
  if (dfStorm) dfStormStep()
  if (!dfBusy() && now >= dfNext) dfChoose(now)
  dfPlay()
  if (was && !dfBusy() && !dfFirst) dfNext = Math.max(dfNext, now + dfFrom(3000, 6000))
}
const dfTick = () => {
  dfTimer = null
  if (!dfOn || !dfTop) return
  const now = Date.now(), still = !dfBusy()
  try { dfWork(now) } catch (e) { dfSay(e); dfRelease(); return }
  if (!dfBusy()) { dfDue = Math.max(now + 20, Math.min(dfNext, dfTurn)); dfTimer = setTimeout(dfTick, Math.max(1, dfDue - Date.now())); return } // nothing to draw: sleep until something happens
  const late = !still && now - dfDue > 12 // an even pace: nothing is rushed to catch up, and a watch that is always late gets a slower rhythm
  dfLate += ((late ? 1 : 0) - dfLate) * 0.05
  if (dfLate > 0.3 && dfPace < 125) { dfPace = Math.max(dfPace, dfStep) + 4; dfLate = 0 }
  const wait = Math.max(dfStep, dfPace)
  dfDue = still || late ? now + wait : dfDue + wait
  dfTimer = setTimeout(dfTick, Math.max(1, dfDue - Date.now()))
}
// ---- seen and not seen. Out of view the face holds nothing: an app that paints needs that memory
const dfRelease = () => {
  dfOn = false
  if (dfTimer) clearTimeout(dfTimer)
  dfTimer = null; dfStorm = null; dfSwap = null; dfRun = [null, null, null, null]; dfFilm = null
  const t = dfTop
  dfTop = null
  if (t) for (const w of t.c.concat(t.tree, t.card)) dfDelete(w)
  try { dfLight('night') } catch (e) { dfSay(e) }
}
// SAT is shorter than MON: on a new day the date is put in the middle again.
const dfDate = () => {
  const n = dfTime.getDate(), k = dfTime.getDay() % 7, v = dfData.date // 1 Monday .. 7 Sunday
  if (!(n > 0 && k >= 0) || dfDay === n * 8 + k) return
  const x = Math.round(216 - (v.right[n % 10] - v.left[(k + 6) % 7]) / 2)
  dfDay = n * 8 + k
  let old = W.week
  W.week = ui.createWidget(ui.widget.IMG_WEEK, { ...v.week, x: x - v.back, show_level: ui.show_level.ONLY_NORMAL }); dfDelete(old)
  old = W.day
  W.day = ui.createWidget(ui.widget.IMG_DATE, { ...v.day, day_startX: x, day_align: ui.align.LEFT, show_level: ui.show_level.ONLY_NORMAL }); dfDelete(old)
}
const dfOpen = () => {
  if (W.filmScene) { W.filmScene.setProperty(ui.prop.VISIBLE, true); W.filmClaw.setProperty(ui.prop.VISIBLE, true); return } // only in the preview of Dialcraft: it cannot read the movies, these layers show them instead
  try { dfDate() } catch (e) { dfSay(e) }
  if (dfTop) return
  const t = { c: [], tree: [], card: [], on: [true, true, true, true], src: [] }
  dfTop = t
  try {
    dfFilm = dfOpenFilm()
    dfSeen = dfDigits()
    for (let i = 0; i < 4; i++) { const c = ui.createWidget(ui.widget.CANVAS, { x: dfX[i], y: dfY[i], w: 176, h: 206, show_level: ui.show_level.ONLY_NORMAL }); t.c.push(c); c.clear(dfCell) }
    for (let i = 0; i < 4; i++) {
      t.src.push('images/window_' + dfSeen[i] + '.png')
      t.tree.push(ui.createWidget(ui.widget.IMG, { x: dfX[i], y: dfY[i], w: 176, h: 206, src: 'images/trees_' + i + '.png', show_level: ui.show_level.ONLY_NORMAL }))
      t.card.push(ui.createWidget(ui.widget.IMG, { x: dfX[i], y: dfY[i], w: 176, h: 206, src: t.src[i], show_level: ui.show_level.ONLY_NORMAL }))
    }
  } catch (e) { dfSay(e); dfRelease() }
}
const dfStart = () => {
  if (dfOn || !dfTop) return
  const now = Date.now()
  dfOn = true; dfFirst = true; dfSetTurn(); dfFlashed = false; dfNext = now + 250; dfStormAt = now; dfDue = Math.min(dfNext, dfTurn)
  dfTimer = setTimeout(dfTick, Math.max(1, dfDue - now))
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { dfOpen(); dfStart() }, pause_call: dfRelease })
dfOpen()
dfStart()
