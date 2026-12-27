"""Frame joints. Coordinates are fen in the host layout. +Y up, +Z front.
Only recorded locations are treated as evidence. Hidden profiles are fits.
"""
from math import sqrt,hypot
if 'roof' not in globals():import roof
if 'carve_last' not in globals():
    from tang_joinery import (carve_last,band,above,under,_convex,post_top,through_pair)
    from tang_wood import _inset
X,Y,Z=roof.X,roof.Y,roof.Z
pt,ma,dot,mul,sub,unit=roof.pt,roof.ma,roof.dot,roof.mul,roof.sub,roof.unit

def frame_mark(m,study,layer,vector=Y):
    d=m.timber.members[-1][3]
    d.setdefault('study',{})[study]=(layer,vector)

def _limit(p,v,d):
    return v,dot(p,v)+d

def frame_socket(cx,v,w,length,lo,hi,g):
    return band(cx,v,length+g)+band(cx,roof.cross(Y,v),w+g)+[
        above(ma(cx,Y,lo-g*.5)),under(ma(cx,Y,hi+g*.5))]

def silver(l,q,n):
    """Half of a butterfly section. The block slides on from the inboard side."""
    g=l.o['fit']
    length,neck,flare,h=6.1,3.45,1.05,l.o['silverh']
    v=roof.cross(Y,n)
    # Temporary footprint in the arm. Its cap is raised and widened.
    stamp=band(q,n,length)+band(q,v,neck)+[above(ma(q,Y,-.84))]
    hole=[under(ma(q,Y,h+g*.5)),_limit(q,n,.5*(length+g))]
    for s in (-1,1):
        hole.append(_limit(q,ma(mul(v,s),Y,-flare/h),neck*.5+g*.5))
    return (q,n,length,neck,h,flare),stamp,hole

def frame_wedge(l,q,n,length,w,h,taper=.155):
    # Width changes linearly through the bed. Each half goes into a
    # different piece. One common cutter creates both socket surfaces.
    g=l.o['fit']
    v=roof.cross(Y,n)
    planes=band(q,n,length+g)
    for s in (-1,1):
        planes.append(_limit(q,ma(mul(v,s),Y,-w*taper/h),(w+g)*.5))
    return (q,n,length,w,h,taper),planes+[above(ma(q,Y,-(h+g)*.5)),under(ma(q,Y,(h+g)*.5))]

def loose_wedge(m,desc):
    q,n,length,w,h,taper=desc
    v=roof.cross(Y,n)
    start=len(m.points)
    r=min(.11,m.timber.radius*.45)
    # v cross -n = Y. Keep the same plan axes as the two receivers.
    m.skin('anxie',[[pt(ma(q,Y,s*h*.5),v,x,n,-z)
        for x,z in roof.box(w*(.5+s*taper*.5),length*.5,r)] for s in (-1,1)])
    m.timber.record(start,'anxie',n,origin=q,axis=n)
    m.timber.wedges+=1

def tie_layout(l):
    # The tie is not necked down. Reserve the core below the spigot, and
    # stop the two perpendicular ends short of one another at the corners.
    beds={}; runs=[]
    g=l.o['fit']
    w,h=11.,20.
    lines=list(l.lines)
    if l.fo:
        for s in (-1.,1.):
            lines.extend([(mul(X,s),Z,l.x[-2],l.z[1:-1]),(mul(Z,s),X,l.z[-2],l.x[1:-1])])
    for n,v,d,grid in lines:
        def center(a):
            x,_,z=pt((0,0,0),n,d,v,a)
            return l.center(x,z)
        for a,b in zip(grid,grid[1:]):
            u,r=center(a),center(b)
            slope=(r[1]-u[1])/(b-a)
            ends=[]
            for p,s in ((u,1),(r,-1)):
                corner=(abs(p[0])==l.A and abs(p[2])==l.D or l.fo and abs(p[0])==l.x[-2] and abs(p[2])==l.z[-2])
                reach=max(5.94 if corner else 3.45,l.r*.85-l.o['lanin'])
                axis=mul(v,s)
                bed=ma(p,Y,-1.55)
                q=pt(bed,axis,reach,Y,s*slope*reach-h*.5)
                ends.append(q)
                # Clip height first so the lower shaft stays untouched.
                # Isolate this cheek before cutting the pitch. Opposing
                # rakes need not meet on the central axis of a round post.
                lane=(s+1.)*.5+int(bool(v[0]))*2.
                tool=[under(ma(p,Y,-.25-lane*.09)),above(ma(p,Y,-26.-lane)),
                      _limit(p,mul(axis,-1),-reach+g*.5)]+band(p,n,w+g)+[
                      above(ma(bed,Y,-h-.5*g),mul(v,-slope)),
                      under(ma(bed,Y,.5*g),mul(v,-slope))]
                beds.setdefault((p[0],p[2]),[]).append(tool)
            runs.append((u,r,v,ends[0],ends[1],w,h))
    return beds,runs

