"""Qing official-style fittings. Local X across the bay, +Z out, Y up.
Rules used from Gongcheng Zuofa ch. 41, and ch. 7 via Cai et al., figs 5-6.
All spans are in metres between axes. No gate plan, landmarks or absolute heights.
"""
from math import pi,sin,cos,radians,ceil,hypot
if 'roof' not in globals():
    import roof
X,Y,Z=roof.X,roof.Y,roof.Z
PARTS=[
 ('门扇与五金',[
   ('passage','净门宽占柱距',.405,.34,.56),
   ('openness','双扇向里开启（度）',0.,0.,90.),
   ('studgrid','每扇门钉（横列 × 竖排）',0,('九列 × 九排','七列 × 九排','七列 × 七排','五列 × 五排','不设门钉')),
   ('finish','五金做法',0,('鎏金铜件','乌铁件','仅木作与门轴')),
   ('bolted','合门时落闩',True),
   ('boardcount','每扇拼板数',4,3,5),
   ('threshold','安装可卸门槛',True)
 ]),
 ('槛窗与井口天花',[
   ('lights','槛窗分扇',0,('中宽侧窄三扇','双扇等分','四扇等分')),
   ('sillratio','风槛顶高占枋下净高',.252,.22,.38),
   ('gridsize','窗格疏密倍数',1.,.78,1.42),
   ('lining','窗心衬面',0,('浅绢纸','深色窗心','通透不糊纸')),
   ('module','井口目标间距（米）',.564,.47,.73),
   ('soffit','天花板心',2,('素木','青绿与金线','团花与退晕')),
   ('flower','团花瓣数',8,6,12,'{ soffit != 2 }')
 ])]
HELP={
 'passage':'每间先扣柱、抱框、门框及余塞板下限。输出 fit_clear_width_m 可查实际净宽。',
 'studgrid':'横向列数在前。按项目选择门钉排法，路数不代表所有同等级建筑必然相同。',
 'finish':'门环用素面凸棱和莲瓣收边，不制作兽面。木作档保留支承门轴，隐去金属装饰与门闩。',
 'openness':'沿上下枢轴同步旋转，0 度闭合。开门时，门背插闩会退回左扇。',
 'bolted':'仅在双扇完全合拢时跨缝。取消后即使合门也保持退闩。',
 'sillratio':'从台面量到风槛上皮。榻板厚度和槛墙高度随柱径重新计算。',
 'gridsize':'一棂二空为基准。倍数越大，格子越疏。横竖格数按每扇净空取整。',
 'module':'按每间面阔、进深及边梁重新分格，不在边缘补短格。帽儿梁每两格一道。',
 'soffit':'沿用清式硬天花的构件关系，团花与退晕为可选设计。细线与花瓣在精细档显示。'
}
COLORS={
 'door':(.305,.017,.009),'plank':(.289,.014,.007),'back_rail':(.227,.018,.009),
 'pivot':(.185,.013,.006),'header':(.197,.012,.007),'tiepin':(.355,.023,.01),
 'jamb':(.291,.013,.006),'stile':(.387,.022,.009),'door_stop':(.181,.014,.009),
 'infill':(.274,.013,.009),'door_top':(.24,.009,.006),'stretcher':(.35,.019,.009),
 'thresh':(.177,.014,.007),'sill':(.281,.012,.007),'sill_cap':(.339,.02,.009),
 'trim':(.345,.019,.008),'lattice':(.239,.012,.005),'lattice_bead':(.415,.044,.011),
 'brick':(.11,.119,.12),'brick_face':(.171,.178,.186),'brick_alt':(.13,.143,.15),
 'brick_cap':(.206,.218,.214),'shutter':(.272,.014,.009),
 'ribbon':(.439,.071,.025),'soffit_beam':(.182,.021,.01),'soffit_tie':(.173,.027,.012),
 'hat':(.226,.082,.031),'rim':(.025,.112,.126),'rib':(.018,.122,.131),
 'link_rib':(.025,.083,.149),'cross_rib':(.028,.133,.102),
 'panel':(.021,.069,.117),'panel_alt':(.018,.099,.078),'bare':(.255,.102,.047),
 'fillet':(.037,.148,.132),'glaze':(.053,.233,.218),'indigo':(.009,.039,.09),
 'lacquer':(.362,.032,.014),'ivory':(.66,.507,.289),'umber':(.191,.059,.02)
}
METAL={'boss','stud','edge_plate','wrap','rosette','eye','pull','rivet','cup','sleeve','pin',
       'socket','bolt','keeper','stop','petal','edge_bead','hinge_shoe'}
