"""Modular double-lever eaves, Tang hall type. Frame in fen, roof in metres.
In the corner basis a diagonal run is always the offset on EACH face, not its
Euclidean length. This keeps the two rows of ang noses level around the return.
"""
from math import sin,cos,pi,sqrt,ceil,atan,degrees
if 'roof' not in globals():
    import roof
if 'carve_last' not in globals():
    from tang_joinery import (course,tilted_joint,three_way,through_pair,corner_basis,tail_fit,straight_bed,corner_tie,band,above,under)
if 'Timber' not in globals():
    from tang_wood import Timber
X,Y,Z=roof.X,roof.Y,roof.Z
add,ma,mul,sub,unit,lerp=roof.add,roof.ma,roof.mul,roof.sub,roof.unit,roof.lerp
pt,box,seq,clamp=roof.pt,roof.box,roof.seq,roof.clamp

class TangEaves:
    def __init__(self,l):
        self.l=l
        self.grade=21./47*l.o['anggrade']
        self.angles=[]
        self.wings=[]
        self.counts=dict(pillar=0,corner=0,field=0)
        self.rafters=self.sons=0
        self.cups=[]
        self.threads=0
        self.ray_pitch=[]

    def info(self):
        return dict(tang_ang_pitch_deg=degrees(atan(self.grade)),tang_rafters=self.rafters,
                    tang_wing_rafters=len(self.wings),tang_min_spacing_fen=min(self.ray_pitch,default=0.),tang_sons=self.sons,
                    tang_actual_ang=sum(1 for k,*_ in self.angles if k=='ang'),
                    tang_corner_ang=sum(1 for k,*_ in self.angles if k=='cornerang'),
                    tang_youang=len(self.cups),tang_junctions=self.threads,
                    **{'tang_built_'+k:v for k,v in self.counts.items()})

    def bowl(self,p,v=X,w=15,d=14,h=6,ear=4.4,role='sandou',slot=10.,second=0.,diag=0,tools=()):
        self.m.timber.socket(p,v,w,d,h,ear,role,slot,second,diag,post=role=='ludou',tools=tools)
    def arm(self,key,p,v,a,b,w=10,h=15,cut=19,tip=.27,lap=None,**opts):
        self.m.timber.arm(key,p,v,a,b,w,h,cut,tip,lap,**opts)

    def pitch_block(self,p,n,slope):
        # Sloping shoulder between the two levers. Its two contact planes
        # are parallel, including at the diagonal where the run is longer.
        _,a,b,_=self.m.timber.members[-1]
        for i in range(a,b):
            q=self.m.points[i]
            self.m.points[i]=ma(q,Y,-slope*roof.dot(sub(q,p),n))
    def through(self,p,v,key,length,y=0,h=15,w=10,blocks=True):
        q=ma(p,Y,y)
        lap=(10.,'top',7.5) if key=='nidao' else (10.,'base',6.) if key=='ling' else None
        cuts=[]
        if key in ('jump2','jump2upper'):
            n=mul(Z if v[0] else X,1. if (q[2] if v[0] else q[0])>0 else -1.)
            cuts=straight_bed(self.l,ma(p,n,-47.),n,int(key=='jump2upper'),self.grade)[0]
        if key=='rear':lap=(10.6,'top',7.5)
        if key in ('winggong','fieldling'):lap=(10.,'top',7.5)
        self.arm(key,q,v,-length/2,length/2,w,h,length*.285,lap=lap,tools=cuts)
        if blocks:
            for side in (1,-1):
                self.bowl(pt(q,v,side*(length/2-6.7),Y,h),v,slot={
                    'nidao':11.45,'ling':12.,'jump2upper':11.,'fieldling':11.,'rear':11.,
                    'jump2':10.}.get(key,10.))

    def section(self,key,p,v,coords,w=10,**opts):
        # Along-axis sections (run, soffit, upper face, relative width).
        self.m.timber.skin(key,p,v,[(x,a,b,w*d) for x,a,b,d in coords],self.m.timber.radius,**opts)

    def lever(self,p,n,level,ceiling,diag=False,turn=False):
        # Clip each back independently against its bearing. A short flat bears
        # on the underside of the timber, instead of a free point above it.
        factor=sqrt(2) if diag else 1.
        g=self.grade
        datum=(75.,90.,105.)[level]
        tip=(89.,114.,123.)[level]
        thick=10.4
        tail=(ceiling-datum)/g
        shoulder=tail-thick/g
        role=('youang' if level==2 else 'cornerang') if diag else 'ang'
        def lo(x):return datum-x*g
        arc=[]
        for x,cap,width in ((-tail+2.8,ceiling,.79),(-tail+7,ceiling,1.),
                            (-shoulder,ceiling,1.),(47,lo(47)+thick,1.),
                            (tip-14,lo(tip-14)+thick,1.),(tip-11,lo(tip-11)+thick,.99),
                            (tip-2,lo(tip-2)+2.4,.94),(tip,lo(tip)+.74,.91)):
            arc.append((x*factor,lo(x),cap,width))
        cutters=[]
        tenon=None
        if (diag or turn) and level<2:
            axes=corner_basis(p)
            tri=three_way(self.l,ma(p,Y,datum),axes,(10.,10.,10.7),thick,
                          mul(axes[2],self.grade/sqrt(2)))
            cutters.extend(tri[2 if diag else 0 if n[0] else 1])
        if not diag:
            cutters.append(straight_bed(self.l,p,n,level,g)[1])
            if not turn and not level:
                cutters.extend([band(p,n,11.45+self.l.o['fit'])+[above(ma(p,Y,80.65),mul(n,g))],
                                band(ma(p,n,-47.),n,11.+self.l.o['fit'])+[above(ma(p,Y,101.5))]])
        if level==1:
            # Floor of the block under the outer crossing remains flat.
            cutters.append(band(ma(p,n,94.*factor),n,24.*factor if diag else 16.)+
                           [above(ma(p,Y,100.4-94.*g))])
        if diag:
            cutters.extend(tilted_joint(self.l,p,level,g)[2])
            if self.l.o['tailkey']:
                tenon,bump,hole=tail_fit(self.l,p,n,level,g,ceiling)
                cutters.append(bump)
        self.section(role,p,n,arc,10.7 if diag else 10,tools=cutters,raise_key=tenon)
        self.m.timber.members[-1][3]['level']=level
        self.angles.append((role,level,p,n,arc,ceiling))
        return lo(tip)

    def tongue(self,p,n,base,axis=94.,bamboo=False):
        if bamboo:
            end=[(axis+5,base,base+13,1),(axis+10,base+1,base+13,1),
                 (axis+19,base+11.7,base+13,.97)]
            profile=[(-x,a,b,w) for x,a,b,w in reversed(end)]+end
        else:
            profile=[(axis-29,base+6,base+12,1),(axis-13,base,base+12,1),
                     (axis+7,base,base+12,1),(axis+11,base+.7,base+12,.93),
                     (axis+17,base+2,base+12,.85),(axis+21,base+5,base+12,.78),
                     (axis+25,base+11,base+12,.72)]
            # The tongue forms the lower half of the cross. Match the upper
            # member at 6 fen and carry its bearing out to both cut shoulders.
            g=.5*self.m.timber.gap
            profile=profile[:2]+[(axis-5.1-g,base,base+12,1),(axis-5.-g,base,base+6,1),
                                (axis+5.+g,base,base+6,1),(axis+5.1+g,base,base+12,1)]+profile[2:]
        tools=[band(ma(p,n,d),n,w+self.l.o['fit'])+[under(ma(p,Y,base+7.5))]
               for d,w in [(-axis,10.),(0.,10.7),(axis,10.)]] if bamboo else []
        self.section('shuatou' if not bamboo else 'bamboo',p,n,profile,tools=tools)

    def wall(self,p,t,corner=False):
        # At the corner the perpendicular huagong IS the return of the
        # wall arm. Adding an identical second solid creates coincident faces.
        if corner:
            # The upper projection is occupied by the levers. Keep one short
            # pair below them, let into each other, ending clear of the slope.
            tools=through_pair(self.l,ma(p,Y,54),corner_basis(p)[:2],11.45,15.)
            self.arm('chong',ma(p,Y,54),t,-31,11,11.45,15.,9.,
                     tools=tools[0 if t[0] else 1],heel=True)
            return
        self.through(p,t,'nidao',62,12)
        tiers=((33,104),(54,62),(75,104))
        for y,width in tiers:
            cuts=[]
            if y==75:
                n=mul(Z if t[0] else X,1. if (p[2] if t[0] else p[0])>0 else -1.)
                band0=band(p,t,10.+self.l.o['fit'])
                cuts=[band0+[under(ma(p,Y,80.65),mul(n,self.grade))],
                      band(p,t,10.24+self.l.o['fit'])+[above(ma(p,Y,90.),mul(n,self.grade))]]
            self.arm('chong',ma(p,Y,y),t,-width/2,width/2,h=15.,w=11.45,
                     lap=None if y==75 else (10.6 if y==54 else 10.,'top',7.5),tools=cuts)

    def field(self,p,n,t):
        self.counts['field']+=1
        # No root block, no lower ang. The first arm starts in the first tie.
        self.arm('field1',ma(p,Y,33.),n,-33,33,lap=(10.7,'base',7.5))
        for a in (-26,26):self.bowl(pt(p,n,a,Y,48),t,second=10.)
        self.arm('field2',ma(p,Y,54),n,-54,54,lap=(10.7,'base',7.5),
                 tools=[band(ma(p,n,26.),n,10.+self.l.o['fit'])+[under(ma(p,Y,61.5))]])
        self.through(pt(p,n,26,Y,54),t,'winggong',51,h=13,blocks=False)
        for a in (-47,47):
            self.bowl(pt(p,n,a,Y,69),t,second=10.)
            span=(self.l.A if t[0] else self.l.D)-abs(roof.dot(p,t))
            self.through(pt(p,n,a,Y,75),t,'fieldling',min(58.,2.*(span-65.)))
        self.tongue(p,n,75,47,True)

    def normal(self,p,n,t,turn=False):
        # At a corner t points OUT toward the adjacent return.
        if not turn:self.counts['pillar']+=1
        self.wall(p,t,turn)
        for k,dist in enumerate((26,47)):
            y=12+21*k
            lap=((10. if not k else 11.45),'base',7.5) if not turn else None
            self.arm('cornercross' if turn else 'huagong',ma(p,Y,y),n,-dist-7,dist+7,lap=lap,
                     tools=course(self.l,p,k)[0 if n[0] else 1] if turn else (),heel=k==1)
            for s in ((1,) if turn and k else (1,-1)):
                q=pt(p,n,dist*s,Y,y+15)
                if k:self.bowl(q,t,second=10.6,tools=[straight_bed(self.l,p,n,0,self.grade)[2]] if s>0 else ())
                else:self.bowl(q,n)
        q=ma(p,n,47)
        if not turn:
            self.through(q,t,'jump2',62,54)
            self.through(q,t,'jump2upper',104,75)
            self.through(ma(p,n,-47),t,'rear',62,54)
            start=ma(p,Y,54.)
            self.m.timber.skin('huatou',start,n,[(-54.,0.,15.,10.6),(6.,0.,15.,10.6),
                               (11.,0.,15.,10.6),(32.,0.,21.-32.*self.grade,10.6)],self.m.timber.radius,
                               tools=[band(ma(p,n,v),n,d+self.l.o['fit'])+[under(ma(p,Y,61.5))]
                                      for v,d in [(0.,11.45),(-47.,10.)]])
        else:
            # Paired return arms cross at (47,47), run past the joint and
            # turn into the end supports under the opposite eave.
            for y,run,back,role in ((54,73,31,'yuanyang'),(75,94,52,'returnarm')):
                # Return arm uses the full central stock above the first tier.
                # Lift the two bearing ends 6 fen to land on their small blocks.
                tools=tilted_joint(self.l,p,int(y==75),self.grade)[0 if t[0] else 1]
                tools+=straight_bed(self.l,p,n,int(y==75),self.grade)[0]
                if y==75:
                    for d in (-24.,73.):
                        tools.append(band(ma(q,t,d),t,16.+self.l.o['fit'])+[under(ma(q,Y,75.))])
                self.arm(role,ma(q,Y,69 if y==75 else y),t,-back,run+7,
                         h=21. if y==75 else 15.,tools=tools,raised=y==75)
                for dx in (-back+7,run):
                    self.bowl(pt(q,t,dx,Y,y+15),t if y==54 or dx<0 else n,
                              slot=10. if y==54 else 11.)
        l=self.l
        bearing=l.top(l.D)-l.base-36.5
        # Both ordinary tails meet the concealed transverse beam. The returns
        # instead abut the perpendicular upper wall tie and pressure tie.
        for j,H in enumerate((96.,bearing) if turn else (bearing,bearing)):
            self.lever(p,n,j,H,turn=turn)
        slope=self.grade
        q=pt(p,n,68,Y,75-68*slope+10.4)
        self.bowl(q,n,w=14,d=13,h=15-10.4,ear=3.25,role='qiang')
        self.pitch_block(q,n,slope)
        q=pt(p,n,94,Y,90-94*slope+10.4)
        self.bowl(q,t,w=17,d=16,h=p[1]+67.5-q[1],role='jiaohu',second=10.)
        self.through(ma(p,n,94),t,'ling',58,67.5)
        self.tongue(p,n,67.5)
        self.arm('timu',pt(p,n,94,Y,88.5),t,-43,39. if turn else 43.,12,7.5,16)
        if not turn:
            # Short return crossarm and bearing under the hidden tail.
            self.arm('rearwing',pt(p,n,-47,Y,75),t,-32,32)
            self.bowl(pt(p,n,-47,Y,90),t,slot=11.,second=10.,
                      tools=[band(p,t,10.+self.l.o['fit']+.25)+[above(ma(p,Y,75.),mul(n,self.grade))]])

    def corner(self,x,z):
        self.counts['corner']+=1
        sx,sz=1 if x>0 else -1,1 if z>0 else -1
        nx,nz=mul(X,sx),mul(Z,sz)
        n=unit(add(nx,nz))
        t=roof.cross(Y,n)
        p=self.l.center(x,z)
        q=lambda a,h:pt(p,n,a*sqrt(2),Y,h)
        self.bowl(p,X,32,32,12,8,'ludou',10.,10.,-sx*sz)
        self.normal(p,nx,nz,True)
        self.normal(p,nz,nx,True)
        self.arm('diagonal',ma(p,Y,12),n,-44,44,w=11,tools=course(self.l,p,0)[2])
        for a in (26,-26):self.bowl(q(a,27),n,w=17,d=17,slot=11.)
        self.arm('diagonal',ma(p,Y,33),n,-76,74,w=11,tools=course(self.l,p,1)[2],heel=True)
        self.bowl(q(47,48),X,23,23,6,0.,'pingpan',0.,tools=[tilted_joint(self.l,p,0,self.grade)[3]])
        # A built-in mitred transition preserves 45 degrees over the exposed
        # portion. The tail resets to the inner corner if the end bays differ.
        l=self.l
        inner=(sx*l.x[-2],l.base,sz*l.z[-2])
        # The ends stay square to the 45-degree arms. Let only the middle
        # of the milk beam turn as the end bay and depth become unequal.
        u=pt(inner,n,32.,Y,39.5)
        v=q(-76/sqrt(2),40.5)
        start=len(self.m.points)
        stations=[(u,5.5,7.5),(ma(u,n,9.),5.5,7.5),
                  (ma(lerp(u,v,.23),Y,1.3),7.5,9.5),
                  (ma(lerp(u,v,.50),Y,2.6),8.,10.5),
                  (ma(lerp(u,v,.77),Y,1.3),7.5,9.5),(ma(v,n,-9.),5.5,7.5),(v,5.5,7.5)]
        self.m.skin('diagonalmilk',[[pt(c,t,b,Y,h) for b,h in box(rx,rh,self.m.timber.radius)]
                                     for c,rx,rh in stations])
        self.m.timber.record(start,'diagonalmilk',n,origin=u,axis=n)
        H=min(120.,l.top(l.D)-l.base-22.)
        housings=[tail_fit(l,p,n,j,self.grade,H)[2] for j in range(3)] if l.o['tailkey'] else []
        self.m.timber.skin('caofuhip',p,n,[(-111*sqrt(2),H,H+16,16),(-37.,H,H+16,16),(-22.,H,l.top(l.D)-l.base-16.,16),(0.,H,l.top(l.D)-l.base-16.,16)],
                           self.m.timber.radius,tools=housings)
        # Trim the change in direction on the end plane of the oblique
        # member. Keep the last sixteen fen level on the shared corner pad.
        origin=q(-111,H)
        end=pt(inner,n,24.,Y,124.)
        delta=sub(end,origin)
        axis=unit((delta[0],0.,delta[2]))
        span=roof.dot(axis,delta)
        self.m.timber.skin('caofurear',origin,axis,[(-10.,0.,16.,16.),(10.,0.,16.,16.),
                    (span-16.,delta[1],delta[1]+16.,16.),(span,delta[1],delta[1]+16.,16.)],
                    self.m.timber.radius,tools=[[(mul(n,-1.),-roof.dot(n,origin))]])
        for i in range(3):self.lever(p,n,i,H,True)
        self.bowl(q(68,85.4-self.grade*68),n,17,17,4.6,3.4,'qiang',10.7)
        self.pitch_block(q(68,85.4-self.grade*68),n,self.grade/sqrt(2.))
        self.bowl(q(94,100.4-self.grade*94),X,24,24,67.5-(100.4-self.grade*94),0.,'pingpan',0.,tools=[tilted_joint(l,p,2,self.grade)[3]])
        for v in (nx,nz):
            self.arm('crossling',q(94,67.5),v,-34,25,cut=11.,tools=tilted_joint(l,p,2,self.grade)[0 if v[0] else 1])
            self.bowl(ma(q(94,82.5),v,-26),v,slot=12.)
            self.arm('cornertimu',q(94,88.5),v,-39,20,w=12,h=7.5,cut=11,tools=through_pair(l,q(94,88.5),(nx,nz),12.,7.5)[0 if v[0] else 1])
        # Carved landing and support under the exposed end of the great hip.
        r=109.
        seat=115.4-104.5*self.grade+3.2
        top=hip_soffit(l,r)
        self.m.timber.skin('quetai',p,n,[(x*sqrt(2.),115.4-x*self.grade,seat,14.)
                                         for x in (104.5,r,115.)],self.m.timber.radius)
        h=top-seat
        assert h>6.,h
        self.m.turn('baoping',q(r,seat),Y,[(a*h,b) for a,b in
                     ((0,6.1),(.09,6.1),(.14,4.3),(.27,4.),(.48,5.62),(.57,5.4),
                      (.73,4.2),(.83,4.6),(.88,6.3),(1.,6.3))],16)
        self.cups.append(q(r,top))
        self.threads+=1

    def rails(self,p,b,n,t,left,right):
        # Continuous members begin at the first post and end in the return
        # assembly. The two outside strips carry the eave purlin.
        bearing=self.l.top(self.l.D)-self.l.base-36.5
        for a,base,h,w,key in ((0,33,15,10.7,'fang'),(0,54,15,10.7,'fang'),
                               (0,75,15,10.7,'fang'),(0,96,bearing-96,11.8,'upperfang'),
                               (0,bearing,16.,12,'press'),(47,96,12,11,'luohan'),
                               (-47,96,min(11.,bearing-96.),11,'insidefang'),(94,96,7,11,'tiaoyan')):
            if self.view==14 and (a==94 or a==0 and base>33):continue
            start=pt(p,n,a,Y,base+h*.5)
            end=pt(b,n,a,Y,base+h*.5)
            if self.view in (3,14):
                # The specimen retains short bearing pieces, no unrelated rails.
                trim=23 if a==94 or self.view==14 else 9 if a==47 else 17
                start,end=ma(start,t,trim),ma(end,t,-trim)
            if left:start=ma(start,t,-max(0,a)-11)
            if right:end=ma(end,t,max(0,a)+11)
            if key=='fang':
                # Do not double the orthogonal arms inside the returns.
                stop={33:54.,54:31.,75:15./self.grade}[base]
                if left:start=pt(p,t,stop,Y,base+h*.5)
                if right:end=pt(b,t,-stop,Y,base+h*.5)
                # Only the web between the two carved ends belongs to the
                # long wall member. The bay arm fits a complementary seat.
                if self.view not in (3,12,14):
                    r={33:52.,54:31.,75:52.}[base]
                    if not left:start=pt(p,t,r,Y,base+h*.5)
                    if not right:end=pt(b,t,-r,Y,base+h*.5)
            cuts=[]
            flat=[0.,0.]
            if key=='fang' and (self.view==14 or self.l.o['field'] and self.view not in (3,12)):
                center=lerp(p,b,.5)
                cuts.append(band(center,t,10.+self.l.o['fit'])+[above(ma(center,Y,base+7.5))])
            if key in ('upperfang','insidefang'):
                for flag,c in ((left,p),(right,b)):
                    if flag or self.view==12:continue
                    level=under(ma(c,Y,100.4),mul(n,self.grade)) if key=='upperfang' else under(ma(c,Y,101.5))
                    cuts.append(band(c,t,10.+self.l.o['fit'])+[level])
            if key in ('press','upperfang','luohan','insidefang','tiaoyan'):
                for j,(flag,c,v) in enumerate(((left,p,mul(t,-1)),(right,b,t))):
                    if not flag:continue
                    stop=16. if key=='upperfang' else -max(0,a)-11.
                    endpt=pt(ma(c,n,a),v,-stop,Y,base+h*.5)
                    if j:end=endpt
                    else:start=endpt
                    cuts+=corner_tie(self.l,c,v,n,a,key,self.grade,bearing)
                    flat[j]=min(roof.dot(sub(end,start),t)*.8,max(0.,16.-stop))
            if self.view not in (3,12,14) and key in ('tiaoyan','luohan','insidefang','press','upperfang'):
                # Keep the seat horizontal over every block, then grade the
                # clear span. The eave log is cut at the same stations.
                pad=43. if key=='tiaoyan' else 53. if key in ('luohan','insidefang') else 10.
                u,r=(69. if turn and key in ('press','upperfang') else pad for turn in (left,right))
                flat=[max(0.,roof.dot(sub(p,start),t)+u),max(0.,roof.dot(sub(end,b),t)+r)]
                if key in ('luohan','insidefang') and self.l.o['field']:
                    mid=lerp(p,b,.5)
                    c=roof.dot(sub(mid,start),t)
                    run=roof.dot(sub(end,start),t)
                    rows=[(x,q[1]-start[1]-h*.5,q[1]-start[1]+h*.5,w)
                          for x,q in [(0.,p),(flat[0],p),(c-30.,mid),(c+30.,mid),(run-flat[1],b),(run,b)]]
                    self.m.timber.skin(key,start,t,rows,self.m.timber.radius,tools=cuts)
                    continue
            self.m.timber.rail(key,start,end,w,h,tools=cuts,flat=flat)

    def outer(self,m,view):
        self.m=m
        if not hasattr(m,'timber'):Timber(m,self.l)
        self.view=view
        l=self.l
        if view==12:
            self.corner(l.A,l.D)
            for n,t,d in ((Z,X,l.D),(X,Z,l.A)):
                a=l.A if n==Z else l.D
                b=l.center(l.A,l.D)
                self.rails(ma(b,t,-83),b,n,t,False,True)
            return
        if view in (3,14):
            x=l.x[l.n//2+1] if view==3 else 0.
            p=l.center(x,l.D) if view==3 else (0,l.base,l.D)
            if view==3:
                self.bowl(p,X,32,30,12,8,'ludou',10.,10.)
                self.normal(p,Z,X)
                self.bearing(p,Z)
            else:self.field(p,Z,X)
            self.rails(ma(p,X,-57),ma(p,X,57),Z,X,False,False)
            return
        for x,z in l.outer:
            if abs(x)==l.A and abs(z)==l.D:self.corner(x,z)
        for n,t,d,g in l.lines:
            def pos(x):
                xx,_,zz=pt((0,0,0),n,d,t,x)
                return l.center(xx,zz)
            for a in g[1:-1]:
                p=pos(a)
                self.bowl(p,t,32,30,12,8,'ludou',10.,10.)
                self.normal(p,n,t)
                # Round purlin on the pressure tie. The underside is a
                # common plane with the short bearing above the levers.
                hp=l.top(l.D)-l.base-20.5
                m.timber.arm('presscap',ma(p,Y,hp),t,-10.,10.,12.,4.5,6.,tip=.35)
            for a,b in zip(g,g[1:]):
                if l.o['field']:self.field(lerp(pos(a),pos(b),.5),n,t)
                self.rails(pos(a),pos(b),n,t,a==g[0],b==g[-1])

    def bearing(self,p,n):
        y=self.l.top(self.l.D)-self.l.base-36.5
        # Tenoned seat at the end of the grass beam. Included in the isolated
        # projection so the angled back is readable without the entire frame.
        self.m.beam('bearing',pt(p,n,-103,Y,y+8.5),pt(p,n,5,Y,y+8.5),16.2,17.,.57)

    def hips(self,f,only):
        # Called once for each long elevation. Each corner has one owner.
        l,m,u=self.l,f.m,self.l.u
        if only and f.i!=0:return
        for sign in ([1] if only else [-1,1]):
            def point(a,y):
                s=(l.E-a)*u
                return f.edge(s,sign,(y-l.bed)*u)
            def run(key,stations,width):
                t=unit(sub(point(0,0),point(16,0)))
                side=unit(roof.cross(Y,t))
                rings=[]
                for a,low,high,k in stations:
                    rings.append([pt(point(a,(high+low)*.5),side,x,Y,y)
                                  for x,y in box(width*k*u/2,(high-low)*u/2,.47*u)])
                m.skin(key,rings)
            # soffit under the large timber is exactly the datum of the bottle.
            toe=[(122,-11,1,.9),(120,-14,1,.94),(116,-17,2,1.),(109,-17,2,1.)]
            stations=sorted(set([94.,47.,0.]+[l.E-l.dx[j] for j in (3,4)]),reverse=True)
            end=stations[-1]
            if only:stations=[a for a in stations if a>=0]+[-min(l.D*.75,150.)]
            run('cornerbeam',toe+[(a,-17.,2.,1.) for a in stations],15)
            if not only:
                run('continuedhip',[(a,-17.,2.,1.) for a in (end,l.E-l.dx[5],-l.D)],15)
            # Short secondary beam rises towards the eave. No extra flying rafter.
            run('sonhip',[(l.E+6,-4,6,.86),(l.E+4,-6,6,.94),(l.E-5,-8,6,1.),
                          (124,-3,6,1.),(109,1,6,1.),(94,1,6,1.),(71,2,5,.91),(59,2,3,.81)],13)
            self.sons+=1

    def sticks(self,f,only=False):
        l,u,m=self.l,self.l.u,f.m
        if only and f.i not in (0,1):return
        W=f.W/u
        pitch=l.o['spacing']
        # Keep an odd number with a centre line. Both faces stop on opposite
        # cheeks of the same diagonal timber, including non-square plans.
        k=max(5,round((W-21.)/pitch))
        zone=min(W*.64,1.24*l.E)
        # Preserve at least one diameter between neighbouring centres even when
        # a shortened ridge makes the side plane steeper in plan.
        max_end=f.limit((W-zone+10.1)*u)/u
        fan=min(l.o['fan'],(1-7.55*k/(W-21))*zone/max_end)
        self.ray_pitch.append((W-21)/k*(1-fan*max_end/zone))
        for j in range(-k,k+1):
            x0=(W-21)*j/k
            sign=1 if x0>=0 else -1
            blend=clamp(1.-(W-abs(x0))/zone,0.,1.)
            if only and (sign!=1-2*f.i or blend==0):continue
            rate=fan*blend
            def offset(s):
                return x0-sign*rate*s
            # Cut end at the edge, not by squeezing the cross-section narrower.
            def gap(s):
                return f.width(s*u)/u-abs(offset(s))-10.1
            hi=f.end/u
            if gap(hi)<0:
                lo=0.
                for _ in range(26):
                    mid=(lo+hi)*.5
                    if gap(mid)>0:lo=mid
                    else:hi=mid
            end=hi
            # The isolated wing uses the same full-length rays as the hall.
            sample=[.8,1.7,5.,9.,14.]+l.dx[1:]+[l.dx[1]*t for t in (.33,.67)]
            steps=[]
            for s in sorted(sample):
                if .8<=s<end-.48 and (not steps or s-steps[-1]>.48):steps.append(s)
            steps.append(end)
            rings=[]
            count=(8,12,16)[l.o['quality']]
            cs=roof.circle(count)
            for s in steps:
                x=offset(s)
                c=f.point(s*u,x*u,(3.6-l.bed)*u)
                # Steep reductions to square heads follow the survey text.
                square=max(0.,1-(s-.8)/10.5) if l.o['square'] else 0.
                side=unit(ma(f.t,f.n,-sign*rate))
                # X cross Y is the outward normal, so reverse X for this inward sweep.
                row=[]
                for a,b in cs:
                    r=u*(3.6*(1-square)+square*(2.35 if s<=1 else 2.71)/max(abs(a),abs(b)))
                    row.append(pt(c,side,-a*r,Y,b*r))
                rings.append(row)
            key='wingstick' if blend else 'rafters'
            m.skin(key,rings)
            # Give the end grain its own face and UV material, no duplicate cap.
            m.groups['cut'].append(m.groups[key].pop(-((len(rings)-1)*count+2)))
            self.rafters+=1
            if blend:self.wings.append((f.i,sign,x0,offset(end),end,gap(end)))
        if not f.side:self.hips(f,only)

    def tiles(self,f):
        # Broad pan courses and half-cylinder ridges, with a second concave
        # strip at the eave lip. The clear end remains open, no circular disc.
        m,r,l=f.m,f.r,self.l
        u=l.u
        k=max(3,round((f.W-.12)/l.pitch))
        pitch=(f.W-.083)/k
        n=10 if r.fine else 6
        rad=min(.115,pitch*.222)
        inner=max(.037,rad-.027)
        pan=[((v-.5)*pitch*1.06,.024+(.088*(v*2-1)**2)) for v in seq(n)]
        # On an inward sweep the transverse axis is -f.t. Outer winding is CCW.
        pan=pan[::-1]+[(x,y-.032) for x,y in pan]
        cover=[(rad*cos(v*pi),.074+rad*sin(v*pi)) for v in seq(n)]
        cover+=[(inner*cos(v*pi),.074+inner*sin(v*pi)) for v in reversed(list(seq(n)))]
        rows=[0.]
        arc=0.
        last=f.point(0,0)
        ds=f.end/ceil(f.end/.05)
        for i in range(1,ceil(f.end/.05)+1):
            q=f.point(ds*i,0)
            v=sub(q,last)
            arc+=sqrt(roof.dot(v,v))
            if arc>=r.o['length']:
                rows.append(ds*i)
                arc-=r.o['length']
            last=q
        for is_pan,profile in ((True,pan),(False,cover)):
            for i in range(-k,k+1-int(is_pan)):
                x=pitch*(i+.5*is_pan)
                end=f.limit(abs(x)+(.35*pitch if is_pan else .5*rad))
                if end<.045:continue
                stops=[s for s in rows if s<end-.052]+[end]
                if len(stops)<2:stops=[0.,end]
                def ring(s,a=1.,y=0.):
                    return [f.point(s,x-j*a,b*a+y) for j,b in profile]
                r.cols+=1
                for j,(s,e) in enumerate(zip(stops,stops[1:])):
                    s=s-.016 if j else (-.135 if is_pan else -.111)
                    rings=[ring(s,1.038,.007)]
                    if r.fine:rings.extend((ring(s+.014,1.056,.009),ring(s+.037,1.02)))
                    rings.append(ring(e+.006,.958))
                    m.skin('pan' if is_pan else 'cover',rings)
                    r.tiles+=1
                    if not j and is_pan and l.o['rim']:
                        m.skin('doublelip',[ring(s-.014,1.005,-.021),ring(s+.008,1.022,-.021),
                                            ring(s+.05,.984,-.019)])
                        if r.fine:
                            path=[f.point(s-.017,x-a,b-.024) for a,b in profile[:n+1]]
                            m.tube('lipcord',path,.008,6)

    def boarding(self,f):
        u,m=self.l.u,f.m
        # Board runs under the eaves cast narrow joint shadows between rafters.
        length=self.l.dx[1]+3
        count=round(length/10.)
        for j in range(count):
            a,b=(j*length/count+.044)*u,((j+1)*length/count-.044)*u
            rings=[]
            for t in seq(max(24,ceil(f.W/.29))):
                rings.append([f.point(s,(2*t-1)*f.width(s),y*u) for s,y in
                              ((a,-3.65),(a,-4.),(b,-4.),(b,-3.65))])
            m.skin('boardseam',rings)

def hip_soffit(l,a):
    # Local height above the corner post, tied to the actual swept timber.
    s=l.E-a
    return l.top(l.S-s)+l.wing(s,l.A+a,l.A+a)-17.-l.center(l.A,l.D)[1]
