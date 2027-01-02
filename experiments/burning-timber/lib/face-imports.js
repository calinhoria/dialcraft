import { Time as TfTime } from '@zos/sensor'
import { closeSync as tfClose, openAssetsSync as tfOpen, readSync as tfRead } from '@zos/fs'
import { createDrops, headOf, textOf } from './loop-decoder'
// a file of the assets, open only while something is read from it
function tfFile(path) {
  return { read(buffer, at, length) {
    const fd = tfOpen({ path, flag: 0 })
    if (!(fd >= 0)) throw new Error('no file ' + path)
    try { const n = tfRead({ fd, buffer, options: { offset: 0, length, position: at } }); if (typeof n === 'number' && n < length) throw new Error('read ' + n + ' of ' + length) } finally { tfClose({ fd }) }
    return buffer
  } }
}
function tfGlow(p) { return (t) => { const f = (s) => { const u = (p[0] >> s) & 255; return Math.round(u + (((p[1] >> s) & 255) - u) * t) << s }; return f(16) | f(8) | f(0) } }
