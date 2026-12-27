"""Qianqingmen working hypothesis: truss stations, single projection bracket envelopes,
rear portal and square lattices. No claim of inferred tenons or painting patterns."""
if 'roof' not in globals():
    import roof,qingfit
    from survey import PACES
    from polychrome import knee_pair,ridge_cloud
    from brackets import cornice
X,Y,Z=roof.X,roof.Y,roof.Z
ma,mul,add,pt,unit=roof.ma,roof.mul,roof.add,roof.pt,roof.unit
from math import cos,sin,pi,radians,ceil,sqrt

def block(m,key,p,w,h,d,bev=.007):
    if min(w,h,d)<=0.: raise ValueError('构件截面无效，请核对开间和标高。')
    m.beam(key,ma(p,X,-w/2),ma(p,X,w/2),d,h,min(bev,h*.34,d*.34))

def columns(g,r):
    m=roof.Mesh()
    for i,j in g.posts:
        x,z=g.X[i],g.Z[j]
        inside=(i,j) in g.inner if hasattr(g,'inner') else j in (1,2)
        h=r.y_purlin(2)-(.588 if hasattr(g,'inner') else .18) if inside else g.o['clearance']+r.tie_height+.006
        rad=g.o['postd']*.5
        p=(x,0,z)
        m.turn('foot',p,Y,[(0,rad*1.41),(.044,rad*1.405),(.061,rad*1.33),
                           (.104,rad*1.25),(.117,rad*1.13)],28)
        m.turn('inner' if inside else 'post',p,Y,[(.115,rad),(.16,rad),
                          (.28,rad*.989),(h*.56,rad*.951),(h-.16,rad*.913),(h,rad*.91)],
                          40 if r.fine else 24)
    return m

def arch(m,p,d,width,h,depth,key='gong'):
    # An arm seen from its front (view direction -d).
    q=[(0.,0.),(.41,0.),(.56,.048),(.707,.21),(.765,.35),(.823,.35),
       (.928,.495),(.971,.74),(1.,.74),(1.,1.)]
    profile=[(.5*x*width,y*h) for x,y in q]+[(-.5*x*width,y*h) for x,y in reversed(q[1:])]
    m.sweep(key,[ma(p,d,-depth/2),ma(p,d,depth/2)],profile)

def dou(m,p,w,h,key='dou'):
    m.skin(key,[[roof.add(p,(x,k*h,-z)) for x,z in roof.box(w*s,w*s,.007)]
                for k,s in [(0.,.32),(.39,.48),(.46,.5),(.78,.5),(1.,.482)]])

def ridge_joinery(m,g,r,a):
    yr=r.y_purlin(5)
    m.tube('ridge_purlin',[(-a+.165,yr,0.),(a-.165,yr,0.)],.164,24)
    # Investigated ridge assembly. The tie below the brackets remains red.
    block(m,'ridge_tie',(0,yr-.767,0),2*a-.396,.289,.228)
    block(m,'ridge_binder',(0,yr-.218,0),2*a-.398,.154,.191)
    for l,u in zip(g.X,g.X[1:]):
        l=max(-a+.573,l)
        u=min(a-.245,u)
        n=round((u-l)/1.41)
        for j in range(n):
            p=(l+j*(u-l)/n,yr-.628,0)
            dou(m,p,.235,.126,'ridge_dou')
            arch(m,ma(p,Y,.113),Z,.698,.132,.117,'ridge_arm')
            for dx in (-.279,0.,.279):
                dou(m,pt(p,Y,.239,X,dx),.137,.104,'ridge_dou')
    ridge_cloud(m,r,yr,2*a-.47)

def camel(m,x,y,z,h):
    # Tapered camel-back bearing under a beam. Long axis is in the depth direction.
    m.skin('camel',[[roof.add((x,y,z),(a,k*h,-b)) for a,b in roof.box(w,d,.019)]
                for k,w,d in [(0.,.144,.392),(.13,.153,.435),(.21,.152,.444),
                     (.31,.153,.398),(.44,.15,.357),(.585,.149,.32),(.76,.135,.285),
                     (.87,.127,.215),(1.,.126,.202)]])

