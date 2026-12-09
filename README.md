# Krona One Variable

Yvonne Schüttler designed [Krona One](https://fonts.google.com/specimen/Krona+One). Eben Sorkin handled spacing and mastering for the original. Ma Rui developed the additional weights and variable font in this independent extension.

[Download the desktop font](ttf/KronaOne-Variable.ttf?raw=true) · [Web font](woff2/KronaOne-Variable.woff2?raw=true) · [Editable sources](sources/) · [All character sheets](specimens/)

![Krona One from Light to Bold](specimens/selected-glyphs.png)

## Weight axis

One file covers the full range from 300 to 700. Choose a named style or set any intermediate weight in an application that supports variable fonts.

| 300 | 400 | 500 | 600 | 700 |
| --- | --- | --- | --- | --- |
| Light | Regular (default) | Medium | SemiBold | Bold |

The upstream Regular drawing served as the design reference for SemiBold 600. This extension has its own Regular at 400.

## Desktop

Install [KronaOne-Variable.ttf](ttf/KronaOne-Variable.ttf?raw=true) and choose **Krona One** in the font menu. If a different version of the family is already installed, check which version your application loads.

## Web

Copy the [WOFF2 file](woff2/KronaOne-Variable.woff2?raw=true) to your site and adjust the path to match your stylesheet.

```css
@font-face {
  font-family: "Krona One";
  src: url("./woff2/KronaOne-Variable.woff2") format("woff2");
  font-weight: 300 700;
  font-style: normal;
  font-display: swap;
}
```

![Timetable set with Krona One](specimens/typesetting.png)

## Source and license

Version 1.030 includes [five UFO masters and a Designspace file](sources/), a reproducible Python build, and [checksums for both fonts](SHA256SUMS.txt).

Original copyright © 2011 Sorkin Type Co. [Original project credits](https://github.com/googlefonts/kronaone/blob/72c7f1c10ccfa67e3cc1ce0eadbca479e78c84f3/FONTLOG.txt) · [SIL Open Font License 1.1](OFL.txt)

The license reserves the names “Krona” and “Krona One”. Permission to use these names does not automatically extend to other modified versions.
