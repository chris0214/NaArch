"""Independent wood bridge, roofed bridge and paifang models. Metres, Y up."""
from math import sin, cos, pi, ceil, sqrt
from types import SimpleNamespace as NS
if 'roof' not in globals():
    import roof
    import corridor

Mesh, X, Y, Z = roof.Mesh, roof.X, roof.Y, roof.Z
mul, add, ma, sub, cross, box, seq = roof.mul, roof.add, roof.ma, roof.sub, roof.cross, roof.box, roof.seq
WOOD, COVER, GATE = 'NaWoodBridge', 'NaCoveredBridge', 'NaPaifang'
LABELS = {WOOD:'木桥', COVER:'廊桥', GATE:'牌坊'}
SECTIONS = {WOOD:('all','deck','truss','bank','rail','walk'),
            COVER:('all','deck','truss','bank','rail','frame','roof','walk'),
            GATE:('all','foot','column','frame','plaque','roof')}
def params(kind):
    gate, cover = kind==GATE, kind==COVER
    common=[
        ('quality','建模精度',1,('轮廓','标准','精雕')),
        ('scheme','配色',2 if gate else 0,('青瓦朱漆','黛瓦栗木','金瓦朱漆','素模','青石白玉') if gate else ('青瓦朱漆','黛瓦栗木','金瓦朱漆','素模')),
        ('gild','金饰与细部纹样',True),
    ]
    output=[('elevate','整体升降（米）',0.,-30.,30.),('unwrap','平铺 UV',True)]
    if gate:
        return [('开间与形制',[
            ('opening','牌坊开间',1,('一间二柱','三间四柱','五间六柱')),
            ('shape','上部样式',0,('楼顶式','冲天式')),
            ('center','明间柱距（米）',5.2,3.4,7.5),
            ('flank','次间柱距（米）',3.1,2.25,4.15,'{ opening == 0 }'),
            ('clear','明间梁底高（米）',4.12,3.2,5.65),
            ('stepdown','次间梁底降低（米）',1.15,.45,1.76,'{ opening == 0 }'),
            ('columnwidth','柱宽（米）',.476,.32,.65),
            ('drums','两面抱鼓石',True),
            ('extra','明间加腰檐',True,'{ shape == 1 }')]),
            ('匾额与装饰',[
            ('plaque','双面匾额',True),
            ('titletext','匾额题字','山高水长','{ plaque == 0 }'),
            ('reverse','从右向左读',True,'{ plaque == 0 }'),
            ('fontfile','题字字体文件','C:/Windows/Fonts/simkai.ttf','{ plaque == 0 }'),
            ('fret','透雕花板',True)]+common),
            ('檐楼与输出',[
            ('lift','翼角起翘（米）',.364,.08,.6,'{ shape == 1 }'),
            ('tile','铺设瓦件',True,'{ shape == 1 }'),
            ('pick','输出构件',0,('完整牌坊','柱础与抱鼓','立柱与柱头','额枋与斗拱','双面匾额','檐楼瓦顶')),
            ('explode','檐楼抬起查看（米）',0.,0.,3.,'{ shape == 1 }')]+output)]
    spans=[('length','桥面全长（米）',19.2 if cover else 14.4,7.,36.),
           ('width','桥面总宽（米）',3.94 if cover else 2.86,2.85 if cover else 1.65,5.6),
           ('support','桥下做法',0,('叠梁木拱','排桩平梁')),
           ('spans','目标跨数',2 if cover else 1,1,6),
           ('drop','桥头至基底深（米）',3.18 if cover else 2.42,1.6,6.),
           ('arch','木拱下沉（米）',1.61 if cover else 1.14,.4,3.9,'{ support == 1 }'),
           ('abutments','生成两端石台',True)]
    if not cover:
        spans.insert(2,('rise','桥面拱高（米）',1.46,0.,3.5))
    deck=[('plank','目标板宽（米）',.237,.15,.38),
          ('pins','铺板钉头',True),
          ('railheight','扶手高（米）',1.02,.8,1.32)]
    if cover:
        deck.extend([('bay','目标柱距（米）',2.62,2.,3.8),
                     ('left','左侧（沿正 X）',2,('敞开','长凳','回纹坐凳','直棂栏杆')),
                     ('right','右侧（沿正 X）',2,('敞开','长凳','回纹坐凳','直棂栏杆')),
                     ('bench','坐面高（米）',.477,.38,.55)])
    else:
        deck.extend([('space','目标望柱间距（米）',1.74,1.25,2.68),
                     ('pattern','栏心做法',0,('套方回纹','交菱','直棂','敞开')),
                     ('cap','柱头样式',0,('莲苞','覆斗'))])
    tabs=[('桥跨与支承',spans),('铺板与栏杆',deck)]
    if cover:
        tabs.append(('廊架与瓦顶',[
            ('post','廊柱净高（米）',2.46,2.1,3.6),
            ('overhang','出檐（米）',.94,.64,1.3),
            ('height','屋面举高（米）',.97,.55,1.51),
            ('lift','檐角起翘（米）',.48,.0,.78),
            ('pitch','瓦垄间距（米）',.204,.175,.295),
            ('brackets','柱头斗拱',True),
            ('tile','铺设瓦件',True),
            ('explode','屋顶抬起查看（米）',0.,0.,3.5)]))
    else:
        common[1]=('scheme','配色',0,('朱漆描金','本色栗木','朱漆青绿','素模'))
    pieces=('完整廊桥' if cover else '完整木桥','桥面铺板','木拱与梁架','桥台与中墩','栏杆与坐凳')+(('廊柱与斗拱','廊顶与山花') if cover else ())+('行走碰撞面',)
    tabs.append(('细节与输出',common+[('pick','输出构件',0,pieces)]+output))
    return tabs
