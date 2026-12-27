"""NaStone. A tier is designed in the same X tangent, +Z outward frame as NaRail."""
if 'Rail' not in globals():
    from panels import *
from math import hypot

STONE_PARAMS=[
 ('台基形制',[
    ('mode','生成方式',0,('须弥座与石阶','独立石阶','独立须弥座','接 NaBridge 桥头')),
    ('detail','建模精度',1,('轮廓','标准','精雕')),
    ('shape','平面形状',0,('矩形','六角','八角'),'{ mode == 1 } { mode == 3 }'),
    ('front','顶层面阔（米）',8.64,3.6,22.,'{ shape != 0 } { mode == 1 } { mode == 3 }'),
    ('deep','顶层进深（米）',5.72,3.6,18.,'{ shape != 0 } { mode == 1 } { mode == 3 }'),
    ('radius','顶层内切半径（米）',3.72,2.2,10.,'{ shape == 0 } { mode == 1 } { mode == 3 }'),
    ('tiers','台基层数',1,1,3,'{ mode == 1 } { mode == 3 }'),
    ('rest','层间平台深度（米）',1.26,1.0,3.2,'{ tiers < 2 } { mode == 1 } { mode == 3 }'),
    ('rise','每层高度（米）',1.44,.42,2.4,'{ mode == 3 }'),
    ('gates','踏步入口',0,('正面','前后对穿','每面一处'),'{ mode != 0 }'),
    ('ends','接桥位置',0,('两端','负 X 端','正 X 端'),'{ mode != 3 }'),
    ('ground','指定桥外地面高度',False,'{ mode != 3 }'),
    ('bankheight','桥外地面标高（米）',0.,-30.,30.,'{ mode != 3 } { ground == 0 }')
 ]),
 ('石阶与御路',[
    ('stairsizing','踏步分级',0,('按目标级高均分','指定级数'),'{ mode == 2 }'),
    ('stride','目标级高（米）',.16,.115,.22,'{ mode == 2 } { stairsizing != 0 }'),
    ('steps','每道石阶级数',9,2,40,'{ mode == 2 } { stairsizing == 0 }'),
    ('tread','踏面进深（米）',.352,.245,.52,'{ mode == 2 }'),
    ('opening','两垂带间宽度（米）',3.54,.95,7.2,'{ mode > 1 }'),
    ('slopepanel','中央御路石',True,'{ mode == 2 }'),
    ('carpet','御路石宽（米）',1.12,.54,2.7,'{ slopepanel == 0 } { mode == 2 }'),
    ('pattern','御路纹样',1,('素面边框','莲池卷草','如意云纹'),'{ slopepanel == 0 } { mode == 2 }'),
    ('ribs','踏步前缘线脚',True,'{ mode == 2 }'),
    ('masonry','阶侧错缝砌石',True,'{ mode == 2 }')
 ]),
 ('束腰与石作',[
    ('recess','束腰收进（米）',.224,.105,.39,'{ mode == 1 } { mode == 3 }'),
    ('field','束腰纹样',1,('素面','缠枝莲','卷云'),'{ mode == 1 } { mode == 3 }'),
    ('pitch','束腰分格宽（米）',1.36,.84,2.4,'{ mode == 1 } { mode == 3 }'),
    ('petals','上下枭莲瓣',True,'{ mode == 1 } { mode == 3 }'),
    ('flag','铺地石边长（米）',.66,.38,1.28,'{ mode == 1 } { mode == 3 }'),
    ('tone','配色',0,('青白石配汉白玉','白石','青灰石','素模')),
    ('uvs','生成平铺 UV',True),
    ('texsize','石纹重复尺寸（米）',2.36,.7,7.)
 ]),
 ('栏杆与输出',[
    ('rails','生成栏杆',True),
    ('height','扶手高度（米）',.89,.68,1.18),
    ('spacing','望柱间距（米）',1.52,.95,2.46),
    ('postwidth','望柱方宽（米）',.197,.15,.26),
    ('head','柱头',2,('素方头','仰莲宝珠','莲花苞')),
    ('panel','栏板',1,('素面框','缠枝莲','如意卷云')),
    ('carved','栏板雕饰面',0,('仅外侧','仅内侧','内外双面')),
    ('drums','下端抱鼓石',True),
    ('outputpart','输出内容',0,('整套','仅须弥座与铺地','仅石阶与御路','仅栏杆','仅御路石','行走碰撞体')),
    ('datum','原点对齐',0,('底面','顶层台面'),'{ mode == 3 }'),
    ('elevate','整体升降（米）',0.,-25.,25.,'{ mode == 3 }')
 ])
]
def stone_defaults(): return {p[0]:p[2] for _,entries in STONE_PARAMS for p in entries}

