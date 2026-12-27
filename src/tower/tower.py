"""NaTower. Layer heights, plan offsets and independent mesh generation in metres, Y up."""
if 'roof' not in globals():
    import roof, screen, stone
from math import asin, degrees, pi, sin, cos, tan, hypot, floor, ceil
from collections import defaultdict
from types import SimpleNamespace
X,Y,Z=roof.X,roof.Y,roof.Z
ma,mul,pt,dot,cross=roof.ma,roof.mul,roof.pt,roof.dot,roof.cross
Mesh=roof.Mesh
SECTIONS=('all','crown','waist','structure','deck','guard','screen','base','walk','stair')
TOWER_PARAMS=[
 ('楼层与收分',[
    ('levels','楼层数',2,1,4),
    ('quality','建模精度',1,('轮廓','标准','精雕')),
    ('roof','顶部屋顶',1,('庑殿顶','歇山顶','攒尖顶')),
    ('width','首层面阔（米）',12.48,6.4,21.,'{ roof == 2 }'),
    ('depth','首层进深（米）',8.42,4.8,15.,'{ roof == 2 }'),
    ('bays','面阔间数',0,('三间','五间','七间'),'{ roof == 2 }'),
    ('deepbays','进深间数',2,1,5,'{ roof == 2 }'),
    ('sides','攒尖边数',1,('四角','六角','八角'),'{ roof != 2 }'),
    ('radius','首层内切半径（米）',4.17,2.38,7.6,'{ roof != 2 }'),
    ('retreat','逐层单边收进（米）',.64,0.,1.24,'{ levels == 1 }'),
    ('post','首层柱身高度（米）',3.15,2.36,4.32),
    ('lower','每层柱身递减（米）',.24,0.,.42,'{ levels == 1 }'),
    ('diameter','首层柱径（米）',.365,.235,.52),
    ('scheme','整楼配色',0,('青瓦朱漆','金瓦朱漆','黛瓦栗木','素模'))
 ]),
 ('屋顶与腰檐',[
    ('overhang','顶层出檐（米）',1.94,1.05,2.65),
    ('rise','屋顶举高倍率',.98,.69,1.39),
    ('lift','顶层翼角起翘（米）',.98,.16,1.52),
    ('inset','歇山收山距离（米）',1.08,.35,2.42,'{ roof != 1 }'),
    ('reach','腰檐挑出平座（米）',1.52,.88,2.18,'{ levels == 1 }'),
    ('slope','腰檐举高比例',.409,.23,.64,'{ levels == 1 }'),
    ('curl','腰檐翼角起翘（米）',.476,.06,.94,'{ levels == 1 }'),
    ('brackets','每间补间斗拱数',1,0,3),
    ('module','斗拱大小倍率',.875,.64,1.16),
    ('pitch','瓦垄间距（米）',.224,.173,.326),
    ('tile','铺设瓦件',True),
    ('gild','描金与彩画线脚',True)
 ]),
 ('平座与回廊',[
    ('walkwidth','柱轴至平座外沿（米）',1.37,.96,2.05,'{ levels == 1 }'),
    ('rail','上层栏杆',0,('朱木花栏','直棂木栏','汉白玉石栏','不设栏杆'),'{ levels == 1 }'),
    ('railheight','上层扶手高度（米）',.917,.71,1.21,'{ rail == 3 } { levels == 1 }'),
    ('spacing','上层望柱间距（米）',1.495,.94,2.24,'{ rail == 3 } { levels == 1 }'),
    ('boards','平座逐块铺板',True,'{ levels == 1 }'),
    ('stair','室内折返木梯',False,'{ levels == 1 }'),
    ('stairwidth','单跑梯宽（米）',.90,.76,1.23,'{ levels == 1 } { stair == 0 }'),
    ('base','底座形式',1,('不设台基','须弥座与石阶','仅须弥座')),
    ('apron','首层柱外留边（米）',1.59,1.04,2.42,'{ base == 0 }'),
    ('podium','台面高度（米）',1.21,.50,2.15,'{ base == 0 }'),
    ('entry','石阶入口',0,('正面','前后','每面一处'),'{ base != 1 }'),
    ('opening','石阶净宽（米）',3.42,1.24,5.48,'{ base != 1 }'),
    ('baserail','台基汉白玉栏杆',True,'{ base == 0 }')
 ]),
 ('门窗与输出',[
    ('walls','各层围合',0,('逐层门窗','仅首层门窗','首层架空','全部敞开')),
    ('flanks','侧面做法',0,('支摘窗','实墙','窗墙相间'),'{ walls == 3 }'),
    ('doors','每间隔扇门',1,('两扇','四扇','六扇'),'{ walls == 3 }'),
    ('swing','首层门外开（度）',63.,0.,90.,'{ walls == 3 } { walls == 2 }'),
    ('upswing','上层门外开（度）',22.,0.,90.,'{ levels == 1 } { walls == 3 } { walls == 1 }'),
    ('awning','支窗角度（度）',14.,0.,74.,'{ walls == 3 }'),
    ('motif','隔扇棂格',1,screen.PATTERNS,'{ walls == 3 }'),
    ('window','窗扇棂格',0,screen.PATTERNS,'{ walls == 3 }'),
    ('paper','窗纸',1,('透空','绢白','暖杏'),'{ walls == 3 }'),
    ('uvs','平铺 UV',True),
    ('level','单独查看楼层',0,('全部楼层','首层','二层','三层','四层')),
    ('pick','输出构件',0,('完整楼阁','顶层屋顶','层间腰檐','柱础与梁架','平座与楼板','上层栏杆','门窗与墙体','台基与石阶','楼面与阶梯碰撞体','木梯与洞口护栏')),
    ('separate','逐层拉开（米）',0.,0.,4.5,'{ levels == 1 }'),
    ('elevate','整体升降（米）',0.,-12.,15.)
 ])
]
def tower_defaults(): return {p[0]:p[2] for _,ps in TOWER_PARAMS for p in ps}