def defaults(kind):
    return {k:v for _,items in params(kind) for k,_,v,*_ in items}

def block(m,key,x,y,z,w,h,d,r=.008):
    m.beam(key,(x-w*.5,y,z),(x+w*.5,y,z),d,h,r)
def post(m,key,x,z,lo,hi,w,d=None,r=.008):
    m.beam(key,(x,lo,z),(x,hi,z),w,d or w,r,Z)
def band(m,key,x,z,y,profile):
    m.skin(key,[[(x-a,y+h,z+b) for a,b in box(w/2,d/2,r)] for h,w,d,r in profile])
def trim(m,key,x,y,z,w,h,t,d):
    for s in (-1,1):
        block(m,key,x,y+s*(h-t)/2,z,w,t,d,t*.18)
        post(m,key,x+s*(w-t)/2,z,y-h/2+t,y+h/2-t,t,d,t*.18)
class Assembly:
    def __init__(self,kind,o):
        self.kind=kind
        self.o=o
        self.fast=o['quality']==0
        self.fine=o['quality']==2
        self.gilt=o['gild'] and not self.fast
        self.only=SECTIONS[kind][o['pick']]
        self.parts=[]
        self.stats={}
    def want(self,*keys):
        return self.only=='all' or self.only in keys
    def part(self,key,span=0,bay=0,side=0,m=None):
        m=m or Mesh()
        if self.want(key): self.parts.append((span,key,bay,side,m))
        return m
    def finish(self):
        lift=self.o['elevate']
        self.parts=[p for p in self.parts if p[-1].points]
        if not self.parts:
            raise ValueError('当前做法没有所选构件，请检查构件开关，或将输出切回完整模型。')
        for _,section,_,_,m in self.parts:
            y=lift+(self.o.get('explode',0.) if section=='roof' else 0.)
            if y: m.points=[(a,b+y,c) for a,b,c in m.points]
        return self.parts
    def data(self):
        return dict(self.stats,model_type=self.kind,model_part=self.only,base_level=self.o['elevate'])