def frame(g,r,with_cornice=True):
    m=roof.Mesh()
    if g.o['pick'] in (12,13):
        cornice(m,g,r,Z,X,g.X,g.o['pick']==13)
        if g.o['pick']==12:
            for x in g.X:
                m.turn('post',(x,0.,g.D),Y,[(g.o['clearance']-1.05,g.o['postd']*.464),
                       (g.o['clearance']+r.tie_height,g.o['postd']*.455)],32)
            for l,u in zip(g.X[1:4],g.X[2:5]):knee_pair(m,g,r,1,l,u)
        return m
    if g.o['pick']==14:
        ridge_joinery(m,g,r,g.A-g.o['inset'])
        return m
    for sign in (-1,1):
        if not with_cornice:break
        cornice(m,g,r,mul(Z,sign),mul(X,sign),g.X)
        cornice(m,g,r,mul(X,sign),mul(Z,-sign),tuple(reversed(g.Z)))
    a=g.A-g.o['inset']
    b=g.X[-2]
    out=g.o['clearance']
    bottom=out+.31
    # The beam ends under the four smaller upper steps, total width decreasing by the run.
    for i in (2,3,4):
        y=r.y_purlin(i)
        z=r.S-r.stations[i]
        for s in ((1,-1) if z>.001 else (1,)):
            m.tube('purlin',[(-a+.165,y,s*z),(a-.165,y,s*z)],.164,24)
            if i==2:
                # Leave space for the tail at either end instead of running
                # the horizontal tie through it.
                end=g.A-g.o['aisle']
                block(m,'under_purlin',(0,y-.246,s*z),2*(end-.245),.202,.169)
                for side in (-1,1):
                    x0,x1=end+.245,a-.185
                    if x1>x0:
                        block(m,'under_purlin',(side*(x0+x1)/2,y-.246,s*z),x1-x0,.202,.169)
            elif i<5: block(m,'under_purlin',(0,y-.246,s*z),2*a-.37,.202,.169)
    for x in g.X[1:-1]:
        open_bay=abs(x)==g.X[3]
        if open_bay:
            # Plate 492 has no free posts here. This bearer and its short
            # pedestal are a reversible section hypothesis, not a surveyed joint.
            base=r.y_purlin(1)-.215
            seat=out+r.tie_height
            h=min(.568,base-seat-.054)
            # Terminate the front bearer on the inner half of the seat.
            # Do not bury the outer column set or break the painted plate.
            m.beam('hall_beam',(x,base-h/2,g.D-.106),(x,base-h/2,g.Z[2]-.102),.414,h,.019)
            block(m,'hall_seat',(x,(base-h+seat)/2,g.D-.161),.377,base-h-seat,.299)
            bearing=r.y_purlin(2)-.588
            camel(m,x,base,g.Z[1],bearing-base)
        for sign in (-1,1):
            if open_bay and sign>0: continue
            m.beam('short_beam',(x,bottom,sign*(g.D+(.139 if sign>0 else .259))),(x,bottom,sign*(g.Z[1]-.11)),.242,.391,.018)
            if sign<0:m.beam('tail',(x,bottom,sign*(g.D+.253)),(x,bottom,sign*(g.D+.302)),.212,.328,.014)
        for i in (2,3,4):
            z=r.S-r.stations[i]
            y=r.y_purlin(i)-.372
            m.beam('beam',(x,y,-z-.181),(x,y,z+.181),.341,.432,.019)
            if i<4:
                h=r.y_purlin(i+1)-.588-(y+.216)
                for s in (-1,1): camel(m,x,y+.216,s*(r.S-r.stations[i+1]),h)
            else:
                h=r.y_purlin(5)-.626-(y+.216)
                block(m,'ridge_post',(x,y+.216+h*.5,0.),.281,h,.268)
    yr=r.y_purlin(5)
    ridge_joinery(m,g,r,a)
    # Gable supports on both short sides. Never continue a full-height bent through the hip.
    for s in (-1,1):
        end=s*(a-.457)
        # Return the lower gold purlin at the station reached by both corner tails.
        gold=s*(g.A-g.o['aisle'])
        yg=r.y_purlin(2)
        m.tube('gold_return',[(gold,yg,z) for z in (-g.Z[1]-.124,g.Z[1]+.124)],.164,24)
        m.beam('gold_tie',(gold,yg-.263,-g.Z[1]+.374),(gold,yg-.263,g.Z[1]-.374),.19,.20,.013)
        for sign in (-1,1):
            # Clasped return lands on a short post over the lateral tie.
            foot=bottom+.209
            high=r.gold_bed()
            ledge=high-.162
            block(m,'gold_post',(gold,(foot+ledge)/2,sign*g.Z[1]),.295,ledge-foot,.291)
            block(m,'gold_seat',(gold,ledge+.046,sign*g.Z[1]),.490,.092,.436)
            block(m,'gold_pad',(gold,high-.035,sign*g.Z[1]),.192,.070,.191,.004)
            block(m,'wall_bearing',(s*g.A,out*.50,sign*g.Z[1]),.325,out,.326)
            m.beam('return_beam',(s*b,bottom,sign*g.Z[1]),(s*g.A,bottom,sign*g.Z[1]),.292,.418,.018)
            for i in (2,3,4):
                z=sign*(r.S-r.stations[i])
                low=bottom+.195 if i==2 else r.y_purlin(i-1)-.185
                top=r.y_purlin(i)-.548
                block(m,'return_post',(end,(low+top)/2,z),.248,top-low,.235)
        for i in (2,3,4):
            z=r.S-r.stations[i]
            m.beam('return_beam',(end,r.y_purlin(i)-.36,-z-.159),
                   (end,r.y_purlin(i)-.36,z+.159),.274,.411,.014)
        y=r.y_purlin(4)-.158
        block(m,'ridge_post',(end,(y+yr-.623)/2,0.),.248,yr-.623-y,.234)
    return m

