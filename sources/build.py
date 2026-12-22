"""Build Krona One from five editable, point-compatible quadratic UFO masters."""
from io import BytesIO
from pathlib import Path
import eszett, attachments, horizontal, metadata
from types import SimpleNamespace
import sys
from spacing import add_drift_spacing
from spacing import add_word_spacing, add_light_spacing, add_bold_spacing, add_collision_spacing

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.feaLib.builder import addOpenTypeFeatures
from fontTools.feaLib.parser import Parser
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._f_v_a_r import Axis, NamedInstance
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ufoLib import UFOReader
from fontTools.varLib import builder as var_builder

STYLES = {300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold"}


def load_master(path, template):
    """Restore point order, component flags and original sidebearing offsets from UFO."""
    font = TTFont(recalcTimestamp=False)
    font.importXML(template)
    order = font.getGlyphOrder()
    glyf = font["glyf"] = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = {}
    font["loca"] = newTable("loca")
    hmtx = font["hmtx"] = newTable("hmtx")
    hmtx.metrics = {}
    with UFOReader(path) as reader:
        source = reader.getGlyphSet()
        if set(source.keys()) != set(order):
            raise ValueError(f"Glyph set mismatch: {path}")
        for name in order:
            meta = SimpleNamespace(width=0, lib={})
            pen = TTGlyphPointPen(source, handleOverflowingTransforms=False)
            source.readGlyph(name, glyphObject=meta, pointPen=pen)
            glyph = pen.glyph()
            saved_flags = meta.lib.get("org.krona.componentFlags", [])
            if glyph.isComposite():
                if len(saved_flags) != len(glyph.components):
                    raise ValueError(f"{name}: component count changed")
                for component, flags in zip(glyph.components, saved_flags):
                    component.flags = flags
            glyf[name] = glyph
            hmtx[name] = (int(meta.width), meta.lib.get("org.krona.lsbMinusXMin", 0))
    # LSB follows the edited minimum x, plus the source's intentional offset.
    for name in order:
        glyf[name].recalcBounds(glyf)
        advance, offset = hmtx[name]
        hmtx[name] = (advance, getattr(glyf[name], "xMin", 0) + offset)
    return font


def names(font):
    text = {1:"Krona One", 2:"Regular", 3:"1.051;KronaOne;Variable",
            4:"Krona One", 5:"Version 1.051", 6:"KronaOne-Regular",
            16:"Krona One", 17:"Regular", 18:"Krona One", 25:"KronaOne"}
    for name_id, value in text.items():
        font["name"].removeNames(nameID=name_id)
        font["name"].setName(value, name_id, 3, 1, 0x409)
        font["name"].setName(value, name_id, 1, 0, 0)
    font["head"].fontRevision = 1.051
    font["head"].macStyle &= ~3
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~(1 | 32)) | 64
    font["OS/2"].usWeightClass = 400


def master_regions(locations, spec):
    def normalized(w):
        extent = spec.default - spec.minimum if w < spec.default else spec.maximum - spec.default
        return (w - spec.default) / extent
    result = {}
    for i, w in enumerate(locations):
        if w != spec.default:
            adjacent = (locations[max(0, i-1)], w, locations[min(len(locations)-1, i+1)])
            result[w] = {spec.tag: tuple(normalized(v) for v in adjacent)}
    return result


def apply_kern_regions(font, spec, regions, feature):
    """Reproduce the UFO designspace's per-master kerning at exact peaks."""
    reg = var_builder.buildVarRegionList(list(regions.values()), [spec.tag])
    def values_to_deltas(values):
        return [values[w] - values[spec.default] for w in regions]
    # feaLib's hierarchical region decomposition can round a model residual and change
    # a source pair by one unit. Replace that decomposition with four cardinal regions.
    ast = Parser(feature).parse()
    kern = next(s for s in ast.statements if getattr(s, "name", None) == "kern")
    exact = {}
    for pair in kern.statements:
        left, = pair.glyphs1.glyphSet()
        right, = pair.glyphs2.glyphSet()
        exact[left, right] = {dict(loc)[spec.tag]: v for loc, v in pair.valuerecord1.xAdvance.values.items()}
    rows, indices = [], {}
    pairs = font["GPOS"].table.LookupList.Lookup[0].SubTable[0]
    for left, pairset in zip(pairs.Coverage.glyphs, pairs.PairSet):
        for pair in pairset.PairValueRecord:
            values = exact[left, pair.SecondGlyph]
            delta = tuple(values_to_deltas(values))
            if delta not in indices:
                indices[delta] = len(rows)
                rows.append(delta)
            pair.Value1.XAdvance = values[spec.default]
            pair.Value1.XAdvDevice = var_builder.buildVarDevTable(indices[delta])
    data = var_builder.buildVarData(list(range(len(regions))), rows, optimize=False)
    font["GDEF"].table.VarStore = var_builder.buildVarStore(reg, [data])


