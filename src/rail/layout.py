"""NaRail, Y up in metres. HDA builder embeds shared vector and mesh primitives."""
from types import SimpleNamespace
if 'Mesh' not in globals():
    from roof import (X,Y,Z,Mesh,add,sub,mul,ma,pt,dot,cross,unit,seq,lerp,frame,box,circle,bez,
                      clamp,sin,cos,pi,sqrt,floor,ceil,tan,atan2,Pavilion)
    stone_stairs=Pavilion.stair
from math import dist, hypot, isfinite

PARAMS=[
 ('路径与分段',[
    ('mode','布置方式',0,('直栏','折角','矩形围栏','多边形围栏','楼梯两侧','沿输入折线','沿 NaRoof 台基')),
    ('detail','建模精度',2,('轮廓','标准','精雕')),
    ('runlength','主边长度（米）',4.56,.55,48.,'{ mode > 2 }'),
    ('returnlen','侧边长度（米）',3.12,.55,38.,'{ mode != 1 mode != 2 }'),
    ('turnangle','折角转向（度）',90.,-120.,120.,'{ mode != 1 }'),
    ('ngon','围栏边数',1,('四角','六角','八角'),'{ mode != 3 }'),
    ('inradius','内切半径（米）',3.55,1.5,16.,'{ mode != 3 }'),
    ('spacing','望柱目标间距（米）',1.52,.68,3.0),
    ('division','直栏分段数（0 自动）',0,0,32,'{ mode > 1 }'),
    ('height','扶手高度（米）',.96,.64,1.38),
    ('level','整体抬高（米）',0.,-8.,14.,'{ mode == 6 }'),
    ('margin','距台基外沿（米）',.172,.135,.40,'{ mode != 6 }')
 ]),
 ('望柱与抱鼓',[
    ('postwidth','望柱方宽（米）',.208,.146,.315),
    ('head','望柱头式样',2,('素方头','仰莲宝珠','莲花苞')),
    ('headscale','柱头大小倍率',1.,.70,1.26,'{ head == 0 }'),
    ('posttrim','望柱开光线脚',True),
    ('enddrums','端部抱鼓石',True),
    ('drumscale','抱鼓大小倍率',1.,.74,1.3),
    ('drumflower','鼓面团花',True)
 ]),
 ('栏板与雕花',[
    ('panel','栏板式样',1,('素面框','缠枝莲','如意卷云')),
    ('carved','雕饰面',2,('仅外侧','仅内侧','内外双面')),
    ('relief','浮雕深度（毫米）',17.,6.,30.),
    ('panelratio','栏板上沿高度比例',.61,.50,.71),
    ('vases','透空净瓶',True),
    ('vasepitch','净瓶间距（米）',.326,.205,.54),
    ('hand','寻杖（扶手）',0,('圆寻杖','方寻杖')),
    ('plinth','地栿与底座',True)
 ]),
 ('入口与踏步',[
    ('gates','围栏开口',2,('封闭','正面','前后','每面'),'{ mode != 2 mode != 3 }'),
    ('opening','入口或踏步净宽（米）',2.18,.72,5.,'{ mode < 2 } { mode > 4 } { mode != 4 gates == 0 }'),
    ('risers','踏步级数',6,2,16,'{ mode != 4 }'),
    ('riser','单级高度（米）',.16,.08,.235,'{ mode != 4 }'),
    ('tread','踏面进深（米）',.34,.23,.56,'{ mode != 4 }'),
    ('treads','同时生成踏步',True,'{ mode != 4 }'),
    ('flights','随亭台生成斜栏',True,'{ mode != 6 }'),
    ('endcaps','入口抱鼓石',True,'{ mode < 2 } { mode == 5 } { enddrums == 0 }')
 ]),
 ('石材与输出',[
    ('stone','石材底色',0,('汉白玉','青白石','灰石素模')),
    ('texsize','石纹重复尺寸（米）',2.35,.6,8.),
    ('uvs','生成平铺 UV',True),
    ('pieces','构件选择',0,('全套','仅望柱','仅栏板与寻杖','仅抱鼓石','仅踏步'))
 ])
]
def defaults(): return {a[0]:a[2] for _,items in PARAMS for a in items}
def horizontal(a): return (a[0],0.,a[2])
def length(a): return sqrt(dot(a,a))
def station(a): return tuple(round(x,5) for x in a)
def axes(i,n):
    a=2*pi*i/n
    return (cos(a),0.,-sin(a)),(sin(a),0.,cos(a))