def mortise_post(m,l,x,z,start,first,tools):
    # Keep the top cap for post_top. The notch bottoms are blind, with a
    # short bridge of wood between the opening and the upper bearing face.
    if tools:
        carve_last(m,'pillar',start,first,tools)
        fs=m.groups['pillar']
        y=l.center(x,z)[1]
        idx=next(i for i in range(first,len(fs)) if all(abs(m.points[j][1]-y)<1.e-6 for j in fs[i]))
        fs.append(fs.pop(idx))
        m.timber.cuts+=len(tools)
    post_top(m,l,l.center(x,z))
    d=dict(origin=l.center(x,z),axis=Y,cuts=len(tools))
    m.timber.members.append(('pillar',start,len(m.points),d))

def rail_between(m,run,focus=None,view=0):
    a,b,v,p,q,w,h=run
    if focus:
        # Crop the remote end only. Slope, end face and local bevel are
        # identical to the uncut member in the hall.
        if focus not in (a,b):return
        axis=v if focus==a else mul(v,-1)
        f=34./dot(sub(q,p),v)
        if focus==a:q=roof.lerp(p,q,f)
        else:p=roof.lerp(q,p,f)
    key='inner_tie' if m.timber.l.fo and abs(a[0])<m.timber.l.A and abs(a[2])<m.timber.l.D else 'tie'
    m.timber.rail(key,p,q,w,h)
    if focus:frame_mark(m,view,1,axis)

def _cap_polygons(m,key,ids,normal):
    # A flared end is concave in plan. Split before exporting or cutting.
    m.groups[key].extend(_convex(m.points,tuple(ids),normal))

def _tooth(m,l,anchor,v,row,ring,male):
    # Work around one free end from -breadth to +breadth. End the stock
    # two fen shy of the joint to keep the shoulders part of its skin.
    side=roof.cross(Y,v)
    length=l.o['mantislen']
    g=0. if male else l.o['fit']*.5
    start,y,h,w=row
    seam=start+(2. if male else -2.-length)
    neck,head=w*.117,w*.265
    a=[(0.,w*.5),(0.,neck+g),(.44*length-g,neck+g),
       (.61*length-g,head+g),(.74*length+g,head+g),(length+g,.085*w+g)]
    path=[(x,-z) for x,z in a]+a[::-1]
    lower=[ring[0]]
    upper=[ring[3]]
    for dx,z in path:
        c=pt(anchor,v,seam+dx,side,z)
        lower.append(len(m.points))
        upper.append(len(m.points)+1)
        m.points.extend((ma(c,Y,y),ma(c,Y,h)))
    lower.append(ring[1]);upper.append(ring[2])
    if not male:lower.reverse();upper.reverse()
    for i in range(1,len(lower)):
        m.groups['fang'].append((lower[i-1],lower[i],upper[i],upper[i-1]))
    _cap_polygons(m,'fang',lower[::-1],mul(Y,-1))
    _cap_polygons(m,'fang',upper,Y)

