/**
 * Houses in the shape of digits: a window is one rectangle that changes its colour. No movie: which window lights up when, and in which colour, is chance. Same calls as createGlow, so the face code need not know.
 * d: { at: { digit: [window numbers] }, cols, pitch: [x, y], size: [w, h], from: [x, y], warm, tv, dark: [colours], floors }, c: four canvases, rnd: chance
 */
const LW_RECT = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, LW_HOLE = { x: 0, y: 0, w: 0, h: 0 }, LW_WHITE = 0xffeecc
function createWindows(d, cell, c, rnd) {
  const pick = (a) => a[Math.floor(rnd() * a.length)], stat = { rects: 0, spot: null }, END = 30, places = c.map((v) => ({ c: v, digit: null, frame: 0, jump: 0, at: null, lit: null, due: null, tv: null }))
  const paint = (p, n, colour) => { const k = p.at[n], r = LW_RECT; r.x1 = d.from[0] + (k % d.cols) * d.pitch[0]; r.y1 = d.from[1] + Math.floor(k / d.cols) * d.pitch[1]; r.x2 = r.x1 + d.size[0] - 1; r.y2 = r.y1 + d.size[1] - 1; r.color = colour; p.c.drawRect(r); stat.rects++ }
  return {
    set: { fps: 16, show: 0 }, stat, places,
    show(i, digit) { // a digit moves in: all windows dark, then floor by floor the lights go on
      const p = places[i]
      if (p.digit === digit) return false
      const h = LW_HOLE, at = d.at[digit], due = []
      h.w = cell[0]; h.h = cell[1]; p.c.clear(h); for (let f = 0; f <= END; f++) due.push([])
      p.digit = digit; p.frame = 0; p.at = at; p.lit = []; p.tv = []; p.due = due
      for (let n = 0; n < at.length; n++) {
        const on = rnd() < 0.9, tv = on && rnd() < 0.06, f = Math.min(END - 2, 1 + Math.floor((d.floors - Math.floor(at[n] / d.cols)) * 1.15 + (i % 2) * 1.5 + rnd() * 4.2)), colour = tv ? pick(d.tv) : pick(d.warm)
        due[0].push(n, pick(d.dark)); p.lit.push(on)
        if (on) { due[f].push(n, LW_WHITE); due[f + 2].push(n, colour) }
        if (tv) p.tv.push(n)
      }
      return true
    },
    step() {
      stat.rects = 0
      const who = Math.floor(rnd() * 4)
      for (let i = 0; i < places.length; i++) {
        const p = places[i]
        if (p.digit === null) continue
        if (p.frame <= END) { const q = p.due[p.frame]; for (let k = 0; k < q.length; k += 2) paint(p, q[k], q[k + 1]); if (p.frame === END) p.due = null; p.frame++; continue }
        if (p.tv.length && rnd() < 0.3) { const n = pick(p.tv); if (p.lit[n]) paint(p, n, pick(d.tv)) } // a television flickers
        if (i === who && rnd() < 0.35) { const n = Math.floor(rnd() * p.at.length); if (!p.lit[n]) { p.lit[n] = true; paint(p, n, pick(d.warm)) } else if (rnd() < 0.11) { p.lit[n] = false; paint(p, n, pick(d.dark)) } } // somebody comes home, somebody goes to bed
      }
      return 62.5
    },
  }
}
