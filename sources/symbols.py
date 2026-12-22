"""New Latin mark carrier and Indian rupee for the Krona One weight axis."""
from math import hypot
from fontTools.misc.roundTools import otRound
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables import otTables as ot

REGIONS = {300: (-1, -1, 0), 500: (0, 1/3, 2/3),
           600: (1/3, 2/3, 1), 700: (2/3, 1, 1)}
# Per weight: dot radii (a,b), local controls (u,v,k,l), and coordinates of
# the top and right quadrant relative to (800,724), including both axes.
# Keep the previous vertical extent and optical centre. The centres account
# for the slightly unequal dot radii and for spacing between neighbours.
RING = {
    300: (67, 64, (18, 17, 49, 47), ((0, 494), (248, 426), (427, 244), (491, 0))),
    400: (76, 73, (20, 20, 55, 54), ((0, 487), (245, 420), (421, 240), (484, 0))),
    500: (84, 81, (22, 22, 61, 60), ((0, 481), (242, 415), (416, 238), (478, 0))),
    600: (92, 89, (25, 24, 68, 65), ((0, 475), (239, 410), (410, 235), (472, 0))),
    700: (100, 97, (27, 26, 73, 71), ((0, 469), (235, 405), (405, 232), (466, 0))),
}
# left, right, top and bottom thickness, crossbar, base, outer extremum,
# side thickness, leg normal thickness, leg horizontal run.
RUPEE = {300:(155,1550,146,126,622,1305,181,174,852),
         400:(150,1555,170,148,607,1319,213,205,822),
         500:(145,1560,194,170,592,1333,246,236,792),
         600:(140,1565,218,194,577,1347,280,267,762),
         700:(135,1570,242,218,562,1361,315,298,732)}

def dot(p,x,y,a,b,controls):
    # Three quadratic pieces per quarter; keep the four explicit extrema.
    u,v,k,l=controls
    p.moveTo((x-a,y))
    p.qCurveTo((x-a,y+v),(x-k,y+l),(x-u,y+b),(x,y+b))
    p.qCurveTo((x+u,y+b),(x+k,y+l),(x+a,y+v),(x+a,y))
    p.qCurveTo((x+a,y-v),(x+k,y-l),(x+u,y-b),(x,y-b))
    p.qCurveTo((x-u,y-b),(x-k,y-l),(x-a,y-v),(x-a,y))
    p.closePath()

def circle(w):
    a,b,controls,centres=RING[w]
    assert centres[0][1]+b == centres[3][0]+a
    p=TTGlyphPen(None)
    for i in range(12):
        dx,dy=centres[min(i%6,6-i%6)]
        x=800+(dx if i<=6 else -dx)
        y=724+(dy if i<=3 or i>9 else -dy)
        dot(p,x,y,a,b,controls)
    return p.glyph(round=otRound),1600

def p_master(font,w):
    shape=font['glyf']['P']
    assert list(shape.endPtsOfContours)==[13,25] or len(shape.coordinates)==26
    pts=list(shape.coordinates)
    if w==400:return pts
    var=min(font['gvar'].variations['P'],key=lambda t:abs(t.axes['wght'][1]-REGIONS[w][1]))
    assert abs(var.axes['wght'][1]-REGIONS[w][1])<.0001
    return [(x+dx,y+dy)for (x,y),(dx,dy) in zip(pts,var.coordinates)]

def rails(font,w):
    # Uniform scaling for each complete rail. Preserve offsets of P's high and low
    # tangencies and its off-centre extrema before clipping against the bars.
    left,right,top,bar,base,outer,side,leg,run=RUPEE[w]
    p=p_master(font,w)
    def fit(seq,low,high,dx,dy,height):
        k=height/(high-low)
        return [(dx+(x-anchor)*k,dy+(y-low)*k) for x,y in seq]
    anchor=p[6][0]
    a=fit(p[1:12],p[11][1],p[1][1],outer,base,1563-base)
    anchor=p[20][0]
    b=fit(p[15:24],p[15][1],p[23][1],outer-side,base+top,1563-base-2*top)
    return a[:6],a[5:][::-1],b[:6],b[5:][::-1]

def weights(n,t):
    i=min(int(t*n),n-1)
    u=t*n-i
    row=[0.]*(n+2)
    row[i+1]=2*u*(1-u)
    v=(1-u)**2
    if i==0:row[0]=v
    else:
        row[i]+=v/2
        row[i+1]+=v/2
    if i==n-1:row[-1]=u*u
    else:
        row[i+2]+=u*u/2
        row[i+1]+=u*u/2
    return row

def point(path,t):
    r=weights(len(path)-2,t)
    return tuple(sum(a*b for a,b in zip(axis,r))for axis in zip(*path))