class Waist(roof.Roof):
    """Open the centre of each lower roof at the next floor's outside edge."""
    def __init__(self,o,run,grade):
        self.run,self.grade=run,grade
        super().__init__(o)
        self.wing=.987*run
        for f in self.faces: f.end=run
    def height(self,s):
        u=s/self.run
        return self.grade*self.run*u*(.484+.516*u)
    def build(self):
        m=self.m
        for f in self.faces:
            f.deck()
            if not self.fast: f.timber()
            if self.o['tiles'] and not self.fast: f.tiling()
            # Each face owns the hip on its positive tangent side, even on a rectangle.
            samples=f.stations(self.run,.092)
            f.corner(1,samples)
            path=[f.edge(s,1,.36*self.t) for s in samples]
            tangent=roof.unit(roof.sub(path[0],path[1]))
            self.ridge([ma(path[0],tangent,.13)]+path,.93)
        return m

def corners(t,add,y):
    for f in t.r.faces:
        d,b,_=t.j.plan(f)
        yield pt(mul(f.n,d+add),f.t,-b-add*t.r.k,Y,y)

def span_ring(m,key,t,offset,low,high,thick,bevel=0.):
    """Continuous hollow moulding with mitred corners. Its outside face is at offset."""
    b=min(thick*.32,(high-low)*.32,bevel)
    profile=roof.box(thick*.5,(high-low)*.5,b)
    loops=[list(corners(t,offset-thick*.5+dx,(low+high)*.5+dy)) for dx,dy in profile]
    # Order of the perimeter in XZ is clockwise, the upper face must point up.
    start=len(m.points)
    m.skin(key,loops,False)
    count=t.r.n
    last=start+(len(loops)-1)*count
    for i in range(count):
        a,b=i,(i+1)%count
        m.groups[key].append((last+a,last+b,start+b,start+a))

def stair_plan(items,o):
    """One vertical opening common to all levels. Flights reverse at a half-storey landing."""
    if len(items)<2 or not o['stair']: return None
    last=items[-1]
    width=o['stairwidth']
    half=width+.092
    landing=width+.156
    counts=[round(t.above/(2.*.181)) for t in items[:-1]]
    if o['roof']!=2:
        z=min(0.,-last.d+half+.835)
        allowed=2.*last.a-2.15
    else:
        # Bound the full rectangle inside the innermost polygon, including the exit.
        z=0.
        allowed=2.*(max(0.,(last.d-.39)**2-half**2)**.5)-.795
    run=min(max(counts)*.249,allowed-landing)
    if run<.188*max(counts) or half+abs(z)+.49>last.d:
        raise ValueError('最上层放不下完整木梯与转身位置。请增大柱圈、减少收分，或关闭室内木梯。')
    left=-(run+landing)*.5-.23
    return SimpleNamespace(left=left,right=left+run+landing,turn=left+landing,run=run,z=z,
                           low=z-half,high=z+half,width=width,steps=counts)

