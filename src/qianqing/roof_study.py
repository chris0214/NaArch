"""A measured-image variant of the NaRoof hip-and-gable solver.
Share tiling, the deck profile and the ridge sections. Supply asymmetric step
lengths, straight ridge, plain gables and individually terminated corner rafters.
"""
if 'roof' not in globals():
    import roof
    from glaze import ridge_castings,stamp_end,painted_tip,angle_nose
from math import sqrt, sin, cos, pi, ceil

class Kiln(roof.Mesh):
    """Very small piece-to-piece shifts, stable for each course at every detail level."""
    def skin(self,key,rings,caps=True):
        if key in ('cover','pan'):
            x,_,z=rings[0][0]
            salt=abs(round(x*1000)*73856093 ^ round(z*1000)*19349663)%19
            if salt in (0,1): key+='_ochre'
            elif salt<6: key+='_amber'
            elif salt<10: key+='_light'
        super().skin(key,rings,caps)

class SouthRoof(roof.Roof):
    def __init__(self,grid):
        self.grid=grid
        p=grid.o
        super().__init__(dict(roof.defaults(),roof=getattr(grid,'form',1),width=2*grid.A,depth=2*grid.D,
                      radius=grid.D,sides=0,push=0.,
                      overhang=p['over'],inset=p['inset'],quality=p['quality'],lift=p['lift'],
                      flare=grid.rush,wingrun=2.26,wingspan=p['wing'],pitch=p['pitch'],
                      length=p['length'],ridgewidth=.424,rafterpitch=p['rafter'],
                      ends=True,ridges=True,timber=False,ornaments=False))
        # First step is the alley, then three shorter runs, slightly decreasing toward the ridge.
        inner=grid.Z[1]
        self.stations=[0.,self.E,self.E+p['aisle'],self.S-inner*.638,self.S-inner*.305,self.S]
        y0=p['eaves']-.056
        y1=y0+.325*self.E
        top=p['ridge']-self.t*.36-self.f*1.35*1.17
        slopes=getattr(grid,'slopes',(.50,.67,.82,.90))
        d=self.stations
        weights=[s*(z-x) for s,x,z in zip(slopes,d[1:],d[2:])]
        self.levels=[y0,y1]
        for w in weights: self.levels.append(self.levels[-1]+(top-y1)*w/sum(weights))
        grad=[(b-a)/(y-x) for a,b,x,y in zip(self.levels,self.levels[1:],d,d[1:])]
        self.tangents=[.155]+[2*a*b/(a+b) for a,b in zip(grad,grad[1:])]+[grad[-1]*1.04]
        self.wing=self.L
        self.faces=[GateFace(self,i) for i in range(4)]
        self.paths=[]
        self.angles=[]
        # Preserve the two fixed datums at the bottom of tie and purlin.
        self.tie_height=min(p['tieh'],self.y_purlin(1)-p['clearance']-.164-.14-.36)
        self.sets,self.knees,self.heart=[],[],[]
        self.throw=getattr(grid,'throw',.329)
        self.half_angle=.148
        self.ridge_units=0
        self.moulds={}
        self.end_counts=[0,0]
        self.head_counts=[0,0]
        self.o['ends']=False  # single local generator for both cutaway and complete eaves
    def height(self,s):
        # Cubic Hermite over physical distances. No spline over equally spaced index values.
        i=next((i for i,q in enumerate(self.stations[1:]) if s<=q),4)
        dx=self.stations[i+1]-self.stations[i]
        t=(s-self.stations[i])/dx
        return (self.levels[i]+(self.levels[i+1]-self.levels[i])*t*t*(3-2*t)
                +dx*t*(1-t)*((1-t)*self.tangents[i]-t*self.tangents[i+1]))
    def y_purlin(self,i): return self.levels[i]-.495
    def main_ridge(self):
        p=self.grid.o
        g=self.A-p['inset']
        y=self.height(self.S)+self.t*.36
        # A historic south elevation shows cross joints, not regularly spaced
        # bosses. Keep the crest and underlying bearing datum unchanged.
        f=self.f*1.35
        n=max(4,round(2*g/.685)) if not self.fast else 1
        self.ridge_units=n
        for j in range(n):
            lo,hi=(g*(2*k/n-1) for k in (j,j+1))
            tone=(j*137+j*j*63)%17
            for key,profile in [
                ('ridge_base',[(.711,-.17),(.711,.054),(.621,.141),(.552,.162),(.541,.26)]),
                ('ridge_band',[(.53,.216),(.545,.239),(.544,.28),(.428,.329),(.392,.384),
                               (.387,.657),(.438,.701),(.45,.802)]),
                ('ridge_cap',[(.479,.756),(.49,.813),(.475,.861),(.337,.90),(.293,.943),
                              (.268,1.013),(.215,1.08),(.146,1.133),(.078,1.159),(.022,1.17)])]:
                outline=profile+[(-a,b) for a,b in reversed(profile)]
                levels=[(lo+.001,.962),(lo+.013,1.),(hi-.013,1.),(hi-.001,.962)]
                if self.fast: levels=[(lo,1.),(hi,1.)]
                if self.fine and key=='ridge_cap':
                    levels[1:2]=[(lo+.007,1.024),(lo+.025,1.026),(lo+.034,1.)]
                mid=(profile[0][1]+profile[-1][1])/2
                part=key if tone>5 or self.fast else key+('_ochre' if tone<2 else '_light')
                self.m.skin(part,[[(x,y+f*(mid+(b-mid)*s),-a*f*s) for a,b in outline]
                                  for x,s in levels])
        self.m.beam('ridge_bed',(-g,y+.484*f,0.),(g,y+.484*f,0.),
                    .69*f,.92*f,.025)
        ridge_castings(self)
    def gold_bed(self):
        # At the seat the lower tail bears directly on the top of the block.
        return self.y_purlin(2)-.164-.122
    def corner_pair(self,sx,sz):
        # Separate structural tail from the much shorter visible hip. q measures
        # outward along EACH axis from the corner post, not along the diagonal.
        g=self.grid
        e=self.E
        gold=-g.o['aisle']
        bearings=[(gold,self.y_purlin(2),.164),(0.,self.y_purlin(1),.167),
                  (self.throw,self.y_purlin(1)-.054,.121)]
        def at(q,y):
            return (sx*(g.A+q),y,sz*(g.D+q))
        def ordinate(q):
            # Invert the plan displacement applied to BOTH adjoining eaves.
            lo,hi=0.,self.stations[2]+.22
            for _ in range(26):
                s=(lo+hi)*.5
                if e-s+g.rush*self.fade(s)>q: lo=s
                else: hi=s
            return self.height(s)+g.o['lift']*self.fade(s)
        def depths(q):
            y=ordinate(q)
            split=y-.439
            bottom,top=split-.337,y-.141
            lower=upper=split
            for u,cy,rad in bearings:
                # Cut a conservative seat over the full width of a skew beam.
                # At the return the two tails clasp the crossed lower purlins.
                d=max(0.,abs(u-q)-self.half_angle/sqrt(2.))
                if d>rad+.019: continue
                h=sqrt(max(0.,rad**2-d*d))
                f=roof.clamp((rad+.019-d)/.013,0.,1.)
                lower=min(lower,split+f*(cy-h-split))
                upper=max(upper,split+f*(cy+h-split))
            bottom=min(bottom,lower-.122)
            if abs(q-gold)<.106: bottom=self.gold_bed()
            return bottom,lower,upper,max(top,upper+.073)
        tail=gold-.14
        v=roof.unit((sx,0.,sz))
        cross=roof.cross(roof.Y,v)
        def build(key,head,j):
            # Keep the cheek vertical. Each profile ring includes both arrises of the seat.
            qs={head,tail,0.,self.throw,gold,gold-.104,gold+.104,e,e+g.rush*2/3}
            qs.update(head-(head-tail)*t for t in roof.seq(56))
            for u,cy,rad in bearings:
                for sign in (-1,1):
                    for d in (0.,.5*rad,.8*rad,.95*rad,rad,rad+.006,rad+.019):
                        qs.add(u+sign*(d+self.half_angle/sqrt(2.)))
            rings=[]
            for q in sorted(qs):
                if not tail<=q<=head: continue
                a,b=depths(q)[j:j+2]
                rings.append([roof.pt(at(q,(a+b)/2),cross,x,roof.Y,y)
                             for x,y in roof.box(self.half_angle,(b-a)/2,.009)])
            self.m.skin(key,rings)
            return at(head,sum(depths(head)[j:j+2])/2)
        old=build('old_angle',e+g.rush*2/3,0)
        young=build('young_angle',e+g.rush,2)
        self.angles.append((sx,sz,old,young,at(gold,bearings[0][1]),depths(gold)))
        angle_nose(self,old,young,v)
    def fade(self,s):
        t=max(0.,1.-s/self.L)
        return t*t*(1.5-.5*t)
    def make(self,rafters,angle_only=False):
        self.m=Kiln()
        if self.grid.o['pick']==10:
            self.main_ridge()
            return self.m
        for f in self.faces:
            f.m=self.m
            if rafters:
                if not angle_only: f.timber()
                if f.i in (0,2):
                    for sign in (-1,1): self.corner_pair(sign,1 if f.i==0 else -1)
                continue
            if self.grid.o['pick']==11:
                f.end_tiles()
                continue
            f.deck()
            if not self.fast: f.tiling()
            if f.side and self.gable: f.gable_end()
            elif self.pavilion: f.hip(1)
            elif f.side: pass
            else:
                f.hip(-1)
                f.hip(1)
            if not self.fast: f.end_tiles()
        if not rafters and self.grid.o['pick']!=11:
            if self.pavilion:self.finial()
            else:self.main_ridge()
        return self.m

