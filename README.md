# Krona One Variable · 1.052

Krona One is a wide sans serif designed by [Yvonne Schüttler](https://fonts.google.com/specimen/Krona+One). Eben Sorkin handled spacing and mastering for the original. Ma Rui developed the additional weights and variable font in this independent extension.

[Desktop TTF](ttf/KronaOne%5Bwght%5D.ttf?raw=true) · [Web WOFF2](woff2/KronaOne%5Bwght%5D.woff2?raw=true) · [Release downloads](https://github.com/BakalaStudio/additional-weights-for-krona-one/releases/tag/v1.052) · [Editable sources](sources/) · [Character sheets](specimens/)

![Krona One from Light to Bold](specimens/selected-glyphs.png)

## Changes in 1.052

This update refines outline alignment in Regular (400) and the intermediate weights on either side. The outlines at 300, 500, 600 and 700 are unchanged. Advance widths and kerning stay the same throughout the weight range.

## Weight axis

One file covers the range from 300 to 700. Choose a named style or set an intermediate weight in an application that supports variable fonts.

| 300 | 400 | 500 | 600 | 700 |
| --- | --- | --- | --- | --- |
| Light | Regular (default) | Medium | SemiBold | Bold |

**Upgrading from the original single-weight font?** Start with SemiBold 600 to match the weight of the original Regular. The new default Regular 400 is lighter.

## Desktop

Install `KronaOne[wght].ttf` and choose **Krona One** in the font menu. If you see only the original Regular, disable the older copy and reopen the application.

## Web

Copy `KronaOne[wght].woff2` to your site and adjust the path to match your stylesheet.

```css
@font-face {
  font-family: "Krona One";
  src: url("./woff2/KronaOne[wght].woff2") format("woff2");
  font-weight: 300 700;
  font-style: normal;
  font-display: swap;
}
```

![Ferry timetable set in Krona One](specimens/typesetting.png)

## Sources and license

Version 1.052 includes 459 glyphs covering 434 Unicode code points. See the [character sheets](specimens/) for all five weights, the [build instructions](sources/) for the five UFO masters and Python scripts, and the [SHA-256 checksums](SHA256SUMS.txt) for both fonts.

[Authors](AUTHORS.txt) · [Contributors](CONTRIBUTORS.txt) · [Original project credits](https://github.com/googlefonts/kronaone/blob/72c7f1c10ccfa67e3cc1ce0eadbca479e78c84f3/FONTLOG.txt) · [SIL Open Font License 1.1](OFL.txt)

The license reserves the names “Krona” and “Krona One”. Permission to use these names does not automatically extend to other modified versions.
