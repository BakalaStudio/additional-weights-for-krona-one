"""Export corrections for Krona One, applied before HVAR generation."""
from copy import deepcopy
from fontTools.ttLib import newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph

OLD, NBSP = "nonbreakingspace", "uni00A0"
SEPARATORS = {0x2028: "uni2028", 0x2029: "uni2029"}
EMPTY = {".null", "nonmarkingreturn"} | {
    f"uni{n:04d}" for n in range(1, 20)
}


def rename_coverage(table):
    """Both SinglePos and contextual lookups refer to the original slot."""
    count = 0
    if hasattr(table, "glyphs"):
        if EMPTY.intersection(table.glyphs):
            raise ValueError("An obsolete slot is used in layout")
        if OLD in table.glyphs:
            table.glyphs[table.glyphs.index(OLD)] = NBSP
            count += 1
    return count + sum(rename_coverage(x.value) for x in table.iterSubTables())


def apply(font):
    font.ensureDecompiled()
    order = font.getGlyphOrder()
    cmap = font.getBestCmap().copy()
    if (cmap[0xA0] != OLD or EMPTY.intersection(cmap.values())
            or not EMPTY.issubset(order) or set(SEPARATORS).intersection(cmap)):
        raise ValueError("Unexpected input encoding")
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    var = font["gvar"].variations
    # Remove only the empty SHY before HVAR and final cmap.
    shy = "uni00AD"
    if (cmap.pop(0x00AD) != shy or shy in cmap.values() or shy not in order
            or glyf[shy].numberOfContours or metrics[shy] != (1229, 0) or var.get(shy)):
        raise ValueError("Unexpected soft hyphen source")
    del glyf.glyphs[shy], metrics[shy]
    var.pop(shy, None)
    order = [n for n in order if n != shy]
    if rename_coverage(font["GPOS"].table) != 2:
        raise ValueError("Check NBSP positioning rules")
    for n in EMPTY:
        if glyf[n].numberOfContours or metrics[n] != (0, 0) or var.get(n):
            raise ValueError(f"Nonempty legacy slot {n}")
        del glyf.glyphs[n], metrics[n]
        var.pop(n, None)

    # An anomalous left bearing in the empty source glyph moves both
    # phantom points equally. Keep the original advance on every support.
    def advances(name):
        result = []
        for t in var[name]:
            left, right = t.coordinates[-4:-2]
            advance = right[0] - left[0]
            if advance:
                result.append((t.axes, advance))
        return metrics[name][0], result

    if glyf[OLD].numberOfContours or advances(OLD) != advances("space"):
        raise ValueError("The two space advances differ")
    glyf.glyphs[NBSP] = glyf.glyphs.pop(OLD)
    del var[OLD], metrics[OLD]
    var[NBSP] = deepcopy(var["space"])
    metrics[NBSP] = metrics["space"]
    cmap[0xA0] = NBSP
    for cp, name in SEPARATORS.items():
        glyf.glyphs[name] = Glyph()
        var[name] = []
        metrics[name] = (0, 0)
        cmap[cp] = name

    final = [NBSP if n == OLD else n for n in order if n not in EMPTY]
    final.extend(SEPARATORS.values())
    font.setGlyphOrder(final)
    font["maxp"].numGlyphs = len(final)
    font["post"].extraNames = []
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap = cmap.copy()
        elif (table.platformID, table.platEncID, table.format) == (1, 0, 6):
            # The old format 6 map used glyph indices as character codes.
            table.cmap = {}
            for byte in range(32, 256):
                cp = ord(bytes([byte]).decode("mac_roman"))
                if byte != 127 and cp in cmap:
                    table.cmap[byte] = cmap[cp]
        else:
            raise ValueError("Unexpected character mapping subtable")

    font["OS/2"].recalcUnicodeRanges(font)
    font["OS/2"].recalcAvgCharWidth(font)
    gasp = font["gasp"] = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {65535: 15}
    font["meta"] = newTable("meta")
    font["meta"].data = {"dlng": "Latn", "slng": "Latn"}
