"""Normalize the five right-to-left quadratic paths in the compiled font.
The order of points changes, not their coordinates or placement.
"""
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.pens.areaPen import AreaPen

REVERSE = ("backslash", "parenright", "bracketright", "braceright", "less")


def apply(font):
    glyf = font["glyf"]
    for name in REVERSE:
        glyph = glyf[name]
        if glyph.numberOfContours != 1 or not glyph.flags[0] & 1 or glyph.program.getBytecode():
            raise ValueError(f"Unexpected contour or hinting in {name}")
        def signed_area():
            pen = AreaPen(None)
            glyph.draw(pen, glyf)
            return pen.value
        area = signed_area()
        if area <= 0:
            raise ValueError(f"Expected counterclockwise contour in {name}")
        # Keep the initial on-curve point, reverse every subsequent point.
        count = len(glyph.coordinates)
        indices = [0] + list(range(count - 1, 0, -1))
        glyph.coordinates = GlyphCoordinates(glyph.coordinates[i] for i in indices)
        glyph.flags = bytearray(glyph.flags[i] for i in indices)
        for var in font["gvar"].variations[name]:
            values = var.coordinates
            if len(values) != count + 4 or None in values:
                raise ValueError(f"Unexpected delta encoding in {name}")
            var.coordinates = [values[i] for i in indices] + values[-4:]
        if abs(area + signed_area()) > 0.00001:
            raise ValueError(f"Unexpected change in area for {name}")
