"""Auxiliary Latin forms for Krona One. Work in the five native quadratic masters."""
from math import hypot, sqrt, log
from fontTools.misc.roundTools import otRound as rnd
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates, flagOverlapSimple
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables import otTables as ot
from attachments import _append
from symbols import REGIONS
from copy import deepcopy

# Ezh masters: advance, horizontal ends, top thickness, diagonal slope,
# perpendicular stroke weight and horizontal position of the waist.
CAP = {
 300:(1714,218,1472,169,.766,169,535),
 400:(1719,218,1480,197,.762,201,529),
 500:(1724,218,1488,225,.758,233,523),
 600:(1729,218,1496,253,.754,265,517),
 700:(1736,218,1504,282,.750,297,511)}
SMALL = {
 300:(1474,149,1292,147,.918,162,454),
 400:(1480,149,1300,179,.914,193,449),
 500:(1486,149,1308,210,.910,224,444),
 600:(1492,149,1316,242,.906,255,439),
 700:(1500,149,1324,274,.902,286,434)}
# The bar crosses the right return in G and the descender in g.
# The columns give left end, right end, lower edge, upper edge and advance.
BARS = {
 'G':{300:(1154,2048,340,462,2158),400:(1143,2056,344,482,2165),
      500:(1132,2064,348,502,2172),600:(1121,2072,352,522,2179),
      700:(1110,2080,356,542,2186)},
 'g':{300:(802,1665,-200,-90,1768),400:(788,1671,-197,-77,1774),
      500:(774,1677,-194,-64,1780),600:(760,1683,-191,-51,1786),
      700:(746,1689,-188,-38,1792)}}
# Per master: long s stem shift, advance, turned comma advance.
SPACING={300:(-177,1066,678),400:(-167,1088,699),500:(-157,1112,720),
         600:(-147,1139,741),700:(-137,1169,762)}

def parent(font,n,w):
    g=deepcopy(font['glyf'][n])
    if w!=400:
        v=min(font['gvar'].variations[n],key=lambda t:abs(t.axes['wght'][1]-REGIONS[w][1]))
        assert abs(v.axes['wght'][1]-REGIONS[w][1])<.0001 and v.coordinates[-4][0]==0
        g.coordinates=GlyphCoordinates((x+dx,y+dy) for (x,y),(dx,dy) in zip(g.coordinates,v.coordinates))
    return g

def long_s(font,w):
    # Carry the hook down without the crossbar. Both sides leave the stem vertically.
    g=parent(font,'f',w)
    dx,aw,_=SPACING[w]
    pts=[(x+dx,y)for x,y in g.coordinates]
    # Keep the hook clear of tall accents on the following letter.
    stem=pts[18][0]
    pts=[(x-rnd(max(0,x-stem)*.10),y) for x,y in pts]
    pts[17]=(pts[18][0],pts[17][1])
    ids=list(range(3,19))+[22,23]
    g.coordinates=GlyphCoordinates(pts[i] for i in ids)
    g.flags=bytearray(g.flags[i] for i in ids)
    g.endPtsOfContours=[len(ids)-1]
    return g,aw

def turned(font,w):
    # A spacing letter with a lower optical seat and tighter sidebearings than a quote.
    g=parent(font,'quoteleft',w)
    aw=SPACING[w][2]
    left=min(x for x,y in g.coordinates);right=max(x for x,y in g.coordinates)
    g.coordinates=GlyphCoordinates((x+rnd((aw-left-right)/2)-46,y-59) for x,y in g.coordinates)
    return g,aw

def barred(font,w,n):
    g=parent(font,n,w)
    x,X,y,Y,aw=BARS[n][w]
    g.flags[0]|=flagOverlapSimple
    for pt in ((x,Y),(X,Y),(X,y),(x,y)):
        g.coordinates.append(pt)
        g.flags.append(1)
    g.endPtsOfContours.append(len(g.coordinates)-1)
    g.numberOfContours+=1
    return g,aw

