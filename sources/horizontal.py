"""Resolve mirrored composites and derive HVAR from the final gvar advances."""
from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib import builder


def _materialize_reflection(font, target, source):
    """Reflect one simple source at all masters, then restore its winding."""
    glyf = font["glyf"]
    component, = glyf[target].components
    base = glyf[source]
    name, (xx, xy, yx, yy, dx, dy) = component.getComponentInfo()
    # The input stores -16383/16384 for the mirrored axis. Its coordinates
    # round to the exact integer reflection at the five master locations.
    if (name != source or base.isComposite() or xy or yx or xx * yy >= 0
            or max(abs(abs(xx)-1), abs(abs(yy)-1)) > 1/16384):
        raise ValueError(f"Unexpected mirror in {target}")
    sx, sy = otRound(xx), otRound(yy)
    indices = []
    first = 0
    for end in base.endPtsOfContours:
        indices.append(first)
        indices.extend(range(end, first, -1))
        first = end + 1

    glyph = Glyph()
    glyph.endPtsOfContours = base.endPtsOfContours[:]
    glyph.numberOfContours = len(glyph.endPtsOfContours)
    glyph.coordinates = GlyphCoordinates(
        (sx*base.coordinates[i][0] + dx, sy*base.coordinates[i][1] + dy)
        for i in indices
    )
    glyph.flags = bytearray(base.flags[i] for i in indices)
    glyph.program = Program()
    glyph.program.fromBytecode(b"")
    glyph.recalcBounds(glyf)
    if glyph.xMin != glyf[target].xMin:
        raise ValueError(f"Sidebearing reference moved in {target}")

    variations = font["gvar"].variations
    # Retain the target's own phantom points and component translations.
    regions = {}
    for name in (source, target):
        for var in variations[name]:
            key = tuple(sorted(var.axes.items()))
            regions.setdefault(key, {})[name] = var.coordinates
    new_tuples = []
    for key, pair in regions.items():
        src = pair.get(source, [(0, 0)] * (len(indices)+4))
        original = pair.get(target, [(0, 0)] * 5)
        if None in src or None in original:
            raise ValueError(f"Expected explicit master coordinates for {target}")
        tx, ty = original[0]
        points = [(sx*src[i][0]+tx, sy*src[i][1]+ty) for i in indices]
        new_tuples.append(TupleVariation(dict(key), points + original[-4:]))
    glyf[target] = glyph
    variations[target] = new_tuples


def _fix_reflections(font):
    """Use two translated copies of the repaired single right guillemet."""
    glyf = font["glyf"]
    single, = glyf["guilsinglright"].components
    for component in glyf["guillemotright"].components:
        if (component.glyphName != single.glyphName
                or component.transform != single.transform):
            raise ValueError("Incompatible guillemet components")
        component.glyphName = "guilsinglright"
        component.x -= single.x
        component.y -= single.y
        del component.transform
    if any(v.coordinates[0] != (0, 0) for v in font["gvar"].variations["guilsinglright"]):
        raise ValueError("Single guillemet has independent component motion")
    _materialize_reflection(font, "guilsinglright", "guilsinglleft")
    _materialize_reflection(font, "exclamdown", "exclam")
    _materialize_reflection(font, "greaterequal", "lessequal")
    glyf["guillemotright"].recalcBounds(glyf)


def _add_hvar(font):
    """Compute per-glyph advance deltas after every spacing adjustment."""
    names = font.getGlyphOrder()
    axes = [axis.axisTag for axis in font["fvar"].axes]
    regions, rows = {}, []
    for name in names:
        changes = {}
        for variation in font["gvar"].variations.get(name, []):
            # Tuples may move both ends of the advance by the same amount.
            # A missing phantom delta has value zero.
            left, right = variation.coordinates[-4:-2]
            advance = (right or (0, 0))[0] - (left or (0, 0))[0]
            if advance:
                # Reopened gvar tuples already use 2.14 precision. Newly
                # drawn glyphs can still have unrounded supports (e.g. 1/3).
                key = tuple(
                    (tag, tuple(floatToFixedToFloat(x, 14) for x in support))
                    for tag, support in sorted(variation.axes.items())
                )
                i = regions.setdefault(key, len(regions))
                changes[i] = changes.get(i, 0) + advance
        rows.append(changes)

    # Identical rows can share one variation index. Leave LSB and RSB
    # mappings absent so they continue to come from the variable outlines.
    unique, mapping = {}, []
    for changes in rows:
        row = tuple(changes.get(i, 0) for i in range(len(regions)))
        mapping.append(unique.setdefault(row, len(unique)))
    region_list = builder.buildVarRegionList([dict(r) for r in regions], axes)
    data = builder.buildVarData(list(range(len(regions))), list(unique))
    table = newTable("HVAR")
    hvar = table.table = ot.HVAR()
    hvar.Version = 0x00010000
    hvar.VarStore = builder.buildVarStore(region_list, [data])
    hvar.AdvWidthMap = builder.buildVarIdxMap(mapping, names)
    hvar.LsbMap = hvar.RsbMap = None
    font["HVAR"] = table


def apply(font):
    """Run once, after all glyph additions and final spacing corrections."""
    _fix_reflections(font)
    _add_hvar(font)


def compensate_origins(font):
    """Optional alternative for layout engines that ignore the gvar origin
    with HVAR present. This changes raw points, so it is excluded from apply().
    Only use with these standalone (non-component) outlines.
    """
    names = {"at", "iogonek", "paragraph", "ordfeminine", "section"}
    for name in font.getGlyphOrder():
        g = font["glyf"][name]
        if g.isComposite() and (name in names or any(c.glyphName in names for c in g.components)):
            raise ValueError("Origin correction would affect a component")
    for name in names:
        for var in font["gvar"].variations[name]:
            shift = var.coordinates[-4][0]
            if shift:
                # Subtract the same delta from the outline and both horizontal
                # phantom points. This leaves each advance delta unchanged.
                var.coordinates = [(x-shift, y) for x, y in var.coordinates[:-2]] + var.coordinates[-2:]
