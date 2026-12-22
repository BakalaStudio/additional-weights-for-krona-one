"""Add Romanian T/t, zero-width accents and Latin mark attachment to Krona One.

Run once on the five-master VF, before the horizontal metrics table is built.
The spacing accents remain unchanged. Mark forms share their variable outlines.
"""
from copy import deepcopy
import unicodedata

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation


# Existing placement conventions derived from precomposed O/o, I/i and J/j.
# Values are the x positions of the attachment point in the source accent.
TOP = {
    0x0300: ("grave", 524, 563),
    0x0301: ("acute", 496, 672),
    0x0302: ("circumflex", 539, 664),
    0x0303: ("tilde", 618, 353),
    0x0304: ("macron", 596, 339),
    0x0306: ("breve", 531, 339),
    0x0307: ("dotaccent", 438, 339),
    0x0308: ("dieresis", 611, 796),
    0x030A: ("ring", 539, 339),
    0x030B: ("hungarumlaut", 553, 507),
    0x030C: ("caron", 639, 663),
}
BELOW = {0x0326: ("commaaccent", 391), 0x0327: ("cedilla", 381), 0x0328: ("ogonek", 765)}
ROMANIAN = {"Tcommaaccent": "uni021A", "tcommaaccent": "uni021B"}


def _append(font, name, glyph, width, variations, cp=None):
    order = list(font.getGlyphOrder())
    if name in order:
        raise ValueError("Duplicate glyph " + name)
    font["glyf"][name] = glyph
    font.setGlyphOrder(order + [name])
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (width, glyph.xMin)
    font["gvar"].variations[name] = variations
    font["maxp"].numGlyphs = len(order) + 1
    if cp is not None:
        for table in font["cmap"].tables:
            if table.isUnicode() and table.format in (4, 12):
                if table.cmap.get(cp, name) != name:
                    raise ValueError(f"Codepoint in use U+{cp:04X}")
                table.cmap[cp] = name


def _mark(font, name, source, x, cp=None):
    # No USE_MY_METRICS. A mark must not inherit the spacing accent advance.
    pen = TTGlyphPen(font["glyf"])
    pen.addComponent(source, (1, 0, 0, 1, -x, 0))
    _append(font, name, pen.glyph(), 0, [], cp)


def _narrow_accent(font, name, source):
    # The first contour of í / ì is the narrow accent. Reuse it for j so
    # both accents in Dutch íj́ have precisely the same shape and height.
    glyph = deepcopy(font["glyf"][source])
    if glyph.endPtsOfContours != [3, 7] or min(y for x, y in glyph.coordinates[:4]) < 1200:
        raise ValueError("Unexpected narrow accent in " + source)
    glyph.numberOfContours = 1
    glyph.endPtsOfContours = [3]
    glyph.coordinates = GlyphCoordinates((x - 341, y) for x, y in glyph.coordinates[:4])
    glyph.flags = glyph.flags[:4]
    variations = [TupleVariation(dict(v.axes), list(v.coordinates[:4]) + [(0, 0)] * 4)
                  for v in font["gvar"].variations[source]]
    _append(font, name, glyph, 0, variations)


def _dotless_iogonek(font):
    # Lithuanian į loses its dot before an above mark. Preserve all points
    # of the fused stem + ogonek and all four original metric deltas.
    source, name = "iogonek", "iogonek.dotless"
    glyph = deepcopy(font["glyf"][source])
    if glyph.endPtsOfContours != [19, 47] or min(y for x, y in glyph.coordinates[:20]) < 1200:
        raise ValueError("Unexpected iogonek dot")
    glyph.numberOfContours = 1
    glyph.endPtsOfContours = [27]
    glyph.coordinates = GlyphCoordinates(glyph.coordinates[20:])
    glyph.flags = glyph.flags[20:]
    variations = [TupleVariation(dict(v.axes), list(v.coordinates[20:]))
                  for v in font["gvar"].variations[source]]
    _append(font, name, glyph, font["hmtx"][source][0], variations)
    font["hmtx"][name] = font["hmtx"][source]


