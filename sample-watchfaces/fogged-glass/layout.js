// the native layers: date row on top, three readings at the bottom, the dim always-on clock, a tap layer that replays the wipe
const INK = '#e6efec', DIM = '#8d9a97';
module.exports = ({ glyph, FONT, kit }) => [
  { preset: 'weekday' }, { preset: 'day' }, { preset: 'steps' }, { preset: 'hr' }, { preset: 'battery' }, { preset: 'clock' },
  { edit: 'Weekday', set: { show: 'normal' }, glyph: glyph(36, INK) },
  { edit: 'Day', set: { show: 'normal' }, glyph: glyph(36, INK) },
  { edit: 'Steps', set: { show: 'normal', unit: '', hSpace: -5 }, glyph: glyph(32, INK) },
  { edit: 'Heart rate', set: { show: 'normal', unit: '', hSpace: -5 }, glyph: glyph(32, INK) },
  { edit: 'Battery', set: { show: 'normal', hSpace: -5 }, glyph: glyph(32, INK) },
  { edit: 'Hour', set: { show: 'aod', zero: 1 }, glyph: glyph(92, DIM) },
  { edit: 'Colon', set: { show: 'aod' }, glyph: glyph(92, DIM) },
  { edit: 'Minute', set: { show: 'aod', zero: 1 }, glyph: glyph(92, DIM) },
  { script: kit + `
const wd = E('Weekday'); wd.labelAlign = 'right'; rerenderGlyphLayers(); await loadAllImages()
park(['Weekday', 'Day']); await dateRow(195, 69, 10)
// the three readings: icon + value, one row, equal gaps
const CYR = 378, IS = 30, COL = '${INK}'
park(['Steps', 'Heart rate', 'Battery'])
await chipL('Steps', 'steps', 25, CYR, IS, COL, false, 8)
await chipL('Heart rate', 'heart', 157, CYR, IS, COL, false, 8)
await chipL('Battery', 'bolt', 264, CYR, IS, COL, false, 8)
// always-on clock: hour : minute, dim, centred
await seqRow(['Hour', 'Colon', 'Minute'], 195, 225, 10, 'aod')
project.groups = project.groups || {}
project.groups.gDate = 'Date'; for (const n of ['Weekday', 'Day']) E(n).group = 'gDate'
project.groups.gRead = 'Readings'; for (const n of ['Steps', 'Steps icon', 'Heart rate', 'Heart rate icon', 'Battery', 'Battery icon']) E(n).group = 'gRead'
project.groups.gAod = 'Always-on clock'; for (const n of ['Hour', 'Colon', 'Minute']) E(n).group = 'gAod'
return 'laid out'` },
  // on top of everything: an empty full-screen Text layer catches the tap that replays the wipe (handle tap)
  { script: `const t = await addElement('TEXT', { x: 0, y: 0, w: 390, h: 450, text: '', show: 'normal', handle: 'tap' }); Object.assign(t, { x: 0, y: 0, name: 'Tap to wipe again' }); return 1` },
];
