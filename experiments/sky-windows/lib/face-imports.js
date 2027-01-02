import { closeSync as swClose, openAssetsSync as swOpenFile, readSync as swRead } from '@zos/fs'
import { Time as SwTime } from '@zos/sensor'
import { headOf, textOf } from './loop-decoder'
// a file of the assets, open only while something is read from it
function swFile(path) {
  return { read(buffer, at, length) {
    const fd = swOpenFile({ path, flag: 0 })
    if (!(fd >= 0)) throw new Error('no file ' + path)
    try { const n = swRead({ fd, buffer, options: { offset: 0, length, position: at } }); if (typeof n === 'number' && n < length) throw new Error('read ' + n + ' of ' + length) } finally { swClose({ fd }) }
    return buffer
  } }
}
