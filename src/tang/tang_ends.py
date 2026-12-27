"""Interior bracket ring and end frames. Coordinates in fen, Y up.
All bearing datums are shared by the working assembly and exploded views.
"""
from math import sqrt
if 'roof' not in globals():import roof
if 'carve_last' not in globals():
    from tang_joinery import band,under,above,three_way
    from tang_frame import frame_mark,brace_frame
    from tang_bearings import _round_span
X,Y,Z=roof.X,roof.Y,roof.Z
ma,pt,mul,unit,sub,dot=roof.ma,roof.pt,roof.mul,roof.unit,roof.sub,roof.dot

def _sgn(v):return 1. if v>0. else -1.

def _landing(m,key,p,v,half,width,height,spread=0.):
    """Flat bearing with a short splayed foot, independent of cap height."""
    if height<1.e-6:return
    h=min(height*.35,1.8)
    prof=[(-half,0.,height,width),(half,0.,height,width)]
    if spread:
        prof=[(-half-spread,0.,h,width),(-half-.60*spread,0.,h+.16*(height-h),width),
              (-half-.22*spread,0.,.82*height,width)]+prof+[
              (half+.22*spread,0.,.82*height,width),(half+.60*spread,0.,h+.16*(height-h),width),
              (half+spread,0.,h,width)]
    m.timber.skin(key,p,v,prof,m.timber.radius)

def _stack(m,p,axis,level,dist,role='indou',width=11.,seat=5.,ears=3.6,second=0.):
    m.timber.socket(pt(p,axis,dist,Y,level),axis,16.,16.,seat,ears,role,width,second)

def _reach(l):
    return l.o['injump']

def inner_set(m,l,x,z,field=None,regular=False):
    """A single radial stack. The side, bay and diagonal cases end at the
    ceiling stringer. Only a straight cross-frame has four advancing arms."""
    wood=m.timber
    p=(x,l.base,z)
    corner=not regular and field is None and z and abs(x)==l.x[-2]
    side=field is None and not z
    diag=bool(corner)
    if diag:n=unit((-_sgn(x),0.,-_sgn(z)))
    else:n=field or (mul(X,-_sgn(x)) if side else mul(Z,-_sgn(z)))
    t=roof.cross(Y,n)
    mode=42 if field else 41 if diag else 40 if side else 39
    reach=_reach(l)
    # x/z components of the last oblique projection meet both stringers.
    distances=([reach-42.,reach-21.,reach] if field else
               [26.*sqrt(2),43.*sqrt(2),43.*sqrt(2),reach*sqrt(2)] if diag else
               [25.,reach-20.,reach,reach] if side else [25.,46.,67.,90.])
    def tag(level):
        frame_mark(m,mode,level)
        wood.members[-1][3]['inner_kind']=mode
    if not field:
        wood.socket(p,X if diag else t,32.,32. if diag else 30.,12.,8.,'ludou',
                    10.,10. if diag else 11.,(-1 if x*z>0 else 1) if diag else 0,post=True)
        tag(0.)
    # A separate through block carries the first arm of each infill.
    if field:
        _stack(m,p,n,47.,0.,second=10.)
        tag(0.)
    levels=[52.,72.,92.] if field else [12.,32.,52.,72.]
    for i,(h,d) in enumerate(zip(levels,distances)):
        seat=ma(p,Y,h)
        last=i==len(levels)-1
        # Wall members continue through ordinary sets, L-shaped returns at
        # the inner corners. Only one oblique arm is cut at the triple lap.
        if diag:
            a,b=mul(X,-_sgn(x)),mul(Z,-_sgn(z))
            cuts=three_way(l,seat,(a,b,n),(10.,10.,11.))
            for k,v in enumerate((a,b)):
                wood.arm('inreturn',seat,v,-32. if i<2 else -14.,31. if not i else 45.,
                         10.,15.,13.,tools=cuts[k],squarehead=bool(i),heel=i==1)
                tag(i+1+.30*k)
        elif not field:
            half=31. if not i else 45.
            wood.arm('inmud' if not i else 'inwall',seat,t,-half,half,10.,15.,16.,
                     lap=(11.,'top',7.5),heel=bool(i),squarehead=bool(i))
            tag(i+1)
        else:
            # The mid-bay wall piece ends at the sides of the first arm.
            # All later arms return only to the wall plane.
            if i==1:_stack(m,p,n,h-5.,0.,second=10.)
            if i==1:tag(i+.74)
        start=((11. if last else -9.) if field else -32. if i<2 else -12.)
        key=('infill' if field else 'indiagonal' if diag else 'inside4' if last and not side else 'inarm')
        wood.arm(key,seat,n,start,d+7.,11.,15.,min(19.,d*.67),tip=.34 if diag and i==2 else .27,
                 lap=None if field or diag else (10.,'base',7.5),tools=cuts[2] if diag else (),
                 heel=i>0 or bool(field),squarehead=bool(side and last))
        tag(i+1.61)
        if not field and not last:
            if diag:
                for v in (a,b):
                    _stack(m,p,v,h+15.,23.)
                    tag(i+1.85)
                    if not i:
                        _stack(m,p,v,h+15.,-25.)
                        tag(i+1.85)
            else:
                for s in (-1.,1.):
                    _stack(m,p,t,h+15.,s*(24. if not i else 37.),width=10.)
                    tag(i+1.85)
            if not i and not diag:
                _stack(m,p,n,h+15.,-25.)
                tag(i+1.85)
        if not last:
            _stack(m,p,n,h+15.,d)
            tag(i+1.85)
    if not field and not side:
        level=121.-600./21.
        foot=level-.116*600./21.*l.o['shoulder']
        _landing(m,'inheel',ma(p,Y,87.),Z,4.3,12.,foot-87.)
        tag(5.)
        if not diag:
            _stack(m,p,n,87.,90.,'inheel',0.,level-87.,0.)
            tag(5.)
            return
    # One stationary tower of blocks above the third side jump. Its
    # terminal cross-piece seats the ceiling. There is no phantom 4th span.
    d=distances[-1]
    if not field:
        _stack(m,p,n,87.,d)
        tag(5.)
        wood.arm('inwing',ma(p,Y,92.),n,d-24.,d+10.,11.,15.,10.,tip=.42,squarehead=True)
        tag(5.5)
    wood.socket(pt(p,n,d,Y,107.),n,14.,14.,3.,0.,'indou',0.)
    tag(6.)
    q=pt(p,n,d,Y,110.)
    if diag:
        # Two short wings meet at the same splayed bearing, below the mitre.
        for k,v in enumerate((a,b)):
            wood.arm('inling',q,v,-8.,9.,10.,7.,5.,lap=(10.,'base' if k else 'top',3.5),heel=True)
            tag(6.3+.3*k)
    else:
        half=min(23.,(l.z[-2] if n[0] else l.x[2]-l.x[1])*.5-reach-10.) if field else 23.
        half=max(8.,half)
        wood.arm('inling',q,t,-half,half,10.,7.,min(11.,half*.6))
        tag(6.5)

