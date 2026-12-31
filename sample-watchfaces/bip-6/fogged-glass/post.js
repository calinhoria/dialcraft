// After face-cli: put the Patrick Hand file into the saved project (face-cli's save writes no fonts), so the project reopens with it.
const fs = require('fs'), D = __dirname + '/project/';
const f = fs.readdirSync(D).find((n) => n.endsWith('.wfproj.json')), pr = JSON.parse(fs.readFileSync(D + f, 'utf8'));
fs.mkdirSync(D + 'fonts', { recursive: true });
fs.copyFileSync(__dirname + '/build/patrick-hand-400.ttf', D + 'fonts/patrick-hand-400.ttf');
fs.writeFileSync(D + 'fonts/LICENSE-patrick-hand.txt', 'Patrick Hand (patrick-hand-400.ttf) - SIL Open Font License 1.1, from Fontsource (fonts.google.com). Used to draw the digit / weekday pictures and, as centre lines, the wiped digits; no font is shipped in the watchface.\n');
pr.fonts = [{ name: 'patrick-hand-400.ttf', family: 'Patrick Hand Regular' }]; pr.font = 'Patrick Hand Regular';
fs.writeFileSync(D + f, JSON.stringify(pr, null, 2));
console.log('fonts added to', f);
