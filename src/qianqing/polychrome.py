"""Applied decoration for Qianqingmen. Stroke widths in metres.
Only ribbons are added for paint. Never bake source photographs into the model.
The supporting board is continuous beneath the fields. See 乾清门研究.md.
"""
if 'roof' not in globals():
    import roof
    from glaze import soft_path,scroll
from math import cos,sin,pi,sqrt,hypot

PIGMENT={
 'blue':(.021,.065,.19),'indigo':(.01,.027,.077),'azurite':(.048,.17,.285),
 'mineral':(.045,.193,.134),'turquoise':(.071,.285,.212),'black':(.009,.018,.018),
 'red':(.317,.036,.019),'rose':(.411,.076,.062),'ivory':(.747,.629,.391),
 'gold':(.841,.493,.124),'pale':(.857,.661,.332),'warm':(.522,.185,.035),
 'shadow':(.13,.037,.012),'pearl':(.621,.652,.54)}
def ink_face(mesh,key,pts):
    i=len(mesh.points)
    mesh.points.extend(pts)
    mesh.groups['ink_'+key].append(tuple(range(i,i+len(pts))))

class Pen:
    """(x,y) is in the surface chart, k is an ordered thin paint layer.
    Strokes are mitred at bends and trimmed to a limited miter length.
    The map can also turn around the ridge purlin."""
    def __init__(self,mesh,chart,flip=False):
        self.m,self.at,self.flip=mesh,chart,flip
    def field(self,key,points,k=0):
        s=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))
        if (s<0)!=self.flip:points=list(reversed(points))
        ink_face(self.m,key,[self.at(x,y,k) for x,y in points])
    def stroke(self,key,pts,w,k=2,steps=1,taper=False):
        if steps>1:pts=soft_path(pts,steps)
        if len(pts)<2:return
        v=[]
        for (x,y),(a,b) in zip(pts,pts[1:]):
            d=hypot(a-x,b-y)
            if d<1.e-9:raise ValueError('重复的彩画控制点')
            v.append(((y-b)/d,(a-x)/d))
        last=None
        faces=self.m.groups['ink_'+key]
        for j,(x,y) in enumerate(pts):
            ax,ay=v[max(j-1,0)]
            bx,by=v[min(j,len(v)-1)]
            q=.5*w/max(.64,1.+ax*bx+ay*by)
            if taper:q*=min(1.,.17+.52*min(j,len(pts)-j-1))
            dx,dy=q*(ax+bx),q*(ay+by)
            i=len(self.m.points)
            self.m.points.extend((self.at(x+dx,y+dy,k),self.at(x-dx,y-dy,k)))
            if last is not None:
                f=(last,last+1,i+1,i)
                faces.append(f[::-1] if self.flip else f)
            last=i
def ru_yi(p,x,y,w,h,sgn=1,key='gold',k=5,detail=True):
    # Interlocking cloud lobes with two small internal spirals. A taper at
    # the end helps the lower lines meet without a stack of blunt caps.
    def path(a):return [(x+s*sgn*w,y+t*h) for s,t in a]
    pen=min(h*.073,w*.056)
    for s in (-1.,1.):
        ring=[(0.,-.35),(.15*s,-.39),(.44*s,-.548),(.86*s,-.35),(.93*s,.018),
              (.766*s,.302),(.555*s,.325),(.427*s,.684),(.245*s,.913),(.0,1.)]
        p.stroke(key,path(ring),pen,k,3)
        if detail:
            p.stroke(key,path([(.055*s,.69),(.247*s,.571),(.251*s,.298),(.057*s,.13),
                       (.036*s,-.154),(.317*s,-.275),(.617*s,-.19),(.636*s,.036),
                       (.479*s,.112),(.374*s,.009),(.449*s,-.097)]),pen*.73,k+1,3,True)
            p.stroke(key,path([(.53*s,-.478),(.453*s,-.696),(.26*s,-.83),(.0,-.84)]),
                     pen*.69,k+1,3,True)
    if detail:
        p.stroke(key,path([(-.26,-.635),(-.14,-.572),(0.,-.491),(.14,-.572),(.26,-.635)]),
                 pen*.62,k+2,3,True)