def slab(m,key,path,a,b,well):
    """Partition a convex footprint around an opening. No hidden faces span the opening."""
    regions=[path]
    if well:
        clip=screen.bisect_cell
        l,r=well.left,well.right
        middle=clip(clip(path,-1.,0.,-l),1.,0.,r)
        regions=[clip(path,1.,0.,l),clip(path,-1.,0.,-r),
                 clip(middle,0.,1.,well.low),clip(middle,0.,-1.,-well.high)]
    for region in regions:
        loop=list(dict.fromkeys((round(x,8),round(z,8)) for x,z in region))
        if len(loop)<3: continue
        if abs(sum(x*v-u*z for (x,z),(u,v) in zip(loop,loop[1:]+loop[:1])))<1.e-7: continue
        m.skin(key,[[(x,y,z) for x,z in loop] for y in (a,b)])

def stair_mesh(t,o,proxy=False):
    w=t.well
    m=Mesh()
    q=t.q
    posts=set()
    def post(p,major):
        sig=tuple(round(x,5) for x in p)
        if sig in posts: return
        if not t.top and t.index+1<o['levels'] and abs(p[0]-w.left-.089)<1.e-5 and p[1]>.1:
            if min(abs(p[2]-w.low-.076),abs(p[2]-w.high+.076))<1.e-5: return
        posts.add(sig)
        width=.085 if major else .041
        m.beam('spindle',p,ma(p,Y,.917 if major else .85),width,width,.005 if q else 0.)
        if q and major:
            m.turn('ferrule',p,Y,[(.834,.065),(.853,.071),(.869,.061),(.883,.057)],8)
            m.turn('newel',p,Y,[(.912,.049),(.926,.056),(.96,.043),(.993,.009)],10)
    def rail(a,b,num=0,step=0.):
        n=num or max(1,ceil(hypot(a[0]-b[0],a[2]-b[2])/.226))
        for i in range(n+1):
            if not q and i%4 and i!=n: continue
            p=roof.lerp(a,b,i/n)
            if step and i>0 and i<n: p=ma(p,Y,-step*.47)
            post(p,i%4==0 or i==n)
        for key,d,r in [('banister',.84,.084),('string',.235,.048)]:
            m.beam(key,ma(a,Y,d),ma(b,Y,d),r,r,.012 if q else 0.)
    if t.index>1 and not proxy:
        # Leave the upper flight's exit and the following flight's entrance clear.
        l,r=w.left-.061,w.right
        a,b=w.low-.05,w.high+.05
        rail((l,0.,a),(l,0.,b))
        for z in (a,b): rail((l,0.,z),(r,0.,z))
        if t.top: rail((r,0.,b),(r,0.,w.z+.069))
        for z in (a,b):
            m.beam('trimmer',(l,-.135,z),(r,-.135,z),.132,.292,.008)
        for x in (w.left-.055,w.right+.055):
            m.beam('trimmer',(x,-.135,a),(x,-.135,b),.111,.284,.007)
    if t.top: return m
    height=t.above*.5
    n=w.steps[t.index-1]
    dy,dx=height/n,w.run/n
    kind='walk' if proxy else 'landing'
    slab(m,kind,[(w.left+.023,w.high-.018),(w.turn,w.high-.018),(w.turn,w.low+.018),
                 (w.left+.023,w.low+.018)],height-.142,height,None)
    for first in (True,False):
        sign=-1 if first else 1
        x0=w.right if first else w.turn
        y0=0. if first else height
        z0=w.z-sign*(w.width*.5+.052)
        def at(s,dy=0.,z=0.): return (x0+sign*s*dx,y0+s*height/n+dy,z0+z)
        if proxy:
            # A continuous sloping proxy with the same landing and end coordinates.
            rows=[]
            for z in (-w.width*.5,w.width*.5):
                row=[at(0,-.119,z),at(n,-.119,z),at(n,0.,z),at(0,0.,z)]
                rows.append(row if sign==1 else row[::-1])
            m.skin('walk',rows)
            continue
        for i in range(n):
            def across(key,station,high,depth,h):
                p=(x0+sign*(i+station)*dx,y0+i*dy+high,z0)
                m.beam(key,ma(p,Z,-w.width*.5),ma(p,Z,w.width*.5),depth,h,.0035 if q else 0.)
            across('tread',.5,dy-.029,dx-.001,.058)
            across('riser',.058,(dy-.058)*.5,.027,dy-.058)
            if q: across('nose',0.,dy-.018,.029,.032)
        for side in (-1,1):
            z=side*(w.width*.5-.036)
            m.beam('string',at(0,.069,z),at(n,-.084,z),.092,.122,.009 if q else 0.)
            rail(at(0,0.,z),at(n,0.,z),n,dy)
    if proxy: return m
    l=w.left+.089
    a,b=w.low+.076,w.high-.076
    rail((l,height,a),(l,height,b))
    for z in (a,b):
        rail((l,height,z),(w.turn,height,z))
        # Above the first storey the landing posts continue down the open well to the landing below.
        m.beam('string',(l,t.post_start,z),(l,height,z),.131,.131,.009)
    m.beam('string',(w.turn,height-.101,a),(w.turn,height-.101,b),.132,.149,.006)
    return m