class Bridge(Assembly):
    def __init__(self,kind,o):
        super().__init__(kind,o)
        self.h=o['length']/2
        self.b=o['width']/2
        self.cover=kind==COVER
        self.rise=min(o.get('rise',0.),.215*self.h)
        self.count=min(o['spans'],max(1,int((2*self.h-.92)/3.6)))
        self.s=(2*self.h-.92)/self.count
        self.starts=[(i-self.count/2)*self.s for i in range(self.count+1)]
        self.drop=o['drop']
        self.sag=min(o['arch'],self.drop-1.35,self.s*.285) if not o['support'] else 0.
        self.n=max(3,round(2*self.b/.74)+1)
        self.z=[(2*t-1)*(self.b-.265) for t in seq(self.n-1)]
        self.planks=round(2*self.h/o['plank'])
        self.stations=max(4,2*round(self.s/2.56))
        self.stats=dict(bridge_spans=self.count,bridge_span=self.s,bridge_rise=self.rise,bridge_sag=self.sag,
                        bridge_planks=self.planks,bridge_width=2*self.b,bridge_bearers=self.count*self.stations+1,
                        bridge_start=(-self.h,o['elevate'],0.),bridge_end=(self.h,o['elevate'],0.))
    def y(self,x): return self.rise*(1-(x/self.h)**2)
    def build(self):
        if self.only=='walk':
            m=self.part('walk')
            n=max(32,self.planks) if self.rise else 1
            for i in range(n+1):
                x=-self.h+2*self.h*i/n
                m.points.extend([(x,self.y(x),z) for z in (-self.b,self.b)])
                k=2*i
                if i: m.groups['walk'].append((k-2,k-1,k+1,k))
            return self.finish()
        if self.want('deck'): self.deck()
        if self.want('truss','bank'): self.under()
        if self.cover and self.want('frame','rail','roof'): self.hall()
        elif not self.cover and self.want('rail') and self.o['pattern']!=3: self.rails()
        return self.finish()
    def deck(self):
        pitch=self.h*2/self.planks
        gap=.003
        for i in range(self.planks):
            m=self.part('deck',bay=i+1)
            x=(i+.5)*pitch-self.h
            # The board's two ends follow the same height function as the proxy.
            ring=box(pitch/2-gap,.047,.007 if not self.fast else 0.)
            key=('board','board_warm','board','board_dark','board','board_warm','board')[i%7]
            m.skin(key,[[(x+dx,self.y(x+dx)+dy-.047,z) for dx,dy in ring] for z in (-self.b,self.b)])
            if not self.fast and self.o['pins']:
                for z in (self.z[0],self.z[-1]):
                    for u in ((-.24,.24) if self.fine else (0.,)):
                        t=x+u*pitch
                        m.turn('iron',(t,self.y(t)-.007,z),Y,[(0.,.015),(.009,.015),(.011,.009)],8)
    def under(self):
        o=self.o
        m=self.part('truss')
        edges=list(seq(2*self.stations*self.count))
        for z in self.z:
            path=[(x,self.y(x)-.212,z) for x in ((2*v-1)*self.h for v in edges)]
            m.sweep('joist',path,box(.106,.119,.008),plumb=True)
        for side in (-1,1):
            z=side*(self.b-.064)
            for key,dy,w,h in [('sill',-.165,.126,.151),('rim',-.254,.119,.034)]:
                path=[(x,self.y(x)+dy,z) for x in ((2*v-1)*self.h for v in edges)]
                m.sweep(key,path,box(w/2,h/2,.007),plumb=True)
        for i,x in enumerate(self.starts):
            end=i in (0,self.count)
            if not end or o['abutments']: self.pier(i,x,end)
        for i,x0 in enumerate(self.starts[:-1],1):
            m=self.part('truss',i)
            cuts=[x0+self.s*t for t in seq(self.stations)]
            for j,x in enumerate(cuts):
                if i>1 and not j: continue
                y=self.y(x)-.442
                m.beam('tie',(x,y,-self.b-.135),(x,y,self.b+.135),.208,.224,.011)
                if not self.fast:
                    for side in (-1,1):
                        z=side*(self.b+.08)
                        block(m,'iron',x,y,z,.226,.239,.051)
                        m.turn('bolt',(x,y,side*(self.b+.134)),mul(Z,side),[(0.,.044),(.014,.046),(.03,.036)],8)
            if self.sag: self.arch(m,x0,cuts)
            else: self.flat(m,x0)
    def pier(self,i,x,end):
        # Both springers of neighbouring spans sit on one shared cap.
        m=self.part('bank',i+1)
        top=self.y(x)-(.917+self.sag if self.sag else .552)
        bottom=-self.drop
        if not end and not self.sag:
            for z in self.z:
                m.turn('pile',(x,bottom,z),Y,[(0.,.158),(top-bottom-.278,.142)],12 if self.fast else 20)
                for base in (bottom+.088,top-.345):
                    m.turn('iron',(x,base,z),Y,[(0.,.164),(.077,.164)],12)
            m.beam('tie',(x,top-.14,-self.b),(x,top-.14,self.b),.42,.282,.009)
            for s in (-1,1):
                for j in (-1,1):
                    m.beam('web',(x+j*.184,bottom+.18,s*self.z[0]),(x+j*.184,top-.254,0.),.137,.145,.007)
            return
        w=.9 if end else 1.06
        d=self.b*2+.43
        band(m,'coping',x,0.,top,[(-.178,w-.12,d-.12,.066),(-.112,w,d,.09),(-.028,w,d,.09),(0.,w-.048,d-.048,.077)])
        band(m,'foundation',x,0.,bottom,[(0.,w+.016,d+.09,.09),(.086,w+.016,d+.09,.09),(.124,w-.104,d-.024,.061)])
        a,b=bottom+.122,top-.176
        rows=max(1,round((b-a)/.287))
        for j in range(rows):
            n=round(d/.94)+j%2
            depth=(d-.19)/n
            for k in range(n):
                z=(k+.5-n/2)*depth
                block(m,'ashlar' if (k+j)%3 else 'ashlar_alt',x,a+(b-a)*(j+.5)/rows,z,w-.165,(b-a)/rows-.004,depth-.005,.009)
        if self.sag:
            for z in self.z:
                post(m,'prop',x,z,top,self.y(x)-.552,.282,.272)
                block(m,'sole',x,top+.046,z,.683,.103,.322)
                if not self.fast:
                    block(m,'iron',x,self.y(x)-.674,z,.295,.081,.285)
    def arch(self,m,x0,cuts):
        # Chorded upper and lower ribbons share vertical cuts, even on a slope.
        def rib(x):
            return self.y(x)-.671-self.sag*((x-x0)*2/self.s-1)**2
        end=x0+self.s
        for z in self.z:
            for key,y,t,w in [('rib',0.,.235,.254),('rib_dark',-.182,.129,.242)]:
                m.sweep(key,[(x,rib(x)+y,z) for x in cuts],box(w/2,t/2,.012),plumb=True)
            for j,x in enumerate(cuts[1:-1],1):
                lo,hi=rib(x)+.108,self.y(x)-.548
                if hi-lo>.042: post(m,'prop',x,z,lo,hi,.163,.186)
                if x<end-self.s*.5: neighbor=cuts[j+1]
                else: neighbor=cuts[j-1]
                if hi-lo>.28:
                    m.beam('web',(x,lo,z),(neighbor,self.y(neighbor)-.57,z),.124,.131,.008)
                if not self.fast:
                    block(m,'iron',x,rib(x)-.069,z,.098,.385,.266)
                    if z in (self.z[0],self.z[-1]):
                        s=1 if z>0 else -1
                        m.turn('bolt',(x,rib(x)-.05,z+s*.127),mul(Z,s),[(0.,.032),(.022,.026)],8)
        for j,(x,q) in enumerate(zip(cuts,cuts[1:])):
            a,b=self.z[0],self.z[-1]
            if j%2: a,b=b,a
            m.beam('web',(x,rib(x)-.161,a),(q,rib(q)-.161,b),.106,.118,.01)
            if j: m.beam('tie',(x,rib(x)-.148,a),(x,rib(x)-.148,b),.14,.151,.008)
    def flat(self,m,x0):
        for z in self.z:
            for x,sg in ((x0,1),(x0+self.s,-1)):
                reach=min(self.s*.32,(self.y(x)+self.drop-.81)*1.31,2.3)
                m.beam('web',(x,self.y(x)-.65-reach*.57,z),
                       (x+sg*reach,self.y(x+sg*reach)-.288,z),.169,.182,.013)
    def hall(self):
        o=self.o
        p=corridor.defaults()
        p.update({k:o[k] for k in ('quality','scheme','gild','left','right','bay','post','overhang','height','lift','pitch','tile','brackets','bench')})
        p.update(path=0,length=2*self.h-.92,width=2*self.b-.84,rail=o['railheight'],foot=2,diameter=.257,gable=.782,explode=0.)
        p['pick']={'all':0,'roof':1,'frame':2,'rail':3}[self.only]
        c=corridor.Corridor(p)
        c.span=c.spans[0]
        if self.want('roof'): c.canopy(c.span)
        if self.want('frame','rail'): c.frame(c.span)
        for i,key,bay,s,m in c.parts:
            self.part('rail' if key=='seat' else key,i,bay,s,m)
        self.stats.update(bridge_bays=c.bays,bridge_columns=c.posts,bridge_tiles=c.tiles,bridge_eave=c.eave)
    def rails(self):
        o=self.o
        h=o['railheight']
        count=max(3,round((2*self.h-.45)/o['space']))
        starts=[(2*v-1)*(self.h-.225) for v in seq(count)]
        self.stats.update(bridge_rail_bays=count)
        for side in (-1,1):
            z=side*(self.b-.163)
            for j,x in enumerate(starts):
                m=self.part('rail',bay=j+1,side=side)
                y=self.y(x)
                end=j in (0,count)
                w=.202 if end else .152
                top=y+h+(.213 if end else .096)
                post(m,'column',x,z,y-.044,top,w,w,.015)
                band(m,'rail_cap',x,z,y-.033,[(-.036,w+.08,w+.08,.027),(.113,w+.08,w+.08,.027),
                      (.141,w+.043,w+.043,.013),(.185,w+.041,w+.041,.013)])
                band(m,'rail_cap',x,z,top-.024,[(0,w+.012,w+.012,.015),(.05,w+.074,w+.074,.021),
                     (.076,w+.074,w+.074,.018),(.11,w-.012,w-.012,.018)])
                if o['cap']==0:
                    m.turn('knop',(x,top+.078,z),Y,[(a*w,b*w) for a,b in [(0,.37),(.23,.47),(.31,.32),(.49,.36),(.73,.47),(.94,.38),(1.13,.19),(1.37,.041)]],12 if self.fast else 24)
                if not self.fast:
                    for a in (y+.149,top-.028):
                        block(m,'gold',x,a,z,w+.048,.021,w+.048,.004)
                    m.turn('bolt',(x,y+h-.026,z+side*w/2),mul(Z,side),[(-.01,.039),(.017,.037),(.026,.023)],10)
            for j,(a,b) in enumerate(zip(starts,starts[1:]),1):
                m=self.part('rail',bay=j,side=side)
                for key,y,w,d in [('rail_cap',h,.137,.101),('rim',h-.081,.104,.036),('sill',.18,.123,.102),('rail_cap',h-.236,.073,.054)]:
                    m.sweep(key,[(x,self.y(x)+y,z) for x in (a+(b-a)*v for v in seq(8))],box(w*.5,d*.5,.009),plumb=True)
                n=max(2,round((b-a)/.536))
                for k in range(n):
                    l=a+(b-a)*k/n
                    r=l+(b-a)/n
                    if k: post(m,'column',l,z,self.y(l)+.204,self.y(l)+h,.053,.065,.006)
                    panel=Mesh()
                    ornament(panel,(r-l)*.5,(h-.041)*.5,0.,r-l-.047,h-.478,o['pattern'],self.fast,self.gilt)
                    panel.points=[(l+x,self.y(l+x)+y,z+q) for x,y,q in panel.points]
                    self.part('rail',bay=j,side=side,m=panel)
