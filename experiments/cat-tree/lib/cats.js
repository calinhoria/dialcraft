/**
 * Cats as rectangles: a file with several short movies (tools/face.py), each drawn on its own canvas, mirrored if wanted.
 * A picture: number of rectangles, then two 16-bit words each: (steps down * 432 + x), (width << 12 | height << 8 | colour); colour 255: hole, 254: only further down.
 */
const CT_W = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, 432], CT_H = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, 240]
const CT_RECT = { x1: 0, y1: 0, x2: 0, y2: 0, color: 0 }, CT_HOLE = { x: 0, y: 0, w: 0, h: 0 }
function createCat(file, movie, start, canvas, mirror) {
  const words = new Uint16Array(file.read(new ArrayBuffer(movie.size), start + movie.at, movie.size)), W = movie.box[2], H = movie.box[3], colours = movie.colours
  let at = 0, frame = 0
  return {
    /** The next picture; false when the movie is over. */
    step() {
      if (frame >= movie.frames) return false
      const r = CT_RECT, h = CT_HOLE
      let y = 0
      for (let n = words[at++]; n > 0; n--) {
        const p = words[at++], q = words[at++], k = q & 255, x0 = p % 432
        y = (y + (p - x0) / 432) % 240
        if (k === 254) continue
        const w = Math.min(CT_W[q >> 12], W - x0), t = Math.min(CT_H[(q >> 8) & 15], H - y), x = mirror ? W - x0 - w : x0
        if (k === 255) { h.x = x; h.y = y; h.w = w; h.h = t; canvas.clear(h) } else { r.x1 = x; r.y1 = y; r.x2 = x + w - 1; r.y2 = y + t - 1; r.color = colours[k]; canvas.drawRect(r) }
      }
      frame++
      return true
    },
  }
}
