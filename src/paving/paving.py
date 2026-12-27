"""NaPave. Work in metres, first station and left-to-right offset in a flat
strip, then sweep onto a horizontal centreline. No dependencies outside Python.
"""
from math import sin,cos,tan,pi,atan2,hypot,sqrt,ceil,floor,isfinite
from bisect import bisect_right
from random import Random
from collections import defaultdict

PARAMS=[
 ('场地与园路',[
    ('plan','铺设范围',0,('矩形庭地','弯曲园路','输入折线','双门合院')),
    ('length','长度（米）',6.28,1.6,36.,'{ plan == 2 }'),
    ('width','宽度（米）',4.68,1.,24.),
    ('bend','园路摆幅（米）',1.35,.35,6.,'{ plan != 1 }'),
    ('radius','转弯半径（米）',3.13,.5,18.,'{ plan == 0 } { plan == 3 }'),
    ('inset','墙心至铺地边（米）',.267,.1,.66,'{ plan != 3 }'),
    ('aisle','中轴甬路宽（米）',2.36,1.,4.8,'{ plan != 3 }'),
    ('reserve','亭座预留宽（米）',0.,0.,24.,'{ plan != 3 } { flower == 0 }'),
    ('opening','门脚净宽（米）',1.44447,.65,4.6,'{ plan != 3 }'),
    ('lead','门外延伸（米）',1.68,.38,8.,'{ plan != 3 }'),
    ('level','完成面标高（米）',0.,-15.,15.)
 ]),
 ('铺法与石材',[
    ('pattern','主铺法',2,('青石板错缝','金砖方铺','冰裂纹石板','卵石散铺')),
    ('module','石板目标边长（米）',.54,.2,1.3,'{ pattern == 3 plan != 3 }'),
    ('aspect','条石长宽比',1.85,1.25,3.5,'{ pattern != 0 plan != 3 }'),
    ('shift','青石板错缝',1,('对缝','二分之一','三分之一')),
    ('cobble','卵石直径（米）',.106,.06,.23,'{ pattern != 3 }'),
    ('joint','缝宽（毫米）',9.,2.,27.),
    ('chamfer','边角倒圆（毫米）',5.,0.,14.),
    ('thickness','面层与垫层总厚（米）',.118,.065,.35),
    ('relief','表面高差（毫米）',2.5,0.,9.),
    ('seed','石纹随机种子',73,0,65535),
    ('palette','石材配色',0,('黛青月白','暖砂赤陶','黑白素雅','素模'))
 ]),
 ('拼花与围边',[
    ('flower','中心拼花',1,('不设拼花','莲瓣团花','梅花团花')),
    ('size','拼花直径（米）',3.18,.52,6.6,'{ flower == 0 }'),
    ('petals','莲瓣数量',8,5,12,'{ flower != 1 }'),
    ('spacing','园路拼花间距（米）',4.2,1.1,12.,'{ flower == 0 } { plan == 0 } { plan == 3 }'),
    ('rotate','拼花旋转（度）',0.,-180.,180.,'{ flower == 0 }'),
    ('border','两侧围边',3,('不围边','素石收边','双线压边','回纹嵌边')),
    ('rim','单侧围边宽（米）',.307,.11,.64,'{ border == 0 }'),
    ('finish','封两端',True),
    ('repeat','回纹疏密',1.,.65,1.6,'{ border != 3 }')
 ]),
 ('精度与分件',[
    ('quality','建模精度',1,('轮廓','标准','精雕')),
    ('pick','输出构件',0,('完整铺地','垫层与灰缝','主铺石材','围边与回纹','中心拼花','甬路与门口','简化行走面')),
    ('unwrap','平铺 UV',True)
 ])
]
def defaults(): return {k:v for title,items in PARAMS for k,_,v,*_ in items}
SECTIONS=('all','bedding','field','border','flower','aisle','walk')
BASE={
 'mortar':(.089,.089,.075),'core':(.124,.15,.148),'slate':(.226,.282,.295),
 'brick':(.241,.234,.211),'granite':(.323,.351,.343),'river':(.415,.416,.355),
 'basalt':(.051,.07,.077),'pearl':(.774,.721,.555),'jade':(.093,.213,.19),
 'amber':(.599,.305,.097),'clay':(.398,.115,.061),'silver':(.492,.558,.532),
 'walk':(.396,.581,.521)}