def ornament(m,x,y,z,w,h,pattern,fast,gilt):
    t=min(.033,w*.092,h*.112)
    if pattern==2:
        for f in (-.24,.24): post(m,'baluster',x+w*f,z,y-h/2-.025,y+h/2+.025,t*1.18,.041,.004)
        return
    if pattern==1 or fast:
        for s in (-1,1):
            m.beam('lattice',(x-w*.5,y-s*h*.5,z+s*.014),(x+w*.5,y+s*h*.5,z+s*.014),.033,t,.004)
    else:
        k=min(w,h)*.524
        trim(m,'lattice',x,y,z,k,k,t,.043)
        for s in (-1,1):
            xx=x+s*(w*.5-t*.54)
            post(m,'baluster',xx,z,y-h*.5-.016,y+h*.5+.016,t,.044,.004)
            block(m,'lattice',x+s*(k+w)*.25,y,z,(w-k)*.5,t,.043,.003)
            post(m,'lattice',x,z,y+s*k*.49,y+s*(h*.5+.016),t,.044,.004)
        if gilt:
            for s in (-1,1):
                trim(m,'gold',x,y,z+s*.022,k-.018,k-.018,.008,.006)
    if gilt and pattern==1: m.turn('gold',(x,y,z),Z,[(-.045,.032),(-.033,.047),(.033,.047),(.045,.032)],12)

