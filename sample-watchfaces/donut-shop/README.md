# Donut Shop

Amazfit Bip 6 watchface, 390 × 450. Open `project/Donut Shop.wfproj.json` in Dialcraft to edit it. The Zeus source is in `out/donut-shop/`.

The upper row uses strawberry icing for live hours. The lower row uses sky-blue icing for live minutes. Both rows use native Zepp OS time widgets. The always-on display shows the stacked time in dim numerals on black.

The complete pink and blue digit sheets and the original concept crop are in `sheets/`. The reference overlay and difference image show the new donut contours and spacing. At 10:08, 62.9% of visible pixels differed from the concept by more than 20 levels on an 8-bit color channel.

All hour and minute pairs were checked for clipping, bezel clearance and overlap. The AOD reference preview lights 0.87% of the screen. Dialcraft's project loader read all 30 images, and the Zeus build succeeded. Physical watch testing is pending.