def inner_ring(m,l):
    for x,z in l.inner:inner_set(m,l,x,z)
    a,b=l.x[-2],l.z[-2]
    w=m.timber
    for s in (-1.,1.):
        for n,t,d,stations in ((mul(Z,s),X,b,l.x[1:-1]),(mul(X,s),Z,a,l.z[1:-1])):
            for u,v in zip(stations,stations[1:]):
                p=pt((0.,l.base,0.),n,d,t,(u+v)*.5)
                if l.o['innerfield']:inner_set(m,l,p[0],p[2],mul(n,-1))
                half=(v-u)*.5-45.
                for base in (32.,52.,72.):
                    spans=[(-half,half)]
                    if l.o['innerfield'] and base!=32.:
                        gap=(11.+w.gap)*.5
                        spans=[(-half,-gap),(gap,half)]
                    for start,end in spans:
                        w.rail('inrail',pt(p,t,start,Y,base+7.5),pt(p,t,end,Y,base+7.5),10.,15.)
    for x in (-a,a):
        _landing(m,'insidehead',(x,l.base+87.,0.),Z,10.,14.,121.-600./21.-87.,12.)
        _landing(m,'incap',(x,l.base+121.,0.),X,18.,13.,3.)
    # A high longitudinal bearing under each concealed beam, separated
    # from the rounded back of the exposed beam by the existing half lap.
    for z in (-b,b):
        for x in l.x[1:-1]:
            if abs(x)==a:
                _landing(m,'incap',(x+_sgn(x)*6.,l.base+117.5,z+_sgn(z)*10.),X,20.,32.,6.5)
            else:_landing(m,'incap',(x,l.base+117.5,z),X,9.,12.,6.5)

