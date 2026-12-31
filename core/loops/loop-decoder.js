/**
 * Living backgrounds for watchfaces: plays a .loop file on a canvas that keeps its picture. The file (docs/LOOPS.md) holds short branches
 * that all start and end on the same picture, and the dice: how the next branch is chosen, speed, mirroring, colours, sparks, drops.
 * No imports: the same file runs on the watch and in Node.
 */
const WIDE = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, 432], HIGH = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, 240]
const P = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, HOLE = { x: 0, y: 0, w: 0, h: 0 }, KEEP = 32768

export function headOf(buf) { const h = new Uint32Array(buf); if (h[0] !== 0x504f4f4c) throw new Error('not a loop file'); return h[1] }
export function textOf(buf) { const b = new Uint8Array(buf); let s = ''; for (let i = 0; i < b.length; i++) s += String.fromCharCode(b[i]); return JSON.parse(s) }

/** The movie (432 x 514 points) over a canvas of any shape: it fills it, the middle stays the middle. */
export function placeOf(size) { const k = Math.max(size.w / 432, size.h / 514); return { k, x: (size.w - 432 * k) / 2, y: (size.h - 514 * k) / 2 } }

/**
 * file: { read(buffer, at, length) } or null when there are only drops. size: { w, h } of the canvas. rnd: Math.random, or another for tests.
 * own: what the layer sets over the file: { speed: 1 is the file's, colour: which set of colours, -1 by chance }
 */