def head_tie(m,l,p,q,v,left,right):
    # The splice is carried out just beyond the shoulder where the
    # transverse tongue crosses the wall. Do not bury it in that notch.
    start=len(m.points)
    base=(p[0],l.base,p[2])
    length=dot(sub(q,p),v)
    g=l.o['fit']*.5
    side=roof.cross(Y,v)
    if left:
        lift=p[1]-l.base
        rows=[(20.,53.+lift,68.+lift,10.),(65.,53.+lift,68.+lift,10.),(73.,51.,70.,10.6)]
    else:rows=[(16.+l.o['mantislen'],51.,70.,10.6)]
    if right:
        lift=q[1]-l.base
        rows.extend([(length-73.,51.,70.,10.6),(length-65.,53.+lift,68.+lift,10.),
                     (length-20.,53.+lift,68.+lift,10.)])
    else:
        a,b=5.4+g,5.73+g
        for s,y,h in [(-b-.1,51.,70.),(-b,53.,70.),(-a-.1,53.,70.),
                      (-a,53.,60.5),(a,53.,60.5),(a+.1,53.,70.),
                      (b,53.,70.),(b+.1,51.,70.),(12.,51.,70.)]:
            rows.append((length+s,y,h,10.6))
    fs=m.groups['fang']
    first=len(fs)
    m.skin('fang',[[pt(ma(base,v,x),side,b,Y,(lo+hi)*.5+y)
                    for b,y in roof.box(w*.5,(hi-lo)*.5)] for x,lo,hi,w in rows],caps=False)
    end=len(m.points)
    if left:fs.append(tuple(range(start+3,start-1,-1)))
    else:_tooth(m,l,base,v,rows[0],list(range(start,start+4)),False)
    if right:fs.append(tuple(range(end-4,end)))
    else:
        _tooth(m,l,base,v,rows[-1],list(range(end-4,end)),True)
        m.timber.mantises+=1
    tools=[]
    if v[0] and (left or right):
        t=v if left else mul(v,-1)
        bed=pt(p if left else q,t,57.,Y,53.)
        tools=through_pair(l,bed,(t,side))[0]
        carve_last(m,'fang',start,first,tools)
        m.timber.cuts+=1
    m.timber.record(start,'fang',v,origin=base,axis=v,cuts=len(tools),tip=not right)
    return m.timber.members[-1]

def prism(m,key,p,u,v,shape,w,grain,tools=()):
    # Extrude a possibly re-entrant side section in its own plane.
    axis=roof.cross(u,v)
    a=len(m.points)
    first=len(m.groups[key])
    bevel=min(.115,.49*m.timber.radius)
    stages=[(-.5*w,bevel),(-.5*w+bevel,0.),(.5*w-bevel,0.),(.5*w,bevel)] if bevel else [(-.5*w,0.),(.5*w,0.)]
    m.skin(key,[[pt(ma(p,axis,d),u,x,v,y) for x,y in (_inset(shape,r) if r else shape)]
                for d,r in stages],caps=False)
    n=len(shape)
    b=len(m.points)
    _cap_polygons(m,key,range(a+n-1,a-1,-1),mul(axis,-1))
    _cap_polygons(m,key,range(b-n,b),axis)
    if tools:
        carve_last(m,key,a,first,tools)
        m.timber.cuts+=len(tools)
    m.timber.record(a,key,grain,origin=p,axis=grain,cuts=len(tools))

