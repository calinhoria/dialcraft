# only in this test's export: a line with what the watch reaches
p='zeus/watchface/bip-max/loop-player.js'; s=open(p).read()
def r(a,b):
    global s
    assert s.count(a)==1,a; s=s.replace(a,b)
r("  function tick() {","  const text = ui.createWidget(ui.widget.TEXT, { x: 66, y: 462, w: 300, h: 34, text_size: 24, color: 0xffffff, align_h: ui.align.CENTER_H, text: 'measuring', show_level: ui.show_level.ONLY_NORMAL })\n  let n = 0, t0 = 0, gap = 0, paint = 0\n  function tick() {")
r("    last = now\n","    const spent = Date.now() - now\n    if (!last) { n = 0; t0 = now; gap = paint = 0 } else { n++; paint += spent; if (now - last > gap) gap = now - last; if (now - t0 >= 3000) { text.setProperty(ui.prop.MORE, { text: (n * 1000 / (now - t0)).toFixed(1) + ' fps  ' + Math.round(paint / n) + ' ms  max ' + gap }); n = 0; t0 = now; gap = paint = 0 } }\n    last = now\n")
open(p,'w').write(s)
