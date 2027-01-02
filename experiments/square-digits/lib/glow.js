/**
 * Living digits with the colour as a variable: a .glow movie (tools/pack.py) holds for every digit some shows of five seconds, each with a quiet loop behind it, and one table of colours for every hue.
 * file: { read(buffer, at, length) }, c: four canvases, one for each digit, rnd: chance. No imports: the same file runs on the watch and in Node.
 */
const LG_RECT = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, LG_HOLE = { x: 0, y: 0, w: 0, h: 0 }
function createGlow(file, set, start, hue, c, rnd) {
  const each = set.show + set.loop, pieces = set.digits.length * set.shows * each, at = start + set.hues * 1024, data = at + (pieces + 1) * 4
  const colours = new Uint32Array(file.read(new ArrayBuffer(1024), start + hue * 1024, 1024)), stat = { rects: 0, spot: null }, white = set.white || 999, spot = { i: 0, x: 0, y: 0 }
  const places = c.map((v) => ({ c: v, digit: null, show: -1, frame: 0, jump: 0, wait: 0, offs: null, bytes: null, colours }))
  const wipe = (p) => { LG_HOLE.x = 0; LG_HOLE.y = 0; LG_HOLE.w = set.cell[0]; LG_HOLE.h = set.cell[1]; p.c.clear(LG_HOLE) }
  return {
    set, stat, places,
    /** Another digit at a place: its picture is swept clean and one of its shows begins, never the one that another place plays or that was here before. */
    show(i, digit, want, wait, from) { // want: the show it should play, if no other place with this digit has it, or a list of the only ones it may play; wait: pictures until it begins; from: the picture it begins with
      const p = places[i]
      if (p.digit === digit) return false
      const free = []
      for (let s = 0; s < set.shows; s++) if (!places.some((o) => o !== p && o.digit === digit && o.show === s)) free.push(s)
      const may = Array.isArray(want) ? want.filter((s) => free.indexOf(s) >= 0) : null, s = may ? (may.length ? may[Math.floor(rnd() * may.length)] : want[0]) : free.indexOf(want) >= 0 ? want : free.length ? free[Math.floor(rnd() * free.length)] : 0, first = (set.digits.indexOf(digit) * set.shows + s) * each
      p.digit = null; p.bytes = null; wipe(p)
      const offs = new Uint32Array(file.read(new ArrayBuffer((each + 1) * 4), at + first * 4, (each + 1) * 4)), size = offs[each] - offs[0]
      p.bytes = new Uint8Array(file.read(new ArrayBuffer(size), data + offs[0], size)); p.offs = offs; p.show = s; p.frame = from || 0; p.jump = 0; p.wait = wait || (may && !may.length ? 5 + i : 0); // the same show twice on the screen: not in step
      p.digit = digit
      return true
    },
    /** A place gets a colour of its own, whatever the others have. */
    paint(i, h) { places[i].colours = new Uint32Array(file.read(new ArrayBuffer(1024), start + h * 1024, 1024)) },
    /** The next picture of every place. As few steps as possible: they are what costs time on the watch. */
    step() {
      const r = LG_RECT, h = LG_HOLE
      stat.rects = 0; stat.spot = null
      for (let i = 0; i < places.length; i++) {
        const p = places[i]
        if (p.digit === null || (p.wait > 0 && p.wait--)) continue
        const D = p.bytes, v = p.c
        let q = p.offs[p.frame] - p.offs[0], k = 0
        const n = D[q] + D[q + 1] * 256
        q += 2
        for (const end = q + n * 5; q < end; q += 5) {
          if ((k = D[q + 4]) === 255) { h.x = D[q]; h.y = D[q + 1]; h.w = D[q + 2] - h.x + 1; h.h = D[q + 3] - h.y + 1; v.clear(h) } else {
            r.x1 = D[q]; r.y1 = D[q + 1]; r.x2 = D[q + 2]; r.y2 = D[q + 3]; r.color = p.colours[k]; v.drawRect(r)
            if (k >= white && (!stat.spot || rnd() < 0.2)) { spot.i = i; spot.x = (r.x1 + r.x2) >> 1; spot.y = (r.y1 + r.y2) >> 1; stat.spot = spot } // a mirror that just flashed: a place for a star
          }
        }
        stat.rects += n
        if (++p.frame >= each) p.frame = set.show
        if (p.jump) { p.frame = p.jump; p.jump = 0 } // over the empty pictures before its beginning
      }
      return 1000 / set.fps
    },
  }
}
