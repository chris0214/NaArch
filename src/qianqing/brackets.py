"""Eave assemblies. Ito 532 and 533, interpreted in the local eave frame.
Each corner belongs to ONE side and includes both orthogonal returns.
"""
if 'roof' not in globals():
    import roof
    from survey import PACES
    from polychrome import Pen,hexi,band_cloud,ru_yi,between_sets,post_finish
from math import sqrt,cos,sin,pi

def bucket(m,key,p,w,h,ear=False):
    # A splayed sole, recessed waist, lips and four horns around the crossing.
    sh=.726 if ear else .93
    m.skin(key,[[roof.add(p,(x,y*h,-z)) for x,z in roof.box(w*a,w*a,min(.005,w*.039))]
                  for y,a in [(0.,.314),(.092,.342),(.385,.482),(.435,.494),
                              (.496,.47),(.544,.47),(.596,.5),(sh,.5),(sh+.07,.482)]])
    if ear:
        for i in (-1,1):
            for j in (-1,1):
                c=roof.add(p,(i*.351*w,h*.765,j*.351*w))
                m.beam('dou_ear',roof.ma(c,roof.Y,0.),roof.ma(c,roof.Y,.235*h),
                       .261*w,.261*w,.003,up=roof.Z)

def rolled(m,key,p,t,n,w,h,d,fine):
    # A rolling underside. Work across the grain rather than extruding a
    # flat silhouette, so the side bevel also returns around the ends.
    pts=[]
    for i in range(11 if fine else 6):
        a=pi*i/(20 if fine else 10)
        pts.append((.203+.264*sin(a),.71*(1.-cos(a))))
    pts+= [(.474,.744),(.499,.744),(.50,.953),(.489,1.)]
    curve=[(-x,y) for x,y in pts[::-1]]+pts
    def ring(z,f):
        return [roof.pt(roof.ma(p,n,z*d),t,x*w*f,roof.Y,(.55+(y-.55)*f)*h) for x,y in curve]
    m.skin(key,[ring(-.5,.96),ring(-.426,1.),ring(.426,1.),ring(.5,.96)])

