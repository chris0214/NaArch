"""Structural contacts of the open and concealed roof frames, in fen."""
from math import cos,pi,sqrt
if 'roof' not in globals():import roof
if 'carve_last' not in globals():
    from tang_joinery import _convex,band,under,above
    from tang_wood import _split
    from tang_frame import frame_mark,frame_socket,prism
X,Y,Z=roof.X,roof.Y,roof.Z
pt,ma,mul,dot,sub=roof.pt,roof.ma,roof.mul,roof.dot,roof.sub

def _end(plan,at,r,female):
    """One half of the joint in plan, from the near to the far cheek.
    The neck allowance is applied in the receiving half only."""
    length=plan.o['purlink']
    d=plan.o['fit']*.5 if female else 0.
    start=at-length*.5
    neck,head,tip=1.27,2.71,.86
    outline=[(0.,r),(0.,neck+d),(.42*length-d,neck+d),
             (.60*length-d,head+d),(.77*length+d,head+d),(length+d,tip+d)]
    return [(start+s,-z) for s,z in outline]+[(start+s,z) for s,z in reversed(outline)]

def _round_span(m,l,base,t,n,key,outline,r,breaks,lift):
    """Partition the actual tongue outline into strips of a cylindrical
    surface. The underside shares its silhouette with the top at the two
    tangents. All seam walls belong to their respective log."""
    w=m.timber
    first=len(m.points)
    shallow=tuple((x,0.,-z) for x,z in outline)
    cells=[[outline[i] for i in ids] for ids in _convex(shallow,range(len(outline)),Y)]
    count=(8,12,16)[w.quality]
    for value in breaks:
        cells=[c for poly in cells for c in _split(poly,(1.,0.),value)]
    arc=[(-r*cos(pi*j/count),sqrt(max(0.,r*r-(r*cos(pi*j/count))**2))) for j in range(count+1)]
    for h,_ in arc[1:-1]:
        cells=[c for poly in cells for c in _split(poly,(0.,1.),h)]
    vertices={}
    def vertex(x,z,sign):
        # Interpolate along the same facets on both sides even when an
        # extra shoulder vertex splits just one side of the cylinder.
        h=0.
        if abs(z)<r-1.e-8:
            for (a,u),(b,v) in zip(arc,arc[1:]):
                if a<=z<=b:
                    h=sign*(u+(v-u)*(z-a)/(b-a))
                    break
        index=(round(x,7),round(z,7),round(h,7))
        if index not in vertices:
            vertices[index]=len(m.points)
            m.points.append(ma(pt(base,t,x,n,z),Y,h+lift(x)))
        return vertices[index]
    walls={}
    for poly in cells:
        if dot(roof.cross(t,n),Y)<0:poly=poly[::-1]
        a=tuple(vertex(x,z,1) for x,z in poly)
        b=tuple(vertex(x,z,-1) for x,z in poly)
        m.groups[key].extend((a,b[::-1]))
        for i,k in enumerate(a):
            edge=(a[i-1],k)
            if edge[::-1] in walls:del walls[edge[::-1]]
            else:walls[edge]=(k,a[i-1],b[i-1],b[i])
    for face in walls.values():
        face=tuple(dict.fromkeys(face))
        if len(face)>2:m.groups[key].append(face)
    w.record(first,key,t,origin=base,axis=t)

def segmented_eaves(m,l,focus=None):
    """NC eaves. Join only above straight sets. The terminal pieces turn
    at 45 degrees and the last bay reaches the actual corner elevation."""
    r=7.
    for n,t,d,g in l.lines:
        if focus is not None and n!=Z:continue
        key='eavepurlin' if t[0] else 'sidepurlin'
        base=pt((0.,0.,0.),n,d+l.J,Y,l.eave-r)
        extent=g[-1]+l.J
        rise=l.camber(l.A,l.D)
        for j,(a,b) in enumerate(zip(g,g[1:])):
            first=j==0; last=j==len(g)-2
            if focus is not None and focus not in (a,b):continue
            left=[(-extent-z,z) for z in (-r,r)] if first else _end(l,a,r,True)
            right=[(extent+z,z) for z in (-r,r)] if last else _end(l,b,r,False)
            stops=[]
            if focus is not None:
                if focus==a:right=[(a+51.,z) for z in (-r,r)]
                else:left=[(b-51.,z) for z in (-r,r)]
            elif first or last:
                stops=[a+28.,b-44.] if first else [a+44.,b-28.]
            def lift(x):
                if not stops:return 0.
                s=roof.clamp((x-stops[0])/(stops[1]-stops[0]),0.,1.)
                return rise*(1.-s if first else s)
            _round_span(m,l,base,t,n,key,right+left[::-1],r,stops,lift)
            if not last:m.timber.scarfs+=1
            if focus is not None:frame_mark(m,37,2.15 if focus==a else .68)

def _stub(m,p,h,depth):
    """A single square short post, with lesser shoulders at both ends."""
    w=m.timber
    start=len(m.points)
    r=min(w.radius,.31)
    rings=[]
    for y,a,d in [(-depth,2.94,3.44),(-depth+.28,3.1,3.6),(0.,3.1,3.6),
                  (0.,6.3,6.3),(.55,6.65,6.65),(h-.55,6.65,6.65),(h,6.3,6.3),
                  (h,3.1,3.6),(h+depth-.28,3.1,3.6),(h+depth,2.94,3.44)]:
        rings.append([pt(ma(p,Y,y),X,x,Z,-z) for x,z in roof.box(a,d,r)])
    m.skin('shortpost',rings)
    w.record(start,'shortpost',Y,origin=p,axis=Y,depth=depth)
    if w.l.o['unwrap']:
        m.grain.update(dict.fromkeys(range(start,len(m.points)),(Y,X)))

