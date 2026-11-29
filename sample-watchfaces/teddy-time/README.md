# Teddy Time

Amazfit Bip 6 watchface, 390 × 450. Open `project/Teddy Time.wfproj.json` in Dialcraft. The editable project, previews and Zeus source all live in this sample folder.

The normal face uses caramel plush numerals with a native hour, minute, weekday and day of month. The hour units zero gets two bear ears at 00, 10 and 20. The leading hour zero and both minute positions use plain zeroes. The AOD uses dim amber digits. The midnight preview shows the two hour zeroes side by side.

The source sheet, concept crop, overlay and pixel difference are in `sheets/`. The live layout uses independently spaced numeral sprites and a larger, native date row, so the fur and typography differ from the concept pixels.

The preview checks covered all 1,440 clock values, each weekday and day of month, bezel clearance, digit overlap, date baseline alignment and AOD coverage. The ear overlay follows the time set in Dialcraft’s Test Data panel. The preview and export passed all 1,440 minute values, including the reported 18:48 case. The export also passed a simulated screen wake. Physical watch testing is pending.
