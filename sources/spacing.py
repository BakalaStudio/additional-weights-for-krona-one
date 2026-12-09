"""Install contextual spacing for letters that have a protected neighbour."""
import json
from collections import defaultdict

from fontTools.otlLib import builder
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib import builder as var_builder


def context(glyph_map, lefts, rights=(), lookup_index=None):
    rule = ot.ChainContextPos()
    rule.Format = 3
    rule.BacktrackCoverage = []
    rule.InputCoverage = [builder.buildCoverage(lefts, glyph_map)]
    rule.LookAheadCoverage = [builder.buildCoverage(rights, glyph_map)] if rights else []
    rule.PosLookupRecord = []
    if lookup_index is not None:
        record = ot.PosLookupRecord()
        record.SequenceIndex = 0
        record.LookupListIndex = lookup_index
        rule.PosLookupRecord.append(record)
    rule.BacktrackGlyphCount = 0
    rule.InputGlyphCount = 1
    rule.LookAheadGlyphCount = len(rule.LookAheadCoverage)
    rule.PosCount = len(rule.PosLookupRecord)
    return rule


def add_light_spacing(font, filepath):
    add_spacing(font, json.loads(filepath.read_text())['protect_after'], -1, -10)


def add_bold_spacing(font, filepath):
    for rule in json.loads(filepath.read_text()):
        add_spacing(font, rule['protect_after'], 1, rule['delta'])


def add_spacing(font, protected, peak, delta):
    glyph_map = font.getReverseGlyphMap()
    store = font['GDEF'].table.VarStore
    region_id, = [
        i for i, region in enumerate(store.VarRegionList.Region)
        if region.VarRegionAxis[0].PeakCoord == peak
    ]
    # Each delta is active at one endpoint only. This affects the
    # standard kern feature only; the protected pairs keep their source origin.
    item = len(store.VarData)
    store.VarData.append(var_builder.buildVarData([region_id], [[delta]], optimize=False))
    store.VarDataCount = len(store.VarData)
    value = builder.buildValue({'XAdvance': 0, 'XAdvDevice': var_builder.buildVarDevTable(item << 16)})
    singles = builder.buildSinglePosSubtable({name: value for name in protected}, glyph_map)
    layout = font['GPOS'].table
    lookups = layout.LookupList.Lookup
    index = len(lookups)
    lookups.append(builder.buildLookup([singles], table='GPOS'))

    # Matching a protected pair consumes the current letter without positioning
    # it. The fallback also applies to final and isolated letters.
    by_rights = defaultdict(list)
    for left, rights in protected.items():
        if rights:
            by_rights[tuple(sorted(rights))].append(left)
    rules = [context(glyph_map, lefts, rights) for rights, lefts in sorted(by_rights.items())]
    rules.append(context(glyph_map, protected, lookup_index=index))
    contextual_index = len(lookups)
    lookups.append(builder.buildLookup(rules, table='GPOS'))
    layout.LookupList.LookupCount = len(lookups)
    for record in layout.FeatureList.FeatureRecord:
        if record.FeatureTag == 'kern':
            record.Feature.LookupListIndex.append(contextual_index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def add_collision_spacing(font, filepath):
    """Add a separate, cumulative kern pass. A zero second value allows chaining."""
    store = font['GDEF'].table.VarStore
    peaks = [r.VarRegionAxis[0].PeakCoord for r in store.VarRegionList.Region]
    assert [round(p, 3) for p in peaks] == [-1, .333, .667, 1]
    # The first positive-area intersection in lcaron + breve occurs
    # three F2Dot14 steps past the locked SemiBold coordinate. Ramp one
    # unit there and let it fade to zero at Bold, without changing 600.
    micro = var_builder.buildVarRegion({'wght': (10923/16384,10926/16384,1.0)}, ['wght'])
    store.VarRegionList.Region.append(micro)
    store.VarRegionList.RegionCount = len(store.VarRegionList.Region)
    outer = len(store.VarData)
    records, indices = {}, {}
    for left, right, light, regular, medium, semibold, bold, nudge in json.loads(filepath.read_text()):
        delta = tuple(v - regular for v in [light, medium, semibold, bold]) + (nudge,)
        inner = indices.setdefault(delta, len(indices))
        val = builder.buildValue(dict(XAdvance=regular,
              XAdvDevice=var_builder.buildVarDevTable((outer << 16) | inner)))
        records[left, right] = val, None
    store.VarData.append(var_builder.buildVarData(list(range(5)), list(indices), optimize=True))
    store.VarDataCount = len(store.VarData)
    table = builder.buildPairPosGlyphsSubtable(records, font.getReverseGlyphMap())
    layout = font['GPOS'].table
    lookups = layout.LookupList.Lookup
    idx = len(lookups)
    lookups.append(builder.buildLookup([table], table='GPOS'))
    layout.LookupList.LookupCount = len(lookups)
    for record in layout.FeatureList.FeatureRecord:
        if record.FeatureTag == 'kern':
            record.Feature.LookupListIndex.append(idx)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def add_word_spacing(font, filepath):
    """Cap inherited overlap for the five reviewed pairs, leaving 600 at zero."""
    spec = json.loads(filepath.read_text())
    store = font['GDEF'].table.VarStore
    regions = store.VarRegionList.Region
    start = len(regions)
    for tri in spec['regions']:
        regions.append(var_builder.buildVarRegion({'wght':tuple(n/16384 for n in tri)}, ['wght']))
    store.VarRegionList.RegionCount = len(regions)
    outer = len(store.VarData)
    records, indices = {}, {}
    for left, right, *row in spec['pairs']:
        inner = indices.setdefault(tuple(row), len(indices))
        val = builder.buildValue(dict(XAdvance=0,
              XAdvDevice=var_builder.buildVarDevTable((outer << 16) | inner)))
        records[left, right] = val, None
    store.VarData.append(var_builder.buildVarData(list(range(start,len(regions))), list(indices), optimize=True))
    store.VarDataCount = len(store.VarData)
    table = builder.buildPairPosGlyphsSubtable(records, font.getReverseGlyphMap())
    layout = font['GPOS'].table
    lookups = layout.LookupList.Lookup
    idx = len(lookups)
    lookups.append(builder.buildLookup([table], table='GPOS'))
    layout.LookupList.LookupCount = len(lookups)
    for record in layout.FeatureList.FeatureRecord:
        if record.FeatureTag == 'kern':
            record.Feature.LookupListIndex.append(idx)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def add_drift_spacing(font, filepath):
    """Local variable pair offsets for drift. 600 stays fixed."""
    spec = json.loads(filepath.read_text())
    store = font['GDEF'].table.VarStore
    regions = store.VarRegionList.Region
    start = len(regions)
    for tri in spec['regions']:
        regions.append(var_builder.buildVarRegion({'wght':tuple(n/16384 for n in tri)}, ['wght']))
    store.VarRegionList.RegionCount = len(regions)
    outer = len(store.VarData)
    records, indices = {}, {}
    for left, right, base, *row in spec['pairs']:
        inner = indices.setdefault(tuple(row), len(indices))
        val = builder.buildValue(dict(XAdvance=base,
              XAdvDevice=var_builder.buildVarDevTable((outer << 16) | inner)))
        records[left, right] = val, None
    store.VarData.append(var_builder.buildVarData(list(range(start,len(regions))), list(indices), optimize=True))
    store.VarDataCount = len(store.VarData)
    table = builder.buildPairPosGlyphsSubtable(records, font.getReverseGlyphMap())
    layout = font['GPOS'].table
    lookups = layout.LookupList.Lookup
    idx = len(lookups)
    lookups.append(builder.buildLookup([table], table='GPOS'))
    layout.LookupList.LookupCount = len(lookups)
    for record in layout.FeatureList.FeatureRecord:
        if record.FeatureTag == 'kern':
            record.Feature.LookupListIndex.append(idx)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)

