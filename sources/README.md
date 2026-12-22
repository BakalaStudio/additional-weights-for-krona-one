# Building Krona One 1.051

Open [KronaOne.designspace](sources/KronaOne.designspace) with the five masters in their original relative locations. Each UFO contains 424 base glyphs. The build scripts add and assemble characters, position marks, set spacing and kerning, and write the final font with 459 glyphs.

| Weight | Master |
| --- | --- |
| 300 | [Light](sources/KronaOne-Light.ufo/) |
| 400 | [Regular](sources/KronaOne-Regular.ufo/) |
| 500 | [Medium](sources/KronaOne-Medium.ufo/) |
| 600 | [SemiBold](sources/KronaOne-SemiBold.ufo/) |
| 700 | [Bold](sources/KronaOne-Bold.ufo/) |

## Rebuild the desktop font

Run these commands from the directory containing [build.py](build.py) on macOS or Linux. The reference build uses Python 3.9.6 and fontTools 4.60.2.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B build.py
shasum -a 256 'KronaOne[wght].ttf'
```

## Rebuild the web font

Use the TTF from the previous step in the same directory.

```sh
.venv/bin/python -m pip install Brotli==1.2.1
.venv/bin/python -B -m fontTools.ttLib.woff2 compress 'KronaOne[wght].ttf' -o 'KronaOne[wght].woff2'
shasum -a 256 'KronaOne[wght].woff2'
```

Compare both results with [SHA256SUMS.txt](../SHA256SUMS.txt). Quote the filenames in shell commands to preserve the square brackets.

## Editing the sources

Keep the UFO masters, table template, feature files, JSON data and Python modules together. For the additional characters, see [extended Latin](extended.py), [precomposed letters](composed.py), [capital sharp S](eszett.py), [symbols](symbols.py) and [mark attachment](attachments.py). See [spacing](spacing.py) and [weight-dependent positioning](rhythm.py) for kerning across the axis.

[Project overview](../README.md) · [License](../OFL.txt)