def platform(info):
    """Find rail centre lines and each stair independently. Never infer a gate from a column count."""
    n,H,bed,steps,entries,total=info
    if n not in (4,6,8) or not bed: raise ValueError('需要 NaRoof 03 的完整台基。请在上游打开显示台基及踏步。')
    bounds=[]
    for i in range(n):
        t,v=axes(i,n)
        # The vertical outside of NaRoof's floor bed is recessed 0.189 m.
        d=max(dot(p,v) for p in bed)+.189
        bounds.append((t,v,d))
    # A long tread can extend beyond two adjacent side planes on an octagon.
    # Assign its vertices to the nearest side, once, before measuring the opening.
    buckets=[[] for _ in bounds]
    for p in steps:
        distances=[dot(p,v)-d for t,v,d in bounds]
        i=max(range(n),key=distances.__getitem__)
        if distances[i]>.015: buckets[i].append(p)
    edges=[]
    for (t,v,d),edge in zip(bounds,buckets):
        gate=None
        if edge:
            if not entries or total%entries or total//entries<2: raise ValueError('无法识别台基踏步级数。')
            count=total//entries
            span=[dot(p,t) for p in edge]
            width=max(span)-min(span)-.009
            run=(max(dot(p,v) for p in edge)-d-.004)/count
            gate=((min(span)+max(span))*.5,width,run,count)
        edges.append((t,v,d,gate))
    if sum(f[3] is not None for f in edges)!=entries: raise ValueError('踏步分组与入口数不符，请使用未变形的 NaRoof 03 原始输出。')
    return H,edges