def milk_beam(m,l,x,z,n,d,side=False):
    """Between the heel of the second jump and the opposite inner arm."""
    p=(x,l.base,z)
    out=ma(p,n,d)
    lift=l.camber(_sgn(out[0])*l.A,z) if side else l.camber(x,_sgn(out[2])*l.D)
    run=d-54.-32.
    # Both ends have full, plumb shoulders. The throat aligns with the
    # existing through arm on the far side, even under raised corner bays.
    h=l.o['shoulder']
    rows=[(32.+k*run,32.+k*(1.+lift)+b*h,47.+k*(1.+lift)+a,11.+c)
          for k,b,a,c in [(0.,0.,0.,0.),(.08,0.,1.5,1.),(.19,1.,5.,3.7),
                          (.32,2.1,8.,5.),(.5,2.6,9.,5.),(.68,2.1,8.,5.),
                          (.81,1.,5.,3.7),(.92,0.,1.5,1.),(1.,0.,0.,-1.)]]
    m.timber.skin('sidefu' if side else 'rufu',p,n,rows,m.timber.radius)
    m.timber.beams+=1

def inner_ceiling(m,l):
    """Joined stringers. Split the slats around the through pieces. Leave
    1 fen for the facing, entirely below the concealed beams."""
    a,b=l.x[-2]-_reach(l),l.z[-2]-_reach(l)
    w=m.timber
    y=l.base
    walls=[x for x in l.x if abs(x)<a]
    openings=list(zip([-a-5.]+[x+10.2 for x in walls],[x-10.2 for x in walls]+[a+5.]))
    for s in (1.,-1.):
        for i,j in openings:w.rail('pingqi',(i,y+119.,s*b),(j,y+119.,s*b),10.,4.)
        for i,j in ((-b+5.,b-5.),):
            w.rail('pingqi',(s*a,y+119.,i),(s*a,y+119.,j),10.,4.)
    if not l.o['ceiling']:return
    lines=[-a]+walls+[a]
    n=max(4,2*round(b/54.))
    levels=[b*(2*j/n-1.) for j in range(n+1)]
    for i,j in zip(lines,lines[1:]):
        w.rail('coffers',(i,y+123.5,0.),(j,y+123.5,0.),2*b+3.,1.)
        count=max(2,round((j-i)/52.))
        for k in range(count):
            x=i+(j-i)*k/count
            for u,v in zip(levels,levels[1:]):
                w.rail('grid',(x,y+122.,u+1.5),(x,y+122.,v-1.5),3.,2.)
    for u,v in zip(levels,levels[1:]):
        w.rail('grid',(a,y+122.,u+1.5),(a,y+122.,v-1.5),3.,2.)
    for z in levels:w.rail('grid',(-a-1.5,y+122.,z),(a+1.5,y+122.,z),3.,2.)

def end_rows(l):
    """The dormant purlin station on a hip becomes a support on the return."""
    return [l.A+l.J,l.A]+[l.A+l.E-l.side_run(l.S-d) for d in l.purls[2:]]

def hip_seats(l,x):
    # Shared levels for the beam carried by the two keyed posts and all
    # shoulder cuts in its back. Never rise above the hip envelope.
    return min(l.top(l.z[-2]),l.clearance(x,0))-16.

def hip_housings(l,x):
    if abs(x) not in (l.x[-2], (l.x[-3] if l.n>=5 else l.x[-2])):return []
    return [band((x,0.,s*l.D*.25),Z,14.+l.o['fit'])+[above((0.,hip_seats(l,x)-l.o['hiplap'],0.))]
            for s in (-1.,0.,1.)]

def _post(m,p,axis,h,thick,key='hipprop'):
    """A fitted cap and foot, shortened together where the roof runs low."""
    if h<=1.e-6:return
    w=m.timber
    cap=min(5.,h*.26)
    foot=min(6.,h*.29)
    if h<7.:
        _landing(m,key,p,axis,thick*.52,thick,h)
        return
    _landing(m,'endfoot',p,axis,thick*.52,thick,foot,thick*.30)
    half=thick*.38
    w.skin(key,ma(p,Y,foot),axis,[(-half,0.,h-foot-cap,2*half),(half,0.,h-foot-cap,2*half)],w.radius)
    _landing(m,'endcap',ma(p,Y,h-cap),axis,thick*.54,thick,cap)

def _mark_range(m,start,k,level):
    for role,a,b,d in m.timber.members[start:]:
        d.setdefault('study',{})[k]=(level,Y)