def at_y(path,y):
    if path[0][1]==y:return 0.
    if path[-1][1]==y:return 1.
    lo,hi=0.,1.
    for _ in range(48):
        m=(lo+hi)*.5
        if (point(path,m)[1]<y)==(path[-1][1]>path[0][1]):lo=m
        else:hi=m
    return (lo+hi)*.5

def spline(path,ya,yb,count):
    # Least-squares quadratic chain for the exposed part only. Horizontal tangents
    # are exact constraints, not soft targets. No extra package dependencies.
    ta,tb=at_y(path,ya),at_y(path,yb)
    a=(point(path,ta)[0],ya)
    b=(point(path,tb)[0],yb)
    rows=[(weights(count,i/64),point(path,ta+(tb-ta)*i/64))for i in range(1,64)]
    def solve(k):
        vals={0:a[k],count+1:b[k]}
        if k and ya==path[0][1]:vals[1]=ya
        if k and yb==path[0][1]:vals[count]=yb
        free=[i for i in range(1,count+1) if i not in vals]
        m=[[sum(r[i]*r[j] for r,q in rows) for j in free]+
           [sum(r[i]*(q[k]-sum(r[h]*v for h,v in vals.items())) for r,q in rows)] for i in free]
        for i,row in enumerate(m):
            row[:]=[x/row[i] for x in row]
            for j,other in enumerate(m):
                if j!=i:other[:]=[a-other[i]*b for a,b in zip(other,row)]
        vals.update({idx:r[-1] for idx,r in zip(free,m)})
        return [vals[i] for i in range(count+2)]
    return list(zip(solve(0),solve(1)))

def rupee(font,w):
    left,right,top,bar,base,outer,side,leg,run=RUPEE[w]
    up,down,inside,roof=rails(font,w)
    cap=1563
    thick=top
    foot=left+otRound(leg*hypot(1,run/base))
    cy=otRound((cap+base)/2)
    y1,y2=cy+bar//2,cy-bar//2
    a=spline(up,cap-top,y1,2)
    b=spline(down,y2,base,4)
    c=spline(inside,base+thick,y2,3)
    e=spline(roof,y1,cap-top,3)
    p=TTGlyphPen(None)
    p.moveTo((left,cap))
    p.lineTo((right,cap))
    p.lineTo((right,cap-top))
    p.lineTo(a[0])
    p.qCurveTo(*a[1:])
    p.lineTo((right,y1))
    p.lineTo((right,y2))
    p.lineTo(b[0])
    p.qCurveTo(*b[1:])
    p.lineTo((foot,base))
    p.lineTo((foot+run,0))
    p.lineTo((left+run,0))
    p.lineTo((left,base))
    p.lineTo((left,base+thick))
    p.lineTo(c[0])
    p.qCurveTo(*c[1:])
    p.lineTo((left,y2))
    p.lineTo((left,y1))
    p.lineTo(e[0])
    p.qCurveTo(*e[1:])
    p.lineTo((left,cap-top))
    p.closePath()
    return p.glyph(round=otRound),1710

def add_base(font):
    # One more base in the existing lookup. Mark order is checked by name.
    lookup,=[s for l in font['GPOS'].table.LookupList.Lookup if l.LookupType==4 for s in l.SubTable]
    by_mark=dict(zip(lookup.MarkCoverage.glyphs,lookup.MarkArray.MarkRecord))
    pos={'uni0301':(800,80),'uni0326':(800,50),'uni0327':(800,29),'uni0328':(1010,29)}
    base=ot.BaseRecord()
    base.BaseAnchor=[None]*lookup.ClassCount
    for name,(x,y) in pos.items():
        a=ot.Anchor()
        a.Format=1
        a.XCoordinate=x
        a.YCoordinate=y
        base.BaseAnchor[by_mark[name].Class]=a
    if None in base.BaseAnchor:raise ValueError("Unmapped mark class")
    lookup.BaseCoverage.glyphs.append('uni25CC')
    lookup.BaseArray.BaseRecord.append(base)
    lookup.BaseArray.BaseCount+=1
    font['GDEF'].table.GlyphClassDef.classDefs['uni25CC']=1

def apply(font):
    from attachments import _append
    for name,cp,make in [('uni25CC',0x25CC,circle),('uni20B9',0x20B9,lambda w:rupee(font,w))]:
        if cp in font.getBestCmap():raise ValueError('Character already encoded')
        g,aw=make(400)
        variations=[]
        for w,region in REGIONS.items():
            m,width=make(w)
            if m.flags!=g.flags or m.endPtsOfContours!=g.endPtsOfContours:
                raise ValueError(f'{name} incompatible masters')
            points=[(x-a,y-b)for (x,y),(a,b) in zip(m.coordinates,g.coordinates)]
            variations.append(TupleVariation({'wght':region},points+[(0,0),(width-aw,0),(0,0),(0,0)]))
        _append(font,name,g,aw,variations,cp)
    add_base(font)
    font['OS/2'].recalcUnicodeRanges(font)
    font['OS/2'].recalcAvgCharWidth(font)
