"""NaBridge. Geometry in metres, X across the river, Y up, Z across the deck."""
from math import acos
from bisect import bisect_right
if 'Rail' not in globals():
    from panels import *

BRIDGE_PARAMS=[
 ('桥型与尺寸',[
    ('kind','桥型',1,('石梁平桥','单孔拱桥','多孔拱桥')),
    ('quality','建模精度',1,('轮廓','标准','精雕')),
    ('count','桥孔数量',3,2,17,'{ kind != 2 }'),
    ('bays','石梁跨数',3,1,17,'{ kind != 0 }'),
    ('sizeby','长度控制',0,('按每孔净跨','按桥头间距')),
    ('targetlen','桥头间距（米）',14.,3.2,235.4,'{ sizeby == 0 }'),
    ('opening','单孔净跨（米）',7.2,2.0,12.,'{ kind != 1 } { sizeby == 1 }'),
    ('middle','主孔净跨（米）',5.8,2.2,11.,'{ kind != 2 } { sizeby == 1 }'),
    ('grade','最外孔与主孔宽度比',.70,.45,1.,'{ kind != 2 } { count == 2 }'),
    ('flatspan','石梁净跨（米）',3.2,1.4,5.8,'{ kind != 0 } { sizeby == 1 }'),
    ('road','桥面总宽（米）',3.42,1.8,7.5),
    ('wing','每端桥台长度（米）',2.28,.9,5.),
    ('pier','墩身厚度（米）',1.14,.58,2.4,'{ kind == 1 } { kind == 0 bays == 1 }'),
    ('spring','基底至起拱线（米）',1.04,.55,3.3,'{ kind == 0 }'),
    ('clear','梁底高度（米）',1.42,.68,3.6,'{ kind != 0 }')
 ]),
 ('拱券与砌石',[
    ('ratio','拱高与净跨之比',.405,.19,.50,'{ kind == 0 }'),
    ('lift','桥面起伏（米）',1.82,0.,4.6,'{ kind == 0 }'),
    ('smoothback','弧形桥面与栏板',True,'{ kind == 0 }'),
    ('ring','拱券厚度（米）',.38,.17,.72,'{ kind == 0 }'),
    ('pitch','券石目标宽（米）',.425,.25,.68,'{ kind == 0 }'),
    ('crown','拱顶莲花浮雕',True,'{ kind == 0 }'),
    ('course','砌石层高（米）',.295,.18,.52),
    ('prow','桥墩分水尖',True,'{ kind == 1 } { kind == 0 bays == 1 }'),
    ('paving','桥面铺法',1,('通长条石','错缝方石','中线镶边')),
    ('tile','铺地石目标长度（米）',.82,.48,1.52)
 ]),
 ('汉白玉栏杆',[
    ('rails','两侧生成栏杆',True),
    ('spacing','望柱目标间距（米）',1.48,.95,2.48),
    ('height','扶手高度（米）',.91,.66,1.25),
    ('postwidth','望柱方宽（米）',.202,.146,.29),
    ('head','望柱头式样',2,('素方头','仰莲宝珠','莲花苞')),
    ('panel','栏板式样',1,('素面框','缠枝莲','如意卷云')),
    ('side','雕饰面',2,('仅外侧','仅内侧','内外双面')),
    ('vases','透空净瓶',True),
    ('drums','两端抱鼓石',True)
 ]),
 ('石材与输出',[
    ('tone','石材搭配',0,('青石桥身与汉白玉栏杆','全桥浅白石','灰石素模')),
    ('mapping','生成平铺 UV',True),
    ('repeat','石纹重复尺寸（米）',2.5,.65,8.),
    ('part','输出内容',0,('完整石桥','仅桥身和桥面','仅桥身与桥墩','仅桥面','仅栏杆','栏杆中心线','桥面碰撞体')),
    ('datum','对齐原点的高度',0,('桥底基面','桥头路面','桥面最高处')),
    ('offsety','整体升降（米）',0.,-30.,30.)
 ])
]
def bridge_defaults(): return {p[0]:p[2] for _,entries in BRIDGE_PARAMS for p in entries}

