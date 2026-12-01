# Additional weights for Krona One

Yvonne Schüttler designed [Krona One](https://fonts.google.com/specimen/Krona+One), with spacing and mastering by Eben Sorkin. For this independent study, Ma Rui designed four additional weights to accompany the original Regular.

[Editable UFO sources](sources) · [Compare the weights](specimens/selected-glyphs.png) · [Test fonts](ttf)

<a name="preview"></a>

## Preview

https://github.com/user-attachments/assets/56ebe870-b6f3-4c6a-a659-b921d3823845

[Watch the film (MP4, 11.5 s)](media/kronb-five-weights.mp4) · [Browse all eight character sheets](specimens/README.md)

<a name="selected-glyphs"></a>

## Selected glyphs

Each row shows one glyph across all five weights. The shaded column shows the original Krona One Regular.

<a href="specimens/selected-glyphs.png"><img src="specimens/selected-glyphs.png" width="580" alt="Fifteen letters, numerals, ligatures and symbols in five weights"></a>

<a name="weights"></a>

## Weights

| Study weight | Style | Drawing |
| --- | --- | --- |
| 300 | Light | New |
| 400 | Regular | New |
| 500 | Medium | New |
| 600 | SemiBold | Original Krona One Regular |
| 700 | Bold | New |

Krona One’s original Regular is weight 400 upstream. These test fonts place it at 600 to show where it sits visually among the new weights. The 600 font preserves the original outlines, spacing and rendering tables.

<a name="install"></a>

## Installation

**Desktop**

Install all five files in the [TTF folder](ttf), then choose **Kronb** in your app’s font menu. Some older apps list Light, Medium and SemiBold as separate families.

**Web**

Use one `@font-face` rule for each file in the [WOFF2 folder](woff2), with the weight from the table above. Here is the rule for Regular 400.

```css
@font-face {
  font-family: Kronb;
  src: url("woff2/Kronb-Regular.woff2") format("woff2");
  font-style: normal;
  font-weight: 400;
  font-display: swap;
}
```

[Download the font package (TTF and WOFF2)](https://github.com/BakalaStudio/additional-weights-for-krona-one/releases/tag/v0.947). To download the repository with the editable sources, choose **Code → Download ZIP**.

<a name="credits-and-license"></a>

## Credits and license

- Original typeface design — Yvonne Schüttler
- Spacing and mastering of the original — Eben Sorkin
- Design of the four additional weights — Ma Rui

Original copyright © 2011 Sorkin Type Co. [Original project credits](https://github.com/googlefonts/kronaone/blob/72c7f1c10ccfa67e3cc1ce0eadbca479e78c84f3/FONTLOG.txt) · [SIL Open Font License 1.1](OFL.txt)
