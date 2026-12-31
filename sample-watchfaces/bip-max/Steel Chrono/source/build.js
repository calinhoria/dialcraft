// Steel Chrono: native, data-bound picture layers; the only code is the night glow (glow.js). art.py draws every picture and decides every position; this puts them into the project.
// The second style ("Inverted": light characters on a dark display) is the app's own colour-theme feature: NAME__t1.png twins and a tap zone on the time.
const FACE = __FACE__;
for (const im of FACE.images) project.images.push(im);
for (const L of FACE.layers) { const lay = newElement(L.kind, L.patch); lay.id = 'el_' + L.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); if (L.group) lay.group = L.group; project.elements.push(lay); }
project.groups = Object.assign(project.groups || {}, FACE.groups);
project.themes = { accent: '#a3ad92', list: [{ name: 'Inverted', color: '#14181a' }], recolored: FACE.themed };
project.userImports = FACE.userImports; project.userCode = FACE.userCode;
await loadAllImages();
return project.elements.map((x) => x.name).join(', ');