def post_finish(m,g,r,at,x,y):
    # South photograph: a blue-green wrap down to the lower arris and a
    # small rectangular projection. The photograph cannot resolve its tenon.
    r0=.5*g.o['postd']
    end=r0*.92+.142
    m.beam('post_tip',at(x,y+.022,r0*.79),at(x,y+.022,end),.13,.201,.009)
    if r.fast or not g.o['paint']:return
    h=r.tie_height
    def chart(s,v,k):
        # Match the varying radius of the existing post, with room for the
        # chord of each narrow paint strip. The post top remains flat.
        above=h+.006-v
        a=.91+.003*min(above/.16,1.)+.038*max(above-.16,0.)/((y+h+.006)*.44-.16)
        d=r0*a+.0018+.00039*k
        return at(x+d*sin(s),y+v,d*cos(s))
    p=Pen(m,chart)
    for key,l,u,k in [('mineral',0.,h,0),('blue',h-.077,h,1),('blue',0.,.043,1),
                      ('gold',.043,.055,2),('pale',h-.071,h-.061,2)]:
        for j in range(-14,14):
            a,b=j*.091,(j+1)*.091
            p.field(key,[(a,l),(b,l),(b,u),(a,u)],k)
    if g.o['paint']==2:ru_yi(p,0.,h*.53,.554,.229*h,1,'gold',4,r.fine)
    pen=Pen(m,lambda s,v,k:at(x+s,y+.022+v,end+.0006+.00031*k))
    pen.field('turquoise',[(-.054,-.089),(.054,-.089),(.054,.089),(-.054,.089)])
    pen.stroke('pale',[(-.044,-.076),(.044,-.076),(.044,.076),(-.044,.076),(-.044,-.076)],.007)
    pen.stroke('gold',[(0.,-.048),(0.,.048)],.013,3)

def between_sets(m,g,r,at,x,pitch,y,depth):
    # Repeated dark red infill reads halfway between the sets in the
    # south photograph. Low resolution precludes identification of the centre.
    if r.fast or not g.o['paint']:return
    p=Pen(m,lambda a,b,k:at(x+a,y+.07*depth+b,-.0954+.00028*k))
    w=min(.301,pitch*.312)
    h=depth*.657
    outline=[(-1.,0.),(-.956,.136),(-.835,.241),(-.767,.587),(-.664,.708),
             (-.415,.755),(-.231,.867),(-.055,.935),(0.,.991)]
    centre=outline+[(-a,b) for a,b in outline[-2::-1]]
    for i,(v,key) in enumerate(((1.,'indigo'),(.93,'warm'),(.903,'red'))):
        p.field(key,[(a*w*v,b*h*v) for a,b in centre],i)
    if g.o['paint']==2:
        ru_yi(p,0,h*.432,w*.481,h*.318,1,'gold',3,r.fine)
        for s in (-1,1):
            p.stroke('gold',[(s*w*a,b*h) for a,b in [(.13,.698),(.269,.562),(.483,.536),
                       (.597,.393),(.52,.241),(.408,.217),(.257,.263),(.221,.123),
                       (.586,.096),(.707,.225)]],.007,7,2,True)

def brocade(p,x,y,w,h,s):
    # Outward-turning tendrils, each attached to a single corner.
    def stroke(path,size,k=9):
        p.stroke('gold',[(x+s*a*w,y+b*h) for a,b in path],size,k,3,True)
    for t in (-1.,1.):
        stroke([(-.366,t*.02),(-.352,t*.25),(-.242,t*.35),(-.171,t*.468),
                (-.236,t*.599),(-.316,t*.55),(-.29,t*.422)],.006)
        stroke([(.402,t*.065),(.359,t*.314),(.262,t*.34),(.178,t*.532),
                (.293,t*.66),(.368,t*.518),(.295,t*.431)],.007)
        stroke([(-.135,t*.509),(-.076,t*.70),(.064,t*.68),(.121,t*.535)],.006)