def brace_frame(m,l,x,z,hi,peak,ph,pw,key='pingliang'):
    """Solve the height of the shoulders before setting out the two braces."""
    w=m.timber
    p=(x,hi,0.)
    thick,breadth=(13.,10.5) if l.fo else (230./16.5,130./16.5)
    depth=l.o['footin']
    gap=w.gap
    crown=peak-hi-8.
    foot=z-24.
    bed=-max(1.6,1.72*l.o['shoulder'])
    run=foot-7.
    # True depth normal to the raking member. Solve for vertical projection.
    pitch=(crown-bed)/run
    for _ in range(12):
        vertical=thick*hypot(1.,pitch)
        pitch=(crown-bed-vertical)/run
    lap=min(8.2,.68*vertical/pitch)
    stops=[]
    for s in (-1,1):
        v=mul(Z,s)
        q=pt(p,v,foot,Y,bed)
        # A shallow bed for the shoulder and a deeper blind seat for the
        # actual foot. Its outer cheek slopes against the locking wedge.
        lead=8.5+abs(bed)/pitch
        stops.extend([[_limit(q,mul(v,-1),lead),_limit(q,v,8.4),above(q)]+band(q,X,breadth+gap+.86),
                      [_limit(q,mul(v,-1),3.8+gap*.5),above(ma(q,Y,-depth-gap*.5)),
                       _limit(q,ma(v,Y,-1.12/depth),6.55+gap*.5)]+band(q,X,breadth+gap)])
    if not l.fo and abs(x)==l.x[-2]:
        # Paired top housings take the two ties to the gable head.
        out=mul(X,1. if x>0 else -1.)
        for j in (-1.,1.):
            c=ma(p,Z,j*z)
            stops.append(band(c,Z,10.+gap)+[_limit(c,mul(out,-1),1.+gap*.5),above(ma(c,Y,-8.))])
    w.girder(key,p,Z,2*z+24,ph,pw,-ph,tools=stops)
    frame_mark(m,31,0)
    for s in (-1,1):
        v=mul(Z,s)
        # Half-laps occupy opposite cheeks. Both ends continue past the
        # centreline and meet the short ridge bearing on a common flat.
        shape=[(-lap,crown-vertical+pitch*lap),(foot-7.,bed),
               (foot-3.8,bed),(foot-3.8,bed-depth),(foot+3.25,bed-depth),
               (foot+3.25,crown-pitch*(foot+3.25)),(0.,crown),(-lap,crown)]
        tool=[_limit(p,v,lap+gap*.5),_limit(p,mul(X,s),gap*.5)]
        prism(m,'chashou',p,v,Y,shape,breadth,unit(ma(v,Y,-pitch)),[tool])
        frame_mark(m,31,1,(s*.46,1.,0.))
        w.feet+=1
        q=pt(p,v,foot,Y,bed)
        # Narrow toe, square back. This key is driven in beside the foot.
        prism(m,'zuoxie',q,v,Y,[(3.25,-depth),(5.43,-depth),(6.55,0.),
              (6.55,.77),(3.25,.77)],breadth-.26,v)
        frame_mark(m,31,1.55,(s*.30,1.,s*.58))
    w.skin('ridgepad',p,Z,[(-lap,crown,crown+4.,14.),(lap,crown,crown+4.,14.)],w.radius)
    frame_mark(m,31,2.15)