def hip_end(m,l,s):
    """Three longitudinal beams at each hip, between the middle and upper
    purlins. Bear a parallel tie at the end of the ridge, plus the return
    of the upper purlin. The 3-bay case has only one inner cross-frame."""
    w=m.timber
    a,b=l.x[-2],l.z[-2]
    row=l.x[-3] if l.n>=5 else a
    v=mul(X,s)
    x1,x2,x3=end_rows(l)[2:5]
    for z in (-b,0.,b):milk_beam(m,l,s*a,z,v,l.A-a,True)
    top=hip_seats(l,row)
    outer=hip_seats(l,a)
    h=l.o['hiplap']
    g=w.gap
    t=8.5+g*.5
    hi=l.top(b*.5)-16.
    underbeam=hi-18.*(1.+.116*.76*l.o['shoulder'])
    for j in (-1,0,1):
        z=b*.5*j
        # Cut from below where the long arm sits over the housed girder.
        # The two housings follow their own roof heights.
        profile=[(row-8.5,top)]
        if a>row and outer<top-.000001:
            stop=min(a-12.,max(row+20.,x2))
            profile.append((stop,top))
            profile.append((a-10.,outer))
        profile.append((max(x2,a)+10.,outer))
        cuts=[]
        for x in sorted({row,a}):
            cuts.append(band((s*x,0.,0.),X,2*t)+[under((0.,hip_seats(l,x)-h,0.))])
        first=len(w.members)
        w.skin('hipfu',(0.,0.,z),v,[(x,y-18.,y,14.) for x,y in profile],w.radius,tools=cuts)
        _mark_range(m,first,43,1.)
        def surface(x):
            for (u,lo),(r,up) in zip(profile,profile[1:]):
                if u<=x<=r:return lo+(up-lo)*(x-u)/(r-u)
            return outer
        # At a narrow return the purlin may land directly on the beam.
        # Locate a continuous flat under all three seats.
        first=len(w.members)
        if j and row!=a:
            _post(m,(s*l.ridge,top,z),X,underbeam-top,13.)
        if not j:
            _post(m,(s*x3,surface(x3),z),X,hi-surface(x3),13.)
        _mark_range(m,first,43,2.)
    if row!=a:
        first=len(w.members)
        brace_frame(m,l,s*l.ridge,b*.5,hi,l.top(0.)-12.,18.,16.,key='taiping')
        _mark_range(m,first,43,3.)
    # Lower slope, from the inner support to the end of the lever.
    # Short outer arms at the two corners stay clear of the grass posts.
    for z in (-b,0.,b):
        low=l.top(l.D)-36.5+l.camber(s*l.A,z)
        out=x1
        edge=l.A-103.
        left=a+8.5+w.gap*.5
        low0=l.base+124.
        hi0=l.top(.75*l.D)-16.+purl_lift(l,2,abs(z),True)
        # Full course to the end crossing, with a true flat for its plinth.
        end=max(a+30.,min(out-10.,edge))
        first=min(end-1.,max(left+9.,a+28.))
        w.skin('hipstep',(0.,0.,z),v,[(left,low0,low0+16.,14.),(first,low0,low0+16.,14.),
             (end,low,low+17.,14.),(l.A-6.,low,low+17.,14.)],w.radius)
        _post(m,(s*out,low+17.,z),X,hi0-low-17.,12.)