def hexi(m,g,r,at,l,u,base,height,depth,kbay,small=False):
    # Position the changes of field from the front elevation. The two
    # chevrons on a side meet at the mid-height of the timber.
    style=g.o['paint']
    if r.fast or not style:return
    fine=r.fine and style==2
    mid=(l+u)*.5
    b=(u-l)*.5
    h=height*.5
    end=b-min(.216,g.o['postd']*.412)
    if end<=.48:return
    p=Pen(m,lambda x,y,k:at(mid+x,base+h+y,depth+.00055+.00029*k))
    swap=(kbay%2==1)^small
    face,ground,light=('mineral','blue','turquoise') if swap else ('blue','mineral','azurite')
    border=h-.028
    a=end*g.o['heart']
    pitch=min(.12*b,.46*h)
    r.heart.append((at(mid-a,base+h,depth),at(mid+a,base+h,depth)))
    def edge(x,s=1):
        return [(s*(x-i*pitch),v*border) for i,v in
               [(-.13,-1.),(-.13,-.902),(-.46,-.51),(.08,0.),(-.46,.51),(-.13,.902),(-.13,1.)]]
    p.field(ground,[(-end,-border),(end,-border),(end,border),(-end,border)])
    p.field(face,edge(a)+edge(a,-1)[::-1],1)
    for y in (-1,1):
        p.stroke('indigo',[(-end,y*(border-.025)),(end,y*(border-.025))],.052,2)
        p.stroke('gold',[(-end,y*(border-.012)),(end,y*(border-.012))],.012,3)
        p.stroke(light,[(-end,y*(border-.039)),(end,y*(border-.039))],.015,3)
        if fine:p.stroke('pale',[(-end,y*(border-.056)),(end,y*(border-.056))],.004,4)
    for s in (-1,1):
        # Parallel gold edging along the two W boundaries (圭线).
        e=min(end*.77,end-.25)
        for x,d in [(a,1),(e,-1)]:
            for f,key,w,k in [(0.,'indigo',.114,4),(.0,'gold',.080,5),
                                 (0.,'turquoise',.061,6),(.0,'indigo',.03,7)]:
                line=edge(x+pitch*f,s)
                p.stroke(key,[(q,y*.89) for q,y in line],w*min(1.,b*.61),k)
            if fine:
                for v in (-1,1):
                    p.stroke('pale',[(x0+s*v*.025,y*.863) for x0,y in edge(x,s)],.004,8)
            # Lead out the upper and lower ends into the ruled borders.
            for t in (-1,1):
                z=s*(x+pitch*.13)
                p.stroke('gold',[(z,t*border*.86),(z-s*d*.048,t*(border-.04)),
                             (z-s*d*.109,t*(border-.04))],.013,9)
        # Short end field, edge bands and the square bracket against the post.
        q=end-min(.052,b*.062)
        def vertical(x,w,key,z):
            p.stroke(key,[(s*x,-border+.01),(s*x,border-.01)],w,z)
        vertical(q,.082,'indigo',4)
        vertical(q,.051,'azurite',5)
        for f in (-.033,.033):vertical(q+f,.009,'gold',6)
        if end<1.18:continue
        outer=end-.106
        inner=e+pitch*.78
        if outer-inner>.14:
            p.field(face,[(s*inner,-.78*border),(s*outer,-.78*border),
                          (s*outer,.78*border),(s*inner,.78*border)],3)
            for t in (-1,1):
                x=s*(outer-.02)
                path=[(x-s*.089,t*border*.725),(x,t*border*.725),
                      (x,t*border*.40),(x-s*.041,t*border*.40),(x-s*.041,t*border*.56)]
                p.stroke('gold',path,.009,5)
            if style==2:ru_yi(p,s*(inner+outer)/2,0.,(outer-inner)*.262,border*.445,-s,'gold',6,fine)
            if fine and outer-inner>.36:brocade(p,s*(inner+outer)/2,0.,outer-inner,border,s)
        if style==2:
            x=(a+e)*.5
            ru_yi(p,s*x,0.,(e-a)*.242,border*.51,s,'pale',6,fine)
            if fine:
                brocade(p,s*x,0.,(e-a)*.88,border,s)
                for v in (-1,1):
                    p.stroke('gold',[(s*(a+t*(e-a)),v*h*j) for t,j in
                        [(.21,.44),(.33,.53),(.49,.48),(.69,.55),(.81,.39)]],.009,5,3,True)
        # Leave negative space in place of the removed animal figure.
        if style==2 and a>.43:
            for i in (-1,1):
                p.stroke('gold',[(s*a*t,i*h*j) for t,j in [(.189,.137),(.235,.345),(.302,.418),(.396,.33),(.433,.149),(.367,.116),(.334,.19),(.472,.341),(.561,.465),(.674,.363),(.735,.476),(.819,.408)]],.013,5,3,True)
                if fine:
                    p.stroke('turquoise',[(s*a*t,i*h*j) for t,j in [(.14,.25),(.31,.52),
                               (.504,.48),(.63,.51),(.79,.49)]],.011,5,3,True)
            if fine:
                ru_yi(p,s*a*.67,0.,a*.117,border*.294,-s,'gold',5)
                for t in (-1,1):
                    p.stroke('pale',[(s*a*q,t*h*j) for q,j in [(.63,.021),(.528,.084),(.437,.028),
                           (.339,-.013),(.293,.046)]],.006,8,2,True)
                    p.stroke('gold',[(s*a*q,t*h*j) for q,j in [(.078,.432),(.127,.604),(.223,.63),
                       (.302,.561),(.344,.633)]],.005,8,2,True)
    if style==2 and a>.43:ru_yi(p,0,0,min(a*.205,.222),h*.557,1,'pale',7,fine)

