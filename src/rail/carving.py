"""Relief in the local plane of each panel. The same cutter is used on the drum faces."""
if 'Layout' not in globals():
    from layout import *

def edge_box(x,y,r):
    r=min(r,.4*x,.4*y)
    return [(-x+r,-y),(x-r,-y),(x,-y+r),(x,y-r),(x-r,y),(-x+r,y),(-x,y-r),(-x,-y+r)]

class Relief:
    def __init__(self,m,origin,u,v,n,depth,fine):
        self.m,self.origin,self.u,self.v,self.n,self.depth,self.fine=m,origin,u,v,n,depth,fine
    def p(self,x,y,z=0):
        return pt(ma(self.origin,self.n,z),self.u,x,self.v,y)
    def border(self,key,w,h,cut,bead):
        # A mitred edge with alternating raised fillet, recess, and rounded inner edge.
        levels=[(0,-.22),(.10,.75),(.33,1.),(.49,.65),(.59,.32),(.68,.49),(.82,.62),(1.,-.16)]
        if not self.fine: levels=[levels[i] for i in (0,2,4,7)]
        rings=[]
        for k,z in levels:
            d=k*bead
            rings.append([self.p(x,y,z*bead*.51) for x,y in edge_box(w-d,h-d,max(.004,cut-.55*d))])
        self.m.skin(key,rings,False)
    def leaf(self,a,b,wide,bend=0.,scale=1.,key='leaf'):
        # A pointed blade, convex shoulders and a raised midrib. Ends sink into the field.
        x,y=sub((*b,0),(*a,0))[:2]
        d=hypot(x,y)
        if d<.0001: return
        dx,dy=-y/d,x/d
        rings=[]
        section=[(1,-.23),(.94,.07),(.63,.61),(.28,.82),(0,1.06),(-.28,.82),
                 (-.63,.61),(-.94,.07),(-1,-.23),(0,-.38)]
        if not self.fine: section=[section[i] for i in (0,2,4,6,8)]
        for t,w,r in [(.0,.048,.12),(.19,.61,.58),(.44,.95,.88),(.67,1,1.),(.85,.685,.68),(1,.043,.17)]:
            offset=bend*4*t*(1-t)
            rings.append([self.p(a[0]+x*t+dx*(offset+q*wide*w),a[1]+y*t+dy*(offset+q*wide*w),
                                 self.depth*scale*z*r) for q,z in section])
        self.m.skin(key,rings)
    def stem(self,points,r=.009,tip=.22,key='tendril'):
        # Tapered low-relief strokes with a flat back below the plane.
        rings=[]
        n=len(points)
        for j,(x,y) in enumerate(points):
            dx=points[min(n-1,j+1)][0]-points[max(0,j-1)][0]
            dy=points[min(n-1,j+1)][1]-points[max(0,j-1)][1]
            l=max(.00001,hypot(dx,dy))
            width=r*(1-(1-tip)*(j/(n-1))**2)
            rings.append([self.p(x-dy/l*width*q,y+dx/l*width*q,z*min(self.depth*.77,width*.84))
                          for q,z in ((1.,-.35),(1.,.05),(.7,.72),(0.,1.),(-.7,.72),(-1.,.05),(-1.,-.35))])
        self.m.skin(key,rings)
    def flower(self,x,y,r,key='rosette'):
        old=self.depth
        self.depth=min(self.depth,r*.167)
        layers=[(10,1.,.268,.0,.94),(8,.675,.209,.5,1.29)] if self.fine else [(8,1.,.331,.0,1.)]
        for count,rad,w,phase,h in layers:
            for k in range(count):
                a=(k+phase)*2*pi/count
                def at(t): return (x+cos(a)*r*t,y+sin(a)*r*t)
                self.leaf(at(.082),at(rad),w*r,.018*r,h,key)
        self.m.turn(key,self.p(x,y),self.n,[(self.depth*z,r*rad) for z,rad in
                    [(-.14,.187),(.86,.221),(1.26,.209),(1.38,.176),(1.47,.164),(1.58,.102),(1.62,.022)]],
                    24 if self.fine else 12)
        self.depth=old
    def medallion(self,x,y,r):
        rings=[]
        for scale,height in [(1.,-.13),(.983,.23),(.948,.56),(.90,.65),(.88,.36),(.84,-.11)]:
            rings.append([self.p(x+dx*r*scale,y+dy*r*scale,self.depth*height)
                          for dx,dy in circle(48 if self.fine else 20)])
        self.m.skin('medallion',rings,False)
        self.flower(x,y,.834*r)
    def sprigs(self,w,h,cloud):
        if min(w,h)<.032: return
        r=min(.935*h,.46*w)
        if cloud:
            # A broad central ruyi with two counter-rotating cloud tails.
            for s in (-1,1):
                pts=[(x*r*s,y*r) for x,y in [(0,-.91),(.06,-.72),(.27,-.49),(.7,-.32),(.90,-.14),
                     (.98,.106),(.94,.34),(.78,.49),(.53,.53),(.31,.45),(.235,.268),
                     (.27,.088),(.428,.04),(.505,.155)]]
                self.stem(pts,min(.014,.111*r),.18,'cloud')
                self.leaf((0,-.42*r),(s*.175*r,r*.79),r*.154,.037*r*s,1.08,'cloud')
        else: self.medallion(0,0,r)
        if w<1.59*r: return
        for s in (-1.,1.):
            span=w-r*.90
            def at(x,y): return (s*(r*.90+x*span),h*y)
            def stroke(segments,thick,tip):
                pts=[]
                for segment in segments:
                    a,b,c,d=segment
                    for i in range(0 if not pts else 1,15 if self.fine else 7):
                        t=i/(14 if self.fine else 6)
                        pts.append(at(*[a[j]*(1-t)**3+3*b[j]*t*(1-t)**2+3*c[j]*t*t*(1-t)+d[j]*t**3 for j in (0,1)]))
                self.stem(pts,min(thick,h*.117,span*.104),tip,'cloud' if cloud else 'tendril')
            stroke([((-.008,-.17),(.17,-.98),(.49,-.85),(.637,.006)),
                    ((.637,.006),(.796,.96),(1.05,.73),(.964,-.105)),
                    ((.964,-.105),(.879,-.69),(.732,-.264),(.833,.023)),
                    ((.833,.023),(.861,.14),(.92,.023),(.891,-.06))],.014,.21)
            if span<.14: continue
            stroke([((.066,-.407),(.21,-.104),(.094,.816),(.35,.808)),
                    ((.35,.808),(.56,.812),(.521,-.25),(.341,.116)),
                    ((.341,.116),(.258,.276),(.314,.568),(.374,.394))],.010,.23)
            small_flower=self.fine and span>.285 and not cloud
            leaves=[((.19,-.57),(.413,-.219),.016,.027),((.548,-.39),(.709,-.85),-.022,.026),
                    ((.676,.176),(.584,.91),.022,.023),((.797,.585),(.995,.837),.015,.02),
                    ((.179,.285),(.024,.777),-.021,.023)]
            if not small_flower: leaves.append(((.69,-.726),(.944,-.55),.016,.019))
            for a,b,k,wid in leaves:
                self.leaf(at(*a),at(*b),min(wid,h*.176,span*.082),s*k*min(1.,h/.126),.96,
                          'cloud' if cloud else 'leaf')
            if small_flower:
                stroke([((.578,-.272),(.672,-.312),(.677,-.672),(.808,-.662))],.007,.36)
                self.flower(*at(.82,-.651),min(.037,h*.235,span*.071),'posy')
            if cloud:
                stroke([((.15,-.67),(.31,-.99),(.37,-.96),(.605,-.796))],.009,.14)