export function createLoop(file, set, start, c, size, rnd, mine) {
  mine = mine || {}
  const tempo = mine.speed > 0 ? mine.speed : 1, pick = mine.colour >= 0 ? mine.colour : -1, at = placeOf(size)
  const W = size.w, H = size.h, total = set.n ? set.n.reduce((a, b) => a + b, 0) + 1 : 0, between = (r) => r[0] + rnd() * (r[1] - r[0])
  let colours = null, own = null, offs = null, data = 0
  if (total) {
    own = new Uint32Array(file.read(new ArrayBuffer(set.colours * 1024), start, set.colours * 1024))
    offs = new Uint32Array(file.read(new ArrayBuffer((total + 1) * 4), start + set.colours * 1024, (total + 1) * 4))
    data = start + set.colours * 1024 + (total + 1) * 4
    colours = own.slice(0, 256)
  }
  // The whole file in memory, so that nothing is read while it plays; piece by piece where there is no room for it
  let buf = null, D = null, keep = 0, from = 0, to = 0
  if (total) {
    try { keep = offs[total]; buf = file.read(new ArrayBuffer(keep), data, keep); to = keep } catch (e) { keep = KEEP; buf = new ArrayBuffer(keep) }
    D = new Uint16Array(buf)
  }
  const line = (n, from, len, max, back) => Array.from({ length: n + 1 }, (_, i) => Math.max(0, Math.min(max, Math.round(from + (len * (back ? n - i : i)) / n))))
  const X = line(432, at.x, 432 * at.k, W), Y = line(240, at.y, 514 * at.k, H), M = line(432, at.x, 432 * at.k, W, true)
  let mirror = false, branch = 0, first = 1, frame = 0, tint = 0, seen = false, speed = 1, over = false
  const stat = { rects: 0, laps: 0, whole: keep !== KEEP }

  function paint(i) {
    const a = offs[i], e = offs[i + 1]
    if (a < from || e > to) { from = a; to = Math.min(a + keep, offs[total]); file.read(buf, data + a, to - a) }
    let q = (a - from) >> 1, y = 0
    const n = D[q++], end = q + n * 2, p = P, col = colours, hole = set.clear ? 255 : -1
    for (; q < end; q += 2) {
      const v = D[q], b = D[q + 1], d = (v / 432) | 0
      y += d
      if (y >= 240) y -= 240
      if (b >= 0xff00) continue
      const x = v - d * 432, x2 = x + WIDE[b >> 12]
      if (mirror) { p.x1 = M[x2]; p.x2 = M[x] - 1 } else { p.x1 = X[x]; p.x2 = X[x2] - 1 }
      p.y1 = Y[y]; p.y2 = Y[y + HIGH[(b >> 8) & 15]] - 1
      if (p.x2 < p.x1 || p.y2 < p.y1) continue // nothing left of it on a smaller screen, or beside the canvas
      if ((b & 255) === hole) { HOLE.x = p.x1; HOLE.y = p.y1; HOLE.w = p.x2 - p.x1 + 1; HOLE.h = p.y2 - p.y1 + 1; c.clear(HOLE); continue } // the still picture shows again
      p.color = col[b & 255]
      c.drawRect(p)
    }
    stat.rects = n
  }
  function choose() { // the next branch, by the weights of the file, never the same twice when there is another
    const w = set.next; let sum = 0
    for (let i = 0; i < w.length; i++) if (i !== branch || w.length === 1) sum += w[i]
    let r = rnd() * sum, k = branch
    for (let i = 0; i < w.length; i++) if (i !== branch || w.length === 1) { k = i; r -= w[i]; if (r <= 0) break }
    branch = k; first = 1
    for (let i = 0; i < k; i++) first += set.n[i]
    frame = 0; speed = between(set.speed) * tempo
    stat.laps++
  }
  return {
    set, stat,
    /** A file that plays once (once: 1) has come to its last picture; begin() plays it again. */
    get over() { return over },
    get mirror() { return mirror }, get branch() { return branch }, get frame() { return frame }, get tint() { return tint }, get colours() { return colours },
    /** Everything anew: sides, colours, branch. Colours change only here, where the whole picture is painted: later, parts that stand still would keep the old ones. */
    begin() {
      over = false
      if (!total) return
      mirror = rnd() < (set.mirror || 0)
      if (set.colours > 1 && pick >= 0) { tint = Math.min(pick, set.colours - 1); colours.set(own.subarray(tint * 256, tint * 256 + 256)) } else if (set.colours > 1 && set.recolour) { let k = Math.floor(rnd() * (set.colours - (seen ? 1 : 0))); if (seen && k >= tint) k++; tint = k; seen = true; colours.set(own.subarray(tint * 256, tint * 256 + 256)) }
      if (set.start) { c.clear({ x: 0, y: 0, w: W, h: H }); paint(0); branch = -1; choose(); return } // a picture lies under the canvas as an image; the first piece has what the first picture adds to it
      P.x1 = P.y1 = 0; P.x2 = W - 1; P.y2 = H - 1; P.color = tint ? colours[0] : set.base
      c.drawRect(P)
      paint(0)
      branch = -1; choose()
    },
    /** Lets go of the memory. */
    free() { buf = D = null },
    /** The next picture; gives the milliseconds until the one after it. */
    step() {
      if (!total || over) return 1000 / (set.fps * tempo)
      paint(first + frame)
      if (++frame >= set.n[branch]) { if (set.once) over = true; else choose() }
      return 1000 / (set.fps * speed)
    },
  }
}

/**
 * Things of their own on a clear canvas: snow, rain, sparks. Each lives by chance and is wiped with a clear rectangle where it was.
 * kinds: { n, x, y (where they appear), size, vx, vy (points a second), sway, life (seconds; none: until below), colour or colours, long }
 */
