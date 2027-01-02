import { closeSync as dfClose, openAssetsSync as dfOpenFile, readSync as dfRead } from '@zos/fs'
import { Time as DfTime } from '@zos/sensor'
import { headOf, textOf } from './loop-decoder'
// a file of the assets, open only while something is read from it
function dfFile(path) {
  return { read(buffer, at, length) {
    const fd = dfOpenFile({ path, flag: 0 })
    if (!(fd >= 0)) throw new Error('no file ' + path)
    try { const n = dfRead({ fd, buffer, options: { offset: 0, length, position: at } }); if (typeof n === 'number' && n < length) throw new Error('read ' + n + ' of ' + length) } finally { dfClose({ fd }) }
    return buffer
  } }
}