def square_turn(m,key,origin,t,n,profile,bevel=.10):
    m.skin(key,[[pt(ma(origin,Y,y),t,x,n,-z) for x,z in edge_box(w,w,w*bevel)] for y,w in profile])

class Masonry(Layout):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fast=self.o['detail']==0
        self.fine=self.o['detail']==2
        self.sides=32 if self.fine else 16 if not self.fast else 8
        self.carves=0
        self.bottles=0
        self.drum_total=0
        self.sc=self.h/.96
        self.depth=.001*self.o['relief']
    def finial(self,base,t,n,w):
        o=self.o
        m=self.m
        if o['head']==0:
            p=[(-.05,.657),(.072,.673),(.126,.564),(.278,.413),(.325,.37)]
            square_turn(m,'pyramid',base,t,n,[(h*w,r*w) for h,r in p])
            return
        R=w*o['headscale']
        pearl=o['head']==1
        # The sepal backs penetrate a single turned core. Each is curved onto the
        # surface in polar coordinates so no dark triangular holes appear at the roots.
        levels=[(-.025,.473),(.028,.517),(.075,.522),(.116,.5),(.158,.433),(.174,.398)]
        if pearl:
            levels+=[(.239,.459),(.32,.508),(.409,.515),(.461,.474),(.505,.396)]
            levels+=[(.944+.468*sin(a),.478*cos(a)) for a in
                     [-1.048,-.91,-.75,-.59,-.43,-.27,-.11,.05,.21,.37,.53,.69,.85,1.01,1.17,1.33,1.47,1.55]]
        else:
            levels+=[(.226,.415),(.273,.477),(.36,.525),(.475,.552),(.591,.555),(.715,.531),
                     (.82,.484),(.927,.422),(1.05,.331),(1.155,.234),(1.267,.129),
                     (1.349,.063),(1.398,.031),(1.417,.009)]
        if self.fast: levels=levels[:1]+levels[2:-1:3]+levels[-1:]
        m.turn('pearl' if pearl else 'bud',base,Y,[(R*h,R*r) for h,r in levels],48 if self.fine else self.sides)
        if self.fast: return
        def radius(y):
            for (a,x),(b,z) in zip(levels,levels[1:]):
                if y<=b: return x+(z-x)*(y-a)/(b-a)
            return levels[-1][1]
        # Staggered tips and folded ridges, with broader overlapping shoulders.
        tiers=[(.177,.663,.119)] if pearl else [(.175,.984,.099),(.37,1.358,.055)]
        if not self.fine and not pearl: tiers=[(.17,1.26,.074)]
        for tier,(start,end,depth) in enumerate(tiers):
            count=12 if pearl else 9
            cross_section=[(1,-.24),(.91,.1),(.73,.48),(.48,.77),(.26,.87),(.085,.96),(0,1.13),
                        (-.085,.96),(-.26,.87),(-.48,.77),(-.73,.48),(-.91,.1),(-1,-.24),(0,-.62)]
            if not self.fine: cross_section=cross_section[::2]+[(0,-.65)]
            for j in range(count):
                a=2*pi*(j+.5*tier)/count
                rings=[]
                for f in seq(15 if self.fine else 7):
                    y=start+(end-start)*f
                    swell=sin(pi*f)
                    arc=pi/count*(.065+1.035*swell**.56)*(.95+.23*cos(f*pi))
                    bulge=depth*(.073+.955*swell**.87)
                    row=[]
                    for q,z in cross_section:
                        angle=a+q*arc
                        d=add(mul(t,cos(angle)),mul(n,sin(angle)))
                        row.append(pt(base,Y,y*R,d,(radius(y)+z*bulge-.004)*R))
                    rings.append(row)
                m.skin('sepal',rings)
    def pillar(self,p,t,lift,degree):
        o,m,h,w=self.o,self.m,self.h,self.w
        n=cross(t,Y)
        top=h+.088*self.sc
        # One unbroken vertical block carries both adjacent flights, even at a kink.
        plinth=.155*self.sc
        end=top-.076*self.sc
        if o['plinth']:
            square_turn(m,'post_foot',p,t,n,[(lift,w*.638),(lift+.018*self.sc,w*.651),
                        (plinth*.72+lift*.7,w*.63),(plinth+lift*.68,w*.537),(plinth*1.13+lift*.68,w*.511)])
        start=0 if not o['plinth'] else (plinth if not lift else plinth+lift*.54)
        start=max(lift,start)
        square_turn(m,'post',p,t,n,[(start,w*.50),(end+.009,w*.50)],.092)
        rim=[(-.10,.514),(-.087,.545),(-.069,.55),(-.049,.515),(-.031,.534),
             (-.012,.614),(.009,.62),(.028,.586),(.034,.542)]
        if self.fast: rim=[rim[0],rim[5],rim[-1]]
        square_turn(m,'post_collar',p,t,n,[(top+a*self.sc,b*w) for a,b in rim])
        if o['posttrim'] and not self.fast:
            lower=max(start,plinth+lift*.75)+.028*self.sc
            upper=end-.061*self.sc
            for u,v in [(t,n),(n,mul(t,-1)),(mul(t,-1),mul(n,-1)),(mul(n,-1),t)]:
                field=Relief(m,pt(p,Y,(upper+lower)*.5,v,w*.499),u,Y,v,self.depth,self.fine)
                field.border('post_frame',w*.368,(upper-lower)*.5,.12*w,.078*w)
                if self.fine:
                    for sg in (-1,1):
                        z=sg*((upper-lower)*.5-.15*w)
                        field.leaf((0,z),(0,z-sg*.39*w),w*.09,0,.442,'post_leaf')
        self.finial(ma(p,Y,top+.032*self.sc),t,n,w)
