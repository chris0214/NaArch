"""NaScreen. Metres, Y up, +Z is the outer side. Only local analytic geometry."""
if 'Relief' not in globals():
    from carving import *
from random import Random
from collections import defaultdict
from math import hypot,radians

PATTERNS=('直棂','步步锦','万字纹','冰裂纹')
SCREEN_PARAMS=[
 ('开间与墙体',[
    ('mode','生成方式',0,('隔扇门','支摘窗与槛墙','独立墙体','连续开间','沿 NaRoof 柱网')),
    ('detail','建模精度',1,('轮廓','标准','精雕')),
    ('baywidth','单间净宽（米）',3.42,1.2,6.8,'{ mode == 4 }'),
    ('height','开间净高（米）',3.32,1.95,5.6,'{ mode == 4 }'),
    ('row','开间数量',1,('一间','三间','五间','七间'),'{ mode != 3 }'),
    ('faceset','围合范围',2,('正面','前后','四周'),'{ mode != 4 }'),
    ('rear','背面明间也设门',True,'{ mode != 4 } { faceset == 0 }'),
    ('flanks','左右侧面',0,('支摘窗','实墙','窗墙相间','留空'),'{ mode != 4 } { faceset != 2 }'),
    ('infill','斗拱间封板',True,'{ mode != 4 }'),
    ('sill','槛墙高度（米）',.792,.35,1.58,'{ mode == 0 } { mode == 2 }'),
    ('wallstyle','墙面做法',1,('青砖','粉墙青砖脚','素灰抹面')),
    ('brick','砖层高度（米）',.093,.062,.182,'{ wallstyle == 2 }'),
    ('depth','墙厚（米）',.223,.138,.42),
    ('pillars','独立柱框',True,'{ mode == 4 }')
 ]),
 ('隔扇与支摘',[
    ('doors','每间门扇',1,('两扇','四扇','六扇')),
    ('swing','中间两扇外开（度）',0.,0.,90.),
    ('skirt','裙板高度占比',.302,.228,.396),
    ('windows','每间窗列数',3,1,6),
    ('awning','上扇支起（度）',0.,0.,81.),
    ('remove','摘下下扇',False),
    ('upper','上扇高度占比',.596,.40,.70),
    ('fanlight','上部横披窗',True),
    ('fanratio','横披高度占比',.153,.108,.245,'{ fanlight == 0 }'),
    ('metal','门环与铜合页',True),
    ('ornament','绦环板与裙板',1,('素面线脚','缠枝莲','如意卷云'))
 ]),
 ('棂格与窗纸',[
    ('motif','门扇棂格',1,PATTERNS),
    ('windowmotif','窗扇棂格',3,PATTERNS),
    ('fanmotif','横披棂格',2,PATTERNS,'{ fanlight == 0 }'),
    ('density','棂格参考间距（米）',.157,.088,.31),
    ('bar','棂条宽度（毫米）',20.,11.,37.),
    ('seed','冰裂纹种子',73,0,9999),
    ('paper','背衬窗纸',1,('透空','绢白','暖杏')),
    ('gild','描金线脚',True)
 ]),
 ('材质与拆分',[
    ('palette','木作配色',0,('朱漆石青','深栗原木','黛青浅木','素模')),
    ('uvs','生成平铺 UV',True),
    ('texsize','纹理重复尺寸（米）',2.1,.58,8.),
    ('pick','输出构件',0,('完整门窗墙','固定框架与横披','隔扇门扇','支摘窗扇','墙体与石作','仅棂格','仅金属件','仅窗纸')),
    ('elevate','整体升降（米）',0.,-12.,16.)
 ])
]
def screen_defaults(): return {p[0]:p[2] for _,items in SCREEN_PARAMS for p in items}
def intervals(xs): return zip(xs,xs[1:])
def corners(w,h,c=0.):
    return edge_box(w,h,c) if c>0 else [(-w,-h),(w,-h),(w,h),(-w,h)]

def find_bays(centers,n,floor_y,head,diameter):
    """Only the outermost line of posts on each face is used, never the eaves."""
    if n not in (4,6,8) or len(centers)<n: raise ValueError('接入 NaRoof 03 的完整亭子或柱网，并显示檐柱。')
    bays=[]
    for face in range(n):
        t,v=axes(face,n)
        d=max(dot(c,v) for c in centers)
        line=sorted(dot(c,t) for c in centers if abs(dot(c,v)-d)<.002)
        if len(line)<2: raise ValueError('此面没有完整柱网，请使用未旋转的 NaRoof 局部几何。')
        for j,(a,b) in enumerate(intervals(line)):
            width=b-a-diameter*.922
            origin=pt((0.,floor_y,0.),v,d,t,(a+b)*.5)
            bays.append((face,j,len(line)-1,origin,t,v,width,head-floor_y))
    if len(bays)!=len(centers): raise ValueError('柱网含多余的内柱或重复输入，请直接连接 NaRoof。')
    return bays