def floor_mesh(t,o,proxy=False):
    m=Mesh()
    w=o['walkwidth'] if t.index>1 else 0.
    if proxy:
        slab(m,'walk',[(x,z) for x,y,z in corners(t,w,0.)],-.18,0.,t.well if t.index>1 else None)
        return m
    # The closed plate is inside the valance. Narrow boards span the gallery and the interior.
    slab(m,'floor_core',[(x,z) for x,y,z in corners(t,w-.086,0.)],-.27,-.052,t.well)
    for key,r,lo,hi,depth in [('rim',.0,-.369,-.126,.194),('lip',.019,-.151,-.086,.177),
                           ('rail_beam',.022,-.345,-.289,.11),('gilt',.023,-.196,-.179,.046),
                           ('rail_beam',-.002,-.086,0.,.174)]:
        if key=='gilt' and (not t.q or not o['gild']): continue
        span_ring(m,key,t,w+r,lo,hi,depth,.007 if t.q else 0.)
    poly=[(x,z) for x,y,z in corners(t,w-.172,0.)]
    if not o['boards'] or not t.q:
        slab(m,'board',poly,-.052,0.,t.well)
    else:
        a=max(z for x,z in poly)
        n=ceil(2*a/.268)
        for i in range(n):
            low=-a+2*a*i/n+.0016
            high=-a+2*a*(i+1)/n-.0016
            pts=screen.bisect_cell(screen.bisect_cell(poly,0.,-1.,-low),0.,1.,high)
            if len(pts)>=3:
                slab(m,('board','board_alt')[int(i%5 in (0,3))],pts,-.052,0.,t.well)
    for f in t.r.faces:
        d,b,n=t.j.plan(f)
        for j in range(n*3):
            x=(2*(j+.5)/(n*3)-1)*b
            p=pt(mul(f.n,d),f.t,x,Y,-.266)
            m.beam('joist',ma(p,f.n,-.265),ma(p,f.n,w-.13),.132,.129,.013 if t.q else 0.)
    return m

