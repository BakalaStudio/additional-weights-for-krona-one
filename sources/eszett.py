"""Krona One capital sharp S and missing character outlines.

The five rows are editable masters in design units. Existing encoded
characters stay in place. Run before deriving HVAR.
"""
from math import hypot, sqrt
from fontTools.misc.roundTools import otRound
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation

# advance, vertical, top, diagonal, diagonal foot x, bowl right,
# bowl side, bowl depth, terminal x, box stroke
MASTERS = {
    300: (2040, 201, 174, 175, 1210, 1905, 208, 174, 734, 58),
    400: (2043, 238, 205, 206, 1251, 1912, 247, 208, 741, 66),
    500: (2046, 277, 237, 237, 1294, 1919, 288, 242, 748, 75),
    600: (2050, 317, 271, 270, 1339, 1926, 330, 277, 756, 84),
    700: (2055, 359, 306, 304, 1386, 1933, 374, 313, 765, 94),
}


def _quarter(pen, a, b, vertical, q):
    """Quadrant with axis tangents. Consecutive controls imply midpoints."""
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    r = [1 - t for t in reversed(q)]
    xy = zip(q, r) if vertical else zip(r, q)
    pen.qCurveTo(*[(x + dx * u, y + dy * v) for u, v in xy], b)


def _roundness(k):
    """Five quadratic controls interpolated across quarter-arc profiles."""
    return (0, .204 - .186 * k, .5 - .39 * k,
            .796 - .474 * k, .996 - .294 * k)


def _radius(dx,dy,q):
    return 4 * ((1 - q[-1]) * dx) ** 2 / (dy * q[1])


def capital(weight):
    """One clockwise outline. Keep extrema and tangent controls explicit."""
    aw, stem, top, diagonal, ankle, right, side, depth, tail, _ = MASTERS[weight]
    left, cap, apex, shoulder = 222, 1563, 1752, 928
    cross, waist, mid = 954, 896, 464
    # Both long edges of the diagonal share one slope. Its width is normal
    # to the stroke. The sharp junction at the bowl is a design corner.
    slope = (apex - ankle) / (cap - top - cross)
    span = diagonal * hypot(1, slope)
    cut = (ankle - span - (cross - waist) * slope, waist)
    join = (apex - span, cap - top)
    low = (1250, -22)
    lip = (tail, 91)
    bowl = (right, mid)
    opening = (tail + .41 * depth, lip[1] + .93 * depth)
    floor = (1260, -22 + depth)
    tip = (right - side, mid)
    roof = (1142, cross - top + 9)
    neck = (cut[0], roof[1] - 26)
    stem_outer = (left, shoulder)
    stem_inner = (left + stem, shoulder)
    arch = (915, cap)
    counter = (915, cap - top)
    outer_top = _roundness(.593 - .00009 * (weight-300))
    outer_low = _roundness(.579 + .00004 * (weight-300))
    inner_low = _roundness(.54)
    inner_top = _roundness(.585)
    low_radius = _radius(right - low[0], mid - low[1], outer_low)
    floor_radius = _radius(tip[0] - floor[0], mid - floor[1], inner_low)
    roof_radius = _radius(tip[0] - roof[0], roof[1] - mid, inner_top)
    p = TTGlyphPen(None)
    p.moveTo((left, 0))
    p.lineTo(stem_outer)
    _quarter(p, stem_outer, arch, True, (0, .089, .258, .502, .814))
    p.lineTo((apex, cap))
    p.lineTo((apex, cap - top))
    p.lineTo((ankle, cross))
    _quarter(p, (ankle, cross), bowl, False, outer_top)
    _quarter(p, bowl, low, True, outer_low)
    p.qCurveTo((low[0] - sqrt(.5 * low_radius * (lip[1] - low[1])), low[1]), lip)
    p.lineTo(opening)
    p.qCurveTo((floor[0] - sqrt(.5 * floor_radius * (opening[1] - floor[1])), floor[1]), floor)
    _quarter(p, floor, tip, False, inner_low)
    _quarter(p, tip, roof, True, inner_top)
    p.qCurveTo((roof[0] - sqrt(.5 * roof_radius * (roof[1] - neck[1])), roof[1]), neck)
    p.lineTo(cut)
    p.lineTo(join)
    p.lineTo(counter)
    _quarter(p, counter, stem_inner, False, (0, .095, .274, .521, .825))
    p.lineTo((left + stem, 0))
    p.closePath()
    glyph = p.glyph(round=otRound)
    # Keep the implied on-curve point between controls 20 and 21 exactly
    # on the baseline, preserving both the overshoot and the lower tangent.
    glyph.coordinates[20] = (glyph.coordinates[20][0], -glyph.coordinates[21][1])
    return glyph, aw


def notdef(weight):
    """Retain the 519-unit advance while introducing a hollow cap-height box."""
    w = MASTERS[weight][-1]
    l, r, h = 55, 464, 1563
    p = TTGlyphPen(None)
    for seq in [
        [(l, 0), (l, h), (r, h), (r, 0)],
        [(l + w, w), (r - w, w), (r - w, h - w), (l + w, h - w)],
    ]:
        p.moveTo(seq[0])
        for pt in seq[1:]:
            p.lineTo(pt)
        p.closePath()
    return p.glyph(), 519


def apply(font):
    """Append U+1E9E, replace only glyph 0, and write four cardinal tuples."""
    order = list(font.getGlyphOrder())
    if order[0] != '.notdef' or 'uni1E9E' in order or 0x1E9E in font.getBestCmap():
        raise ValueError('Expected the original Krona One .notdef and no U+1E9E')
    axis, = font['fvar'].axes
    if (axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) != ('wght', 300, 400, 700):
        raise ValueError('Unexpected design space for the capital and box')
    regions = {300: (-1, -1, 0), 500: (0, 1/3, 2/3),
               600: (1/3, 2/3, 1), 700: (2/3, 1, 1)}
    glyf = font['glyf']
    var = font['gvar'].variations
    for name, make in (('.notdef', notdef), ('uni1E9E', capital)):
        base, width = make(400)
        base.recalcBounds(glyf)
        glyf[name] = base
        font['hmtx'][name] = width, base.xMin
        tuples = []
        for w, region in regions.items():
            glyph, aw = make(w)
            if glyph.flags != base.flags or glyph.endPtsOfContours != base.endPtsOfContours:
                raise ValueError(f'{name} topology mismatch at {w}')
            deltas = [(x-u, y-v) for (x, y), (u, v) in zip(glyph.coordinates, base.coordinates)]
            deltas += [(0, 0), (aw-width, 0), (0, 0), (0, 0)]
            tuples.append(TupleVariation({'wght': region}, deltas))
        var[name] = tuples
    font.setGlyphOrder(order + ['uni1E9E'])
    for table in font['cmap'].tables:
        if table.isUnicode() and table.format in {4, 12}:
            table.cmap[0x1E9E] = 'uni1E9E'
