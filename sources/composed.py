"""Add seven case pairs using the existing mark-to-base placement, before HVAR."""
from copy import deepcopy
from unicodedata import normalize
from extended import accented

LETTERS = "ǦǧȞȟǨǩẼẽǾǿǍǎǓǔ"


def _inherit_kerning(font, sources):
    """Extend both sides of the existing pair and contextual lookups in GID order."""
    layout = font['GPOS'].table
    kern, = (x.Feature for x in layout.FeatureList.FeatureRecord if x.FeatureTag == "kern")
    refs = set(kern.LookupListIndex)
    for index in list(refs):
        lookup = layout.LookupList.Lookup[index]
        if lookup.LookupType == 8:
            for sub in lookup.SubTable:
                if sub.Format != 3:
                    raise ValueError("Unexpected contextual kerning")
                refs.update(r.LookupListIndex for r in sub.PosLookupRecord)
    for index in sorted(refs):
        lookup = layout.LookupList.Lookup[index]
        for sub in lookup.SubTable:
            if lookup.LookupType == 8:
                for coverage in sub.BacktrackCoverage + sub.InputCoverage + sub.LookAheadCoverage:
                    coverage.glyphs.extend(n for n, b in sources.items() if b in coverage.glyphs)
                continue
            if lookup.LookupType == 2 and sub.Format == 1:
                for ps in sub.PairSet:
                    records = {r.SecondGlyph:r for r in ps.PairValueRecord}
                    for new, base in sources.items():
                        if base in records:
                            pair = deepcopy(records[base])
                            pair.SecondGlyph = new
                            ps.PairValueRecord.append(pair)
                    ps.PairValueCount = len(ps.PairValueRecord)
            elif lookup.LookupType != 1:
                raise ValueError("Unexpected kerning lookup")
            coverage = sub.Coverage.glyphs
            for new, base in sources.items():
                if base not in coverage:
                    continue
                i = coverage.index(base)
                if lookup.LookupType == 2:
                    sub.PairSet.append(deepcopy(sub.PairSet[i]))
                    sub.PairSetCount = len(sub.PairSet)
                elif sub.Format == 2:
                    sub.Value.append(deepcopy(sub.Value[i]))
                    sub.ValueCount = len(sub.Value)
                coverage.append(new)


def apply(font):
    """Keep each drawing linked to its spacing accent and base at every weight."""
    cmap = font.getBestCmap().copy()
    lookup, = (l for l in font['GPOS'].table.LookupList.Lookup if l.LookupType == 4)
    marks, = (s for s in lookup.SubTable if 'uni030C' in s.MarkCoverage.glyphs)
    records = dict(zip(marks.MarkCoverage.glyphs, marks.MarkArray.MarkRecord))
    bases = dict(zip(marks.BaseCoverage.glyphs, marks.BaseArray.BaseRecord))
    caps, = (s.BacktrackCoverage[0] for l in font['GSUB'].table.LookupList.Lookup
             if l.LookupType == 6 for s in l.SubTable if s.Format == 3 and
             s.BacktrackCoverage and 'G' in s.BacktrackCoverage[0].glyphs)
    # Preserve the second top mark's original mkmk attachment. On decomposed
    # text, only the first mark follows the base that selects cap forms.
    stack, = (s for l in font['GPOS'].table.LookupList.Lookup if l.LookupType == 6
              for s in l.SubTable if 'uni030C' in s.Mark2Coverage.glyphs)
    upper = stack.Mark1Array.MarkRecord[stack.Mark1Coverage.glyphs.index('uni030C')].Class
    sources = {}
    for letter in LETTERS:
        body, top = normalize('NFD', letter)
        name = f'uni{ord(letter):04X}'
        base = cmap[ord(body)]
        tall = base in caps.glyphs
        mark = cmap[ord(top)] + ('.cap' if tall else '')
        offset, = font['glyf'][mark].components
        rec = records[mark]
        anchor = bases[base].BaseAnchor[rec.Class]
        if anchor.Format != 1 or rec.MarkAnchor.Format != 1 or hasattr(offset, 'transform'):
            raise ValueError("Need variable or transformed mark placement")
        x = anchor.XCoordinate + offset.x - rec.MarkAnchor.XCoordinate
        y = anchor.YCoordinate + offset.y - rec.MarkAnchor.YCoordinate
        if any(t.coordinates[-4] != (0, 0) for t in font['gvar'].variations[base]):
            raise ValueError("Non-zero base origin " + base)
        if letter == 'ǿ':
            # The ordinary acute clears the slash. All other marks keep
            # their old anchors on ø. Only the acute gets the lower anchor.
            ref = font['glyf'][cmap[ord('ó')]].components[1]
            assert ref.glyphName == offset.glyphName and ref.x == x
            shift = ref.y - y
            y = ref.y
            single = deepcopy(marks)
            single.MarkCoverage.glyphs = [mark]
            single.BaseCoverage.glyphs = [base]
            single.MarkArray.MarkRecord = [deepcopy(rec)]
            single.MarkArray.MarkCount = 1
            single.MarkArray.MarkRecord[0].Class = 0
            single.ClassCount = 1
            single.BaseArray.BaseRecord = [deepcopy(bases[base])]
            single.BaseArray.BaseCount = 1
            one = deepcopy(anchor)
            one.YCoordinate += shift
            single.BaseArray.BaseRecord[0].BaseAnchor = [one]
            lookup.SubTable.insert(0, single)
            lookup.SubTableCount = len(lookup.SubTable)
        accented(font, name, ord(letter), base, offset.glyphName, x)
        glyph = font['glyf'][name]
        glyph.components[1].y = y
        glyph.recalcBounds(font['glyf'])
        font['hmtx'][name] = (font['hmtx'][base][0], glyph.xMin)
        sources[name] = base
        # A second accent is above the composite. Keep below-mark attachment
        # unchanged. Use the two positioning anchors in the mark origin frame.
        extra = deepcopy(bases[base])
        if letter == 'ǿ':
            extra.BaseAnchor[rec.Class].YCoordinate += shift
        chain = stack.Mark2Array.Mark2Record[stack.Mark2Coverage.glyphs.index(mark)].Mark2Anchor[upper]
        if chain.Format != 1:
            raise ValueError("Expected a constant second-mark anchor")
        extra.BaseAnchor[rec.Class].XCoordinate += chain.XCoordinate - rec.MarkAnchor.XCoordinate
        extra.BaseAnchor[rec.Class].YCoordinate += chain.YCoordinate - rec.MarkAnchor.YCoordinate
        marks.BaseCoverage.glyphs.append(name)
        marks.BaseArray.BaseRecord.append(extra)
        marks.BaseArray.BaseCount += 1
        font['GDEF'].table.GlyphClassDef.classDefs[name] = 1
    _inherit_kerning(font, sources)
    font['OS/2'].recalcUnicodeRanges(font)
    font['OS/2'].recalcAvgCharWidth(font)
    # Oslash acute reaches 2317 at Bold. Keep USE_TYPO_METRICS and the
    # hhea/typo layout metrics. Only widen the Windows clipping bounds.
    font['OS/2'].usWinAscent = max(font['OS/2'].usWinAscent, 2317)