def pairs(xs): return zip(xs,xs[1:])

def combine(dst,src,prefix):
    offset=len(dst.points)
    dst.points.extend(src.points)
    for k,fs in src.groups.items():
        dst.groups[prefix+k].extend(tuple(offset+i for i in f) for f in fs)

class Side:
    def __init__(self,t,n,d,half,y,k):
        self.t,self.n,self.d,self.half,self.y,self.k=t,n,d,half,y,k
        self.origin=pt((0.,0.,0.),n,d,Y,y)
    def p(self,x,y,out=0.):
        return ma(pt(self.origin,self.t,x,Y,y),self.n,out)
    def block(self,m,key,x0,x1,y0,y1,z0,z1,bev=.009):
        w,h,d=(x1-x0)*.5,(y1-y0)*.5,(z1-z0)*.5
        assert min(w,h,d)>0.,(key,w,h,d)
        b=min(bev,.31*min(w,h,d))
        rings=[]
        for y,r in ([(y0,b),(y0+b,0.),(y1-b,0.),(y1,b)] if b else [(y0,0.),(y1,0.)]):
            rim=edge_box(w-r,d-r,b-r*.63) if b else box(w,d)
            rings.append([self.p(x0+w+x,y,z0+d-z) for x,z in rim])
        m.skin(key,rings)
    def crossbar(self,m,key,x0,x1,profile):
        # Profile is ordered in local (out, height), clockwise from the right.
        m.skin(key,[[self.p(x,y,z) for z,y in profile] for x in (x0,x1)])

