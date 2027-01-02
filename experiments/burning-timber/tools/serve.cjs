// Serves the newest package on the local network and writes its QR for the Zepp app: node tools/serve.cjs <qr.png>   (the app's own install server)
const fs = require('fs'), path = require('path'), R = path.join(__dirname, '../../..'), { LanServer } = require(R + '/core/lanserver.js'), dist = path.join(__dirname, process.argv[3] || '../build/zeus', 'dist')
const NAME = process.argv[4] || 'Burning_Timber.zab'; let QR; for (const d of [R, path.join(R, '../../..')]) try { QR = require(d + '/node_modules/qrcode'); break } catch (e) {}
const zab = fs.readdirSync(dist).filter((f) => f.endsWith('.zab')).map((f) => path.join(dist, f)).sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0]
const copy = path.join(dist, '../' + NAME); fs.copyFileSync(zab, copy)
const s = new LanServer({ name: NAME, device: 'Amazfit Bip Max', target: 'bip-max', files: [{ path: copy, route: NAME, label: NAME, kind: 'install package', download: true }], onRequest: (r) => console.log('request', JSON.stringify(r)), onError: (e) => console.log('error', e.message) })
s.start().then(async (st) => { const url = st.installUrl.replace(/^http:/, 'zpkd1:'); console.log(st.installUrl, url); await QR.toFile(process.argv[2], url, { width: 640, margin: 3, errorCorrectionLevel: 'M' }); console.log('ready') })
