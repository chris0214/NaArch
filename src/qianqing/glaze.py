"""Qianqingmen | glazed ridge and eaves.
The mouth and recurved tail follow fig.528, NDL 1058875. Internal seams and
moulds are interpretive. Study 04 leaves the glaze free of animal motifs.
All geometry is in metres, before Grid.scale. No network or texture dependency.
"""
if 'roof' not in globals():
    import roof
from math import pi, sin, cos, sqrt, atan2

def soft_path(points,steps):
    """Interpolating Catmull-Rom spline with clamped end tangents."""
    if steps<=1:return list(points)
    result=[]
    ext=[points[0],*points,points[-1]]
    for p,a,b,n in zip(ext,ext[1:],ext[2:],ext[3:]):
        for j in range(steps):
            t=j/steps
            result.append(tuple(x+.5*t*(y-u+t*(2*u-5*x+4*y-v+t*(3*(x-y)+v-u)))
                               for u,x,y,v in zip(p,a,b,n)))
    return result+[points[-1]]

def scroll(cx,cy,radius,angle,turns,n,aspect=1.):
    return [(cx+radius*(1-.89*t)*cos(angle+turns*2*pi*t),
             cy+aspect*radius*(1-.89*t)*sin(angle+turns*2*pi*t)) for t in roof.seq(n)]

def loaf(mesh,key,origin,u,v,n,a,b,h,res=10):
    # Rounded sunk foot and closed top face. No collapsed triangles at poles.
    ring=roof.circle(res)
    mesh.skin(key,[[roof.pt(roof.ma(origin,n,h*z),u,a*x*k,v,b*y*k) for x,y in ring]
             for z,k in ((-.55,.62),(-.15,1.),(.39,.92),(.8,.635),(.98,.27))])