def gable_end_frame(m,l,s):
    """Tie the two returns to the backs of the outermost through beams.
    The transverse head is inset between the principal frame and barge."""
    w=m.timber
    v=mul(X,s)
    a=l.x[-2]
    middle=a+(l.ridge-a)*l.o['headpos']
    mid=min(l.A-84.,l.ridge-23.,max(a+42.,middle))
    y=l.base
    z=l.z[-2]
    r=l.D*.5
    high=l.top(r)-16.
    ridge=l.top(0.)-16.
    thick=16.
    # The upper face rises a single timber depth on leaving the bearing.
    height=min(15.,.28*(ridge-high))
    def soft(t):return t*t*(3.-2.*t)
    def bed(u):return high+height*soft(roof.clamp((r-12.-abs(u))/18.,0.,1.))
    housings=[]
    for j in (-1.,1.):
        start=len(w.members)
        # Place the inner shoulder on the backing beam. Shorten the outer
        # heel to the real rear arm (57 fen inside the side column).
        t=l.A-57.
        end=l.A-20.
        width=10.
        b=min(mid+10.,t-18.)
        profile=[(a-4.,73.,89.,width),(a+9.,73.,89.,width)]
        if b>a+10.:profile.append((b,73.,89.,width))
        for step in range(1,9):
            f=step/8.
            profile.append((b+(t-9.-b)*f,73.-20.*soft(f),89.-21.*soft(f),width))
        profile.append((end,53.,68.,width))
        cross=(s*t,y,j*z)
        w.skin('dingfu',(0.,y,j*z),v,profile,w.radius,
               tools=[band(cross,X,10.+w.gap)+[under(ma(cross,Y,60.5))]])
        _mark_range(m,start,44,0.)
        start=len(w.members)
        back=89.
        _post(m,(s*mid,y+back,j*z),X,bed(z)-thick-y-back,10.,'endprop')
        _mark_range(m,start,44,1.)
        # The projecting ties join the end cheeks of the level beam to the
        # head. Their top surfaces meet the underside of the round purlin.
        q=(s*mid,high,j*r)
        housings.append(band(q,Z,10.+w.gap)+[(v,mid+1.+w.gap*.5),above(ma(q,Y,-8.))])
        w.rail('daqian',(s*(a-1.),high-4.,j*r),(s*(mid+1.),high-4.,j*r),10.,8.)
        frame_mark(m,44,1.3)
    stations=[r-30.+3.*i for i in range(7)]+[r+9.]
    w.skin('endbeam',(s*mid,0.,0.),Z,
           [(u,bed(u)-thick,bed(u),14.) for u in [-d for d in reversed(stations)]+stations],
           w.radius,tools=housings)
    frame_mark(m,44,2.)
    start=len(w.members)
    rise=ridge-bed(0.)
    _landing(m,'endhump',(s*mid,bed(0.),0.),Z,12.,13.,rise-15.,31.)
    w.socket((s*mid,ridge-15.,0.),X,25.,24.,8.,4.,'enddou',13.)
    half=min(20.,l.ridge-mid-13.)
    w.arm('endridge',(s*mid,ridge-7.,0.),X,-half,half,13.,7.,min(11.,half*.48))
    _mark_range(m,start,44,3.)

def purl_lift(l,j,v,side=False):
    if j>=3 or (not l.fo and j>=2):return 0.
    d=l.purls[j]
    w=d if side else end_rows(l)[j]
    if not j:return l.wing(l.S-d,v,w,side)
    if j==1:
        if not l.fo:return l.camber(l.A,l.D) if abs(v)>=w-.001 else 0.
        return l.camber(l.A,v) if side else l.camber(v,l.D)
    return l.wing(l.S-d,v,w,side)

def return_purlins(m,l):
    """Cut the four round members on common mitres instead of leaving
    intersecting cylinders. Carry each bearing level over its full seat."""
    for j,(d,w) in enumerate(zip(l.purls,end_rows(l))):
        if not j and not l.fo:continue
        r=7. if j==0 else 8.
        returns=d>0. and (l.fo or j<2)
        for side in ([False,True] if returns else [False]):
            t=Z if side else X
            span,off=(d,w) if side else (w,d)
            key='sidepurlin' if side else 'purlin' if j else 'eavepurlin'
            # A straight bearing plate under the raised sill, no chord
            # through a corner post. Keep the corner itself at one height.
            grid=l.z if side else l.x
            pads=[(0.,0.)]
            if j<2 or j==2 and l.fo:
                pad=(43. if not j else 14.)
                pads=[]
                for u in grid:
                    if abs(u)>span+.00001:continue
                    v=purl_lift(l,j,u,side)
                    for a in (u-pad,u+pad):
                        if abs(a)<span-r-.01:pads.append((a,v))
                end=purl_lift(l,j,span,side)
                pads=[(-span,end)]+pads+[(span,end)]
            def raised(x):
                if x<=pads[0][0]:return pads[0][1]
                for (a,h),(b,k) in zip(pads,pads[1:]):
                    if x<=b:return h+(k-h)*(x-a)/(b-a)
                return pads[-1][1]
            stops=[x for x,_ in pads[1:-1]]
            if returns:
                stops=[-span+r]+stops+[span-r]
                def lift(x):return raised(x) if abs(x)<span-r else pads[-1][1]
            else:lift=raised
            for s in ((-1.,1.) if off else (1.,)):
                n=mul(X if side else Z,s)
                origin=pt((0.,0.,0.),Y,l.top(d)-r,n,off)
                poly=[(k*(span+(z if returns else 0.)),z) for k,z in
                      ((1.,-r),(1.,r),(-1.,r),(-1.,-r))]
                _round_span(m,l,origin,t,n,key,poly,r,stops,lift)