class Paifang(Assembly):
    def __init__(self,kind,o,textmesh=None):
        super().__init__(kind,o)
        self.glyphs=textmesh
        self.n=o['opening']
        self.w=o['columnwidth']
        self.roofed=o['shape']==0
        self.extra=self.roofed and o['extra']
        half=[o['center']/2]
        for i in range(self.n): half.append(half[-1]+o['flank']*(1-.11*i))
        self.x=[-v for v in reversed(half)]+half
        self.clear=[max(2.37,o['clear']-(o['stepdown']+.44*(abs(i)-1) if i else 0.)) for i in range(-self.n,self.n+1)]
        # The side crowns step down far enough for adjacent hip ridges to clear.
        self.tops=[o['clear']+(2.99 if self.extra else 2.04)]
        if self.n: self.tops.append(self.clear[self.n+1]+(1.37 if self.roofed else 1.58))
        if self.n==2:
            self.tops.append(self.clear[-1]+1.126)
            self.tops[1]=max(self.tops[1],self.tops[2]+(1.29 if self.roofed else .74))
        if self.n:
            # Keep the lowest point on the upper canopy above the highest
            # ridge on the two subsidiary bays, including crest-end ornaments.
            gap=(3.652 if self.extra else 1.575) if self.roofed else .84
            self.tops[0]=max(self.tops[0],self.tops[1]+gap)
        self.stats=dict(gate_openings=2*self.n+1,gate_columns=len(self.x),
                        gate_width=self.x[-1]*2+self.w,gate_lintel_height=o['clear'],
                        gate_roofs=(2*self.n+1+int(self.extra)) if self.roofed else 0,
                        gate_inscription=o['titletext'].strip() if o['plaque'] else '')
    def build(self):
        for i,x in enumerate(self.x):
            level=max(0,i-self.n-1,self.n-i)
            if self.want('foot'): self.foot(i+1,x)
            if self.want('column'): self.column(i+1,x,self.tops[level])
        for i,(l,r) in enumerate(zip(self.x,self.x[1:])):
            j=abs(i-self.n)
            low,top=self.clear[i],self.tops[j]
            if self.want('frame','plaque'): self.bay(i+1,l,r,low,top,j)
            if self.roofed and self.want('roof','frame'):
                self.crown(i+1,l,r,top,j)
                if not j and self.extra: self.awning(i+1,l,r,top-1.94)
        return self.finish()
    def foot(self,i,x):
        m=self.part('foot',bay=i)
        w=self.w
        a=w+.31
        d=2.1 if self.o['drums'] else a+.14
        band(m,'coping',x,0.,0.,[(0,a+.064,d,.076),(.146,a+.064,d,.076),(.195,a,d-.05,.067),
             (.218,a-.08,d-.152,.045),(.283,a-.08,d-.152,.045),(.324,a-.12,d-.196,.03)])
        band(m,'plinth',x,0.,.311,[(0,w+.184,w+.25,.038),(.119,w+.184,w+.25,.03),
             (.163,w+.12,w+.17,.03),(.93,w+.12,w+.17,.03),(1.008,w+.204,w+.246,.038),
             (1.115,w+.204,w+.246,.038),(1.162,w+.113,w+.14,.034)])
        for s in (-1,1):
            if not self.fast:
                post(m,'stone_rim',x+s*(w*.5+.063),0.,.615,1.132,.027,w-.086,.008)
            if not self.o['drums']: continue
            z=s*.615
            block(m,'stone_rim',x,.413,z,w+.054,.194,.651,.03)
            block(m,'drum',x,.546,z,w,.116,.595,.025)
            rad=.318
            m.turn('drum',(x,.882,z),X,[(w*t,rad*u) for t,u in
                      [(-.526,.87),(-.482,1),(-.403,1),(-.335,.942),(.335,.942),(.403,1),(.482,1),(.526,.87)]],16 if self.fast else 40)
            if self.fast: continue
            for q in (-1,1):
                p=(x+q*w*.521,.882,z)
                m.turn('stone_rim',p,mul(X,q),[(-.008,.243),(.009,.227),(.017,.211)],32)
                m.turn('plinth',p,mul(X,q),[(.017,.076),(.045,.062),(.053,.035)],16)
                count=12 if self.fine else 8
                for k in range(count):
                    a=k*pi*2/count
                    direction=(0.,sin(a),cos(a))
                    t=cross(X,direction)
                    m.oval('petal',ma(ma(p,direction,.139),X,.017*q),direction,t,X,.065,.046,.025,9,5)
                if self.fine:
                    for k in range(24):
                        a=k*pi/12
                        m.ball('stone_rim',(p[0],p[1]+sin(a)*.256,z+cos(a)*.256),.014,n=7,k=4)
    def column(self,i,x,h):
        m=self.part('column',bay=i)
        w=self.w
        end=h if self.roofed else h+.998
        post(m,'column',x,0.,1.446,end,w,w,.032)
        for y in (1.507,h-.176):
            for k,d,thick in [('collar',0.,.106),('gold',.062,.021)]:
                block(m,k,x,y+d,0.,w+.048,thick,w+.048,.008)
        if not self.roofed:
            band(m,'neck',x,0.,end-.21,[(0,w+.04,w+.04,.018),(.114,w+.04,w+.04,.018),
                 (.196,w+.2,w+.2,.033),(.28,w+.2,w+.2,.033),(.344,w+.045,w+.045,.022)])
            m.turn('knop',(x,end+.13,0.),Y,[(a*w,b*w) for a,b in [(0,.47),(.14,.478),(.25,.324),(.5,.405),(.76,.357),(1.1,.067)]],8)
    def bay(self,i,l,r,y,top,j):
        o=self.o
        m=self.part('frame',bay=i)
        x,w=(l+r)*.5,r-l
        open_width=w-self.w
        depth=self.w*.811
        # Lower lintel, pierced course and upper decorated frieze.
        mid=y+min(.602 if j else .755,(top-y)*.614)
        for yy,h in ((y+.143,.286),(mid,.163),(top-.137,.274)):
            block(m,'lintel',x,yy,0.,w+.058,h,depth,.018)
            for s in (-1,1):
                z=s*depth*.5
                block(m,'tie_plate',x,yy,z,open_width+.028,h*.805,.052,.007)
                if self.gilt: trim(m,'gold',x,yy,z+s*.029,open_width-.089,h*.555,.013,.014)
        face=NS(t=X,n=Z)
        pavilion=roof.Pavilion.__new__(roof.Pavilion)
        pavilion.__dict__.update(m=m,r=NS(fine=self.fine),head=y,d=self.w,
                                o=dict(postheight=y,gilding=o['gild']))
        pavilion.braces(face,(l,0.,0.),w)
        low=y+.276
        high=mid-.068
        if high-low>.089:
            if o['fret']:
                n=max(3,round(open_width/.408))
                for k in range(n):
                    ornament(m,l+self.w/2+(k+.5)*open_width/n,(low+high)/2,0.,
                             open_width/n,high-low,0 if not j else 1,self.fast,self.gilt)
            else: block(m,'tie_panel',x,(low+high)/2,0.,open_width+.04,high-low,.149)
        base=mid+.074
        if not j and self.extra:
            soffit=top-2.203
            if soffit-base>.168 and o['fret']:
                n=max(5,round(open_width/.313))
                for k in range(n):
                    ornament(m,l+self.w/2+(k+.5)*open_width/n,(base+soffit)/2,0.,
                             open_width/n,soffit-base,1,self.fast,self.gilt)
            elif soffit>base: block(m,'tie_panel',x,(base+soffit)/2,0.,open_width+.04,soffit-base,.149)
            base=max(base,soffit-.013)
            block(m,'lintel',x,base+.057,0.,w,.145,depth+.02)
            for s in (-1,1):
                block(m,'tie_plate',x,base+.084,s*(depth/2+.038),open_width,.122,.087)
        if base<top-.266:
            block(m,'gable',x,(base+top-.262)*.5,0.,open_width+.058,top-.262-base,.225)
        bottom=top-1.224 if self.extra and not j else base
        height=top-.271-bottom
        if height<=.052: return
        for s in (-1,1):
            z=s*.13
            block(m,'neck',x,bottom+height/2,z,open_width+.008,height,.064,.01)
            if height>.211:
                trim(m,'tie_plate',x,bottom+height/2,z+s*.043,open_width-.04,height-.04,.055,.048)
                if self.gilt: trim(m,'gold',x,bottom+height/2,z+s*.07,open_width-.14,height-.124,.014,.016)
            if not j and o['plaque'] and self.want('plaque'):
                self.plaque(i,s,bottom+height/2,open_width,min(1.016,height+.02))
            if not self.gilt or height<.308: continue
            if j or not o['plaque']:
                self.rosette(m,x,bottom+height*.5,s,min(open_width*.139,(height-.158)*.484))
            for sign in (-1,1):
                size=min(.218,height*.261,open_width*(.085 if j else .052))
                self.cloud(m,x+sign*open_width*(.282 if j else .396),bottom+height*.5,s,sign,size)
    def rosette(self,m,x,y,s,r):
        p=(x,y,s*.168)
        m.turn('gold',p,mul(Z,s),[(-.011,.34*r),(.014,.314*r),(.031,.153*r)],16)
        for j in range(8):
            a=j*pi/4
            v=(cos(a),sin(a),0.)
            m.oval('gold',ma(p,v,.653*r),v,cross(Z,v),Z,.35*r,.146*r,.021,10,5)
    def cloud(self,m,x,y,s,sign,f):
        def q(a,b): return (x+sign*a*f,y+b*f,s*.176)
        for j in (1,-1):
            p=roof.bez(q(-1.37,-.4*j),q(-.58,-.34*j),q(-.69,1.02*j),q(.37,.789*j),13)
            p+=roof.bez(p[-1],q(1.41,.553*j),q(.42,-.331*j),q(.19,.22*j),12)[1:]
            m.tube('gold',p,.081*f,8,[.18+.92*sin(t*pi)**.68 for t in seq(len(p)-1)])
        m.turn('gold',q(1.,0.),mul(Z,s),[(-.017,.209*f),(.012,.178*f),(.025,.102*f)],12)
    def plaque(self,i,s,y,w,h):
        m=self.part('plaque',bay=i,side=s)
        w=min(w*.654,3.84)
        z=s*.241
        block(m,'panel',0.,y,z,w,h,.132,.024)
        trim(m,'rail_cap',0.,y,z+s*.062,w+.052,h+.057,.078,.112)
        trim(m,'gold',0.,y,z+s*.119,w-.024,h-.016,.029,.029)
        trim(m,'gold',0.,y,z+s*.073,w-.194,h-.17,.012,.017)
        if self.gilt:
            for a in (-1,1):
                for b in (-1,1):
                    m.turn('gold',(a*(w-.123)*.5,y+b*(h-.105)*.5,s*.349),mul(Z,s),[(0.,.032),(.022,.03),(.029,.019)],12)
        if not self.glyphs: return
        pts,tris=self.glyphs
        x0,x1=min(x for x,_ in pts),max(x for x,_ in pts)
        y0,y1=min(y for _,y in pts),max(y for _,y in pts)
        scale=min((w-.357)/(x1-x0),(h-.287)/(y1-y0))
        start=len(m.points)
        n=len(pts)
        for dep in (.304,.346):
            m.points.extend([(s*(u-(x0+x1)/2)*scale,y+(v-(y0+y1)/2)*scale,s*dep) for u,v in pts])
        # Triangulated Font SOP handles counters. Extrude only the boundary edges.
        faces=m.groups['script']
        border=set()
        for a,b,c in tris:
            u,v=pts[a]
            p,q=pts[b]
            l,r=pts[c]
            area=(p-u)*(r-v)-(q-v)*(l-u)
            if abs(area)<1e-12: continue
            if area<0: b,c=c,b
            a,b,c=start+a,start+b,start+c
            faces.extend([(c,b,a),(a+n,b+n,c+n)])
            for i,j in ((a,b),(b,c),(c,a)):
                if (j,i) in border: border.remove((j,i))
                else: border.add((i,j))
        faces.extend((i,j,j+n,i+n) for i,j in sorted(border))
    def crown(self,i,l,r,y,j):
        w=r-l
        x=(l+r)*.5
        f=1. if not j else (.714 if j==1 else .592)
        a=.76*f
        D=.845*f
        e=.766*f
        m=self.part('frame',bay=i)
        join=roof.Joinery.__new__(roof.Joinery)
        join.__dict__.update(m=m,u=a,base=y-.009,plate=y,levels=2,detail=self.gilt,
                    r=NS(fine=self.fine,fast=self.fast,corners=0,brackets=0))
        block(m,'tie_plate',x,y-.015,0.,w+.41*f,.119*f,.724*f,.015*f)
        count=max(2,round(w/(1.07*f)))
        for side in (-1,1):
            for k in range(count+1):
                pos=l+w*k/count
                join.station((pos,0.,side*.182*f),mul(Z,side),.523*f,minor=0<k<count)
            block(m,'bracket_cap',x,y+.592*f,side*.695*f,w+.512*f,.123*f,.235*f,.012)
            block(m,'ring_beam',x,y+.695*f,side*.688*f,w+.336*f,.142*f,.174*f,.006)
        block(m,'strut',x,y+.622*f,0.,w+.111*f,.325*f,1.24*f,.02)
        if not self.want('roof'): return
        # Keep the inner eave of a secondary roof out of the adjacent fretwork.
        # Shorten this end only. The outer overhang stays at the outer post.
        tuck=.926*f if j else 0.
        x+=tuck*(.5 if x>0 else -.5)
        scale=.686*f
        p=roof.defaults()
        p.update(assembly=0,roof=0,width=(w+.058*f-tuck)/scale,depth=2*D/scale,overhang=e/scale,
                 rise=.875,wingrun=1.355,wingspan=1.869,flare=.214,lift=self.o['lift']*f/scale,
                 pitch=.249,length=.282,rafterpitch=.308,ridgewidth=.283,crestlift=.755,
                 tiles=self.o['tile'],quality=self.o['quality'],push=.045)
        cap=roof.Roof(p)
        tile=cap.build()
        tile.points=[(x+u*scale,y+.735*f+v*scale,z*scale) for u,v,z in tile.points]
        self.part('roof',bay=i,m=tile)
    def awning(self,i,l,r,y):
        # A pair of one-sided lower slopes abut the frieze, leaving the inscription visible.
        w=r-l+.95
        for s in (-1,1):
            def p(x,t,h=0.):
                return (x,y+.438*max(0.,t)**1.53+self.o['lift']*.64*(2*x/w)**8*(1.-.72*t)+h,s*(1.214-t*1.023))
            m=self.part('frame',bay=i,side=s)
            for x in [l+(r-l)*t for t in seq(max(3,round((r-l)/.92)))]:
                m.beam('gong',(x,y-.237,s*.102),(x,y-.187,s*.981),.114,.116,.011)
                m.beam('arm',(x,y-.301,s*.189),(x,y-.131,s*.951),.079,.089,.009)
            block(m,'tie_plate',0.,y-.145,s*.902,w-.633,.125,.163)
            if not self.want('roof'): continue
            m=self.part('roof',bay=i,side=s)
            count=round(w/.163)
            cuts=[(u-.5)*w for u in seq(count)]
            profile=[(t,-.125) for t in seq(7)]+[(1.-t,0.) for t in seq(7)]
            m.skin('soffit',[[p(x,t,h) for t,h in profile] for x in (cuts if s>0 else reversed(cuts))])
            m.sweep('fascia',[p(x,0.,-.067) for x in cuts],box(.052,.082,.009))
            m.sweep('bead',[p(x,-.045,-.105) for x in cuts],box(.017,.021,.004))
            for x in (cuts[0],cuts[-1]):
                m.tube('ridge_base',[p(x,t,.079) for t in seq(10)],.092,12)
            if not self.o['tile'] or self.fast: continue
            for k,(u,v) in enumerate(zip(cuts,cuts[1:])):
                x=(u+v)*.5
                for j in range(5):
                    a,b=(j-.16)/5,(j+1)/5
                    m.sweep('pan',[p(x,t,.022) for t in (a,b)],box((v-u)*.52,.019,.005))
                    m.tube('cover',[p(u,t,.062) for t in (a,b)],.056,10,[1.08,.968])
                m.turn('disc',p(u,-.032,.057),mul(Z,s),[(-.058,.066),(.018,.066),(.027,.055)],14)
                if self.fine:
                    m.turn('blossom',p(u,-.032,.057),mul(Z,s),[(.024,.029),(.036,.024)],8)