def add_pace(font, filepath):
    glyph_map = font.getReverseGlyphMap()
    store = font['GDEF'].table.VarStore
    data = json.loads(filepath.read_text())
    protected = data["protect"]
    item = len(store.VarData)
    rows,values={},{}
    for name,(r,m,b) in data['offset'].items():
        row=(-r,m-r,-r,b-r)
        idx=rows.setdefault(row,len(rows))
        values[name]=builder.buildValue({'XAdvance':r,'XAdvDevice':var_builder.buildVarDevTable((item<<16)|idx)})
    store.VarData.append(var_builder.buildVarData([0,1,2,3],list(rows),optimize=False))
    store.VarDataCount=len(store.VarData)
    singles=builder.buildSinglePosSubtable(values,glyph_map)
    layout = font['GPOS'].table
    lookups = layout.LookupList.Lookup
    index = len(lookups)
    lookups.append(builder.buildLookup([singles], table='GPOS'))

    # Matching a protected pair consumes the current letter without positioning
    # it. The fallback also applies to final and isolated letters.
    by_rights = defaultdict(list)
    for left, rights in protected.items():
        if rights:
            by_rights[tuple(sorted(rights))].append(left)
    rules = [context(glyph_map, lefts, rights) for rights, lefts in sorted(by_rights.items())]
    rules.append(context(glyph_map, protected, lookup_index=index))
    contextual_index = len(lookups)
    lookups.append(builder.buildLookup(rules, table='GPOS'))
    layout.LookupList.LookupCount = len(lookups)
    for record in layout.FeatureList.FeatureRecord:
        if record.FeatureTag == 'kern':
            record.Feature.LookupListIndex.append(contextual_index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