def band_cloud(m,r,at,left,right,y,z,height):
    if r.fast or not r.grid.o['paint']:return
    p=Pen(m,lambda x,v,k:at(x,y+v,z+.0006+.00034*k))
    q=height*.5
    for s in (-1,1):p.stroke('gold',[(left,s*q*.78),(right,s*q*.78)],.0065)
    if r.grid.o['paint']!=2:return
    n=max(1,round((right-left)/.403))
    f=(right-left)/n
    for j in range(n):
        x=left+f*(j+.5)
        pts=[(x+t*f,v*q) for t,v in [(-.48,-.31),(-.34,.12),(-.31,.39),(-.19,.38),
            (-.13,.05),(-.034,.03),(.037,.42),(.168,.408),(.231,-.16),(.33,-.32),(.483,.11)]]
        p.stroke('gold',pts,.007,3,3 if r.fine else 1,True)
        if r.fine:
            p.stroke('warm',[(x+t*f,v*q) for t,v in [(-.46,-.43),(-.28,-.14),(-.132,-.28),
                        (.048,-.368),(.22,-.404),(.29,-.324),(.24,-.19)]],.006,5,3,True)
        if r.fine:p.stroke('pale',[(x+f*t,q*v) for t,v in [(-.31,-.066),(-.14,-.38),
                        (.026,-.235),(.125,.031),(.048,.121)]],.005,4,2,True)

