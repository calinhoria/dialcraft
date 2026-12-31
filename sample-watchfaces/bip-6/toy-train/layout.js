// screen layout constants shared by gen.js and sim.js (derived from build/geometry.json)
const fs = require('fs');
const geo = JSON.parse(fs.readFileSync(__dirname + '/build/geometry.json', 'utf8'));
const TRAIN_Y = 174, TRAIN_X = 0;                                  // the train picture is 390 x 162; its wheels' lowest point lands on y 336
const G = {
  far: { y: 218 - geo['strip-far'].h }, mid: { y: 268 - geo['strip-mid'].h }, fence: { y: 316 - geo['strip-fence'].h }, front: { y: 450 - geo['strip-front'].h }, track: { y: 331 },
  train: { x: TRAIN_X, y: TRAIN_Y },
  wheels: geo.wheels.map(([cx, cy, d]) => [Math.round(TRAIN_X + cx - d / 2), Math.round(TRAIN_Y + cy - d / 2), d]),
  chim: [364, 236],
  toys: { sky: geo['toys-sky'], far: geo['toys-far'], mid: geo['toys-mid'], fence: geo['toys-fence'], front: geo['toys-front'] },
};
module.exports = { G, geo, TRAIN_Y };