def build(source_dir, output):
    design = DesignSpaceDocument.fromfile(source_dir / "KronaOne.designspace")
    spec, = design.axes
    masters = {s.location[spec.name]: load_master(s.path, source_dir / "font-tables.ttx")
               for s in design.sources}
    # A shared component can preserve perfect symmetry with the wrong orientation.
    for w, master in masters.items():
        for name, side in (("guilsinglleft", -1), ("guilsinglright", 1),
                           ("guillemotleft", -1), ("guillemotright", 1)):
            glyf = master["glyf"]
            pts, ends, flags = glyf[name].getCoordinates(glyf)
            start = 0
            for end in ends:
                xs = [x for x,y in pts[start:end+1]]
                ys = [y for x,y in pts[start:end+1]]
                tip = min(xs) if side < 0 else max(xs)
                if len(xs) != 6 or xs.count(tip) != 1 or abs(2*ys[xs.index(tip)] - max(ys) - min(ys)) > 2:
                    raise ValueError(f"Incorrect guillemet direction at {name} / {w}")
                start = end+1
        # A half turn preserves winding. Only the accent in U+0123 turns.
        base, accent = master["glyf"]["gcommaaccent"].components
        name, matrix = accent.getComponentInfo()
        if (base.glyphName != "g" or name != "commaaccent"
                or matrix[:4] != (-1, 0, 0, -1)):
            raise ValueError(f"Unexpected Latvian g accent at {w}")
    center = masters[spec.default]
    names(center)
    axis = Axis()
    axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue = spec.tag, spec.minimum, spec.default, spec.maximum
    axis.flags = 0
    axis.axisNameID = center["name"].addName(spec.name)
    fvar = center["fvar"] = newTable("fvar")
    fvar.axes = [axis]
    stat = []
    for desc in design.instances:
        weight = desc.location[spec.name]
        style = desc.styleName
        instance = NamedInstance()
        instance.subfamilyNameID = center["name"].addName(style)
        instance.postscriptNameID = center["name"].addName("KronaOne-" + style)
        instance.coordinates = {spec.tag: weight}
        fvar.instances.append(instance)
        stat.append(dict(value=weight, name=style, flags=2 if weight == spec.default else 0))
    buildStatTable(center, [dict(tag=spec.tag, name=spec.name, values=stat)])
    gvar = center["gvar"] = newTable("gvar")
    gvar.version, gvar.reserved, gvar.variations = 1, 0, {}
    # Adjacent triangular supports: every named master is reproduced directly at its peak.
    locations = sorted(masters)
    regions = master_regions(locations, spec)
    for name in center.getGlyphOrder():
        source_points = {w: font["glyf"]._getCoordinatesAndControls(name, font["hmtx"].metrics)
                         for w, font in masters.items()}
        base, ctl = source_points[spec.default]
        tuples = []
        for weight, support in regions.items():
            pts, other = source_points[weight]
            if ctl != other or len(pts) != len(base):
                raise ValueError(f"Incompatible topology at {name} / {weight}")
            deltas = [(int(x - a), int(y - b)) for (x, y), (a, b) in zip(pts, base)]
            if any(delta != (0, 0) for delta in deltas):
                tuples.append(TupleVariation(support, deltas))
        gvar.variations[name] = tuples
    # kerning.fea uses master-keyed variable values and compiles GPOS + GDEF.
    addOpenTypeFeatures(center, source_dir / "kerning.fea")
    apply_kern_regions(center, spec, regions, source_dir / "kerning.fea")
    # The four phantom points in each gvar tuple already carry the UFO advances and
    # sidebearings. Build HVAR only after applying all spacing adjustments.
    add_light_spacing(center, source_dir / "spacing.json")
    add_bold_spacing(center, source_dir / "bold-spacing.json")
    add_collision_spacing(center, source_dir / "collision-spacing.json")
    add_word_spacing(center, source_dir / "word-spacing.json")
    add_drift_spacing(center, source_dir / "drift-spacing.json")
    add_word_spacing(center, source_dir / "symbol-spacing.json")
    add_drift_spacing(center, source_dir / "accent-spacing.json")
    add_drift_spacing(center, source_dir / "merge-spacing.json")
    add_drift_spacing(center, source_dir / "corners-spacing.json")
    from spacing import add_pace
    add_pace(center,source_dir / "pace.json")
    center["OS/2"].recalcAvgCharWidth(center)
    center.recalcTimestamp = False
    # Freeze quadratic master rounding before deriving the added glyphs.
    intermediate = BytesIO()
    center.save(intermediate)
    intermediate.seek(0)
    font = TTFont(intermediate, recalcTimestamp=False)
    eszett.apply(font)
    attachments.apply(font)
    import technical
    metadata.apply(font)
    technical.apply(font)
    import symbols
    symbols.apply(font)
    import extended
    extended.apply(font)
    import composed
    composed.apply(font)
    horizontal.apply(font)
    import winding
    winding.apply(font)
    import rhythm, json
    rhythm.apply(font,json.loads((source_dir/'rhythm.json').read_text(encoding='utf-8')))
    import axis_map
    axis_map.apply(font, locations)
    font.save(output)


if __name__ == "__main__":
    home = Path(__file__).resolve().parent
    build(home / "sources", Path(sys.argv[1]) if len(sys.argv) > 1 else home / "KronaOne[wght].ttf")