def look(key,style,gild):
    if style==3: return 'Clay',(.578,.569,.539)
    if key=='walk': return 'Clay',(.129,.523,.49)
    if key in ('iron','bolt'): return 'Brass',(.068,.063,.054) if key=='iron' else (.362,.231,.087)
    if key=='panel': return 'Wood',(.008,.022,.032)
    if key in ('gold','script','knop') and gild:
        return 'Brass',(.998,.562,.127) if key=='script' else (.812,.451,.107)
    if style==4:
        if key in ('ridge_cap','disc','cover','pan','neck','tie_plate','column','gable','soffit'): return 'Stone',(.423,.493,.508)
        return 'Marble',(.718,.692,.611)
    if key=='script': return 'Wood',(.946,.752,.442)
    tones={'rib':(.277,.053,.02),'rib_dark':(.135,.023,.012),'sill':(.294,.03,.013),
           'rim':(.107,.017,.008),'joist':(.157,.042,.014),'pile':(.117,.041,.019),
           'prop':(.237,.049,.016),'tie':(.211,.039,.018),'sole':(.115,.027,.011),
           'web':(.179,.042,.012),'knop':(.316,.039,.013),'gold':(.251,.055,.02)}
    if key in ('board','board_warm','board_dark'):
        return 'Wood',mul((.281,.116,.05),{'board':1.,'board_warm':1.108,'board_dark':.871}[key])
    if key in tones:
        col=tones[key]
        if style==1: col=(col[0]*.81,col[0]*.33,col[0]*.139)
        if style==2 and key in ('sill','rim','prop'): col=(.024,.173,.172)
        return 'Wood',col
    return corridor.look(key,style,gild)
