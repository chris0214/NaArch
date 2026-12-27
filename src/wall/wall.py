"""NaWall. Local XY is the elevation, local +Z is the right face of each run.
Geometry in metres. The opening boundary drives the wall, trim, brickwork and mullions.
"""
from math import sin,cos,pi,atan2,acos,asin,ceil,floor,hypot,sqrt,radians,isfinite
from collections import defaultdict
from random import Random
from types import SimpleNamespace as NS
if 'roof' not in globals():
    import roof
    from screen import lattice,ice_cells
X,Y,Z=roof.X,roof.Y,roof.Z
ma,sub,add,mul,unit,dot,cross,lerp=roof.ma,roof.sub,roof.add,roof.mul,roof.unit,roof.dot,roof.cross,roof.lerp
Mesh,seq,box,clamp=roof.Mesh,roof.seq,roof.box,roof.clamp
SECTIONS=('all','body','plinth','gate','window','lattice','cap','proxy')
PARAMS=[
 ('院墙与路线',[
    ('plan','围合方式',0,('直墙','转角墙','三面围合','四面合院','输入折线')),
    ('length','正面长度（米）',11.8,3.,36.,'{ plan == 4 }'),
    ('depth','侧墙长度（米）',8.4,2.2,26.,'{ plan == 0 } { plan == 4 }'),
    ('turn','转角（度）',90.,28.,116.,'{ plan != 1 }'),
    ('height','墙身高度（米）',2.97,1.5,5.8),
    ('thick','墙身厚度（米）',.354,.17,.64),
    ('socle','墙脚高度（米）',.467,.16,.93),
    ('brick','墙脚逐块砌砖',True),
    ('block','青砖长度（米）',.405,.21,.83,'{ brick == 0 }'),
    ('ends','端头与转角加垛',True),
    ('paint','墙面配色',0,('粉墙黛瓦','暖白青灰','灰墙栗木','素模')),
    ('elevate','整体升降（米）',0.,-15.,15.)
 ]),
 ('园林门洞',[
    ('gate','门洞形制',1,('不设门洞','月洞门','海棠门','八角门','圆角方门')),
    ('gateside','开门墙段',1,1,96,'{ gate == 0 } { plan == 0 }'),
    ('center','门心位置（沿墙比例）',.5,0.,1.,'{ gate == 0 }'),
    ('width','门洞最宽处（米）',2.56,1.3,4.6,'{ gate == 0 }'),
    ('foot','门脚净宽比例',.55,.46,.75,'{ gate == 0 } { gate == 4 }'),
    ('doorheight','门洞净高（米）',2.42,1.25,4.4,'{ gate == 0 } { gate == 1 }'),
    ('trim','门套宽度（米）',.199,.09,.36,'{ gate == 0 }'),
    ('voussoirs','分块砖券',True,'{ gate == 0 }'),
    ('rear','对面墙同时开门',False,'{ gate == 0 } { plan != 3 }')
 ]),
 ('漏窗与棂花',[
    ('windows','漏窗布置',1,('不设漏窗','全墙均排','仅开门墙段','仅无门墙段')),
    ('spacing','目标窗距（米）',2.53,1.26,5.8,'{ windows == 0 }'),
    ('winwidth','漏窗净宽（米）',1.23,.52,2.,'{ windows == 0 }'),
    ('winy','窗心离地（米）',1.491,.68,3.3,'{ windows == 0 }'),
    ('shape','窗洞轮廓',5,('圆形','海棠形','八角形','圆角方形','逐窗轮换','左右对称'),'{ windows == 0 }'),
    ('pattern','棂花做法',5,('透空不设棂','套方纹','冰裂纹','六角锦','四瓣连钱','逐窗轮换'),'{ windows == 0 }'),
    ('density','纹样间距（米）',.264,.16,.43,'{ pattern == 0 } { windows == 0 }'),
    ('bar','棂条宽度（米）',.034,.018,.061,'{ pattern == 0 } { windows == 0 }'),
    ('seed','冰裂纹种子',31,0,9999,'{ windows == 0 }'),
    ('sill','窗下挑台',True,'{ windows == 0 }')
 ]),
 ('墙帽与输出',[
    ('quality','建模精度',1,('轮廓','标准','精雕')),
    ('capping','墙帽形式',1,('平压顶','双坡瓦顶','起伏云墙')),
    ('over','单侧出檐（米）',.224,.11,.43),
    ('arch','瓦面举高（米）',.172,.073,.367,'{ capping == 0 }'),
    ('peak','端部起翘（米）',.183,0.,.53,'{ capping == 0 }'),
    ('wave','起伏高度（米）',.48,.13,1.1,'{ capping != 2 }'),
    ('waves','每段起伏次数',2,1,4,'{ capping != 2 }'),
    ('pitch','瓦垄间距（米）',.168,.118,.248,'{ capping == 0 }'),
    ('tiles','铺设瓦件',True,'{ capping == 0 }'),
    ('pick','输出构件',0,('完整院墙','墙身与洞口','墙脚与墙垛','门洞砖套','漏窗边框','镂空棂花','墙帽与瓦件','简化阻挡墙')),
    ('segment','单看墙段（零为全部）',0,0,96),
    ('unwrap','平铺 UV',True)
 ])
]
def defaults(): return {item[0]:item[2] for _,items in PARAMS for item in items}
def pairs(v): return zip(v,v[1:])
def closed(v): return v+[v[0]]
def mix(a,b,u): return a+(b-a)*u
def mix2(a,b,u): return mix(a[0],b[0],u),mix(a[1],b[1],u)
def delta(a,b): return (a[0]-b[0],a[1]-b[1])
def det(a,b): return a[0]*b[1]-a[1]*b[0]
def l2(a,b): return hypot(a[0]-b[0],a[1]-b[1])
def flat(a): return a[0],a[2]
def path(o,source):
    plan=o['plan']
    if plan==4:
        if not source: raise ValueError('请将一条平面多边形折线接到第一个输入。')
        return source
    w,d=o['length']/2,o['depth']
    if plan==0: return [(-w,0.,0.),(w,0.,0.)],False
    if plan==1:
        t=radians(o['turn'])
        return [(-w,0.,d/2),(w,0.,d/2),(w+cos(t)*d,0.,d/2-sin(t)*d)],False
    pts=[(-w,0.,d/2),(w,0.,d/2),(w,0.,-d/2),(-w,0.,-d/2)]
    return ([pts[-1]]+pts[:3],False) if plan==2 else (pts,True)
