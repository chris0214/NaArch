"""Stonework on a continuous platform, with three distinct openings to the south."""
if 'stone' not in globals():
    import stone
    import roof

class PlainBase(stone.Terrace):
    def waist(self,s):
        # Restrained jointed stonework as seen in the south photograph.
        edge=s.half-self.recess
        n=round(2*edge/1.42)
        for i in range(n):
            l=edge*(2*i/n-1)
            r=edge*(2*(i+1)/n-1)
            s.block(self.m,'facing',l+.002,r-.002,.361*self.H,.671*self.H,
                    -self.recess-.003,-self.recess+.022,.004)

class GateRail(stone.Rail):
    def __init__(self,grid,flights):
        self.grid=grid
        self.flights=flights
        super().__init__(dict(stone.defaults(),detail=min(1,grid.o['quality']),mode=5,height=.685,
                         spacing=1.82,postwidth=.211,posttrim=False,head=0,panel=0,hand=1,
                         panelratio=.526,vasepitch=1.9,enddrums=False))
    def finial(self,base,t,n,w):
        # A cylindrical capital with moulded edges, the carving is intentionally unresolved.
        self.m.turn('head',base,roof.Y,[(y*w,r*w) for y,r in
                    [(-.07,.46),(.01,.53),(.13,.54),(.18,.489),(1.34,.489),
                     (1.39,.519),(1.49,.503),(1.57,.421),(1.61,.235)]],self.sides)
    def panel(self,p,q,t,stair,landing):
        super().panel(p,q,t,stair,landing)
        if self.fast or landing: return
        # Low cloud-shaped brackets under the stone handrail on the open panels.
        n=roof.cross(t,roof.Y)
        L=roof.dot(roof.sub(q,p),t)
        slope=(q[1]-p[1])/L
        if L<.64: return
        for s in (-1,1):
            x0=L/2-s*(L/2-self.w*.44)
            poly=[(.0,.604),(.0,.425),(.071,.425),(.092,.455),(.122,.453),
                  (.15,.480),(.168,.533),(.220,.548),(.236,.59),(.236,.604)]
            if s<0: poly=poly[::-1]
            self.m.skin('spandrel',[[roof.ma(roof.pt(p,t,x0+s*u,roof.Y,v+(x0+s*u)*slope),n,d)
                        for u,v in poly] for d in (-.041,.041)])
    def plan(self,paths,info):
        g=self.grid
        h=g.base
        x=g.side-.19
        z=g.front-.19
        def end(t): return (t,h,z)
        # The northern end is open to the elevated passage to Qianqinggong.
        for s in (-1,1):
            north=-g.rear+.19
            self.line(end(s*x),(s*x,h,north))
            self.line((s*x,h,north),(s*(g.rearaxis+g.rearstep),h,north))
            self.line((s*g.rearwalk,h,north),(s*g.rearwalk,h,north-4.45),3)
        prev=-x
        for off,fl in self.flights:
            self.line(end(prev),end(off-fl.axis),5 if off<0 else 1)
            prev=off+fl.axis
            for s in (-1,1):
                xx=off+s*fl.axis
                a=(xx,h,g.front+fl.run-.016)
                b=(xx,fl.dh,g.front+fl.length-.016)
                self.line(end(xx),a,1,True,(0.,.101),True)
                self.line(a,b,3 if off==0 else 2,True,(.101,.101))
        self.line(end(prev),end(x),5)

def stonework(g):
    o=g.o
    q=min(1,o['quality'])
    settings=dict(stone.stone_defaults(),rise=g.base,front=2*g.side,deep=g.front+g.rear,
                  detail=q,mode=2,petals=False,field=0,flag=.83,rails=False,recess=.133,
                  postwidth=.211,pattern=0,stairsizing=1,ribs=False,drums=False)
    deck=PlainBase(settings)
    m=deck.build()
    m.points=[(x,y,z+.5*(g.front-g.rear)) for x,y,z in m.points]
    def flight(**parameters):
        # Validate the FINAL rise per step in metres. Only convert it back to
        # local space after validation, since the assembly applies g.scale later.
        part=stone.Terrace(dict(settings,mode=1,rise=o['baseh'],**parameters))
        part.H=g.base
        part.dh=g.base/part.count
        return part
    # A short length of the raised path is included, beyond it the site continues.
    def base_block(key,x,h,z,width,dy,depth):
        m.beam(key,(x-width/2,h,z),(x+width/2,h,z),depth,dy,.009)
    length=4.45
    base_block('rear_bed',0,g.base*.5-.07,-g.rear-length/2,2*g.rearwalk+.16,g.base-.14,length)
    for i in range(5):
        for k in (-1,0,1):
            w=(2*g.rearwalk+.16)/3
            base_block('paving',w*k,g.base-.070,-g.rear-length*(i+.5)/5,w-.006,.14,length/5-.008)
    for sign in (-1,1):
        fl=flight(opening=2*g.rearstep-.211*1.24,
                              tread=length/o['wings'],steps=o['wings'],slopepanel=False)
        part=fl.build()
        part.points=[(sign*g.rearaxis-x,y,-g.rear-z) for x,y,z in part.points]
        stone.combine(m,part,'north_')
    flights=[]
    for off in (-g.axis,0.,g.axis):
        mid=off==0.
        n=o['levels' if mid else 'wings']
        run=o['centralrun' if mid else 'run']
        fl=flight(opening=2*(g.walk if mid else g.sidewalk)-.211*1.24,
                              tread=run/n,steps=n,slopepanel=mid,carpet=2.06*g.walk/2.19)
        part=fl.build()
        part.points=[(x+off,y,z+g.front) for x,y,z in part.points]
        stone.combine(m,part,'imperial_' if mid else 'outer_')
        flights.append((off,fl))
    stone.combine(m,GateRail(g,flights).build(),'rail_')
    return m