def look(key):
    if key.startswith('ink_'):
        tone=key[4:]
        return ('Brass' if tone in ('gold','pale') else 'Wood'),dict(
            turquoise=(.048,.238,.184),gold=(.83,.488,.09),pale=(.82,.692,.339),
            red=(.338,.026,.015),warm=(.513,.164,.033),indigo=(.01,.027,.077))[tone]
    if key.startswith('iron_'):return 'Brass',(.055,.046,.036)
    if key in METAL:
        if key in ('cup','sleeve','socket','pin','bolt','keeper','stop'):return 'Brass',(.224,.114,.034)
        if key in ('pull','edge_bead','petal','stud','rivet'):return 'Brass',(.86,.499,.117)
        return 'Brass',(.592,.268,.048)
    if key in ('gold','wire'):return 'Brass',(.81,.453,.11)
    if key=='bearing':return 'Stone',(.31,.293,.263)
    if key=='veil':return 'Wood',(.451,.399,.313)
    if key=='glass':return 'Glass',(.038,.057,.057)
    if key in COLORS:return ('Stone' if key.startswith('brick') else 'Wood'),COLORS[key]

def new_stats():
    return dict(doors=[],leaves=[],windows=[],panels=[],hats=0,studs=0,bolts=0,hoops=0)
def report(r,k):
    a=r.fit
    doors=a['doors']
    return dict(fit_door_bays=len(doors),fit_door_leaves=len(a['leaves']),fit_studs=a['studs'],
            fit_pulls=a['hoops'],fit_locked_bays=a['bolts'],fit_window_units=len(a['windows']),
            fit_coffers=len(a['panels']),fit_hat_beams=a['hats'],
            fit_clear_width_m=(max((p[0] for p in doors),default=0.)*k),
            fit_clear_height_m=(doors[0][1]*k if doors else 0.),
            fit_widths_m=' '.join('%.4f'%(p[0]*k) for p in doors),
            fit_source='Gongcheng Zuofa 41 / 7 | adjustable Qing interpretation')

def box(m,key,center,w,h,d,bev=.004):
    if min(w,h,d)<=1e-6: raise ValueError('木作净空不足，请增大开间或减小柱径。')
    m.beam(key,roof.ma(center,X,-w*.5),roof.ma(center,X,w*.5),d,h,min(bev,h*.24,d*.24))
def rectangle(m,key,x,y,z,w,h,line,d):
    for side in (-1,1):
        box(m,key,(x+side*(w-line)*.5,y,z),line,h,d,.001)
        box(m,key,(x,y+side*(h-line)*.5,z),w-2*line,line,d,.001)

def leaf_point(origin,t,n,x,y,d):
    return roof.ma(roof.pt(origin,t,x,Y,y),n,d)
def opening_dims(o,span):
    D=o['postd']
    # Net width + 2 jambs + 2 post liners + 2 infills + posts = span.
    space=span-D-2*(.56+.8)*D
    gap=min(span*o['passage'],space-2*.43*D)
    if gap<max(1.12,2.55*D):raise ValueError('实榻门净宽过小，请增大开间或减小柱径。')
    return gap,(space-gap)*.5

