/**
 * Plays build/balloons.bin: balloons that come up from below and float. A movie for every digit at every place, cut into tiles that lie one below the other on the canvas of that place; every place has its own table of colours, so each balloon can have any colour, plain or printed.
 * file: { read(buffer, at, length) }, c: four canvases. No imports: the same file runs on the watch and in Node.
 */
const BL_RECT = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, BL_HOLE = { x: 0, y: 0, w: 0, h: 0 }
function createBalloons(file, set, start, c, sizes) {
  const N = set.show + set.loop, T = set.tiles.length, at = start + set.tables * 1024, data = at + (set.digits.length * T * N + 1) * 4
  const places = c.map((v, i) => {
    const own = set.tiles.map((t, k) => (t[0] === i ? k : -1)).filter((k) => k >= 0)
    return { c: v, h: sizes[i][1], w: sizes[i][0], first: own[0], tiles: own.map((k) => set.tiles[k][1]), home: 0, digit: null, frame: 0, wait: 0, offs: null, bytes: null, colours: null }
  })
  return {
    places, rects: 0,
    /** Another balloon at a place: the old one goes, the new one comes up. late: it waits for its turn as at waking, otherwise it comes after wait pictures. */
    show(i, digit, table, late, wait) {
      const p = places[i], n = p.tiles.length * N, one = (set.digits.indexOf(digit) * T + p.first) * N
      p.digit = null; p.bytes = null
      BL_HOLE.x = 0; BL_HOLE.y = 0; BL_HOLE.w = p.w; BL_HOLE.h = p.h; p.c.clear(BL_HOLE)
      p.colours = new Uint32Array(file.read(new ArrayBuffer(1024), start + table * 1024, 1024))
      p.offs = new Uint32Array(file.read(new ArrayBuffer((n + 1) * 4), at + one * 4, (n + 1) * 4))
      const size = p.offs[n] - p.offs[0]
      p.bytes = new Uint8Array(file.read(new ArrayBuffer(size), data + p.offs[0], size))
      p.frame = late ? 0 : set.lead[i]; p.wait = wait || 0; p.digit = digit
    },
    /** The next picture of every place. As few steps as possible: they are what costs time on the watch. */
    step() {
      const r = BL_RECT, h = BL_HOLE
      this.rects = 0
      for (let i = 0; i < 4; i++) {
        const p = places[i]
        if (p.digit === null || (p.wait > 0 && p.wait--)) continue
        const D = p.bytes, v = p.c, C = p.colours, parts = p.frame < set.show ? p.tiles.length : 1 // once it floats, only the first tile lives
        for (let t = 0; t < parts; t++) {
          const y = p.tiles[t]
          let q = p.offs[t * N + p.frame] - p.offs[0], k = 0
          const n = D[q] + D[q + 1] * 256
          q += 2
          for (const end = q + n * 5; q < end; q += 5) {
            if ((k = D[q + 4]) === 255) { h.x = D[q]; h.y = D[q + 1] + y; h.w = D[q + 2] - D[q] + 1; h.h = D[q + 3] - D[q + 1] + 1; v.clear(h) } else { r.x1 = D[q]; r.y1 = D[q + 1] + y; r.x2 = D[q + 2]; r.y2 = D[q + 3] + y; r.color = C[k]; v.drawRect(r) }
          }
          this.rects += n
        }
        if (++p.frame >= N) p.frame = set.show
      }
      return 1000 / set.fps
    },
  }
}