def _inherit_pairs(font):
    """Copy kerning relationships to the new related glyphs."""
    aliases = dict(ROMANIAN, iogonek="iogonek.dotless")
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 8 and sub.Format == 3:
                for coverage in sub.BacktrackCoverage + sub.InputCoverage + sub.LookAheadCoverage:
                    coverage.glyphs.extend(new for old, new in aliases.items()
                                           if old in coverage.glyphs)
                continue
            if lookup.LookupType == 2 and sub.Format == 1:
                for pairs in sub.PairSet:
                    by_name = {p.SecondGlyph: p for p in pairs.PairValueRecord}
                    for old, new in aliases.items():
                        if old in by_name:
                            record = deepcopy(by_name[old])
                            record.SecondGlyph = new
                            pairs.PairValueRecord.append(record)
                            pairs.PairValueCount += 1
            elif lookup.LookupType != 1:
                raise ValueError("Unexpected kerning lookup structure")
            coverage = sub.Coverage.glyphs
            for old, new in aliases.items():
                if old not in coverage:
                    continue
                i = coverage.index(old)
                if lookup.LookupType == 2:
                    sub.PairSet.append(deepcopy(sub.PairSet[i]))
                    sub.PairSetCount += 1
                elif sub.Format == 2:
                    sub.Value.append(deepcopy(sub.Value[i]))
                    sub.ValueCount += 1
                coverage.append(new)


def _features(font):
    glyf = font["glyf"]
    regular = [f"uni{cp:04X}" for cp in TOP]
    upper = [n + ".cap" for n in regular]
    narrow = ["uni0300.narrow", "uni0301.narrow"]
    top = regular + upper + narrow
    below = ["uni0326", "uni0327", "uni0328"]
    bases, caps = {}, []
    for cp, name in sorted(font.getBestCmap().items()):
        ch = chr(cp)
        if not ch.isalpha() or "LATIN" not in unicodedata.name(ch, ""):
            continue
        base = unicodedata.normalize("NFD", ch)[0]
        bases[name] = base
        if base.isupper() or base in "bdfhkltþħł":
            caps.append(name)
    bases["iogonek.dotless"] = "ı"
    if "dotlessj" not in bases:
        bases["dotlessj"] = "ȷ"
    # The mark is centred at its origin. Classic i/j and I/J have a stem
    # centre at 341 even though the lower tail extends to the left on J/j.
    def group(names):
        return "[" + " ".join(dict.fromkeys(names)) + "]"

    lines = [
        "languagesystem DFLT dflt;",
        "languagesystem latn dflt;",
        f"@Small = {group(regular)};",
        f"@Capital = {group(upper)};",
        f"@Tall = {group(caps)};",
        "feature ccmp {",
        "  lookup Dotless { sub [i j iogonek]' @Small by [dotlessi dotlessj iogonek.dotless]; } Dotless;",
        "  lookup Narrow { sub [dotlessi dotlessj iogonek.dotless] [uni0300 uni0301]' by [uni0300.narrow uni0301.narrow]; } Narrow;",
        "  lookup CapAccents { sub @Tall @Small' by @Capital; } CapAccents;",
        "} ccmp;",
        f"markClass {group(top)} <anchor 0 0> @top;",
        "markClass uni0326 <anchor 0 0> @commaBelow;",
        "markClass uni0327 <anchor 0 0> @cedillaBelow;",
        "markClass uni0328 <anchor 0 0> @hook;",
        "feature mark {",
        # The two capital acutes intersect at intermediate and heavy weights.
        # Make room only for this three-glyph sequence, even with kern off.
        "  lookup DutchAccents { pos Iacute' 88 J uni0301.cap; } DutchAccents;",
    ]
    # The top of the ogonek is designed to line up with a base's right foot.
    # Existing precomposed characters continue to use their original outlines.
    # Anchor reference heights are constant across the weight axis.
    # Keep existing placement when the Regular outline moves by a few units.
    anchor_min = {'y': -528, 'ygrave': -528, 'yacute': -528, 'ycircumflex': -528, 'ydieresis': -528}
    anchor_max = {'Aring': 2029, 'Uring': 2029, 'gcommaaccent': 1652, 'uni030A.cap': 2029}
    for name, base in bases.items():
        glyph = glyf[name]
        top_y = anchor_max.get(name, glyph.yMax)
        middle = round((glyph.xMin + glyph.xMax) / 2)
        x = 341 if base in "IiJjıȷ" else middle
        if base == 't':
            x = 511
        if base == 'f':
            x = 610
        # Existing precomposed above accents need room for the next mark.
        top_shift = 0
        if top_y > (1650 if name in caps else 1300) and name not in ("i", "j"):
            top_shift = top_y + 64 - (1563 if name in caps else 1280)
        bottom = min(0, anchor_min.get(name, glyph.yMin) + 20)
        comma = {"T": 847, "t": 515, "S": 1012, "s": 742}.get(base, x)
        cedilla = {"c": 758, "s": 741}.get(base, x)
        right = glyph.xMax if base in "AaEeIiıUuLl" else x + 160
        lines.append(f"pos base {name} <anchor {x} {top_shift}> mark @top "
                     f"<anchor {comma} {bottom}> mark @commaBelow "
                     f"<anchor {cedilla} {bottom}> mark @cedillaBelow "
                     f"<anchor {right} {bottom}> mark @hook;")
    lines += ["} mark;", "feature mkmk {"]
    for name in top:
        # Leave space for a second, lower-case-form accent, including Bold.
        lines.append(f"pos mark {name} <anchor 0 {anchor_max.get(name, glyf[name].yMax) - 1160}> mark @top;")
    for name in below:
        y = glyf[name].yMin - 200
        lines.append(f"pos mark {name} <anchor 0 {y}> mark @commaBelow "
                     f"<anchor 0 {y}> mark @cedillaBelow <anchor 0 {y}> mark @hook;")
    lines += ["} mkmk;"]
    return "\n".join(lines)


