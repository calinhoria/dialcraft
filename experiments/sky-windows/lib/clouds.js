/**
 * Clouds: one movie of ready rectangles in grey steps, a part of it for each of the four canvases. The greys get their colours from a table, so one movie serves every hour.
 * file: { read(buffer, at, length) }, set: its settings, start: where the colours begin.
 */
const CL_RECT = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, CL_HOLE = { x: 0, y: 0, w: 0, h: 0 }
function createClouds(file, set, start, canvases) {
  const total = set.n.reduce((a, b) => a + b, 0) + 1, greys = new Uint32Array(file.read(new ArrayBuffer(1024), start, 1024)), offs = new Uint32Array(file.read(new ArrayBuffer((total + 1) * 4), start + 1024, (total + 1) * 4)), data = start + 1024 + (total + 1) * 4
  const colours = new Uint32Array(256), whole = set.n[0], length = set.n[1]
  const parts = canvases.map((c, i) => { const first = set.digits['' + i].first, from = offs[first], size = offs[first + whole + length] - from; return { c, first, from, bytes: new Uint8Array(file.read(new ArrayBuffer(size), data + from, size)) } })
  function paint(p, n) { // five bytes each: x1 y1 x2 y2 colour; as few steps as possible, they are what costs time on the watch
    const D = p.bytes, c = p.c, r = CL_RECT, h = CL_HOLE, col = colours
    let q = offs[p.first + n] - p.from
    const end = q + 2 + (D[q] + D[q + 1] * 256) * 5
    for (q += 2; q < end; q += 5) {
      const k = D[q + 4]
      if (k === 255) { h.x = D[q]; h.y = D[q + 1]; h.w = D[q + 2] - h.x + 1; h.h = D[q + 3] - h.y + 1; c.clear(h) } else { r.x1 = D[q]; r.y1 = D[q + 1]; r.x2 = D[q + 2]; r.y2 = D[q + 3]; r.color = col[k]; c.drawRect(r) }
    }
  }
  return {
    length, frame: 0,
    /** The colours of the 16 greys. What is painted keeps its old ones until whole(). */
    dye(table) { for (let k = 0; k < 256; k++) colours[k] = table[Math.round((greys[k] & 255) / 17)] },
    /** All places in one go, as they are when the round begins. */
    whole() { for (const p of parts) { CL_HOLE.x = 0; CL_HOLE.y = 0; CL_HOLE.w = set.cell[0]; CL_HOLE.h = set.cell[1]; p.c.clear(CL_HOLE); for (let n = 0; n < whole; n++) paint(p, n) } this.frame = 0 },
    step() { for (let i = 0; i < 4; i++) paint(parts[i], whole + this.frame); if (++this.frame >= length) this.frame = 0 },
  }
}