def bisect_cell(poly,a,b,c):
    """Clip to ax+by<=c. Coordinates remain in the leaf plane, in metres."""
    result=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        d=a*p[0]+b*p[1]-c
        e=a*q[0]+b*q[1]-c
        if d<=0: result.append(p)
        if (d<=0)!=(e<=0):
            t=d/(d-e)
            result.append((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t))
    return result

def ice_cells(w,h,scale,seed):
    rng=Random(int(seed))
    nx=max(1,round(w/scale))
    ny=max(1,round(h/scale))
    points={(i,j):((i+rng.uniform(.137,.863))*w/nx,(j+rng.uniform(.115,.885))*h/ny)
            for j in range(ny) for i in range(nx)}
    for (i,j),(x,y) in points.items():
        loop=[(0.,0.),(w,0.),(w,h),(0.,h)]
        for k in range(max(i-3,0),min(i+4,nx)):
            for l in range(max(j-3,0),min(j+4,ny)):
                if i==k and j==l: continue
                u,v=points[k,l]
                loop=bisect_cell(loop,u-x,v-y,(u*u+v*v-x*x-y*y)*.5)
        yield loop

def lattice(w,h,design,spacing):
    """Unique network edges. Axis-aligned motifs merge overlapping collinear strokes first."""
    if design==0:
        n=max(2,round(w/(spacing*.625)))
        for i in range(1,n): yield (i*w/n,0.),(i*w/n,h)
        return
    lines=defaultdict(list)
    def stroke(a,b,c,d):
        vert=abs(a-c)<1.e-7
        u,v,L=(b,d,h) if vert else (a,c,w)
        cross,W=(a,w) if vert else (b,h)
        if cross<.001 or cross>W-.001: return
        lo,hi=max(0.,min(u,v)),min(L,max(u,v))
        if hi-lo>.0001: lines[(vert,round(cross,7))].append((lo,hi))
    if design==1:
        # Successive rectangular returns tied with alternating long and short muntins.
        nx=max(1,round(w/(spacing*3.48)))
        ny=max(1,round(h/(spacing*3.48)))
        dx,dy=w/nx,h/ny
        for i in range(nx):
            for j in range(ny):
                x,y=i*dx,j*dy
                def run(a,b,c,d): stroke(x+a*dx,y+b*dy,x+c*dx,y+d*dy)
                run(0,0,1,0)
                run(0,0,0,1)
                for a in (.188,.812):
                    run(.188,a,.812,a)
                    run(a,.188,a,.812)
                    lo,hi=((0.,.188) if a<.5 else (.812,1.))
                    for b in (.311,.689):
                        run(b,lo,b,hi)
                        run(lo,b,hi,b)
                if min(dx,dy)>spacing*2.39:
                    for a in (.311,.689):
                        run(a,.311,a,.689)
                        run(.311,a,.689,a)
                        p,q=(.188,.311) if a<.5 else (.689,.812)
                        run(.5,p,.5,q)
                        run(p,.5,q,.5)
    else:
        # Connected wan fret. Adjacent hooks share a T joint across each repeat.
        nx=max(1,round(w/(spacing*2.31)))
        ny=max(1,round(h/(spacing*2.31)))
        dx,dy=w/(3*nx),h/(3*ny)
        for i in range(-1,nx+1):
            for j in range(-1,ny+1):
                x,y=(3*i+1.5)*dx,(3*j+1.5)*dy
                for u,v in [(1,0),(0,1),(-1,0),(0,-1)]:
                    a,b=x+dx*u,y+dy*v
                    stroke(x,y,a,b)
                    stroke(a,b,a-2*v*dx,b+2*u*dy)
    for (vert,z),runs in lines.items():
        merged=[]
        for lo,hi in sorted(runs):
            if merged and lo<merged[-1][1]+1.e-6: merged[-1][1]=max(merged[-1][1],hi)
            else: merged.append([lo,hi])
        for a,b in merged: yield ((z,a),(z,b)) if vert else ((a,z),(b,z))

HARDWARE={'hinge','hinge_plate','pin','stud','lockplate','pull','socket','prop_foot'}
TONES={
 'lacquer':((.352,.044,.023),(.132,.050,.027),(.027,.118,.127)),
 'frame':((.196,.019,.013),(.069,.024,.014),(.014,.066,.068)),
 'panel':((.259,.023,.018),(.093,.031,.016),(.022,.081,.087)),
 'mullion':((.403,.061,.034),(.179,.076,.032),(.21,.115,.059)),
 'raised':((.454,.084,.037),(.207,.096,.044),(.059,.188,.173)),
 'accent':((.026,.157,.145),(.103,.043,.022),(.163,.074,.033)),
 'gold':((.785,.434,.118),(.524,.267,.084),(.675,.399,.155)),
 'metal':((.54,.266,.071),(.388,.205,.083),(.479,.281,.112))
}
NEUTRAL={'plaster':(.774,.714,.597),'brick':(.217,.236,.253),'brick_alt':(.175,.196,.219),
         'mortar':(.113,.122,.125),'foot':(.349,.369,.365),'cap':(.519,.513,.476),
         'white':(.915,.819,.609),'amber':(.944,.601,.219)}
