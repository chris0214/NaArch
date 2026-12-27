"""Timber details in local fen. Same functions for the hall, single set and joint studies.
No dependency on hou. +Y up, v along the timber, cross(Y,v) across its width.
"""
from math import cos,sin,pi,sqrt,hypot
if 'roof' not in globals():
    import roof
if 'carve_last' not in globals():
    from tang_joinery import (carve_last,spigot,post_top,bore,three_way,corner_basis,course,
                              tilted_joint,pin_cut,peg_data,pin,through_pair,under,above,band)
X,Y,Z=roof.X,roof.Y,roof.Z
pt,ma,sub,dot=roof.pt,roof.ma,roof.sub,roof.dot

def _split(poly,axis,c):
    """Bisect a convex cell. Preserve split points on the perimeter for a welded skirt."""
    left,right=[],[]
    prev=poly[-1]
    def side(q):return q[0]*axis[0]+q[1]*axis[1]-c
    a=side(prev)
    for q in poly:
        b=side(q)
        if a*b<0 and min(abs(a),abs(b))>1.e-8:
            t=a/(a-b)
            r=tuple(x+(y-x)*t for x,y in zip(prev,q))
            left.append(r)
            right.append(r)
        if b<1.e-8:left.append(q)
        if b>-1.e-8:right.append(q)
        a,prev=b,q
    return [cell for cell in (left,right) if len(cell)>2]

def _inset(poly,r):
    def normal(a,b):
        u,v=b[0]-a[0],b[1]-a[1]
        h=hypot(u,v)
        return -v/h,u/h
    out=[]
    for i,p in enumerate(poly):
        a,b=normal(poly[i-1],p),normal(p,poly[(i+1)%len(poly)])
        f=r/(1.+a[0]*b[0]+a[1]*b[1])
        out.append((p[0]+f*(a[0]+b[0]),p[1]+f*(a[1]+b[1])))
    return out

def _contour(w,h,r,n):
    if not r:return roof.box(w,h)
    r=min(.75*w,.75*h,r)
    if n==1:return roof.box(w,h,r)
    # Start at the left tangent of the bottom edge. Arcs on long exposed arrises.
    corners=[(w-r,r-h,-1),(w-r,h-r,0),(r-w,h-r,1),(r-w,r-h,2)]
    return [(x+r*cos((a+i/n)*pi/2),y+r*sin((a+i/n)*pi/2))
            for x,y,a in corners for i in range(n+1)]

def wood_uv(uv,m,face,box_uv):
    """Follow the grain around a splayed timber instead of swapping axes at 45 degrees."""
    axes=getattr(m,'grain',{}).get(face[0])
    if axes is None:return box_uv(uv,m.points,face,.565)
    v,b=axes
    p=m.points[face[0]]
    n=roof.cross(sub(m.points[face[1]],p),sub(m.points[face[-1]],p))
    x,y,z=dot(n,v),n[1],dot(n,b)
    if abs(x)>max(abs(y),abs(z))*1.45:
        u,t,s=b,Y,x
    elif abs(z)>abs(y):
        u,t,s=v,Y,-z
    else:
        u,t,s=v,b,y
    for i in face:
        q=m.points[i]
        uv.extend((dot(q,u)*(.565 if s>0 else -.565),dot(q,t)*.565,0.))