class GateFace(roof.Face):
    def point(self,s,x,z=0):
        # Spread the lift along the whole lower hip. The two adjoining faces
        # meet on the same diagonal, avoiding a deep artificial dip near the lip.
        r=self.r
        w=self.width(s)
        d=r.A+r.E-r.setback(s) if self.side else r.S-s
        if s<r.L:
            a=roof.clamp(1-(w-abs(x))/min(w,r.o['wingspan']),0.,1.)
            k=r.fade(s)*a*a
            z+=k*r.o['lift']
            extra=k*r.o['flare']
            d+=extra
            x+=extra if x>0 else -extra
        return (self.t[0]*x+self.n[0]*d,r.height(s)+z,self.t[2]*x+self.n[2]*d)
    def end_tiles(self):
        # Match the half-pitch offset in Face.tiling. The frame turns with
        # the roof at the hip, including the tilt of the last tile.
        r=self.r
        n=max(4,round((self.W-.11)/r.t))
        pitch=(self.W-.09)/n
        for pan in (0,1):
            for i in range(-n,n+1-pan):
                x=pitch*(i+pan*.5)
                if self.limit(abs(x)+(.30 if pan else .16)*pitch)<.034:continue
                a=self.point(-.113,x)
                along=roof.sub(self.point(-.113,x+.018),self.point(-.113,x-.018))
                d=roof.unit(roof.ma(self.n,roof.Y,-.065))
                v=roof.unit(roof.cross(d,along))
                u=roof.cross(v,d)
                p=roof.pt(a,roof.Y,-.011 if pan else .056,d,.014 if pan else .052)
                stamp_end(self,not pan,p,d,u,v,pitch)
    def gable_end(self):
        r=self.r
        g=r.A-r.grid.o['inset']
        w=r.S-r.L
        h=r.height(r.L)
        def at(x,y,d): return roof.pt(roof.mul(roof.Y,y),self.n,g+d,self.t,x)
        def lid(x): return r.height(r.S-abs(x))
        n=2*ceil(w/.197)
        for j in range(n):
            a,b=[w*(2*k/n-1) for k in (j,j+1)]
            # Right-handed local X,Y,Z. Both board edges terminate precisely at the roof.
            self.m.skin('gable',[[at(x,h-.194,z) for x in (a,b)]+
                           [at(x,lid(x)+.013,z) for x in (b,a)] for z in (-.255,-.122)])
        for s in (-1,1):
            for k,d,y,t,depth in [('barge',-.035,-.17,.20,.268),('fascia',.012,-.353,.15,.11),
                                  ('gable_line',.08,-.264,.061,.044)]:
                self.m.sweep(k,[at(s*w*u,lid(w*u)+y,d) for u in roof.seq(32)],
                             roof.box(t*.5,depth*.5,.007),plumb=True)
        self.m.beam('barge',at(-w,h-.046,.01),at(w,h-.046,.01),.24,.27,.015)
        r.ridge([at(-w,h+.053,.1),at(w,h+.053,.1)],.78)
    def timber(self):
        r=self.r
        # Fixed spacing at the eaves. Tail rays meet the diagonal beam at DIFFERENT stations.
        # A gentle fan plus a limit on the inward gradient leaves the shafts full size.
        t=r.o['rafterpitch']
        n=max(1,round((self.W-.45)/t))
        stop=min(self.end-.012,r.stations[2])
        for j in range(-n,n+1):
            x=(self.W-.45)*j/n
            radius=r.o['wingspan']
            fan=max(0.,(abs(x)-self.W+radius)/(radius-.45))
            slope=.126*(1 if x>=0 else -1)*fan**2
            # w(s) = W-s on the hip. Start the bevelled end at the angle beam.
            cut=(self.W-abs(x)-r.half_angle*sqrt(2.))/(1-abs(slope))
            end=min(stop,cut)
            def path(a,b,h1,h2):
                count=max(3,ceil((b-a)/.285))
                return [self.point(s,x-slope*s,h1+(h2-h1)*u)
                        for u in roof.seq(count) for s in [a+u*(b-a)]]
            if end>.16:
                fly=path(.036,min(1.53,end),-.264,-.222)
                along=roof.sub(self.point(.036,x+.018),self.point(.036,x-.018))
                up=roof.unit(roof.cross(self.n,along))
                self.m.sweep('fly',fly,roof.box(.067,.068,.006),up=up)
                r.paths.append((self.i,'fly',j,fly))
                painted_tip(r,self.m,fly,True,up)
                r.head_counts[0]+=1
            if end>.66:
                # Ease toward the purlin, including the first bearing at the column line.
                body=path(.54,end,-.437,-.247 if end>1.57 else -.416)
                body=[roof.ma(p,roof.Y,.098*min(1.,max(0.,(.54+(end-.54)*u-.54)/(r.E-.54)))*
                      min(1.,max(0.,(stop-.54-(end-.54)*u)/(stop-r.E))))
                      for p,u in zip(body,roof.seq(len(body)-1))]
                self.m.tube('rafter',body,.079,12 if r.fine else 9)
                r.paths.append((self.i,'rafter',j,body))
                painted_tip(r,self.m,body,False,roof.Y)
                r.head_counts[1]+=1
            if not r.gable:
                # The hip continues to the ridge. Clip common rafters to the
                # diagonal on all four pitches, including the pavilion.
                x1=x-slope*stop
                limit=min(self.end,self.W-abs(x1)-r.half_angle*sqrt(2.))
                if limit>stop+.054:
                    upper=[self.point(stop+(limit-stop)*u,x1,-.237) for u in roof.seq(18)]
                    self.m.tube('upper_rafter',upper,.077,10)
                    r.paths.append((self.i,'upper',j,upper))
                continue
            if self.side or self.end<stop+.1: continue
            if end<stop-.01:
                # Behind the angle beam there is still a triangular strip up
                # to the gable. Separate jack rafters close it without crossing.
                x1=x-slope*end
                start=self.W-abs(x1)+r.half_angle*sqrt(2.)
                if abs(x1)<self.width(self.end)-.098 and start<stop+.57:
                    tail=[self.point(start+(self.end-start)*u,x1,-.237) for u in roof.seq(20)]
                    self.m.tube('jack',tail,.076,10)
                continue
            x1=x-slope*stop
            # Do not allow the converging tails to share a common end point.
            if abs(x1)>self.width(self.end)-.089: continue
            upper=[self.point(stop+(self.end-stop)*u,x1,-.237) for u in roof.seq(22)]
            self.m.tube('upper_rafter',upper,.077,10)
            r.paths.append((self.i,'upper',j,upper))
        # Span the upper edge of each tier of heads. Cut back each end
        # to the cheek of the diagonal beam, not through its centreline.
        for key,s,y,w,h in [('big_lian',.075,-.173,.085,.066),
                              ('small_lian',.587,-.355,.105,.066)]:
            half=self.width(s)-r.half_angle*sqrt(2.)
            curve=[self.point(s,half*(2*u-1),y) for u in roof.seq(128)]
            self.m.sweep(key,curve,roof.box(w*.5,h*.5,.004),plumb=True)
            if r.fine and r.grid.o['headpaint']:
                lip=[roof.pt(p,self.n,.501*w,roof.Y,-.19*h) for p in curve]
                self.m.sweep('lian_bead',lip,roof.box(.005,.007,.002),plumb=True)