def _attach(font):
    # Compile in isolation. Keep the VF's original GDEF variation indices,
    # kern lookup numbers and all contextual-positioning references intact.
    scratch = TTFont()
    scratch.setGlyphOrder(list(font.getGlyphOrder()))
    addOpenTypeFeaturesFromString(scratch, _features(font))
    old = font["GPOS"].table
    new = scratch["GPOS"].table
    old_features = old.FeatureList.FeatureRecord
    new_features = new.FeatureList.FeatureRecord
    if [rec.FeatureTag for rec in old_features] != ["kern"] or "GSUB" in font:
        raise ValueError("Expected Krona One's original kern-only layout")
    if [rec.FeatureTag for rec in new_features] != ["mark", "mkmk"]:
        raise ValueError("Unexpected mark features")
    if font["GDEF"].table.GlyphClassDef is not None:
        raise ValueError("Unexpected pre-existing glyph class definitions")
    for lookup in new.LookupList.Lookup:
        if lookup.LookupType == 8:
            for sub in lookup.SubTable:
                if sub.Format == 1:
                    rules = [r for group in sub.ChainPosRuleSet if group for r in group.ChainPosRule]
                elif sub.Format == 3:
                    rules = [sub]
                else:
                    raise ValueError("Unexpected contextual positioning format")
                for rule in rules:
                    for record in rule.PosLookupRecord:
                        record.LookupListIndex += old.LookupList.LookupCount
    for rec in new_features:
        feature = rec.Feature
        feature.LookupListIndex = [n + old.LookupList.LookupCount for n in feature.LookupListIndex]
    old.LookupList.Lookup += new.LookupList.Lookup
    old.LookupList.LookupCount = len(old.LookupList.Lookup)
    old_features.extend(new_features)
    old.FeatureList.FeatureCount = len(old_features)
    for rec in old.ScriptList.ScriptRecord:
        lang = rec.Script.DefaultLangSys
        if rec.ScriptTag in ("DFLT", "latn"):
            lang.FeatureIndex.extend([1, 2])
            lang.FeatureCount = len(lang.FeatureIndex)
    font["GDEF"].table.GlyphClassDef = scratch["GDEF"].table.GlyphClassDef
    font["GSUB"] = scratch["GSUB"]


def apply(font):
    """Append Romanian letters, combining marks and contextual forms in place."""
    for old, new in ROMANIAN.items():
        glyph = deepcopy(font["glyf"][old])
        if [c.glyphName for c in glyph.components] != [old[0], "commaaccent"]:
            raise ValueError("Check Romanian T source " + old)
        _append(font, new, glyph, font["hmtx"][old][0],
                deepcopy(font["gvar"].variations[old]), int(new[3:], 16))
    _dotless_iogonek(font)
    _inherit_pairs(font)
    for cp, (source, x, _) in TOP.items():
        _mark(font, f"uni{cp:04X}", source, x, cp)
    for cp, (source, x) in BELOW.items():
        _mark(font, f"uni{cp:04X}", source, x, cp)
    for cp, (source, _, cap_x) in TOP.items():
        _mark(font, f"uni{cp:04X}.cap", source + ".cap", cap_x)
    _narrow_accent(font, "uni0300.narrow", "igrave")
    _narrow_accent(font, "uni0301.narrow", "iacute")
    _attach(font)