class RidgeEnd:
    def __init__(self,r,sign):
        self.r,self.m,self.sign=r,r.m,sign
        p=r.grid.o
        self.center=r.A-p['inset']
        self.height=p['ridge']
        self.h=p['chi']/1.3
        self.w=p['chinwidth']
        self.fine=r.fine
        self.surfaces=[]
        self.carve=p['chisculpt'] and not r.fast

    def at(self,x,y,z):
        # The two peaks are separated by about 68 / 98 image pixels on
        # the two ends. Ease the tail inward without moving the sword,
        # ridge datum or mouth bearing. All ornament follows the same map.
        t=min(1.,max(0.,(y-.127)/.702))
        x-=.202*t*t*(3-2*t)*min(1.,max(0.,(-x-.118)/.3))
        return (self.sign*(self.center+x*self.w),self.height+(y*self.h if y>0 else y),z)
    def core(self,key,levels):
        # (height, inward and outward extents, half-depth, edge fillet).
        # Shallow recessed joints at the course lines visible on the rear
        # of the body in fig.528. No claim about a count of internal blocks.
        if key=='chi' and not self.r.fast:
            rings=[]
            for y,l,u,b,c in levels:
                if y in (-.225,.293):
                    for dy,d in ((-.009,.0),(-.003,.007),(.003,.007),(.009,.0)):
                        rings.append((y+dy,l+d,u-d,b-d,c))
                else:rings.append((y,l,u,b,c))
            levels=rings
        self.surfaces.append(levels)
        rings=[]
        for y,low,high,b,fillet in levels:
            a=(high-low)/2
            c=(low+high)/2
            fillet=min(fillet,.92*a,.92*b)
            ring=[]
            for k,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for t in roof.seq(4 if self.fine else 2):
                    angle=(k+t)*pi/2
                    x=i*(a-fillet)+fillet*cos(angle)
                    z=j*(b-fillet)+fillet*sin(angle)
                    ring.append(self.at(c+x,y,-z*self.sign))
            rings.append(ring)
        self.m.skin(key,rings)

    def depth(self,x,y):
        # Project the relief root onto the casting, including the corner radii.
        result=0.
        for levels in self.surfaces:
            if y<levels[0][0] or y>levels[-1][0]:continue
            for a,b in zip(levels,levels[1:]):
                if b[0]<y:continue
                t=(y-a[0])/(b[0]-a[0])
                l,u,h,c=(i+t*(j-i) for i,j in zip(a[1:],b[1:]))
                if l<=x<=u:
                    q=max(0.,c-min(x-l,u-x))
                    result=max(result,h-c+sqrt(max(0.,c*c-q*q)))
                break
        return result
    def line(self,key,pts,z,r,widths=None,steps=3):
        smooth=steps if self.fine else min(2,steps)
        if widths is None:widths=[1.]*len(pts)
        path=soft_path([(x,y,z if isinstance(z,(int,float)) else z[i],w)
                        for i,((x,y),w) in enumerate(zip(pts,widths))],smooth)
        if key=='chi_flute':
            self.m.tube(key,[self.at(x,y,self.sz*d) for x,y,d,w in path],r,
                        16 if self.fine else 9,scales=[max(.08,w) for x,y,d,w in path])
            return
        # A rounded relief with a buried root avoids free-hanging wire-like details.
        rings=[]
        for i,(x,y,depth,w) in enumerate(path):
            u,v=path[max(0,i-1)],path[min(i+1,len(path)-1)]
            angle=atan2(v[1]-u[1],v[0]-u[0])
            width=r*max(.08,w)
            surface=self.depth(x,y)
            bottom=min(depth-width, surface-.011) if surface else depth-width
            crest=depth+width*.92
            ring=[(-.77,bottom),(.77,bottom)]
            for t in roof.seq(8 if self.fine else 5):
                ring.append((cos(pi*t),max(depth-.001,bottom+.001)+(crest-depth)*sin(pi*t)))
            if self.sign*self.sz<0:ring.reverse()
            rings.append([self.at(x-width*s*sin(angle),y+width*s*cos(angle),self.sz*a) for s,a in ring])
        self.m.skin(key,rings)
    def pad(self,key,x,y,z,a,b,h,angle=0.):
        u=(self.sign*cos(angle),sin(angle),0.)
        n=(0.,0.,self.sz)
        loaf(self.m,key,self.at(x,y,z*self.sz),u,roof.cross(n,u),n,a*self.w,b*self.h,h,18 if self.fine else 10)

    def make(self):
        # The mouth clasps the upper courses. The low lip and the plinth
        # extend past the end of the ridge. The crown is a separate casting.
        self.core('chi_base',[(-.777,-.746,.429,.442,.048),(-.703,-.753,.434,.446,.05),
            (-.68,-.764,.444,.458,.06),(-.641,-.764,.444,.458,.06),
            (-.611,-.72,.42,.423,.056),(-.566,-.709,.405,.416,.06)])
        self.core('chi',[(-.613,-.61,.385,.392,.086),(-.568,-.593,.375,.388,.088),
            (-.39,-.542,.365,.373,.088),(-.225,-.542,.358,.354,.095),
            (-.087,-.574,.349,.337,.101),(.074,-.619,.346,.326,.101),
            (.158,-.633,.341,.321,.106),(.293,-.613,.337,.305,.083),
            (.5,-.637,.326,.302,.088),(.609,-.665,.313,.295,.095),
            (.712,-.711,.297,.285,.085),(.781,-.69,.238,.278,.067),
            (.817,-.608,.177,.263,.052),(.828,-.5,.136,.246,.046)])
        self.core('chi_tail',[(.115,-.618,-.388,.266,.074),(.258,-.652,-.376,.277,.063),
            (.425,-.716,-.348,.289,.065),(.624,-.806,-.32,.29,.063),
            (.803,-.89,-.329,.292,.052),(.922,-.942,-.36,.29,.044),
            (1.005,-.948,-.366,.282,.036),(1.093,-.929,-.367,.253,.052),
            (1.164,-.89,-.393,.22,.052),(1.223,-.829,-.435,.177,.05),
            (1.267,-.747,-.514,.119,.037),(1.282,-.688,-.573,.069,.026)])
        self.core('chi_snout',[(-.06,-.972,-.485,.235,.108),(-.01,-1.037,-.496,.281,.104),
            (.038,-1.064,-.508,.303,.113),(.088,-1.044,-.53,.305,.122),
            (.123,-1.003,-.545,.27,.10),(.14,-.973,-.566,.226,.08),
            (.161,-.811,-.59,.2,.068),(.172,-.722,-.62,.173,.041)])
        self.core('chi_lip',[(-.601,-.84,-.456,.299,.074),(-.559,-.907,-.44,.34,.082),
            (-.493,-.882,-.425,.358,.1),(-.461,-.803,-.424,.36,.126),
            (-.431,-.732,-.461,.333,.12),(-.418,-.693,-.503,.319,.084)])
        self.core('chi_hilt',[(.776,-.122,.21,.178,.048),(.824,-.144,.222,.185,.047),
            (.852,-.132,.217,.176,.05),(.884,-.102,.184,.154,.045),
            (.915,-.112,.193,.161,.036),(.937,-.109,.19,.14,.033),
            (1.129,-.122,.211,.151,.055),(1.208,-.151,.239,.149,.049),
            (1.239,-.132,.215,.124,.056),(1.277,-.062,.145,.095,.056),
            (1.300,.015,.076,.063,.025)])
        for self.sz in (-1,1):
            # The roll passes above the shoulder with a visible hollow beside the hilt.
            coil=[(-.62,.206),(-.673,.434),(-.777,.65),(-.881,.913),
                  (-.863,1.084),(-.779,1.196),(-.647,1.234),(-.525,1.207),
                  (-.43,1.115),(-.407,1.006),(-.454,.9),(-.563,.859),
                  (-.647,.903),(-.65,.985),(-.597,1.027),(-.545,1.004)]
            self.line('chi_roll',coil,[.29,.302,.302,.292,.269,.208,.162,.209,.252,.283,
                      .286,.294,.302,.318,.331,.324],.041,
                       [.62,.98,1.,1.,1.,1.,1.,1.,1.,1.,1.,1.,.98,.85,.68,.31],4)
            if not self.carve:continue
            self.sword()
        if not self.r.fast and self.r.grid.o['tiechain']:
            self.ties()
    def sword(self):
        for k in range(-2,3):
            x=.043+k*.076
            y=1.247-.043*(abs(k)/2)**1.4
            self.line('chi_flute',[(.043+k*.054,.923),(.043+k*.052,.999),
                         (.043+k*.065,1.128),(x,y-.019),(x,y)],
                         [.143,.15,.146,.134,.103],.033,[.4,.72,1.,.98,.68])
            self.pad('chi_flute',x,y,.126,.041,.04,.047)
            if self.fine:self.line('chi_bead',scroll(x,y,.03,1.1,1.05,14),.17,.007,steps=1)
        for k in (-1,1):
            self.line('chi_bead',[(.043,.868),(.043+k*.047,.89),(.043+k*.093,.897),
                      (.043+k*.106,.872),(.043+k*.071,.862)],.168,.012)

    def ties(self):
        # Optional hook and chain, fig.528. The earthed mast in modern
        # photographs has no part in the historic silhouette.
        for s in (-1.,1.):
            self.m.sweep('strap',[self.at(.044,y,s*z) for y,z in
                ((.856,.136),(.836,.248),(.791,.307),(.591,.349),(.523,.378))],
                roof.box(.041,.01,.004),scales=[.9,.9,1.,1.,1.41])
            p=self.at(.044,.518,s*.383)
            z=1.07
            # Bury the lower eye's shank in a cover row, with the chain
            # end on the eye instead of hovering above the slope.
            f=self.r.faces[0]
            pitch=(f.W-.09)/max(4,round((f.W-.11)/self.r.t))
            xx=self.sign*pitch*round((self.center-.419*self.w)/pitch)
            yy=self.r.height(self.r.S-z)
            q=(xx,yy+.182,s*z)
            self.m.turn('strap',(xx,yy,s*z),roof.Y,[(.04,.019),(.129,.023),(.146,.029),(.161,.022)],12)
            loop=[roof.pt(q,roof.Y,.031*x,roof.X,.022*y) for x,y in roof.circle(16)]
            self.m.tube('strap',loop+[loop[0]],.008,6)
            start=roof.unit(roof.sub(q,p))
            a=roof.unit(roof.cross(start,roof.Y))
            b=roof.cross(start,a)
            n=max(16,round(sqrt(roof.dot(roof.sub(q,p),roof.sub(q,p)))/.056))
            for i in range(n+1):
                v=a if i%2 else b
                loc=roof.lerp(p,q,i/n)
                loop=[roof.pt(loc,start,.036*x,v,.015*y) for x,y in roof.circle(14)]
                self.m.tube('chain',loop+[loop[0]],.0058,6)