def ridge_cloud(m,r,yr,length):
    # Table I, item 6: these two timbers only. Red bare bracket bed below.
    if r.fast or not r.grid.o['paint'] or not r.grid.o['ridgecloud']:return
    blocks=round(length/.435)
    w=length/blocks
    for sign in (-1,1):
        for flat in (0,1):
            def at(x,v,k):
                if flat:return (x*sign,yr-.218+v,sign*(.0955+.0006+.00036*k))
                a=v/.164
                radius=.164*cos(pi/24)/cos((a%(pi/12))-pi/24)+.0005+.00032*k
                return (x*sign,yr+radius*sin(a),sign*radius*cos(a))
            pen=Pen(m,at)
            h=.068 if flat else .164*pi/3
            for j in range(blocks):
                x=-length*.5+j*w
                col=('red','blue','red','mineral')[(j if sign>0 else blocks-1-j)%4]
                # Split at the generator of each purlin facet. Each cloud
                # changes field on a bowed edge, not a square paint panel.
                def pos(t,b):
                    bow=.066*(-b if flat else -cos(b*pi))
                    return (x+w*(t+bow),b*h)
                a,b=([pos(t,i/4.-1.) for i in range(9)] for t in (0.,1.))
                for i in range(8):
                    pen.field(col,[a[i],b[i],b[i+1],a[i+1]])
                if flat:
                    for t in range(6):
                        path=[pos((t+.5)/6.+.025*sin(i*pi/4.),i/4.-1.) for i in range(9)]
                        pen.stroke('shadow',path,.014,2)
                        pen.stroke('pale',[(xx-.005,yy) for xx,yy in path],.004,3)
                    continue
                pen.stroke('pearl',a,.0065,3)
                # Opposing scalloped edges, a curling head and a return wisp.
                # Keep enough short spans for the paint to follow the round.
                def brush(pts,wd,layer=4):
                    path=[pos(u,v) for u,v in pts]
                    if r.fine:
                        pen.stroke('black',[(xx+.003,yy-.004) for xx,yy in path],
                                   wd*1.48,layer-2,4,True)
                    pen.stroke('pearl',path,wd,layer,4 if r.fine else 3,True)
                for s in (-1,1):
                    def mirror(pts):
                        return [(u if s>0 else 1.-u,v*s) for u,v in pts]
                    brush(mirror([(.035,.39),(.121,.47),(.213,.486),(.21,.332),
                          (.305,.275),(.344,.408),(.29,.50),(.363,.63),(.481,.632),
                          (.537,.76),(.662,.814),(.773,.716),(.763,.579),(.675,.573),
                          (.662,.661),(.708,.673)]),.009)
                    brush(mirror([(.12,.066),(.224,.166),(.335,.128),(.436,.185),
                          (.581,.11),(.688,.149),(.723,.274),(.643,.37),(.547,.326),
                          (.574,.23),(.622,.254)]),.0095)
                    if r.fine:
                        brush(mirror([(.37,.38),(.487,.536),(.616,.484),(.75,.446),
                              (.836,.486),(.912,.332),(.871,.209),(.805,.24),
                              (.841,.335)]),.0075,6)
                        brush(mirror([(.083,.662),(.192,.746),(.247,.674),(.207,.585),
                                      (.136,.596),(.165,.661)]),.006,6)

def tip_ink(m,r,p,d,u,v,square):
    # Direction follows the photograph of *this* gate, not ornament from
    # a different building. Each repeat is a two-dimensional painted path.
    def chart(x,y,k):
        return roof.pt(roof.ma(p,d,.01355+.00009*k),u,x,v,y)
    pen=Pen(m,chart)
    if square:
        for a,b in ((1,0),(0,1),(-1,0),(0,-1)):
            path=[(a*x-b*y,b*x+a*y) for x,y in
                   ((-.003,0.),(.023,0.),(.023,.026),(.051,.026))]
            pen.stroke('pale',path,.0066,2+(a+b>0))
    else:
        # The two halves are related by a half turn. Keep the outer frame
        # circular, rather than forcing a complex shape into a tiny font.
        for t in (-1.,1.):
            def line(path):
                pen.stroke('pale',[(t*x,t*y) for x,y in path],.0046,2+int(t>0))
            line([(-.05,.005),(.049,.005),(.049,.015),(-.043,.015)])
            line([(-.034,.027),(.036,.027)])
            line([(-.021,.039),(.022,.039)])
            line([(0.,.015),(0.,.048)])
            line([(-.016,.016),(-.016,.006)])
            line([(.031,.016),(.031,.006)])