def bracket(m,g,r,p,n,t,pitch,height,kind):
    # Distances along one perpendicular and one tangent. Positive n always
    # looks out from the building. No second jump on either side.
    col=kind=='pillar'
    corner=kind=='corner'
    size=.294 if corner else .272 if col else .224
    throw=r.throw
    low=height
    fine=r.fine
    tint=g.o['paint'] and not r.fast
    def point(z,y,u=0.):
        return roof.ma(roof.pt(p,n,z*throw,roof.Y,y*low),t,u)
    def bar(key,y,z1,z2,w,h):
        m.beam(key,point(z1,y),point(z2,y),w,h*low,.006)
    def tier(key,y,z,w,h,d,leg,j,spread):
        rolled(m,key,point(z,y),t,n,w,h*low,d,fine)
        if tint:
            face=roof.ma(point(z,y),n,(.5*d+.0005)*(-1 if z<0 else 1))
            sg=-1 if z<0 else 1
            pen=Pen(m,lambda x,b,k:roof.pt(roof.ma(face,n,k*.00022*sg),t,x*sg,roof.Y,b))
            pen.stroke('gold',[(-.466*w,.883*h*low),(.466*w,.883*h*low)],.004,1)
            for side in (-1,1):
                path=[(side*w*a,b*h*low) for a,b in [(.089,.139),(.192,.139),(.30,.193),(.39,.425),
                      (.414,.615),(.376,.729),(.329,.713),(.313,.55),(.337,.492)]]
                pen.stroke('pale',path,.0045,3,2 if fine else 1,True)
                if fine:
                    pen.stroke('indigo',[(side*w*a,b*h*low) for a,b in [(.107,.27),(.234,.283),(.28,.386),
                               (.26,.629),(.19,.61),(.175,.46),(.226,.434)]],.006,4,2)
        for a in (-1,1):
            q=point(z,y+h-.014,a*w*spread)
            bucket(m,leg,q,.122 if w>.61 else .109,j*low)
    def arm(z,key,span,inner=False):
        # One bracket on the outer or inner line bears on the projecting arm.
        bucket(m,'wing_dou',point(z,.367),.164,.172*low)
        tier(key,.512,z,span,.208,.116,'wing_sheng',.144,.378)
        # A single short block between the two end blocks on the post set.
        if col:bucket(m,'wing_sheng',point(z,.708),.115,.137*low)
        if inner:
            bar('in_tail',.748,-1.39,-.32,.122,.151)
            if fine:
                for s in (-1,1):
                    face=point(-1.42,.744,s*.034)
                    m.oval('tail_scroll',face,t,roof.Y,n,.048,.081*low,.063,10,5)
    def nose(diag=1.,key='ang'):
        # The bent lower face terminates in a short upturned end cut.
        contour=[(-1.28,.471),(-.46,.378),(.16,.292),(.94,.209),(1.36,.119),
                (1.508,.084),(1.554,.145),(1.43,.189),(1.21,.329),(.97,.397),
                (.36,.446),(-.08,.51),(-.71,.61),(-1.28,.659)]
        # n x Y = -t. Extrude from +t to -t.
        m.skin(key,[[point(z*diag,y,x) for z,y in contour] for x in (.059,-.059)])
        if fine and tint:
            for s in (-1,1):
                m.tube('ang_edge',[point(z*diag,y,s*.059) for z,y in [(1.,.261),(1.35,.169),
                         (1.49,.117)]],.005,6)
    # One real seat at the centre of the group. A corner is not the sum of
    # three co-located ordinary sets.
    bucket(m,'seat_'+kind,p,size,height*.258,not r.fast)
    if r.fast:return
    span=min(.827,pitch*.865)
    tier('gong',.19,0.,span*.765,.202,.135,'sheng',.154,.365)
    tier('upper_arm',.503,0.,span,.195,.127,'upper_sheng',.148,.398)
    # Through timber at column heads displaces the middle transverse piece.
    if not corner:
        nose()
        arm(1.,'out_arm',min(span*.86,.66))
        arm(-1.,'in_arm',min(span*.86,.655),True)
        if col:
            bar('through_cap',.627,-1.63,1.46,.158,.258)
            bar('pillar_end',.627,1.449,1.52,.152,.249)
        else:
            bar('arm_end',.623,-1.337,1.462,.105,.17)
        bar('tip',.627,1.459 if not col else 1.512,1.488 if not col else 1.546,
            .115 if not col else .152,.181 if not col else .254)
        if tint:
            z=1.49 if not col else 1.548
            pen=Pen(m,lambda x,y,k:roof.pt(point(z+.0008*k,.627),t,x,roof.Y,y))
            w=.064 if col else .045
            v=(.105 if col else .073)*height
            pen.stroke('pale',[(-w,-v),(w,-v),(w,v),(-w,v),(-w,-v)],.0045,3)
            if fine:ru_yi(pen,0.,.002,w*.78,v*.705,1,'gold',4,False)
    else:
        # Return the two arms at right angles and connect the outer corners
        # using a diagonally extended nose below the angle beam.
        n0,t0=n,t
        n,t=roof.mul(t0,-1),n0
        tier('return_arm',.204,0.,span*.75,.189,.127,'sheng',.15,.369)
        tier('return_upper',.505,0.,span,.191,.132,'upper_sheng',.145,.396)
        for n,t in [(n0,t0),(roof.mul(t0,-1),n0)]:
            nose(1.,'return_ang')
            arm(1.,'corner_wing',min(span*.685,.558))
            bar('return_cap',.626,-.83,1.377,.131,.178)
        n=roof.unit(roof.sub(n0,t0))
        t=roof.cross(roof.Y,n)
        nose(sqrt(2.),'diagonal_ang')
        bucket(m,'corner_dou',point(sqrt(2.),.364),.187,.217*low,True)
        bar('diagonal',.627,-1.38,2.023,.14,.209)
        bar('tip',.626,2.01,2.052,.153,.215)