def eave_beam(m,l,x,deck=(),sample=False):
    """Both second jumps are the ends of one beam. A study cuts only the
    remote length and retains the production shoulder and working faces."""
    wood=m.timber
    p=(x,l.base+53.,0.)
    a=l.D
    half=(10.+wood.gap)*.5
    edge=max(.035,min(.16,wood.radius*.64))
    level=l.o['beamseat']-21.
    stock=320./16.5
    height=420./16.5
    ease=l.o['shoulder']*.76
    # Relative to the original back datum. Keep a flat shoulder over the
    # rear block and clear the inner tip of the upper crossing member.
    side=[(-94.,13.-height,13.,stock),
          (-79.,13.-height-.064*height*ease,13.,stock),
          (-68.,-15.-ease,11.8,stock-1.6*ease),
          (-58.,-18.2-.4*ease,7.,14.8),(-51.,-20.45,2.,11.9),
          (-44.,-21.,0.,11.),(-25.,-21.,0.,11.),
          (-half-edge,-21.,0.,11.),(-half,level,0.,11.),
          (half,level,0.,11.),(half+edge,-21.,0.,11.),
          (29.,-21.,0.,11.)]
    roll=list(reversed([(54.-r,h-21.) for r,h in wood.roll_shape(21.,15.,.27,wood.nc)]))
    shoulder=39.4
    for j,(v,h) in enumerate(roll):
        if abs(v-shoulder)<.18:continue
        side.append((v,h,-6. if v>shoulder else 0.,11.))
    for v,top in ((shoulder-edge,0.),(shoulder,-6.)):
        i=next(i for i in range(1,len(roll)) if roll[i][0]>=v)
        (b,c),(d,e)=roll[i-1:i+1]
        side.append((v,c+(e-c)*(v-b)/(d-b),top,11.))
    rows=sorted((a+v,b,c,w) for v,b,c,w in side)
    if sample==-1:rows=[(-v,b,c,w) for v,b,c,w in reversed(rows)]
    if not sample:rows=[(-v,b,c,w) for v,b,c,w in reversed(rows)]+rows
    cuts=list(deck)
    keys=[]
    for s in ((-1.,) if sample==-1 else (1.,) if sample else (-1.,1.)):
        n=mul(Z,s)
        desc,stamp,_=silver(l,pt(p,n,a+47.,Y,-6.),n)
        cuts.append(stamp)
        keys.append(desc)
    wood.skin('sichuan',p,Z,rows,wood.radius,tools=cuts,raise_key=keys)
    wood.beams+=1
    wood.laps+=len(keys)
    wood.heads+=len(keys)
    wood.silvers+=len(keys)
    if sample:
        frame_mark(m,29,0)
        frame_mark(m,36,1.)
    return rows

def frame_backs(m,l,x,z,hi,ph):
    """Back, two humps and their large blocks in the exposed frame."""
    w=m.timber
    size=l.o['pegsize']
    y=l.base+53.
    # In the original beam, top=13 was relative to y, not zero.
    # Keep the upper datum at 20 and register the underside to the beam.
    p=(x,y,0.)
    seat=y+20.
    level=hi-ph*(1.+.116*.76*l.o['shoulder'])-26.-seat
    def wedge(q,k):
        return frame_wedge(l,q,Z,4.75*size*k,2.4*size*k,5.65*size*k)
    deck=[wedge(pt(p,Z,t*l.D,Y,13.),1.) for t in (.67,.235,-.235,-.67)]
    pairs=[]
    for s in (1,-1):
        c=(x,seat,s*z)
        heels=[wedge(ma(c,Z,d),.94) for d in (10.,-10.)]
        cap=wedge(ma(c,Y,level),.89)
        pairs.append((c,heels,cap))
    profile=eave_beam(m,l,x,[tool for key,tool in deck])
    frame_mark(m,34,0)
    rows=[(d,top,20.,14.) for d,lo,top,width in profile if abs(d)<=l.D-51.]
    clips=deck+[item for _,heels,_ in pairs for item in heels]
    clips.sort(key=lambda item:-item[0][0][2])
    w.skin('jiaobei',p,Z,rows,w.radius,tools=[tool for key,tool in clips])
    frame_mark(m,34,2)
    frame_mark(m,35,0)
    for key,_ in deck:
        loose_wedge(m,key)
        frame_mark(m,34,1)
    for c,heels,cap in pairs:
        stocks=heels+[cap]
        stocks.sort(key=lambda item:-item[0][0][2])
        outline=[(-1.,.21),(-.87,.25),(-.76,.36),(-.59,.76),(-.51,.87),(-.43,1.),
                 (.43,1.),(.51,.87),(.59,.76),(.76,.36),(.87,.25),(1.,.21)]
        w.skin('tuofeng',c,Z,[(a*min(40.5,l.D/6.-5.5),0.,b*level,12.) for a,b in outline],w.radius,
               tools=[tool for _,tool in stocks])
        frame_mark(m,35,2)
        w.socket(ma(c,Y,level),X,29.,26.,11.,7.,'ludou',10.,11.,tools=[cap[1]])
        frame_mark(m,35,4)
        for key,_ in heels:
            loose_wedge(m,key)
            frame_mark(m,35,1)
        loose_wedge(m,cap[0])
        frame_mark(m,35,3)
    return seat,level