def guard_mesh(t,o):
    h=o['railheight']
    offset=o['walkwidth']-.161
    if o['rail']==2:
        opt=dict(stone.defaults(),mode=5,detail=min(t.q,1),head=1,postwidth=.188,
                 height=h,spacing=o['spacing'],carved=True,enddrums=False)
        rail=stone.Rail(opt,[(list(corners(t,offset,0.)),True)])
        return rail.build(),len(rail.posts)
    m=Mesh()
    post_count=0
    for face in t.r.faces:
        rise,half,_=t.j.plan(face)
        half+=offset*t.r.k
        count=max(2,round(2*half/o['spacing']))
        step=2*half/count
        along=face.t
        out=face.n
        for i in range(count):
            a=pt(mul(out,rise+offset),along,-half+i*step,Y,0.)
            def point(x,y,z=0.): return ma(pt(a,along,x,Y,y*h),out,z)
            def bar(key,left,right,y,w,high):
                m.beam(key,point(left,y),point(right,y),w,high, min(w,high)*.108 if t.q else 0.)
            def upright(key,x,low,high,w,d):
                m.beam(key,point(x,low),point(x,high),w,d,.004 if t.q else 0.,out)
            # The post at the far end belongs to the next span, also at a polygon corner.
            post_count+=1
            upright('baluster',0.,0.,1.096,.136,.136)
            upright('rail_beam',0.,0.,.159,.193,.193)
            upright('lip',0.,.122,.192,.173,.173)
            upright('lip',0.,1.027,1.092,.166,.166)
            if t.q:
                m.turn('knob',point(0.,1.091),Y,[(0.,.08),(.018,.088),(.026,.066),
                    (.043,.051),(.065,.063),(.095,.056),(.136,.023),(.163,.004)],16 if t.q==2 else 10)
                if o['gild']: upright('gilt',0.,.193,.211,.143,.143)
            bar('rail_beam',.065,step-.065,.198,.139,.102*h)
            bar('handrail',.062,step-.062,.955,.146,.09*h)
            if not t.q:
                for j in range(1,5): upright('baluster',step*j/5,.24,.92,.052,.063)
                continue
            bar('lip',.065,step-.065,.893,.109,.046*h)
            if o['rail']==1:
                count_slats=max(3,round(step/.144))
                for j in range(1,count_slats): upright('baluster',step*j/count_slats,.247,.873,.039,.066)
                bar('lip',.063,step-.063,.356,.078,.045)
                continue
            # Framed pierced fret below a short row of turned spindles.
            bar('rail_beam',.066,step-.066,.648,.116,.071*h)
            if o['gild']:
                for v in (.256,.604): bar('gilt',.069,step-.069,v,.084,.018*h)
            cells=max(2,round((step-.136)/.434))
            length=(step-.136)/cells
            for j in range(cells):
                x=.068+j*length
                if j: upright('baluster',x,.247,.614,.047,.067)
                # Seat the vertical pieces in both rails even with the gilt fillets disabled.
                # The horizontal shoulders cover the returns without coincident front faces.
                for d in (.24,.76): upright('fret',x+length*d,.368,.501,.036,.052)
                for y in (.352,.517): bar('fret',x+length*.24-.018,x+length*.76+.018,y,.056,.035*h)
                for low,high in ((.247,.336),(.533,.614)):
                    upright('fret',x+.5*length,low,high,.034,.051)
                for low,high in ((x,x+length*.24-.017),(x+length*.76+.017,x+length)):
                    bar('fret',low,high,.434,.046,.034*h)
                p=point(x+length*.5,.682)
                m.turn('neck',p,Y,[(h*y,z) for y,z in [(0.,.049),(.021,.053),(.038,.037),
                    (.065,.034),(.088,.051),(.105,.049),(.135,.028),(.166,.036),(.183,.05),(.192,.05)]],
                    12 if t.q==2 else 7)
    return m,post_count

def waist_frame(r,j):
    # The flat deck and the rafters bear on concentric rings. The outer ring follows the flare.
    j.proj=r.E-.695*r.run
    j.top=r.height(r.E-j.proj)-.597
    j.bottom=j.top-.17*j.u
    j.base=j.bottom-(.214+.26*j.levels)*j.u
    j.plate=j.base-.09*j.u
    j.shoulder=r.height(r.run)+.05