def ceiling(g,r):
    m=roof.Mesh()
    # Frame axes stop short of the eave. The ceiling is seated below
    # the lower face of the cross beams, independent of roof ornament.
    a,d=g.A-r.throw,g.D-r.throw
    y=min(r.y_purlin(1)-1.01,g.o['clearance']+.517)
    inner=g.o['pick']==17
    xs=g.X[2:4] if inner else [-a,*g.X[1:-1],a]
    zs=sorted(g.Z[1:3]) if inner else [-d,g.Z[2],g.Z[1],d]
    qingfit.ceiling(m,r,g.o,xs,zs,y)
    return m

def screen(g,r,with_knees=True):
    m=roof.Mesh()
    o=g.o
    h=o['clearance']
    if o['pick']==15:
        qingfit.gate(m,r,o,g.X[2],g.X[3],0.)
        return m
    if o['pick']==16:
        qingfit.window(m,r,o,-o['lastbay']*.5,o['lastbay']*.5,0.,.528)
        return m
    # Behind the two end bays. Seal the side return up to the wall plate.
    for sign in (-1,1):
        x=sign*g.A
        block(m,'side_wall',(x,h*.5,0),.316,h,2*g.D)
        block(m,'kick',(x,.317,0.),.38,.634,2*g.D)
        # Only a low return next to each lattice. No solid wall dividing
        # each end bay from the middle for the full depth of the building.
        block(m,'jambwall',(sign*g.X[-2],h*.5,g.D-o['aisle']*.5),.264,h,o['aisle'])
        for z in g.Z[1:3]:
            block(m,'divider',(sign*(g.A+g.X[-2])*.5,h*.5,z),o['lastbay'],h,.176)
    for j in (0,4):
        qingfit.window(m,r,o,g.X[j],g.X[j+1],g.D,.528)
    for l,u in zip(g.X[1:4],g.X[2:5]):
        if with_knees:
            for side in (-1,1):knee_pair(m,g,r,side,l,u)
        qingfit.gate(m,r,o,l,u,g.door_z)
    return m