def touch(a,b,c,d):
    if any(max(a[k],b[k])+1e-7<min(c[k],d[k]) or max(c[k],d[k])+1e-7<min(a[k],b[k]) for k in (0,1)): return False
    def test(a,b,c,d):
        return det(delta(b,a),delta(c,a))*det(delta(b,a),delta(d,a))<=1e-12
    return test(a,b,c,d) and test(c,d,a,b)

def contour(style,n):
    """Counterclockwise, starting at the rightmost point, with exact cardinal vertices."""
    if style==3:
        a=sqrt(2.)-1.
        return [(1,0),(1,a),(a,1),(0,1),(-a,1),(-1,a),(-1,0),(-1,-a),(-a,-1),(0,-1),(a,-1),(1,-a)]
    if style==4:
        q=[(1.,0.)]+[(.75+.25*cos(pi*t*.5),.75+.25*sin(pi*t*.5)) for t in seq(max(3,n//10))]
        return [(x,y) for i in range(4) for a,b in q for x,y in [((a,b),(-b,a),(-a,-b),(b,-a))[i]]]
    def radial(t):
        # Four lobes with smooth, recessed shoulders.
        k=1.-.18*sin(2*t)**4 if style==2 else 1.
        return k*cos(t),k*sin(t)
    return [radial(i*2*pi/n) for i in range(n)]

def silhouette(style,n,gate,foot):
    loop=contour(style,n)
    if not gate: return closed(loop),1.
    if style==4:
        upper=[p for p in loop if p[1]>=-1.e-9]
        return [(1.,-1.)]+upper+[(-1.,-1.)],1.
    # The lower arc meets the ground exactly at the requested clear chord.
    upper=loop[:len(loop)//2+1]
    if style==1:
        phi=acos(foot)
        arc=[(cos(phi*t),sin(phi*t)) for t in seq(max(3,ceil(n*phi/(2*pi))))][1:]
        return [(x,-y) for x,y in arc[::-1]]+upper+[(-x,-y) for x,y in arc],sqrt(1.-foot**2)
    tail=[upper[0]]
    for p,q in pairs(upper):
        if q[0]<=foot:
            tail.append((foot,mix(p[1],q[1],(p[0]-foot)/(p[0]-q[0]))))
            break
        tail.append(q)
    return [(x,-y) for x,y in tail[:0:-1]]+upper+[(-x,-y) for x,y in tail[1:]],tail[-1][1]

def normals(poly,isgate):
    out=[]
    for a,b in pairs(poly):
        d=l2(a,b)
        out.append(((b[1]-a[1])/d,(a[0]-b[0])/d))
    result=[]
    for i in range(len(poly)):
        a,b=out[i-1],out[i%len(out)]
        if isgate and i in (0,len(out)):
            result.append((1./(b[0] if i==0 else a[0]),0.))
        else:
            k=1.+a[0]*b[0]+a[1]*b[1]
            result.append(((a[0]+b[0])/k,(a[1]+b[1])/k))
    return result

class Opening:
    def __init__(self,w,gate,style,x,width,number,pattern=0):
        o=w.o
        self.gate,self.style,self.x,self.width,self.num,self.pattern=gate,style,x,width,number,pattern
        self.trim=o['trim'] if gate else min(.121,width*.094)
        shape,depth=silhouette(style,(40,96,160)[o['quality']],gate,o['foot'])
        self.rx=width/2
        self.ry=self.rx if style==1 else o['doorheight']/(1.+depth) if gate else self.rx*(.902 if style==4 else 1.)
        self.y=self.ry*depth if gate else o['winy']
        self.loop=[(x+u*self.rx,self.y+v*self.ry) for u,v in shape]
        self.ns=normals(self.loop,gate)
        if style==1 and gate:
            # Redistribute the lower arcs between the equator and their own
            # ground chords. Offsetting along a radius would bury the last bricks.
            outer=self.rx+self.trim
            scale=asin(self.y/outer)/acos(o['foot'])
            for i,(u,v) in enumerate(shape):
                if v>=-1e-9: continue
                t=asin(-v)*scale
                dx=(outer*cos(t)-self.rx*abs(u))/self.trim
                dy=(-outer*sin(t)-v*self.rx)/self.trim
                self.ns[i]=(dx if u>0 else -dx,0. if i in (0,len(shape)-1) else dy)
        if style==2:
            # Keep deep notches in a lobed rim from folding over at the shoulders.
            self.ns=[(u,v*min(1.,self.ry/self.rx)*(clamp(1.+v/depth,0.,1.) if gate else 1.)) for u,v in shape]
        self.lengths=[0.]
        for a,b in pairs(self.loop): self.lengths.append(self.lengths[-1]+l2(a,b))
        self.total=self.lengths[-1]
        self.top=self.y+self.ry
        self.foot=self.loop[0][0]-self.loop[-1][0]
        if self.top+self.trim+.047>w.H:
            raise ValueError('洞口顶部空间不足，请提高墙身或调小门窗尺寸。')
        if not gate and self.y-self.ry-self.trim<o['socle']+.091:
            raise ValueError('漏窗下沿太低，请提高窗心、调小窗宽或降低墙脚。')
    def row(self,dist):
        return [(x+dist*a,y+dist*b) for (x,y),(a,b) in zip(self.loop,self.ns)]
    def half_at(self,y,offset=0.):
        xs=[]
        for (x,v),(z,t) in pairs(self.row(offset)):
            if min(v,t)-1.e-8<=y<=max(v,t)+1.e-8 and abs(t-v)>1e-10:
                xs.append(mix(x,z,(y-v)/(t-v)))
        return max(xs)-self.x if xs else 0.

class Run:
    def __init__(self,w,i,p,q,na,nb,first,last):
        self.w,self.i,self.p=w,i,p
        self.t=unit(sub(q,p))
        self.n=cross(self.t,Y)
        self.L=l2(flat(p),flat(q))
        self.a,self.b=dot(na,self.t),dot(nb,self.t)
        self.first,self.last=first,last
        self.openings=[]
        self.gate=None
        self.margin=w.D*(max(abs(self.a),abs(self.b))+.4)+.145
        if self.L<max(.85,self.margin*2+.12) or self.L-abs(self.a-self.b)*(w.W+.15)<.41:
            raise ValueError('第 %d 段太短，转角会挤在一起。请加长这一段或减小墙厚及出檐。'%i)
    def pos(self,x,y,z):
        return ma(ma(ma(self.p,self.t,x),Y,y),self.n,z)
    def end(self,side,z):
        return self.L+self.b*z if side else self.a*z
    def point(self,x,y,z):
        # A square datum for openings, with a mitre only at the ends.
        if abs(x)<1e-8: x=self.a*z
        elif abs(x-self.L)<1e-8: x+=self.b*z
        return self.pos(x,y,z)
    def make_openings(self,isgate):
        w=self.w
        o=w.o
        intervals=[(self.margin,self.L-self.margin)]
        if isgate:
            clearance=o['width']*.5+o['trim']+.126
            if self.L<2*(self.margin+clearance):
                raise ValueError('第 %d 段放不下门套，请加长该段或减小门宽。'%self.i)
            x=clamp(o['center']*self.L,self.margin+clearance,self.L-self.margin-clearance)
            self.gate=Opening(w,True,o['gate'],x,o['width'],len(w.gates)+1)
            w.gates.append((self,self.gate))
            self.openings.append(self.gate)
            intervals=[(self.margin,x-clearance),(x+clearance,self.L-self.margin)]
        if o['windows'] not in (1,2 if isgate else 3): return
        width=o['winwidth']
        mincell=width+min(.242,.188*width)+.29
        for a,b in intervals:
            count=min(max(1,round((b-a)/o['spacing'])),max(0,floor((b-a)/mincell)))
            for j in range(count):
                idx=w.windows
                shape=o['shape']+1
                if o['shape']==4: shape=(1,3,2,4)[idx%4]
                if o['shape']==5: shape=(1,3,2,4)[min(j,count-1-j)%4] if not isgate else (1,3,2,4)[(j if b<x else count-1-j)%4]
                pattern=o['pattern'] if o['pattern']!=5 else (4,2,3,1)[idx%4]
                op=Opening(w,False,shape,a+(b-a)*(j+.5)/count,width,idx+1,pattern)
                self.openings.append(op)
                w.windows+=1
        self.openings.sort(key=lambda h:h.x)

def wall_solid(r,m,proxy):
    """An indexed, closed shell for this wall run. One fan per quadrant.
    The only boundaries at an adjoining cell are its two vertical edges; indices
    are welded across cells. Gates omit the bottom chord and have no threshold.
    """
    D,H=r.w.D,r.w.H
    cache={}
    def vert(p,face):
        key=round(p[0],9),round(p[1],9),face
        if key not in cache:
            cache[key]=len(m.points)
            m.points.append(r.point(p[0],p[1],face*D))
        return cache[key]
    def surfaces(poly):
        for sign in (1,-1):
            f=tuple(vert(p,sign) for p in poly)
            m.groups['plaster'].append(f if sign==1 else f[::-1])
    def edge(a,b,reveal=False):
        f=(vert(b,1),vert(a,1),vert(a,-1),vert(b,-1))
        m.groups['reveal' if reveal else 'plaster'].append(f[::-1] if reveal else f)
    holes=([r.gate] if r.gate else []) if proxy else r.openings
    marks=[0.]+[(a.x+a.rx+a.trim+b.x-b.rx-b.trim)*.5 for a,b in pairs(holes)]+[r.L]
    for i,(x0,x1) in enumerate(pairs(marks)):
        bl,br,tr,tl=(x0,0.),(x1,0.),(x1,H),(x0,H)
        edge(tr,tl)
        if not i: edge(tl,bl)
        if i==len(marks)-2: edge(br,tr)
        if not holes:
            surfaces([bl,br,tr,tl])
            edge(bl,br)
            continue
        h=holes[i]
        poly=h.loop if proxy else h.row(.012)
        if h.gate:
            edge(bl,poly[-1])
            edge(poly[0],br)
        else: edge(bl,br)
        prev=None if h.gate else br
        for a,b in pairs(poly):
            up=a[1]+b[1]>=2*h.y
            right=a[0]+b[0]>=2*h.x
            corner=(tr if right else tl) if up else (br if right else bl)
            if prev and prev!=corner: surfaces([a,prev,corner])
            surfaces([a,corner,b])
            edge(a,b,True)
            prev=corner

def skin_loop(m,key,rows):
    # No coincident cut caps at the seam of a closed sweep.
    start=len(m.points)
    m.skin(key,rows,False)
    n=len(rows[0])
    last=start+n*(len(rows)-1)
    for j in range(n):
        k=(j+1)%n
        m.groups[key].append((last+j,last+k,start+k,start+j))

def rim(m,h,D,detail,split):
    trim=h.trim
    base=h.loop
    def section(i,j,f,profile):
        v=mix2(base[i],base[j],f)
        n=mix2(h.ns[i],h.ns[j],f)
        return [(v[0]+x*n[0],v[1]+x*n[1],z) for x,z in profile]
    def band(name,x0,x1,z0,z1,bevel=0.,start=0.,end=None):
        if end is None: end=h.total
        profile=[((x0+x1)/2-u,(z0+z1)/2+v) for u,v in box((x1-x0)*.5,(z1-z0)*.5,bevel)]
        rows=[]
        for i,(a,b) in enumerate(pairs(h.lengths)):
            if b<=start+1e-8 or a>=end-1e-8: continue
            if not rows: rows.append(section(i,i+1,clamp((start-a)/(b-a),0.,1.),profile))
            rows.append(section(i,i+1,clamp((end-a)/(b-a),0.,1.),profile))
        if not h.gate and start==0. and end==h.total:
            skin_loop(m,name,rows[:-1])
        elif len(rows)>1: m.skin(name,rows)
    # Lining is just inside the plaster cut. Front and rear profiles use the same chord.
    band('liner',0.,.029,-D-.028,D+.028,.004)
    for s in (-1,1):
        def layer(key,a,b,l,z,rad=.004,start=0.,end=None):
            band(key,a*trim,b*trim,min(s*(D+l),s*(D+z)),max(s*(D+l),s*(D+z)),rad,start,end)
        layer('mortar',.044,.99,-.006,.018)
        layer('bevel',0.,.16,.017,.062,.007)
        layer('fillet',.148,.22,.019,.052)
        layer('outer',.834,1.,.006,.055,.006)
        if detail:
            layer('fillet',.785,.851,.015,.036,.003)
            layer('line',.951,1.015,.009,.032,.003)
        if not split:
            layer('brick',.207,.807,.012,.042)
            continue
        count=round(h.total/(.137 if h.gate else .104))
        if h.gate and count%2==0: count+=1
        for i in range(count):
            key='keystone' if h.gate and i==count//2 else ('brick','brick','brick_alt','brick','brick_light')[i%5]
            layer(key,.206,.815,.014,.054 if key=='keystone' else .042,.002,
                  h.total*i/count+.002,h.total*(i+1)/count-.002)

def clip_lines(a,b,loop):
    """Intersection of a segment and a possibly concave frame, via its sorted crossings."""
    v=delta(b,a)
    if hypot(*v)<1e-7: return
    cuts=[0.,1.]
    for p,q in pairs(loop):
        w=delta(q,p)
        d=det(v,w)
        if abs(d)<1e-11: continue
        t=det(delta(p,a),w)/d
        u=det(delta(p,a),v)/d
        if -1e-8<=u<=1.+1e-8 and 0.<t<1.: cuts.append(t)
    cuts.sort()
    for ta,tb in pairs(cuts):
        if tb-ta<1e-7: continue
        x,y=mix2(a,b,(ta+tb)*.5)
        if sum(1 for (u,l),(v,h) in pairs(loop) if (l>y)!=(h>y) and x<u+(v-u)*(y-l)/(h-l))%2:
            yield mix2(a,b,ta),mix2(a,b,tb)

def motifs(h,o):
    # All networks overrun the opening. Trim the bars to the actual profile at the end.
    k=h.pattern
    a=o['density']
    rad=h.rx+.033
    def p(x,y): return h.x+x,h.y+y
    if k in (1,2):
        w=rad*2
        if k==1:
            runs=lattice(w,w,1,a*.548)
        else:
            seen=set()
            def cracks():
                for cell in ice_cells(w,w,a,o['seed']+17*h.num):
                    for start,end in pairs(closed(cell)):
                        key=tuple(sorted((tuple(round(t,6) for t in start),tuple(round(t,6) for t in end))))
                        if key in seen: continue
                        seen.add(key)
                        yield start,end
            runs=cracks()
        for (x,y),(u,v) in runs: yield p(x-rad,y-rad),p(u-rad,v-rad)
    elif k==3:
        r=a*.603
        dy=sqrt(3)*r
        n=ceil(rad/r)+2
        for i in range(-n,n+1):
            for j in range(-n,n+1):
                x,y=1.5*i*r,(j+.5*(i%2))*dy
                if abs(x)>rad+r or abs(y)>rad+r: continue
                pts=[p(x+r*cos(t*pi/3),y+r*sin(t*pi/3)) for t in range(4)]
                yield from pairs(pts)

def coin_bars(m,h,o,width,bound):
    # Each coin is one circular sweep. Cut only where it crosses the window,
    # then reunite pieces that are contiguous across the first angular sample.
    d=o['density']*1.16
    radius=d/sqrt(2.)
    n=ceil((h.rx+.033)/d)+1
    count=(20,40,64)[o['quality']]
    profile=box(width/2,.0465,.003 if o['quality'] else 0.)
    circle=[(radius*cos(2*pi*t/count),radius*sin(2*pi*t/count)) for t in range(count)]
    for i in range(-n,n+1):
        for j in range(-n,n+1):
            x,y=h.x+i*d,h.y+j*d
            if hypot(i*d,j*d)>h.rx*1.45+radius+.04: continue
            pts=[(x+dx,y+dy) for dx,dy in circle]
            arcs=[]
            for a,b in pairs(closed(pts)):
                for p,q in clip_lines(a,b,bound):
                    if l2(p,q)<1e-6: continue
                    if arcs and l2(arcs[-1][-1],p)<1e-6: arcs[-1].append(q)
                    else: arcs.append([p,q])
            if len(arcs)>1 and l2(arcs[-1][-1],arcs[0][0])<1e-6:
                arcs[0]=arcs.pop()[:-1]+arcs[0]
            for arc in arcs:
                if len(arc)==2 and l2(*arc)<.003: continue
                complete=l2(arc[0],arc[-1])<1e-6
                off=((i%2)*2+j%2-1.5)*.00053
                rings=[]
                for u,v in arc[:-1] if complete else arc:
                    r=hypot(u-x,v-y)
                    rings.append([(u+(u-x)*a/r,v+(v-y)*a/r,off-b) for a,b in profile])
                if complete: skin_loop(m,'tracery',rings)
                else: m.skin('tracery',rings)

def tracery(m,h,o):
    if not h.pattern: return
    w=o['bar']*min(1.,o['density']/.225)
    bound=h.row(.006)
    if h.pattern==4: coin_bars(m,h,o,w,bound)
    for j,(a,b) in enumerate(motifs(h,o)):
        for p,q in clip_lines(a,b,bound):
            d=l2(p,q)
            if d<.003: continue
            # A small rebate at intersections prevents two sticks sharing a front face.
            off=(j%7-3)*.00036
            u=(q[0]-p[0])/d
            v=(q[1]-p[1])/d
            # Fill the outer quarters of a right-angle joint. At a cut from
            # the window silhouette keep the end inside the lining instead.
            reach=w*.5 if h.pattern==1 else w*.19
            if h.pattern==1: off=.00032 if abs(u)>.5 else -.00032
            left=reach if l2(p,a)<1.e-7 else .001
            right=reach if l2(q,b)<1.e-7 else .001
            m.beam('tracery',(p[0]-u*left,p[1]-v*left,off),(q[0]+u*right,q[1]+v*right,off),
                   w,.093,.003 if o['quality'] else 0.,Z)
    for s in (-1.,1.):
        # Raised bead on the inner rim. Keep the centre clear.
        profile=box(.013,.012,.003)
        rings=[[(x+u*a,y+u*b,s*.052-v) for u,v in profile] for (x,y),(a,b) in zip(h.loop[:-1],h.ns)]
        skin_loop(m,'lip',rings)

def stonework(r,m):
    w=r.w
    o=w.o
    H=o['socle']
    D=w.D
    gate=r.gate
    # Follow the gate springing with the end joint of each course. All other
    # joints keep a constant world-space pitch from the nearest end.
    def limits(y,z,right):
        a,b=r.end(False,z),r.end(True,z)
        if gate:
            x=gate.half_at(y,gate.trim*.906)
            if right: a=gate.x+x
            else: b=gate.x-x
        return a,b
    def course(key,y0,y1,depth,side,rows=1,blocks=False):
        outer=D+depth
        inner=D-.016
        centre=(y0+y1)*.5
        zh=(outer-inner)*.5
        ym=(y1-y0)*.5
        profile=[(side*((inner+outer)*.5-side*z),centre+y) for z,y in box(zh,ym,min(.006,ym*.19))]
        for branch in range(2 if gate else 1):
            l,h=limits(centre,side*outer,branch)
            if h-l<.036: continue
            count=max(1,round((h-l)/o['block'])) if blocks else 1
            cuts=[0.]+[(i+.5*(rows%2))/count for i in range(1-rows%2,count) if count>1]+[1.]
            for j,(a,b) in enumerate(pairs(cuts)):
                rings=[]
                gap=.003/(h-l) if blocks else 0.
                for f in (a+gap if a else a,b-gap if b<1 else b):
                    rings.append([(mix(*limits(y,z,branch),f),y,z) for z,y in profile])
                kind=key
                if blocks: kind=('bluebrick','bluebrick','charcoal','bluebrick','fired')[(j+3*rows)%5]
                m.skin(kind,rings)
    for sign in (-1.,1.):
        course('foot',.001,H*.174,.064,sign)
        course('joint',H*.155,H*.822,.014,sign)
        if o['brick'] and not w.fast:
            count=max(2,round(H*.656/.079))
            for i in range(count):
                course('bluebrick',H*(.177+.642*i/count)+.002,H*(.177+.642*(i+1)/count)-.002,.034,sign,i,True)
        course('line',H*.807,H*.856,.044,sign)
        course('curb',H*.85,H*.979,.074,sign)
        course('bevel',H*.961,H,.055,sign)
    if not o['ends']: return
    # Only one pier per shared corner.
    for last in (False,True):
        if last and not r.last and not o['segment']: continue
        x=r.L if last else 0.
        turn=r.b if last else r.a
        corner=abs(turn)>.01
        # At a bend the diagonal bisects the two outside faces. Shearing the
        # pier with the mitre would expose only one face under the corner cap.
        angle=atan2(turn,1.)-(pi/4 if turn>0 else -pi/4) if corner else 0.
        size=D*max(1.,sqrt(.5*(1.+turn*turn))) if corner else D
        width=size if corner else min(.174,D*.72+.036,o['over']*.85)
        def post(key,base,top,extra):
            rows=[]
            for level,bevel in [(base,-.008),(base+.011,0.),(top-.011,0.),(top,-.008)]:
                rows.append([(x-a*cos(angle)+b*sin(angle),level,a*sin(angle)+b*cos(angle))
                             for a,b in box(width+extra+bevel,size+extra+bevel,.014)])
            m.skin(key,rows)
        post('foot',0.,H*.197,.084)
        post('curb',H*.175,H,.058)
        post('pilaster',H-.014,w.H-.11,.027)
        post('bevel',w.H-.132,w.H-.041,.044)
        post('curb',w.H-.054,w.H+.029,.062)
        if not corner:
            for sign in (-1.,1.):
                z=sign*(D+.03)
                for x0 in (x-width*.69,x+width*.69):
                    m.beam('line',(x0,H+.051,z),(x0,w.H-.154,z),.014,.017,.003,X)

def sill(m,h,d):
    y=h.y-h.ry-h.trim
    x=h.x
    half=h.rx*(.93 if h.style in (3,4) else .671)
    for side in (-1,1):
        for key,dy,wd,depth,thick in [('curb',-.026,half,.146,.065),('bevel',-.061,half*.92,.109,.031)]:
            z=side*(d+depth*.45)
            m.beam(key,(x-wd,y+dy,z),(x+wd,y+dy,z),depth,thick,.006)

def canopy(r,m):
    w=r.w
    o=w.o
    W,H=w.W,w.H
    tiled=o['capping']!=0
    ext=min(.22,o['over']*.85)
    fine=w.fine
    N=max(8,ceil(r.L/(.081 if fine else .152)))
    def ends(z):
        return r.a*z-(ext if r.first else 0.),r.L+r.b*z+(ext if r.last else 0.)
    def wave(f):
        if not tiled: return 0.
        run=min(1.22,r.L*.4)
        rise=o['peak']*max(0.,1.-r.L*min(f,1.-f)/run)**2
        if o['capping']==2:
            n=min(o['waves'],max(1,round(r.L/2.56)))
            rise+=o['wave']*sin(pi*f*n)**2
        return rise
    def top(f,z):
        v=1.-abs(z)/W
        return H+.144+wave(f)+(o['arch']*v*(.65+.35*v) if tiled else 0.)
    def cap(f,z,h=0.):
        return mix(*ends(z),f),top(f,z)+h,z
    # The undulating plaster extends to the bottom of the hard coping. Keep its
    # end positions on the wall datum, not on the projecting eave.
    def coaming(key,profile):
        m.skin(key,[[(mix(r.end(False,z),r.end(True,z),f),height+factor*wave(f),z)
                      for z,height,factor in profile] for f in seq(N)])
    coaming('plaster',[(w.D-.001,H-.004,0.),(-w.D+.001,H-.004,0.),(-w.D,H+.108,1.),(w.D,H+.108,1.)])
    for z0,key,h1,h2 in [(w.D+.024,'line',.014,.038),(w.D+.047,'belt',.036,.095),
                         (w.D+.076,'moulding',.088,.137)]:
        coaming(key,[(-z,H+(h1+h2)*.5+dy,1.) for z,dy in box(z0,(h2-h1)*.5,.005)])
    if not tiled:
        m.skin('coping',[[cap(f,-x,y+.031) for x,y in box(W,.077,.016)] for f in seq(N)])
        return
    samples=[W*(2*t-1.) for t in seq(12)]
    prof=[(z,-.082) for z in samples[::-1]]+[(z,0.) for z in samples]
    m.skin('bed',[[cap(f,z,y) for z,y in prof] for f in seq(N)])
    for sign in (-1,1):
        for name,z0,dy,wd,ht in [('eave',W-.017,-.052,.034,.054),('line',W+.016,-.076,.013,.01)]:
            m.skin(name,[[cap(f,sign*z0-x,dy+y) for x,y in box(wd,ht,.004)] for f in seq(N)])
        if not (o['tiles'] and not w.fast): continue
        a,b=ends(sign*W)
        count=max(3,round((b-a)/o['pitch']))
        width=(b-a)/count
        n=10 if fine else 6
        covers=[(.337*width*cos(pi*j/n),.039+.33*width*sin(pi*j/n)) for j in range(n+1)]
        pans=[(x*width,y) for x,y in [(.515,.002),(.515,.048),(.26,.022),(0.,.011),(-.26,.022),(-.515,.048),(-.515,.002)]]
        head=NS(m=m,r=NS(fine=fine))
        # Distribute on the drip line; carry each interval to the mitred ridge.
        for trough,profile in enumerate((covers,pans)):
            for i in range(count-trough):
                f=(i+.5+.5*trough)/count
                z=sign*(W+.064)
                tip=cap(f,z,-.004 if trough else .039)
                direction=unit((0.,-.139,sign))
                if trough: roof.Face.drop(head,ma(tip,direction,.012),direction,X,Y,width)
                else: roof.Face.roundel(head,ma(tip,direction,.022),direction,X,Y,width)
                def row(s,scale,dh):
                    return [cap(f-sign*x*scale/(b-a),sign*s,h*scale+dh) for x,h in profile]
                courses=max(2,ceil((W+.061)/.238))
                for j in range(courses):
                    e=(W+.061)*(1.-j/courses)
                    k=(W+.061)*(1.-(j+1)/courses)
                    rings=[row(e+(.011 if j else 0.),1.047,.001)]
                    if fine:
                        rings.extend([row(e-.007,1.118,.009),row(e-.029,1.,.003)])
                    rings.append(row(k,.944,0.))
                    m.skin('pan' if trough else 'cover',rings)
                    w.tiles+=1
    # Bed the ridge in its own straight-through plinth. The profile follows the
    # same longitudinal parameter as the two slopes even at a shared mitre.
    for key,z,y,dy in [('ridge',.112,.06,.069),('ridge_line',.099,.129,.015),('round',.079,.154,.024)]:
        m.skin(key,[[cap(f,-x,h+y+abs(x)*o['arch']/W*1.29) for x,h in box(z,dy,.009)] for f in seq(N)])
    m.tube('spine',[cap(f,0.,.162) for f in seq(N)],.064,16 if fine else 10)
    for end,terminal in ((0,r.first),(1,r.last)):
        if not terminal and not end: continue
        if not terminal and abs(r.b)<.008: continue
        for sign in (-1,1):
            points=[cap(end,sign*W*t,.073) for t in seq(9)]
            m.sweep('ridge',points,box(.091,.071,.009))
            m.tube('round',[ma(p,Y,.072) for p in points],.048,10)
            if terminal:
                m.sweep('eave',[cap(end,sign*W*t,-.029) for t in seq(9)],box(.069,.091,.008))
        d=mul(X,1 if end else -1)
        pos=cap(end,0.,.117)
        if terminal:
            # Cover the cut between the two eave boards under the ridge cap.
            seat=ma(pos,Y,-.16)
            m.beam('eave',ma(seat,d,-.046),ma(seat,d,.084),.152,.143,.012)
            m.beam('ridge',ma(pos,d,-.057),ma(pos,d,.118),.211,.264,.016)
            m.turn('ridge_line',pos,d,[(.105,.069),(.142,.071),(.151,.056)],14)
        else:
            m.turn('ridge',pos,Y,[(-.064,.13),(.013,.131),(.124,.105),(.139,.087)],12)

class Wall:
    def __init__(self,o,source=None):
        self.o=o
        self.H=o['height']
        self.D=o['thick']*.5
        self.W=self.D+o['over']
        self.fast=o['quality']==0
        self.fine=o['quality']==2
        self.tiles=self.windows=0
        self.parts=[]
        self.gates=[]
        self.runs=[]
        vertices,loop=path(o,source)
        if not vertices or len(vertices)>1024: raise ValueError('请提供 2 到 1024 个平面点。')
        level=vertices[0][1]
        self.ground=level+o['elevate']
        pts=[]
        for p in vertices:
            if not all(isfinite(v) for v in p) or abs(p[1]-level)>.001:
                raise ValueError('墙脚需要在同一水平面，请先统一折线各点的 Y 坐标。')
            p=(p[0],self.ground,p[2])
            if pts and l2(flat(p),flat(pts[-1]))<1.e-5: continue
            if len(pts)>1 and dot(unit(sub(p,pts[-1])),unit(sub(pts[-1],pts[-2])))>1.-1.e-10:
                pts.pop()
            pts.append(p)
        if len(pts)>2 and l2(flat(pts[0]),flat(pts[-1]))<1e-5:
            pts.pop()
            loop=True
        if len(pts)<(3 if loop else 2): raise ValueError('折线长度不足，请增加不同的顶点。')
        if loop:
            while len(pts)>3:
                if dot(unit(sub(pts[0],pts[-1])),unit(sub(pts[1],pts[0])))>1.-1e-10: pts.pop(0)
                elif dot(unit(sub(pts[-1],pts[-2])),unit(sub(pts[0],pts[-1])))>1.-1e-10: pts.pop()
                else: break
        self.loop=loop
        if loop: pts=closed(pts)
        self.length=sum(l2(flat(p),flat(q)) for p,q in pairs(pts))
        if self.length>160. or len(pts)>97: raise ValueError('单次生成最多 96 段或 160 米，请分组建墙。')
        tangents=[unit(sub(q,p)) for p,q in pairs(pts)]
        norms=[]
        count=len(tangents)
        for i in range(count+1):
            a=tangents[(i-1)%count if loop else max(0,i-1)]
            b=tangents[i%count if loop else min(i,count-1)]
            k=dot(a,b)
            if k<-.534: raise ValueError('墙角过尖，请减小转弯角度或增加过渡段。')
            norms.append(mul(cross(add(a,b),Y),1./(1.+k)))
        # Check the full outer edge, not just the centreline.
        outlines=[]
        for factor in (-1,0,1):
            projected=[flat(ma(p,n,factor*(self.W+.114))) for p,n in zip(pts,norms)]
            outlines.extend((i,a,b) for i,(a,b) in enumerate(pairs(projected)))
        for i,(j,a,b) in enumerate(outlines):
            for k,c,d in outlines[i+1:]:
                if abs(j-k)<=1 or (loop and abs(j-k)==count-1): continue
                if touch(a,b,c,d): raise ValueError('非相邻墙段交叉或墙帽相碰，请拉开间距。')
        side=1 if o['plan']==0 else min(count,o['gateside'])
        opposite=1+(side+1)%4 if o['plan']==3 and o['rear'] else 0
        for i,(p,q) in enumerate(pairs(pts)):
            r=Run(self,i+1,p,q,norms[i],norms[i+1],not loop and i==0,not loop and i==count-1)
            r.make_openings(o['gate'] and i+1 in (side,opposite))
            self.runs.append(r)
        if o['segment']>count: raise ValueError('当前路线没有这一墙段，请将段号设为零。')
    def build(self):
        o=self.o
        pick=o['pick']
        for r in self.runs:
            if o['segment'] and o['segment']!=r.i: continue
            def part(key,m,h=None,world=False):
                if not m.points: return
                if not world: m.points=[r.pos(*p) for p in m.points]
                ident=(h.num if h.gate else 1000+h.num) if h else 0
                self.parts.append((r.i,key,ident,h.style if h else 0,h.pattern if h else 0,m))
            if pick in (0,1,7):
                m=Mesh()
                wall_solid(r,m,pick==7)
                part('proxy' if pick==7 else 'body',m,world=True)
            if pick in (0,2):
                m=Mesh()
                stonework(r,m)
                part('plinth',m)
            for h in r.openings:
                if pick in (0,3 if h.gate else 4):
                    m=Mesh()
                    rim(m,h,self.D,not self.fast,not self.fast and (o['voussoirs'] if h.gate else self.fine))
                    if not h.gate and o['sill']: sill(m,h,self.D)
                    part('gate' if h.gate else 'window',m,h)
                if not h.gate and pick in (0,5) and h.pattern:
                    m=Mesh()
                    tracery(m,h,o)
                    part('lattice',m,h)
            if pick in (0,6):
                m=Mesh()
                canopy(r,m)
                part('cap',m)
        if not self.parts: raise ValueError('这一段没有所选构件，请检查门窗开关或切回完整院墙。')
        return self.parts
    def data(self):
        result=dict(wall_length=self.length,wall_segments=len(self.runs),wall_gates=len(self.gates),
                    wall_windows=self.windows,wall_tiles=self.tiles,wall_y=self.ground,wall_closed=int(self.loop))
        for r,h in self.gates:
            prefix='gate%d_'%h.num
            for key,value in [('origin',r.pos(h.x,0.,0.)),('direction',r.n),('span',r.i),('height',h.top),
                       ('width',h.width),('foot',h.foot),('fraction',h.x/r.L)]:
                result[prefix+key]=value
        return result

GLAZE={'pan','cover','disc','drip','blossom','ridge','ridge_line','round','spine','bed','eave'}
STONE={
 'bevel':(.245,.26,.251),'line':(.099,.113,.117),'belt':(.213,.216,.209),'moulding':(.285,.297,.295),
 'outer':(.177,.193,.202),'fillet':(.372,.39,.381),'joint':(.218,.223,.222),
 'curb':(.241,.252,.255),'foot':(.121,.139,.147),'liner':(.26,.281,.282),
 'mortar':(.084,.098,.108),'brick':(.207,.224,.23),'brick_alt':(.152,.171,.177),
 'brick_light':(.245,.255,.258),'keystone':(.324,.332,.324),'lip':(.23,.255,.25),
 'bluebrick':(.139,.156,.16),'charcoal':(.104,.123,.137),'fired':(.176,.178,.176),
 'coping':(.193,.204,.208),'reveal':(.344,.354,.348)}
def look(key,style):
    if style==3: return 'Clay',(.627,.605,.548)
    if key in ('pilaster','plaster'):
        color=[(.793,.77,.686),(.802,.693,.514),(.468,.452,.402)][style]
        return 'Wall',mul(color,.93 if key=='pilaster' else 1.)
    if key in GLAZE:
        color=[(.065,.084,.094),(.074,.13,.126),(.063,.068,.071)][style]
        return 'Tile',mul(color,.62 if key in ('pan','bed','eave') else 1.32 if key in ('disc','blossom','ridge_line') else 1.)
    if key in ('tracery','lip'):
        if style==2: return 'Wood',(.194,.059,.017)
        return 'Stone',(.107,.14,.14) if key=='tracery' else (.176,.193,.204)
    return 'Stone',STONE[key]