def ridge_castings(r):
    for s in (-1,1):
        RidgeEnd(r,s).make()

# The two profiles are formed in a tangent frame at each tile. The stamp
# is built once per roof, then transformed in metres into all four eaves.
def eave_stamp(r,disc):
    stamp=roof.Mesh()
    fine=r.fine
    n=32 if fine else 18
    if disc:
        # A rolled lip, recessed well and narrow second bead. Unit = pitch.
        stamp.turn('disc',(0.,0.,0.),roof.Z,[(-.335,.276),(-.16,.344),
                  (-.074,.361),(-.025,.367),(.021,.363),(.041,.345),(.043,.304),
                  (.032,.291),(.009,.283),(.008,.269),(.017,.258),(.013,.245),
                  (.0,.24)] if fine else [(-.335,.276),(-.064,.359),(.024,.363),
                  (.04,.345),(.04,.29),(0.,.264)],n)
    else:
        # The lip follows the concave top and the scallops below, with a
        # slight cusp at the lowest point for shedding water.
        side=[(0.,-.408),(.074,-.374),(.153,-.368),(.192,-.349),(.207,-.331),
              (.291,-.297),(.312,-.269),(.323,-.239),(.38,-.2),(.405,-.163),
              (.412,-.107),(.448,-.061),(.46,.008),(.481,.211),(.453,.22),
              (.374,.16),(.295,.117),(.214,.089),(.116,.069),(0.,.062)]
        if not fine:side=[side[i] for i in (0,2,4,5,7,9,10,12,13,14,16,18,19)]
        outline=side+[(-x,y) for x,y in side[-2:0:-1]]
        layers=[(-.218,.931),(-.066,.989),(-.019,1.),(.027,.983),(.039,.954),
                   (.04,.841),(.032,.805),(.004,.759)]
        if not fine:layers=[layers[i] for i in (0,2,4,5,7)]
        # Return the upper lip behind the exposed edge and into the pan.
        # Without this rebate the centre of each drop has a slit above it.
        def rim(x,y,z,f):
            up=.078*min(1.,max(0.,(.032-z)/.071))*min(1.,max(0.,(y+.08)/.13))
            return (x*f,(y+.129)*f-.129+up,z)
        stamp.skin('drip',[[rim(x,y,z,f) for x,y in outline] for z,f in layers])
    return stamp

