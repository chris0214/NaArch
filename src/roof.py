"""NaRoof • standalone Houdini SOP. Metres, Y up. Complete pavilions stand on Y=0."""
from math import sin, cos, pi, sqrt, tan, floor, ceil, exp, atan2
from collections import defaultdict

X, Y, Z = (1.,0.,0.), (0.,1.,0.), (0.,0.,1.)
def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def mul(a,r): return (a[0]*r,a[1]*r,a[2]*r)
def ma(p,a,r): return (p[0]+a[0]*r,p[1]+a[1]*r,p[2]+a[2]*r)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a): return mul(a,1/max(1e-12,sqrt(dot(a,a))))
def lerp(a,b,u): return ma(a,sub(b,a),u)
def seq(n): return (i/n for i in range(n+1))
def clamp(a,l,h): return min(max(a,l),h)
def pt(p,u,x,v,y): return ma(ma(p,u,x),v,y)
def circle(n): return [(cos(2*pi*i/n),sin(2*pi*i/n)) for i in range(n)]
def frame(d,up=Y):
    d=unit(d)
    if abs(dot(d,up))>.995: up=Z if abs(d[2])<.95 else X
    u=unit(cross(up,d))
    return u,cross(d,u)
def box(w,h,r=0):
    if not r: return [(-w,-h),(w,-h),(w,h),(-w,h)]
    r=min(r,.9*w,.9*h)
    return [(-w+r,-h),(w-r,-h),(w,-h+r),(w,h-r),(w-r,h),(-w+r,h),(-w,h-r),(-w,-h+r)]
def bez(a,b,c,d,n):
    return [lerp(lerp(lerp(a,b,t),lerp(b,c,t),t),lerp(lerp(b,c,t),lerp(c,d,t),t),t) for t in seq(n)]

# The key is also the primitive group name in the HDA.
PARTS={
 'deck':('base',(.29,.28,.255)), 'soffit':('wood',(.29,.092,.058)),
 'fascia':('wood',(.48,.115,.065)), 'bead':('paint',(.115,.26,.24)),
 'rafter':('wood',(.42,.115,.066)), 'fly':('paint',(.13,.31,.29)),
 'rafter_end':('wood',(.76,.52,.29)), 'corner_beam':('wood',(.37,.085,.045)),
 'upper_rafter':('wood',(.365,.114,.073)), 'purlin':('wood',(.305,.083,.045)),
 'pan':('glaze',(.12,.175,.19)), 'cover':('glaze',(.16,.24,.255)),
 'disc':('glaze',(.19,.285,.285)), 'drip':('glaze',(.14,.22,.23)),
 'blossom':('gold',(.8,.49,.18)), 'ridge_base':('glaze',(.13,.19,.2)),
 'ridge_band':('glaze',(.25,.355,.34)), 'ridge_cap':('glaze',(.16,.265,.27)),
 'crest_end':('glaze',(.19,.29,.282)), 'eave_trim':('paint',(.117,.25,.253)),
 'gable':('wood',(.39,.083,.044)), 'barge':('paint',(.115,.245,.235)),
 'carving':('gold',(.83,.51,.17)), 'finial':('gold',(.8,.48,.16)),
 'lotus':('glaze',(.24,.365,.355)),
 'lintel':('wood',(.325,.067,.044)), 'tie_plate':('paint',(.055,.205,.193)),
 'large_dou':('wood',(.42,.093,.049)), 'small_dou':('wood',(.57,.158,.074)),
 'gong':('paint',(.068,.232,.224)), 'arm':('wood',(.40,.073,.044)),
 'diagonal_arm':('wood',(.39,.086,.049)), 'bracket_cap':('paint',(.093,.31,.273)),
 'tie_beam':('wood',(.346,.082,.047)), 'strut':('wood',(.402,.085,.044)),
 'ring_beam':('wood',(.306,.061,.04)), 'fillet':('gold',(.653,.376,.11)),
 'brace':('paint',(.11,.24,.195)), 'tie_panel':('paint',(.07,.183,.192)),
 'column':('lacquer',(.382,.046,.024)), 'collar':('lacquer',(.139,.027,.014)),
 'neck':('paint',(.042,.156,.155)), 'neck_line':('gold',(.69,.39,.106)),
 'spandrel':('wood',(.267,.039,.018)), 'scroll':('paint',(.064,.225,.206)),
 'plinth':('stone',(.36,.344,.294)), 'drum':('stone',(.517,.50,.446)),
 'petal':('stone',(.56,.548,.504)), 'stone_rim':('stone',(.48,.47,.427)),
 'course':('stone',(.344,.334,.319)), 'foundation':('stone',(.228,.234,.231)),
 'coping':('stone',(.52,.51,.469)), 'stair':('stone',(.436,.423,.393)),
 'stair_cheek':('stone',(.364,.36,.328)), 'paver':('stone',(.36,.371,.36)),
 'paver_alt':('stone',(.337,.35,.344)), 'floor_bed':('stone',(.155,.16,.16)),
 'bench':('lacquer',(.183,.036,.018)), 'baluster':('wood',(.286,.05,.025)),
 'lattice':('wood',(.222,.036,.02)), 'rail_cap':('lacquer',(.153,.031,.013))
}
class Mesh:
    def __init__(self):
        self.points=[]
        self.groups=defaultdict(list)
    def skin(self,key,rings,caps=True):
        # A right-handed contour looking back along the sweep. Shared ring vertices.
        idx=len(self.points)
        faces=self.groups[key]
        pts=self.points
        n=len(rings[0])
        if caps: faces.append(tuple(range(idx+n-1,idx-1,-1)))
        for k,row in enumerate(rings):
            pts.extend(row)
            if k:
                a=idx-n
                faces.extend((a+j,a+j+1,idx+j+1,idx+j) for j in range(n-1))
                faces.append((idx-1,a,idx,idx+n-1))
            idx+=n
        if caps: faces.append(tuple(range(idx-n,idx)))
    def sweep(self,key,path,profile,up=Y,plumb=False,scales=None):
        rings=[]
        last=None
        for i,p in enumerate(path):
            d=unit(sub(path[min(len(path)-1,i+1)],path[max(0,i-1)]))
            if plumb: u,v=unit(cross(Y,d)),Y
            elif last:
                u=unit(sub(last,mul(d,dot(last,d))))
                v=cross(d,u)
            else: u,v=frame(d,up)
            last=u
            f=scales[i] if scales else 1.
            rings.append([pt(p,u,x*f,v,y*f) for x,y in profile])
        self.skin(key,rings)
    def tube(self,key,path,r,n=10,scales=None):
        self.sweep(key,path,[(r*x,r*y) for x,y in circle(n)],scales=scales)
    def beam(self,key,a,b,w,h,r=.0,up=Y):
        self.sweep(key,[a,b],box(w/2,h/2,r),up)
    def turn(self,key,base,axis,profile,n=16,up=Y):
        # Profile entries are (distance along axis, radius).
        u,v=frame(axis,up)
        xy=circle(n)
        self.skin(key,[[pt(ma(base,axis,t),u,r*x,v,r*y) for x,y in xy] for t,r in profile])
    def oval(self,key,base,u,v,w,a,b,c,n=10,k=6):
        xy=circle(n)
        rings=[]
        for i in range(k+1):
            t=pi*((i+.09)/(k+.18)-.5)
            p=ma(base,w,c*sin(t))
            rings.append([pt(p,u,a*cos(t)*x,v,b*cos(t)*y) for x,y in xy])
        self.skin(key,rings)
    def ball(self,key,p,a,b=None,c=None,n=10,k=6):
        self.oval(key,p,X,Y,Z,a,b or a,c or a,n,k)

def spline(vals,t):
    # Monotone cubic interpolation, uniform knot spacing.
    n=len(vals)-1
    i=clamp(int(t),0,n-1)
    v,w=vals[i:i+2]
    s=w-v
    l=v-vals[i-1] if i else s
    r=vals[i+2]-w if i+1<n else s
    p=2*s*l/(s+l) if s*l>0 else 0
    q=2*s*r/(s+r) if s*r>0 else 0
    a=t-i
    return v+a*(p+a*(3*s-2*p-q+a*(p+q-2*s)))