def gate(m,r,o,l,u,z):
    D=o['postd']; H=o['clearance']; center=(u+l)*.5
    gap,rem=opening_dims(o,u-l)
    sill=.8*D
    lint=.64*D
    head=H-2*lint-.44*D
    leafbottom=sill+.013
    top=head-.014
    width=u-l-D
    pin=.2*D
    ax=gap*.5+pin
    # Back of a .4D deep frame is at -.2D. Leave a running gap at the stop.
    az=z-.445*D
    closed=o['openness']==0.
    angle=radians(o['openness'])
    length=ax-max(.009,.022*D)
    metal=o['finish']<2
    def M(name):return 'iron_'+name if o['finish']==1 else name
    fast=r.fast
    st=r.fit
    st['doors'].append((gap,head-(sill if o['threshold'] else 0.),rem,D,head,sill))
    def fixed(key,x,y,d,w,h,b,bev=.006):
        box(m,key,(center+x,y,z+d),w,h,b,bev)
    # Post liners, upper and middle rails and the intervening top board.
    for y in (H-.5*lint,head+.5*lint):
        fixed('header',0,y,0,width,lint,.4*D)
    fixed('door_top',0,H-lint-.22*D,0,width,.44*D,.1*D)
    if not fast:rectangle(m,'gold',center,H-lint-.22*D,z+.052*D,width-.17*D,.31*D,.012,.006)
    fixed('stretcher',0,head+.44*lint,-.5*D,2*ax+1.2*D,.30*D,.60*D)
    if o['threshold']:fixed('thresh',0,sill*.5,0,gap,sill,.4*D)
    for i in (-1.5,-.5,.5,1.5):
        x=center+gap*.244*i
        y=head+.49*lint
        rad=lint*.4
        out=(head-sill)*.1
        m.turn('tiepin',(x,y,z-.8*D),Z,[(0.,.097*D),(.982*D,.097*D),(D,rad*.77),
                (D+.021,rad*.83),(D+out-.028,rad*.89),(D+out-.014,rad),(D+out,rad*.936)],8)
        if not fast:
            m.turn(M('boss') if metal else 'stile',(x,y,z+D*.2+out-.002),Z,[(0.,rad*.939),(.008,rad*.942),
                   (.013,rad*.79),(.014,rad*.725)],8)
            m.turn('lacquer',(x,y,z+D*.2+out+.011),Z,[(0.,rad*.686),(.008,rad*.655)],8)
    for s in (-1,1):
        fixed('jamb',s*(width*.5-.28*D),head*.5,0,.56*D,head,.4*D)
        fixed('stile',s*(gap*.5+.4*D),head*.5,0,.8*D,head,.4*D)
        fixed('door_stop',s*(gap*.5+.058*D),head*.5,-.244*D,.10*D,head,.09*D)
        xx=s*(gap*.5+.8*D+.5*rem)
        fixed('infill',xx,.5*sill,0,rem,sill,.4*D)
        # Two waist rails and three inset planes, visible on both faces.
        bottom=sill
        for j,q in enumerate((.23,.425,1.)):
            e=sill+q*(head-sill)
            b=e-(.28*D if j!=2 else 0.)
            fixed('infill',xx,(bottom+b)*.5,0,rem,b-bottom,.10*D)
            if not fast:
                for v in (-1,1):
                    rectangle(m,'ribbon',center+xx,(bottom+b)*.5,z+v*.071*D,rem-.012,b-bottom-.008,.029,.047*D)
                    rectangle(m,'gold',center+xx,(bottom+b)*.5,z+v*.103*D,rem-.056,b-bottom-.047,.011,.025*D)
            if j!=2:fixed('stretcher',xx,(b+e)*.5,0,rem,e-b,.4*D)
            bottom=e
        # Stone door pillow, socket and the upper and lower pivot bearings.
        px=center+s*ax
        base=.56*D
        pw=base+.064
        fixed('bearing',s*ax,.5*base,-.2*D-.5*pw,pw,base,pw,.017)
        origin=(px,0.,az)
        for yy in (base,head):
            m.turn(M('socket'),(px,yy,az),Y,[(0.,.24*D),(.019,.235*D),(.034,.201*D)],20)
        m.turn('pivot',origin,Y,[(base+.026,pin*.72),(leafbottom,pin*.76),(leafbottom+.013,pin),
                                  (top-.015,pin),(top,pin*.76),(head+.081,pin*.72)],20)
        if metal and not fast:
            for y in (base+.032,top-.022):
                m.turn(M('sleeve'),(px,y,az),Y,[(0.,pin*.92),(.009,pin*.964),
                       (.059,pin*.958),(.067,pin*.89)],24)
        t=(-s*cos(angle),0.,-sin(angle))
        n=(-s*sin(angle),0.,cos(angle))
        def dp(x,y,d=0.):return leaf_point(origin,t,n,x,y,d)
        st['leaves'].append((origin,t,n,length,leafbottom,top,pin,s))
        ht=top-leafbottom
        half=.098*D
        count=o['boardcount'] if not fast else 1
        start=pin*.78
        for j in range(count):
            a=start+(length-start)*j/count
            b=start+(length-start)*(j+1)/count
            m.beam('door',dp(a,leafbottom+.5*ht),dp(b,leafbottom+.5*ht),2*half,ht,.0035 if r.fine else .002)
        def strip(key,a,b,y,d,w,h,bv=.003):
            m.beam(key,dp(a,y,d),dp(b,y,d),w,h,min(bv,.23*w,.23*h))
        cols,rows=((9,9),(7,9),(7,7),(5,5),(0,0))[o['studgrid']]
        first=.36*D
        stride=(length-first-.162*D)/max(1,cols-1)
        margin=min(.235*D,ht*.062)
        step=(ht-2*margin)/max(rows-1,1)
        rr=min(.092*D,.288*stride,.178*step)
        rails=rows if rows and metal else 4
        for j in range(rails):
            y=leafbottom+margin+(ht-2*margin)*j/(rails-1)
            strip('back_rail',.13*D,length-.022,y,-half-.051*D,.104*D,.196*D,.009)
        if fast or not metal:continue
        # A turned stud head, with a small separate shoulder at its root.
        for j in range(rows):
            y=leafbottom+margin+j*step
            for i in range(cols):
                m.turn(M('stud'),dp(first+i*stride,y,half-.001),n,
                       [(0.,rr*.90),(.076*rr,rr),(.174*rr,rr*.98),(.212*rr,rr*.83),
                        (.50*rr,rr*.741),(.749*rr,rr*.532),(.872*rr,rr*.284),(.90*rr,rr*.095)]
                        if r.fine else [(0.,rr),(.54*rr,rr*.75),(.84*rr,rr*.25)],16 if r.fine else 10)
        st['studs']+=rows*cols
        def nail(x,y,depth,rad):
            m.turn(M('rivet'),dp(x,y,depth),n,[(0.,rad),(.34*rad,rad),(.83*rad,.59*rad)],8)
        # Folded corner plates. The two halves leave the centre of each rail red.
        band=min(.165*D,margin*.65)
        for sy in (-1,1):
            cy=leafbottom+(.5+.5*sy)*ht-sy*margin
            for j in (-1,1):
                a,b=(start+.006,length*.464) if j<0 else (length*.54,length-.009)
                strip(M('edge_plate'),a,b,cy,half+.002,.007,2*band)
                for v in (-1,1):
                    strip(M('edge_bead'),a,b,cy+v*band*.909,half+.006,.006,.009)
                for x in (a+.012,b-.012):
                    for v in (-1,1):nail(x,cy+v*band*.709,half+.006,.009)
                if r.fine:
                    for v in (-1,1):
                        yy=cy+v*band*.67
                        for xi in (.25,.5,.75):nail(a+(b-a)*xi,yy,half+.005,.006)
            strip(M('wrap'),length-.003,length+.002,cy,0,2*half+.008,2*band)
        # Face ring, concentric rosette, ear and pin. Centre it between stud rows.
        hx=length-min(.18*length,.405*D)
        hy=leafbottom+.5*ht-(.394*step if rows else 0.)
        rad=min(.209*D,.117*length,.212*step)
        m.turn(M('rosette'),dp(hx,hy,half-.001),n,[(0.,rad*.946),(.006,rad),(.014,rad*.941),
             (.017,rad*.808),(.020,rad*.77),(.022,rad*.66),(.033,rad*.57),(.036,rad*.39)],32)
        if r.fine:
            for j in range(12):
                a=j*pi/6;g=cos(a);h=sin(a)
                # Smooth raised petals on the annulus. No animal face.
                m.oval(M('petal'),dp(hx+rad*.762*g,hy+rad*.762*h,half+.018),
                       roof.add(roof.mul(t,g),roof.mul(Y,h)),roof.mul(roof.add(roof.mul(t,-h),roof.mul(Y,g)),-s),
                       n,rad*.166,rad*.083,.006,8,4)
        m.turn(M('eye'),dp(hx,hy,half+.032),n,[(0.,rad*.35),(.022,rad*.339),(.051,rad*.223)],16)
        ringr=rad*.89
        ry=hy-ringr*.913
        ring=[dp(hx+ringr*sin(2*pi*k/40),ry+ringr*cos(2*pi*k/40),half+.067) for k in range(41)]
        m.tube(M('pull'),ring,rad*.137,10)
        st['hoops']+=1
        # The door bolt translates along the reverse side and opens with the left leaf.
        yy=leafbottom+.5*ht-(.5*step if rows else ht*.097)
        offset=-half-.148*D
        for a in (.68,.885):
            x=length*a
            strip(M('keeper'),x-.033,x+.033,yy,offset+.027,.137,.128,.009)
            strip(M('stop'),x-.049,x+.049,yy,-half-.012,.026,.213,.009)
        if s<0:
            locked=closed and o['bolted']
            end=ax+length*.413 if locked else length-.048
            strip(M('bolt'),end-.894*length,end,yy,offset-.039,.068,.072,.011)
            st['bolts']+=int(locked)

