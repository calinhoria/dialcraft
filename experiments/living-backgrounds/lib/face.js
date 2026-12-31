// Test face: six living backgrounds. Tap the upper half: the next one. The lower half: roll the dice again. The line at the bottom measures.
import ui from '@zos/ui'
import { closeSync, openAssetsSync, readSync } from '@zos/fs'
import { createDrops, createLoop, headOf, textOf } from './loop'
/*SIZE*/
const NAMES = ['waves', 'hearth', 'lamp', 'blob', 'snow', 'rain'], size = { w: W, h: H }, A = (p) => 'images/' + p

let reading = 0 // the longest read, ms
function open(path) {
  const fd = openAssetsSync({ path, flag: 0 })
  if (!(fd >= 0)) throw new Error('no file ' + path + ' ' + fd)
  return { read(buffer, at, length) { const t = Date.now(), n = readSync({ fd, buffer, options: { offset: 0, length, position: at } }); reading = Math.max(reading, Date.now() - t); if (typeof n === 'number' && n < length) throw new Error('read ' + n + ' of ' + length); return buffer }, close() { try { closeSync({ fd }) } catch (e) {} } }
}

WatchFace({
  build() {
    const NORMAL = ui.show_level.ONLY_NORMAL, AOD = ui.show_level.ONLY_AOD, make = (t, o) => ui.createWidget(t, { show_level: NORMAL, ...o })
    make(ui.widget.FILL_RECT, { x: 0, y: 0, w: W, h: H, color: 0 })
    const still = make(ui.widget.IMG, { x: 0, y: 0, w: W, h: H, src: A('snow.png') })
    const cv = make(ui.widget.CANVAS, { x: 0, y: 0, w: W, h: H }), top = make(ui.widget.CANVAS, { x: 0, y: 0, w: W, h: H })
    const digits = Array.from({ length: 10 }, (_, i) => A('d' + i + '.png')), all = CW * 4 + KW, x = Math.round((W - all) / 2), y = Math.round(H * 0.13)
    for (const show_level of [NORMAL, AOD]) {
      ui.createWidget(ui.widget.IMG_TIME, { hour_zero: 1, hour_startX: x, hour_startY: y, hour_array: digits, hour_space: 0, hour_align: ui.align.LEFT, minute_zero: 1, minute_startX: x + CW * 2 + KW, minute_startY: y, minute_array: digits, minute_space: 0, minute_align: ui.align.LEFT, minute_follow: 0, show_level })
      ui.createWidget(ui.widget.IMG, { x: x + CW * 2, y, src: A('colon.png'), show_level })
    }
    const line = make(ui.widget.TEXT, { x: 40, y: H - 48, w: W - 80, h: 32, text: '', text_size: 20, color: 0xffffff, align_h: ui.align.CENTER_H, align_v: ui.align.CENTER_V })
    const say = (t) => { line.setProperty(ui.prop.MORE, { text: t }); console.log('living: ' + t) }

    let k = 0, file = null, loop = null, drops = null, timer = null, due = 0, last = 0, on = false, bad = ''
    let taps = 0, shown = 0, since = 0, longest = 0, draw = 0, line3 = 0, opened = 0, ember = [0xffd257, 0xe8520f]
    const see = (w, v) => w.setProperty(ui.prop.VISIBLE, v)
    /** Two bright colours of the background for its sparks. */
    function embers() {
      if (loop.set.glow) { ember = loop.set.glow; return }
      const c = loop.colours, l = Array.from(c).sort((a, b) => light(b) - light(a))
      ember = [l[40], l[130]]
    }
    const light = (c) => ((c >> 16) & 255) * 3 + ((c >> 8) & 255) * 5 + (c & 255) * 2
    const glow = (t) => { const a = ember[0], b = ember[1], f = (s) => { const u = (a >> s) & 255; return Math.round(u + (((b >> s) & 255) - u) * t) << s }; return f(16) | f(8) | f(0) }
    function show(i) {
      if (file) file.close()
      if (loop) loop.free()
      k = i; file = loop = drops = null; bad = ''
      try {
        file = open('loops/' + NAMES[k] + '.bin')
        const len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len)), clip = !!set.n
        loop = createLoop(file, set, 8 + len, cv, size, Math.random)
        const under = !clip || !!set.start
        if (under) still.setProperty(ui.prop.MORE, { x: 0, y: 0, src: A(NAMES[k] + '.png') })
        see(still, under)
        const all = { x: 0, y: 0, w: W, h: H } // the watch does not hide a canvas: wipe it
        if (!clip) cv.clear(all)
        top.clear(all)
        const kinds = set.drops || (set.sparks ? [set.sparks] : null)
        if (kinds) {
          // the file counts in points of a 432 x 514 screen
          const fx = W / 432, fy = H / 514, by = (r, f) => r && r.map((v) => v * f)
          drops = createDrops(top, kinds.map((d) => ({ ...d, x: by(d.x, fx), y: by(d.y, fy), vx: by(d.vx, fx), vy: by(d.vy, fy), ground: by(d.ground, fy) })), size, Math.random, glow)
        }
        roll()
      } catch (e) { bad = NAMES[k] + ': ' + ((e && e.message) || e); say(bad) }
    }
    function roll() { loop.begin(); if (loop.colours) embers(); shown = 0; since = Date.now(); longest = draw = line3 = 0; opened = reading; reading = 0 }
    function tick() {
      timer = null
      if (!on || !loop || bad) return
      const now = Date.now()
      let wait = 50
      try {
        wait = loop.step()
        if (drops) drops.step(Math.min(0.1, last ? (now - last) / 1000 : 0.04))
      } catch (e) { bad = NAMES[k] + ': ' + ((e && e.message) || e); say(bad); return }
      draw = Math.max(draw, Date.now() - now)
      if (last) longest = Math.max(longest, now - last)
      last = now; shown++
      if (now - since >= 3000) {
        const t = Date.now()
        say(NAMES[k] + ' ' + ((shown * 1000) / (now - since)).toFixed(1) + ' max ' + longest + ' d' + draw + ' r' + reading + ' t' + line3 + (loop.colours ? (loop.stat.whole ? ' mem ' : ' file ') + opened : ''))
        line3 = Math.max(line3, Date.now() - t); shown = 0; since = now
      }
      due = Math.max(due + wait, now - 30) // a late picture is caught up with a little, not all at once
      timer = setTimeout(tick, Math.max(1, due - Date.now()))
    }
    function start() { if (on) return; on = true; last = 0; since = Date.now(); shown = 0; due = Date.now(); timer = setTimeout(tick, 1) }
    function stop() { on = false; if (timer) clearTimeout(timer); timer = null }

    let tapped = 0
    // Taps: two empty text layers over everything, one for each half, as in the Spirograph face. (Listeners on the canvases did not get them: the digits lie on top.)
    const tap = (next) => { const n = Date.now(); if (n - tapped < 250) return; tapped = n; const was = on; stop(); taps++; if (next) show((k + 1) % NAMES.length); else if (loop && !bad) roll(); if (!bad) say(NAMES[k] + (next ? '' : ': new dice') + ', taps ' + taps); if (was) start() }
    for (const next of [true, false]) make(ui.widget.TEXT, { x: 0, y: next ? 0 : H / 2, w: W, h: H / 2, text: '', text_size: 32, color: 0xffffff, align_h: ui.align.CENTER_H, align_v: ui.align.CENTER_V }).addEventListener(ui.event.CLICK_UP, () => tap(next))
    show(0)
    this.stop = () => { stop(); if (file) file.close(); file = null }
    ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { if (!on && loop && !bad) roll(); start() }, pause_call: stop })
    start()
  },
  onDestroy() { if (this.stop) this.stop() },
})