def look(key,scheme):
    name,idx=key.rsplit('_',1)
    c=BASE[name]
    if scheme==3: return (.62,.61,.58)
    if scheme==1:
        r,g,b=c
        c=(r*1.15,g*.917,b*.71)
    if scheme==2:
        v=c[0]*.32+c[1]*.57+c[2]*.11
        c=(v*.976,v,v*1.04)
    return tuple(x*(.78+.073*int(idx)) for x in c)

def sub(a,b): return a[0]-b[0],a[1]-b[1]
def add(a,b): return a[0]+b[0],a[1]+b[1]
def mul(a,k): return a[0]*k,a[1]*k
def dist(a,b): return hypot(*sub(a,b))
def unit(v): return mul(v,1./hypot(*v))
def normal(t): return -t[1],t[0]
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def blend(a,b,t): return add(a,mul(sub(b,a),t))
def polar(r,a): return r*cos(a),r*sin(a)
def pairs(a): return zip(a,a[1:])
def edges(a): return zip(a,a[1:]+a[:1])
def rect(x,z,u,v): return [(x,z),(u,z),(u,v),(x,v)]
def area(poly): return sum(cross(p,q) for p,q in edges(poly))*.5
def clean(poly):
    q=[]
    for p in poly:
        if not q or dist(q[-1],p)>1e-6: q.append(p)
    if len(q)>1 and dist(q[0],q[-1])<1e-6: q.pop()
    return q
def clip(poly,n,c):
    pts=[]
    for a,b in edges(poly):
        d,e=dot(n,a)-c,dot(n,b)-c
        if d<=0.: pts.append(a)
        if (d<=0.)!=(e<=0.): pts.append(blend(a,b,d/(d-e)))
    return pts

def inset(poly,gap):
    if gap<1e-8: return poly
    # Shift each supporting line inward. A short edge can vanish at a corner.
    out=poly
    for a,b in edges(poly):
        n=normal(unit(sub(b,a)))
        out=clip(out,mul(n,-1),-dot(n,a)-gap)
        if len(out)<3: return []
    return clean(out)

def scatter(x0,y0,x1,y1,target,rng):
    # One jittered site per cell. Search only bins within twice the current
    # farthest corner. No diagonal neighbouring cells can cut beyond that.
    nx=max(1,round((x1-x0)/target))
    ny=max(1,round((y1-y0)/target))
    dx,dy=(x1-x0)/nx,(y1-y0)/ny
    sites={(i,j):(x0+(i+rng.uniform(.133,.867))*dx,y0+(j+rng.uniform(.14,.86))*dy)
           for j in range(ny) for i in range(nx)}
    for (i,j),p in sites.items():
        v=rect(x0,y0,x1,y1)
        for k in range(max(0,i-1),min(i+2,nx)):
            for l in range(max(0,j-1),min(j+2,ny)):
                if k==i and l==j: continue
                b=sites[k,l]
                v=clip(v,sub(b,p),dot(sub(b,p),blend(p,b,.5)))
        limit=2*max(dist(q,p) for q in v)+1.e-7
        for k in range(max(0,floor((p[0]-limit-x0)/dx)),min(nx,1+floor((p[0]+limit-x0)/dx))):
            for l in range(max(0,floor((p[1]-limit-y0)/dy)),min(ny,1+floor((p[1]+limit-y0)/dy))):
                if abs(k-i)<=1 and abs(l-j)<=1: continue
                b=sites[k,l]
                if dist(p,b)<limit:
                    v=clip(v,sub(b,p),dot(sub(b,p),blend(p,b,.5)))
        yield clean(v)

def hit(a,b,c,d):
    if any(max(a[k],b[k])+1.e-7<min(c[k],d[k]) or max(c[k],d[k])+1.e-7<min(a[k],b[k]) for k in (0,1)): return False
    def same(a,b,c,d): return cross(sub(b,a),sub(c,a))*cross(sub(b,a),sub(d,a))>1.e-12
    return not (same(a,b,c,d) or same(c,d,a,b))