def window(m,r,o,l,u,z,under_tie=0.):
    D=o['postd'];H=o['clearance']
    x=(l+u)*.5
    w=u-l-D
    lo=H*o['sillratio']
    hi=H-1.72*D
    wh=lo-.56*D-.28*D
    if wh<.17 or hi-lo<.9:raise ValueError('净窗高或槛墙过小，请减小柱径或调整风槛高度。')
    def plank(key,y,d,h,b,width=w):
        box(m,key,(x,y,z+d),width,h,b)
    # Headers match the central gate, then a wind rail over a projecting sill.
    plank('brick',wh*.5,0.,wh,.56*D)
    if not r.fast:
        courses=max(3,round(wh/.104))
        dy=wh/courses
        n=max(6,round(w/.386))
        for j in range(courses):
            ends=[0.]+[(i+.5*(j%2))*w/n for i in range(1-j%2,n)]+[w]
            for i,(a,b) in enumerate(zip(ends,ends[1:])):
                box(m,'brick_alt' if (i*3+j*5)%7<2 else 'brick_face',
                     (x+.5*(a+b-w),(j+.5)*dy,z+.294*D),b-a-.006,dy-.006,.034*D,.002)
    plank('brick_cap',wh-.02,.0,.045,.706*D,w+.043)
    plank('sill_cap',wh+.14*D,0,.28*D,.79*D,w+.026)
    plank('sill',lo-.28*D,0,.56*D,.4*D)
    if under_tie:
        rail=H-under_tie-hi
        plank('header',hi+rail*.5,0,rail,.4*D)
    else:
        plank('header',hi+.32*D,0,.64*D,.4*D)
        plank('infill',hi+.86*D,0,.44*D,.14*D)
        plank('header',H-.32*D,0,.64*D,.4*D)
    for y in (lo-.049*D,hi+.049*D):
        plank('trim',y,.207*D,.104*D,.123*D)
    for side in (-1,1):
        box(m,'jamb',(x+side*(w-.56*D)*.5,(lo+hi)*.5,z),.56*D,hi-lo,.4*D)
    fw=w-1.12*D
    cuts=((-2,-1,1,2),(-2,0,2),(-2,-1,0,1,2))[o['lights']]
    stile=.28*D
    # Clear width between inner beading governs both directions of the lattice.
    bead=.5*stile
    thick=1.2*stile
    line=bead*.7
    for a,b in zip(cuts,cuts[1:]):
        mid=x+(a+b)*fw/8
        wide=(b-a)*fw/4-.004
        high=hi-lo-.009
        y=.5*(hi+lo)
        v=min(stile,.166*wide)
        edge=v*.5
        narrow=wide-2*(v+edge)
        tall=high-2*(v+edge)
        if min(narrow,tall)<.149:raise ValueError('单扇太窄，改用双扇或增大面阔。')
        rectangle(m,'shutter',mid,y,z,wide,high,v,thick)
        rectangle(m,'trim',mid,y,z+.043*D,wide-2*v,high-2*v,edge,.7*thick)
        if not r.fast:
            rectangle(m,'gold',mid,y,z+.5*thick+.002,wide-.6*v,high-.6*v,.012,.007)
            rectangle(m,'lattice_bead',mid,y,z+.5*thick+.001,wide-1.31*v,high-1.31*v,.029,.015)
        bar=min(line,.7*edge)
        # One member and two voids. The wider middle light has its own pitch.
        pitch=bar*3*o['gridsize']
        nx=max(2,round((narrow+bar)/pitch))
        ny=max(2,round((tall+bar)/pitch))
        dx=(narrow+bar)/nx;dy=(tall+bar)/ny
        r.fit['windows'].append((mid,y,z,narrow,tall,nx,ny,bar))
        if o['lining']!=2:
            box(m,('veil','glass')[o['lining']],(mid,y,z-.292*thick),narrow+.012,tall+.012,.007,.001)
        # Cross laps are shown by terminating rails at the sides of the uprights.
        if r.fast:continue
        for i in range(1,nx):
            xx=mid+(i-.5*nx)*dx
            box(m,'lattice',(xx,y,z),bar,tall,thick*.49,.004)
            if r.fine:box(m,'lattice_bead',(xx,y,z+.25*thick),bar*.38,tall,.009,.003)
        for j in range(1,ny):
            yy=y+(j-.5*ny)*dy
            for i in range(nx):
                box(m,'lattice',(mid+(i+.5-.5*nx)*dx,yy,z),dx-bar,bar,thick*.487,.004)
    if o['lights']==0:
        for side in (-1,1):
            px=x+side*.25*fw
            box(m,'stile',(px,(lo+hi)*.5,z+.232*D),.186*D,hi-lo+.67*D,.177*D)
            box(m,'gold',(px,(lo+hi)*.5,z+.324*D),.028*D,hi-lo+.66*D,.014*D)