def layout(o):
    levels=o['levels']
    pavilion=o['roof']==2
    a=o['radius'] if pavilion else o['width']*.5
    d=a if pavilion else min(o['depth']*.5,a-.30)
    retreat=min(o['retreat'],(d-2.08)/max(1,levels-1),o['walkwidth']-.19) if levels>1 else 0.
    y=o['podium'] if o['base'] else 0.
    result=[]
    for i in range(levels):
        top=i+1==levels
        enclosed=(True,i==0,i>0,False)[o['walls']]
        A,D=a-i*retreat,d-i*retreat
        front=min(2*o['bays']+3,max(1,2*floor((2*A/1.75-1)/2)+1))
        side=min(o['deepbays'],max(1,floor(2*D/1.47)))
        h=max(2.22,o['post']-i*o['lower'])
        q=o['quality']
        inset=o['walkwidth']-retreat
        overhang=o['overhang'] if top else inset+o['reach']
        cfg=dict(roof.defaults(),assembly=0,roof=o['roof'] if top or pavilion else 0,quality=q,
                 sides=o['sides'],width=2*A,depth=2*D,radius=D,overhang=overhang,showbase=False,
                 podiumheight=0.,access=0,apron=o['apron'] if not i else o['walkwidth'],
                 seatstyle=0,spandrels=not enclosed,footstyle=2 if not i else 0,footscale=1. if not i else .83,
                 diameter=o['diameter']*(1.-.053*i),bays=(front-1)//2,deepbays=side,postheight=h,
                 fillsets=o['brackets'],tiers=int(top),dgscale=o['module']*(1.-.036*i),
                 gilding=o['gild'],lift=o['lift'] if top else o['curl'],flare=.276 if top else .17,
                 ridgewidth=.323 if top else .219,wingrun=min(3.08,overhang*1.55),wingspan=2.91 if top else 2.14,
                 pitch=o['pitch'],length=o['pitch']*1.4,tiles=o['tile'],inset=o['inset'],rise=o['rise'],
                 rafterpitch=max(.284,o['pitch']*1.44),push=.10 if top else 0.)
        r=roof.Roof(cfg) if top else Waist(cfg,o['reach'],o['slope'])
        j=roof.Joinery(r)
        if not top: waist_frame(r,j)
        pav=roof.Pavilion(r,j)
        head=pav.head
        eave=r.eave_y
        inner=eave+r.height(r.run) if not top else 0.
        floor_above=inner+.393
        item=SimpleNamespace(index=i+1,q=q,r=r,j=j,pav=pav,top=top,a=A,d=D,h=h,head=head,
                    enclosed=enclosed,y=y,eave=eave,above=floor_above,retreat=retreat,
                    world=y+o['elevate']+i*o['separate'],walk=o['walkwidth'] if i else o['apron'])
        result.append(item)
        y+=floor_above
    well=stair_plan(result,o)
    for i,item in enumerate(result):
        item.well=well
        item.post_start=-.5*result[i-1].above if i else 0.
    return result

def structure(t):
    m=Mesh()
    r,j,p=t.r,t.j,t.pav
    j.m=m
    if t.top:
        j.build()
    else:
        for face in r.faces:
            j.eaves(face)
            j.ring(face,'ring_beam',0.,j.shoulder,.218,.175)
            d,b,n=j.plan(face)
            # Joist ends sit under the cantilevered edge of the next floor.
            for k in range(n+1):
                s=2.*k/n-1.
                mid=mul(face.n,d)
                back=pt(mid,face.t,s*b,Y,j.shoulder)
                width=r.E-r.run
                nose=pt(ma(mid,face.n,width),face.t,s*(b+width*r.k),Y,j.shoulder)
                if k<n: m.beam('tie_beam',back,nose,.175,.173,.013)
            # Supporting studs land on the lintel at the lower column stations.
            for k in range(n):
                a=ma(mul(face.n,d),face.t,(2*k/n-1)*b)
                m.beam('strut',ma(a,Y,j.base),ma(a,Y,j.shoulder),.19,.19,.015)
    m.points=[ma(a,Y,t.eave) for a in m.points]
    p.m=m
    for origin,tangent,out,corner in p.sites:
        p.base(origin,tangent,out)
        p.column(origin)
    if not t.enclosed:
        for f,a,w,_ in p.segments: p.braces(f,a,w)
    return m

