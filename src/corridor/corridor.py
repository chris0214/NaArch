"""NaCorridor: an open centreline, continuous offset rails and clipped tiled eaves.
Coordinates in metres, Y vertical. The first input is a polygon, in vertex order.
"""
from math import sin, cos, radians, ceil, floor, isfinite, pi, hypot, sqrt
from bisect import bisect_right
from types import SimpleNamespace as NS
if "roof" not in globals():
    import roof
X,Y,Z=roof.X,roof.Y,roof.Z
ma,add,sub,mul,unit,lerp,dot,cross,pt=roof.ma,roof.add,roof.sub,roof.mul,roof.unit,roof.lerp,roof.dot,roof.cross,roof.pt
Mesh,box,seq,clamp=roof.Mesh,roof.box,roof.seq,roof.clamp
SECTIONS=('all','roof','frame','seat','stone','walk')
PARAMS=[
 ('路线与开间',[
  ('path','路线形式',2,('直廊','弧形曲廊','折廊','爬山廊','输入折线')),
  ('length','直段长度（米）',10.8,4.,35.,'{ path == 1 } { path == 4 }'),
  ('arm','转折后长度（米）',8.4,4.,28.,'{ path != 2 }'),
  ('bend','转角（度）',90.,22.,116.,'{ path != 2 }'),
  ('radius','曲廊中心半径（米）',8.55,4.,32.,'{ path != 1 }'),
  ('angle','圆弧角（度）',116.,20.,265.,'{ path != 1 }'),
  ('flip','反向转弯',False,'{ path == 0 } { path == 4 }'),
  ('rise','爬升高度（米）',2.46,-5.,5.,'{ path != 3 }'),
  ('landing','坡前后平段长（米）',3.32,2.4,9.,'{ path != 3 }'),
  ('bay','目标柱距（米）',2.84,1.9,4.4),
  ('width','两排柱轴间距（米）',2.28,1.65,3.6),
  ('elevate','路面整体升降（米）',0.,-15.,15.)
 ]),
 ('檐顶与木作',[
  ('quality','建模精度',1,('轮廓','标准','精雕')),
  ('scheme','廊身配色',0,('青瓦朱漆','黛瓦栗木','金瓦朱漆','素模')),
  ('post','柱身净高（米）',2.37,1.95,3.6),
  ('diameter','柱径（米）',.238,.17,.36),
  ('foot','柱础做法',1,('素鼓','束腰','莲瓣')),
  ('overhang','柱外出檐（米）',.856,.57,1.29),
  ('gable','端部挑出（米）',.534,0.,1.15),
  ('height','屋面举高（米）',.805,.44,1.42),
  ('lift','翼角起翘（米）',.397,0.,.76),
  ('pitch','瓦垄间距（米）',.199,.158,.296),
  ('tile','铺设瓦件',True),
  ('gild','描金与雀替纹饰',True),
  ('brackets','柱头斗拱',True),
  ('endboard','端面山花',True)
 ]),
 ('坐凳与铺地',[
  ('left','左侧做法（沿起点前进）',2,('敞开','长凳','回纹坐凳','木栏杆')),
  ('right','右侧做法（沿起点前进）',2,('敞开','长凳','回纹坐凳','木栏杆')),
  ('bench','凳面高度（米）',.453,.36,.59),
  ('rail','扶手高度（米）',.954,.79,1.28),
  ('gap','留侧入口',0,('不留','左侧','右侧','两侧')),
  ('entrance','留空第几间',2,1,90,'{ gap == 0 }'),
  ('apron','柱外石沿（米）',.395,.32,.74),
  ('endpad','端柱外留边（米）',.384,0.,1.),
  ('base','台基厚度（米）',.49,.26,1.28),
  ('paving','错缝铺砖',True),
  ('step','目标踏步高（米）',.152,.115,.21),
  ('foundation','底部收口',0,('统一落地','等厚随坡'))
 ]),
 ('分件与输出',[
  ('pick','输出构件',0,('完整游廊','瓦顶与山花','柱梁与斗拱','坐凳与栏杆','铺地与台阶','行走碰撞面')),
  ('segment','单看第几段（零为全部）',0,0,96),
  ('unwrap','平铺 UV',True),
  ('explode','屋顶抬起查看（米）',0.,0.,3.5)
 ])
]
def defaults(): return {k:v for _,items in PARAMS for k,_,v,*_ in items}
def flat(a): return (a[0],0.,a[2])
def dist(a,b): return hypot(a[0]-b[0],a[2]-b[2])
def route(o,custom):
    mode=o['path']
    if mode==4:
        if not custom: raise ValueError('请把一根开放的多边形折线接到第一个输入。')
        return custom
    sign=1 if o['flip'] else -1
    L=o['length']
    if mode==0: return [(-L*.5,0.,0.),(L*.5,0.,0.)]
    if mode==1:
        a,r=radians(o['angle']),o['radius']
        return [(r*sin(v),0.,sign*r*(1.-cos(v))-.5*sign*r*(1.-cos(a*.5)))
                for v in ((f-.5)*a for f in seq(max(14,ceil(a*r/.31))))]
    if mode==2:
        a=radians(o['bend'])
        dx=cos(a)*o['arm']
        dz=sign*sin(a)*o['arm']
        return [(x+(L-max(0.,dx))*.5,0.,z-dz*.5) for x,z in [(-L,0.),(0.,0.),(dx,dz)]]
    y=o['rise']
    a=o['landing']
    return [(-L*.5-a,0.,-sign*.92),(-L*.5,0.,-sign*.92),(L*.5,y,sign*.92),(L*.5+a,y,sign*.92)]

