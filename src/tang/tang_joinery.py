"""Joinery in local fen. Cut the original timbers, including their eased edges.
A cut is the intersection of directed half-spaces (n dot point <= offset).
The same operation handles a level shoulder, a skew housing and a pitched bed.
"""
from math import sqrt,pi,atan2
if 'roof' not in globals():
    import roof
X,Y,Z=roof.X,roof.Y,roof.Z
dot,sub,ma,mul,unit=roof.dot,roof.sub,roof.ma,roof.mul,roof.unit
_EPS=1.e-8

def band(center,normal,width):
    v=unit(normal)
    x=dot(center,v)
    return [(v,x+width/2),(mul(v,-1),-x+width/2)]

def under(center,slope=(0.,0.,0.)):
    n=roof.add(Y,slope)
    return (n,dot(n,center))

def above(center,slope=(0.,0.,0.)):
    n,d=under(center,slope)
    return mul(n,-1),-d

def _boundary(polygons):
    edges=set()
    for f in polygons:
        for i,b in enumerate(f):
            a=f[i-1]
            if (b,a) in edges:edges.remove((b,a))
            else:edges.add((a,b))
    nxt={b:a for a,b in sorted(edges)}
    if len(nxt)!=len(edges):raise ValueError('branching mortise rim')
    while nxt:
        loop=[next(iter(nxt))]
        while True:
            q=nxt.pop(loop[-1])
            if q==loop[0]:break
            loop.append(q)
        yield tuple(loop)

def _convex(points,loop,normal):
    # A second oblique cut may re-enter the first one. Split only concave
    # caps, keeping vertex order, including vertices along a straight edge.
    def orient(a,b,c):
        return dot(roof.cross(sub(points[b],points[a]),sub(points[c],points[a])),normal)
    ring=list(loop)
    while len(ring)>3:
        n=len(ring)
        turns=[orient(ring[i-1],b,ring[(i+1)%n]) for i,b in enumerate(ring)]
        if min(turns)>-1.e-9:break
        for i in sorted(range(n),key=lambda j:-turns[j]):
            if turns[i]<1.e-9:break
            a,b,c=ring[i-1],ring[i],ring[(i+1)%n]
            if any(min(orient(a,b,q),orient(b,c,q),orient(c,a,q))>=-1.e-9
                   for q in ring if q not in (a,b,c)):continue
            yield (a,b,c)
            ring.pop(i)
            break
        else:raise ValueError('invalid shoulder cap')
        if len(ring)==n:raise ValueError('flat shoulder cap')
    yield tuple(ring)

def _remove(points,faces,cutter):
    # Only cells inside every plane are removed. Each intersection edge is
    # split once. Keep the inside caps with reversed winding as the new walls.
    pending=[(face,False) for face in faces]
    keep=[]
    split={}
    for normal,d in cutter:
        values={}
        for face,_ in pending:
            for k in face:
                if k not in values:values[k]=dot(normal,points[k])-d
        if not values or min(values.values())>=-_EPS:return faces
        if max(values.values())<=_EPS:continue
        inside=[]
        for face,is_cap in pending:
            neg,pos=[],[]
            for j,b in enumerate(face):
                a=face[j-1]
                u,v=values[a],values[b]
                if (u<-_EPS and v>_EPS) or (u>_EPS and v<-_EPS):
                    edge=(min(a,b),max(a,b))
                    if edge not in split:
                        split[edge]=len(points)
                        points.append(roof.lerp(points[a],points[b],u/(u-v)))
                    neg.append(split[edge])
                    pos.append(split[edge])
                if v<=_EPS:neg.append(b)
                if v>=-_EPS:pos.append(b)
            if len(neg)>=3:inside.append((tuple(neg),is_cap))
            if not is_cap and len(pos)>=3:keep.append(tuple(pos))
        caps=list(_boundary(f for f,_ in inside))
        for loop in caps:
            inside.extend((f,True) for f in _convex(points,loop,normal))
        pending=inside
    keep.extend(f[::-1] for f,cap in pending if cap)
    # A subsequent plane may terminate inside an earlier edge. Stitch both
    # surfaces so the new shoulder has no hanging vertices.
    def chain(a,b):
        k=split.get((min(a,b),max(a,b)))
        if k is None:return [a]
        return chain(a,k)+chain(k,b)
    return [tuple(v for j,b in enumerate(face) for v in chain(face[j-1],b)) for face in keep]