export function createDrops(c, kinds, size, rnd, colour) {
  const W = size.w, H = size.h, between = (r) => r[0] + rnd() * (r[1] - r[0]), all = [], hole = { x: 0, y: 0, w: 0, h: 0 }, o = { center_x: 0, center_y: 0, radius: 0, color: 0 }
  for (const k of kinds) for (let i = 0; i < k.n; i++) all.push({ k, x: 0, y: 0, s: 0, vx: 0, vy: 0, ph: 0, t: 0, life: 0, px: 0, py: 0, pw: 0, ph2: 0, wait: k.life ? rnd() * k.life[1] : 0, fresh: true, c: 0, ring: 0 })
  function born(d, any) {
    const k = d.k
    d.s = between(k.size); d.x = between(k.x || [0, W]); d.y = any && !k.life ? rnd() * H : between(k.y || [-20, -4]); d.vx = between(k.vx); d.vy = between(k.vy)
    if (!k.life && k.size[1] > k.size[0]) d.vy = k.vy[0] + (k.vy[1] - k.vy[0]) * ((d.s - k.size[0]) / (k.size[1] - k.size[0])) * (0.85 + rnd() * 0.15) // near ones are large and fast
    d.ph = rnd() * 6.28; d.t = 0; d.life = k.life ? between(k.life) : 1e9; d.end = k.ground ? between(k.ground) : H + 20; d.ring = 0
    d.c = k.colours ? k.colours[Math.min(k.colours.length - 1, Math.floor(((d.s - k.size[0]) / (k.size[1] - k.size[0] || 1)) * k.colours.length))] : -1
  }
  let wind = 0, aim = 0, windT = 0
  return {
    step(dt) {
      windT -= dt
      if (windT < 0) { windT = 2 + rnd() * 5; aim = rnd() * 2 - 1 } // gusts, by chance
      wind += (aim - wind) * Math.min(1, dt * 0.7)
      for (let i = 0; i < all.length; i++) { const d = all[i]; if (d.pw) { hole.x = d.px; hole.y = d.py; hole.w = d.pw; hole.h = d.ph2; c.clear(hole); d.pw = 0 } }
      const p = P
      for (let i = 0; i < all.length; i++) {
        const d = all[i], k = d.k
        if (d.fresh) { d.fresh = false; born(d, true) } else if (d.wait > 0) { d.wait -= dt; if (d.wait <= 0) born(d); continue }
        if (d.ring > 0) { // a drop that has landed: a small flat splash
          d.ring += dt * 5
          if (d.ring > 2) { born(d); continue }
          const w = Math.round(3 + d.s * 2 * d.ring), x = Math.round(d.x) - w, y = Math.round(d.end)
          if (x < 0 || x + 2 * w >= W || y >= H - 2) continue
          p.x1 = x; p.x2 = x + 2 * w; p.y1 = y; p.y2 = y; p.color = k.splash; c.drawRect(p)
          d.px = x; d.py = y; d.pw = 2 * w + 1; d.ph2 = 1
          continue
        }
        d.t += dt; d.y += d.vy * dt; d.x += (d.vx + wind * (k.wind || 0) * (0.5 + d.s / k.size[1])) * dt
        const x = Math.round(d.x + (k.sway ? Math.sin(d.ph + d.t * 1.7) * k.sway : 0)), y = Math.round(d.y)
        if (d.t > d.life) { d.wait = rnd() * 0.8 + 0.01; continue }
        if (d.y > d.end) { if (k.splash !== undefined) d.ring = 0.2; else born(d); continue }
        if (d.x < -30) d.x += W + 50; else if (d.x > W + 30) d.x -= W + 50
        const r = Math.round(d.s), w = k.long ? r : 2 * r + 1, h = k.long ? Math.round(k.long * d.s) : w, l = k.long ? x : x - r, t = k.long ? y - h : y - r
        if (l < 0 || t < 0 || l + w > W || t + h > H) continue
        const col = d.c >= 0 ? d.c : colour ? colour(d.t / d.life, k) : 0xffffff
        if (k.long || r < 2) { p.x1 = l; p.y1 = t; p.x2 = l + w - 1; p.y2 = t + h - 1; p.color = col; c.drawRect(p) } else { o.center_x = x; o.center_y = y; o.radius = r; o.color = col; c.drawCircle(o) }
        d.px = Math.max(0, l - 1); d.py = Math.max(0, t - 1); d.pw = Math.min(W, l + w + 1) - d.px; d.ph2 = Math.min(H, t + h + 1) - d.py
      }
    },
    count: all.length,
  }
}