def intervals(points): return zip(points,points[1:])
def split_blocks(a,b,pitch,half=False):
    n=max(1,round((b-a)/pitch))
    if half and n>1:
        return [a]+[a+(b-a)*(i+.5)/n for i in range(n)]+[b]
    return [a+(b-a)*t for t in seq(n)]

def merge_mesh(out,src,prefix):
    start=len(out.points)
    out.points.extend(src.points)
    for name,polys in src.groups.items():
        out.groups[prefix+name].extend(tuple(start+i for i in f) for f in polys)

class Profile:
    """Piecewise-linear boundary. Arches, facing courses and deck share these breakpoints."""
    def __init__(self,points):
        self.x,self.y=zip(*points)
        assert all(b>a for a,b in intervals(self.x))
    def __call__(self,x):
        i=max(0,min(len(self.x)-2,bisect_right(self.x,x)-1))
        t=clamp((x-self.x[i])/(self.x[i+1]-self.x[i]),0.,1.)
        return self.y[i]+(self.y[i+1]-self.y[i])*t
    def knots(self,l,r): return [x for x in self.x[bisect_right(self.x,l+1.e-6):bisect_right(self.x,r-1.e-6)]]

class Vault:
    def __init__(self,x,w,rise,base,pitch,detail):
        self.x=x
        self.a=w*.5
        self.R=(self.a**2+rise**2)/(2*rise)
        self.drop=max(0.,self.R-rise)
        self.cy=base-self.drop
        self.n=max(5,2*round(self.R*self.angle(0.)/pitch-.5)+1)
        self.sub=(1,3,5)[detail]
    def angle(self,t): return acos(self.drop/(self.R+t))
    def point(self,u,t):
        a=u*self.angle(t)
        return self.x+sin(a)*(self.R+t),self.cy+cos(a)*(self.R+t)
    def limit(self,side):
        return sqrt(self.R**2+side*(2*self.a+side))-self.R

class CurvedPanel(Mesh):
    """Add longitudinal rings before bending beams, without faceting long edges of panel reliefs."""
    def __init__(self,deck):
        super().__init__()
        self.deck=deck
    def skin(self,key,rings,caps=True):
        if key in ('sill','panel','panel_cap','handrail') and len(rings)==2:
            a,b=rings
            u,v=a[0][0],b[0][0]
            knots=self.deck.knots(min(u,v),max(u,v))
            if v<u: knots.reverse()
            rings=[a]+[[lerp(p,q,(x-u)/(v-u)) for p,q in zip(a,b)] for x in knots]+[b]
        elif key=='panel_frame':
            # Each ring has eight edges. Its two horizontal edges run across the panel.
            steps=max(2,ceil(abs(rings[0][1][0]-rings[0][0][0])/.124))
            def rim(row):
                for i,p in enumerate(row):
                    yield p
                    if i in (0,4):
                        for j in range(1,steps): yield lerp(p,row[i+1],j/steps)
            rings=[list(rim(row)) for row in rings]
        super().skin(key,rings,caps)

