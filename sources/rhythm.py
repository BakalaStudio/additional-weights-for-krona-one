"""Compile the measured rhythm after inheritance, without changing hmtx or gvar."""
from collections import defaultdict
from fontTools.otlLib import builder as ot
from fontTools.varLib import builder as vb
from spacing import context

def apply(font, data):
    cmap = font.getBestCmap()
    gm = font.getReverseGlyphMap()
    def glyph(c):
        return cmap[ord(c)]
    def group(codes):
        return set(map(glyph, codes))
    alphabet = group(data['alphabet'])
    excluded = {glyph(a):group(s) for a,s in data['freeze'].items()}
    special = {(glyph(a),glyph(b)):v for (a,b),v in data['pairs'].items()}
    ordinary = {glyph(a):v for a,v in data['defaults'].items()}
    def targeted(a,b):
        return a in ordinary and b in alphabet and b not in excluded.get(a,())
    assert all(targeted(a,b) for a,b in special)
    layout = font['GPOS'].table
    lookups = layout.LookupList.Lookup
    kern, = [f.Feature for f in layout.FeatureList.FeatureRecord if f.FeatureTag=='kern']
    def groups(defaults,skip):
        # Group left glyphs with identical right-side coverage.
        rows = defaultdict(list)
        for a in sorted(defaults):
            rights = alphabet.difference(skip.get(a,()))
            if rights:
                rows[tuple(sorted(rights))].append(a)
        return rows.items()
    # Keep old rules for excluded contexts, including marks and end-of-run.
    # Remove each old explicit pair once, after all composite lookups were copied.
    active = []
    for n in kern.LookupListIndex:
        lookup = lookups[n]
        if lookup.LookupType == 8:
            assert all(s.Format==3 for s in lookup.SubTable)
            domain = set(lookup.SubTable[-1].InputCoverage[0].glyphs)
            bypass = [context(gm,left,right) for right,left in groups(domain.intersection(ordinary),excluded)]
            lookup.SubTable = bypass + lookup.SubTable
            lookup.SubTableCount = len(lookup.SubTable)
        else:
            assert lookup.LookupType==2 and len(lookup.SubTable)==1
            sub, = lookup.SubTable
            assert sub.Format==1 and not sub.ValueFormat2
            kept=[]
            for a,ps in zip(sub.Coverage.glyphs,sub.PairSet):
                records=[r for r in ps.PairValueRecord if not targeted(a,r.SecondGlyph)]
                if records:
                    ps.PairValueRecord=records
                    ps.PairValueCount=len(records)
                    kept.append((a,ps))
            if not kept:
                continue
            sub.Coverage.glyphs,sub.PairSet = map(list,zip(*kept))
            sub.PairSetCount=len(kept)
        active.append(n)
    # Delta rows use adjacent axis supports. Use a single sum for each pair.
    store=font['GDEF'].table.VarStore
    coords=[round((w-400)*16384/(100 if w<400 else 300)) for w in data['weights']]
    default=coords.index(0)
    regions=store.VarRegionList.Region
    regionids=[]
    for i,peak in enumerate(coords):
        if not peak:continue
        start,end=coords[max(i-1,0)],coords[min(i+1,len(coords)-1)]
        regionids.append(len(regions))
        regions.append(vb.buildVarRegion({'wght':(start/16384,peak/16384,end/16384)}, ['wght']))
    # All custom ramps are a single VarData sum before device rounding.
    ease=data["ease"]
    right={(glyph(a),glyph(b)):i for (a,b),i in ease['pairs'].items()}
    left={glyph(a):i for a,i in ease['defaults'].items()}
    for region in ease["regions"]:
        regionids.append(len(regions))
        regions.append(vb.buildVarRegion({"wght":tuple(c/16384 for c in region)},["wght"]))
    store.VarRegionList.RegionCount=len(regions)
    outer=len(store.VarData)
    indexes={}
    def value(row,eid=0):
        short=len(row)==5
        assert short or len(row)==len(coords)
        origin=1 if short else default
        base=row[origin]
        old=tuple(v-base for j,v in enumerate(row) if j!=origin)
        extra=tuple(ease['curves'][eid])
        assert not eid or short
        key=(old+(0,)*(len(coords)-1) if short else (0,)*4+old)+extra
        index=indexes.setdefault(key,len(indexes))
        return ot.buildValue(dict(XAdvance=base,XAdvDevice=vb.buildVarDevTable((outer<<16)|index)))
    skip=defaultdict(set,{a:set(v)for a,v in excluded.items()})
    for a,b in special:skip[a].add(b)
    common={a:value(row,left[a]) for a,row in ordinary.items() if any(row) or left[a]}
    slot=len(lookups)
    lookups.append(ot.buildLookup([ot.buildSinglePosSubtable(common,gm)], table='GPOS'))
    rules=[context(gm,left,right,slot) for right,left in groups(common,skip)]
    active.append(len(lookups))
    lookups.append(ot.buildLookup(rules,table='GPOS'))
    overrides={(a,b):(value(row,right.get((a,b),0)),None)for (a,b),row in special.items() if any(row) or (a,b) in right}
    # Limit subtable size and never split the rights of a single left.
    batch={}
    prev=None
    def emit(batch):
        active.append(len(lookups))
        lookups.append(ot.buildLookup([ot.buildPairPosGlyphsSubtable(batch,gm)],table='GPOS'))
    for (a,b),entry in sorted(overrides.items()):
        if len(batch)>2800 and prev!=a:
            emit(batch)
            batch={}
        batch[a,b]=entry
        prev=a
    if batch:emit(batch)
    # A protected kern inside a word can introduce a large change in the next
    # word's origin. A separate chaining rule adjusts the following word space.
    # Neither glyph of the protected pair is repositioned by this rule.
    if data.get('wordEnd'):
        spaces = group(' \u00a0')
        pairs = defaultdict(lambda:defaultdict(set))
        for (left,right),row in data['wordEnd'].items():
            assert not row[0] and not row[data['weights'].index(600)]
            pairs[tuple(row)][glyph(left)].add(glyph(right))
        rules = []
        for row, groups0 in sorted(pairs.items()):
            index = len(lookups)
            change = value(row)
            singles = ot.buildSinglePosSubtable({g:change for g in spaces},gm)
            lookups.append(ot.buildLookup([singles], table='GPOS'))
            by_rights = defaultdict(list)
            for left,rights in groups0.items():
                by_rights[tuple(sorted(rights))].append(left)
            for rights,lefts in sorted(by_rights.items()):
                rule = context(gm,spaces,lookup_index=index)
                rule.BacktrackCoverage = [ot.buildCoverage(rights,gm),ot.buildCoverage(lefts,gm)]
                rule.BacktrackGlyphCount = 2
                rules.append(rule)
        trail=data.get('trail',{})
        if trail:
            edits=defaultdict(lambda:defaultdict(set))
            for (a,b),row in trail['pairs'].items():
                assert not row[0] and not row[data['weights'].index(600)]
                edits[tuple(row)][glyph(a)].add(glyph(b))
            eligible=group(trail['characters'])
            more=ot.buildCoverage(eligible,gm)
            templates=[]
            for row, groups0 in sorted(edits.items()):
                index=len(lookups)
                change=value(row)
                singles=ot.buildSinglePosSubtable({g:change for g in spaces},gm)
                lookups.append(ot.buildLookup([singles],table='GPOS'))
                grouped=defaultdict(list)
                for left,rights in groups0.items():
                    grouped[tuple(sorted(rights))].append(left)
                for rights,lefts in sorted(grouped.items()):
                    templates.append((index,[ot.buildCoverage(rights,gm),ot.buildCoverage(lefts,gm)]))
            for n in range(1,trail['limit']+1):
                for index,covers in templates:
                    rule=context(gm,spaces,lookup_index=index)
                    rule.BacktrackCoverage=[more]*n+covers
                    rule.BacktrackGlyphCount=2+n
                    rules.append(rule)
        active.append(len(lookups))
        lookups.append(ot.buildLookup(rules,table='GPOS'))

    store.VarData.append(vb.buildVarData([0,1,2,3]+regionids,list(indexes),optimize=True))
    store.VarDataCount=len(store.VarData)
    layout.LookupList.LookupCount=len(lookups)
    kern.LookupListIndex=active
    kern.LookupCount=len(active)

