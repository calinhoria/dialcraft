// Every waking shows one of two scenes, by chance: the tabby walks by (from the left or the right by chance), or the grey cat sleeps on the carpet and moves now and then. Between two shows 5 to 10 seconds of rest.
// Once a minute, in such a rest, the tabby peeks out of a digit with a hole. Only one cat moves at a time. If anything fails here, the clock with the sleeping cat stays as it is.
const ctData = __DATA__, ctClock = new TfTime()
let ctW = [], ctSet = null, ctFile = null, ctStart = 0, ctPlay = null, ctShow = '', ctScene = 'sleep', ctSame = 0, ctPlace = -1, ctTime = '', ctTimer = null, ctOn = false, ctDue = 0, ctRest = 0, ctPeekAt = 0, ctCount = 0
const ctSay = (e) => console.log('cats: ' + ((e && e.message) || e))
const ctPad = (n) => (n < 10 ? '0' + n : '' + n)
const ctNow = () => ctPad(ctClock.getFormatHour ? ctClock.getFormatHour() : ctClock.getHours()) + ctPad(ctClock.getMinutes()) // 12 or 24 hours, as the watch is set
const ctHoles = (s) => [0, 1, 2, 3].filter((i) => ctData.holes[s[i]])
const ctImg = (o) => ui.createWidget(ui.widget.IMG, Object.assign({ show_level: ui.show_level.ONLY_NORMAL }, o))
const ctCanvas = (x, y, b) => { const c = ui.createWidget(ui.widget.CANVAS, { x, y, w: b[2], h: b[3], show_level: ui.show_level.ONLY_NORMAL }); c.clear({ x: 0, y: 0, w: b[2], h: b[3] }); return c }
// A canvas cannot be moved on the watch: every show makes its own, at the right place, and takes it away at its end. Order: canvas, then what lies in front of it.
// The scene of the next waking, chosen while nobody looks, so its first picture is right: by chance, but not the same three times in a row
const ctNext = () => { const n = ctSame >= 2 ? (ctScene === 'walk' ? 'sleep' : 'walk') : Math.random() < 0.5 ? 'walk' : 'sleep'; ctSame = n === ctScene ? ctSame + 1 : 1; ctScene = n; W.sleeper.setProperty(ui.prop.VISIBLE, n === 'sleep') }
const ctClear = () => { const o = ctW; ctW = []; for (const w of o.reverse()) try { ui.deleteWidget(w) } catch (e) { ctSay(e) } }
const ctBegin = (show) => {
  ctClear()
  const b = ctSet[show].box
  let c = null, mirror = false
  ctPlace = -1
  if (show === 'peek') {
    const s = ctNow(), free = ctHoles(s), i = free[Math.floor(Math.random() * free.length)], h = ctData.holes[s[i]], x = ctData.x[i % 2], y = ctData.y[i < 2 ? 0 : 1]
    ctPlace = i; ctTime = s
    ctW.push(c = ctCanvas(x + h.cat[0], y + h.cat[1], b)); ctW.push(ctImg({ x: x + h.rim[0], y: y + h.rim[1], src: 'images/rim_' + s[i] + '.png' }))
    ctPeekAt = (Math.floor(Date.now() / 60000) + 1 + Math.random() * 0.85) * 60000 // a chance moment of the next minute
  } else if (show === 'walk') { mirror = Math.random() < 0.5; ctW.push(c = ctCanvas(ctData.walk[0], ctData.walk[1], b)) } else ctW.push(c = ctCanvas(ctData.cat[0], ctData.cat[1], b))
  if (show === 'peek' && ctScene === 'sleep') ctW.push(ctImg({ x: ctData.cat[0], y: ctData.cat[1], src: 'images/cat.png' })) // the sleeping cat in front
  ctShow = show; ctPlay = createCat(ctFile, ctSet[show], ctStart, c, mirror)
}
const ctEnd = (now) => {
  ctRest = ctShow === 'peek' ? Math.max(ctRest, now + 2000) : now + 5000 + Math.random() * 5000
  ctPlay = null; ctShow = ''; ctPlace = -1; ctClear()
}
const ctStop = () => { ctOn = false; if (ctTimer) clearTimeout(ctTimer); ctTimer = null }
// Out of view (screen off, an app open) the face holds nothing: canvases, pictures above them and the movie go.
const ctRelease = () => { const was = ctOn; ctStop(); ctPlay = null; ctShow = ''; ctFile = null; ctClear(); if (was) ctNext() }
const ctTick = () => {
  ctTimer = null
  if (!ctOn) return
  const now = Date.now()
  let wait = 83
  try {
    if (ctPlay) {
      const gone = ctPlace >= 0 && ctCount++ % 4 === 0 && ctNow()[ctPlace] !== ctTime[ctPlace] // the digit it sits in has changed
      if (gone || !ctPlay.step()) ctEnd(now)
    }
    if (!ctPlay) {
      if (now >= ctPeekAt && ctHoles(ctNow()).length) { ctBegin('peek'); wait = 600 } else if (now >= ctRest) { ctBegin(ctScene); wait = 1 } else { wait = Math.min(ctRest - now, now >= ctPeekAt ? 1000 : ctPeekAt - now); ctDue = now } // lies still: nothing to do until then
    }
  } catch (e) { ctSay(e); ctRelease(); W.sleeper.setProperty(ui.prop.VISIBLE, true); return }
  ctDue = now - ctDue > 20 ? now + wait : ctDue + wait // an even pace, nothing is rushed to catch up
  ctTimer = setTimeout(ctTick, Math.max(1, ctDue - Date.now()))
}
const ctOpen = () => {
  if (W.inPreview || ctOn) return // the preview of Dialcraft cannot read the movies: the still picture stays
  try {
    ctClear()
    const file = tfFile('loops/' + ctData.movie), len = headOf(file.read(new ArrayBuffer(8), 0, 8))
    ctSet = textOf(file.read(new ArrayBuffer(len), 8, len)).movies; ctFile = file; ctStart = 8 + len
    ctRest = 0
    ctBegin(ctScene === 'sleep' && Date.now() >= ctPeekAt && ctHoles(ctNow()).length && Math.random() < 0.5 ? 'peek' : ctScene) // the sleeper's scene begins now and then with the peek
  } catch (e) { ctSay(e); ctRelease(); W.sleeper.setProperty(ui.prop.VISIBLE, true); return }
  ctOn = true; ctDue = Date.now(); ctTimer = setTimeout(ctTick, 1)
}
ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: ctOpen, pause_call: ctRelease })
if (!W.inPreview) ctNext()
ctOpen()