class Bridge:
    def __init__(self,o):
        self.o=o
        self.m=Mesh()
        self.railstats={}
        self.q=o['quality']
        self.flat=o['kind']==0
        self.D=o['road']*.5
        self.d=self.D-.178
        self.H=o['clear'] if self.flat else o['spring']
        n=(o['bays'],1,o['count'])[o['kind']]
        span=(o['flatspan'],o['opening'],o['middle'])[o['kind']]
        grade=o['grade'] if o['kind']==2 and n>=3 else 1.
        weights=[grade+(1.-grade)*min(i,n-1-i)/max(1,(n-1)//2) for i in range(n)]
        if o['sizeby']:
            fixed=(n-1)*o['pier']+2*o['wing']
            total=sum(weights)
            span=(o['targetlen']-fixed)/total
            low,high=((1.4,5.8),(2.,12.),(2.2,11.))[o['kind']]
            if span<low-1e-5 or span>high+1e-5:
                lo=ceil((fixed+low*total-1e-7)*100)/100
                hi=floor((fixed+high*total+1e-7)*100)/100
                raise ValueError('当前分孔、桥台和墩厚可用的桥头间距为 %.2f 至 %.2f 米。请调整间距或分孔。'%(lo,hi))
        self.widths=[span*w for w in weights]
        self.A=.5*(sum(self.widths)+(n-1)*o['pier'])+o['wing']
        self.supports=[]
        self.arches=[]
        self.gaps=[]
        x=-self.A
        for i,w in enumerate(self.widths):
            a=x+(o['pier'] if i else o['wing'])
            self.supports.append((x,a))
            self.gaps.append((a,a+w))
            if not self.flat:
                self.arches.append(Vault(a+.5*w,w,w*o['ratio'],self.H,o['pitch'],self.q))
            x=a+w
        self.supports.append((x,self.A))
        # Keep a masonry web between adjoining concentric rings, even when piers are thin.
        side=min(.65*o['wing'],.425*o['pier'] if n>1 else o['wing'])
        self.t=min([o['ring']]+[v.limit(side) for v in self.arches]) if self.arches else 0.
        self.bead=self.t*.157
        foot=[(-self.A,self.H)]
        for v in self.arches: foot.extend(v.point(t*2.-1.,self.t) for t in seq(v.n*v.sub))
        foot.append((self.A,self.H))
        self.lower=Profile(foot)
        # Post centres are always deck joints. Optional intermediate sections round the profile.
        self.inset=max(.188,o['postwidth']*.68+.035)
        self.pad=.47*o['postwidth']+(.475*o['height'] if o['drums'] else .042)+.055
        run=self.A-self.pad
        half=max(2,round(run/o['spacing']))
        self.stations=[(i-half)*run/half for i in range(2*half+1)]
        self.camber=0. if self.flat else min(o['lift'],.38*run)
        def bump(x):
            u=abs(x)/run
            return self.camber*(.5+.5*cos(pi*u))
        self.curved=bool(self.camber and o['smoothback'])
        steps=max(2,ceil(run/half/.158)) if self.curved else 1
        knots=[(i-half*steps)*run/(half*steps) for i in range(2*half*steps+1)]
        shape=Profile([(x,bump(x)) for x in knots])
        bed=.324
        self.bed=bed
        # Max of two linear profiles is attained at one of their knots.
        self.entry=self.H+.32+bed if self.flat else max(
            self.lower(x)-shape(x) for x in self.lower.x+shape.x)+bed+.202
        self.peak=self.entry+self.camber
        self.shift=o['offsety']-(0.,self.entry,self.peak)[o['datum']]
        self.deck=Profile([(-self.A,self.entry)]+[(x,self.entry+y) for x,y in zip(shape.x,shape.y)]+[(self.A,self.entry)])
        self.paths=[([(x,self.deck(x),sg*(self.D-self.inset)) for x in self.stations[::sg]],False) for sg in (1,-1)]
        self.plan_count=sum(v.n for v in self.arches)

    def prism(self,key,xy,z0,z1):
        """Extrude a simple section along Z, CCW from the outside."""
        clean=[]
        for p in xy:
            if not clean or dist(p,clean[-1])>1e-6: clean.append(p)
        if len(clean)>1 and dist(clean[0],clean[-1])<1e-6: clean.pop()
        # Course clipping inserts breakpoints even on straight sides. Remove them before
        # projection so the first corner of either cap always has a well-defined normal.
        def straight(a,b,c):
            x,y=b[0]-a[0],b[1]-a[1]
            u,v=c[0]-b[0],c[1]-b[1]
            return abs(x*v-y*u)<1e-10 and x*u+y*v>=0.
        if len(clean)>3:
            rim=[]
            for p in clean:
                while len(rim)>1 and straight(rim[-2],rim[-1],p): rim.pop()
                rim.append(p)
            while len(rim)>2 and straight(rim[-2],rim[-1],rim[0]): rim.pop()
            while len(rim)>2 and straight(rim[-1],rim[0],rim[1]): rim.pop(0)
            clean=rim
        if len(clean)<3: return
        area=sum(a*d-b*c for (a,b),(c,d) in zip(clean,clean[1:]+clean[:1]))
        if abs(area)<2.e-7: return
        if area<0.: clean.reverse()
        self.m.skin(key,[[(x,y,z) for x,y in clean] for z in (z0,z1)])

    def ashlar(self,key,x0,x1,y0,y1,z0,z1,bev=.012):
        """Dressed rectangular stone with chamfered arrises on every face."""
        w,h,d=(x1-x0)/2,(y1-y0)/2,(z1-z0)/2
        x,y,z=x0+w,y0+h,z0+d
        b=min(bev,w*.27,h*.27,d*.27)
        if not self.q or b<.0005:
            self.prism(key,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1)
            return
        self.m.skin(key,[[(x+i,level,z-j) for i,j in edge_box(w-r,d-r,b*1.1-r*.61)]
                         for level,r in [(y0,b),(y0+b,0.),(y1-b,0.),(y1,b)]])

    def voussoirs(self,v):
        m=self.m
        t=self.t
        main=t-self.bead
        d=self.d
        div=v.n*v.sub
        def arc(a,b,r,n): return [v.point(a+(b-a)*k,r) for k in seq(n)]
        def wedge(key,a,b,r0,r1,z0,z1,n=v.sub):
            self.prism(key,arc(a,b,r0,n)+arc(b,a,r1,n),z0,z1)
        if not self.q:
            wedge('arch',-1,1,0.,t,-d-.04,d+.04,div)
            return
        # Recessed backing, visible only in the joints. The vault is open all the way through.
        wedge('mortar',-1.,1.,min(.021,t*.25),t-.004,-d+.009,d-.009,div)
        gap=.0047/(v.R*v.angle(0.))
        courses=split_blocks(-d-.043,d+.043,.78 if self.q==2 else 1.18)
        for i in range(v.n):
            a,b=2*i/v.n-1,2*(i+1)/v.n-1
            key=i==v.n//2
            extra=min(.061,.22*t) if key else 0.
            for j,(z0,z1) in enumerate(intervals(courses)):
                left=not j
                right=j==len(courses)-2
                lo=z0-extra if left else z0+.003
                hi=z1+extra if right else z1-.003
                wedge('keystone' if key else 'arch',a+gap,b-gap,0.,main,lo,hi)
            for sign in (-1,1):
                z0,z1=sorted((sign*(d-.066),sign*(d+.078)))
                wedge('arch_trim',a+gap*.63,b-gap*.63,main+.003,t,z0,z1)
            if key and self.o['crown']:
                r=.405*min(main,2*v.R*sin(v.angle(0.)/v.n))
                for s in (-1,1):
                    center=(v.x,v.cy+v.R+main*.48,s*(d+.043+extra-.0006))
                    Relief(m,center,mul(X,s),Y,mul(Z,s),min(.026,r*.22),self.q==2).medallion(0.,0.,r)

    def walls(self):
        A,d=self.A,self.d
        bottom=self.lower
        top=Profile([(x,y-self.bed+.006) for x,y in zip(self.deck.x,self.deck.y)])
        def polygon(a,b,low,high):
            # Split wherever the arched sill or sloping cap intersects either course edge.
            xs=sorted(set([a,b]+bottom.knots(a,b)+top.knots(a,b)))
            cuts=set(xs)
            for u,v in intervals(xs):
                for fun in (bottom,top):
                    p,q=fun(u),fun(v)
                    for y in (low,high):
                        if min(p,q)<y<max(p,q):
                            cuts.add(u+(v-u)*(y-p)/(q-p))
            def sample(x): return (x,max(low,bottom(x)),min(high,top(x)))
            strips=[]
            for u,v in intervals(sorted(cuts)):
                x,y0,y1=sample(.5*(u+v))
                if y1-y0>1e-7:
                    if not strips: strips=[sample(u)]
                    strips.append(sample(v))
                elif strips:
                    yield strips
                    strips=[]
            if strips: yield strips
        def outline(rows):
            return [(x,y) for x,y,z in rows]+[(x,z) for x,y,z in reversed(rows)]
        # One recessed structural core behind both stone facings.
        depth=d-.033 if self.q else d
        for rows in polygon(-A,A,self.H,self.peak):
            self.prism('wall_bed',outline(rows),-depth,depth)
        if not self.q: return
        height=self.peak-self.bed-self.H
        rows=max(1,round(height/self.o['course']))
        h=height/rows
        for j in range(rows):
            low=self.H+h*j+.0045
            high=self.H+h*(j+1)-.0045
            for i,(l,r) in enumerate(intervals(split_blocks(-A,A,h*2.36,j%2))):
                if max(top(x) for x in [l,r]+top.knots(l,r))<=low: continue
                for strip in polygon(l+.005,r-.005,low,high):
                    xy=outline(strip)
                    face=d+.003*((i*3+j)%4)
                    for s in (-1,1):
                        z0,z1=sorted([s*(d-.061),s*face])
                        self.prism('ashlar',xy,z0,z1)

    def nose(self,x,width):
        """Pointed cutwater on both upstream and downstream faces, with a pitched top."""
        w=min(width*.465,.77)
        h=self.H
        for s in (-1,1):
            def section(y,r,back=-.065):
                points=[(-1,back),(-1,.27),(-.891,.54),(-.123,1.48),
                        (.123,1.48),(.891,.54),(1,.27),(1,back)]
                return [(x+s*a*w*r,y,s*(self.d+b*w*r)) for a,b in points]
            self.m.skin('support_bed',[section(.008,.916,-.21),section(h+.012,.916,-.21)])
            for a,b,u,v in [(0.,h*.18,1.12,1.12),(.18*h,.24*h,1.12,.96),(.24*h,.56*h,.96,.96),
                              (.56*h,h*.855,.96,.96),(.855*h,h*.917,.98,1.075),(.917*h,h,1.075,1.075)]:
                self.m.skin('cutwater',[section(a+.002,u,-.27),section(b-.002,v,-.27)])
            self.m.skin('prow_cap',[section(h,1.06,-.27),section(h+.065,1.02,-.27),
                                    section(h+min(w*.74,.32),.23,-.27)])
    def supports_stone(self):
        d,H=self.d,self.H
        for j,(a,b) in enumerate(self.supports):
            mid=j>0 and j<len(self.supports)-1
            key='pier' if mid else 'abutment'
            self.ashlar('footing',a-.096,b+.096,0.,H*.13,-d-.144,d+.144,.026)
            self.ashlar('footing',a-.045,b+.045,H*.13,H*.21,-d-.095,d+.095)
            stop=H-min(.16,.17*H)
            n=max(1,round((stop-H*.21)/self.o['course'])) if self.q else 1
            self.ashlar('support_bed',a+.025,b-.025,H*.20,H-.022,-d+.037,d-.037)
            for k in range(n):
                lo=H*.21+(stop-H*.21)*k/n
                hi=H*.21+(stop-H*.21)*(k+1)/n
                spans=split_blocks(a,b,.77,k%2) if self.q else [a,b]
                for u,v in intervals(spans):
                    self.ashlar(key,u+.002,v-.002,lo+.002,hi-.002,-d,d)
            off=min(.172,(b-a)*.167) if self.flat else .035
            self.ashlar('springer',a-off,b+off,stop,H,-d-.083,d+.083,.019)
            if mid and self.o['prow']: self.nose(.5*(a+b),b-a)
            if not mid:
                # Dressed quoins at the two ends, following the level landing.
                extent=min(.48,self.pad*.915)
                left,right=(a,a+extent) if not j else (b-extent,b)
                top=self.entry-self.bed
                cnt=max(1,round((top-H)/self.o['course']))
                for u,v in intervals([H+(top-H)*k for k in seq(cnt)]):
                    for s in (-1,1):
                        z0,z1=sorted((s*(d-.122),s*(d+.084)))
                        self.ashlar('quoin',left,right,u,v,z0,z1)
                # Return the staggered masonry around each end, including the edge of the road bed.
                side=1. if j else -1.
                start,end=sorted([side*(self.A-.106),side*(self.A+.024)])
                for row in range(cnt):
                    y=H+(top-H)*row/cnt
                    y2=H+(top-H)*(row+1)/cnt
                    for u,v in intervals(split_blocks(-d-.048,d+.048,.75,row%2)):
                        self.ashlar('end_wall',start,end,y+.002,y2-.002,u+.003,v-.003,.009)
    def girders(self):
        # Ends of neighbouring stone beams bear on the same pier cap.
        joints=[-self.A]+[(a+b)/2 for a,b in self.supports[1:-1]]+[self.A]
        across=split_blocks(-self.d,self.d,.48)
        for a,b in intervals(joints):
            for u,v in intervals(across):
                self.ashlar('girder',a+.003,b-.003,self.H,self.H+.32,u+.002,v-.002,.017)
            for s in (-1,1):
                z0,z1=sorted([s*(self.d-.07),s*(self.d+.053)])
                self.ashlar('lintel',a+.003,b-.003,self.H+.052,self.H+.268,z0,z1,.012)

    def slab(self,key,a,b,z0,z1,base,top,bev=.009):
        # Split a slab at every break of slope it crosses. Top and bottom remain parallel.
        w=(z1-z0)*.5
        mid=(z0+z1)*.5
        h=(top-base)*.5
        c=(base+top)*.5
        r=min(w*.32,h*.35,(b-a)*.218,bev) if self.q else 0.
        xs=[a]+self.deck.knots(a,b)+[b]
        if r:
            xs=sorted(set(xs+[a+r,b-r]))
        rings=[]
        for x in xs:
            inset=max(0.,r-min(x-a,b-x))
            prof=edge_box(w-inset,h-inset,r-inset*.62) if r else [(-w,-h),(w,-h),(w,h),(-w,h)]
            rings.append([(x,self.deck(x)+c+y,mid-z) for z,y in prof])
        self.m.skin(key,rings)
    def pavement(self):
        A,D=self.A,self.D
        road=D-max(.368,self.inset+self.o['postwidth']*.72+.025)
        self.slab('deck_bed',-A,A,-D+.074,D-.074,-self.bed,-.021,.005)
        for s in (-1,1):
            start,end=sorted([s*(A-.106),s*(A+.024)])
            self.ashlar('end_cap',start,end,self.entry-self.bed,self.entry-.117,-D+.044,D-.044,.014)
            for u,v in intervals(split_blocks(-D+.05,D-.05,.64)):
                self.ashlar('end_cap',start,end,self.entry-.12,self.entry-.006,u+.002,v-.002,.008)
            def band(key,a,b,d0,d1,y0,y1,bv=.009):
                z0,z1=sorted([s*d0,s*d1])
                self.slab(key,a,b,z0,z1,y0,y1,bv)
            band('cornice',-A,A,D-.19,D-.042,-self.bed,-.244)
            band('drip',-A,A,D-.14,D-.021,-.254,-.209)
            for a,b in intervals([-A]+self.stations+[A]):
                band('coping',a+.0025,b-.0025,road,D,-.213,0.,.014)
        mode=self.o['paving']
        tile=self.o['tile']
        if mode==0 or not self.q:
            bands=[('flagstone',-road,road)]
        elif mode==1:
            bands=[('flagstone',u,v) for u,v in intervals(split_blocks(-road,road,.52))]
        else:
            cut=min(.44,road*.47)
            bands=[('flagstone',-road,-cut-.079),('inlay',-cut-.079,-cut),
                   ('flagstone',-cut,cut),('inlay',cut,cut+.079),('flagstone',cut+.079,road)]
        for i,(key,u,v) in enumerate(bands):
            parts=split_blocks(-A,A,tile*(1.55 if key=='inlay' else 1.),i%2)
            if mode==2 and i==2:
                n=max(3,2*round(A/tile-.5)+1)
                parts=[-A+2*A*f for f in seq(n)]
            for a,b in intervals(parts):
                self.slab(key,a+.002,b-.002,u+.002,v-.002,-.108,0.,.006)
        if mode==2 and self.q:
            medal=Mesh()
            radius=.82*min(cut,A/n)
            Relief(medal,(0.,-.00042,0.),X,mul(Z,-1),Y,.006,self.q==2).medallion(0.,0.,radius)
            medal.points=[(x,y+self.deck(x),z) for x,y,z in medal.points]
            merge_mesh(self.m,medal,'paving_')
    def handrails(self):
        o=self.o
        ro=dict(defaults(),mode=5,detail=self.q,spacing=3.,carved=o['side'],enddrums=o['drums'])
        for k in ('height','postwidth','head','panel','vases'): ro[k]=o[k]
        # Plumb posts, but locally slope the lower edge of each foot onto its two neighbouring stones.
        class BridgeRail(Rail):
            def panel(inner,p,q,t,stair,landing):
                if not self.curved: return super().panel(p,q,t,stair,landing)
                original=inner.m
                panel=CurvedPanel(self.deck)
                inner.m=panel
                super().panel(p,q,t,stair,landing)
                slope=(q[1]-p[1])/(q[0]-p[0])
                panel.points=[(x,y+self.deck(x)-p[1]-slope*(x-p[0]),z) for x,y,z in panel.points]
                inner.m=original
                merge_mesh(original,panel,'')
            def pillar(inner,p,t,lift,degree):
                first=len(inner.m.points)
                super().pillar(p,t,lift,degree)
                for idx in range(first,first+40):
                    x,y,z=inner.m.points[idx]
                    weight=max(0.,1.-(y-p[1])/(.17515*inner.sc))
                    inner.m.points[idx]=(x,y+(self.deck(x)-p[1]-.002)*weight,z)
        rail=BridgeRail(ro,self.paths)
        merge_mesh(self.m,rail.build(),'rail_')
        self.railstats=rail.statistics()
    def build(self):
        part=self.o['part']
        if part in (0,1,2):
            self.supports_stone()
            if self.flat: self.girders()
            else:
                for v in self.arches: self.voussoirs(v)
                self.walls()
        if part in (0,1,3): self.pavement()
        if part==4 or (part==0 and self.o['rails']): self.handrails()
        if part==6: self.slab('collision',-self.A,self.A,-self.D,self.D,-self.bed,0.,0.)
        if self.shift: self.m.points=[(x,y+self.shift,z) for x,y,z in self.m.points]
        return self.m
    def stats(self):
        return dict(bridge_type=('flat','single','multi')[self.o['kind']],bridge_length=2*self.A,
                    deck_width=2*self.D,deck_ends_y=self.entry+self.shift,deck_peak_y=self.peak+self.shift,
                    bridge_base_y=self.shift,opening_count=len(self.gaps),pier_count=len(self.gaps)-1,
                    arch_blocks=self.plan_count,arch_depth=self.t,deck_camber=self.camber,
                    span_widths=' '.join('%.4f'%w for w in self.widths),
                    rail_stations=len(self.stations),**self.railstats)