def match_extremum(p,k,axis):
    # Both immediate handles share the tangent at the on-curve extremum.
    # With implicit neighbours, |curvature| = normal offset / (4*handle**2).
    other=1-axis
    v=p[k][other]
    assert p[k-1][other]==p[k+1][other]==v
    a,b=p[k-1][axis],p[k+1][axis]
    u,z=abs(p[k-2][other]-v),abs(p[k+2][other]-v)
    if axis==0:
        # Move the bottom extremum along its tangent. Preserve both endpoint heights.
        p[k][axis]=rnd((sqrt(z)*a+sqrt(u)*b)/(sqrt(u)+sqrt(z)))
    else:
        # Keep the side extrema. Balance integer rounding against the source
        # handles, with at most two units correction along the tangent.
        y=p[k][axis]
        def loss(t):
            da,db=t
            ratio=u*(b+db-y)**2/(z*(a+da-y)**2)
            return abs(log(ratio))+.004*(da*da+db*db)
        da,db=min(((i,j) for i in range(-2,3) for j in range(-2,3)),key=loss)
        p[k-1][axis]+=da
        p[k+1][axis]+=db

# Offsets from the previous fitted bowl. Keep the diagonal, top bar and caron unchanged.
BOWL_DELTAS = {(False, 300): {0: (-3, -5),
                1: (-5, 2),
                2: (-4, 1),
                3: (-6, 1),
                4: (-8, 1),
                5: (-3, 1),
                6: (1, 2),
                7: (4, 1),
                8: (4, 0),
                9: (4, -4),
                10: (4, -3),
                11: (-3, 3),
                12: (0, -5),
                21: (4, 0),
                22: (3, 3),
                23: (0, 3),
                24: (0, -3),
                26: (0, 2),
                27: (-3, -6),
                28: (1, -1),
                29: (8, 0),
                30: (6, 0),
                31: (5, 0),
                32: (3, -3)},
 (False, 400): {0: (-2, -4),
                1: (-2, 2),
                2: (-5, 1),
                3: (-7, 1),
                4: (-9, 1),
                5: (-2, 2),
                6: (1, 1),
                7: (4, -1),
                8: (4, 0),
                9: (4, -1),
                10: (5, 0),
                11: (-1, 0),
                12: (0, -6),
                21: (1, 0),
                22: (1, 4),
                23: (-2, 3),
                24: (0, -3),
                26: (0, 3),
                27: (-2, -7),
                28: (2, -2),
                29: (8, 0),
                30: (8, 0),
                31: (8, 0),
                32: (1, -2)},
 (False, 500): {0: (-1, -2),
                1: (1, 2),
                2: (-8, 0),
                3: (-9, 0),
                4: (-9, 0),
                5: (-4, 2),
                6: (1, 2),
                7: (4, -1),
                8: (4, 0),
                9: (4, 0),
                10: (3, 2),
                11: (-1, 0),
                12: (0, -6),
                21: (-1, 0),
                22: (-1, 1),
                23: (-2, 0),
                24: (0, -2),
                26: (0, 2),
                27: (-2, -4),
                28: (2, -4),
                29: (7, 0),
                30: (9, 0),
                31: (6, 0),
                32: (1, 0)},
 (False, 600): {1: (5, -1),
                2: (-4, 0),
                3: (-9, 0),
                4: (-9, 0),
                5: (-5, 2),
                6: (0, -1),
                7: (4, 0),
                8: (4, 0),
                9: (4, -1),
                10: (0, 2),
                11: (-1, 0),
                12: (0, -4),
                22: (-3, 2),
                23: (-4, 1),
                24: (0, -3),
                26: (0, 6),
                27: (-1, -5),
                28: (5, -7),
                29: (6, 0),
                30: (9, 0),
                31: (4, 0)},
 (False, 700): {1: (-2, 0),
                2: (-7, 0),
                3: (-9, 0),
                4: (-9, 0),
                5: (-1, 1),
                6: (1, 0),
                7: (4, 2),
                8: (4, 0),
                9: (4, -2),
                10: (-2, 2),
                11: (0, -1),
                12: (0, -2),
                21: (1, 0),
                22: (-3, 2),
                23: (-2, 3),
                24: (0, -5),
                26: (0, 8),
                27: (1, -3),
                28: (3, -9),
                29: (9, 0),
                30: (9, 0),
                31: (-9, 0),
                32: (-1, 6)},
 (True, 300): {0: (-2, -3),
               1: (-7, 1),
               2: (-5, 0),
               3: (-6, 0),
               4: (-8, 0),
               5: (-3, -1),
               6: (2, 1),
               7: (3, 1),
               8: (3, 0),
               9: (3, -2),
               10: (2, -1),
               11: (-2, 3),
               12: (0, -2),
               21: (3, 0),
               22: (0, 5),
               23: (1, 1),
               24: (0, -3),
               26: (0, 2),
               27: (-2, -3),
               28: (0, -1),
               29: (7, 0),
               30: (5, 0),
               31: (6, 0),
               32: (3, -6)},
 (True, 400): {0: (-1, -2),
               1: (-5, 0),
               2: (-6, 0),
               3: (-8, 0),
               4: (-9, 0),
               5: (-2, 0),
               6: (0, -1),
               7: (2, -1),
               8: (2, 0),
               9: (2, -1),
               10: (4, 0),
               11: (-1, 1),
               12: (0, -4),
               21: (2, 0),
               22: (0, 5),
               24: (0, -5),
               26: (0, 4),
               27: (-3, -3),
               28: (0, -2),
               29: (9, 0),
               30: (7, 0),
               31: (7, 0),
               32: (1, -5)},
 (True, 500): {0: (-1, -2),
               2: (-7, 0),
               3: (-9, 0),
               4: (-9, 0),
               5: (-2, 1),
               6: (1, 0),
               7: (2, -1),
               8: (2, 0),
               9: (2, 0),
               10: (3, 2),
               11: (-1, 1),
               12: (0, -5),
               21: (1, 0),
               22: (0, 3),
               24: (0, -4),
               26: (0, 3),
               27: (-3, -2),
               28: (0, -3),
               29: (7, 0),
               30: (9, 0),
               31: (9, 0),
               32: (-1, -1)},
 (True, 600): {2: (-6, 0),
               3: (-9, 0),
               4: (-9, 0),
               5: (-4, 2),
               6: (-1, 0),
               7: (2, -1),
               8: (2, 0),
               9: (2, 0),
               10: (0, 2),
               12: (0, -4),
               21: (-2, 0),
               22: (0, 1),
               23: (2, 0),
               24: (0, -6),
               26: (0, 3),
               27: (-4, -1),
               28: (-2, -5),
               29: (5, 0),
               30: (9, 0),
               31: (5, 0),
               32: (-3, 1)},
 (True, 700): {1: (-3, 0),
               2: (-8, 0),
               3: (-9, 0),
               4: (-9, 0),
               5: (-3, 1),
               6: (0, 1),
               7: (2, 1),
               8: (2, 0),
               9: (2, -1),
               10: (-2, 2),
               11: (0, -2),
               12: (0, -3),
               21: (-3, 0),
               22: (-5, 0),
               23: (1, -2),
               24: (0, -7),
               26: (0, 6),
               27: (-3, 1),
               28: (-2, -5),
               29: (8, 0),
               30: (9, 0),
               31: (-2, 0),
               32: (-6, 5)}}