def orient(a,b,c):
    return (b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0])
def intersects(a,b,c,d):
    if any(max(a[k],b[k])+1e-7<min(c[k],d[k]) or max(c[k],d[k])+1e-7<min(a[k],b[k]) for k in (0,2)): return False
    return orient(a,b,c)*orient(a,b,d)<=1e-11 and orient(c,d,a)*orient(c,d,b)<=1e-11

class Span:
    """A run between folds. Offset end planes are shared with neighbouring runs.
    s is measured on the ridge. At a fold the signed boundaries change linearly in z.
    """
    def __init__(self,g,i,j):
        self.g=g
        self.verts=g.path[i:j+1]
        self.ns=g.normal[i:j+1]
        self.start=i==0
        self.end=j==len(g.path)-1
        self.la=dot(self.ns[0],g.tan[i])
        self.lb=dot(self.ns[-1],g.tan[j-1])
        self.turnA=dot(self.ns[0],g.tan[i-1]) if i else 0.
        self.turnB=self.lb
        self.ss=[0.]
        for a,b in zip(self.verts,self.verts[1:]): self.ss.append(self.ss[-1]+dist(a,b))
        self.L=self.ss[-1]
        self.rise=self.verts[-1][1]-self.verts[0][1]
        o=g.o
        self.front=o['gable'] if self.start else 0.
        self.back=o['gable'] if self.end else 0.
        self.index=len(g.spans)+1
        self.first=g.bays
        self.bays=max(1,round(self.L/o['bay']))
        self.steps=0
        if abs(self.rise)>.012:
            self.steps=max(1,round(abs(self.rise)/o['step']))
            if abs(self.rise)/self.steps>.219: self.steps+=1
        if abs(self.rise)/self.L>.565: raise ValueError('坡度过陡，请拉长爬坡段或降低高差。')
        def side_len(z):
            edge=[ma(p,n,z) for p,n in zip(self.verts,self.ns)]
            return sum(dist(a,b) for a,b in zip(edge,edge[1:]))
        short=min(side_len(g.c),side_len(-g.c))
        self.bays=min(self.bays,max(1,floor(short/1.19)))
        if short<.94: raise ValueError('内侧柱距不足，请延长转角两边或减小廊宽。')
        if self.steps and min(side_len(g.c),side_len(-g.c))/self.steps<.209:
            raise ValueError('内侧踏步太挤，请拉长坡段或增大踏步高。')
        g.bays+=self.bays
        g.steps+=self.steps
    def bounds(self,z,roofed=True):
        return (self.la*z-(self.front if roofed else 0.),self.L+self.lb*z+(self.back if roofed else 0.))
    def point(self,s,z,h=0.):
        # Terminal overhangs continue on a level plane. The same bisector and
        # elevation is used on both sides of every interior join.
        a=self.la*z
        b=self.L+self.lb*z
        if s<a: return ma(ma(ma(self.verts[0],self.ns[0],z),self.g.tan[0],s-a),Y,h)
        if s>b: return ma(ma(ma(self.verts[-1],self.ns[-1],z),self.g.tan[-1],s-b),Y,h)
        if len(self.ss)==2: j=0
        else: j=max(0,min(len(self.ss)-2,bisect_right(self.ss,s)-1))
        lo=self.ss[j] if j else a
        hi=self.ss[j+1] if j+2<len(self.ss) else b
        v=(s-lo)/(hi-lo)
        return ma(lerp(ma(self.verts[j],self.ns[j],z),ma(self.verts[j+1],self.ns[j+1],z),v),Y,h)
    def at(self,f,z,h=0.):
        a,b=self.bounds(z,False)
        return self.point(a+(b-a)*f,z,h)
    def floor(self,f):
        if not self.steps: return self.at(f,0.)[1]
        return self.verts[0][1]+self.rise*floor(f*self.steps+.5+1e-8)/self.steps
    def lift(self,s,z):
        # Only the convex cheek gets a raised wing. A valley remains open.
        a,b=self.bounds(z)
        u=min(1.8,(b-a)*.49)
        x=max(0.,1.-(s-a)/u)**2
        y=max(0.,1.-(b-s)/u)**2
        return self.g.o['lift']*(abs(z)/self.g.w)**2.5*(
            x*(.82 if self.start else clamp(self.turnA*z/.78,0.,1.))+
            y*(.82 if self.end else clamp(self.turnB*z/.78,0.,1.)))
    def high(self,s,z):
        r=1.-abs(z)/self.g.w
        return self.g.eave+self.g.o['height']*r*(.585+.415*r)+self.lift(s,z)
    def top(self,s,z,h=0.):
        return self.point(s,z,self.high(s,z)+h)
    def edge(self,f,z,h=0.):
        a,b=self.bounds(z)
        return self.top(a+(b-a)*f,z,h)