def grass_stand(m,l,x,z,lo,hi,beam,study=False):
    """Pedestal, keyed short post and cap, solved from clear height.
    The cap opens along Z for a beam or along X for a round purlin."""
    height=hi-lo
    assert height>14.,(lo,hi,beam)
    w=m.timber
    foot=min(12.,height*.325)
    cap=min(8.5,height*.285)
    depth=min(l.o['stubdepth'],.69*min(foot,cap))
    post=height-cap-foot
    p=(x,lo,z)
    a,b=ma(p,Y,foot),ma(p,Y,height-cap)
    gap=l.o['fit']
    bottom=frame_socket(a,Z,6.2,7.2,-depth,.6,gap)
    head=frame_socket(b,Z,6.2,7.2,-.6,depth,gap)
    steps=[(0.,1.),(9.,1.),(11.,.91),(13.,.66),(16.,.40),(20.,.26),(24.,.22)]
    outline=[(-s,v) for s,v in reversed(steps[1:])]+steps
    w.skin('tuofeng',p,Z,[(s,0.,v*foot,15.) for s,v in outline],w.radius,tools=[bottom])
    if study:frame_mark(m,38,1.)
    _stub(m,a,post,depth)
    if study:frame_mark(m,38,2.)
    w.socket(b,Z if beam else X,20.,24.,cap,min(4.2,cap*.54),'sandou',beam or 16.,tools=[head])
    if study:frame_mark(m,38,3.)
    w.stands+=1

def inner_girder(m,l,x,inn):
    # Cross the transverse tie by cutting both timbers to a common plane.
    # Rufu abuts the opposite side, leaving the central crossing intact.
    w=m.timber
    p=(x,l.base,0.)
    tools=[band(ma(p,Z,s*inn),Z,16.+w.gap)+[above(ma(p,Y,101.5))]
           for s in (-1.,1.)]
    w.girder('mingfu',p,Z,2*inn+10.,600./21.,20.4,121.-600./21.,tools=tools)

def transverse_tie(m,l,z):
    p=(0.,l.base+106.,z)
    w=m.timber
    holes=[band(ma(p,X,x),X,20.4+w.gap)+[under(ma(p,Y,-4.5))] for x in l.x[1:-1]]
    w.rail('innerbeam',ma(p,X,l.x[1]),ma(p,X,l.x[-2]),16.,23.,tools=holes)

def grass_supports(m,l,x,outer,inner,hi,ridge,study=False):
    """Use the same cut faces on the cropped test and actual truss."""
    w=m.timber
    d,inn=l.D,l.z[-2]
    # Keep the soffit clear of the visible girder and the removable
    # ceiling. Outside the inner ring the beam drops back onto the lower
    # lever-bearing datum. Both support plateaux remain level.
    base=l.base+124.
    deck=min(base+21.,inner-27.)
    sill=outer-10.5
    tip=outer+10.5
    assert deck>base+10.
    if study:
        rows=[(inn-43.,base,deck,15.),(inn+25.,base,deck,15.)]
    else:
        begin=inn+26.
        end=min(.75*d-26.,d-113.)
        mid=.5*(begin+end)
        raised=l.camber(x,d)
        sill+=raised
        tip+=raised
        half=[(begin,base,deck,15.),(mid,(base+sill)*.5,(deck+tip)*.5,15.),
              (end,sill,tip,15.),(d-6.,sill,tip,15.)]
        rows=[(-v,b,t,r) for v,b,t,r in reversed(half)]+half
    w.skin('caofu',(x,l.base,0.),Z,[(z,lo-l.base,hi0-l.base,width) for z,lo,hi0,width in rows],w.radius)
    if study:frame_mark(m,38,0.)
    a,b=(inn-43.,inn+13.) if study else (-inn-13.,inn+13.)
    if 'hip_housings' not in globals():
        import tang_ends
        cuts=tang_ends.hip_housings(l,x)
    else:cuts=hip_housings(l,x)
    w.rail('sichuan',(x,inner,a),(x,inner,b),17.,22.,tools=[] if study else cuts)
    if study:frame_mark(m,38,4.)
    elif cuts:frame_mark(m,43,0.)
    for s in ((1.,) if study else (-1.,1.)):
        grass_stand(m,l,x,s*inn,deck,inner-11.,17.,study)
        if study:continue
        # Eave-side purlin bears tangent to the level sill.
        station=.75*d
        run=l.S-station
        breadth=l.A+l.E-l.side_run(run)
        top=l.top(station)-16.+l.wing(run,x,breadth)
        grass_stand(m,l,x,s*station,tip,top,0.)
        if ridge:
            soffit=hi-18.*(1.+.116*.76*l.o['shoulder'])
            grass_stand(m,l,x,s*d*.25,inner+11.,soffit,16.)
            brace_at_end(m,l,x,s,inner+11.,inn-20.,d*.25,hi,18.)

def brace_at_end(m,l,x,s,seat,foot,z,hi,height):
    # Land the diagonal on the upper face. Meet the end plane of the
    # tie beam without passing through the upper bearing or its ears.
    end=z+12.
    run=foot-end
    high=hi-seat-height*(.36*.76*l.o['shoulder'])-1.25
    low=max(hi-seat-height+1.4,high-11.)
    profile=[(0.,low),(run-13.,0.),(run,0.),(run-3.,6.),(0.,high)]
    axis=mul(Z,s)
    prism(m,'tuojiao',(x,seat,s*end),axis,Y,profile,10.,roof.unit(ma(mul(axis,run),Y,-high)))