def ezh(font,w,small):
    g=parent(font,'three',w)
    aw,left,right,th,slope,normal,xn=(SMALL if small else CAP)[w]
    # One common, unbroken bowl. The small letter keeps a descender while
    # fitting the same family of arcs into a slightly more compact space.
    cap_aw=CAP[w][0]
    if small:
        p=[[rnd(aw/2+13+(x+12-cap_aw/2)*.906),rnd(-377+(y+21)*.95)] for x,y in g.coordinates]
    else:
        p=[[x+12,y] for x,y in g.coordinates]
    top=1180 if small else 1563
    shelf=top-th
    xt=rnd(right-(shelf-p[20][1])/slope)
    # Recalculate both edges using the rounded outer edge and desired normal.
    m=(shelf-p[20][1])/(right-xt)
    run=normal*hypot(1,1/m)
    xh=rnd(right-run)
    yn=rnd(shelf-(xh-xn)*m)
    # Only retension the shoulder and the counter near the waist.
    for k,factor in [(12,.56),(11,.12)]:
        p[k][0]+=rnd((xn-p[13][0])*factor)
    for k,factor in [(21,.52),(22,.12)]:
        p[k][0]+=rnd((xt-p[20][0])*factor)
    p[13:21]=[[xn,p[13][1]],[xn,yn],[xh,shelf],[left,shelf],
              [left,top],[right,top],[right,shelf],[xt,p[20][1]]]
    assert p[14][1]>p[13][1] and p[15][0]>xn and xt<p[21][0]
    for k,t in [(3,0),(8,1),(25,1),(30,0)]:match_extremum(p,k,t)
    for k,(dx,dy) in BOWL_DELTAS[small,w].items():
        p[k][0]+=dx
        p[k][1]+=dy
    g.coordinates=GlyphCoordinates(p)
    return g,aw

def simple(font,name,cp,recipe):
    g,aw=recipe(font,400)
    variations=[]
    for w,region in REGIONS.items():
        m,width=recipe(font,w)
        if m.flags!=g.flags or m.endPtsOfContours!=g.endPtsOfContours:
            raise ValueError(f'Incompatible {name} / {w}')
        pts=[(x-a,y-b)for (x,y),(a,b) in zip(m.coordinates,g.coordinates)]
        variations.append(TupleVariation({'wght':region},pts+[(0,0),(width-aw,0),(0,0),(0,0)]))
    _append(font,name,g,aw,variations,cp)