class Corridor:
    def __init__(self,o,custom=None):
        self.o=o
        self.c=o['width']*.5
        self.w=self.c+o['overhang']
        self.d=self.c+o['apron']
        self.fast=o['quality']==0
        self.fine=o['quality']==2
        self.bays=self.steps=self.tiles=self.posts=self.seats=self.guard=self.brackets=0
        self.parts=[]
        self.spans=[]
        self.path=[]
        for p in route(o,custom):
            if not all(isfinite(v) for v in p): raise ValueError('路线含无效坐标。')
            if self.path and dist(self.path[-1],p)<.0001:
                if abs(self.path[-1][1]-p[1]-o['elevate'])>.001: raise ValueError('路线不能垂直折返。')
                continue
            p=ma(p,Y,o['elevate'])
            # Resample can insert hundreds of redundant points in a straight
            # approach to a corner. Drop only forward collinear points in 3D.
            if len(self.path)>1:
                v=unit(sub(self.path[-1],self.path[-2]))
                if dot(v,unit(sub(p,self.path[-1])))>1.-1e-10: self.path.pop()
            self.path.append(p)
        if len(self.path)<2 or dist(self.path[0],self.path[-1])<.001:
            raise ValueError('请使用有长度、首尾不相接的开放路线。')
        if len(self.path)>1024: raise ValueError('折线顶点过多，请先重采样到 1024 点以内。')
        self.bottom=min(p[1] for p in self.path)-o['base']
        self.tan=[unit(flat(sub(b,a))) for a,b in zip(self.path,self.path[1:])]
        self.normal=[cross(self.tan[0],Y)]
        cuts=[0]
        for i,(a,b) in enumerate(zip(self.tan,self.tan[1:]),1):
            k=dot(a,b)
            if k<-.50: raise ValueError('折返角过大，请把急弯分为几段。')
            self.normal.append(mul(cross(add(a,b),Y),1./(1.+k)))
            p,q,r=self.path[i-1:i+2]
            slope1=(q[1]-p[1])/dist(p,q)
            slope2=(r[1]-q[1])/dist(q,r)
            if k<cos(radians(18.)) or abs(slope2-slope1)>.002: cuts.append(i)
        self.normal.append(cross(self.tan[-1],Y))
        cuts.append(len(self.path)-1)
        # Test both eave offsets for reversals and self-intersections.
        edges=[]
        for side in (-1,1):
            pts=[ma(p,n,(self.w+.17)*side) for p,n in zip(self.path,self.normal)]
            for i,t in enumerate(self.tan):
                v=flat(sub(pts[i+1],pts[i]))
                if dot(t,v)<.2*dist(self.path[i+1],self.path[i]):
                    raise ValueError('转角内檐将折叠，请增大半径、延长短边或缩小出檐。')
            # Include the overhanging gables in the clearance test.
            ext=max(o['gable']+.16,o['endpad'])
            pts.insert(0,ma(pts[0],self.tan[0],-ext))
            pts.append(ma(pts[-1],self.tan[-1],ext))
            if len(edges): pts.reverse()
            edges.extend(pts)
        edges.append(edges[0])
        for i in range(len(edges)-2):
            for j in range(i+2,len(edges)-1):
                if not i and j==len(edges)-2: continue
                if intersects(edges[i],edges[i+1],edges[j],edges[j+1]):
                    raise ValueError('廊顶投影交叠，请将路线分开或收窄檐口。')
        for i,j in zip(cuts,cuts[1:]): self.spans.append(Span(self,i,j))
        self.length=sum(r.L for r in self.spans)
        if self.length>140. or self.bays>90: raise ValueError('游廊较长，请按不超过 140 米、90 间分段制作。')
        if o['segment']>len(self.spans): raise ValueError('当前路线没有这一段，请将单看段号设为零。')
        self.gate=min(self.bays,o['entrance']) if o['gap'] else 0
        self.dia=o['diameter']
        self.q=min(self.dia,.905*o['apron'])
        self.pad=max(o['endpad'],1.1*self.q+.04) if o['endpad'] else 0.
        self.sill=self.q*(.564,.894,1.046)[o['foot']]
        self.head=self.sill+o['post']
        self.u=min(.61,self.dia*2.19,o['overhang']*.69)
        self.proj=min(o['overhang']*.59,.9*self.u) if o['brackets'] else 0.
        self.plate=self.head+.188
        self.cap=self.plate+(.824*self.u if o['brackets'] else .057)
        r=1.-(self.c+self.proj)/self.w
        self.eave=self.cap+.285-o['height']*r*(.585+.415*r)
        self.wood=NS(fast=self.fast,fine=self.fine,sockets=0,posts=0,seats=0,brackets=0,corners=0)
        self.pav=roof.Pavilion.__new__(roof.Pavilion)
        self.pav.__dict__.update(H=0.,r=self.wood,q=self.q,d=self.dia,sill=self.sill,style=o['foot'],head=self.head,
           o=dict(postheight=o['post'],seatheight=o['bench'],taper=.082,gilding=o['gild']))
        self.join=roof.Joinery.__new__(roof.Joinery)
        self.join.__dict__.update(r=self.wood,u=self.u,levels=2,base=self.plate+.09*self.u,plate=self.plate,detail=self.fine and o['gild'])
    def part(self,key,bay=0,side=0):
        m=Mesh()
        self.parts.append((self.span.index,key,bay,side,m))
        return m
    def build(self):
        o=self.o
        for run in self.spans:
            if o['segment'] and run.index!=o['segment']: continue
            self.span=run
            if o['pick'] in (0,1): self.canopy(run)
            if o['pick'] in (0,2,3): self.frame(run)
            if o['pick'] in (0,4,5): self.paving(run,o['pick']==5)
        if not any(m.points for *_,m in self.parts):
            raise ValueError('所选段没有此构件，请切回完整游廊或更改两侧做法。')
        return self.parts
    def data(self):
        return dict(corridor_segments=len(self.spans),corridor_bays=self.bays,corridor_length=self.length,
           corridor_steps=self.steps,corridor_entrance=self.gate,corridor_endpad=self.pad,corridor_posts=self.posts,corridor_tiles=self.tiles,corridor_seats=self.seats,
           corridor_rails=self.guard,corridor_brackets=self.brackets,corridor_start=self.path[0],corridor_end=self.path[-1],
           corridor_start_dir=mul(self.tan[0],-1.),corridor_end_dir=self.tan[-1],corridor_eave=self.eave)
    def canopy(self,r):
        m=self.part('roof')
        o=self.o
        W=self.w
        # Each face is swept along the path, ending on the turn bisector.
        count=max(4,ceil((r.L+r.front+r.back)/(.14 if self.fine else .245)))
        for sg in (1,-1):
            v=list(seq(13 if self.fine else 9))
            zs=[sg*W*t for t in v]
            if sg==-1: zs.reverse()
            profile=[(z,-.118) for z in zs[::-1]]+[(z,0.) for z in zs]
            m.skin('soffit',[[r.edge(f,z,h) for z,h in profile] for f in seq(count)])
            def line(key,z,h,width,thick):
                m.skin(key,[[r.edge(f,z-x,h+y) for x,y in box(width*.5,thick*.5,.006)] for f in seq(count)])
            line('fascia',sg*(W-.013),-.093,.072,.18)
            line('bead',sg*(W+.026),-.114,.019,.037)
            line('fly',sg*(W-.089),-.164,.092,.061)
            # Upper bearing, scribed to the curved underside.
            for z in (self.c+self.proj,self.c*.54):
                line('purlin',sg*z,-.235,.129,.163)
            if not self.fast:
                gap=.302
                a,b=r.bounds(sg*W)
                for j in range(ceil((b-a)/gap)):
                    s=a+(j+.5)*(b-a)/ceil((b-a)/gap)
                    inner,outer=self.interval(r,sg,s,.044,W-.036)
                    if outer-inner<.127: continue
                    path=[r.top(s,sg*(inner+(outer-inner)*t),-.157) for t in seq(6)]
                    m.tube('rafter',path,.047,10 if self.fine else 7)
                    if outer>W-.042:
                        d=unit(sub(path[-1],path[-2]))
                        m.turn('rafter_end',path[-1],d,[(-.006,.048),(.026,.046),(.032,.04)],10)
            if o['tile'] and not self.fast: self.tiling(m,r,sg)
        # Upper ridge, glazed course and rolled spine. End lift fades before a bend.
        crown=self.eave+o['height']
        for key,y,w,h in [('ridge_base',.084,.241,.165),('ridge_band',.164,.205,.045),('ridge_cap',.24,.157,.134)]:
            rings=[]
            for f in seq(count):
                s=-r.front+f*(r.L+r.front+r.back)
                up=.179*max(0.,1-min(f if r.start else 1.,1.-f if r.end else 1.)*count*.228)**2
                rings.append([r.point(r.bounds(-x)[0]+f*(r.bounds(-x)[1]-r.bounds(-x)[0]),-x,crown+y+t+(up if key!='ridge_base' else up*clamp((t+h*.5)/h,0.,1.)))
                              for x,t in box(w*.5,h*.5,.018)])
            m.skin(key,rings)
        m.tube('purlin',[r.edge(f,0.,-.202) for f in seq(count)],.097,14)
        # One hip and one valley per bend, owned by the incoming run.
        if not r.end and abs(r.turnB)>.045:
            for sg in (-1,1):
                convex=r.turnB*sg>0.
                def hip(v,y): return r.edge(1.,sg*W*v,y+(.134*v**9 if convex else 0.))
                m.sweep('corner_beam',[r.edge(1.,sg*W*v,-.123) for v in seq(18)],box(.117,.101,.009))
                m.sweep('ridge_base',[hip(v,.073) for v in seq(20)],box(.158 if convex else .191,.096,.019))
                if convex:
                    m.sweep('ridge_band',[hip(v,.135) for v in seq(20)],box(.123,.027,.009))
                    m.tube('ridge_cap',[hip(v,.191) for v in seq(22)],.091,12)
                    m.tube('ridge_cap',[hip(.82+.21*v,.186+.144*v**4) for v in seq(12)],.089,12,
                           [1.-.81*v**3 for v in seq(12)])
                else:
                    perp=unit(cross(Y,r.ns[-1]))
                    for k in (-1,1):
                        gutter=[ma(hip(v,.164),perp,k*.137) for v in seq(18)]
                        m.tube('ridge_band',gutter,.031,8)
        for f,terminal in ((0.,r.start),(1.,r.end)):
            if terminal: self.gable(m,r,f)
        if o['explode']: m.points=[ma(p,Y,o['explode']) for p in m.points]
    def gable(self,m,r,f):
        # Raking verge and an inset boarded triangular tympanum.
        out=1. if f else -1.
        W=self.w
        vertex=r.L+r.back if f else -r.front
        d=mul(self.tangent(r,f,0.),out)
        def P(z,h,depth=0.): return ma(r.point(vertex,z,h),d,depth)
        for sg in (1,-1):
            def verge(t,h,x=0.):
                z=sg*t*W
                return P(z,r.high(vertex,z)+h,x)
            m.sweep('barge',[verge(t,-.103) for t in seq(22)],box(.142,.152,.019))
            m.sweep('ridge_band',[verge(t,.052) for t in seq(22)],box(.134,.085,.014))
            m.tube('ridge_cap',[verge(t,.136) for t in seq(22)],.079,12)
            for y in (-.067,-.214):
                m.tube('fillet' if self.o['gild'] else 'bead',[verge(t,y,.072) for t in seq(22)],.015,7)
        # Verge caps die into a single central ridge terminal.
        crest=self.eave+self.o['height']
        m.beam('ridge_base',P(0.,crest+.128,-.078),P(0.,crest+.128,.166),.279,.497,.035)
        m.beam('ridge_band',P(0.,crest+.346,-.095),P(0.,crest+.346,.19),.318,.074,.018)
        m.turn('ridge_cap',P(0.,crest+.205,.16),d,[(0.,.097),(.034,.104),(.052,.078)],12)
        m.turn('disc',P(0.,crest+.205,.209),d,[(0.,.052),(.026,.049),(.039,.031)],10)
        # A central strap overlaps the two cut barge boards at the apex.
        m.beam('barge',P(0.,crest-.102,-.161),P(0.,crest-.102,.183),.222,.413,.022)
        m.turn('fillet',P(0.,crest-.173,.18),d,[(0.,.052),(.021,.055),(.032,.029)],10)
        if not self.o['endboard']: return
        half=self.c+.076
        low=self.plate+.081
        count=max(9,round(2*half/.141)) if not self.fast else 6
        for j in range(count):
            x=-half+2*half*j/count
            z=x+2*half/count
            bottom=low-.022
            coords=[(x+.002,bottom),(z-.002,bottom),(z-.002,r.high(vertex,z)-.157),(x+.002,r.high(vertex,x)-.157)]
            if out>0: coords.reverse()
            m.skin('gable',[[P(k,h,b) for k,h in coords] for b in (-.148,-.055)])
        m.beam('tie_plate',P(-half-.073,low,-.059),P(half+.073,low,-.059),.171,.145,.013)
        m.beam('bead',P(-half,low+.065,-.048),P(half,low+.065,-.048),.185,.025,.008)
        m.beam('ring_beam',P(0,low,-.037),P(0,self.eave+self.o['height']-.172,-.037),.115,.112,.01,d)
        if self.fast: return
        emblem=P(0.,(low+self.eave+self.o['height']-.16)*.5,.034)
        radius=min(.184,(self.eave+self.o['height']-.16-low)*.36)
        m.turn('tie_panel',emblem,d,[(-.024,radius*.85),(-.01,radius),(.023,radius),(.032,.89*radius)],12)
        m.turn('fillet',emblem,d,[(.028,radius*.71),(.044,radius*.7),(.049,radius*.38)],12)
        m.turn('bead',emblem,d,[(.047,radius*.44),(.067,radius*.36)],12)
        if self.o['gild']:
            for side in (-1.,1.):
                # A mirrored pair of cloud scrolls above the entrance.
                def sw(x,h):
                    return P(side*x*half,low+.085+h*(crest-low-.205),-.037)
                def vine(a,b,c,d): return roof.bez(sw(*a),sw(*b),sw(*c),sw(*d),13)
                path=vine((.116,.28),(.281,.62),(.41,.06),(.63,.262))
                path+=vine((.63,.262),(.72,.363),(.862,.128),(.941,.156))[1:]
                m.tube('scroll',path,.031,8,[1.-.73*t**3 for t in seq(len(path)-1)])
                path=vine((.116,.28),(.34,.59),(.366,.113),(.24,.155))
                path+=vine((.24,.155),(.145,.167),(.259,.361),(.272,.243))[1:]
                m.tube('fillet',path,.012,7,[1.-.6*t**2 for t in seq(len(path)-1)])
                m.tube('fillet',vine((.44,.194),(.604,.041),(.733,.289),(.682,.135)),.012,7)
        for sign in (-1,1):
            m.tube('barge',[P(sign*t*half,r.high(vertex,t*half)-.247,-.033) for t in seq(14)],.043,8)
    def tangent(self,r,f,z):
        return unit(flat(sub(r.at(min(1.,f+.0001),z),r.at(max(0.,f-.0001),z))))
    @staticmethod
    def interval(r,sg,s,pad,maxz):
        # Clip a tile at constant ridge station against both planes in roof plan.
        lo,hi=0.,maxz
        for a,b in ((r.la*sg,s+r.front-pad),(-r.lb*sg,r.L+r.back-s-pad)):
            if a>1e-9: hi=min(hi,b/a)
            elif a< -1e-9: lo=max(lo,b/a)
            elif b< -1e-8: return 1.,0.
        return lo,hi
    def tiling(self,m,r,sg):
        W=self.w
        p=self.o['pitch']
        n=10 if self.fine else 6
        head=NS(m=m,r=self.wood)
        a,b=r.bounds(sg*(W+.096))
        outer=(W+.096)
        pitch=(b-a)/max(2,round((b-a)/p))
        # Use a common grid even on the short inside face. Tiles that do not
        # reach the eave stop on the valley instead of growing a second drip.
        cap=[(.329*pitch*cos(pi*k/n),.047+.329*pitch*sin(pi*k/n)) for k in range(n+1)]
        pan=[(x*pitch,y) for x,y in [(.512,.003),(.512,.064),(.253,.026),(0.,.016),(-.253,.026),(-.512,.064),(-.512,.003)]]
        for pan_tile,prof in enumerate((cap,pan)):
            offset=.5 if not pan_tile else 1.
            start=floor((min(-r.front,a)-a)/pitch)
            stop=ceil((max(r.L+r.back,b)-a)/pitch)
            for i in range(start,stop):
                s=a+pitch*(i+offset)
                inner,end=self.interval(r,sg,s,.021 if not pan_tile else .029,outer)
                if end-inner<.052: continue
                if end>=outer-.001:
                    tip=r.top(s,sg*outer,.045 if not pan_tile else -.009)
                    t=unit(flat(sub(r.point(s+.012,sg*W),r.point(s-.012,sg*W))))
                    d=unit(ma(mul(cross(t,Y),sg),Y,-.09))
                    if pan_tile: roof.Face.drop(head,ma(tip,d,.018),d,t,Y,pitch)
                    else: roof.Face.roundel(head,ma(tip,d,.032),d,t,Y,pitch)
                def ring(v,scale,dh=0.):
                    z=v*sg
                    u,vv=r.bounds(z)
                    # Keep each profile inside the verge, below the hip cover.
                    return [ma(r.top(s-sg*x*scale*min(1.,max(.12,min(s-u+.021,vv-s+.021)/(.58*pitch))),z),Y,h*scale+dh)
                            for x,h in prof]
                cuts=[end]+[outer-j*.295 for j in range(1,ceil(outer/.295)) if inner+.052<outer-j*.295<end-.052]+[inner]
                for j,(v,w) in enumerate(zip(cuts,cuts[1:])):
                    begin=v+(.012 if j else 0.)
                    rings=[ring(begin,1.04)]
                    if self.fine:
                        rings.extend([ring(begin-.009,1.094,.008),ring(begin-.031,1.019,.001)])
                    rings.append(ring(w,.954))
                    m.skin('pan' if pan_tile else 'cover',rings)
                    self.tiles+=1
    def frame(self,r):
        o=self.o
        show=o['pick']!=3
        c=self.c
        if show:
            m=self.part('frame')
            self.join.m=self.pav.m=m
            # At a hard turn there is one column on each bisector. Neighbouring
            # spans land on the same pair, with no duplicated drum or bracket.
            for i in range(r.bays+1):
                if not i and not r.start and not o['segment']: continue
                f=i/r.bays
                bent=(i==0 and not r.start) or (i==r.bays and not r.end)
                for side in (-1,1):
                    p=r.at(f,side*c)
                    if bent:
                        normal=unit(r.ns[-1] if i else r.ns[0])
                    else: normal=cross(self.tangent(r,f,side*c),Y)
                    n=mul(normal,side)
                    t=cross(Y,n)
                    floor_delta=r.floor(f)-p[1]
                    origin=ma(p,Y,floor_delta)
                    self.pav.o['postheight']=o['post']-floor_delta
                    self.pav.base(origin,t,n)
                    self.pav.column(origin)
                    self.posts+=1
                    if o['brackets']:
                        self.join.station(p,n,self.proj,corner=bent)
                        self.brackets+=1
                a,b=r.at(f,-c-.098,self.head+.081),r.at(f,c+.098,self.head+.081)
                m.beam('tie_beam',a,b,.144,.182,.014)
                cross_height=self.plate+.088
                m.beam('ring_beam',r.at(f,-c-.23,cross_height),r.at(f,c+.23,cross_height),.16,.124,.012)
                for pos in (-.54,0.,.54):
                    z=pos*c
                    v=r.high(r.bounds(z,False)[0]+f*(r.bounds(z,False)[1]-r.bounds(z,False)[0]),z)-.218
                    m.beam('strut',r.at(f,z,cross_height+.004),r.at(f,z,v),.135,.137,.011)
                    if pos==0:
                        for s in (-1,1):
                            m.beam('gong',r.at(f,c*s*.47,cross_height+.05),r.at(f,0.,v-.12),.073,.094,.006)
        for j in range(r.bays):
            bay=r.first+j+1
            for side in (-1,1):
                f0,f1=j/r.bays,(j+1)/r.bays
                z=side*c
                # Positive Z is to the right of a walker facing +X.
                seat=o['right'] if side>0 else o['left']
                if bay==self.gate and o['gap'] in ((2 if side>0 else 1),3): seat=0
                if seat and r.steps: seat=3
                if show:
                    m=self.part('frame',bay,side)
                    n=max(2,ceil(r.L/r.bays/.36))
                    for key,x,y,b,h in [('lintel',0.,self.head+.094,.174,.192),
                                      ('tie_plate',0.,self.plate+.022,.229,.052),
                                      ('bracket_cap',self.proj if o['brackets'] else 0.,self.cap-.041,.147,.096)]:
                        m.skin(key,[[r.at(f0+(f1-f0)*v,z+side*x-dx,y+dy) for dx,dy in box(b/2,h/2,.007)] for v in seq(n)])
                    # A riser between the bracket and the underside carries the eave upsweep.
                    if o['brackets']:
                        rings=[]
                        for v in seq(n):
                            f=f0+(f1-f0)*v
                            band=[]
                            for dx,y in ((.043,0.),(-.043,0.),(-.043,1.),(.043,1.)):
                                k=z+side*self.proj+dx
                                a,b=r.bounds(k,False)
                                s=a+f*(b-a)
                                top=r.high(s,k)-.219
                                band.append(r.point(s,k,top if y else self.cap-.018))
                            rings.append(band)
                        m.skin('ring_beam',rings)
                    self.bay_trim(m,r,side,f0,f1,0)
                if seat and o['pick']!=2:
                    m=self.part('seat',bay,side)
                    if seat==3:
                        self.guard+=1
                        self.handrail(m,r,side,f0,f1)
                    else:
                        self.seats+=1
                        self.bay_trim(m,r,side,f0,f1,seat)
    def bay_trim(self,m,r,side,f0,f1,seat):
        # Reuse NaRoof's pierced fret, plinth, seat and spandrel profiles. Map
        # the entire local bay onto the column offset rather than the ridge.
        class CurvedBay(Mesh):
            def beam(self,key,a,b,w,h,rad=0.,up=Y):
                n=max(1,ceil(abs(a[0]-b[0])/.18))
                self.sweep(key,[lerp(a,b,t) for t in seq(n)],box(w/2,h/2,rad),up)
        local=Mesh() if len(r.ss)==2 else CurvedBay()
        face=NS(t=X,n=Z)
        length=sum(dist(r.at(f0+(f1-f0)*j/8,side*self.c),r.at(f0+(f1-f0)*(j+1)/8,side*self.c)) for j in range(8))
        origin=(0.,0.,0.)
        self.pav.m=local
        self.pav.o['postheight']=self.o['post']
        if seat:
            self.pav.o['seatstyle']=seat
            self.pav.seat(face,origin,length)
        else:
            self.pav.braces(face,origin,length)
            if not self.fast and self.o['gild'] and len(r.ss)>2:
                lo=self.dia*.73
                for name,z,h,depth in [('tie_panel',.089,.106,.029),('fillet',.103,.073,.012),('tie_plate',.112,.058,.008)]:
                    local.beam(name,(lo,self.head+.093,z),(length-lo,self.head+.093,z),depth,h,.003)
                    lo+=.039
            elif not self.fast and self.o['gild']:
                self.join.m=local
                self.join.detail=True
                self.join.field(face,(length*.5,0.,.035),length-.153)
                self.join.detail=self.fine
        # The seat endpoints are at the posts, even where the floor is mitred.
        for x,y,z in local.points:
            f=(f0+(f1-f0)*x/length) if side>0 else (f1-(f1-f0)*x/length)
            p=r.at(f,side*self.c,y)
            outward=mul(cross(self.tangent(r,f,side*self.c),Y),side)
            m.points.append(ma(p,outward,z))
        offset=len(m.points)-len(local.points)
        for key,faces in local.groups.items(): m.groups[key].extend(tuple(offset+i for i in face) for face in faces)
    def handrail(self,m,r,side,f0,f1):
        z=side*self.c
        length=dist(r.at(f0,z),r.at(f1,z))
        h=self.o['rail']
        start=min(.38,self.dia*.44/length)
        count=max(3,round(length/.179))
        def p(t,y):
            f=f0+(f1-f0)*t
            return r.at(f,z,y)
        for key,level,b,d in [('rail_cap',h,.127,.093),('baluster',h-.149,.069,.061),('bench',.254,.103,.101)]:
            m.sweep(key,[p(v,level) for v in seq(max(2,ceil(length/.328)))],box(b/2,d/2,.009),plumb=True)
        for j in range(1,count):
            f=j/count
            if f<start or f>1-start: continue
            wd=.066 if j%3==0 else .042
            m.beam('baluster',p(f,.294),p(f,h-.011),wd,.057,.004)
            if self.o['gild'] and not self.fast and j%3==0:
                m.beam('fillet',p(f,h-.272),p(f,h-.243),wd+.017,.072,.004)

    def paving(self,r,proxy):
        m=self.part('walk' if proxy else 'stone')
        o=self.o
        d=self.d
        # All levels use one tread schedule, including the first and final half
        # tread. It meets a level landing for both ascending and descending paths.
        def pavepoint(t,z):
            if t<0. or t>1.: return r.point(r.L*t,z)
            return r.at(t,z)
        def P(t,z,h):
            v=pavepoint(t,z)
            return v[0],h,v[2]
        def block(key,a,b,l,k,base,top,rad=0.,n=1):
            # Rectangular section with small chamfers at the two long edges.
            rings=[]
            for t in seq(n):
                f=a+(b-a)*t
                lo=base(f) if callable(base) else base
                hi=top(f) if callable(top) else top
                row=[P(f,(l+k)*.5-x,(lo+hi)*.5+y) for x,y in box((k-l)*.5,(hi-lo)*.5,rad)]
                rings.append(row)
            m.skin(key,rings)
        def walk(a,b):
            idx=len(m.points)
            m.points.extend([pavepoint(a,-d),pavepoint(a,d),pavepoint(b,d),pavepoint(b,-d)])
            m.groups['walk'].append((idx,idx+1,idx+2,idx+3))
        if self.pad:
            for start in (True,False):
                if not (r.start if start else r.end): continue
                a,b=(-self.pad/r.L,0.) if start else (1.,1.+self.pad/r.L)
                if proxy:
                    if start: walk(a,b)
                    continue
                y=r.verts[0 if start else -1][1]
                base=y-o['base'] if o['foundation'] else self.bottom
                # Set back the two lower courses along the end face as well as
                # the sides. Coincident end caps would leave black triangular seams.
                def recessed(depth):
                    return (a+depth/r.L,b) if start else (a,b-depth/r.L)
                block('foundation',*recessed(.084),-d+.084,d-.084,base,y-.142,.008)
                block('course',*recessed(.048),-d+.048,d-.048,y-.202,y-.096,.012)
                block('coping',a,b,-d,d,y-.123,y,.014)
        if proxy:
            for i in range(len(r.ss)-1):
                u,v=r.ss[i]/r.L,r.ss[i+1]/r.L
                # One top quad per centreline interval, no side panels.
                walk(u,v)
            if self.pad and r.end: walk(1.,1.+self.pad/r.L)
            return
        if r.steps:
            cuts=[0.]+[(j+.5)/r.steps for j in range(r.steps)]+[1.]
        else: cuts=list(seq(max(1,round(r.L/.47)))) if o['paving'] and not self.fast else [0.,1.]
        # Horizontal stone courses run across tread joints. Clip the top row to every riser.
        if not self.fast and not o['foundation']:
            bottom=self.bottom
            high=max(r.verts[0][1],r.verts[-1][1])-.191
            courses=ceil((high-bottom)/.296)
            stone_pad=max(0.,self.pad-.082)
            pre=-stone_pad/r.L if r.start else 0.
            post=1.+stone_pad/r.L if r.end else 1.
            boundaries=([pre] if pre<0. else [])+cuts+([post] if post>1. else [])
            for row in range(courses):
                lo=bottom+.296*row
                hi=min(high,lo+.296)
                if hi-lo<.024: continue
                width=.788/r.L
                def slab(a,b,top):
                    if top-lo<.021 or (b-a)*r.L<.024: return
                    a+=.002/r.L
                    b-=.002/r.L
                    samples=max(1,ceil((b-a)*r.L/.29))
                    for sign in (-1,1):
                        z=sign*(d-.091)
                        block('ashlar' if (row+round(a/width))%3 else 'ashlar_alt',a,b,z-.026,z+.026,
                              lo+.002,top-.002,.005,samples)
                # Mortar joints and changes of exposed height are the only cuts.
                breaks=[pre,post]
                for j in range(1,ceil((post-pre)/width)+1):
                    seam=pre+(j-.5*(row%2))*width
                    if seam<post: breaks.append(seam)
                for j in range(1,len(boundaries)-1):
                    a,b,c=boundaries[j-1:j+2]
                    exposed=lambda t:min(hi,r.floor(clamp(t,0.,1.))-.192)
                    if abs(exposed((a+b)*.5)-exposed((b+c)*.5))>1e-8: breaks.append(b)
                breaks.sort()
                for a,b in zip(breaks,breaks[1:]):
                    slab(a,b,min(hi,r.floor(clamp((a+b)*.5,0.,1.))-.192))
                for start in (True,False):
                    if not self.pad or not (r.start if start else r.end): continue
                    top=min(hi,r.verts[0 if start else -1][1]-.192)
                    if top-lo<.021: continue
                    end=pre if start else post
                    intervals=4+(row%2)
                    for i in range(intervals):
                        left=-d+.087+2*(d-.087)*i/intervals
                        right=-d+.087+2*(d-.087)*(i+1)/intervals
                        block('ashlar',end-.017/r.L,end+.017/r.L,left+.002,right-.002,lo+.002,top-.002,.006)
        for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
            y=r.floor((a+b)*.5)
            base=y-o['base'] if o['foundation'] else self.bottom
            div=max(1,ceil(r.L*(b-a)/.36))
            block('foundation',a,b,-d+.084,d-.084,base,y-.141,.008,div)
            block('course',a,b,-d+.048,d-.048,y-.201,y-.103,.014,div)
            for sign in (-1.,1.):
                mid=sign*(d-.146)
                block('coping',a,b,mid-.146,mid+.146,y-.124,y,.013,div)
            w=d-.287
            if self.fast or not o['paving']:
                block('stair' if r.steps else 'paver',a,b,-w,w,y-.117,y,.003,div)
                continue
            block('floor_bed',a,b,-w,w,y-.126,y-.032,0.,div)
            n=max(2,round(2*w/(1.055 if r.steps else .76)))
            width=2*w/n
            xs=[-w]+[-w+width*(i+.5*(j%2)) for i in range(1-j%2,n)]+[w]
            edge=.003/max(.1,r.L)
            for i,(l,k) in enumerate(zip(xs,xs[1:])):
                block('stair' if r.steps else ('paver_alt' if (i+3*j)%5==2 else 'paver'),
                      a+edge,b-edge,l+.002,k-.002,y-.051,y,.004,div)
            if r.steps and j<r.steps:
                top=y+max(0.,r.rise/r.steps)
                a1=min(.028/r.L,(b-a)*.22)
                block('stone_rim',b-a1,b+a1,-w,w,top-.042,top+.002,.003)