def cornice(m,g,r,n,along,spans,sample=False):
    bottom=g.o['clearance']
    half=spans[-1]
    off=g.D if n[2] else g.A
    def a(x,y,d=0.):return roof.pt(roof.mul(n,off+d),along,x,roof.Y,y)
    def bar(key,l,u,y,w,h,d=0.,bev=.009):
        m.beam(key,a(l,y,d),a(u,y,d),w,h,bev)
    y0=bottom+r.tie_height+.14
    yp=r.y_purlin(1)
    depth=yp-.164-y0
    if depth<.334:raise ValueError('斗栱净高不足，请降低枋高或提高檐口。')
    throw=r.throw
    first,last=-half,half
    if sample:
        step=(spans[3]-spans[2])/PACES[2]
        first,last=spans[2]-.518*step,spans[2]+1.518*step
    for k,(l,u) in enumerate(zip(spans,spans[1:])):
        if sample and k!=2:continue
        if not sample:
            bar('tie',l,u,bottom+.5*r.tie_height,.316,r.tie_height)
            hexi(m,g,r,a,l,u,bottom,r.tie_height,.158,k)
            if abs(n[2])>.5 and k in (0,4) and not hasattr(g,'east_steps'):
                bar('small_tie',l,u,bottom-.264,.279,.528)
                hexi(m,g,r,a,l,u,bottom-.528,.528,.1395,k,True)
        # Plate 532. PACES counts intervals, including one from each end
        # to the first or last free set. The last endpoint is shared.
        if hasattr(g,'east_steps'):
            bays=(g.front_steps if n[2] else g.east_steps)[k]
        else:
            bays=PACES[k] if len(spans)==6 else round((u-l)/.96)
        pitch=(u-l)/bays
        for j in range(2 if sample else bays):
            x=l+pitch*j
            kind='corner' if j==0 and k==0 else 'pillar' if j==0 else 'field'
            p=a(x,y0)
            r.sets.append((p,kind,depth,pitch))
            bracket(m,g,r,p,n,along,pitch,depth,kind)
            if not sample or j==0:
                # Keep the infill BETWEEN the sets. A continuous board across
                # the whole bay would cut through the crossing timbers and
                # screen the main seats in the inside view of plate 533.
                gap=min(.145,pitch*.18)
                bar('backing',x+gap,x+pitch-gap,y0+.42*depth,.042,.84*depth,-.117,.003)
                between_sets(m,g,r,a,x+.5*pitch,pitch,y0,depth)
    if not sample and n[2]>.5:
        for x in spans[1:-1]:post_finish(m,g,r,a,x,bottom)
        # When the other eaves are hidden, include the shared SE corner here.
        if g.o['pick']==12:
            pitch=g.o['aisle']/round(g.o['aisle']/.96)
            p=a(half,y0)
            r.sets.append((p,'corner',depth,pitch))
            bracket(m,g,r,p,along,roof.mul(n,-1.),pitch,depth,'corner')
    if sample:
        bar('tie',first,last,bottom+r.tie_height-.085,.316,.17)
    pad=0 if sample else .118
    bar('plate',first-pad,last+pad,y0-.07,.347,.14)
    band_cloud(m,r,a,first,last,y0-.07,.1735,.14)
    pad=0 if sample else throw
    for key,z,width in [('out_plate',throw,.158),('in_plate',-throw,.158),('cushion',0.,.214)]:
        top=yp-(.171 if z else .163)
        h=top-(y0+.832*depth)
        bar(key,first-(pad if z>=0 else -pad),last+(pad if z>=0 else -pad),
            top-.5*h,width,h,z,.005)
        if key=='out_plate':band_cloud(m,r,a,first-pad,last+pad,top-.5*h,z+.5*width,h)
    m.tube('cantilever',[a(x,yp-.054,throw) for x in (first-pad,last+pad)],.121,24)
    m.tube('purlin',[a(x,yp) for x in (first,last)],.167,24)
