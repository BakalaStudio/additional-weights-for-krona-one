# Building Krona One 1.030

Open [KronaOne.designspace](sources/KronaOne.designspace) in a compatible editor. The five UFO masters each contain 424 glyphs. Keep the directory structure intact so the relative paths resolve.

| Weight | Master |
| --- | --- |
| 300 | [Light](sources/KronaOne-Light.ufo/) |
| 400 | [Regular](sources/KronaOne-Regular.ufo/) |
| 500 | [Medium](sources/KronaOne-Medium.ufo/) |
| 600 | [SemiBold](sources/KronaOne-SemiBold.ufo/) |
| 700 | [Bold](sources/KronaOne-Bold.ufo/) |

Run these commands from this directory. The reference environment uses Python 3.9.6 and fontTools 4.60.2.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
shasum -a 256 KronaOne-Variable.ttf
```

Compare the result with the TTF entry in [SHA256SUMS.txt](../SHA256SUMS.txt). The build reads the UFO outlines, custom component flags and sidebearings, the table template, kerning feature file and spacing data. Keep those files together when editing.

To create the web font from the same TTF, install Brotli in the virtual environment and run the following commands.

```sh
.venv/bin/python -m pip install Brotli==1.2.1
.venv/bin/python -c "from fontTools.ttLib import TTFont; f=TTFont('KronaOne-Variable.ttf',recalcTimestamp=False); f.flavor='woff2'; f.save('KronaOne-Variable.woff2')"
```

[Project overview](../README.md) · [License](../OFL.txt)