class Route:
    def __init__(self,o,source):
        length,w=o['length'],o['width']
        self.y=o['level']
        self.lines=[]
        self.starts=[]
        self.L=0.
        self.curve=o['plan'] in (1,2)
        self.step=.084 if o['quality']==2 else .128
        if o['plan']==2:
            if not source: raise ValueError('请给第一个输入连接一条开放的水平折线。')
            if len(source)>320: raise ValueError('引导线最多接收 320 个顶点，请先简化。')
            self.y+=source[0][1]
            pts=[]
            for x,y,z in source:
                if not all(isfinite(v) for v in (x,y,z)) or abs(y-source[0][1])>.001:
                    raise ValueError('园路需要水平折线，请让所有顶点的 Y 坐标一致。')
                p=(x,z)
                if pts and dist(pts[-1],p)<1.e-5: continue
                if len(pts)>1 and dot(unit(sub(pts[-1],pts[-2])),unit(sub(p,pts[-1])))>1.-1e-9: pts.pop()
                pts.append(p)
        elif o['plan']==1:
            a=o['bend']
            pts=[(-length*.5,-a),(-length*.23,-a),(length*.23,a),(length*.5,a)]
        else: pts=[(-length*.5,0.),(length*.5,0.)]
        if len(pts)<2 or dist(pts[0],pts[-1])<.001:
            raise ValueError('请选择至少两个不同点组成的开放折线。')
        if len(pts)>65 or sum(dist(a,b) for a,b in pairs(pts))>96.:
            raise ValueError('单次园路最长 96 米，最多 64 段。')
        self.pts=pts
        tangents=[unit(sub(b,a)) for a,b in pairs(pts)]
        spans=[dist(a,b) for a,b in pairs(pts)]
        trims=[0.]
        angles=[0.]
        for i,(a,b) in enumerate(pairs(tangents),1):
            turn=atan2(cross(a,b),dot(a,b))
            if abs(turn)>pi*.87: raise ValueError('引导线接近折返，请把转角拉开。')
            angles.append(turn)
            trims.append(o['radius']*tan(abs(turn)*.5))
        trims.append(0.)
        for i,length in enumerate(spans):
            if trims[i]+trims[i+1]>length*.98:
                raise ValueError('转角放不下当前半径，请延长短段或减小转弯半径。')
        self.rmin=0.
        p=pts[0]
        for i,t in enumerate(tangents):
            q=sub(pts[i+1],mul(t,trims[i+1]))
            self.push(p,t,dist(p,q),0.)
            p=q
            if i+1<len(tangents):
                a=angles[i+1]
                radius=o['radius']
                if radius<w*.635+.06:
                    raise ValueError('弯道内侧会挤在一起，请增大转弯半径或减小路宽。')
                self.rmin=radius
                self.step=min(self.step,sqrt(.006*radius))
                self.push(q,t,abs(a)*radius,(1 if a>0 else -1)/radius)
                p=add(pts[i+1],mul(tangents[i+1],trims[i+1]))
        if self.L<1.2: raise ValueError('园路不足 1.2 米，请拉长引导线。')
        self.cuts=[0.]
        for s,(p,t,d,k) in zip(self.starts,self.lines):
            n=max(1,ceil(d/self.step)) if k else 1
            self.cuts.extend(s+d*j/n for j in range(1,n+1))
        if self.curve:
            boundary=[self.place(x,-w/2) for x in self.cuts]+[self.place(x,w/2) for x in reversed(self.cuts)]
            segments=list(edges(boundary))
            for i,(a,b) in enumerate(segments):
                for j in range(i+2,len(segments)):
                    if not i and j==len(segments)-1: continue
                    if hit(a,b,*segments[j]): raise ValueError('园路互相交叉，请移开折线或减小路宽。')
    def push(self,p,t,d,k):
        self.starts.append(self.L)
        self.lines.append((p,t,d,k))
        self.L+=d
    def place(self,s,z):
        i=max(0,bisect_right(self.starts,s)-1)
        p,t,d,k=self.lines[i]
        h=s-self.starts[i]
        if not k: return p[0]+h*t[0]-z*t[1],p[1]+h*t[1]+z*t[0]
        a=k*h
        x=sin(a)*(1./k-z)
        v=1./k-cos(a)*(1./k-z)
        return p[0]+t[0]*x-t[1]*v,p[1]+t[1]*x+t[0]*v
    def subdivide(self,poly):
        if not self.curve or not self.rmin: return poly
        out=[]
        for p,q in edges(poly):
            out.append(p)
            lo,hi=sorted((p[0],q[0]))
            if hi-lo<.04: continue
            cuts=self.cuts[bisect_right(self.cuts,lo+.0001):bisect_right(self.cuts,hi-.0001)]
            for s in cuts if p[0]<q[0] else reversed(cuts):
                out.append(blend(p,q,(s-p[0])/(q[0]-p[0])))
        return out