class Timber:
    def __init__(self,m,l):
        m.timber=self
        self.m=m
        m.grain={}
        self.l=l
        o=l.o
        self.quality=int(o['quality'])
        self.radius=o['ease']
        self.gap=o['fit']
        self.relief=o['scallop']
        self.nc=(not l.fo if not o['armroll'] else o['armroll']==1)
        self.bevels=1+self.quality
        self.members=[]
        self.pins=self.sockets=self.cuts=0
        self.wedges=self.silvers=self.mantises=self.feet=0
        self.slots={'straight':0,'cross':0,'diagonal':0,'tab':0}
        self.laps=0
        self.beams=0
        self.heads=self.scarfs=self.stands=0
        self.arms=0
    def record(self,i,key,v,**info):
        end=len(self.m.points)
        self.members.append((key,i,end,info))
        if self.l.o['unwrap']:
            basis=v,roof.cross(Y,v)
            self.m.grain.update(dict.fromkeys(range(i,end),basis))

    def socket(self,p,v,w,d,h,ear,key='sandou',along=10.,across=0.,diag=0,tab=False,post=False,dowel=False,tools=()):
        """One continuous solid. Socket width follows the stock seated above it. Widths are clear member
        widths. 'along' runs parallel to v, 'across' along the local depth axis."""
        m=self.m
        n=roof.cross(Y,v)
        start=len(m.points)
        first=len(m.groups[key])
        ears=len(m.groups['douear'])
        gap=self.gap
        a,b=w*.5,d*.5
        rx=(across+gap)*.5 if across else 0
        rz=(along+gap)*.5 if along else 0
        if not (rx<a and rz<b):raise ValueError(('slot too wide',key,w,d,along,across))
        kind='diagonal' if diag else 'cross' if rx and rz else 'straight'
        if ear:self.slots[kind]+=1
        else:kind='plate'
        r=min(self.radius,ear*.12,(a-rx)*.24,(b-rz)*.24)
        # Oblique slot removes the diagonal through two ears at a corner post.
        plan=roof.box(a,b,r)
        cells=[plan]
        slabs=[]
        if rx:slabs.append(((1,0),rx))
        if rz:slabs.append(((0,1),rz))
        if diag:slabs.append(((1/sqrt(2),-diag/sqrt(2)),(11.+gap)*.5))
        for axis,bound in slabs:
            for c in (-bound,bound):
                cells=[piece for poly in cells for piece in _split(poly,axis,c)]
        verts={}
        def row(poly,y):
            ids=[]
            for x,z in poly:
                ident=(round(x,7),round(y,7),round(z,7))
                if ident not in verts:
                    verts[ident]=len(m.points)
                    m.points.append(pt(ma(p,Y,y),v,x,n,z))
                ids.append(verts[ident])
            return ids
        def join(u,t,label):
            for i in range(len(u)):
                m.groups[label].append((u[i-1],u[i],t[i],t[i-1]))
        def lug(poly,base):
            # Splay at the mouth only. The working wall below the lip is plumb.
            small=min(hypot(x[0]-y[0],x[1]-y[1]) for x,y in zip(poly,poly[1:]+poly[:1]))
            rad=min(r,small*.15)
            top=base
            if rad and self.quality:
                # Break each vertical edge. Quad walls meet the original sill via
                # a fan just above the seating plane, keeping every edge welded.
                rim=[]
                for j,c in enumerate(poly):
                    for p2 in (poly[j-1],poly[(j+1)%len(poly)]):
                        u,vv=p2[0]-c[0],p2[1]-c[1]
                        f=.62*rad/hypot(u,vv)
                        rim.append((c[0]+u*f,c[1]+vv*f))
                top=row(rim,h+.28*rad)
                for j,i in enumerate(base):
                    m.groups['douear'].append((base[j-1],i,top[2*j],top[2*j-1]))
                    m.groups['douear'].append((i,top[2*j+1],top[2*j]))
                poly=rim
            stages=[(0.,0.)] if not rad else [(0.,1.),(.293,.293),(1.,0.)] if self.quality else [(0.,1.),(1.,0.)]
            for shift,down in stages:
                ring=row(_inset(poly,shift*rad) if shift else poly,h+ear-rad*down)
                join(top,ring,'douear')
                top=ring
            m.groups['douear'].append(tuple(top))
        # Edge cancellation yields a single boundary loop including every cut point.
        border=set()
        for poly in cells:
            base=row(poly,h)
            for i,x in enumerate(base):
                pair=base[i-1],x
                if pair[::-1] in border:border.remove(pair[::-1])
                else:border.add(pair)
            x,z=(sum(a)/len(a) for a in zip(*poly))
            # A diagonal cut can leave two or four tiny triangles. Pare back
            # stock thinner than a quarter of the ear height, as a design limit.
            area=.5*abs(sum(u[0]*v[1]-v[0]*u[1] for u,v in zip(poly,poly[1:]+poly[:1])))
            if ear and (not diag or area>ear*ear*.105) and all(abs(x*k+z*j)>bnd for (k,j),bnd in slabs):
                lug(poly,base)
            elif tab and abs(x)+abs(z)<1.e-6:
                # NC upper interlocking block. Full-height key, taken out of the
                # underside of the receiving arm at the very same station.
                small=[(a0*3.4/rx,b0*2.15/rz) for a0,b0 in poly]
                inner=row(small,h)
                join(base,inner,key)
                lug(small,inner)
                self.slots['tab']+=1
            else:m.groups[key].append(tuple(base))
        edges=dict(border)
        root=min(edges)
        ring=[root]
        while edges[ring[-1]]!=root:ring.append(edges[ring[-1]])
        assert len(ring)==len(border)
        lookup={i:(x,z) for (x,_,z),i in verts.items() if i in edges}
        # Waist and splayed foot, preserving y=h and y=0 exactly.
        knee=h-(4. if key=='ludou' else h*.35)
        tiers=[(0.,.64),(.10*knee,.66),(.78*knee,.946),(knee,1.)]
        last=None
        for level,s in tiers:
            face=row([(lookup[j][0]*s,lookup[j][1]*s) for j in ring],level)
            if last is None and (post and self.l.o['spigot'] or dowel):
                bore(m,self.l,p,v,n,face,key,peg_data() if dowel else None)
                self.sockets+=1
            elif last is None:
                center=row([(0.,0.)],level)[0]
                for k,u in enumerate(face):m.groups[key].append((center,u,face[k-1]))
            else:join(last,face,key)
            last=face
        join(last,ring,key)
        if tools:
            # Temporarily join the ear faces so the cutter always sees a
            # complete shell. Restore the face groups on the new sill.
            if ear:
                m.groups[key].extend(m.groups['douear'][ears:])
                del m.groups['douear'][ears:]
            carve_last(m,key,start,first,tools)
            if ear:
                faces=m.groups[key][first:]
                del m.groups[key][first:]
                for face in faces:
                    lug=max(m.points[i][1] for i in face)>p[1]+h+1.e-6
                    m.groups['douear' if lug else key].append(face)
            self.cuts+=len(tools)
        self.record(start,key,v,kind=kind,along=along,across=across,diag=diag,
                    bottom=p,seat=h,ear=ear,tab=tab,post=post,dowel=dowel,cuts=len(tools))

    def skin(self,key,p,v,stations,r,cap=True,tools=(),raise_key=None):
        # A station is (run, bottom, top, width). The end chamfer stays inside
        # the stock and does not shift the original end plane.
        m=self.m
        side=roof.cross(Y,v)
        start=len(m.points)
        rings=[]
        r=min(r,min(min(hi-lo,w)*.28 for _,lo,hi,w in stations))
        def ring(s,cut=0.):
            x,lo,hi,w=s
            q=pt(p,v,x,Y,(hi+lo)*.5)
            rings.append([pt(q,side,u,Y,z) for u,z in
                          _contour(w*.5-cut,(hi-lo)*.5-cut,max(r*.33,r-.6*cut),self.bevels)])
        rows=list(stations)
        for ix in (0,-1):
            s,t=rows[ix],rows[1 if ix==0 else -2]
            if r and cap:
                a=min(.32,r*.82/abs(t[0]-s[0]))
                rows[ix]=tuple(k+(j-k)*a for k,j in zip(s,t))
        if r and cap:ring(stations[0],r*.82)
        for item in rows:ring(item)
        if r and cap:ring(stations[-1],r*.82)
        first=len(m.groups[key])
        m.skin(key,rings)
        if tools:
            carve_last(m,key,start,first,tools,raise_key)
            self.cuts+=len(tools)
        self.record(start,key,v,profile=stations,origin=p,axis=v,cuts=len(tools))
        if key=='doushuan':self.pins+=1

    def roll_shape(self,width,height,timber_tip,scalloped):
        # Inner sag is measured NORMAL to the chord. Take x,y samples of the
        # physical cut, not a normal map. Retain the midpoint in every NC facet.
        if scalloped:
            profile=[(0,1),(.109,.668),(.279,.384),(.495,.179),(.738,.055),(1,0)]
            n=(2,2,4)[self.quality]
            sag=3./16.5*self.relief
        else:
            # A short upright, a growing shoulder and a long tangent at the root.
            profile=[(0.,1.)]
            for j in range(1,(6,10,14)[self.quality]+1):
                s=j/(6,10,14)[self.quality]
                profile.append((1-cos(s*pi/2)+.042*s*(1-s),1-sin(s*pi/2)))
            n,sag=1,0.
        shape=[(0.,height*(1.-timber_tip))]
        for u,v in zip(profile,profile[1:]):
            x,y=u[0]*width,u[1]*height*(1.-timber_tip)
            dx,dy=(v[0]-u[0])*width,(v[1]-u[1])*height*(1.-timber_tip)
            length=hypot(dx,dy)
            for i in range(1,n+1):
                s=i/n
                dc=min(sag,.105*length)*4*s*(1.-s)/length
                shape.append((x+dx*s-dy*dc,y+dy*s+dx*dc))
        return shape

    def arm(self,key,p,v,a,b,w,h,cut,tip=.27,lap=None,pads=False,tab=False,tools=(),heel=False,squarehead=False,raised=False,raise_key=None):
        self.arms+=1
        # Full stock 21 high is relieved to single stock at its bearing seats.
        height=15. if pads or raised else h
        u=min(cut,(b-a)*.404)
        shape=self.roll_shape(u,height,tip,self.nc and key not in ('timu','cornertimu'))
        points=[(a+x,y) for x,y in shape]+[(b-x,y) for x,y in reversed(shape)]
        # Limits are expressed in the LOCAL axis. Split at the actual shoulder
        # rather than drawing a second patch over the first piece of wood.
        cuts=[]
        if lap:
            self.laps+=1
            ww,edge,z=lap
            q=(ww+self.gap)*.5
            cuts.append((-q,q,edge,z))
        if pads:
            cuts.extend([(a-1.,a+14.6,'top',height),(b-14.6,b+1.,'top',height)])
        if tab:
            cuts.append((-(6.8+self.gap)/2,(6.8+self.gap)/2,'base',4.5))
        ys=dict(points)
        for left,right,_,_ in cuts:
            for j,sign in ((left,-1.),(right,1.)):
                if not a<j<b:continue
                # The bevel on the mouth runs outwards, preserving the net slot.
                for x in (j,j+sign*max(.031,min(.15,self.radius*.62))):
                    for (x0,z0),(x1,z1) in zip(points,points[1:]):
                        if x0<=x<=x1:
                            ys[x]=z0+(z1-z0)*(x-x0)/(x1-x0)
                            break
        rows=[]
        for x,y in sorted(ys.items()):
            top=h
            for left,right,kind,z in cuts:
                if left<=x<=right:
                    if kind=='top':top=min(top,z)
                    else:y=max(y,z)
            if ((heel and x<a+u) or (squarehead and x>b-u)) and not (lap and -q<=x<=q):y=0.
            if raised:y+=6.*max(0.,min(1.,(19.-min(x-a,b-x))/4.4))
            rows.append((x,y,top,w))
        self.skin(key,p,v,rows,self.radius,tools=tools,raise_key=raise_key)
    def girder(self,key,p,v,span,h,w,base,tools=()):
        """Carry a flat landing under each head. Taper the cheeks back into
        the wider shoulders and relieve the soffit independently of the back."""
        self.beams+=1
        half=.5*span
        depth=self.l.o['shoulder']
        lead=min(.428*span,h*(3.35 if self.l.fo else 2.48))
        flat=min(lead*.235,w*.81)
        if self.l.fo and key in ('pingliang','taiping'):flat=22.5  # seat spans the full cap below
        # Fraction from end, lift at soffit, drop at the back, retained breadth.
        # Wide full section at midspan, straight bearing face under the head.
        rib=[(0.,0.,.36,.63),(.095,0.,.36,.63),(.13,0.,.343,.69),
             (.165,0.,.291,.81),(.21,0.,.265,.91),(.255,.008,.254,.98),
             (.335,.031,.154,1.),(.435,.06,.078,1.),
             (.55,.084,.027,1.),(.715,.107,.005,1.),(1.,.116,0.,1.)]
        if key in ('pingliang','taiping','sichuan'):depth*=.76
        def one(t,lift,cut,ret):
            x=flat*t/.21 if t<=.21 else flat+(lead-flat)*(t-.21)/.79
            y=base+h*depth*(lift-.116)
            if key=='mingfu' and t>=.715:y=base
            if key in ('pingliang','taiping'):cut*=max(0.,min(1.,(x-17.)/8.))
            return x,y,base+h*(1.-depth*cut),w*(1.-(1.-ret)*min(1.,depth))
        ends=[one(*r) for r in rib]
        rows=[(x-half,a,b,c) for x,a,b,c in ends]+[(half-x,a,b,c) for x,a,b,c in reversed(ends)]
        self.skin(key,p,v,rows,self.radius*1.65,tools=tools)
    def rail(self,key,p,q,w,h,tools=(),flat=(0.,0.)):
        # Ties that rise slightly towards the corners keep a vertical cheek.
        d=sub(q,p)
        length=hypot(d[0],d[2])
        if length<.1:return self.m.beam(key,p,q,w,h,self.radius)
        v=(d[0]/length,0.,d[2]/length)
        rows=[(0.,-h*.5,h*.5,w),(length,d[1]-h*.5,d[1]+h*.5,w)]
        if flat[0]:rows.insert(1,(flat[0],-h*.5,h*.5,w))
        if flat[1]:rows.insert(-1,(length-flat[1],d[1]-h*.5,d[1]+h*.5,w))
        self.skin(key,p,v,rows,self.radius,tools=tools)

    def totals(self):
        return dict(tang_beam_heads=self.heads,tang_purlin_splices=self.scarfs,tang_grass_stands=self.stands,
                    tang_silver=self.silvers,tang_mantis=self.mantises,tang_feet=self.feet,
                    tang_hidden_wedges=self.wedges,tang_cutters=self.cuts,tang_blind_holes=self.sockets,tang_pegs=self.pins,tang_arms=self.arms,tang_lap_cuts=self.laps,tang_moon_beams=self.beams,
                    **{'tang_socket_'+k:v for k,v in self.slots.items()})