def look(key,style,gild):
    if style==3: return 'Clay',(.57,.56,.534)
    if key=='walk': return 'Clay',(.14,.52,.46)
    if key in ('ashlar','ashlar_alt'): return 'Stone',(.368,.353,.32) if key=='ashlar' else (.306,.308,.291)
    family,color=roof.PARTS[key]
    if family=='glaze':
        primary,secondary=[((.058,.137,.159),(.036,.078,.09)),((.081,.092,.099),(.045,.054,.061)),
                           ((.746,.336,.059),(.488,.163,.02))][style]
        return 'Tile',secondary if key in ('pan','ridge_base') else mul(primary,1.18 if key in ('disc','ridge_band') else 1.)
    if family=='stone': return 'Stone',color
    if family=='gold' and gild: return 'Brass',(.743,.405,.087)
    if style==1:
        color=(.068,.021,.011) if key in ('tie_plate','bead','collar','lattice','barge','fascia') else (.245,.104,.036) if key in ('rafter','bench','fillet') else (.135,.047,.019)
    elif family=='gold': color=(.285,.052,.021)
    elif key in ('fly','neck','tie_plate','barge','bead','bracket_cap','brace','gong'): color=(.019,.162,.157)
    elif key in ('column','bench','rail_cap'): color=(.376,.032,.018)
    return 'Wood',color