class Terrace:
    def __init__(self,o,link=None):
        self.o=o
        self.q=o['detail']
        self.m=Mesh()
        self.has_base=o['mode'] in (0,2)
        self.has_steps=o['mode']!=2
        self.link=link if o['mode']==3 else None
        if o['mode']==3 and not link: raise ValueError('接桥模式需要第一输入连接 NaBridge 的本地整桥或桥身与桥面。')
        self.L=o['tiers'] if self.has_base else 1
        self.F=(4,6,8)[o['shape']] if self.has_base else 0
        self.H=o['rise']
        self.w=min(o['postwidth'],o['height']*.325)
        if self.F==8 and self.has_steps:
            self.w=min(self.w,((o['radius']-.21)*tan(pi/8)-.425)/2.47)
        self.inset=max(.178,self.w*.68+.027)
        self.width=o['opening']
        self.y0=0.
        if self.link:
            self.y0=o['bankheight'] if o['ground'] else link['base']
            self.H=link['top']-self.y0
            if not .22<=self.H<=10.: raise ValueError('桥头路面应高于桥外地面 0.22 至 10 米。请检查桥的标高或指定地面。')
            self.width=2.*link['axis']-.215
        self.count=max(2,round(self.H/o['stride'])) if not o['stairsizing'] else o['steps']
        self.run=o['tread']
        self.dh=self.H/self.count
        if self.has_steps and not .065<=self.dh<=.31:
            raise ValueError('当前级高超出建模范围，请改用按目标级高均分或调整级数。')
        self.length=self.run*self.count if self.has_steps else 0.
        self.shift=0. if self.link else o['elevate']-(self.H*self.L if o['datum'] else 0.)
        self.floors=[]
        self.flights=[]
        self.gaps=[]
        self.bays=self.leaves=0
        self.rstats={}
        self.recess=min(o['recess'],self.H*.216)
        if self.has_base:
            k=tan(pi/self.F)
            for layer in range(self.L):
                extra=(self.L-layer-1)*(self.length+o['rest'])
                sides=[]
                for i in range(self.F):
                    t,n=axes(i,self.F)
                    d=extra+((o['deep'],o['front'])[i%2]*.5 if self.F==4 else o['radius'])
                    half=extra+((o['front'],o['deep'])[i%2]*.5) if self.F==4 else d*k
                    side=Side(t,n,d,half,layer*self.H,k)
                    side.gate=self.has_steps and (not i or o['gates']==2 or o['gates']==1 and i==self.F//2)
                    if side.gate:
                        self.width=min(self.width,2*(half-self.inset*k-max(.281,1.85*self.w))-max(.206,self.w*1.24))
                        self.flights.append(side)
                    sides.append(side)
                self.floors.append(sides)
        elif self.link:
            for sign in ((-1,1),(-1,),(1,))[o['ends']]:
                self.flights.append(Side(mul(Z,-sign),mul(X,sign),link['length']/2,self.width/2,self.y0,1.))
        else:
            self.flights.append(Side(X,Z,0.,self.width/2,0.,1.))
        if self.has_steps and self.width<.73: raise ValueError('该边放不下两根角柱和石阶，请增大台基或减小柱宽。')
        self.cheek=.215 if self.link else max(.206,self.w*1.24)
        self.axis=(self.width+self.cheek)*.5
        self.panel=min(o['carpet'],self.width-1.37) if self.has_steps and o['slopepanel'] else 0.
        if self.panel<.46: self.panel=0.
        self.part=o['outputpart']
        if self.part==1 and not self.has_base: raise ValueError('仅须弥座与铺地需要台基模式。')
        if self.part==2 and not self.has_steps: raise ValueError('请选带石阶的生成方式。')
        if self.part==4 and not self.panel: raise ValueError('御路石需开启并留够两侧踏步，垂带间宽度至少为 1.83 米。')

    def body(self,sides,key,profile):
        # A single watertight sweep at the corners, not four intersecting linear trims.
        self.m.skin(key,[[s.p(-s.half+s.k*r,y,-r) for s in sides] for y,r in profile])

    def floor(self,sides):
        h=self.H
        m=self.m
        thick=min(.099,h*.089)
        self.body(sides,'bed',[(h-thick,.041),(h-.021,.041)])
        # Clip a square paving grid to all sides of the polygon, including hexagonal landings.
        limit=max(s.d for s in sides)*1.2
        outer=max(s.half for s in sides)
        width=max(outer,limit)
        pitch=max(self.o['flag'],.064*width)
        scale=1./pitch
        outline=[s.p(-s.half+.225*s.k,0.,-.225) for s in sides]
        poly=[(p[0],p[2]) for p in outline]
        def clip(loop,i,sign,c):
            out=[]
            for a,b in zip(loop,loop[1:]+loop[:1]):
                da=sign*(a[i]-c)
                db=sign*(b[i]-c)
                if da>0.: out.append(a)
                if (da>0.)!=(db>0.):
                    t=da/(da-db)
                    out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
            return out
        def cells(i):
            values=[p[i] for p in poly]
            n=max(1,round((max(values)-min(values))*scale))
            return [min(values)+(max(values)-min(values))*f for f in seq(n)]
        for j,(a,b) in enumerate(pairs(cells(0))):
            strip=clip(clip(poly,0,1,a+.003),0,-1,b-.003)
            for k,(c,d) in enumerate(pairs(cells(1))):
                part=clip(clip(strip,1,1,c+.003),1,-1,d-.003)
                rim=[]
                for p in part:
                    if not rim or dist(p,rim[-1])>1e-5: rim.append(p)
                if len(rim)>1 and dist(rim[0],rim[-1])<1e-5: rim.pop()
                if len(rim)<3: continue
                x,z=[sum(arr)/len(rim) for arr in zip(*rim)]
                if abs(sum(u*t-v*r for (u,v),(r,t) in zip(rim,rim[1:]+rim[:1])))<1.e-5: continue
                y=h+sides[0].y
                m.skin('paving_alt' if (j+2*k)%4==1 else 'paving',
                       [[(x+(u-x)*f,level,z+(v-z)*f) for u,v in rim]
                        for level,f in [(y-.025,1.),(y-.004,1.),(y,.988)]])

    def fascia(self,sides,key,a,b,outer,inner,step):
        """Miter the block ends on the angle bisectors. Leave recessed joints."""
        m=self.m
        for s in sides:
            n=max(1,round(2*s.half/step))
            for i in range(n):
                def row(y,bevel):
                    rim=[]
                    for x,z in ((i,outer+bevel),(i+1,outer+bevel),(i+1,inner),(i,inner)):
                        u=(2*x/n-1)*(s.half-s.k*z)
                        if x not in (0,n): u+=(.003+bevel)*(-1 if x==i+1 else 1)
                        rim.append(s.p(u,y,-z))
                    return rim
                r=min(.008,(b-a)*.17)
                m.skin(key,[row(a,r),row(a+r,0.),row(b-r,0.),row(b,r)])

    def waist(self,s):
        h,r,m=self.H,self.recess,self.m
        low,high=.358*h,.672*h
        y=(low+high)/2
        half=(high-low)*.5
        edge=s.half-r*s.k
        w=min(.085,h*.06)
        limit=edge-w*.68
        if s.gate:
            lo=self.axis+self.cheek/2+.018
            spans=[(-limit,-lo),(lo,limit)]
        else: spans=[(-limit,limit)]
        for left,right in spans:
            if right-left<.14: continue
            n=max(1,round((right-left)/self.o['pitch']))
            pts=[left+(right-left)*t for t in seq(n)]
            for x in pts:
                s.block(m,'pilaster',x-w*.78,x+w*.78,low-.006,high+.006,-r-.025,-r+.28*r)
                for sign in (-1,1):
                    yc=y+sign*half*.866
                    s.block(m,'pilaster_cap',x-w,x+w,yc-half*.125,yc+half*.125,-r-.01,-r+.36*r,.005)
                if self.q==2 and half>.115:
                    field=Relief(m,s.p(x,y,-r+.28*r-.0006),s.t,Y,s.n,.01,True)
                    field.flower(0,0,w*.584,'waist_jewel')
            for a,b in pairs(pts):
                hw=(b-a)*.5-w-.011
                hh=half*.87
                if hw<.058: continue
                center=(a+b)*.5
                self.bays+=1
                field=Relief(m,s.p(center,y,-r-.001),s.t,Y,s.n,min(.023,hh*.174),self.q==2)
                bead=min(.044,hh*.225,hw*.18)
                field.border('waist_frame',hw,hh,min(.067,hh*.35,hw*.27),bead)
                if self.o['field'] and hw>.10 and hh>.043:
                    field.sprigs(hw-bead-.007,hh-bead-.005,self.o['field']==2)

    def lotus(self,s,upper,curve):
        """Rows of sculpted petals follow the actual rise of the ogee moulding."""
        h,r,m=self.H,self.recess,self.m
        end=s.half-s.k*.82*r
        n=max(3,round(2*end/max(.178,min(.286,.17*h))))
        width=2*end/n
        def radius(u):
            for (a,v),(b,w) in pairs(curve):
                if u<=b: return r*(v+(w-v)*(u-a)/(b-a))
            return r*curve[-1][1]
        for i in range(n):
            x=-end+(i+.5)*width
            if s.gate and abs(x)<self.axis+.10: continue
            self.leaves+=1
            rings=[]
            shape=[(-1.,-.16),(-.91,.31),(-.54,.81),(-.23,.90),(0.,.68),(.23,.90),(.54,.81),(.91,.31),(1.,-.16),(0.,-.38)]
            if self.q==1: shape=[shape[i] for i in (0,2,4,6,8,9)]
            for t,scale in [(.01,.23),(.16,.85),(.38,1.),(.59,.914),(.78,.613),(.91,.29),(.993,.042)]:
                level=(.792-.103*t if upper else .238+.103*t)
                lift=min(width*.14,.0215*h)*(.12+.88*sin(pi*t)**.64)
                rings.append([s.p(x+u*width*.478*scale,level*h,-radius(t)-.001+z*lift) for u,z in shape])
            m.skin('lotus_down' if upper else 'lotus_up',rings[::-1] if upper else rings)

    def pedestal(self,sides):
        h=self.H
        r=self.recess
        if not self.q:
            self.body(sides,'waist',[(0.,0.),(.21*h,0.),(.35*h,r),(.68*h,r),(.83*h,.0),(h,0.)])
            return
        def course(key,profile):
            self.body(sides,key,[(y*h,z*r) for y,z in profile])
        course('footing',[(0.,.09),(.013,0.),(.076,0.),(.087,.067)])
        course('foot_mould',[(.087,.06),(.102,.135),(.13,.23),(.146,.236),(.155,.105)])
        course('lower_bed',[(.155,.207),(.237,.207)])
        self.fascia(sides,'bottom_beam',.155*h,.222*h,.071*r,.32*r,1.18)
        course('string',[(.222,.101),(.228,.092),(.238,.164)])
        curve=[(0.,.176),(.16,.232),(.35,.429),(.55,.678),(.72,.825),(.90,.883),(1.,.889)]
        course('lower_ogee',[(.238+.103*t,z) for t,z in curve])
        course('waist',[(.341,.89),(.347,.833),(.357,.862),(.358,1.),(.672,1.),(.673,.853),(.683,.811),(.689,.889)])
        course('upper_ogee',[(.792-.103*t,z) for t,z in reversed(curve)])
        course('neck',[(.792,.17),(.805,.081),(.816,.088),(.823,.137)])
        course('upper_bed',[(.823,.186),(.918,.186)])
        self.fascia(sides,'top_beam',.823*h,.914*h,.092*r,.306*r,1.32)
        course('cap_lip',[(.914,.095),(.931,.024),(.943,.027)])
        self.fascia(sides,'coping',.943*h,h,0.,.227,1.17)
        for s in sides:
            self.waist(s)
            if self.o['petals']:
                for upper in (False,True): self.lotus(s,upper,curve)
        self.floor(sides)

    def ramp(self,s):
        """One sloped ceremonial slab between the two walks. Carving axes follow the true slope."""
        h,L,dh,w=self.H,self.length,self.dh,self.panel*.5
        a=self.run-.012
        b=L+.037
        top=h+.068
        foot=dh+.052
        m=self.m
        s.crossbar(m,'ramp',-w,w,[(0.,0.),(0.,top),(a,top),(b,foot),(b,0.)])
        if not self.q: return
        norm=hypot(b-a,top-foot)
        up=unit(sub(s.p(0.,top,a),s.p(0.,foot,b)))
        face=cross(s.t,up)
        center=s.p(0.,(top+foot)*.5,(a+b)*.5)
        for sign in (-1,1):
            x=sign*(w-.033)
            s.block(m,'ramp_edge',x-.032,x+.032,h-.025,top+.021,.002,a,.009)
            m.beam('ramp_edge',s.p(x,top,a),s.p(x,foot,b),.072,.061,.011,face)
        width=w-.086
        height=norm*.5-.036
        if min(width,height)<.063: return
        depth=min(.037,.082*width,.18*height)
        field=Relief(m,ma(center,face,-.0008),s.t,up,face,depth,self.q==2)
        rim=min(.054,.18*width,.22*height)
        field.border('ramp_frame',width,height,rim*1.37,rim)
        if self.q==2 and min(width,height)>.16:
            field.border('ramp_frame',width-1.11*rim,height-1.11*rim,.69*rim,.28*rim)
            for side in (-1,1):
                for end in (-1,1):
                    field.flower(side*(width-1.46*rim),end*(height-1.46*rim),.90*rim,'ramp_blossom')
        if not self.o['pattern']: return
        # The central flower and two mirrored S stems are laid out in metres on the sloping plane.
        field=Relief(m,ma(center,face,-.0006),up,mul(s.t,-1),face,depth,self.q==2)
        W=height-1.20*rim
        H=width-1.18*rim
        if min(W,H)<.04: return
        if W<H*1.32:
            field.medallion(0.,0.,min(W,H)*.88)
            return
        if self.o['pattern']==2:
            field.sprigs(W,H,True)
            return
        R=min(H*.81,W*.42)
        field.medallion(0.,0.,R)
        for side in (-1,1):
            def local(u,v): return (side*(.96*R+(W-.96*R)*u),side*H*v)
            def stroke(segments,thickness):
                line=[]
                for curve in segments:
                    count=16 if self.q==2 else 9
                    for j in range(int(bool(line)),count+1):
                        t=j/count
                        line.append(local(*[p*(1.-t)**3+3*q*t*(1.-t)**2+3*r*t*t*(1.-t)+s0*t**3
                                               for p,q,r,s0 in zip(*curve)]))
                field.stem(line,thickness,.29,'ramp_scroll')
            stroke([((0.,.088),(.167,.99),(.435,.68),(.59,-.18)),
                    ((.59,-.18),(.79,-1.23),(1.15,-.37),(.906,.14)),
                    ((.906,.14),(.786,.478),(.704,-.07),(.786,-.15))],min(.026,H*.081))
            stroke([((.031,.197),(.20,-1.034),(.51,-.916),(.416,-.187)),
                    ((.416,-.187),(.38,.15),(.234,-.172),(.313,-.322))],min(.018,H*.061))
            stroke([((.474,.205),(.588,.91),(.86,1.),(.962,.529))],min(.018,H*.054))
            for u,v,i,j,t in [(.106,.388,.358,.865,.07),(.263,.385,.421,-.015,-.055),
                                  (.582,-.21,.449,-.77,.07),(.652,-.447,.895,-.78,-.039),
                                  (.791,.708,.563,.494,.047),(.102,-.16,.042,-.86,.047)]:
                field.leaf(local(u,v),local(i,j),min(.067,H*.156),t*min(1.,H/.39),1.11,'ramp_leaf')
            if W>2.14*H: field.flower(*local(.622,.366),min(.11,H*.255),'ramp_blossom')

    def flank(self,s,sign):
        """Cut each stone independently against the exact pitch line below the stair coping."""
        h,L,u,dh=self.H,self.length,self.run,self.dh
        x=(self.axis+self.cheek*.5)*sign
        slope=dh/u
        m=self.m
        def slab(key,xy,depth):
            a,b=sorted((x-sign*.026,x+sign*depth))
            s.crossbar(m,key,a,b,xy)
        trim=min(.084,dh*.52)
        foot=min(h*.146,.137)
        slab('flank_base',[(.002,.0),(.002,foot*.78),(.022,foot),
                           (L-.068,foot),(L-.068,0.)],.047)
        slab('flank_trim',[(0.,h-trim),(.0,h+.045),(u,h+.045),(L,dh+.045),
                           (L,dh-trim),(u,h-trim)],.025)
        ceiling=h-trim-.004
        count=max(1,round((ceiling-foot)/.294))
        pitch=L/max(1,round(L/.685))
        for j in range(count):
            low=foot+(ceiling-foot)*j/count+.004
            high=foot+(ceiling-foot)*(j+1)/count-.004
            for i in range(ceil(L/pitch)+1):
                left=(i-.5*(j%2))*pitch
                a=max(.0,left)+.004
                b=min(L-.072,left+pitch)-.004
                if b-a<.02 or ceiling+(u-a)*slope<=low+.001: continue
                # Clockwise in the (out, height) plane. Clip both corners sharing the slope.
                loop=[(a,low),(a,high),(b,high),(b,low)]
                poly=[]
                for p,q in zip(loop,loop[1:]+loop[:1]):
                    dp=ceiling+(u-p[0])*slope-p[1]
                    dq=ceiling+(u-q[0])*slope-q[1]
                    if dp>0.: poly.append(p)
                    if (dp>0.)!=(dq>0.):
                        t=dp/(dp-dq)
                        poly.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
                rim=[p for p,q in zip(poly,poly[1:]+poly[:1]) if dist(p,q)>1.e-5]
                if len(rim)>=3: slab('flank_block',rim,.012+.0015*((i+3*j)%4))

    def flight(self,s):
        w=self.width*.5
        h,L,u,dh=self.H,self.length,self.run,self.dh
        m=self.m
        if self.part==5:
            s.crossbar(m,'walk',-w,w,[(0.,0.),(0.,h),(u,h),(L+u,0.)])
            return
        if self.panel: self.ramp(s)
        if self.part==4: return
        walks=[(-w,-self.panel*.5),(self.panel*.5,w)] if self.panel else [(-w,w)]
        behind=-self.recess-.012 if self.has_base else 0.
        thickness=min(.071,.416*dh)
        for left,right in walks:
            support=[(behind,0.)]
            for j in range(self.count):
                y=h-j*dh-thickness+.002
                support.extend([(j*u if j else behind,y),((j+1)*u-.023,y)])
            support.append((L-.023,0.))
            s.crossbar(m,'step_core',left,right,support)
            n=max(1,round((right-left)/1.34)) if self.q else 1
            for j in range(self.count):
                y=h-j*dh
                for k in range(n):
                    x0=left+(right-left)*k/n
                    x1=left+(right-left)*(k+1)/n
                    s.block(m,'tread',x0+.0017,x1-.0017,y-thickness,y,
                            j*u-.021 if j else -.002,(j+1)*u+.003,.009 if self.q else 0.)
                if self.o['ribs'] and self.q:
                    s.block(m,'nosing',left+.01,right-.01,y-thickness-.013,y-thickness+.005,
                            (j+1)*u-.029,(j+1)*u-.008,.004)
        for sign in (-1,1):
            x=sign*self.axis
            r=self.cheek*.5
            start=-.005
            s.crossbar(m,'cheek',x-r,x+r,[(behind,0.),(behind,h-.066),(start,h+.047),
                         (u,h+.047),(L,dh+.047),(L+.058,dh+.047),(L+.058,0.)])
            s.crossbar(m,'cheek_lid',x-r-.013,x+r+.013,[(start,h+.044),(start,h+.104),
                         (u,h+.104),(L,dh+.104),(L+.046,dh+.104),(L+.046,dh+.044),(L,dh+.044),(u,h+.044)])
            if self.q:
                if self.o['masonry']: self.flank(s,sign)
                e=x+sign*r
                m.beam('cheek_bead',s.p(e,h+.004,u),s.p(e,dh+.004,L),.027,.041,.008)
            s.block(m,'shoe',x-r-.024,x+r+.024,0.,dh+.101,L-.125,L+.099,.013)
            if self.o['drums'] and (self.o['rails'] or self.part==3):
                # Level stone under each terminal drum, reaching the same ground as the stair.
                ext=.47*self.w+.477*self.o['height']+.052
                s.block(m,'drum_step',x-r-.029,x+r+.029,0.,.039,L+.088,L+ext,.008)

    def rails(self):
        ro=defaults()
        for key in ('detail','height','spacing','postwidth','head','panel','carved'): ro[key]=self.o[key]
        ro.update(enddrums=self.o['drums'],mode=5,postwidth=self.w)
        deck=self
        class Surround(Rail):
            def plan(inner,paths,info):
                for sides in deck.floors:
                    for s in sides:
                        y=deck.H
                        half=s.half-s.k*deck.inset
                        def rim(x): return s.p(x,y,-deck.inset)
                        if s.gate:
                            inner.line(rim(-half),rim(-deck.axis))
                            inner.line(rim(deck.axis),rim(half))
                            inner.gates+=1
                        else: inner.line(rim(-half),rim(half))
                for s in deck.flights:
                    inner.flight_count+=1
                    for sign in (-1,1):
                        x=sign*deck.axis
                        a=s.p(x,deck.H,deck.run-.018)
                        b=s.p(x,deck.dh,deck.length-.018)
                        def segment(p,q,rise,drop,fixed=False):
                            if sign==1: p,q,rise,drop=q,p,drop,rise
                            inner.line(p,q,int(fixed),True,(rise,drop),fixed)
                        if deck.has_base:
                            segment(s.p(x,deck.H,-deck.inset),a,0.,.101,True)
                        if deck.link and deck.link['join']:
                            anchor=s.p(x,deck.H,-deck.link['pad'])
                            segment(anchor,a,0.,.101,True)
                            # The bridge supplies the first post, even after resizing.
                            inner.posts.pop(station(anchor))
                        segment(a,b,.101,.101)
                        if ro['enddrums']: inner.drum(b,s.n,deck.dh-.035)
        rail=Surround(ro)
        combine(self.m,rail.build(),'rail_')
        self.rstats=rail.statistics()

    def build(self):
        if self.part in (0,1,5):
            for sides in self.floors:
                if self.part==5: self.body(sides,'walk',[(0.,0.),(self.H,0.)])
                else: self.pedestal(sides)
        if self.part in (0,2,4,5):
            for side in self.flights: self.flight(side)
        if self.part==3 or self.part==0 and self.o['rails']: self.rails()
        if self.shift: self.m.points=[(x,y+self.shift,z) for x,y,z in self.m.points]
        if not self.m.points: raise ValueError('当前设置没有可输出的构件。')
        return self.m
    def stats(self):
        return dict(stone_tiers=len(self.floors),stone_sides=self.F,stone_top=self.y0+self.H*self.L+self.shift,
                    stone_base=self.y0+self.shift,stone_flights=len(self.flights),stone_steps=self.count if self.flights else 0,
                    stone_riser=self.dh if self.flights else 0.,stone_run=float(self.length),
                    stone_opening=self.width if self.flights else 0.,stone_ramp_width=float(self.panel),
                    stone_fields=self.bays,stone_petals=self.leaves,**self.rstats)