def accented(font,name,cp,base,accent,x):
    p=TTGlyphPen(font['glyf'])
    p.addComponent(base,(1,0,0,1,0,0))
    p.addComponent(accent,(1,0,0,1,x,0))
    aw=font['hmtx'][base][0]
    vv=[TupleVariation(deepcopy(t.axes),[(0,0),(0,0)]+t.coordinates[-4:])for t in font['gvar'].variations[base]]
    _append(font,name,p.glyph(),aw,vv,cp)

def anchors(font):
    look,=[s for l in font['GPOS'].table.LookupList.Lookup if l.LookupType==4 for s in l.SubTable]
    records=dict(zip(look.MarkCoverage.glyphs,look.MarkArray.MarkRecord))
    caps,=[s.BacktrackCoverage[0] for l in font['GSUB'].table.LookupList.Lookup if l.LookupType==6
          for s in l.SubTable if s.Format==3 and s.BacktrackCoverage and 'G'in s.BacktrackCoverage[0].glyphs]
    # Optical centre, extra height for stacking, depth below the baseline.
    refs={'longs':(451,215,0),'uni01E4':(1030,54,0),'uni01E5':(843,0,-530),
          'uni01B7':(849,0,0),'uni0292':(724,0,-377),
          'uni01EE':(849,534,0),'uni01EF':(724,650,-377)}
    for n,(x,y,depth) in refs.items():
        if n in ('longs','uni01E4','uni01B7','uni01EE'):caps.glyphs.append(n)
        r=ot.BaseRecord()
        r.BaseAnchor=[None]*look.ClassCount
        for key,(xx,yy) in {'uni0301':(x,y),'uni0326':(x,depth),'uni0327':(x,depth),
                            'uni0328':(x+160,depth)}.items():
            a=ot.Anchor();a.Format=1;a.XCoordinate=xx;a.YCoordinate=yy
            r.BaseAnchor[records[key].Class]=a
        assert None not in r.BaseAnchor
        look.BaseCoverage.glyphs.append(n)
        look.BaseArray.BaseRecord.append(r);look.BaseArray.BaseCount+=1
        font['GDEF'].table.GlyphClassDef.classDefs[n]=1

    # The inherited cap ring is seated low on A. Adjust just these combinations.
    lookup,=[l for l in font['GPOS'].table.LookupList.Lookup if l.LookupType==4]
    for m, rises in [('uni030A.cap',{'longs':105,'uni01E4':184,'uni01B7':222,'uni01EE':70}),
                     ('uni030B.cap',{'uni01B7':62})]:
        sub=deepcopy(look)
        rec=deepcopy(records[m])
        cl=rec.Class
        rec.Class=0
        sub.MarkCoverage.glyphs=[m]
        sub.MarkArray.MarkRecord=[rec]
        sub.MarkArray.MarkCount=1
        sub.ClassCount=1
        sub.BaseCoverage.glyphs=list(rises)
        sub.BaseArray.BaseRecord=[]
        for n,dy in rises.items():
            a=deepcopy(look.BaseArray.BaseRecord[look.BaseCoverage.glyphs.index(n)].BaseAnchor[cl])
            a.YCoordinate+=dy
            b=ot.BaseRecord()
            b.BaseAnchor=[a]
            sub.BaseArray.BaseRecord.append(b)
        sub.BaseArray.BaseCount=len(rises)
        lookup.SubTable.insert(0,sub)
        lookup.SubTableCount+=1

def apply(font):
    for name,cp,draw in [('longs',0x017f,long_s),('uni02BB',0x02bb,turned),
                        ('uni01E4',0x01e4,lambda f,w:barred(f,w,'G')),
                        ('uni01E5',0x01e5,lambda f,w:barred(f,w,'g')),
                        ('uni01B7',0x01b7,lambda f,w:ezh(f,w,False)),
                        ('uni0292',0x0292,lambda f,w:ezh(f,w,True))]:
        simple(font,name,cp,draw)
    accented(font,'uni01EE',0x01ee,'uni01B7','caron.cap',186)
    accented(font,'uni01EF',0x01ef,'uni0292','caron',85)
    anchors(font)
    font['OS/2'].recalcUnicodeRanges(font)
    font['OS/2'].recalcAvgCharWidth(font)
