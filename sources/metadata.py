"""Finalize the Google Fonts metadata while preserving the upstream credits."""
from fontTools.otlLib.maxContextCalc import maxCtxFont
COPYRIGHT = ('Copyright 2011 The Krona One Project Authors '
             '(https://github.com/BakalaStudio/additional-weights-for-krona-one)')
CONTROLS = frozenset(range(1,10)) | frozenset(range(0x10,0x1a))
STYLES = ['Light','Regular','Medium','SemiBold','Bold']

def apply(font):
    # Remove the Unicode mappings. Empty slots are pruned in technical.py.
    old=font.getBestCmap().copy()
    if not CONTROLS.issubset(old):
        raise ValueError('Unexpected original cmap')
    for t in font['cmap'].tables:
        if t.isUnicode():
            for c in CONTROLS:
                t.cmap.pop(c, None)
    if font.getBestCmap() != {k:v for k,v in old.items() if k not in CONTROLS}:
        raise ValueError('Unexpected cmap delta')
    name=font['name']
    original_notice = name.getDebugName(0)
    values={0:COPYRIGHT + " " + original_notice,3:'1.051;STC;KronaOne-Regular',4:'Krona One Regular',
            5:'Version 1.051',6:'KronaOne-Regular',18:'Krona One Regular'}
    for n in (*values,16,17):
        name.removeNames(nameID=n)
    for n,val in values.items():
        for lang in [(3,1,0x409),(1,0,0)]:
            name.setName(val,n,*lang)
    font['head'].fontRevision=1.051
    os2=font['OS/2']
    os2.version=max(os2.version,4)
    os2.fsSelection |= 1 << 7
    os2.recalcUnicodeRanges(font)
    os2.recalcAvgCharWidth(font)
    os2.usMaxContext=max(os2.usMaxContext,maxCtxFont(font))
    stat=font['STAT'].table
    regular,=[r for r in stat.AxisValueArray.AxisValue if r.Value==400]
    regular.Format=3
    regular.LinkedValue=700
    if name.getDebugName(font['fvar'].instances[1].postscriptNameID)!=name.getDebugName(6):
        raise ValueError('Default instance does not match')