def family(key):
    if key in HARDWARE: return 'metal'
    if key in NEUTRAL: return key
    if key in ('muntin','prop'): return 'mullion'
    if key in ('gilt','rosette','medallion','boss','posy'): return 'gold'
    if key in ('skirt','belt','heart','panel'): return 'panel'
    if key in ('jamb','head','sill','midrail','threshold','post'): return 'frame'
    if key in ('leaf','tendril','cloud','scroll','bead','cove','return'): return 'raised'
    if key in ('frieze','fillet','infill'): return 'accent'
    return 'lacquer'
def paint(key,palette,gild):
    k=family(key)
    if palette==3: return (.55,.55,.55)
    if k=='gold' and not gild: k='raised'
    return NEUTRAL[k] if k in NEUTRAL else TONES[k][palette]

class JoineryMesh(Mesh):
    def __init__(self,detail):
        super().__init__()
        self.q=detail
    def block(self,key,x0,x1,y0,y1,z,d,b=.004):
        """Box with dressed edges. z is the member centre, d its total depth."""
        w,h=(x1-x0)*.5,(y1-y0)*.5
        if min(w,h,d)<.0002: return
        x,y=x0+w,y0+h
        c=min(w*.31,h*.31,d*.16,b) if self.q else 0.
        profile=[(-d*.5,c),(-d*.5+c,0.),(d*.5-c,0.),(d*.5,c)] if c else [(-d*.5,0.),(d*.5,0.)]
        self.skin(key,[[(x+u,y+v,z+k) for u,v in corners(w-t,h-t,c-t*.73)] for k,t in profile])
    def rim(self,key,x,y,w,h,z,b,relief,cut=0.):
        # A mitred raised frame around an actual opening. Positive Z faces out.
        if min(w,h,b)<.002: return
        b=min(b,.413*w,.413*h)
        rows=[(0.,-.28),(0.,.29),(.164,.78),(.294,1.),(.819,.47),(1.,.24),(1.,-.28)]
        if self.q<2: rows=[rows[i] for i in (0,2,4,6)]
        self.skin(key,[[(x+u,y+v,z+relief*k) for u,v in corners(w-s*b,h-s*b,max(.001,cut-s*b*.48) if cut else 0.)]
                        for s,k in rows],False)
    def peg(self,key,x,y,z,r,d):
        self.turn(key,(x,y,z),Z,[(-.001,r),(.27*d,r),(.72*d,.845*r),(d,.34*r)],12 if self.q==2 else 8)
    def ice_grid(self,x,y,z,w,h,pitch,seed,width,depth):
        """Make a pierced grille. Each convex cell contributes half the shared bar.
        Allocate a patch to the nearest cell edge, including the bevel and the reveal.
        Clipping these patches handles short edges that vanish inside a wide intersection.
        """
        half=width*.5
        dz=depth*.5
        bevel=min(.003,width*.13) if self.q else 0.
        table={}
        edges=set()
        def vertex(a,b,c):
            p=(round(a,8),round(b,8),round(c,8))
            if p not in table:
                table[p]=len(self.points)
                self.points.append((x+p[0],y+p[1],z+p[2]))
            return table[p]
        def polygon(points):
            face=tuple(dict.fromkeys(points))
            if len(face)>2: self.groups['muntin'].append(face)
        for loop in ice_cells(w,h,pitch*1.32,seed):
            sides=[]
            for a,b in zip(loop,loop[1:]+loop[:1]):
                length=dist(a,b)
                if length<1.e-7: continue
                u,v=(b[0]-a[0])/length,(b[1]-a[1])/length
                sides.append((a,b,u,v,length))
            for a,b,u,v,L in sides:
                def point(s,d,k):
                    return vertex(a[0]+u*s-v*d,a[1]+v*s+u*d,k)
                # Local s runs parallel to this edge, d measures distance inwards.
                limits=[]
                for p,_,f,g,_ in sides:
                    if p==a: continue
                    limits.append((u*g-v*f,1.-u*f-v*g,(a[1]-p[1])*f-(a[0]-p[0])*g))
                start=vertex(*a,dz)
                end=vertex(*b,dz)
                outer=any(abs(a[i]-k)+abs(b[i]-k)<1.e-7 for i,k in ((0,0.),(0,w),(1,0.),(1,h)))
                if outer: polygon([vertex(*a,-dz),vertex(*b,-dz),end,start])
                else: edges.add((min(start,end),max(start,end)))
                bands=[(0.,half-bevel,dz,dz)]
                if bevel: bands.append((half-bevel,half,dz,dz-bevel))
                for lo,hi,front,back in bands:
                    poly=[(0.,lo),(L,lo),(L,hi),(0.,hi)]
                    for eq in limits:
                        poly=bisect_cell(poly,*eq)
                        if not poly: break
                    if len(poly)<3: continue
                    patch=[(s,d,front+(back-front)*(d-lo)/(hi-lo)) for s,d in poly]
                    polygon([point(s,d,k) for s,d,k in patch])
                    polygon([point(s,d,-k) for s,d,k in reversed(patch)])
                    if hi==half:
                        inner=[s for s,d in poly if abs(d-half)<1.e-9]
                        if len(inner)>1:
                            l,r=min(inner),max(inner)
                            polygon([point(l,half,back),point(r,half,back),point(r,half,-back),point(l,half,-back)])
        return len(edges)
    def ring(self,x,y,z,rad):
        profile=[(1.,-.24),(.995,.05),(.856,.21),(.823,.13),(.674,.14),(.593,.285),(.249,.363)]
        n=40 if self.q==2 else 24
        # Scalloped brass escutcheon, four studs and a suspended ring.
        self.skin('lockplate',[[(x+rad*a*r*(1+.085*cos(8*2*pi*i/n)),y+rad*b*r*(1+.085*cos(8*2*pi*i/n)),z+rad*h)
                                 for i,(a,b) in enumerate(circle(n))] for r,h in profile])
        for a,b in circle(4): self.peg('stud',x+rad*a*.72,y+rad*b*.72,z+rad*.16,rad*.066,rad*.072)
        self.turn('socket',(x,y,z),Z,[(rad*t,rad*r) for t,r in ((.27,.19),(.42,.24),(.65,.239),(.7,.166))],16)
        R=rad*.656
        cx=y-R*.97
        rings=[]
        for i in range(n):
            angle=2*pi*i/n
            rings.append([(x+(R+u*rad*.09)*cos(angle),cx+(R+u*rad*.09)*sin(angle),z+.531*rad-v*rad*.09)
                          for u,v in circle(10 if self.q==2 else 7)])
        start=len(self.points)
        self.skin('pull',rings,False)
        k=len(rings[0])
        last=start+(n-1)*k
        self.groups['pull'].extend((last+i,last+(i+1)%k,start+(i+1)%k,start+i) for i in range(k))