def average(poly):
    return tuple(sum(x)/len(poly) for x in zip(*poly))
def smooth(poly,t):
    return [v for p,q in edges(poly) for v in (blend(p,q,t),blend(q,p,t))]
def divide(a,b,k):
    return [a+(b-a)*i/k for i in range(k+1)]

class Paving:
    def __init__(self,o,source=None):
        self.o=o
        self.route=Route(o,source)
        self.L=self.route.L
        self.W=o['width']
        self.y=self.route.y
        self.q=o['quality']
        self.pick=o['pick']
        self.g=o['joint']*.001
        self.seed=int(o['seed'])
        self.rng=[Random(self.seed+13*k) for k in range(7)]
        self.points=[]
        self.groups=defaultdict(list)
        self.counts=[0]*len(SECTIONS)
        self.panel=0
        self.centres=[]
        self.walk_area=0.
        self.piece_id=0
        self.rim=o['rim'] if o['border'] else 0.
        self.court=o['plan']==3
        self.margin=o['inset'] if self.court else 0.
        self.frame=None
        self.approaches=[]
        self.L0=self.margin
        self.L1=self.L-self.margin
        self.half=self.W*.5-self.margin
        self.cap=self.rim if o['finish'] else 0.
        if self.L1-self.L0<2*self.cap+.34 or self.half<self.rim+.17:
            raise ValueError('留给铺地的空间不足，请放大场地或减小围边宽。')
        if self.court:
            if self.L1-self.L0-2*self.cap<o['aisle']+1.24 or self.half<self.rim+1.:
                raise ValueError('合院两侧空间不足，请加大尺寸或调窄中轴甬路。')
            if o['opening']>o['aisle']+.001:
                raise ValueError('门脚比中轴甬路更宽，请增大甬路宽度。')
            self.gatehalf=o['opening']*.5-.025
            self.gateend=self.W*.5+o['lead']
        if self.L*self.W>780. and self.pick!=6: raise ValueError('这片铺地过大，请分块生成。')
    def enabled(self,section): return self.pick==0 or self.pick==section
    def point(self,p,y):
        if self.frame:
            origin,t,n,c=self.frame
            u,v=sub(p,c)
            a,b=add(origin,add(mul(t,u),mul(n,v)))
        else: a,b=self.route.place(*p)
        return (a,self.y+y,b)
    def emit(self,sec,key,shade,pts,faces):
        start=len(self.points)
        if start+len(pts)>1750000: raise ValueError('石件过密，请缩小范围、增大石材尺寸或切换轮廓档。')
        self.points.extend(pts)
        self.counts[sec]+=1
        self.piece_id+=1
        # Foundation and walk pieces are independent of the preceding decorative panels.
        panel=0 if sec in (1,6) else self.panel
        self.groups[sec,key+'_'+str(shade)].append((start,self.piece_id,panel,faces))
    def foundation(self,x,z,u,v):
        # A connected, two-rail walk mesh. Keep each bend station as an edge.
        o=self.o
        self.walk_area+=(u-x)*(v-z)
        if not self.enabled(1) and self.pick!=6: return
        xs=[x]+[s for s in self.route.cuts if x+1.e-6<s<u-1.e-6]+[u]
        p=[self.point((s,t),0. if self.pick==6 else -.016) for s in xs for t in (z,v)]
        f=[(i,i+1,i+3,i+2) for i in range(0,len(p)-2,2)]
        if self.pick==6:
            self.emit(6,'walk',3,p,f)
            return
        n=len(p)
        p.extend(self.point((s,t),-o['thickness']) for s in xs for t in (z,v))
        f.extend([tuple(j+n for j in face[::-1]) for face in f])
        loop=list(range(0,n,2))+list(range(n-1,0,-2))
        f.extend((i+n,i,j,j+n) for i,j in edges(loop))
        self.emit(1,'mortar',2,p,f)
    def stone(self,sec,key,poly,gap=None,roundness=0.,height=0.,shade=None):
        if not self.enabled(sec) or len(poly)<3: return
        if area(poly)<0: poly=poly[::-1]
        gap=self.g if gap is None else gap
        if gap>0.: poly=inset(poly,gap*.5)
        if len(poly)<3 or area(poly)<.000014: return
        if roundness and self.q:
            poly=smooth(poly,roundness)
            if self.q==2: poly=smooth(poly,.205)
        mid=average(poly)
        radius=min(abs(cross(sub(mid,a),sub(b,a)))/max(1.e-10,dist(a,b)) for a,b in edges(poly))
        if radius<.00095: return
        face=height-self.rng[sec].random()*self.o['relief']*.001*(.6 if sec in (3,4) else 1.)
        idx=self.rng[sec].randrange(7) if shade is None else shade
        depth=min(.037,self.o['thickness']*.7)
        # Shape the stone in local metres before bending it around the path.
        rad=min(self.o['chamfer']*.001,radius*.24,.007) if self.q else 0.
        if sec in (3,4): rad=min(rad,radius*.146,.0027)
        base=poly if self.frame else self.route.subdivide(poly)
        square=len(poly)==4 and all(min(abs(a[0]-b[0]),abs(a[1]-b[1]))<1.e-7 for a,b in edges(poly))
        def ring(lift,shrink):
            if square and shrink:
                dx,dz=map(abs,sub(poly[0],mid))
                sx,sz=1.-radius*shrink/dx,1.-radius*shrink/dz
                return [self.point((mid[0]+(x-mid[0])*sx,mid[1]+(v-mid[1])*sz),lift) for x,v in base]
            return [self.point(blend(v,mid,shrink),lift) for v in base]
        rows=[ring(-depth,0.)]
        if roundness and self.q:
            rows.append(ring(face-.009,0.))
            rows.append(ring(face-.003,.147))
            if self.q==2: rows.append(ring(face-.00075,.31))
            rows.append(ring(face,.52))
        elif rad>1.e-5:
            rows.append(ring(face-rad,0.))
            if self.q==2: rows.append(ring(face-.255*rad,.265*rad/radius))
            rows.append(ring(face,rad/radius))
        else: rows.append(ring(face,0.))
        n=len(base)
        faces=[tuple(range(n))]
        for j in range(len(rows)-1):
            for k in range(n):
                a=j*n+k
                b=j*n+(k+1)%n
                faces.append((a,a+n,b+n,b))
        faces.append(tuple(range(n*(len(rows)-1),n*len(rows)))[::-1])
        self.emit(sec,key,idx,[p for row in rows for p in row],faces)
    def stripes(self,sec,key,x0,z0,x1,z1,pitch,offset=0.,gap=None):
        n=max(1,round((x1-x0)/pitch))
        cuts=divide(x0,x1,n)
        if n>1 and offset:
            cuts=[x0]+[x0+(x1-x0)*(i+offset)/n for i in range(n)]+[x1]
        for a,b in pairs(cuts):
            self.stone(sec,key,rect(a,z0,b,z1),gap)

    def field(self,x0,z0,x1,z1,mode=None,sec=2,across=False):
        if x1-x0<.021 or z1-z0<.021: return
        self.panel+=1
        if not self.enabled(sec): return
        o=self.o
        if mode is None: mode=o['pattern']
        scale=o['module']
        if mode<2:
            # Fit whole courses. Half and third bonds only change the head joints.
            a,b,c,d=(z0,x0,z1,x1) if across else (x0,z0,x1,z1)
            if mode==1:
                # Square brickwork, with the excess split between opposite edges.
                def square(lo,hi):
                    n=max(1,floor((hi-lo)/scale))
                    side=(hi-lo-scale*n)*.5
                    if side<scale*.25:
                        if n==1: return [lo,hi]
                        n-=1
                        side+=scale*.5
                    return [lo]+[lo+side+j*scale for j in range(n+1)]+[hi]
                for u,v in pairs(square(a,c)):
                    for l,h in pairs(square(b,d)):
                        self.stone(sec,'brick',rect(u,l,v,h))
                return
            n=max(1,round((d-b)/scale))
            for j,(l,h) in enumerate(pairs(divide(b,d,n))):
                offset=((j%2)*.5 if o['shift']==1 else (j%3)/3. if o['shift']==2 else 0.)
                pitch=scale*o['aspect']
                if not across:
                    self.stripes(sec,'slate',a,l,c,h,pitch,offset)
                else:
                    count=max(1,round((c-a)/pitch))
                    cuts=divide(a,c,count)
                    if count>1 and offset:
                        cuts=[a]+[a+(c-a)*(i+offset)/count for i in range(count)]+[c]
                    for u,v in pairs(cuts): self.stone(sec,'slate',rect(l,u,h,v))
        else:
            rng=Random(self.seed+self.panel*371)
            if mode==3: scale=o['cobble']
            estimate=(x1-x0)*(z1-z0)/scale**2
            if estimate>(16000 if self.q==2 else 32500) and self.q:
                raise ValueError('卵石数量太多，请增大直径或分区铺设。')
            if not self.q and mode==3: scale=max(.24,scale)
            for cell in scatter(x0,z0,x1,z1,scale,rng):
                if mode==2:
                    self.stone(sec,rng.choice(('granite','granite','slate','granite','river')),cell)
                else:
                    tone=rng.choice(('river','slate','silver','granite','river','core','brick'))
                    self.stone(sec,tone,cell,min(.006,self.g*.58),.222)
    def edging(self,x,z,u,v,along):
        if not self.rim or min(u-x,v-z)<.012: return
        self.panel+=1
        if not self.enabled(3): return
        length,t=(u-x,v-z) if along else (v-z,u-x)
        def local(a,b,c,d):
            return rect(x+a,z+b,x+c,z+d) if along else rect(x+b,z+a,x+d,z+c)
        def row(key,lo,hi,step,gap):
            for a,b in pairs(divide(0.,length,max(1,round(length/step)))):
                self.stone(3,key,local(a,lo*t,b,hi*t),gap)
        style=self.o['border']
        g=min(self.g,.011)
        if style==1:
            row('core',0.,1.,.72,g)
            return
        row('basalt',0.,.165,.63,g*.62)
        row('basalt',.835,1.,.63,g*.62)
        row('pearl',.165,.236,.57,g*.39)
        row('pearl',.764,.835,.57,g*.39)
        if style==2 or not self.q or t<.143:
            row('jade' if style==3 else 'core',.236,.764,.425,g*.67)
            return
        # A continuous square-return fret made of non-overlapping stone runs.
        n=max(1,round(length/(t*.79)*self.o['repeat']))
        pitch=length/n
        cell=t*.528/7.
        motif=['111111111','000000001','001111101','001000101','101011101','101000001','101111111']
        for i in range(n):
            for j,line in enumerate(motif):
                start=0
                for k in range(1,10):
                    if k<9 and line[k]==line[start]: continue
                    colour='pearl' if line[start]=='1' else 'basalt'
                    a,b=pitch*(i+start/9),pitch*(i+k/9)
                    lo=t*.236+j*cell
                    self.stone(3,colour,local(a,lo,b,lo+cell),min(.0018,.09*cell),shade=3)
                    start=k

    def panel_flower(self,cx,cy,rad):
        self.centres.append((cx,cy,rad))
        self.panel+=1
        if not self.enabled(4): return
        o=self.o
        lotus=o['flower']==1
        count=o['petals'] if lotus else 5
        start=o['rotate']*pi/180.-pi*.5
        step=2*pi/count
        quality=self.q
        def p(r,t): return (cx+rad*r*cos(t),cy+rad*r*sin(t))
        if self.route.rmin:
            # A round inlay stays circular at a bend. Only the outside
            # spandrels conform to the curved edges of the square panel.
            origin=self.route.place(cx,cy)
            n=unit(sub(self.route.place(cx,cy+1.),origin))
            t=(n[1],-n[0])
            self.frame=(origin,t,n,(cx,cy))
        # Four stone spandrels marry a circular medallion to a square field.
        N=(32,80,120)[quality]
        gap=min(self.g*.62,.005,rad*.006)
        scale=(.163,.076,.053)[quality]/rad
        for a,b in pairs(divide(-pi*.25,pi*1.75,N)):
            def far(theta):
                q=p(1.057/max(abs(cos(theta)),abs(sin(theta))),theta)
                if not self.frame: return q
                origin,t,n,c=self.frame
                u=sub(self.route.place(*q),origin)
                return add(c,(dot(u,t),dot(u,n)))
            self.stone(4,'slate',[p(1.,a),far(a),far(b),p(1.,b)],gap)
        def fan(key,r,s,a,b,c,d,rounded=0.,g=gap,shade=None):
            poly=[p(r,a),p(s,c),p(s,d),p(r,b)]
            self.stone(4,key,poly,g,rounded,shade=shade)
        def band(r,s,colors,n,rounded=0.,rot=0.):
            for i,(a,b) in enumerate(pairs(divide(start+rot,start+rot+2*pi,n))):
                fan(colors[i%len(colors)],r,s,a,b,a,b,rounded,min(gap,rad*(s-r)*.127))
        band(.963,1.,['basalt'],N)
        band(.934,.963,['pearl'],N,rot=pi/N)
        band(.841,.934,['jade','jade','pearl','amber','pearl','jade'],count*12,.126)
        band(.814,.841,['basalt'],N)
        band(.782,.814,['pearl'],N)
        band(.741,.782,['clay' if lotus else 'jade'],N)
        # Petals are bounded by two curves. Split each course into a light
        # outline, stone heart, dark ground, and a second whorl of leaves.
        def profile(r):
            t=(r-.143)/(.741-.143)
            if lotus:
                wide=.046+.811*max(0.,sin(pi*t**1.32))**.822
            else:
                wide=.133+.767*max(0.,sin(pi*t**1.45))**.453
            line=min(.11,wide*.205)
            vein=min(.066,wide*.24)
            half=1.-wide
            leaf=(half*.81 if lotus else half*.70)*max(0.,sin(pi*max(0.,t-.34)/.66))**.7
            leaf=max(.018,min(half*.74,leaf))
            return [0.,vein,wide-line,wide,1.-leaf,1.]
        rows=max(7,round(.6/scale))
        for i in range(count):
            centre=start+i*step
            for side in (-1.,1.):
                for r,s in pairs(divide(.143,.741,rows)):
                    a,b=profile(r),profile(s)
                    tones=['amber' if lotus else 'clay','pearl' if lotus else 'clay',
                           'silver' if lotus else 'pearl','basalt','jade' if lotus else 'silver']
                    for j,key in enumerate(tones):
                        l,h=a[j],a[j+1]
                        u,v=b[j],b[j+1]
                        n=max(1,round((h-l+v-u)*.25*step*(r+s)*.5/scale))
                        def angle(left,right,k): return centre+side*step*.5*(left+(right-left)*k/n)
                        for k in range(n):
                            fan(key,r,s,angle(l,h,k),angle(l,h,k+1),angle(u,v,k),angle(u,v,k+1),
                                .157 if j in (1,3,4) else .082,min(gap,.0032))
        band(.105,.143,['amber'],count*3,.112)
        band(.064,.105,['basalt','pearl','basalt'],count*3,.19)
        self.stone(4,'amber',[p(.064,t*2*pi/24) for t in range(24)],gap,.095,shade=5)
        self.frame=None

    def paved(self,a,b,c,d):
        if not self.o['flower'] or self.pick in (1,6):
            self.field(a,b,c,d)
            return
        w,h=c-a,d-b
        n=max(1,round(w/self.o['spacing'])) if self.route.curve else 1
        n=min(n,max(1,int(w/(min(h,self.o['size'])*1.15))))
        placement=None
        span=w/n
        if self.court:
            block=max(self.o['reserve'],self.o['aisle'])*.5
            lo,hi=(a,self.L*.5-block) if c<self.L*.5 else (self.L*.5+block,c)
            placement=(lo+hi)*.5
            span=hi-lo
        radius=min(self.o['size']*.5,min(span,h)*.46)
        if self.route.rmin: radius=min(radius,self.route.rmin*.42)
        if radius<.215: raise ValueError('留给拼花的净宽过小，请减小围边或关闭中心拼花。')
        k=radius*1.057
        cy=(b+d)*.5
        prev=a
        for j in range(n):
            x=placement if placement is not None else a+(j+.5)*w/n
            self.field(prev,b,x-k,d)
            self.field(x-k,b,x+k,cy-k)
            self.field(x-k,cy+k,x+k,d)
            self.panel_flower(x,cy,radius)
            prev=x+k
        self.field(prev,b,c,d)

    def build(self):
        a,c=self.L0,self.L1
        b,d=-self.half,self.half
        t=self.rim
        x,u=a+self.cap,c-self.cap
        z,v=b+t,d-t
        if self.court and self.pick==6:
            # Shared threshold vertices remove the T-junction with both approaches.
            mid=self.L*.5
            l,h=mid-self.gatehalf,mid+self.gatehalf
            coords=[(s,t) for s in (a,l,h,c) for t in (b,d)]
            coords.extend([(l,-self.gateend),(h,-self.gateend),(l,self.gateend),(h,self.gateend)])
            self.walk_area=(c-a)*(d-b)+(self.gateend-d)*4.*self.gatehalf
            self.approaches=[self.point((mid,sign*self.gateend),0.) for sign in (-1,1)]
            self.emit(6,'walk',3,[self.point(p,0.) for p in coords],
                      [(0,1,3,2),(2,3,5,4),(4,5,7,6),(8,2,4,9),(3,10,11,5)])
            return self
        self.foundation(a,b,c,d)
        if self.cap:
            self.edging(a,z,x,v,False)
            self.edging(u,z,c,v,False)
        if not self.court:
            self.edging(a,b,c,z,True)
            self.edging(a,v,c,d,True)
            self.paved(x,z,u,v)
        else:
            mid=self.L*.5
            g=self.gatehalf
            left,right=mid-self.o['aisle']*.5,mid+self.o['aisle']*.5
            for l,h in [(b,z),(v,d)]:
                self.edging(a,l,mid-g,h,True)
                self.edging(mid+g,l,c,h,True)
            self.paved(x,z,left,v)
            self.paved(right,z,u,v)
            self.field(left,z,right,v,0,5,True)
            for side in (-1,1):
                r,s=sorted([side*d,side*self.gateend])
                self.foundation(mid-g,r,mid+g,s)
                r,s=sorted([side*v,side*self.gateend])
                self.field(mid-g,r,mid+g,s,0,5,True)
                self.approaches.append(self.point((mid,side*self.gateend),0.))
        if not self.points: raise ValueError('当前设置没有所选构件，请打开相应选项或改成完整铺地。')
        return self

    def data(self):
        m=dict(pave_length=self.L,pave_width=self.W,pave_level=self.y,pave_area=self.walk_area,
               pave_start=self.point((0.,0.),0.),pave_end=self.point((self.L,0.),0.),
               pave_bends=len(self.route.lines)//2,pave_radius=self.route.rmin,
               pave_stones=sum(self.counts[2:6]),pave_flowers=len(self.centres),
               pave_diameter=self.centres[0][2]*2. if self.centres else 0.)
        for i,v in enumerate(self.counts[1:],1): m['pave_'+SECTIONS[i]+'_pieces']=v
        for i,(x,z,r) in enumerate(self.centres):
            m['flower%d_centre'%(i+1)]=self.point((x,z),0.)
        if self.court:
            m.update(pave_passage=self.gatehalf*2.,pave_front=self.approaches[1],pave_rear=self.approaches[0])
        return m
