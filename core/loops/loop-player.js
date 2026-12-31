/** Plays a living background in a watchface: a .loop file of the assets on a canvas, its sparks, snow or rain on a second one above it. */
import ui from '@zos/ui'
import { closeSync, openAssetsSync, readSync } from '@zos/fs'
import { createDrops, createLoop, headOf, placeOf, textOf } from './loop-decoder'

function open(path) {
  const fd = openAssetsSync({ path, flag: 0 })
  if (!(fd >= 0)) throw new Error('no file ' + path)
  return {
    read(buffer, at, length) {
      const n = readSync({ fd, buffer, options: { offset: 0, length, position: at } })
      if (typeof n === 'number' && n < length) throw new Error('read ' + n + ' of ' + length)
      return buffer
    },
    close() { try { closeSync({ fd }) } catch (e) {} },
  }
}

/** The settings of the file in the points of this canvas. */
export function kindsFor(kinds, size) {
  const at = placeOf(size), len = (r) => r && r.map((v) => v * at.k), x = (r) => r && r.map((v) => at.x + v * at.k), y = (r) => r && r.map((v) => at.y + v * at.k)
  return kinds.map((d) => ({ ...d, x: x(d.x), y: y(d.y), ground: y(d.ground), vx: len(d.vx), vy: len(d.vy) }))
}
/** The colour of a spark as it cools down. */
export function glowOf(pair) {
  return (t) => { const a = pair[0], b = pair[1], f = (s) => { const u = (a >> s) & 255; return Math.round(u + (((b >> s) & 255) - u) * t) << s }; return f(16) | f(8) | f(0) }
}

/**
 * o: { file, x, y, w, h, speed, colour, extras, alpha }. A still picture under it is the face's own Image widget: if anything fails here, that stays.
 * Gives { roll } : everything anew by chance, for a tap.
 */
export function playLoop(o) {
  let file = null, loop = null, drops = null, timer = null, on = false, due = 0, last = 0, started = 0
  const size = { w: o.w, h: o.h }, all = { x: 0, y: 0, w: o.w, h: o.h }
  const canvas = () => { const c = ui.createWidget(ui.widget.CANVAS, { x: o.x, y: o.y, w: o.w, h: o.h, show_level: ui.show_level.ONLY_NORMAL }); if (o.alpha < 255) c.setAlpha(o.alpha); return c }
  try {
    file = open(o.file)
    const len = headOf(file.read(new ArrayBuffer(8), 0, 8)), set = textOf(file.read(new ArrayBuffer(len), 8, len)), kinds = set.drops || (o.extras && set.sparks ? [set.sparks] : null)
    loop = createLoop(file, set, 8 + len, set.n ? canvas() : null, size, Math.random, o)
    if (kinds) { const top = canvas(); top.clear(all); drops = createDrops(top, kindsFor(kinds, size), size, Math.random, glowOf(set.glow || [0xffffff, 0x888888])) }
    if (!set.n || loop.stat.whole) { file.close(); file = null }
    loop.begin()
  } catch (e) { console.log('living background: ' + ((e && e.message) || e)); if (file) file.close(); return { roll() {} } }

  function tick() {
    timer = null
    if (!on) return
    const now = Date.now()
    let wait = 50
    try { wait = loop.step(); if (drops) drops.step(Math.min(0.1, last ? (now - last) / 1000 : 0.04)) } catch (e) { console.log('living background: ' + ((e && e.message) || e)); on = false; return }
    if (loop.over && !drops) return // played once: it rests on its last picture until the watch wakes up again
    last = now
    due = Math.max(due + wait, now - 30) // a late picture is caught up with a little, not all at once
    timer = setTimeout(tick, Math.max(1, due - Date.now()))
  }
  function start() { if (on) return; on = true; last = 0; due = started = Date.now(); timer = setTimeout(tick, 1) }
  function stop() { on = false; if (timer) clearTimeout(timer); timer = null }
  const roll = () => { try { loop.begin() } catch (e) {} if (on && !timer) { due = Date.now(); timer = setTimeout(tick, 1) } }
  ui.createWidget(ui.widget.WIDGET_DELEGATE, { resume_call: () => { if (!on && (loop.set.once || Date.now() - started > 3000)) roll(); start() }, pause_call: stop })
  start()
  return { roll }
}