def carve_last(m,key,start,face0,tools,raise_key=None):
    fs=m.groups[key]
    # Work on the most recent single member, never reindex an earlier part.
    vs=m.points[start:]
    polys=[tuple(i-start for i in face) for face in fs[face0:]]
    for cutter in tools:
        polys=_remove(vs,polys,cutter)
    for raised in (raise_key if isinstance(raise_key,list) else [raise_key] if raise_key else []):
        # The tool traces the tenon footprint one fen below a flat, exposed
        # shoulder. Extend its floor through the surface, retaining shared edges.
        center,axis,w,d,proj,*flare=raised
        depth=.84 if flare else 1.
        v=roof.cross(Y,axis)
        moved=0
        for i in {k for f in polys for k in f}:
            q=sub(vs[i],center)
            if (abs(q[1]+depth)<_EPS and abs(dot(q,axis))<=w*.5+_EPS
                    and abs(dot(q,v))<=d*.5+_EPS):
                vs[i]=ma(vs[i],Y,depth+proj)
                if flare:vs[i]=ma(vs[i],v,2.*dot(q,v)*flare[0]/d)
                moved+=1
        assert moved>=4,moved
    used=sorted({k for f in polys for k in f})
    ids={k:start+i for i,k in enumerate(used)}
    m.points[start:]=[vs[k] for k in used]
    del fs[face0:]
    for f in polys:
        # Start planar faces at a true corner for the Houdini UV projection.
        def strength(i):
            a,b,c=vs[f[i-1]],vs[f[i]],vs[f[(i+1)%len(f)]]
            n=roof.cross(sub(a,b),sub(c,b))
            return dot(n,n)
        j=0 if strength(0)>1.e-13 else max(range(len(f)),key=strength)
        fs.append(tuple(ids[i] for i in f[j:]+f[:j]))
    return len(used)

def three_way(l,center,axes,widths,height=15.,slope=(0.,0.,0.)):
    # Two orthogonal arms and the upper 45-degree member. Independent mating
    # levels away from the triple overlap preserve the shoulder on each cheek.
    gap=l.o['fit']
    low=height*l.o['lapshare']
    high=height-low
    seat=high-.8
    a,b,c=(band(center,roof.cross(Y,v),w+gap) for v,w in zip(axes,widths))
    below=lambda z:[under(ma(center,Y,z),slope)]
    over=lambda z:[above(ma(center,Y,z),slope)]
    return ([b+over(low),c+over(seat)],
            [a+below(low),c+over(high)],
            [b+below(high),a+below(seat)])

def through_pair(l,p,axes,w=10.,h=15.):
    a,b=[band(p,roof.cross(Y,v),w+l.o['fit']) for v in axes]
    bed=ma(p,Y,h*.5)
    return ([b+[above(bed)]],[a+[under(bed)]])

def spigot(l):
    scale=l.o['spigot']
    return 35./16.5*scale,65./16.5*scale

def post_top(m,l,center):
    # The cap and the shaft share the post's upper ring. No hidden disk.
    r,h=spigot(l)
    if not r:return
    outer=m.groups['pillar'].pop()
    ring=outer
    e=min(r*.18,l.o['ease']*.95)
    for height,radius in ([(0.,r),(h-e,r),(h,r-e)] if e else [(0.,r),(h,r)]):
        nxt=tuple(range(len(m.points),len(m.points)+len(outer)))
        m.points.extend(roof.pt(ma(center,Y,height),X,x*radius,Z,-z*radius)
                        for x,z in roof.circle(len(outer)))
        for i,b in enumerate(ring):
            m.groups['posttenon'].append((ring[i-1],b,nxt[i],nxt[i-1]))
        ring=nxt
    m.groups['posttenon'].append(ring)

def bore(m,l,center,v,n,outer,key,rect=None):
    # Stitch a bottom loop of arbitrary valence to an independent blind bore.
    # Pair by polar order, avoiding a center vertex on the empty opening.
    r,h=spigot(l)
    g=l.o['fit']*.5
    if rect:
        w,d,h=rect
        contour=roof.box(w*.5+g,d*.5+g)
    else:
        contour=[(x*(r+g),y*(r+g)) for x,y in roof.circle(28 if l.o['quality'] else 16)]
    def points(height):
        ids=tuple(range(len(m.points),len(m.points)+len(contour)))
        m.points.extend(roof.pt(ma(center,Y,height),v,x,n,y) for x,y in contour)
        return ids
    inner=points(0.)
    end=points(h+g)
    def angle(i):
        q=sub(m.points[i],center)
        a=atan2(dot(q,n),dot(q,v))
        return a if a>=-1.e-8 else a+2*pi
    a,b=[sorted(loop,key=angle) for loop in (outer,inner)]
    i=j=0
    while i<len(a) or j<len(b):
        if j==len(b) or i<len(a) and angle(a[i])<=angle(b[j]):
            face=(a[i-1],b[j-1],a[i])
            i+=1
        else:
            face=(a[i-1],b[j-1],b[j])
            j+=1
        m.groups[key].append(face)
    for i,k in enumerate(inner):
        m.groups[key].append((k,inner[i-1],end[i-1],end[i]))
    m.groups[key].append(end[::-1])

def corner_basis(p):
    return (mul(X,1 if p[0]>0 else -1),mul(Z,1 if p[2]>0 else -1),
            unit((1 if p[0]>0 else -1,0.,1 if p[2]>0 else -1)))

