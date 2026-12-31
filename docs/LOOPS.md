# Living backgrounds: the .loop file

A short movie as rectangles on a canvas that keeps its picture, with settings that say what is left to chance. All numbers are little endian.

| Bytes | What |
| --- | --- |
| 4 | `LOOP` |
| 4 | length of the settings |
| … | the settings, JSON in plain ASCII, filled up with spaces to a multiple of 4 |
| colours × 1024 | sets of 256 colours, 4 bytes each: 0xRRGGBB |
| (pictures + 2) × 4 | where every piece begins, counted from the end of this table; the last number is the end |
| … | the pieces: the first picture, then the pictures of every branch |
| still | a JPEG or PNG of the first picture in full detail (only for the editor: the export leaves it out and adds it as a picture) |

The last three parts before the still picture are only there when `n` is.

A canvas of the watch has 16 steps of red, green and blue (seen on a Bip Max), so the colours are multiples of 17: others would be shifted, and greys get a tint.

**A piece**: 2 bytes with the number of rectangles, then 4 bytes for each: `rows down from the last one × 432 + x`, then `width << 12 | height << 8 | colour`.
The grid is 432 × 240, stretched over 432 × 514 points; on another screen it covers the whole of it and the middle stays the middle.
Widths: 1 2 3 4 5 6 8 10 13 17 23 32 48 80 160 432. Heights: 1 2 3 4 5 6 8 10 13 17 23 32 48 80 144 240. A second word from 0xff00 on draws nothing.

| Setting | Meaning |
| --- | --- |
| `v` | 1 |
| `label` | the name in the editor |
| `fps` | pictures a second |
| `n` | pictures of every branch; all branches end on the first picture |
| `next` | how likely each branch is; never the same twice in a row |
| `once` | 1: it plays once and rests on its last picture |
| `start` | 1: the still picture lies under the canvas as an image; the first piece draws on it what the first picture adds (nothing, or somebody who moves before an empty background) |
| `clear` | 1: colour 255 is no colour but a hole, the still picture shows there again (only with `start`) |
| `base` | the colour the first piece paints on |
| `speed` | [slowest, fastest], by chance for every branch |
| `mirror` | how often left and right change places, 0 to 1 (not with `start`) |
| `colours`, `recolour` | how many sets of colours; 1: another by chance each time (not with `start`) |
| `drops` | snow or rain: `n, size, vx, vy, sway, wind, long, x, y, ground, splash, colours`; ranges are [from, to] |
| `sparks`, `glow` | the same for sparks, with `life` in seconds; the colours from hot to cold |
| `still` | bytes of the still picture |

`core/loops/loop-decoder.js` reads it (the watch and the editor's preview use the same file), `core/loops/loop-player.js` plays it on the watch,
`core/loops/encoder/` holds the encoder that own clips go through.