def rosette(m,x,h,z,w,b,petals):
    # Applied paint on the underside, in XZ (normal -Y). A field and petal
    # faces are deliberately thin, so section drawings can skip them.
    a=w*.5;d=b*.5
    def point(s,t,k):return (x+a*s,h-k*.00027,z+d*t)
    def fill(key,poly,k):
        if sum(u*y-v*x for (u,v),(x,y) in zip(poly,poly[1:]+poly[:1]))<0:poly=poly[::-1]
        i=len(m.points)
        m.points.extend(point(s,t,k) for s,t in poly)
        m.groups['ink_'+key].append(tuple(range(i,i+len(poly))))
    def band(key,R,T,k,fold=0.):
        n=petals*4
        def path(i,r):
            p=i*2*pi/n
            return (r*(1+fold*cos(petals*p))*cos(p),r*(1+fold*cos(petals*p))*sin(p))
        for i in range(n):fill(key,[path(i,R),path(i+1,R),path(i+1,T),path(i,T)],k)
    # Corner spandrels, scalloped double ring and a radial lotus.
    for u in (-1,1):
        for v in (-1,1):
            fill('turquoise',[(u*s,v*t) for s,t in [(.9,.9),(.247,.9),(.404,.797),(.601,.714),
                         (.73,.595),(.87,.219)]],1)
            fill('gold',[(u*s,v*t) for s,t in [(.84,.84),(.411,.84),(.681,.73),(.84,.394)]],2)
            fill('indigo',[(u*s,v*t) for s,t in [(.79,.79),(.605,.79),(.716,.742),(.79,.591)]],3)
    band('gold',.747,.705,2,.044)
    band('turquoise',.688,.566,2,.044)
    band('pale',.573,.549,3,.044)
    for j in range(petals):
        p=j*2*pi/petals
        for r0,key,k in [(1.,'pale',4),(.78,'red',5),(.48,'gold',6)]:
            def leaf(t,a):
                dist=.304+(t-.304)*r0
                return (dist*cos(p)-a*r0*sin(p),dist*sin(p)+a*r0*cos(p))
            fill(key,[leaf(u,a*8/petals) for u,a in [(.105,0),(.277,.092),(.407,.079),
                 (.547,0),(.407,-.079),(.277,-.092)]],k)
    band('gold',.158,.125,7)
    fill('warm',[(.115*cos(i*pi/8),.115*sin(i*pi/8)) for i in range(16)],7)