class Screens:
    def __init__(self,o,data=None):
        self.o=o
        self.q=o['detail']
        self.sections=[]
        self.units=[]
        self.origins=[]
        self.counts=defaultdict(int)
        self.postwidth=.226
        self.min_span=1.e4
        self.part=int(o['pick'])
        self.serial=0
        self.grid_serial=0
        self.linked=o['mode']==4
        self.posts=[]
        self.bands=[]
        self.ends=[]
        if self.linked:
            if data is None: raise ValueError('请把 NaRoof 03 的完整亭子或柱网接入第一输入。')
            bays,n,self.postwidth,self.bands=data
            corner=sin(pi/n)/cos(pi/n)
            for face,i,total,org,t,v,W,H in bays:
                front=face==0
                rear=face==n//2
                if o['faceset']==0 and not front: continue
                if o['faceset']==1 and not (front or rear): continue
                if front or rear:
                    kind=0 if (front or o['rear']) and i==(total-1)//2 else 1
                else:
                    kind=(1,2,1+i%2,3)[o['flanks']]
                    if kind==3: continue
                self.add_bay(kind,W,H,org,t,v,face)
                self.ends.append((corner if i==0 else 0.,corner if i==total-1 else 0.))
        else:
            count=(2*o['row']+1 if o['mode']==3 else 1)
            col=self.postwidth if o['pillars'] else 0.
            for i in range(count):
                x=(i-(count-1)*.5)*(o['baywidth']+col)
                kind=(0 if i==count//2 else 1) if o['mode']==3 else o['mode']
                self.add_bay(kind,o['baywidth'],o['height'],(x,0.,0.),X,Z,0)
                if col:
                    self.posts.append((i,x-o['baywidth']*.5-col*.5))
                    if i==count-1: self.posts.append((i,x+o['baywidth']*.5+col*.5))
    def add_bay(self,kind,W,H,org,t,v,face):
        if W<.60 or H<1.55: raise ValueError('柱间净宽不足 0.60 米或净高不足 1.55 米，请减少间数或增大开间。')
        if kind==0 and W<1.04: raise ValueError('明间净宽不足 1.04 米，无法放下两扇门。请调整柱距。')
        self.min_span=min(self.min_span,W)
        self.units.append((kind,W,H,ma(org,Y,self.o['elevate']),t,v,face))
    def commit(self,m,zone,motion=0,pivot=(0.,0.,0.),angle=0.):
        """Rigid motions are applied after modelling. Keep axes and IDs on every primitive."""
        kind,W,H,org,t,v,face=self.units[self.index]
        theta=radians(angle)
        c,s=cos(theta),sin(theta)
        px,py,pz=pivot
        def world(x,y,z): return ma(pt(org,t,x,Y,y),v,z)
        if motion==1:
            pts=[world(px+c*(x-px)-s*(z-pz),y,pz+s*(x-px)+c*(z-pz)) for x,y,z in m.points]
            axis=mul(Y,-1.)
        elif motion==2:
            pts=[world(x,py+c*(y-py)+s*(z-pz),pz-s*(y-py)+c*(z-pz)) for x,y,z in m.points]
            axis=mul(t,-1.)
        else:
            pts=[world(*p) for p in m.points]
            axis=(0.,0.,0.)
        leaf=0
        if zone in (2,3):
            self.serial+=1
            leaf=self.serial
        if self.part and self.part<=4 and zone!=self.part: return
        if self.part>=5:
            groups={k:fs for k,fs in m.groups.items() if
                    (self.part==5 and k=='muntin') or (self.part==6 and k in HARDWARE) or
                    (self.part==7 and k in ('white','amber'))}
            if not groups: return
            ids=sorted({i for fs in groups.values() for f in fs for i in f})
            remap={v:i for i,v in enumerate(ids)}
            m.groups={k:[tuple(remap[i] for i in f) for f in fs] for k,fs in groups.items()}
            m.points=[m.points[i] for i in ids]
            pts=[pts[i] for i in ids]
        if not pts: return
        self.sections.append((m,pts,self.index,face,zone,leaf,world(*pivot),axis,float(angle)))

    def grid(self,m,x0,x1,y0,y1,z,design):
        w,h=x1-x0,y1-y0
        if min(w,h)<.039: return
        self.grid_serial+=1
        width=min(.001*self.o['bar'],min(w,h)*.089,self.o['density']*.205)
        pitch=self.o['density']
        if not self.q: pitch*=1.28
        depth=min(.032,width*1.46)
        if self.o['paper']:
            m.block(('','white','amber')[self.o['paper']],x0-.002,x1+.002,y0-.002,y1+.002,z-depth*.5-.002,.003,0.)
        if design==3:
            self.counts['bars']+=m.ice_grid(x0,y0,z,w,h,pitch,self.o['seed']+self.grid_serial*107,width,depth)
            bars=[]
        else:
            bars=list(lattice(w,h,design,pitch))
        across=sorted((a[1],a[0],b[0]) for a,b in bars if a[1]==b[1]) if design in (1,2) else []
        def stick(x,y,u,v):
            d=hypot(u-x,v-y)
            if d<.001: return
            m.beam('muntin',(x0+x,y0+y,z),(x0+u,y0+v,z),width,depth,
                   min(.003,.13*width) if self.q else 0.,Z)
            self.counts['bars']+=1
        for (x,y),(u,v) in bars:
            if across and abs(u-x)<1.e-6:
                # Butt into a horizontal bar rather than stacking two faces in the same plane.
                base=y
                for yy,a,b in across:
                    if a-.00001<=x<=b+.00001 and y-.00001<=yy<=v+.00001:
                        if yy-base>width*.54: stick(x,base,x,yy-.499*width)
                        base=yy+.499*width
                if v>base+.001: stick(x,base,x,v)
            elif across:
                # Let a horizontal return cover the full width of the other member at an L joint.
                stick(max(0.,x-.5*width),y,min(w,u+.5*width),v)
            else: stick(x,y,u,v)
        if self.q:
            edge=min(.021,.063*min(w,h))
            m.rim('bead',(x0+x1)*.5,(y0+y1)*.5,w*.5+.005,h*.5+.005,z+.019,edge,.012)
            if self.o['gild']: m.rim('gilt',(x0+x1)*.5,(y0+y1)*.5,w*.5+.003,h*.5+.003,z+.028,.0035,.002)

    def wall(self,W,H,cap=True):
        m=JoineryMesh(self.q)
        w=W*.5
        depth=self.o['depth']
        style=self.o['wallstyle']
        skirt=min(H*.29,.186)
        m.block('foot',-w,w,0.,skirt*.68,0.,depth+.093,.009)
        m.block('cap',-w,w,skirt*.68,skirt,0.,depth+.052,.007)
        t=H-min(.075,H*.107) if cap else H
        top=t if style==0 else min(t,skirt+max(.181,.38*(t-skirt))) if style==1 else skirt
        if top>skirt:
            m.block('mortar',-w,w,skirt,top,0.,depth-.027,0.)
            n=max(1,round((top-skirt)/self.o['brick']))
            h=(top-skirt)/n
            cols=max(2,round(W/(h*3.71)))
            if self.q:
                for j in range(n):
                    cuts=[-w]+[-w+(i-.5*(j%2))*W/cols for i in range(1,cols+j%2)]+[w]
                    for k,(a,b) in enumerate(intervals(cuts)):
                        key='brick_alt' if (j*7+k*13)%9 in (2,3,7) else 'brick'
                        m.block(key,a+.002,b-.002,skirt+j*h+.002,skirt+(j+1)*h-.002,
                                .00047*((j+5*k)%5),depth,.00185)
                        self.counts['bricks']+=1
        if top<t:
            m.block('plaster',-w,w,top,t,0.,depth-.01,.004)
            if self.q:
                m.block('cap',-w,w,top-.009,top+.024,0.,depth+.014,.003)
        if cap: m.block('cap',-w,w,t,H,0.,depth+.057,.009)
        self.counts['walls']+=1
        self.commit(m,4)

    def inset(self,m,l,r,b,t,key):
        x,y=(l+r)*.5,(b+t)*.5
        w,h=(r-l)*.5,(t-b)*.5
        m.block(key,l,r,b,t,0.,.034,.005)
        if not self.q or min(w,h)<.024: return
        edge=min(.048,min(w,h)*.31)
        m.rim('cove',x,y,w+.005,h+.005,.018,edge,.019)
        m.rim('bead',x,y,w-edge*.86,h-edge*.86,.017,.012,.011,min(.036,edge*.74))
        if self.o['gild']:
            m.rim('gilt',x,y,w-edge*.95,h-edge*.95,.025,.004,.002,min(.035,edge*.71))
        w-=1.21*edge
        h-=1.21*edge
        if self.q==2: m.rim('cove',x,y,w+edge*.87,h+edge*.87,-.018,edge,-.012)
        if not self.o['ornament'] or min(w,h)<.042: return
        field=Relief(m,(x,y,.0165),X,Y,Z,min(.018,.217*min(w,h)),self.q==2)
        if key=='belt':
            field.sprigs(w-.012,h-.006,self.o['ornament']==2)
        else:
            # Corner fret brackets and a central lotus boss with a raised bead.
            R=.484*min(w,h)
            field.medallion(0.,0.,R)
            for sx in (-1,1):
                for sy in (-1,1):
                    c=min(.55*w,.45*h)
                    stroke=[(.0,.88),(.0,.0),(.82,.0),(.82,.26),(.33,.26),(.33,.57),(.56,.57)]
                    path=[(x+sx*(w-.011-u*c),y+sy*(h-.011-v*c),.019) for u,v in stroke]
                    for a,b0 in intervals(path):
                        if a[1]==b0[1]:
                            a,b0=sorted((a,b0))
                            a,b0=(a[0]-.006,a[1],.0192),(b0[0]+.006,b0[1],.0192)
                        m.beam('return',a,b0,.012,.008,.001,Z)
                    if self.q==2:
                        # Tapered mirrored sprays grow from the boss into the clear space.
                        height=min(.83*h-R,.95*R)
                        def bud(u,v): return (sx*R*u,sy*(R+height*v))
                        arc=[bud(u,v) for u,v in ((.075,-.04),(.127,.254),(.227,.467),(.38,.577),
                            (.57,.598),(.731,.553),(.863,.427),(.92,.27),(.901,.113),(.834,.023),
                            (.74,-.017),(.635,.009),(.583,.103),(.598,.20),(.655,.241),(.697,.217))]
                        field.stem(arc,.067*R,.26,'scroll')
                        field.leaf(bud(.32,.54),bud(.81,.957),.095*R,-sx*sy*.053*R,.58,'scroll')
                        field.leaf(bud(.224,.442),bud(.073,.909),.081*R,-sx*sy*.056*R,.57,'scroll')
                        field.leaf(bud(.207,.219),bud(.502,.267),.069*R,-sx*sy*.04*R,.45,'scroll')

    def door(self,l,r,b,t,j,n):
        m=JoineryMesh(self.q)
        w,h=r-l,t-b
        e=min(.064,w*.123,h*.052)
        u,v=l+e,r-e
        for x in (l,r-e):
            # Bevel the backs of the two meeting stiles to clear the opposite leaf at small angles.
            meet=1 if j==n//2-1 and x>l else -1 if j==n//2 and x==l else 0
            if not meet:
                m.block('stile',x,x+e,b,t,0.,.086)
            else:
                inset=max(.0,.098**2/(2*(w-.016))-.0037)
                rings=[]
                for z,k in ((-.043,inset),(.022,0.),(.043,0.)):
                    a,c=(x,x+e-k) if meet>0 else (x+k,x+e)
                    rings.append([(a,b,z),(c,b,z),(c,t,z),(a,t,z)])
                m.skin('stile',rings)
        low=b+h*self.o['skirt']
        band=min(h*.091,.235)
        y=low+band
        mortise=min(h*.054,.113)
        for a,c in [(b,b+mortise),(low-e*.59,low+e*.59),(y-e*.59,y+e*.59),(t-mortise*.82,t)]:
            m.block('rail',u,v,a,c,0.,.084)
        self.inset(m,u,v,b+mortise,low-e*.59,'skirt')
        self.inset(m,u,v,low+e*.59,y-e*.59,'belt')
        self.grid(m,u,v,y+e*.59,t-mortise*.82,0.,self.o['motif'])
        moving=j in (n//2-1,n//2)
        sign=1 if j<n//2 else -1
        x=l if sign>0 else r
        z=.055
        if self.o['metal'] and self.q:
            if moving:
                rad=min(.062,w*.105)
                latch=(r if sign>0 else l)-sign*(rad*1.24)
                m.block('hinge_plate',latch-rad*1.19,latch+rad*1.19,low+.12*band,y-.12*band,
                        .045,.009,.003)
                m.ring(latch,low+band*.61,.05,rad)
                for a in (-1,1):
                    for c in (-1,1): m.peg('stud',latch+a*.963*rad,low+band*(.5+.306*c),.049,.005,.004)
                for b0 in (b+.157*h,t-.139*h):
                    m.turn('hinge',(x,b0,z),Y,[(-.089,.012),(-.081,.021),(-.072,.017),
                             (-.025,.016),(-.018,.019),(.018,.019),(.025,.016),(.072,.017),(.081,.021),(.089,.012)],14)
                    a0,a1=sorted((x,x+sign*min(.104,w*.28)))
                    m.block('hinge_plate',a0,a1,b0-.032,b0+.032,.046,.009,.003)
                    for f in (.28,.74): m.peg('stud',a0+(a1-a0)*f,b0,.050,.005,.005)
            elif self.q==2:
                for x0 in (l+e*.5,r-e*.5):
                    for y0 in (b+e*.75,t-e*.75): m.peg('stud',x0,y0,.042,e*.155,.008)
        self.counts['doors']+=1
        self.counts['moving']+=int(moving)
        self.commit(m,2,1 if moving else 0,(x,b,z),sign*self.o['swing'] if moving else 0.)

    def sash(self,l,r,b,t,upper,frame_mesh,divider=None):
        m=JoineryMesh(self.q)
        w,h=r-l,t-b
        e=min(.053,w*.107,h*.143)
        for x in (l,r-e): m.block('stile',x,x+e,b,t,0.,.071)
        for y in (b,t-e): m.block('rail',l+e,r-e,y,y+e,0.,.07)
        self.grid(m,l+e,r-e,b+e,t-e,0.,self.o['windowmotif'])
        angle=self.o['awning'] if upper else 0.
        z=.044
        if self.q and self.o['metal']:
            for x in (l+w*.182,r-w*.182):
                if upper:
                    m.turn('hinge',(x,t,z),X,[(-.049,.01),(-.04,.016),(.04,.016),(.049,.01)],12)
                    m.block('hinge_plate',x-.022,x+.022,t-e,t,.037,.008,.002)
                else: m.peg('stud',x,t-e*.54,.034,.011,.007)
        if upper and angle>0.:
            # Both stays bear against the underside of the moving rail, from the fixed divider.
            a=radians(angle)
            dy,dz=-h+.004,-.025-z
            sy,sz=t+cos(a)*dy+sin(a)*dz,z-sin(a)*dy+cos(a)*dz
            if sz>.129 and sy>divider+.036:
                for x in (l+.77*e,r-.77*e):
                    at=(x,divider,.071)
                    support=(x,sy,sz)
                    frame_mesh.beam('prop',at,support,.026,.026,.004)
                    frame_mesh.block('prop',x-.022,x+.022,divider-.021,divider+.021,.071,.028)
                    if self.o['metal'] and self.q:
                        for p in (at,support):
                            frame_mesh.turn('prop_foot',p,X,[(-.023,.012),(-.017,.019),(.017,.019),(.023,.012)],10)
        self.counts['upper' if upper else 'lower']+=1
        self.commit(m,3,2 if upper else 0,((r+l)*.5,t,z),angle)

    def fill_bands(self,m,W):
        # Boards behind the brackets. Meet neighbouring bays at a post axis and mitre corners.
        if not self.bands: return
        left,right=self.ends[self.index]
        w=W*.5+.461*self.postwidth
        for low,high in self.bands:
            def ring(z):
                a,b=-w-left*z,w+right*z
                return [(a,low,z),(b,low,z),(b,high,z),(a,high,z)]
            m.skin('infill',[ring(-.099),ring(-.048)])
            if self.q and high-low>.235:
                y,h=(low+high)*.5,(high-low)*.5-.058
                m.rim('panel',0.,y,w-.15,h,-.047,.042,.021,.075)
                if self.o['gild']: m.rim('gilt',0.,y,w-.2,h-.046,-.047,.009,.007,.047)
            self.counts['infill']+=1

    def case(self):
        kind,W,H,org,axis,v,face=self.units[self.index]
        m=JoineryMesh(self.q)
        w=W*.5
        e=min(.118,.064*W,.053*H)
        self.fill_bands(m,W)
        x=w-e
        cap=H-min(.173,.075*H)
        if kind==2:
            self.wall(W,cap,False)
            m.block('head',-w,w,cap,H,0.,.235,.01)
            self.commit(m,1)
            return
        wall=min(self.o['sill'],H*.411) if kind==1 else 0.
        if kind==1: self.wall(W,wall)
        base=wall+min(.107,.046*H)
        m.block('sill' if wall else 'threshold',-w,w,wall,base,0.,.18 if wall else .219,.009)
        m.block('head',-w,w,cap,H,0.,.201,.008)
        for u in (-w,x):
            m.block('jamb',u,u+e,base,cap,0.,.152,.006)
            if self.q:
                m.block('fillet',u+.18*e,u+.82*e,base+.008,cap-.008,.077,.015,.003)
                if self.o['gild']:
                    m.block('gilt',u+.44*e,u+.56*e,base+.012,cap-.012,.086,.004,.0008)
        if self.q:
            m.block('frieze',-w+.016,w-.016,cap+.019,H-.021,.106,.028)
            if self.o['gild']:
                for y in (cap+.027,H-.029): m.block('gilt',-w+.022,w-.022,y,y+.005,.122,.006,.001)
            for sign in (-1,1):
                for f in (.188,.778):
                    x0=f*w*sign
                    m.turn('boss',(x0,(cap+H)*.5,.118),Z,[(-.003,.028),(.028,.035),(.047,.028)],8)
        fan=self.o['fanlight'] and H>=2.12
        cut=cap
        if fan:
            drop=min(H*self.o['fanratio'],(cap-base)*.302)
            cut=cap-drop
            sill=min(.085,drop*.245)
            m.block('midrail',-x,x,cut,cut+sill,0.,.147,.006)
            count=max(1,round(2.*x/1.04))
            for i in range(count):
                a,b=-x+2*x*i/count,-x+2*x*(i+1)/count
                if i: m.block('jamb',a-.022,a+.022,cut+sill,cap,0.,.093)
                self.grid(m,a+(.022 if i else 0.),b-(.022 if i<count-1 else 0.),cut+sill,cap,0.,self.o['fanmotif'])
                self.counts['fans']+=1
        if kind==0:
            n=2*max(1,min(self.o['doors']+1,floor(x/.396)))
            for j in range(n):
                self.door(-x+2*x*j/n+.005,-x+2*x*(j+1)/n-.005,base+.007,cut-.007,j,n)
        else:
            n=max(1,min(self.o['windows'],int(2*x/.388)))
            middle=cut-(cut-base)*self.o['upper']
            m.block('midrail',-x,x,middle-.032,middle+.032,0.,.134,.004)
            for i in range(n):
                a,b=-x+2*x*i/n,-x+2*x*(i+1)/n
                if i: m.block('jamb',a-.028,a+.028,base,cut,0.,.121)
                l=a+.005+(.028 if i else 0.)
                r=b-.005-(.028 if i<n-1 else 0.)
                # The rear bottom corner sweeps slightly below its closed position.
                available=cut-.006-middle-.032
                clearance=max(.005,.002+.0795**2/(1.83*available))
                self.sash(l,r,middle+.032+clearance,cut-.006,True,m,middle)
                if not self.o['remove']:
                    self.sash(l,r,base+.005,middle-.037,False,m)
                else:
                    # Reserve the absent leaf's slots, keeping IDs and random streams stable.
                    self.serial+=1
                    self.grid_serial+=1
        self.commit(m,1)

    def build(self):
        for i in range(len(self.units)):
            self.index=i
            self.case()
        for i,x in self.posts:
            self.index=i
            _,_,H,org,_,_,_=self.units[i]
            m=JoineryMesh(self.q)
            p=x-org[0]
            a=self.postwidth*.5
            m.block('post',p-a,p+a,.13,H,0.,.255,.017)
            m.block('foot',p-a-.047,p+a+.047,0.,.091,0.,.351,.011)
            m.block('cap',p-a-.026,p+a+.026,.091,.161,0.,.312,.012)
            for y in (.17,H-.16): m.block('frieze',p-a-.008,p+a+.008,y,y+.043,0.,.271,.006)
            self.commit(m,1)
        if not self.sections: raise ValueError('当前开间没有所选构件。请检查生成方式、窗纸与金属件开关，或切回完整输出。')
        return self.sections
    def stats(self):
        c=self.counts
        return dict(screen_bays=len(self.units),screen_doors=c['doors'],screen_hinged=c['moving'],
                    screen_upper=c['upper'],screen_lower=c['lower'],screen_walls=c['walls'],screen_bricks=c['bricks'],
                    screen_fans=c['fans'],screen_muntins=c['bars'],screen_min_width=float(self.min_span),
                    screen_leaf_count=c['doors']+c['upper']+c['lower'],screen_linked=int(self.linked),
                    screen_infill=c['infill'])