def knee_pair(m,g,r,side,l,u):
    # South photo, two contiguous bays. The heel keys into the post, then
    # three unequal scallops rise to a short flat nose at the tie.
    h=g.o['clearance']
    reach=g.o['kneelen']
    height=g.o['kneeh']
    wide=.165
    for x,sg in ((l,1),(u,-1)):
        off=g.o['postd']*.392
        def face(a,b,d):return (x+sg*(off+a*reach),h-b*height,side*(g.D+d))
        toe=[(0.,1.),(.144,1.),(.183,.986),(.211,.944),(.225,.861),
             (.221,.794),(.277,.787),(.33,.752),(.365,.699),(.392,.608),
             (.446,.648),(.523,.66),(.585,.626),(.637,.561),(.67,.47),(.69,.391),
             (.728,.415),(.773,.393),(.816,.349),(.851,.274),(.891,.228),
             (.961,.228),(1.,.012)]
        outline=[(0.,0.)]+toe
        if sg*side<0:outline.reverse()
        def ring(f,d):
            return [face(a*f+.26*(1.-f),b*f+.13*(1.-f),d) for a,b in outline]
        m.skin('knee',[ring(.973,-wide/2),ring(1.,.011-wide/2),ring(1.,wide/2-.011),ring(.973,wide/2)])
        r.knees.append((face(.0,1.,.08),face(1.,.012,.08)))
        if r.fast:continue
        # Short stepped return beneath the scroll, kept distinct from the post.
        m.beam('heel',face(.009,.857,0.),face(.202,.857,0.),.191,.042,.008)
        if not g.o['kneecarve']:continue
        for s in (-1,1):
            def plane(a,b,d):return face(a,b,(wide/2+d)*s)
            def relief(key,coords,radius,z=.005,sizes=None):
                m.tube(key,[plane(a,b,z) for a,b in coords],radius,8 if r.fine else 5,scales=sizes)
            edge=[(.226+(a-.226)*.958,.089+(b-.089)*.946) for a,b in toe[:-1]]
            edge.extend([(.973,.052),(.035,.052),(.035,.935)])
            relief('knee_rim',edge,.012)
            # Three graduated volutes on a shallow recessed ground. The red
            # gaps are deliberate undercuts, not guessed openwork.
            for j,(cx,cy,a,b) in enumerate(((.193,.365,.151,.303),
                                             (.512,.334,.147,.258),(.749,.218,.085,.142))):
                direction=(-1 if j%2 else 1)
                curve=[]
                for t in roof.seq(37 if r.fine else 19):
                    ph=.46+direction*(1.66*pi+2.38*pi*t)
                    scale=1.-.807*t
                    curve.append((cx+a*scale*cos(ph),cy+b*scale*sin(ph),t))
                path=[(x,y) for x,y,t in curve]
                widths=[(1.-.53*t)*min(1.,.3+6*t) for x,y,t in curve]
                rad=.035*(1-j*.15)
                relief('knee_leaf',path,rad,.002,widths)
                if r.fine:
                    # The gilt ridge follows the narrowing scroll.
                    m.tube('knee_rim',[plane(x,y,.002+rad*.85*w) for (x,y),w in zip(path,widths)],
                           .007,6,scales=widths)
                if r.fine:
                    # Secondary leaf veins follow the changing radius.
                    for start,count in ((2,9),(11,7),(22,6)):
                        blade=[];scale=[]
                        for i in range(count+1):
                            t=i/count
                            idx=start+i
                            x0,b0=path[idx]
                            x1,b1=path[idx+1]
                            dx=(x1-x0)*reach;dy=(b1-b0)*height
                            size=.011+rad*(.64+.69*sin(t*pi))
                            step=-direction*size/hypot(dx,dy)
                            blade.append((x0+step*dy/reach,b0-step*dx/height))
                            scale.append(.13+.87*sin(pi*t))
                        relief('knee_vein',blade,rad*.44,.001,scale)
                if j==0:
                    relief('knee_leaf',soft_path([(.31,.344),(.342,.566),(.264,.673),
                           (.194,.696),(.129,.776),(.079,.719)],3),.021)
                    relief('knee_rim',[(.044,.881),(.169,.881),(.138,.965),(.061,.965)],.007,.006)
            if r.fine:
                for path in [[(.333,.38),(.374,.192),(.453,.133),(.519,.172)],
                             [(.576,.237),(.666,.102),(.712,.118),(.748,.159)],
                             [(.801,.208),(.853,.123),(.908,.121),(.927,.139)]]:
                    relief('knee_leaf',soft_path(path,3),.016,.004)