def screens(t,o):
    r,j,p=t.r,t.j,t.pav
    centers=[a for a,*_ in p.sites]
    bays=screen.find_bays(centers,r.n,0.,t.head,p.d)
    bands=[(j.base+t.eave-.003,j.shoulder+t.eave)]
    # Account for the railing toe and the outward travel of the far edge of the door.
    limited=(o['rail']!=3) if t.index>1 else o['base'] and o['baserail']
    clear=t.walk-.344 if limited else 1.e4
    swing=o['swing'] if t.index==1 else o['upswing']
    awning=o['awning']
    for face,k,n,org,T,V,width,H in bays:
        x=width*.5-min(.118,.064*width,.053*H)
        is_door=face in (0,r.n//2) and k==(n-1)//2
        if is_door:
            leaf=x/max(1,min(o['doors']+1,floor(x/.396)))
            swing=min(swing,degrees(asin(min(1.,(clear-.073)/leaf))))
        else:
            span=H-.173-min(.79,.411*H)-min(.107,.046*H)
            sash=(span-min(.153*H,span*.302))*.596
            awning=min(awning,degrees(asin(min(1.,(clear-.056)/sash))))
    opts=dict(screen.screen_defaults(),mode=4,detail=t.q,doors=o['doors'],swing=swing,awning=awning,
              windowmotif=o['window'],motif=o['motif'],flanks=o['flanks'],paper=o['paper'],gild=o['gild'],
              palette=1 if o['scheme']==2 else 0,wallstyle=0 if o['scheme']<2 else 1,
              fanmotif=2 if t.index==1 else 1,seed=521+t.index*31,windows=3,sill=.79)
    return screen.Screens(opts,(bays,r.n,p.d,bands)),swing,awning

def foundation(t,o,proxy):
    opt=dict(stone.stone_defaults(),mode=0 if o['base']==1 else 2,
             shape=0 if t.r.n==4 else (1 if t.r.n==6 else 2),front=2*(t.a+o['apron']),
             deep=2*(t.d+o['apron']),radius=t.d+o['apron'],gates=o['entry'],opening=o['opening'],
             slopepanel=False,head=1,height=.853,spacing=1.67,rise=o['podium'],postwidth=.181,
             detail=min(t.q,1),rails=o['baserail'],carved=True,drums=False,outputpart=5 if proxy else 0)
    return stone.Terrace(opt)

class Tower:
    def __init__(self,o):
        self.o=o
        self.floors=layout(o)
        self.stats=dict(tower_levels=len(self.floors),tower_sides=self.floors[0].r.n,
                        effective_retreat=float(self.floors[0].retreat),tower_waists=0,
                        tower_tiles=0,tower_posts=0,tower_guard_posts=0,tower_brackets=0,
                        tower_bays=0,tower_doors=0,tower_windows=0,tower_flights=0)
        self.stats['tower_wood_steps']=0
        well=self.floors[0].well
        if well:
            self.stats.update(stair_left=well.left,stair_right=well.right,stair_front=well.high,stair_back=well.low)
        self.components=[]
        if o['level']>o['levels']: raise ValueError('选中的楼层超出当前层数，请切回全部楼层。')
    def append(self,part,mesh,y=0.,meta=None):
        self.components.append((self.t.index,part,mesh,self.t.world+y,meta))
    def build(self):
        o=self.o
        selection=o['pick']
        proxy=selection==8
        for t in self.floors:
            self.t=t
            i=t.index
            s=self.stats
            def report(k,v): s['level%d_'%i+k]=float(v)
            report('y',t.world)
            report('width',2*t.a)
            report('depth',2*t.d)
            report('post_height',t.h)
            report('eaves',t.eave+t.world)
            report('outer_radius',t.d+t.r.E)
            if o['level'] and i!=o['level']: continue
            if t.well and selection in (0,8,9):
                if not t.top: s['tower_wood_steps']+=2*t.well.steps[i-1]
                if not proxy or not t.top: self.append('walk' if proxy else 'stair',stair_mesh(t,o,proxy))
            if i==1 and o['base'] and selection in (0,7,8):
                podium=foundation(t,o,proxy)
                self.append('walk' if proxy else 'base',podium.build(),-t.y)
                s['tower_flights']=len(podium.flights)
                s['tower_steps']=podium.count if podium.flights else 0
            if proxy:
                if i>1 or not o['base']: self.append('walk',floor_mesh(t,o,True))
                continue
            if i>1 and selection in (0,4):
                self.append('deck',floor_mesh(t,o))
            if i>1 and o['rail']!=3 and selection in (0,5):
                m,n=guard_mesh(t,o)
                self.append('guard',m)
                s['tower_guard_posts']+=n
            if selection in (0,3):
                self.append('structure',structure(t))
                s['tower_posts']+=len(t.pav.sites)
                s['tower_brackets']+=t.r.brackets
            if t.enclosed and selection in (0,6):
                infill,angle,tilt=screens(t,o)
                report('swing',angle)
                report('awning',tilt)
                for section in infill.build():
                    m,placed,bay,side,zone,leaf,pivot,axis,turn=section
                    self.append('screen',m,0.,(placed,bay,side,zone,leaf,pivot,axis,turn))
                counts=infill.stats()
                s['tower_bays']+=counts['screen_bays']
                s['tower_doors']+=counts['screen_doors']
                s['tower_windows']+=counts['screen_upper']
            if selection in (0,1 if t.top else 2):
                self.append('crown' if t.top else 'waist',t.r.build(),t.eave)
                s['tower_waists']+=int(not t.top)
                s['tower_tiles']+=t.r.tiles
        if not self.components:
            raise ValueError('当前楼层没有所选构件，请检查层数、门窗或栏杆开关，或切回完整楼阁。')
        return self.components

GLAZE={'pan','disc','cover','drip','ridge_base','ridge_cap','ridge_band','lotus','crest_end'}
ACCENTS={'eave_trim','tie_plate','gong','ring_beam','neck','scroll'}
STONE_BODY={'paving','paving_alt','bed','step_core','tread','nosing','footing','waist','lower_bed',
            'upper_bed','cheek','bottom_beam','top_beam','flank_block','flank_base','ramp'}
TIMBER={'baluster':(.338,.042,.019),'rim':(.237,.034,.019),'lip':(.021,.144,.143),
        'rail_beam':(.228,.025,.014),'joist':(.179,.022,.011),'gilt':(.785,.422,.12),
        'floor_core':(.142,.042,.026),'board':(.282,.134,.061),'board_alt':(.235,.095,.049),
        'handrail':(.371,.046,.025),'fret':(.421,.082,.036),'knob':(.67,.312,.071),'neck':(.059,.189,.178)}
def look(part,key,style,gild=True,stone_rail=False):
    mat='Wood'
    c=(.35,.037,.018)
    if part=='base' or (part=='guard' and stone_rail):
        mat='Stone' if key in STONE_BODY and part=='base' else 'Marble'
        c=(.847,.813,.726) if mat=='Marble' else (.428,.454,.435) if key in ('paving_alt','waist','bed') else (.602,.614,.579)
    elif part=='screen':
        c=screen.paint(key,1 if style==2 else 0,gild)
        family=screen.family(key)
        if family in ('white','amber'): mat='Paper'
        elif family=='metal' or family=='gold' and gild: mat='Brass'
        elif family in screen.NEUTRAL: mat='Wall'
    elif part in ('crown','waist','structure'):
        family,c=roof.PARTS[key]
        if family=='glaze' or key in GLAZE:
            mat='Tile'
            primary,secondary=[((.072,.151,.16),(.044,.096,.103)),((.737,.315,.042),(.515,.156,.012)),
                               ((.077,.085,.094),(.05,.053,.065))][min(2,style)]
            c=secondary if key in ('pan','ridge_base') else primary
            if key in ('disc','ridge_band'): c=mul(primary,1.17)
        elif family=='gold' and gild: mat='Brass'
        elif family=='stone': mat='Stone'
        elif family=='gold': c=(.31,.089,.041)
        elif key in ('fly','rafter_end') and style!=2: c=(.579,.377,.204) if key=='rafter_end' else (.264,.029,.019)
        elif key in ACCENTS and style!=2: c=(.018,.138,.145)
    elif part in ('deck','guard'):
        c=TIMBER[key]
        if key in ('knob','gilt') and gild: mat='Brass'
    elif part=='stair':
        c={'tread':(.37,.143,.061),'riser':(.182,.046,.019),'landing':(.27,.089,.031),
           'string':(.143,.035,.018),'trimmer':(.098,.03,.016),'nose':(.49,.205,.059),
           'newel':(.353,.032,.011),'ferrule':(.671,.381,.122)}.get(key,(.272,.031,.012))
        if key=='ferrule' and gild: mat='Brass'
    if style==2 and mat=='Wood' and part!='screen':
        c=(.067,.025,.015) if key in ACCENTS or key in ('handrail','lip','collar','bead') else (.19,.075,.03) if key in ('fret','fly','rafter','board','knob') else (.117,.04,.021)
    if style==3: return 'Clay',(.56,.56,.56)
    return mat,c