def stamp_end(face,disc,p,d,u,v,w):
    r=face.r
    if disc not in r.moulds:r.moulds[disc]=eave_stamp(r,disc)
    mould=r.moulds[disc]
    m=face.m
    k=len(m.points)
    # All die coordinates are expressed as fractions of local pitch.
    for x,y,z in mould.points:
        m.points.append(roof.ma(roof.pt(p,u,x*w,v,y*w),d,z*w))
    for key,polys in mould.groups.items():
        m.groups[key].extend(tuple(idx+k for idx in f) for f in polys)
    r.end_counts[int(disc)]+=1

def closed_trim(mesh,key,rings):
    # The first and last circles border the same annular back face.
    # Return to existing indices without capping over the central panel.
    base=len(mesh.points)
    n=len(rings[0])
    mesh.skin(key,rings,caps=False)
    end=base+n*(len(rings)-1)
    for i in range(n):
        j=(i+1)%n
        mesh.groups[key].append((end+i,end+j,base+j,base+i))

def painted_tip(r,m,path,square,up):
    # A short shouldered end, a sunken turquoise field and a thin return.
    d=roof.unit(roof.sub(path[0],path[1]))
    u,v=roof.frame(d,up)
    p=path[0]
    def ring(depth,size):
        shape=roof.box(.066*size,.067*size,.005) if square else [(x*.079*size,y*.079*size) for x,y in roof.circle(16 if r.fine else 10)]
        return [roof.pt(roof.ma(p,d,depth),u,x,v,y) for x,y in shape]
    m.skin('jade' if r.grid.o['headpaint'] else 'bare_tip',[ring(-.023,1.015),ring(.004,1.014),ring(.012,.945)])
    if not r.grid.o['headpaint'] or r.fast:return
    def inset(key,start,end,a,b):
        closed_trim(m,key,[ring(start,a),ring(end,a*.976),ring(end,b),ring(start,b*.98)])
    inset('head_border',.011,.015,.932,.828)
    inset('head_keyline',.0115,.0158,.847,.776)
    m.skin('head_field' if square else 'head_round',[ring(.011,.78),ring(.013,.772)])
    if r.fine:
        if 'tip_ink' in globals():tip_ink(m,r,p,d,u,v,square)
        else:
            import polychrome
            polychrome.tip_ink(m,r,p,d,u,v,square)

def angle_nose(r,old,young,v):
    # Ogee beneath the older beam. The head remains bare, without a toy figurine.
    m=r.m
    transverse=roof.cross(roof.Y,v)
    for j,p in enumerate((old,young)):
        half=.148 if j else .164
        m.sweep('angle_tip' if r.grid.o['headpaint'] else 'bare_tip',[roof.ma(p,v,t) for t in (-.036,.012,.028)],
                roof.box(.151,half,.009),plumb=True,scales=[1.,1.,.93])
        if not r.fast and r.grid.o['headpaint']:
            corners=[]
            for a,b,d in ((.13,half-.022,.027),(.124,half-.028,.033),
                          (.115,half-.038,.033),(.115,half-.038,.026)):
                corners.append([roof.pt(roof.ma(p,v,d),transverse,x,roof.Y,y)
                                for x,y in roof.box(a,b,.008)])
            closed_trim(m,'head_keyline',corners)
    steps=[(-.565,-.068),(-.566,-.161),(-.433,-.165),(-.337,-.174),
           (-.223,-.22),(-.129,-.235),(-.062,-.212),(-.038,-.17),(-.04,-.094)]
    m.skin('fist',[[roof.pt(roof.ma(old,transverse,w),v,x,roof.Y,y)
                   for x,y in steps[::-1]] for w in (-.132,.132)])
    if r.fine and r.grid.o['headpaint']:
        for sign in (-1,1):
            pts=[roof.pt(roof.ma(old,transverse,sign*.132),v,x,roof.Y,y+.015) for x,y in steps[1:-1]]
            m.tube('head_border',pts,.008,7)
