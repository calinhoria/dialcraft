import { closeSync as tfClose, openAssetsSync as tfOpen, readSync as tfRead } from '@zos/fs'
import { headOf, textOf } from './loop-decoder'
// a file of the assets, open only while something is read from it
function tfFile(path) {
  return { read(buffer, at, length) {
    const fd = tfOpen({ path, flag: 0 })
    if (!(fd >= 0)) throw new Error('no file ' + path)
    try { const n = tfRead({ fd, buffer, options: { offset: 0, length, position: at } }); if (typeof n === 'number' && n < length) throw new Error('read ' + n + ' of ' + length) } finally { tfClose({ fd }) }
    return buffer
  } }
}
import { Time as CTime } from '@zos/sensor'