class Layout:
    def __init__(self,o,paths=None,info=None):
        self.o=o
        self.h=o['height']
        self.w=min(o['postwidth'],self.h*.325)
        self.posts={}
        self.spans=[]
        self.drums={}
        self.m=Mesh()
        self.gates=0
        self.dropped=0
        self.flight_count=0
        self.shortened=0
        self.slope_count=0
        self.plan(paths,info)
        if not self.spans: raise ValueError('路径过短。请加长路径或减小望柱方宽。')
        if len(self.spans)>512: raise ValueError('超过 512 段。请减少折线顶点或分批生成。')
    def post(self,p,t,lift=0.):
        key=station(p)
        if key not in self.posts:
            self.posts[key]=[p,t,lift,0]
        item=self.posts[key]
        item[2]=min(item[2],lift)
        item[3]+=1
    def drum(self,p,t,lift=0.):
        self.drums[station(p)]=(p,t,lift)
    def line(self,a,b,division=0,stair=False,lifts=(0.,0.),landing=False):
        d=horizontal(sub(b,a))
        width=length(d)
        if width<.001:
            if abs(a[1]-b[1])>.001: raise ValueError('输入包含垂直边。请用带有水平进深的斜线表示楼梯。')
            return
        if width<self.w*1.44:
            if width<.18: raise ValueError('有一段太短，无法容纳望柱。请合并相邻短线或放宽开口旁的余量。')
            self.w=min(self.w,width/1.45)
        t=unit(d)
        count=division or max(1,floor(width/self.o['spacing']+.5))
        actual=max(1,min(count,int(width/(self.w*1.72))))
        self.shortened+=int(actual<count)
        if actual>512 or len(self.spans)+actual>512: raise ValueError('单次最多生成 512 段栏杆。')
        for i in range(actual):
            p=lerp(a,b,i/actual)
            q=lerp(a,b,(i+1)/actual)
            self.post(p,t,lifts[0] if i==0 else lifts[1])
            self.post(q,t,lifts[1])
            self.spans.append((p,q,t,stair,landing))
            self.slope_count+=int(abs(q[1]-p[1])>.00001)
    def stairs(self,center,t,v,width,run,count,H,inset,free=False):
        self.flight_count+=1
        cheek=min(.215,.144*width)
        pitch=width*.5+cheek*.5
        dh=H/count
        for sign in (-1,1):
            origin=ma(center,t,pitch*sign)
            x=ma(origin,v,run-.018)
            y=pt(origin,v,run*count-.038,Y,dh-H)
            if not free:
                a=ma(origin,v,-inset)
                self.line(a,x,1,True,(0.,.117),True)
            self.line(x,y,0,True,(.117,.117))
            if self.o['enddrums'] and self.o['endcaps']: self.drum(y,v,dh)
        if free and self.o['treads']:
            # Same cheek, coping and tread profile as NaRoof, embedded at build time.
            carrier=SimpleNamespace(m=self.m,r=SimpleNamespace(entries=0,risers=0),apron=0.,
                                    o={'staircount':count,'tread':run},H=H)
            stone_stairs(carrier,SimpleNamespace(t=t,n=v),dot(center,v),dot(center,t),width)
    def border(self,H,edges,inset):
        n=len(edges)
        if inset: self.w=min(self.w,(inset-.006)/.663)
        for i,(t,v,d,gate) in enumerate(edges):
            center=pt((0,0,0),v,d,Y,H)
            p=ma(center,v,-inset)
            half=(edges[(i+1)%n][2]-inset) if n==4 else (d-inset)*tan(pi/n)
            a,b=ma(p,t,-half),ma(p,t,half)
            if gate is None:
                self.line(a,b)
                continue
            x,width,run,count=gate
            flights=count and self.o['flights']
            limit=half-abs(x)-max(.18,self.w*1.6)
            if limit<self.w*.60: raise ValueError('这条边太短，请加宽围栏、减小望柱宽度或关闭该面入口。')
            # Maintain the requested clear opening even with two terminal drums.
            with_drum=not count and self.o['enddrums'] and self.o['endcaps']
            drum_clear=.47*self.w+.473*self.h*self.o['drumscale']
            if width*.5+drum_clear>limit: with_drum=False
            cut=.5*(width+min(.215,.144*width)) if count else width*.5+(drum_clear if with_drum else .663*self.w)
            if limit<cut:
                if count: raise ValueError('入口靠近转角，无法同时放下斜栏和角柱。请减小踏步宽度或增加柱外留边。')
                cut=limit
                self.shortened+=1
            s,e=ma(p,t,x-cut),ma(p,t,x+cut)
            self.line(a,s)
            self.line(e,b)
            self.gates+=1
            if flights: self.stairs(ma(center,t,x),t,v,width,run,count,H,inset)
            elif with_drum:
                self.drum(s,t)
                self.drum(e,mul(t,-1))
    def path(self,points,closed=False,division=0):
        clean=[]
        for p in points:
            if not all(isfinite(x) for x in p): raise ValueError('输入折线坐标无效。')
            if not clean or dist(p,clean[-1])>.0001: clean.append(tuple(p))
            else: self.dropped+=1
        if len(clean)>2 and dist(clean[0],clean[-1])<.0001:
            clean.pop()
            closed=True
        if len(clean)<(3 if closed else 2): raise ValueError('输入折线没有足够的有效顶点。')
        if closed: clean.append(clean[0])
        for j,(p,q) in enumerate(zip(clean,clean[1:])):
            self.line(p,q,division if not j else 0)
        if not closed and self.o['enddrums']:
            self.drum(clean[0],unit(horizontal(sub(clean[0],clean[1]))))
            self.drum(clean[-1],unit(horizontal(sub(clean[-1],clean[-2]))))
    def plan(self,paths,info):
        o=self.o
        mode=o['mode']
        if mode<2:
            w=o['runlength']/2
            line=[(-w,0.,0.),(w,0.,0.)]
            if mode==1:
                a=o['turnangle']*pi/180
                line.append(ma(line[-1],(cos(a),0.,-sin(a)),o['returnlen']))
            self.path(line,False,o['division'])
        elif mode in (2,3):
            n=4 if mode==2 else (4,6,8)[o['ngon']]
            edges=[]
            for i in range(n):
                t,v=axes(i,n)
                d=(o['runlength'] if i%2 else o['returnlen'])/2 if mode==2 else o['inradius']
                entry=o['gates']==3 or (o['gates']==2 and i==n//2) or (i==0 and o['gates']>0)
                edges.append((t,v,d,(0.,o['opening'],0.,0) if entry else None))
            self.border(0.,edges,0.)
        elif mode==4:
            H=o['risers']*o['riser']
            self.gates=1
            self.stairs((0.,H,-o['tread']*o['risers']*.5),X,Z,o['opening'],o['tread'],o['risers'],H,0.,True)
        elif mode==5:
            if not paths: raise ValueError('沿输入折线需要一条或多条多边形线。请先接入 Curve 或 Resample 的输出。')
            for points,closed in paths: self.path(points,closed)
        else:
            if not info: raise ValueError('请把 NaRoof 03 的完整亭子、柱网与台基或台基输出接入第一输入。')
            self.border(*platform(info),o['margin'])
        self.drums={k:v for k,v in self.drums.items() if k in self.posts and self.posts[k][3]==1}
