/**
 * Living digits: a .loop file whose variable is the digit (or ':'). Every place shows one digit and plays that digit's own branches by chance.
 * No imports: the same file runs on the watch and in Node. tools/digits.py makes the files.
 * file: { read(buffer, at, length) }, set: its settings, start: where the colours begin, c: a canvas over all places, places: [{ x, y, c }] of the cells on it (c: a canvas of its own, if it has one).
 */
const DG_WIDE = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, 432], DG_HIGH = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, 240]
const DG_RECT = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, DG_HOLE = { x: 0, y: 0, w: 0, h: 0 }

export function createDigits(file, set, start, c, places, rnd) {
  const total = set.n.reduce((a, b) => a + b, 0) + 1, cols = set.cell[0], rows = set.rows, high = set.cell[1]
  const colours = new Uint32Array(file.read(new ArrayBuffer(1024), start, 1024)), offs = new Uint32Array(file.read(new ArrayBuffer((total + 1) * 4), start + 1024, (total + 1) * 4)), data = start + 1024 + (total + 1) * 4
  const firsts = []
  for (let i = 0, a = 1; i < set.n.length; i++) { firsts.push(a); a += set.n[i] }
  const loaded = {}, stat = { rects: 0 }
  const all = places.map((p) => ({
    c: p.c || c,
    X: Array.from({ length: cols + 1 }, (_, i) => p.x + i), Y: Array.from({ length: rows + 1 }, (_, i) => p.y + Math.round((i * high) / rows)),
    digit: null, film: null, branch: -1, frame: 0, wait: 0,
  }))
  function film(d) { // only the digits that are on show are in memory
    if (loaded[d]) return loaded[d]
    const g = set.digits[d]
    if (!g) return null
    const last = g.next[g.next.length - 1], from = offs[g.first], to = offs[firsts[last] + set.n[last]]
    return (loaded[d] = { from, words: new (set.ready ? Uint8Array : Uint16Array)(file.read(new ArrayBuffer(to - from), data + from, to - from)) })
  }
  function wipe(p) { DG_HOLE.x = p.X[0]; DG_HOLE.y = p.Y[0]; DG_HOLE.w = cols; DG_HOLE.h = high; p.c.clear(DG_HOLE) }
  /** Ready rectangles (set.ready): five bytes each, in points of the cell; the place has a canvas of its own. As few steps as possible: they are what costs time on the watch. */
  function paintReady(p, piece) {
    const D = p.film.words, c = p.c, r = DG_RECT, h = DG_HOLE, col = colours
    let q = offs[piece] - p.film.from
    const n = D[q] + D[q + 1] * 256
    q += 2
    for (let end = q + n * 5, k = 0; q < end; q += 5) {
      if ((k = D[q + 4]) === 255) { h.x = D[q]; h.y = D[q + 1]; h.w = D[q + 2] - h.x + 1; h.h = D[q + 3] - h.y + 1; c.clear(h) } else {
        r.x1 = D[q]; r.y1 = D[q + 1]; r.x2 = D[q + 2]; r.y2 = D[q + 3]; r.color = col[k]; c.drawRect(r)
      }
    }
    stat.rects += n
  }
  function paint(p, piece) {
    if (set.ready) return paintReady(p, piece)
    const D = p.film.words, c = p.c, X = p.X, Y = p.Y, r = DG_RECT
    let q = (offs[piece] - p.film.from) >> 1, y = 0
    const n = D[q++], end = q + n * 2
    for (; q < end; q += 2) {
      const v = D[q], b = D[q + 1], d = (v / 432) | 0, x = v - d * 432
      y += d
      if (y >= 240) y -= 240
      if (b >= 0xff00 || x >= cols || y >= rows) continue
      const x2 = Math.min(cols, x + DG_WIDE[b >> 12]), y2 = Math.min(rows, y + DG_HIGH[(b >> 8) & 15])
      r.x1 = X[x]; r.x2 = X[x2] - 1; r.y1 = Y[y]; r.y2 = Y[y2] - 1
      if ((b & 255) === 255) { DG_HOLE.x = r.x1; DG_HOLE.y = r.y1; DG_HOLE.w = r.x2 - r.x1 + 1; DG_HOLE.h = r.y2 - r.y1 + 1; c.clear(DG_HOLE); continue }
      r.color = colours[b & 255]
      c.drawRect(r)
    }
    stat.rects += n
  }
  function choose(p) { // by chance: not the same branch again, and not one that another place plays with the same digit
    const next = set.digits[p.digit].next
    let free = next.filter((b) => b !== p.branch && !all.some((o) => o !== p && o.digit === p.digit && o.branch === b))
    if (!free.length) free = next.filter((b) => b !== p.branch)
    if (!free.length) free = next
    p.branch = free[Math.floor(rnd() * free.length)]; p.frame = 0
  }
  return {
    set, stat, places: all,
    /** The digit of a place; null: nothing. Gives true when it changed: it then arrives (catches fire) after `wait` pictures. */
    show(i, digit, wait) {
      const p = all[i]
      if (p.digit === digit) return false
      p.digit = null; wipe(p)
      for (const k in loaded) if (!all.some((o) => o.digit === k)) delete loaded[k]
      if (digit === null) return true
      p.film = film(digit)
      if (!p.film) return true
      p.digit = digit; p.branch = set.digits[digit].arrive; p.frame = 0; p.wait = wait || 0
      return true
    },
    /** All bare again. */
    clear() { for (const p of all) { p.digit = null; wipe(p) } },
    /** The next picture of every place; gives the milliseconds until the one after it. */
    step(from, to) { // from, to: only these places
      stat.rects = 0
      for (let i = from || 0; i < (to || all.length); i++) {
        const p = all[i]
        if (p.digit === null) continue
        if (p.wait > 0) { p.wait--; continue }
        paint(p, firsts[p.branch] + p.frame)
        if (++p.frame >= set.n[p.branch]) choose(p)
      }
      return 1000 / set.fps
    },
  }
}
