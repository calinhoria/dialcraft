// A face exported by Dialcraft on the strict pretend watch of test.mjs: node test-export.mjs <zeus folder> <target>
import { readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
const [dir, t] = process.argv.slice(2), root = pathToFileURL(dir + '/')
let s = readFileSync(new URL('test.mjs', import.meta.url), 'utf8')
s = s.replace(/new URL\('\.\.\/face\/', import\.meta\.url\)/, JSON.stringify(root.href)).replace(/process\.argv\[2\] \|\| 'bip-max'/, JSON.stringify(t)).replace("s === './loop' ? n('./loop.js', c)", "s.startsWith('./') ? n(s.replace(/(\\.js)?$/, '.js'), c)")
s = s.replace(/const types=\[[^\]]*\];const widget=[^\n]*\n/, "const any=(p)=>new Proxy({},{get:(_,k)=>typeof k==='symbol'?undefined:k,has:()=>true});const widget=any();\n").replace(/show_level:\{[^}]*\},align:\{[^}]*\},prop:\{[^}]*\},event:\{[^}]*\}/, 'show_level:any(),align:any(),prop:{MORE:"more",VISIBLE:"vis"},event:{CLICK_UP:"up"},text_style:any(),data_type:any()')
s = s.replace('let canvases = 0', 'let canvases = 0; globalThis.px = (v) => Math.round(v)')
s = s.slice(0, s.indexOf('const tap = ')) + `
run(60); const r = U.reads; run(60); if (U.reads !== r) throw new Error('reads while it plays')
d.pause_call(); const c0 = U.calls; run(5); if (U.calls !== c0 || U.q.length) throw new Error('works while the screen is off'); d.resume_call(); run(20)
if (says.length) throw new Error(says.join(' | ')); if (!cv.some((c) => c.px.some((v) => v))) throw new Error('nothing drawn')
process.stdout.write(t + ' fine: ' + U.w.map((w) => w.type).join(' ') + ', calls ' + U.calls + ', files read ' + U.reads + ' ' + U.w.filter((w) => w.type === 'TEXT').map((w) => w.o.text).join() + '\\n')`
const f = new URL('../build/test-export-run.mjs', import.meta.url); writeFileSync(f, s); await import(f)