def course(l,p,index):
    h=(12. if l.fo else 11.)+index*21.
    widths=(10.,10.,11.) if l.fo else (10. if index else 11.,11.,11. if not index else 10.)
    return three_way(l,ma(p,Y,h),corner_basis(p),widths,21. if not (l.fo or index) else 15.)

def tilted_joint(l,p,j,grade):
    # The descending ang bears against a sloping rebate below the crossed
    # members. Distances are projections on the two faces, as in the eave solver.
    u,v,a=corner_basis(p)
    d=(47.,47.,94.)[j]
    q=ma(p,a,d*sqrt(2))
    slope=mul(a,grade/sqrt(2))
    h=(75.,90.,105.)[j]-d*grade
    bed=ma(q,Y,h+5.65)
    gap=l.o['fit']
    slot=band(q,roof.cross(Y,a),10.7+gap)
    bedcut=slot+[under(bed,slope)]
    # Trim the top of the diagonal within the cheeks of both arms.
    tongue=band(q,a,10.*sqrt(2)+10.7+gap+1.)+[above(bed,slope)]
    # Keep a web between two parallel sloping housings. Third crossing
    # follows the slope too, so both cheeks retain stock at steep settings.
    seat=ma(q,Y,h+(10.25 if j<2 else 8.65))
    xcut=band(q,u,10.+gap)+[above(seat,slope)]
    zcut=band(q,v,10.+gap)+[under(seat,slope)]
    next_bed=[[above(ma(q,Y,h+15.),slope)]+slot] if j<2 else []
    return ([bedcut,xcut]+next_bed,[bedcut,zcut]+next_bed,[tongue],slot+[above(ma(q,Y,h),slope)])

def straight_bed(l,p,n,j,grade):
    q=ma(p,n,47.)
    h=(75.,90.)[j]-grade*47.
    slope=mul(n,grade)
    gap=l.o['fit']
    slot=band(q,roof.cross(Y,n),10.+gap)
    seat=ma(q,Y,h+5.65)
    tools=[slot+[under(seat,slope)]]
    if not j:tools.append([above(ma(q,Y,h+15.),slope)]+slot)
    return tools,band(q,n,10.+gap)+[above(seat,slope)],slot+[above(ma(q,Y,h),slope)]

def corner_tie(l,p,t,n,offset,key,grade,bearing):
    # Cut in corner-local axes, without changing the pitch along the bay.
    # t points OUT along this wall, n is the outward normal of the facade.
    g=l.o['fit']
    q=roof.pt(p,t,offset,n,offset)
    diag=unit(roof.add(n,t))
    side=roof.cross(Y,diag)
    ramp=mul(diag,grade/sqrt(2))
    tools=[]
    if key in ('press','luohan','tiaoyan','insidefang'):
        # Opposite cheek takes the complementary half of the same mitre.
        tools.append([(sub(n,t),dot(sub(n,t),q)+.5*g)])
    if key=='press':
        H=min(120.,bearing+14.5)
        tools+= [band(p,side,16.+g)+[(diag,dot(diag,p)+g*.5),above(ma(p,Y,H))],
                 band(p,side,10.7+g)+[under(ma(p,Y,115.4),ramp)]]
    elif key=='upperfang':
        # The second sloping tail is capped horizontally where it reaches the tie.
        run=(bearing-90.)/grade-2.8
        tools.append(band(p,n,10.+g)+[(mul(t,-1),-dot(p,t)+run+g*.5),
                     under(ma(p,Y,100.4),mul(t,grade))])
    elif key=='luohan':
        tools.append(band(q,side,10.7+g)+[under(ma(p,Y,115.4),ramp)])
    elif key=='insidefang':
        tools.append(band(q,side,10.7+g)+[under(ma(p,Y,100.4),ramp)])
    return tools

def tail_fit(l,p,axis,j,grade,ceiling):
    # Reference line of the back shoulder, projected from the actual lever.
    run=(ceiling-(75.,90.,105.)[j])/grade
    c=roof.pt(p,axis,(13.5-run)*sqrt(2.),Y,ceiling)
    length,width,h=8.,5.6,l.o['tailkey']
    across=roof.cross(Y,axis)
    def walls(g):return band(c,axis,length+g)+band(c,across,width+g)
    g=l.o['fit']
    pin=walls(0.)+[above(ma(c,Y,-1.))]
    hole=walls(g)+[under(ma(c,Y,h+g*.5))]
    return (c,axis,length,width,h),pin,hole

def peg_data():
    # 25 x 20 x 60 mm at the reference NC scale, divided across the joint.
    return 25./16.5,20./16.5,30./16.5

def pin_cut(l,q,v):
    w,d,h=peg_data()
    gap=l.o['fit']
    return band(q,v,w+gap)+band(q,roof.cross(Y,v),d+gap)+[above(ma(q,Y,-h-gap*.5))]

def pin(m,p,v):
    w,d,h=peg_data()
    m.timber.skin('doushuan',p,v,[(-w*.5,-h,h,d),(w*.5,-h,h,d)],min(.078,m.timber.radius))