class Roof:
    def __init__(self,o):
        self.o=o
        self.m=Mesh()
        self.kind=int(o['roof'])
        self.pavilion=self.kind==2
        self.gable=self.kind==1
        self.n=(4,6,8)[int(o['sides'])] if self.pavilion else 4
        self.k=tan(pi/self.n) if self.pavilion else 1.
        self.A=o['width']*.5
        self.D=o['radius'] if self.pavilion else min(o['depth']*.5,self.A-.30)
        self.E=o['overhang']
        self.S=self.D+self.E
        self.L=self.E+min(o['inset'],self.D*.67) if self.gable else self.S
        self.p=o['push'] if self.kind==0 else 0
        self.step=self.D/4
        self.runs=[0]
        for i in range(4): self.runs.append(self.runs[-1]+self.step*(1-self.p)**i)
        self.h=[0]
        if o['profile']==1:
            top=2*self.D/3
            a=[top]
            for i in range(1,4): a.append(a[-1]*(4-i)/(5-i)-top*.1/2**(i-1))
            self.h=[0]+a[::-1]
        else:
            slopes=[.5,.7,.8,.9] if o['profile']==0 else [o['grade'+str(i)] for i in range(1,5)]
            for g in slopes: self.h.append(self.h[-1]+g*self.step)
        self.high=o['rise']
        self.he=self.E*self.h[1]/self.step*.64
        self.wing=min(o['wingrun'],self.S*.84,self.L if self.gable else self.S)
        self.fine=o['quality']==2
        self.fast=o['quality']==0
        self.t=o['pitch']
        self.f=o['ridgewidth']
        self.tiles=0
        self.cols=0
        self.brackets=self.corners=self.bents=0
        self.posts=self.sockets=self.entries=self.risers=self.seats=0
        self.eave_y=self.floor_y=self.post_diameter=0.
        self.faces=[Face(self,i) for i in range(self.n)]
    def setback(self,s):
        s=min(s,self.L)
        return s if s<=self.E or not self.p else self.E+spline(self.runs,(s-self.E)/self.step)
    def height(self,s):
        if s<=self.E:
            t=s/self.E
            return self.high*self.he*(.4375*t+.5625*t*t)
        return self.high*(self.he+spline(self.h,(s-self.E)/self.step))
    def build(self):
        o=self.o
        scope=int(o['assembly'])
        if scope in (4,5):
            Pavilion(self,Joinery(self)).build()
            return self.m
        frame=Joinery(self) if scope else None
        if frame: frame.build()
        # Shared purlins belong to both displays. Emit them once even with both layers on.
        if (o['assembly'] and o['showframe']) or (o['assembly']!=2 and o['timber'] and not self.fast):
            for face in self.faces: face.purlins()
        if o['assembly']==2: return self.m
        for face in self.faces:
            if o['shell']: face.deck()
            if o['timber']: face.timber()
            if o['tiles'] and not self.fast: face.tiling()
            if self.gable and face.side and o['mountain']: face.gable_end()
            if not face.side or self.pavilion:
                for sign in ((1,) if self.pavilion else (-1,1)):
                    face.hip(sign)
        if not self.pavilion and o['ridges']: self.main_ridge()
        if self.pavilion and o['ornaments']: self.finial()
        if scope==3: Pavilion(self,frame).build()
        return self.m
    def ridge(self,path,scale,main=False):
        m=self.m
        f=self.f*scale
        layers=[
          ('ridge_base',[(-.72,-.17),(.72,-.17),(.72,.055),(.62,.15),(.52,.17),(.48,.24),(-.48,.24),(-.52,.17),(-.62,.15),(-.72,.055)]),
          ('ridge_band',[(-.54,.21),(.54,.21),(.54,.29),(.39,.32),(.35,.41),(.35,.66),(.44,.71),(.44,.78),(-.44,.78),(-.44,.71),(-.35,.66),(-.35,.41),(-.39,.32),(-.54,.29)]),
          ('ridge_cap',[(-.49,.76),(.49,.76),(.49,.83),(.44,.87),(.32,.9),(.29,1.01),(.22,1.095),(.12,1.15),(0,1.17),(-.12,1.15),(-.22,1.095),(-.29,1.01),(-.32,.9),(-.44,.87),(-.49,.83)])]
        for key,profile in layers:
            if self.fast: profile=profile[::2]
            self.m.sweep(key,path,[(f*x,f*y) for x,y in profile],plumb=True)
        if self.fine:
            for sign in (-1,1):
                m.sweep('ridge_cap',path,[(f*(.36*sign+.037*x),f*(.5+.037*y)) for x,y in circle(7)],plumb=True)
        if self.fine and main:
            a,b=path[len(path)//2-1:len(path)//2+1]
            for i in range(1,max(2,int((b[0]-a[0])/.27))):
                t=i/max(2,int((b[0]-a[0])/.27))
                p=lerp(a,b,t)
                for sg in (-1,1):
                    c=add(p,(0,.55*f,sg*.36*f))
                    m.turn('ridge_band',c,mul(Z,sg),[(0,.115*f),(.025*f,.13*f),(.05*f,.085*f)],8)
    def main_ridge(self):
        g=self.A+self.E-self.setback(self.S)
        y=self.height(self.S)+self.t*.36
        f=self.f*1.35
        # The crest turns up as a single run of masonry. No plinths or freestanding figures.
        ends=[]
        for u in seq(12):
            x=g-min(g*.54,f*1.45)*(1-u)+f*.55*u**3
            ends.append((x,y+f*self.o['crestlift']*u**3,0.))
        if not self.o['ornaments']: ends=[(g+.083,y,0.)]
        path=[(-x,h,z) for x,h,z in reversed(ends)]+ends
        self.ridge(path,1.35,True)
        if self.o['ornaments']:
            for sg in (-1,1):
                b=ends[-1]
                p=(sg*b[0],b[1],0.)
                d=mul(X,sg)
                # Bevelled cap at the end of the ridge, with a rounded upper edge.
                outline=[(-.55,-.09),(.55,-.09),(.55,.15),(.43,.24),(.43,.78),(.36,1.01),(.24,1.137),(0,1.20),(-.24,1.137),(-.36,1.01),(-.43,.78),(-.43,.24),(-.55,.15)]
                self.m.sweep('crest_end',[ma(p,d,f*t) for t in (-.09,.004,.043)],[(f*x,f*h) for x,h in outline],scales=[1,1,.954])
                if self.fine:
                    self.m.turn('ridge_band',ma(p,Y,.641*f),d,[(.04*f,.297*f),(.071*f,.271*f),(.078*f,.225*f)],20)
                    self.m.turn('crest_end',ma(p,Y,.641*f),d,[(.076*f,.193*f),(.094*f,.164*f)],20)
    def finial(self):
        m=self.m
        p=(0,self.height(self.S)+self.t*.30,0)
        f=self.f*self.o['crownscale']
        def lathe(key,coords): m.turn(key,p,Y,[(z*f,r*f) for z,r in coords],36)
        lathe('lotus',[(-.72,.64),(-.31,1.03),(-.18,1.14),(-.03,1.14),(.08,1.03),(.14,1.07),(.26,1.07),(.32,.93),(.52,.91),(.66,.8),(.7,.95),(.84,.95),(.9,.79),(1.12,.63),(1.25,.43)])
        lathe('finial',[(.71,.36),(.86,.76),(.95,.79),(1,.7),(1.16,.44),(1.28,.36),(1.38,.35),(1.44,.49),(1.55,.49),(1.62,.39),(1.7,.37),(1.77,.49),(2,.66),(2.23,.68),(2.48,.54),(2.72,.28),(2.82,.2),(2.89,.31),(3,.31),(3.05,.17),(3.21,.16),(3.35,.21),(3.55,.12),(3.92,.013)])
        if self.fine:
            for layer in range(2):
                for j in range(16):
                    a=(j+.5*layer)*pi/8
                    d=(sin(a),0,cos(a))
                    path=[pt(p,Y,f*(h+.32*layer),d,f*(r-.23*layer)) for h,r in [(.28,.72),(.53,.91),(.75,1.01),(1,1.07),(1.15,1.08)]]
                    m.sweep('lotus',path,[(.175*f*x,.088*f*y) for x,y in circle(10)],up=d,scales=[.4,1,.95,.5,.04])

class Face:
    def __init__(self,r,i):
        self.r,self.m,self.i=r,r.m,i
        self.side=not r.pavilion and i%2==1
        a=2*pi*i/r.n
        self.n=(sin(a),0.,cos(a))
        self.t=(cos(a),0.,-sin(a))
        self.end=r.L if self.side else r.S
        self.W=self.width(0)
    def width(self,s):
        r=self.r
        if self.side or r.pavilion: return (r.S-s)*r.k
        return r.A+r.E-r.setback(s)
    def point(self,s,x,z=0):
        r=self.r
        w=self.width(s)
        d=r.A+r.E-r.setback(s) if self.side else r.S-s
        if s<r.wing:
            span=min(r.o['wingspan'],max(.001,w))
            a=clamp(1-(w-abs(x))/span,0,1)
            k=(1-s/r.wing)**2*a*a
            z+=k*r.o['lift']
            extra=k*r.o['flare']
            d+=extra
            x+=(-1 if x<0 else 1)*extra*r.k
        return (self.t[0]*x+self.n[0]*d,r.height(s)+z,self.t[2]*x+self.n[2]*d)
    def stations(self,stop,ds=.18):
        return sorted(set([stop*u for u in seq(max(3,ceil(stop/ds)))] +
            [v for v in (self.r.E,self.r.L,self.r.wing) if 0<v<stop-.001 and abs(v/stop*max(3,ceil(stop/ds))-round(v/stop*max(3,ceil(stop/ds))))>.003]))
    def edge(self,s,sg,y=0): return self.point(s,sg*self.width(s),y)
    def deck(self):
        stop=self.end if self.width(self.end)>.01 else self.end-.00025
        rows=self.stations(stop)
        n=max(10,ceil(self.W/.115))
        # Continuous closed loft, thin triangle tip hidden beneath the ridge caps.
        rings=[]
        for s in rows:
            row=[self.point(s,self.width(s)*(2*t-1),-.012) for t in seq(n)]
            rings.append(row+[ma(p,Y,-.145) for p in reversed(row)])
        self.m.skin('deck',rings)
        # The two narrow drip mouldings continue through the corner mitre.
        for key,dep,out,y,h,r in [
                ('fascia',.247,-.018,-.088,.14,.012),
                ('eave_trim',.081,-.033,-.061,.026,.007),
                ('eave_trim',.088,-.032,-.132,.019,.005),
                ('bead',.215,-.022,-.159,.034,.007),
                ('soffit',.305,.037,-.208,.082,.008),
                ('fascia',.23,.063,-.254,.037,.007)]:
            rings=[]
            for t in seq(n):
                rings.append([self.point(out+dep/2+a,self.width(out+dep/2+a)*(2*t-1),y+b)
                    for a,b in box(dep/2,h/2,r)])
            self.m.skin(key,rings)
    def timber(self):
        r,m=self.r,self.m
        count=max(5,round(self.W*2/r.o['rafterpitch']))
        for i in range(count):
            a=(2*i+1)/count-1
            # The last few rafters fan into the corner beam.
            def P(s,h):
                w=self.width(s)
                x=clamp((self.W-.155)*a,-w+.09,w-.09)
                x=x*.56+a*(w-.125)*.44
                return self.point(s,x,h)
            end=min(1.52,self.end*.76)
            tail=.047
            depth=min(r.E+r.step,self.end-.076)
            if r.fine:
                bow=[P(tail+(end-tail)*t,-.303+.064*t*t) for t in seq(5)]
                m.sweep('fly',bow,box(.064,.066,.008))
                d=unit(sub(bow[0],bow[1]))
                m.beam('rafter_end',ma(bow[0],d,-.002),ma(bow[0],d,.013),.105,.11,.009)
                m.turn('bead',bow[0],d,[(.012,.035),(.019,.038),(.023,.027)],8)
            else:
                m.beam('fly',P(tail,-.303),P(end,-.239),.126,.131)
            foot=min(.40,end*.5)
            path=[P(foot+(depth-foot)*u,-.471+.146*u) for u in seq(7)]
            m.tube('rafter',path,.082,12 if r.fine else 8)
            if not r.fast:
                d=unit(sub(path[0],path[1]))
                m.turn('bead',path[0],d,[(-.066,.083),(-.049,.09),(-.008,.09),(0,.083)],12)
                m.turn('rafter_end',path[0],d,[(-.003,.076),(.011,.076),(.017,.065)],12)
                if r.fine: m.turn('fascia',path[0],d,[(.016,.038),(.021,.037)],12)
        for s,rel,key,rad in [(.32,-.38,'fascia',.058),(.70,-.569,'soffit',.072),
                               (min(r.E+.32,self.end*.84),-.58,'fascia',.116)]:
            path=[self.point(s,self.width(s)*(2*t-1),rel) for t in seq(48)]
            m.sweep(key,path,box(rad,rad,.014),plumb=True)
        if r.fast: return
        # Inner boards carry a second run of rafters. Each stops on its own hip line.
        start=depth-.085
        n=max(1,round((self.width(start)-.067)/r.o['rafterpitch']))
        for j in range(-n,n+1):
            x=(self.width(start)-.093)*j/n
            end=self.limit(abs(x)+.055)
            if end<start+.106: continue
            path=[self.point(start+(end-start)*u,x,-.24) for u in seq(max(2,ceil((end-start)/.32)))]
            m.tube('upper_rafter',path,.079,10 if r.fine else 7)
    def purlins(self):
        r,m=self.r,self.m
        depth=min(r.E+r.step,self.end-.076)
        for s in [depth]+[r.E+r.step*i for i in range(2,4) if r.E+r.step*i<self.end-.09]:
            width=self.width(s)
            if r.gable and not self.side and s>=r.L-.001:
                width-=.23
            if width<.095: continue
            path=[self.point(s,width*(2*u-1),-.505 if s==depth else -.429) for u in seq(18)]
            m.tube('purlin',path,.135,16)
            m.sweep('bead',[ma(p,Y,-.13) for p in path],box(.098,.032,.009),plumb=True)
        if self.i==0 and not r.pavilion:
            y=r.height(r.S)-.358
            w=self.width(r.S)-.224 if r.gable else self.width(r.S)+.072
            m.tube('purlin',[(-w,y,0),(w,y,0)],.143,16)

    def limit(self,x):
        # Intersect each tile column with the hip. No tapering tile width at the apex.
        if self.width(self.end)>=x: return self.end
        lo,hi=0.,self.end
        for j in range(16):
            mid=(lo+hi)*.5
            if self.width(mid)<x: hi=mid
            else: lo=mid
        return lo
    def tiling(self):
        r,m=self.r,self.m
        count=max(4,round((self.W-.11)/r.t))
        pitch=(self.W-.09)/count
        rad=pitch*.333
        n=8 if r.fine else 5
        cap=[(cos(j*pi/n)*rad,sin(j*pi/n)*rad) for j in range(n+1)]
        pan=[(.52*pitch,.008),(.52*pitch,.067),(.35*pitch,.044),(.18*pitch,.022),
             (0,.017),(-.18*pitch,.022),(-.35*pitch,.044),(-.52*pitch,.067),(-.52*pitch,.008)]
        if not r.fine: pan=[pan[i] for i in (0,1,4,7,8)]
        # Measure distance along the central section. Adjacent seams share stations.
        length=r.o['length']
        rows=[0.]
        old=self.point(0.,0.)
        arc=0.
        steps=ceil(self.end/.04)
        for i in range(1,steps+1):
            s=self.end*i/steps
            p=self.point(s,0.)
            delta=sub(p,old)
            ds=sqrt(dot(delta,delta))
            arc+=ds
            if arc>=length:
                rows.append(s-(arc-length)*self.end/(steps*ds))
                arc-=length
            old=p
        for b in (0,1):
            for i in range(-count,count+1-b):
                x=pitch*(i+b*.5)
                # End the broad pan on the bed below the ridge, not outside a corner seam.
                stop=self.limit(abs(x)+(.30 if b else .16)*pitch)
                if stop<.034: continue
                r.cols+=1
                if self.width(self.end)<.01: stop=min(stop,self.end-.025)
                cuts=[s for s in rows if s<stop-.045]+[stop]
                if len(cuts)<2: cuts=[0.,stop]
                a=self.point(-.113,x)
                along=unit(sub(self.point(-.113,x+.018),self.point(-.113,x-.018)))
                d=unit(ma(self.n,Y,-.065))
                v=unit(cross(d,along))
                u=unit(cross(v,d))
                # Set the eave tile on the local rake with an overhanging lip.
                if r.o['ends']:
                    if b:
                        base=pt(a,Y,-.018,d,.014)
                        self.drop(base,d,u,v,pitch)
                    else:
                        base=pt(a,Y,.056,d,.052)
                        self.roundel(base,d,u,v,pitch)
                prof=pan if b else cap
                def ring(s,scale):
                    z=.001 if b else .05
                    if s<r.wing and abs(x)+pitch>self.width(s)-r.o['wingspan']:
                        return [self.point(s,x-dx*scale,z+dy*scale) for dx,dy in prof]
                    p=self.point(s,x,z)
                    return [pt(p,self.t,-dx*scale,Y,dy*scale) for dx,dy in prof]
                for j,(s,e) in enumerate(zip(cuts,cuts[1:])):
                    if not j: s=-.111 if b else -.093
                    else: s-=.014
                    e+=.003
                    r.tiles+=1
                    if b:
                        rings=[ring(s,1.055),ring(e,.95)]
                        if r.fine:
                            rings.insert(1,[ma(p,Y,.013) for p in ring(s+.011,1.03)])
                            rings.insert(2,ring(s+.027,1.01))
                        m.skin('pan',rings)
                    else:
                        if r.fine: rings=[ring(s,1.04),ring(s+.009,1.155),ring(s+.032,1.11),ring(s+.041,1.01),ring(e,.92)]
                        else: rings=[ring(s,1.07),ring(e,.92)]
                        m.skin('cover',rings)
    def roundel(self,p,d,u,v,w):
        m=self.m
        r=.409*w
        if self.r.fine:
            m.turn('disc',p,d,[(-.096,r*.78),(-.035,r*.9),(-.022,r),(.004,r),(.012,r*.94),(.012,r*.81),(.003,r*.73)],20)
            base=ma(p,d,.004)
            # Raised five-petal motif. All details are geometry including the centre boss.
            flower=[]
            for i in range(20):
                t=i*pi/10
                f=r*(.51+.14*cos(5*t))
                flower.append((f*cos(t),f*sin(t)))
            m.sweep('blossom',[base,ma(base,d,.008)],flower,scales=[1,.81])
            m.turn('disc',base,d,[(.008,r*.22),(.014,r*.19),(.019,r*.09)],8)
        else: m.turn('disc',p,d,[(-.095,r*.8),(.006,r)],10)
    def drop(self,p,d,u,v,w):
        shape=[(-.47,.17),(-.46,-.12),(-.36,-.24),(-.17,-.32),(0,-.50),
               (.17,-.32),(.36,-.24),(.46,-.12),(.47,.17),(.22,.11),(0,.08),(-.22,.11)]
        a=ma(p,d,-.045)
        self.m.sweep('drip',[a,p,ma(p,d,.01)],[(w*x,w*y) for x,y in shape],up=v,scales=[.95,1,.91])
        if self.r.fine:
            foot=ma(ma(p,v,-w*.128),d,.009)
            self.m.sweep('disc',[foot,ma(foot,d,.009)],[(w*x,w*y) for x,y in [(-.22,.11),(-.14,-.08),(0,-.225),(.14,-.08),(.22,.11),(0,.04)]],up=v,scales=[1.,.69])

    def corner(self,sg,samples):
        r,m=self.r,self.m
        p=self.edge(0,sg)
        d=unit(ma(self.n,self.t,sg*r.k))
        t=cross(Y,d)
        def c(x,y,z=0): return pt(ma(p,t,z),d,x,Y,y)
        # Mortised timber nose below the ridge with a raised plate and paired scrolls.
        path=[c(.105,-.254),c(.062,-.266)]+[self.edge(s,sg,-.359+.071*max(0,1-s/.675)**2) for s in samples]
        m.sweep('corner_beam',path,box(.143,.204,.031),plumb=True,scales=[.81,.89]+[1.]*len(samples))
        m.sweep('bead',[ma(a,Y,-.184) for a in path],box(.107,.032,.013),plumb=True)
        m.sweep('fascia',[c(.138,-.089),c(0,-.108),self.edge(.36,sg,-.156)],box(.157,.124,.042),plumb=True)
        if r.fast: return
        for key,y,depth,w,h in [('bead',-.253,.109,.161,.21),('carving',-.253,.125,.142,.195),
                              ('corner_beam',-.253,.134,.127,.177)]:
            m.sweep(key,[c(depth-.049,y),c(depth,y)],box(w,h,.046),plumb=True)
        m.turn('bead',c(.13,-.253),d,[(0,.112),(.013,.115),(.019,.099)],16)
        for j in range(8):
            a=pi*j/4
            m.oval('carving',c(.151,-.253+.064*sin(a),.064*cos(a)),t,Y,d,.023,.023,.012,8,4)
        m.turn('carving',c(.148,-.253),d,[(0,.041),(.014,.047),(.023,.034)],12)
        if r.fine:
            for side in (-1,1):
                q=[c(a,b,side*.145) for a,b in [(.068,-.189),(-.017,-.302),(-.114,-.352),(-.168,-.333),(-.192,-.283),(-.156,-.253),(-.12,-.268)]]
                m.tube('carving',q,.018,8,[.3,.9,1,1,.88,.63,.18])
            # Layered cloud-shaped saddle seals the joint up to the ridge socket.
            if r.o['ridges']:
                m.sweep('ridge_base',[c(-.145,-.031),c(.06,-.026),c(.135,-.012)],box(.19,.104,.04),plumb=True,scales=[1.11,1,.912])
    def hip(self,sign):
        r,m=self.r,self.m
        # Right and left hand hips are generated once, by the long faces.
        stop=r.L if r.gable else r.S
        if r.pavilion: stop-=.055
        samples=self.stations(stop,.108)
        if r.o['timber']:
            self.corner(sign,samples)
        if not r.o['ridges']: return
        y=.36*r.t
        path=[self.edge(s,sign,y) for s in samples]
        tangent=unit(sub(path[0],path[1]))
        path=[ma(path[0],tangent,.154),ma(path[0],tangent,.077)]+path
        r.ridge(path,1.)
        if r.fine:
            # Ornamental end face of the small ridge. The front is perpendicular to the hip.
            face=unit((tangent[0],0,tangent[2]))
            center=ma(path[0],Y,.47*r.f)
            m.turn('ridge_cap',center,face,[(-.026,.368*r.f),(.02,.377*r.f),(.035,.325*r.f)],16)
            m.turn('ridge_band',center,face,[(.032,.281*r.f),(.045,.296*r.f),(.06,.204*r.f)],16)
            m.turn('carving',center,face,[(.059,.145*r.f),(.073,.128*r.f)],8)
        if r.gable:
            upper=[self.edge(r.L+t*(r.S-r.L),sign,y) for t in seq(22)]
            upper[0]=ma(upper[0],self.n,.044)
            r.ridge(upper,1.07)
            m.turn('ridge_band',path[-1],Y,[(h*r.f,w*r.f) for h,w in [(-.19,.63),(.09,.68),(.23,.55),(.74,.45),(.84,.47),(.90,.39)]],16)

    def gable_end(self):
        r,m=self.r,self.m
        # Recess the screen between the foot ridge and the two upper rakes.
        L=r.L
        w=r.S-L
        top=r.height(r.S)
        low=r.height(L)
        A=r.A+r.E-L
        def at(x,h,d=0): return pt(mul(Y,h),self.n,A+d,self.t,x)
        def height(x): return r.height(r.S-abs(x))
        pieces=2*max(5,round(w/.162))+1
        for i in range(pieces):
            x=(2*(i+.5)/pieces-1)*w
            h=height(x)
            m.beam('gable',at(x,low-.15,-.17),at(x,h-.025,-.17),2*w/pieces*.999,.137,.007,self.n)
            if i%2==1 and h-low>.3:
                m.beam('fascia',at(x,low,-.077),at(x,h-.108,-.077),.052,.075,.008,self.n)
        for sg in (-1,1):
            topedge=[at(x*sg,height(x),.012) for x in [w*u for u in seq(22)]]
            for key,dr,dh,ww,hh in [('barge',-.002,-.119,.22,.238),('carving',.094,-.212,.074,.039),('fascia',.014,-.288,.129,.092)]:
                m.sweep(key,[pt(p,self.n,dr,Y,dh) for p in topedge],box(ww/2,hh/2,.009),plumb=True)
        for key,dh,ww,hh in [('fascia',-.07,.28,.23),('barge',.094,.24,.165),('carving',.154,.266,.031)]:
            m.beam(key,at(-w-.06,low+dh,.003),at(w+.06,low+dh,.003),ww,hh,.01)
        if r.o['ridges']:
            r.ridge([at(-w,low+.07,.132),at(w,low+.07,.132)],.73)
        if top-low>.72:
            y=low+(top-low)*.515
            m.beam('barge',at(0,low+.14,.01),at(0,top-.1,.01),.17,.145,.016,self.n)
            rad=min(.401,(top-low)*.16)
            p=at(0,y,.115)
            m.turn('barge',p,self.n,[(-.072,rad),(.021,rad),(.046,.88*rad)],24)
            m.turn('carving',p,self.n,[(.034,.76*rad),(.065,.79*rad),(.078,.7*rad),(.068,.59*rad)],24)
            m.turn('barge',p,self.n,[(.069,.53*rad),(.095,.54*rad),(.106,.4*rad)],16)
            if r.fine:
                for j in range(12):
                    a=j*pi/6
                    along=ma(mul(self.t,cos(a)),Y,sin(a))
                    lateral=cross(self.n,along)
                    p1=pt(p,along,rad*.348,self.n,.107)
                    m.oval('carving',p1,along,lateral,self.n,rad*.154,rad*.072,rad*.079,10,6)
                m.turn('carving',p,self.n,[(.104,rad*.19),(.149,rad*.154),(.171,rad*.086)],12)
                # Pendant plaque and mirrored pierced scrolls against the boards.
                h=top-low
                if h>.98:
                    design=[(-.18,.37),(-.16,.04),(-.215,-.015),(-.13,-.072),(-.089,-.109),(0,-.195),
                            (.089,-.109),(.13,-.072),(.215,-.015),(.16,.04),(.18,.37),(.11,.48),(-.11,.48)]
                    profile=[(rad*x*1.75,h*v*.616) for x,v in design]
                    base=at(0,y-.171*h,.086)
                    m.sweep('barge',[ma(base,self.n,-.089),base,ma(base,self.n,.015)],profile,scales=[1,1,.93])
                    m.turn('carving',base,self.n,[(.012,.21*rad),(.03,.24*rad),(.055,.16*rad)],10)
                for sg in (-1,1):
                    def Q(x,v,z=.011): return at(sg*w*x,low+.126+h*(v-.048),z)
                    path=bez(Q(.04,.42),Q(.12,.24),Q(.34,.37),Q(.51,.156),14)
                    m.sweep('bead',path,box(.051,.061,.012),plumb=True)
                    for layer in (0,1):
                        def q(x,v): return Q(x+.177*layer,v-.067*layer,.074)
                        path=bez(q(.04,.37),q(.138,.219),q(.23,.382),q(.314,.24),12)
                        path+=bez(path[-1],q(.324,.15),q(.18,.17),q(.214,.24),12)[1:]
                        path+=bez(path[-1],q(.23,.283),q(.298,.24),q(.25,.218),8)[1:]
                        m.tube('carving',path,min(.026,w*.011),8,[.72+.27*sin(pi*u)-.54*u**8 for u in seq(len(path)-1)])
                    for i in range(max(1,int(w/.24)-1)):
                        x=(i+1)*.24
                        if x>w-.22: continue
                        base=at(sg*x,height(x)-.12,.118)
                        m.turn('carving',base,self.n,[(-.022,.033),(.013,.034),(.027,.012)],10)

class Joinery:
    """Visual eaves framing. A common plan is shared by the bearing rings, bays and trusses."""
    def __init__(self,r):
        self.r,self.m,self.o=r,r.m,r.o
        self.detail=r.fine and self.o['gilding']
        self.levels=2+int(self.o['tiers'])
        self.ax=2*int(self.o['bays'])+1
        self.az=int(self.o['deepbays'])
        self.subs=int(self.o['fillsets'])+1
        # Every side ends at the SAME corner station. The next side skips that endpoint.
        bay=min(r.A*2/self.ax,r.D*2/self.az) if not r.pavilion else 2*r.D*r.k
        self.u=min(self.o['dgscale'],bay/self.subs/1.52,r.D*.56)
        self.proj=min(r.E*self.o['reach'],1.03*self.u)
        seat=r.height(r.E-self.proj)
        self.top=seat-.597
        self.bottom=self.top-.17*self.u
        self.base=self.bottom-(.214+.26*self.levels)*self.u
        self.plate=self.base-.09*self.u
        self.shoulder=r.height(r.E)-.68
    def plan(self,face):
        r=self.r
        if r.pavilion: return r.D,r.D*r.k,1
        if face.side: return r.A,r.D,self.az
        return r.D,r.A,self.ax
    def ring(self,face,key,out,y,w,h,rounding=.008):
        # Mitre cuts in plan, including six and eight sided roofs.
        depth,half,_=self.plan(face)
        a=ma(mul(face.n,depth+out),Y,y)
        profile=box(w*.5,h*.5,rounding if self.r.fine else 0)
        self.m.skin(key,[[pt(ma(a,face.n,-x),face.t,sg*(half+(out-x)*self.r.k),Y,z)
                          for x,z in profile] for sg in (-1,1)])
    def rings(self,face):
        u=self.u
        y=self.plate
        self.ring(face,'lintel',0,y-.149*u,.243*u,.302*u,.022*u)
        self.ring(face,'tie_plate',0,y+.041*u,.379*u,.097*u,.012*u)
        self.ring(face,'bracket_cap',self.proj,self.top-.084*u,.215*u,.169*u,.014*u)
        if self.detail:
            self.ring(face,'ring_beam',0,y-.318*u,.272*u,.056*u)
            self.ring(face,'fillet',0,y-.025*u,.26*u,.019*u)
            self.ring(face,'fillet',0,y-.274*u,.268*u,.016*u)
            self.ring(face,'fillet',self.proj,self.top-.128*u,.231*u,.014*u,.003*u)
        # A narrow upper riser joins brackets to the actual curved corner soffit.
        depth,half,_=self.plan(face)
        s=self.r.E-self.proj
        n=max(10,round(half/.095))
        loft=[]
        for t in seq(n):
            x=(2*t-1)*self.width_at_outer(half)
            p=pt(mul(face.n,depth+self.proj),face.t,x,Y,self.top-.036*u)
            height=self.r.height(s)-.382-self.top
            if s<self.r.wing:
                w=min(self.o['wingspan'],face.width(s))
                height+=self.o['lift']*(1-s/self.r.wing)**2*max(0,1-(face.width(s)-abs(x))/w)**2
            # Carry the two ends of the fascia up to the same radial bisector.
            loft.append([pt(ma(p,face.t,(2*t-1)*a*u*self.r.k),face.n,a*u,Y,b)
                         for a,b in [(.071,0),(-.071,0),(-.071,height),(.071,height)]])
        self.m.skin('ring_beam',loft)
    def width_at_outer(self,half): return half+self.proj*self.r.k
    def field(self,face,center,span):
        if not self.detail: return
        n,t,u=face.n,face.t,self.u
        p=pt(center,Y,self.plate-.151*u,n,.121*u)
        half=span*.5-.102*u
        def cartouche(key,x,y,z,b):
            profile=[(-x+b,-y),(x-b,-y),(x,-y*.28),(x,y*.28),(x-b,y),(-x+b,y),(-x,y*.28),(-x,-y*.28)]
            self.m.sweep(key,[ma(p,n,z-.012*u),ma(p,n,z)],profile,scales=[1,.985])
        cartouche('tie_panel',half,.099*u,.007*u,.098*u)
        cartouche('fillet',half-.042*u,.069*u,.012*u,.078*u)
        cartouche('tie_plate',half-.054*u,.059*u,.017*u,.066*u)
        for sg in (-1,1):
            q=pt(p,n,.017*u,t,sg*(half-.167*u))
            self.m.turn('fillet',q,n,[(-.004*u,.036*u),(.011*u,.035*u),(.017*u,.018*u)],8)
    def dou(self,p,d,w,h,key):
        # Splayed block foot, shoulder, recessed neck and four bearing ears.
        t=cross(Y,d)
        def row(u,r):
            a=ma(p,Y,h*u)
            return [pt(a,t,-x,d,v) for x,v in box(w*r,w*r,.023*w if self.r.fine else 0.)]
        profile=[(0,.352),(.13,.36),(.48,.5),(.556,.5),(.601,.474),(.68,.48)] if self.r.fine else [(0,.356),(.55,.50),(.7,.5)]
        if self.r.fast: profile=[(0,.36),(1,.485)]
        self.m.skin(key,[row(z,s) for z,s in profile])
        if self.r.fast: return
        for side in (-1,1):
            a=pt(p,t,side*w*.353,Y,.831*h)
            self.m.beam(key,ma(a,d,-w*.475),ma(a,d,w*.475),w*.247,.36*h,w*.021)
        self.m.beam(key,ma(p,Y,h*.616),ma(p,Y,h*.932),w*.512,w*.88,w*.025,d)
    def gong(self,p,d,span,u):
        # Stepped and rounded lower corners preserve the silhouette of a carved arm.
        half=span*.5
        shoulder=[(0.,0.),(.42,.0),(.57,.009),(.68,.026),(.72,.044),
                  (.77,.044),(.807,.061),(.837,.079),(.91,.079),
                  (.948,.091),(.973,.107),(1,.113),(1,.162)]
        if not self.r.fine:
            shoulder=[(0.,0.),(.52,.0),(.82,.062),(1,.112),(1,.163)]
        shape=[(half*x,u*y) for x,y in shoulder]
        shape+=[(-half*x,u*y) for x,y in reversed(shoulder[1:])]
        self.m.sweep('gong',[ma(p,d,k*u) for k in (-.074,.074)],shape)
        if self.detail:
            t=cross(Y,d)
            self.m.beam('fillet',pt(p,t,-half*.92,Y,.14*u),pt(p,t,half*.92,Y,.14*u),.158*u,.012*u,.003*u)
            for side in (-1,1):
                a=pt(p,t,half*side*.67,Y,.088*u)
                self.m.turn('fillet',a,d,[(.073*u,.022*u),(.081*u,.024*u),(.088*u,.017*u)],8)
    def station(self,foot,d,reach,corner=False,minor=False):
        m=self.m
        self.r.brackets+=1
        self.r.corners+=int(corner)
        u=self.u
        f=.85 if minor else 1.
        p=ma(foot,Y,self.base)
        self.dou(p,d,u*f*(.434 if corner else .372),.235*u,'large_dou')
        for j in range(self.levels):
            x=reach*j/(self.levels-1)
            to=reach*min(1,(j+1)/(self.levels-1))
            step=ma(p,Y,(.214+.26*j)*u)
            z=ma(step,d,x)
            width=(.826+.227*j)*u*f
            self.gong(z,d,width,u)
            # The arm runs over the previous tier and ends underneath the next one.
            back=ma(step,d,-.204*u+x*.36)
            front=ma(step,d,to+(.102+.046*j)*u)
            w=(.162 if not corner else .192)*u*f
            key='diagonal_arm' if corner else 'arm'
            self.m.beam(key,ma(back,Y,.092*u),ma(front,Y,.092*u),w,.16*u,u*.014)
            if self.detail:
                a=ma(front,Y,.101*u)
                self.m.beam('tie_plate',ma(a,d,-.014*u),ma(a,d,.013*u),.93*w,.129*u,.012*u)
                self.m.turn('fillet',a,d,[(.012*u,.045*u),(.021*u,.043*u),(.026*u,.028*u)],8)
            t=cross(Y,d)
            for side in (-1,1):
                q=pt(z,t,side*(width*.5-.092*u),Y,.154*u)
                self.dou(q,d,.179*u*f,.125*u,'small_dou')
            # Central bearing, shared by the next outward arm.
            self.dou(pt(step,d,to,Y,.163*u),d,.204*u*f,.112*u,'small_dou')
            if j+1<self.levels:
                self.m.beam('brace',pt(z,d,-.064*u,Y,.206*u),pt(z,d,.107*u,Y,.206*u),
                            width-.072*u,.091*u,.007*u)
            if j+1==self.levels:
                self.m.beam('bracket_cap',pt(z,t,-width*.528,Y,.252*u),
                            pt(z,t,width*.528,Y,.252*u),.191*u,.065*u,.009*u)
    def eaves(self,face):
        r=self.r
        n,t=face.n,face.t
        depth,half,bays=self.plan(face)
        self.rings(face)
        count=bays*self.subs
        dist=2*half/count
        for j in range(count):
            foot=ma(mul(n,depth),t,-half+j*dist)
            if j:
                self.station(foot,n,self.proj,minor=bool(j%self.subs))
            else:
                d=unit(ma(n,t,-r.k))
                self.station(foot,d,self.proj*sqrt(1.+r.k*r.k),corner=True)
            self.field(face,ma(foot,t,.5*dist),dist)
    def post(self,base,up_to,u):
        h=up_to-base[1]
        if h<=.008: return
        m=self.m
        cap=min(.077*u,h*.18)
        recess=0 if self.r.fast else .25*cap
        m.beam('strut',ma(base,Y,recess),ma(base,Y,h-recess),.196*u,.206*u,.014*u)
        if self.r.fast: return
        for y in (0.,h-cap):
            m.beam('brace',ma(base,Y,y),ma(base,Y,y+cap),.291*u,.279*u,.012*u)
    def rect_frame(self):
        r,m=self.r,self.m
        u=max(.58,self.u)
        low=self.base+.082*u
        xs=[-r.A+2*r.A*j/self.ax for j in range(1,self.ax)]
        if not xs or min(map(abs,xs))>r.faces[0].width(r.S)-.105: xs.append(0.)
        # Cross ties rise in horizontal steps to meet the actual section of the roof.
        for x in sorted(xs):
            self.r.bents+=1
            y=low
            half=r.D+.114*u
            depth=.269*u
            m.beam('tie_beam',(x,y,-half),(x,y,half),.233*u,depth,.022*u)
            for sg in (-1,1):
                self.post((x,y+depth*.5,sg*r.D),self.shoulder,u)
            floor=y+depth*.5
            for j in range(1,5):
                s=r.E+r.step*j
                if abs(x)>r.faces[0].width(s)-.035: break
                half=r.S-s
                top=r.height(s)-(.591 if j==1 else .477 if j==4 else .542)
                if top<=floor+.04: continue
                if j==4:
                    self.post((x,floor,0),top,u)
                    break
                thickness=min(.205*u,(top-floor)*.49)
                for sg in (-1,1):
                    self.post((x,floor,sg*half),top-thickness,u)
                    if top-thickness-floor>.37*u:
                        m.beam('brace',(x,floor,sg*(half-.324*u)),(x,top-thickness+.02,sg*half),
                               .124*u,.123*u,.009*u)
                mid=top-thickness*.5
                m.beam('tie_beam',(x,mid,-half-.119*u),(x,mid,half+.119*u),.19*u,thickness,.014*u)
                floor=top
        # Longitudinal ties cross the short end bays only, preserving an open centre.
        for sg in (-1,1):
            stop=min(abs(x-sg*r.A) for x in xs)
            for j in range(1,self.az):
                z=-r.D+2*r.D*j/self.az
                m.beam('tie_beam',(sg*(r.A+.059),low,z),(sg*(r.A-stop),low,z),.19*u,.214*u,.016*u)
                self.post((sg*r.A,low+.107*u,z),self.shoulder,u)
    def poly_frame(self):
        r,m=self.r,self.m
        u=max(.58,self.u)
        h=self.base+.102*u
        # Open polygon at the centre. The radial ties terminate at a shared upper ring.
        inside=r.D*.41
        high=r.height(r.S-inside)-.549
        for face in r.faces:
            self.ring(face,'tie_beam',inside-r.D,h,.204*u,.23*u)
            self.ring(face,'ring_beam',inside-r.D,high,.186*u,.18*u)
            for j in range(self.subs):
                direction=ma(face.n,face.t,(-1+2*j/self.subs)*r.k)
                station=mul(direction,inside)
                m.beam('tie_beam',ma(station,Y,h),pt((0,0,0),direction,r.D+.051*u,Y,h),.206*u,.24*u,.014*u)
                self.post(ma(station,Y,h+.11*u),high-.08*u,u)
                self.post(pt((0,0,0),direction,r.D,Y,h+.112*u),self.shoulder,u)
                if high-h>.8*u:
                    m.beam('brace',pt(station,direction,.37*u,Y,h+.07*u),
                           ma(station,Y,h+.53*u),.127*u,.127*u,.012*u)
                self.r.bents+=1
    def build(self):
        for face in self.r.faces:
            if self.o['showdg']: self.eaves(face)
            if self.o['showframe']:
                self.ring(face,'ring_beam',0,self.shoulder+.078,.199,.165)
        if self.o['showframe']:
            if self.r.pavilion: self.poly_frame()
            else: self.rect_frame()

class Pavilion:
    """The lower storey uses the exact column-head stations of Joinery, never its infill stations."""
    def __init__(self,r,j):
        self.r,self.m,self.j,self.o=r,r.m,j,r.o
        o=self.o
        bay=min(2*w/n for d,w,n in (j.plan(f) for f in r.faces))
        self.d=min(o['diameter'],bay*.325,o['apron']*.885)
        self.q=min(self.d*o['footscale'],bay*.383,o['apron']*.89)
        self.style=int(o['footstyle'])
        self.sill=self.q*(.564,.894,1.046)[self.style]
        self.H=o['podiumheight']
        self.apron=o['apron']
        self.head=self.H+self.sill+o['postheight']
        self.edge=self.apron-.185
        self.bottom=j.plate-(.346 if j.detail else .3)*j.u
        r.floor_y,r.post_diameter=self.H,self.d
        r.eave_y=self.head-self.bottom
        self.side_plan=[j.plan(f) for f in r.faces]
        self.sites=[]
        self.gates=[]
        self.segments=[]
        for face,(depth,half,bays) in zip(r.faces,self.side_plan):
            pitch=2*half/bays
            entry=face.i==0 or (o['access']==2 and face.i==r.n//2) or o['access']==3
            gate=(bays-1)//2 if entry else -1
            for i in range(bays):
                x=-half+i*pitch
                p=pt((0.,0.,0.),face.n,depth,face.t,x)
                self.sites.append((p,face.t,face.n,i==0))
                # A seat always stops at a column. The main bay stays open even without stairs.
                vacant=i==gate
                if vacant and o['access']:
                    clear=pitch-max(1.57*self.d,1.55*self.q)
                    self.gates.append((face,depth,x+pitch/2,min(o['stairwidth'],clear)))
                self.segments.append((face,p,pitch,vacant))
    def build(self):
        o,r,m=self.o,self.r,self.m
        if m.points: m.points=[(x,y+r.eave_y,z) for x,y,z in m.points]
        if o['showbase']:
            self.stage()
            for args in self.gates: self.stair(*args)
        if o['assembly']==5: return
        for p,t,n,corner in self.sites:
            if o['showfeet']: self.base(p,t,n)
            if o['showposts']: self.column(p)
        for face,p,w,vacant in self.segments:
            if o['spandrels'] and o['showposts']: self.braces(face,p,w)
            if not vacant and o['seatstyle']: self.seat(face,p,w)
    def base(self,p,t,n):
        m,r,q=self.m,self.r,self.q
        r.sockets+=1
        origin=ma(p,Y,self.H-.002)
        # Square plinth with chamfered corners, then the circular base of the post.
        profiles=[(0,1.035),(.044,1.066),(.136,1.066),(.19,1.008),(.197,.986)]
        if r.fast: profiles=[(0,1.055),(.197,1.01)]
        m.skin('plinth',[[pt(ma(origin,Y,q*y),t,-q*x,n,q*z) for x,z in box(a,a,.074)] for y,a in profiles])
        if self.style==0:
            shape=[(.19,.96),(.25,.96),(.295,.902),(.324,.82),(.373,.754),(.43,.738),(.478,.757),(.55,.748),(.564,.692)]
        else:
            shape=[(.185,.933),(.226,.99),(.27,.99),(.302,.954),(.33,.911),(.37,.893),
                   (.41,.897),(.501,.86),(.606,.798),(.681,.725),(.702,.688)]
            if self.style==2: shape+=[(.735,.681),(.762,.704),(.786,.701),(.814,.653),(.849,.638),(.881,.649),(.92,.682),(.948,.672),(1.023,.691),(1.046,.659)]
            else: shape+=[(.722,.708),(.754,.72),(.784,.683),(.85,.688),(.894,.662)]
        if r.fast: shape=[shape[0],shape[len(shape)//2],shape[-1]]
        m.turn('drum',origin,Y,[(h*q,w*q) for h,w in shape],64 if r.fine else 24)
        if self.style==2 and not r.fast:
            # Curved pointed reliefs sit in the torus of the base. Each has a folded central vein.
            count=16
            for i in range(count):
                angle=(i+.5)*2*pi/count
                axis=(sin(angle),0,cos(angle))
                side=cross(Y,axis)
                rings=[]
                for h,rad,width,rise in [(.316,.899,.017,.018),(.36,.89,.097,.064),
                         (.416,.868,.168,.084),(.482,.847,.171,.089),(.556,.795,.142,.091),
                         (.619,.748,.105,.08),(.685,.692,.047,.063),(.722,.667,.009,.023)]:
                    row=[]
                    for a,b in [(1.,.13),(.61,.53),(.275,.88),(0,1.),(-.275,.88),(-.61,.53),(-1.,.13),(-.88,-.14),(0,-.39),(.88,-.14)]:
                        row.append(pt(ma(origin,Y,h*q),side,-a*width*q,axis,(rad+b*rise)*q))
                    rings.append(row)
                m.skin('petal',rings)
    def column(self,p):
        m,o,r=self.m,self.o,self.r
        r.posts+=1
        rad=self.d*.5
        h=o['postheight']
        a=ma(p,Y,self.H+self.sill-.005)
        def radius(v): return rad*(1-o['taper']*(.34*v+.66*v*v))
        rings=[(0,rad*.968),(.012,rad)]+[(h*v,radius(v)) for v in (.18,.40,.62,.80,.93,1.)]+[(h+.046,radius(1.))]
        m.turn('column',a,Y,rings,64 if r.fine else 24)
        if r.fast: return
        for top,b in [(False,0.),(True,h-.51*self.d)]:
            z=ma(a,Y,b)
            f=radius(b/h)
            if top:
                levels=[(0,1.009),(.026,1.058),(.069,1.058),(.099,1.015),(.36,1.012),(.39,1.049),(.462,1.055),(.521,1.027)]
            else: levels=[(0,1.058),(.049,1.066),(.088,1.036),(.109,1.016)]
            m.turn('neck' if top else 'collar',z,Y,[(y*self.d,x*f) for y,x in levels],40)
            if r.fine and o['gilding']:
                for y in ((.048,.334,.414) if top else (.059,)):
                    m.turn('neck_line',ma(z,Y,y*self.d),Y,[(0,f*1.058),(.014*self.d,1.074*f),(.027*self.d,1.052*f)],40)
    def braces(self,face,p,w):
        # A mirrored pair of open, stepped timber spandrels beneath each lintel.
        r,m=self.r,self.m
        n,t=face.n,face.t
        length=min(w*.362,self.d*2.38)
        drop=min(.445*self.o['postheight'],length*.669,.635)
        thick=self.d*.48
        for sg in (-1,1):
            a=ma(p,t,0 if sg==1 else w)
            center=ma(a,Y,self.head+.014)
            def at(x,y,z=0.): return pt(ma(center,n,thick*z),t,sg*length*x,Y,-drop*y)
            outline=[(.058,.0),(.998,0.),(1.0,.095),(.96,.15),(.906,.15),(.876,.20),
                     (.844,.219),(.739,.235),(.654,.273),(.569,.34),(.50,.43),(.431,.56),
                     (.38,.702),(.374,.815),(.342,.858),(.307,.862),(.304,.92),(.264,1),(.058,1)]
            if sg==1: outline=outline[::-1]
            m.skin('spandrel',[[at(x,y,z) for x,y in outline] for z in (-.5,.5)])
            if not r.fine or not self.o['gilding']: continue
            for side in (-1,1):
                def q(x,y): return at(x,y,.495*side)
                vine=bez(q(.256,.814),q(.308,.194),q(.637,.103),q(.909,.097),14)
                m.tube('scroll',vine,thick*.109,8,[.96-.68*u*u for u in seq(14)])
                curl=bez(q(.257,.641),q(.315,.468),q(.504,.145),q(.319,.148),12)
                curl+=bez(curl[-1],q(.229,.14),q(.218,.356),q(.343,.28),9)[1:]
                m.tube('neck_line',curl,thick*.061,7,[.84-.67*u**4 for u in seq(len(curl)-1)])
    def seat(self,face,p,w):
        m,r,o=self.m,self.r,self.o
        t,n=face.t,face.n
        end=self.d*.485
        clear=w-2*end
        if clear<.29: return
        r.seats+=1
        h=o['seatheight']
        def at(x,y,b=0): return pt(ma(p,t,x),Y,self.H+y,n,b)
        def rail(key,start,stop,y,b,width,depth,rim=.006):
            m.beam(key,at(start,y,b),at(stop,y,b),width,depth,rim)
        # Short legs sit beyond the drum foot, leaving the plinth readable.
        rest=max(self.q*1.066+.081,min(w*.166,.422))
        rest=min(w*.46,rest)
        positions=[rest,w-rest] if w-2*rest>.29 else [w*.5]
        if w>3.55: positions.append(w*.5)
        top=h+.492
        for x in positions:
            m.beam('baluster',at(x,.016,-.043),at(x,h-.055,-.043),.098,.176,.009,n)
            m.beam('bench',at(x,.004,-.043),at(x,.051,-.043),.132,.232,.01,n)
            rail('baluster',x-.073,x+.073,h-.103,-.058,.385,.071,.013)
        rail('baluster',end,w-end,h-.097,.092,.059,.102)
        rail('baluster',end,w-end,h-.097,-.211,.059,.102)
        rail('bench',end,w-end,h-.037,-.051,.441,.074,.014)
        if o['seatstyle']==1: return
        rail('rail_cap',end,w-end,top,.129,.143,.089,.017)
        rail('baluster',end,w-end,h+.108,.128,.086,.07)
        count=max(1,round(clear/.81))
        gap=clear/count
        for i in range(count+1):
            x=end+i*gap
            m.beam('baluster',at(x,h-.009,.125),at(x,top-.018,.125),.088,.079,.006,n)
            if r.fast or i==count or gap<.315: continue
            # One through-cut meander per panel, built from solid rails.
            cy=h+.291
            for s in (-1,1):
                def Xv(f): return x+gap*(f if s==1 else 1-f)
                pts=[(0,cy+.054*s),(.19,cy+.054*s),(.19,cy-.061*s),
                     (.404,cy-.061*s),(.404,cy+.038*s),(.312,cy+.038*s)]
                path=[at(Xv(a),b,.127) for a,b in pts]
                dirs=[unit(sub(b,a)) for a,b in zip(path,path[1:])]
                profile=box(min(.02,gap*.048),.022,.003)
                rings=[]
                for j,v in enumerate(path):
                    # Shared mitre at each right turn. No coplanar beam ends.
                    u,z=dirs[max(0,j-1)],dirs[min(j,len(dirs)-1)]
                    side=mul(cross(n,add(u,z)),1./(1+dot(u,z)))
                    rings.append([pt(v,side,dx,n,dy) for dx,dy in profile])
                m.skin('lattice',rings)
            if r.fine and o['gilding']:
                rail('neck_line',x+.016,x+gap-.016,top-.043,.161,.028,.018,.004)
    def outline(self,y,offset):
        return [pt(mul(Y,y),f.n,d+offset,f.t,w+offset*self.r.k)
                for f,(d,w,_) in zip(self.r.faces,self.side_plan)]
    def band(self,key,profile):
        self.m.skin(key,[self.outline(y,self.apron+offset) for y,offset in profile])
    def blocks(self,face,key,inside,outside,bottom,top,segment,bevel):
        # Each stone is mitred at a corner. Mortar joints continue around all sides.
        d,w,_=self.j.plan(face)
        count=max(1,round(2*(w+outside*self.r.k)/segment))
        for j in range(count):
            rings=[]
            for end in (0,1):
                u=2*(j+end)/count-1
                seam=.0035*(1 if not end else -1) if 0<j+end<count else 0
                row=[]
                for a,b in box((outside-inside)*.5,(top-bottom)*.5,bevel):
                    z=(inside+outside)*.5-a
                    row.append(pt(mul(Y,(top+bottom)*.5+b),face.n,d+z,face.t,(w+self.r.k*z)*u+seam))
                rings.append(row)
            self.m.skin(key,rings)
    def stage(self):
        H,r,m=self.H,self.r,self.m
        s=min(1.,H/.62)
        border=self.apron
        # A closed core remains under the jointed coping and floor stones.
        self.band('foundation',[(0.,-.046),(.035*s,-.015),(.116*s,-.015),(.141*s,-.116),
                                (H-.164*s,-.116),(H-.126*s,-.049),(H-.057*s,-.049)])
        rich=self.o['podiumstyle']==1
        if rich:
            self.band('stone_rim',[(.066*s,-.04),(.082*s,0),(.137*s,0),(.167*s,-.043),
                                   (.179*s,-.043),(.196*s,-.075)])
            self.band('stone_rim',[(H-.229*s,-.091),(H-.21*s,-.047),(H-.186*s,-.047),
                                   (H-.161*s,-.021),(H-.121*s,-.021),(H-.111*s,-.069)])
        for face in r.faces:
            a=.175*s if rich else .115*s
            b=H-(.208 if rich else .144)*s
            layers=max(1,round((b-a)/.392))
            for k in range(layers):
                dy=(b-a)/layers
                self.blocks(face,'course',border-.15,border-(.064 if rich else .045),
                            a+k*dy+.002,b if k==layers-1 else a+(k+1)*dy-.002,1.2-k%2*.12,.008*s)
            self.blocks(face,'coping',self.edge,border,H-.142*s,H,1.28,.013*s)
        paved=self.o['showfloor'] and not r.fast
        self.band('floor_bed',[(H-.078*s,-.189),(H-.018*s if paved else H,-.189)])
        if paved: self.floor_tiles(s)
    def floor_tiles(self,s):
        r,m=self.r,self.m
        H=self.H
        # Clip a half-bond pattern to the exact convex polygon of the coping.
        edges=[(f.n[0],f.n[2],d+self.edge-.0035) for f,(d,_,_) in zip(r.faces,self.side_plan)]
        loop=self.outline(0,self.edge)
        tile=self.o['paversize']
        nx=ceil(max(abs(p[0]) for p in loop)/tile)+1
        nz=ceil(max(abs(p[2]) for p in loop)/tile)+1
        for iz in range(-nz,nz+1):
            z=(iz-.5)*tile+.0029
            for ix in range(-nx,nx+1):
                x=(ix-.5+.5*(iz%2))*tile+.0029
                side=tile-.0058
                poly=[(x,z),(x,z+side),(x+side,z+side),(x+side,z)]
                for a,b,d in edges:
                    if len(poly)<3: break
                    result=[]
                    old=poly[-1]
                    prev=old[0]*a+old[1]*b-d
                    for v in poly:
                        dist=v[0]*a+v[1]*b-d
                        if (prev>0)!=(dist>0):
                            t=prev/(prev-dist)
                            result.append((old[0]+t*(v[0]-old[0]),old[1]+t*(v[1]-old[1])))
                        if dist<=0: result.append(v)
                        prev,old=dist,v
                    poly=result
                if len(poly)<3: continue
                poly=[v for j,v in enumerate(poly) if abs(v[0]-poly[j-1][0])+abs(v[1]-poly[j-1][1])>1e-5]
                if len(poly)<3: continue
                if abs(sum(v[0]*poly[j-1][1]-v[1]*poly[j-1][0] for j,v in enumerate(poly)))<.00015: continue
                cx=sum(v[0] for v in poly)/len(poly)
                cz=sum(v[1] for v in poly)/len(poly)
                profile=[(-.021,1.),(-.004,1.),(0.,.989)] if r.fine else [(-.021,1.),(0.,1.)]
                m.skin('paver_alt' if (ix*37+iz*7)%11 in (2,4,6) else 'paver',
                       [[(cx+(vx-cx)*u,H+y*s,cz+(vz-cz)*u) for vx,vz in poly] for y,u in profile])
    def stair(self,face,depth,x,width):
        r,m,o=self.r,self.m,self.o
        r.entries+=1
        n=int(o['staircount'])
        r.risers+=n
        H=self.H
        dh=H/n
        run=o['tread']
        a=pt((0.,0.,0.),face.n,depth+self.apron,face.t,x)
        def p(dist,y,lat=0.): return pt(ma(a,face.t,lat),face.n,dist,Y,y)
        def block(key,s,e,b,t,w,rad):
            m.beam(key,p((s+e)/2,(b+t)/2,-w/2),p((s+e)/2,(b+t)/2,w/2),e-s,t-b,rad)
        th=min(.069,dh*.44)
        # Riser n ends at the terrace paving level, with no extra step above it.
        for i in range(n):
            y=H-i*dh
            s,e=i*run,(i+1)*run
            block('stair_cheek',s-.001 if i else -.034,e-.025,0.,y-th+.002,width+.017,.005)
            block('stair',s-.006 if i==0 else s+.002,e+.004,y-th,y,width+.009,min(th*.22,.012))
        w=min(.215,.144*width)
        for sign in (-1,1):
            q=(width*.5+w*.5)*sign
            # Solid sloping side stone, separate rounded coping and a square toe.
            facepts=[(-.018,0.),(n*run+.063,0.),(n*run+.063,dh+.039),
                     (n*run,dh+.084),(run,H+.084),(-.018,H+.084)]
            m.skin('stair_cheek',[[p(s,y,q+offset) for s,y in reversed(facepts)] for offset in (-w*.5,w*.5)])
            crest=[(-.021,H+.096),(run-.017,H+.096),
                   (run+.017,H+.096-.017*dh/run),(n*run+.022,dh+.09)]
            m.skin('coping',[[pt(p(z,y,q),face.t,a,Y,b) for a,b in box(.5*w+.0145,.034,.009)]
                             for z,y in crest])
            m.beam('stone_rim',p(n*run-.025,0,q),p(n*run-.025,dh+.127,q),w+.028,.173,.014,face.n)

PARAMS = [
 ('屋面形制',[
    ('assembly','生成范围',3,('仅屋顶','屋顶与斗拱梁架','仅斗拱梁架','完整亭子','仅柱网与台基','仅台基与踏步')),
    ('roof','屋顶形式',0,('庑殿顶','歇山顶','攒尖顶')),
    ('quality','建模精度',2,('轮廓 · 隐去瓦件','标准 · 简化细部','精细 · 瓦作与脊饰')),
    ('palette','预览配色',0,('素模 · 灰白','青瓦 · 朱漆描金','琉璃 · 金瓦朱漆')),
    ('width','面阔（米）',12.,6.,26.,'{ roof == 2 }'),
    ('depth','进深（米）',8.,3.,16.,'{ roof == 2 }'),
    ('inset','收山距离（米）',1.18,.35,3.,'{ roof != 1 }'),
    ('push','推山递减率',.10,0.,.25,'{ roof != 0 }'),
    ('sides','攒尖边数',1,('四角','六角','八角'),'{ roof != 2 }'),
    ('radius','柱圈内切半径（米）',3.72,1.8,8.,'{ roof != 2 }'),
    ('overhang','出檐（米）',1.06,.52,2.1),
    ('rise','总举高倍率',1.,.6,1.65)
 ]),
 ('举折与翼角',[
    ('profile','举架方式',0,('清式 · 五七八九举','宋式 · 四步举折示例','自定 · 檐至脊四步')),
    ('grade1','第一步坡度',.5,.2,1.3,'{ profile != 2 }'),
    ('grade2','第二步坡度',.7,.2,1.5,'{ profile != 2 }'),
    ('grade3','第三步坡度',.8,.2,1.6,'{ profile != 2 }'),
    ('grade4','第四步坡度',.9,.2,1.8,'{ profile != 2 }'),
    ('lift','翼角起翘（米）',.80,0.,1.6),
    ('flare','翼角冲出（米）',.26,0.,.67),
    ('wingspan','沿檐起翘范围（米）',2.95,1.,6.),
    ('wingrun','向脊过渡范围（米）',2.85,1.,6.)
 ]),
 ('瓦作与脊饰',[
    ('pitch','瓦垄间距（米）',.214,.155,.335),
    ('length','每排露明长度（米）',.296,.195,.5),
    ('rafterpitch','椽子间距（米）',.309,.235,.55),
    ('ridgewidth','脊身模数（米）',.335,.26,.51),
    ('crestlift','正脊端部上扬',.53,0.,1.35,'{ roof == 2 }'),
    ('crownscale','攒尖宝顶倍率',1.,.72,1.38,'{ roof != 2 }')
 ]),
 ('斗拱与梁架',[
    ('bays','面阔间数',1,('一间','三间','五间','七间'),'{ roof == 2 }'),
    ('deepbays','进深间数',2,1,6,'{ roof == 2 }'),
    ('fillsets','每间补间斗拱数',1,0,3),
    ('tiers','斗拱层数',1,('双层','三层')),
    ('dgscale','斗拱大小倍率',1.,.72,1.33),
    ('reach','斗拱出挑比例',.46,.32,.68),
    ('showdg','显示斗拱与檐枋',True),
    ('showframe','显示内梁架',True),
    ('gilding','细部线脚与枋心',True)
 ]),
 ('檐柱与柱础',[
    ('postheight','柱身净高（米）',3.18,1.85,6.),
    ('diameter','柱脚直径（米）',.364,.18,.64),
    ('taper','柱身收分比例',.068,0.,.19),
    ('footstyle','柱础形式',2,('鼓镜','素覆盆','莲瓣覆盆')),
    ('footscale','柱础大小倍率',1.,.8,1.32),
    ('spandrels','柱头雀替',True),
    ('seatstyle','坐凳栏',2,('不设','素坐凳','带回纹靠背')),
    ('seatheight','坐面高度（米）',.465,.33,.61,'{ seatstyle == 0 }'),
    ('showposts','显示檐柱及雀替',True),
    ('showfeet','显示柱础',True)
 ]),
 ('台基与踏步',[
    ('podiumheight','台基高度（米）',.72,.28,1.56),
    ('apron','柱外留边（米）',.795,.46,2.05),
    ('podiumstyle','台基石作',1,('素面条石','分层线脚')),
    ('paversize','方砖边长（米）',.545,.25,1.2),
    ('access','踏步入口',2,('不设踏步','正面','前后对穿','每面一处')),
    ('staircount','每道踏步级数',4,2,10,'{ access == 0 }'),
    ('tread','踏面进深（米）',.34,.21,.55,'{ access == 0 }'),
    ('stairwidth','踏步净宽（米）',2.68,.65,6.,'{ access == 0 }'),
    ('showbase','显示台基及踏步',True),
    ('showfloor','显示铺地方砖',True)
 ]),
 ('构件显隐',[
    ('shell','望板与连檐',True),
    ('timber','角梁、檐椽与飞椽',True),
    ('tiles','板瓦与筒瓦',True),
    ('ends','瓦当与滴水',True),
    ('ridges','脊座、脊身与脊筒',True),
    ('ornaments','素脊端头与宝顶',True),
    ('mountain','山花、博风与悬鱼',True)
 ])
]
def defaults():
    return {p[0]:p[2] for label,items in PARAMS for p in items}

def colour(key,palette):
    family,rgb=PARTS[key]
    if palette==0: return (.64,.64,.64)
    if palette==2 and family=='glaze':
        return (.77,.398,.077) if key not in ('pan','ridge_base') else (.59,.249,.046)
    return rgb

def cook(sop):
    import hou
    from array import array
    g=sop.geometry()
    node=sop.parent()
    options={k:node.parm(k).eval() for k in defaults()}
    r=Roof(options)
    mesh=r.build()
    g.clear()
    g.addAttrib(hou.attribType.Prim,'Cd',(1.,1.,1.))
    g.addAttrib(hou.attribType.Prim,'part_id',0)
    g.addAttrib(hou.attribType.Prim,'name','')
    g.createPoints(mesh.points)
    del mesh.points
    colors,ids,names=array('f'),array('i'),[]
    for i,key in enumerate(PARTS):
        if key not in mesh.groups: continue
        polys=mesh.groups.pop(key)
        n=len(polys)
        # Houdini winds clockwise when seen from the outside.
        prims=g.createPolygons([p[::-1] for p in polys])
        g.createPrimGroup(key).add(prims)
        colors.extend(array('f',colour(key,options['palette']))*n)
        ids.extend(array('i',[i])*n)
        names.extend([key]*n)
        del prims,polys
    if names:
        g.setPrimFloatAttribValuesFromString('Cd',colors.tobytes())
        g.setPrimIntAttribValuesFromString('part_id',ids.tobytes())
        g.setPrimStringAttribValues('name',names)
    for k,val in [('roof_type',('wudian','xieshan','zanjian')[r.kind]),('tile_count',r.tiles),('tile_columns',r.cols),
                  ('ridge_height',float(r.height(r.S))),('effective_depth',2.*r.D),
                  ('ridge_length',0. if r.pavilion else 2*(r.A+r.E-r.setback(r.S))),('hip_count',r.n),
                  ('bracket_count',r.brackets),('corner_sets',r.corners),('frame_count',r.bents),
                  ('column_count',r.posts),('base_count',r.sockets),('entry_count',r.entries),
                  ('riser_count',r.risers),('bench_count',r.seats),('floor_y',float(r.floor_y)),
                  ('effective_diameter',float(r.post_diameter)),('eave_y',float(r.eave_y))]:
        g.addAttrib(hou.attribType.Global,k,val)
        g.setGlobalAttribValue(k,val)