def eave_height(o):
    return min(.358,.70*o['postd'],o['module']*.59)

def ceiling(m,r,o,xs,zs,y):
    # Fig. 5, Cai et al. 2003. Hat beams span in X. A two-bay crosspiece
    # runs between successive main strips, a short piece closes each cell.
    D=o['postd']
    eave=eave_height(o)
    s=eave/4.
    bh=.546*D
    decorated=bool(o['soffit'])
    def beam(key,x,z,w,d,h,dh):
        box(m,key if decorated or key in ('hat','soffit_tie','soffit_beam') else 'bare',
            (x,y+dh,z),w,h,d,min(.006,h*.146))
    for x in xs:beam('soffit_beam',x,(zs[-1]+zs[0])/2,bh,zs[-1]-zs[0]+bh,eave,.5*s)
    for z in zs:
        for l,u in zip(xs,xs[1:]):beam('soffit_tie',(l+u)/2,z,u-l-bh,bh,eave,.5*s)
    for l,u in zip(xs,xs[1:]):
        left=l+.5*(bh+s);right=u-.5*(bh+s)
        nx=max(2,round((right-left)/o['module']))
        dx=(right-left)/nx
        for bot,top in zip(zs,zs[1:]):
            a=bot+.5*(bh+s);b=top-.5*(bh+s)
            nz=max(2,round((b-a)/o['module']))
            dz=(b-a)/nz
            if min(dx,dz)<2.3*s:raise ValueError('天花梁间净距不足，需加大进深。')
            for side in (left,right):beam('rim',side,(a+b)/2,s,b-a+s,s,0.)
            for t in (a,b):beam('rim',(left+right)/2,t,right-left-s,s,s,0.)
            for j in range(2,nz,2):
                z=a+j*dz
                beam('rib',(left+right)*.5,z,right-left-s,s,s,0.)
                profile=[(1.5*s*cos(i*pi/10),1.5*s*sin(i*pi/10)) for i in range(11)]
                m.sweep('hat',[(l+.5*bh,y+.5*s,z),(u-.5*bh,y+.5*s,z)],profile)
                r.fit['hats']+=1
            for j in range(0,nz,2):
                reach=min(nz-j,2)
                for i in range(1,nx):
                    beam('link_rib' if reach==2 else 'cross_rib',left+i*dx,a+(j+.5*reach)*dz,
                         s,reach*dz-s,s,0.)
                if reach==2:
                    for i in range(nx):
                        beam('cross_rib',left+(i+.5)*dx,a+(j+1)*dz,dx-s,s,s,0.)
            for i in range(nx):
                for j in range(nz):
                    x=left+(i+.5)*dx;z=a+(j+.5)*dz
                    w=dx-s;d=dz-s
                    r.fit['panels'].append((x,z,w,d,s,y))
                    # Inset panel thickness s / 3, with seating lip and two
                    # recessed border returns. No sheet across primary beams.
                    beam('panel' if (i+j)%2 else 'panel_alt',x,z,w+.014,d+.014,s/3,.45*s)
                    if r.fast:continue
                    for sign in (-1,1):
                        for key,step,width,h0,off in [('fillet',0.,.229,.66,-.061),('gold',.229,.097,.36,.063)]:
                            if key=='gold' and not decorated:continue
                            inset=(step+width*.5)*s
                            beam(key,x,z+sign*(d*.5-inset),w-2*step*s,width*s,h0*s,off*s)
                            beam(key,x+sign*(w*.5-inset),z,width*s,d-2*(step+width)*s,h0*s,off*s)
                    if r.fine and o['soffit']==2:
                        rosette(m,x,y+(.45-1./6)*s,z,w-.69*s,d-.69*s,o['flower'])
