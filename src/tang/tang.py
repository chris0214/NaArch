"""NaTang. All framing dimensions are in reconstructed fen, converted once at output.
+Z is the principal elevation, Y is vertical. Standalone and embedded in the SOP.
"""
from math import pi, cos, sin, sqrt, ceil
if 'roof' not in globals():
    import roof
if 'carve_last' not in globals():
    from tang_joinery import (carve_last,spigot,post_top,bore,three_way,corner_basis,course,
                              tilted_joint,pin_cut,peg_data,pin,through_pair,under,above,band)
if 'tie_layout' not in globals():
    from tang_frame import (tie_layout,mortise_post,rail_between,silver,frame_mark,head_tie,brace_frame,frame_backs,eave_beam)
if 'Timber' not in globals():
    from tang_wood import Timber
if 'grass_supports' not in globals():
    from tang_bearings import segmented_eaves,grass_supports,brace_at_end,inner_girder,transverse_tie
if 'inner_ring' not in globals():
    from tang_ends import (inner_set,inner_ring,inner_ceiling,milk_beam,hip_end,hip_housings,
                           gable_end_frame,return_purlins,end_rows)
if 'TangEaves' not in globals():
    from tang_eaves import TangEaves
X,Y,Z=roof.X,roof.Y,roof.Z
add,ma,mul,sub,unit,lerp=roof.add,roof.ma,roof.mul,roof.sub,roof.unit,roof.lerp
pt,box,seq,clamp=roof.pt,roof.box,roof.seq,roof.clamp
LAYERS=['base','posts','walls','sets','frame','rafters','tiles','ridges']
LABELS=['台基与踏道','柱网与阑额','围护与板门','铺作与柱头枋','梁架与槫','角梁、椽与望板','板瓦、筒瓦与瓦当','脊瓦、鸱尾与博风']
PARAMS=[
 ('唐代木构',[
 ('model','参考殿型',0,('南禅寺 · 三间歇山','佛光寺 · 七间庑殿')),
 ('nbays','面阔间数',0,('随殿型','三间','五间','七间','九间')),
 ('fenmm','每分毫米数（0 随殿型）',0.,0.,30.),
 ('wide','明间及中部开间倍率',1.,.8,1.25),('edge','两尽间倍率',1.,.8,1.25),
 ('deep','总进深倍率',1.,.85,1.2),('tall','柱身高度倍率',1.,.85,1.25),
 ('batter','柱头内收（分）',1.5,0.,4.),('rise','角柱生起倍率',1.,0.,1.5),
 ('quality','几何精度',1,('推敲体量 · 简瓦','标准 · 逐垄逐片','近景 · 瓦口细部'))]),
 ('铺作与举折',[
 ('over','檐槫以外出椽倍率',1.,.75,1.25),('slope','脊槫举高倍率',1.,.82,1.2),
 ('corner','檐角缓起（倍率）',1.,0.,1.6),
 ('inset','歇山收山（分）',64.,32.,125.,'{ model == 1 }'),
 ('field','每间补间铺作',True,'{ model == 0 }'),
 ('ceiling','内槽平闇',True,'{ model == 0 }'),
 ('tile','瓦垄间距（0 随殿型）',0.,0.,29.),('fin','素面鸱尾',True)]),
 ('围护与板门',[
 ('open','明间开门',True),
 ('doorangle','两扇内开角度（度）',90.,0.,90.,'{ open == 0 }')]),
 ('双下昂与翼角',[
 ('anggrade','下昂斜率倍率',1.,.94,1.06,'{ model == 0 }'),
 ('spacing','圆椽中心距（分）',15.5,12.5,19.,'{ model == 0 }'),
 ('fan','翼角椽转向',.49,0.,.58,'{ model == 0 }'),
 ('square','椽头收方',True,'{ model == 0 }'),
 ('rim','檐口重唇瓦',True,'{ model == 0 }')]),
 ('内槽与两山',[
 ('innerfield','内槽补间铺作',True,'{ model == 0 }'),
 ('injump','内槽承天花出跳（分）',64.,59.,70.,'{ model == 0 pick < 39 } { model == 0 pick > 42 }'),
 ('hiplap','山面丁栿搭接留厚（分）',7.,5.,9.,'{ model == 0 pick != 43 }'),
 ('headpos','门系头栿位置（比例）',.52,.32,.66,'{ model == 1 pick != 44 }')]),
 ('木作细节',[
 ('armroll','栱端卷杀',0,('随殿型','五瓣内凹','圆转缓收')),
 ('scallop','每瓣凹深倍率',1.,0.,1.6,'{ armroll == 2 } { armroll == 0 model == 1 }'),
 ('fit','槽口总余量（分）',.10,0.,.45),
 ('shoulder','月梁削肩倍率',1.,0.,1.32),
 ('ease','木料磨棱（分）',.24,0.,.52),
 ('spread','拆看间距（分）',0.,0.,36.,'{ pick != 17 pick != 18 }')]),
 ('转角与榫卯',[
 ('spigot','柱头圆榫倍率',1.,0.,1.35),('lapshare','三向交叠下层比例',1./3,.26,.39),
 ('tailkey','角昂尾榫高（分）',3.2,0.,5.,'{ model == 0 }'),
 ('jointlift','转角拆看间距（分）',0.,0.,60.,'{ pick < 22 } { pick > 28 }')]),
 ('梁头、槫檩与草架',[
 ('beamseat','梁头交口下层留高（分）',7.5,6.,9.,'{ model == 1 pick != 36 }'),
 ('purlink','挑檐槫接榫长度（分）',7.,5.,10.,'{ model == 1 pick != 37 }'),
 ('stubdepth','草架短柱入榫（分）',3.,1.5,4.,'{ model == 0 pick != 38 }')]),
 ('梁架与接合',[
 ('silverh','半银锭榫高（分）',2.35,1.6,3.2,'{ model == 1 pick != 29 }'),
 ('mantislen','螳螂头榫长（分）',9.,7.,12.,'{ model == 1 pick != 30 }'),
 ('footin','叉手入梁深度（分）',5.8,3.,8.),
 ('lanin','阑额插入深度（分）',4.,2.5,6.5),
 ('pegsize','暗木楔尺寸倍率',1.,.72,1.25,'{ model == 1 pick != 34 pick != 35 }'),
 ('framegap','梁架拆看间距（分）',0.,0.,50.,'{ pick < 29 }')]),
 ('分层输出',[
 ('pick','观察范围',0,tuple(['整殿 · 按下方开关','露明木构 · 卸瓦及围护','梁架与铺作','仅外檐典型一朵']+LABELS+['转角铺作 · 正侧与角昂','翼角椽与大小角梁','补间铺作 · 一朵','卸瓦与望板 · 仰视木架','柱头栌斗 · 十字口','栌斗和第一跳 · 可拆看','令栱与承托 · 可拆看','四椽明栿 · 梁头','平梁 · 梁头','角柱栌斗 · 斜槽','角柱第一跳 · 三向搭接','角柱第二跳 · 三向搭接','鸳鸯交首 · 栱与斜件','柱头圆榫与栌斗','角柱上下两跳','昂尾与角草栿 · 佛光寺型','小斗定位 · 南禅寺型',
 '半银锭榫 · 南禅寺型','螳螂头 · 南禅寺型','叉手 · 平梁与脊下交叉','阑额 · 檐柱直卯','阑额 · 角柱转折',
 '缴背暗楔 · 南禅寺型','驼峰暗楔 · 南禅寺型',
 '梁头与铺作 · 南禅寺型','挑檐槫接长 · 南禅寺型','草架短柱承托 · 佛光寺型',
 '内槽柱头四跳 · 佛光寺型','内槽山面三跳 · 佛光寺型','内槽转角 · 佛光寺型','内槽补间 · 佛光寺型',
 '两山丁栿与太平梁 · 佛光寺型','丁栿与门系头栿 · 南禅寺型'])),
 *[('show'+k,label,True,'{ pick != 0 }') for k,label in zip(LAYERS,LABELS)],
 ('plain','素模检查',False),('unwrap','生成纹理坐标',True)])]
HELP={'doorangle':'左右两扇绕各自门轴向殿内转动，门板、背闩木和铁件同行。0 合拢，90 全开。',
'open':'只控制明间。关闭后保留原开合角度。',
'quality':'调整比例时先选简瓦。标准档逐片铺瓦，近景档细化瓦口和木作。',
'injump':'从内柱轴线量至平棊枋。同步改变山面、转角与补间的出跳，以及天花边界。',
'innerfield':'内槽每间一朵，单独控制。外檐补间沿用原有开关。',
'hiplap':'山面三道丁栿两端搭入草四椽栿的厚度。榫口与梁头同时变化。',
'headpos':'从最外一榀四椽栿量到山花控制线，自动为山花和接头保留空间。',
'beamseat':'两木交叉时横栱中央剩下的高度。梁头下口随之调整，柱顶标高保持不变。',
'purlink':'沿圆槫轴线量取，榫头与卯口在替木上方同时调整。尖部与颈宽为推演。',
'stubdepth':'上下各量一次。短柱与驼峰、上斗配套开眼，净空不足时按实际可用高度缩短。',
'silverh':'二跳华栱上保留一体的收腰榫，交互斗底反向开槽。只在南禅寺型启用。',
'mantislen':'柱头枋接长的颈和头随总长调整。头颈比例为推演。',
'footin':'从叉手承肩向平梁内量。叉手根、平梁榫眼和侧楔联动。',
'lanin':'从柱顶理论周边量入。为圆榫和角柱相邻阑额保留柱芯，达到上限时自动缩短。',
'pegsize':'同步改变暗木楔与上下两半卯眼。只改变大小，不改变配置数量。',
'framegap':'带殿型名称的局部按其标注演示。仅在梁架拆件中生效。沿各构件接合方向平移，0 为就位。角柱阑额沿两条轴打开。',
'spigot':'南禅寺默认直径 70、高 65 毫米。按用材缩放，0 为平接。佛光寺采用同分值试算。',
'lapshare':'三根木件相遇时，下层保留的高度占单材高的比例。两个方向的斜肩配对变化。',
'tailkey':'研究复原方案。角昂与由昂尾留直榫，角草栿下开盲眼。设 0 仅平托。',
'jointlift':'在转角与接头的观察范围里分层抬起各件，设 0 回到装配位置。',
'armroll':'南禅寺用五个内凹的砍削面。佛光寺用分瓣不显的圆转轮廓。替木独立处理。',
'scallop':'南禅寺默认用材下设为 1 时，凹深约 3 毫米。随每分大小缩放。',
'fit':'加在槽口全宽上，按上方构件厚度确定净槽宽。仅供可视化设计。',
'shoulder':'改变明栿的梁头收窄、削肩与底面弧度，0 可对照直梁。',
'ease':'长边、口沿和端面的修棱量，以材分计。0 保留直棱。近景档增加弧段。',
'spread':'仅影响分层输出的两处可拆看视图。0 为组装位置，调大后按安装次序抬高各件。',
'inset':'收山以尽间净宽为限，为平梁端、承槫横栱与山花保留至少 66 分。实际位置可查 tang_end_stations_fen。',
'tile':'0 随殿型。南禅寺 15 分，佛光寺 25 分。非零值下限 12 分。',
'anggrade':'以平出 47 分、抬升 21 分为基准。昂尾随斜率重新截到上方承压木件。',
'fan':'每向里一分，最外侧椽子向中间偏移的分数上限。调到 0 可看平行排椽。',
'spacing':'独立于瓦垄。系统按各面净宽取整，自动对称排椽。','square':'圆椽头部逐步削成方形。关闭可比较圆头。',
'rim':'只影响标准和近景档。板瓦檐端增加第二道弧形唇边。',
'model':'两座大殿分别求解，不使用清式斗口。只换殿型即可切换柱网、铺作、梁架和屋面。',
'fenmm':'按各案研究比例折算。输入非零值时统一缩放，最小 8 毫米。',
'nbays':'三间佛光型保留一圈内槽。派生间数仅作设计试验，屋面较窄时自动调整收山。',
'over':'固定柱头出跳，单独改变橑檐槫外的椽长。南禅寺 2.34 米出檐属于复原假设。',
'field':'只控制佛光型外檐柱间的双杪铺作。','corner':'从檐槫向外逐渐起翘，保留柱网生起。',
'pick':'露明木构包含柱、铺作与梁架。独立构件仍然保留整殿坐标。'}
def defaults():
    return {item[0]:item[2] for _,rows in PARAMS for item in rows}

def axis(widths):
    a=[-sum(widths)/2]
    for w in widths:a.append(a[-1]+w)
    # Reflect paired axes explicitly. Cumulative float error must never lose a
    # rear wall or classify a corner as a side column after editing the depth.
    n=len(a)
    for i in range(n//2):a[i]=-a[-1-i]
    if n%2:a[n//2]=0.
    return a

def interp(xs,ys,x):
    # Shape-preserving cubic on the nonuniform purlin stations.
    i=next((j for j in range(len(xs)-1) if x<xs[j+1]),len(xs)-2)
    a,b=xs[i:i+2]
    t=(x-a)/(b-a)
    def rate(j):return (ys[j+1]-ys[j])/(xs[j+1]-xs[j])
    k=rate(i)
    p=rate(i-1) if i else k
    q=rate(i+1) if i<len(xs)-2 else k
    p=2*k*p/(k+p) if k*p>0 else 0.
    q=2*k*q/(k+q) if k*q>0 else 0.
    return ys[i]+(b-a)*t*(p+t*(3*k-2*p-q+t*(p+q-2*k)))

class Layout:
    def __init__(self,o):
        self.o=o
        f=self.fo=bool(o['model'])
        self.u=.021 if f else .0165
        self.scale=max(.008,o['fenmm']*.001) if o['fenmm'] else self.u
        self.n=n=2*o['nbays']+1 if o['nbays'] else (7 if f else 3)
        w=(210 if f else 200)*o['edge']
        self.x=axis([w]+[(240 if f else 300)*o['wide']]*(n-2)+[w])
        self.z=axis([(210 if f else 200)*o['deep']]*(4 if f else 3))
        self.A,self.D=self.x[-1],self.z[-1]
        self.h=(237.5 if f else 3900/16.5)*o['tall']
        self.b=45. if f else 37.  # from grade to column foot
        self.base=self.b+self.h
        self.r=14. if f else 12.
        self.J=94 if f else 47
        self.E=self.J+(84 if f else 2340/16.5-47)*o['over']
        self.head=117 if f else 95
        self.eave=self.base+self.head
        self.lift=(231 if f else 130)*o['slope']
        self.S=self.D+self.E
        self.gable=min(o['inset'],self.A*.60,w-66.)
        self.ridge=max(self.x[-3]+30. if n>=5 else self.x[-2],self.A-self.D) if f else self.A-self.gable
        self.purls=[self.D+self.J]+[self.D*(1-t) for t in seq(4 if f else 2)]
        self.dx=[0]+[self.S-d for d in self.purls]
        if f:
            rises=[0,31,70,113,166,231]
        else:
            rises=[0,130*47/347,130*197/347-10,130]
        self.dy=[-(self.E-self.J)*(.29 if f else .245)*o['slope']]+[v*o['slope'] for v in rises]
        self.outer=[(x,z) for x in self.x for z in self.z if abs(x)==self.A or abs(z)==self.D]
        self.inner=[(x,z) for x in self.x[1:-1] for z in self.z[1:-1]
                    if f and (x in (self.x[1],self.x[-2]) or z!=0)]
        self.lines=[]  # normal, local tangent, offset, grid on the wall
        for nrm,t,d,g in ((Z,X,self.D,self.x),(X,Z,self.A,self.z)):
            for sign in (1,-1):self.lines.append((mul(nrm,sign),t,d,g))
        self.pitch=(max(12.,o['tile']) if o['tile'] else (25. if f else 15.))*self.u
        self.bed=11.2 if f else 14.
        self.eaves=TangEaves(self) if f else None
        self.profiles=[]
        for side,g in enumerate((self.x,self.z)):
            data=[(v,self.camber(self.A,v) if side else self.camber(v,self.D)) for v in g if v>0]
            self.profiles.append(([0]+[v for v,_ in data]+[g[-1]+self.J],
                                  [0]+[v for _,v in data]+[data[-1][1]]))
    def camber(self,x,z):
        if not self.fo:return 2*self.o['rise'] if abs(x)==self.A and abs(z)==self.D else 0.
        i=next((k for k,v in enumerate(self.x) if x==v),0)
        j=next((k for k,v in enumerate(self.z) if z==v),0)
        if abs(z)==self.D:
            v=7. if abs(x)==self.A else min(5.,int(abs(i-self.n*.5))*2.5)
        else:v=4. if abs(x)==self.A and j!=2 else 0.
        return v*self.o['rise']
    def center(self,x,z):
        return x,self.base+self.camber(x,z),z
    def top(self,d):
        return self.eave+interp(self.dx,self.dy,self.S-abs(d))
    def side_run(self,s):
        if not self.fo:return min(s,self.E+self.gable)
        # Hold the eave projection constant even when narrowing the plan.
        return s if s<=self.E else self.E+(s-self.E)*(self.A-self.ridge)/self.D
    def wing(self,s,x,w,side=False):
        # One shared corner term on both incident faces, tapering along the hip.
        stop=self.S if self.fo else self.E+self.gable
        k=clamp((stop-s)/(stop-self.dx[1]),0.,1.)
        fall=clamp(1-(w-abs(x))/(self.E+(230 if self.fo else 100)),0.,1.)
        grid,heights=self.profiles[side]
        rise=k*interp(grid,heights,grid[-1]*min(1.,abs(x)/max(.001,w)))
        return rise+fall**2*(17 if self.fo else 10)*self.o['corner']*max(0.,1-s/self.dx[1])**2
    def clearance(self,x,z,lifted=False):
        # Envelope of the purlin backs, including the two hipped ends.
        side=0.
        if self.fo:
            side=(self.D+abs(x)-self.A if abs(x)>self.A else
                  max(0.,abs(x)-self.ridge)*self.D/(self.A-self.ridge))
        d=max(side,abs(z))
        if not lifted:return self.top(d)
        s=self.S-d
        if side>abs(z):return self.top(d)+self.wing(s,z,d,True)
        return self.top(d)+self.wing(s,x,self.A+self.E-self.side_run(s))
    def info(self):
        return dict(tang_inner_corner=4 if self.fo else 0,tang_inner_side=2 if self.fo else 0,
          tang_inner_front=2*(self.n-3) if self.fo else 0,tang_inner_field=len(self.inner) if self.fo and self.o['innerfield'] else 0,
          tang_door_angle_deg=float(self.o['doorangle'] if self.o['open'] else 0.),
          tang_end_stations_fen=' '.join('%.5f'%x for x in end_rows(self)),tang_model='Foguang 857' if self.fo else 'Nanchan 782',tang_bays=self.n,
          tang_fen_mm=self.scale*1000,tang_front_m=self.A*2*self.scale,tang_depth_m=self.D*2*self.scale,
          tang_pitch_m=self.pitch/self.u*self.scale,
          tang_outer=len(self.outer),tang_inner=len(self.inner),tang_field=len(self.outer) if self.fo and self.o['field'] else 0,
          tang_dougong_m=self.head*self.scale,tang_overhang_m=self.E*self.scale,
          tang_rise_m=self.lift*self.scale,tang_height_m=self.h*self.scale,
          tang_x_grid_m=','.join('%.5f'%(x*self.scale) for x in self.x),
          tang_z_grid_m=','.join('%.5f'%(z*self.scale) for z in self.z),
          tang_purlin_zy_m=' '.join('%.5f,%.5f'%(v*self.scale,self.top(v)*self.scale) for v in self.purls))

def bar(m,key,p,v,a,b,w,h,rad=.34):
    if hasattr(m,'timber') and not v[1] and key not in ('coffers','grid'):
        m.timber.rail(key,ma(p,v,a),ma(p,v,b),w,h)
    else:m.beam(key,ma(p,v,a),ma(p,v,b),w,h,rad)

def block(m,key,p,w,h,d,r=.28):
    bar(m,key,p,X,-w/2,w/2,d,h,r)

def stonework(m,l):
    # One finished grade for paving, copings, top treads and thresholds.
    a,d=l.A+(143 if l.fo else 86),l.D+(145 if l.fo else 90)
    courses=((0,9,7,'foot'),(7,3,l.b-17,'wall'),(l.b-10,7,6,'edge'),(l.b-4,-3.5,2.58,'pave'))
    for y,w,h,key in courses:
        block(m,key,(0,y+h/2,0),2*(a+w),h,2*(d+w),.45)
    for n,t,dist,g in l.lines:
        length=a+7.5 if n[2] else d-3.5
        k=max(2,round(length/38))
        for i in range(k):
            p=pt((0,l.b-2,0),t,length*((2*i+1)/k-1),n,(d if n[2] else a)+2)
            bar(m,'coping',p,t,-length/k+.12,length/k-.12,11,4,.35)
    nx,nz=round(2*a/58),round(2*d/47)
    dx,dz=(2*a-7)/nx,(2*d-7)/nz
    for i in range(nx):
        for j in range(nz):
            block(m,'flags',((i+.5-nx/2)*dx,l.b-.71,(j+.5-nz/2)*dz),dx-.15,1.42,dz-.15,.18)
    width=(l.x[l.n//2+1]-l.x[l.n//2])*.83
    for sign in (1,-1):
        steps=5 if l.fo else 4
        for i in range(steps):
            h=l.b*(1-i/steps)
            # Scribe the first riser to each setback of the terrace face.
            spans=[(0,h,7.5+i*19)] if i else [(0,7,9),(7,l.b-10,3),(l.b-10,l.b-4,7),(l.b-4,l.b,7.5)]
            for lo,hi,begin in spans:
                end=7.5+(i+1)*19
                block(m,'steps',(0,(hi+lo)/2,sign*(d+(begin+end)/2)),width,hi-lo,end-begin,.38)
        for side in (1,-1):
            x=side*(width/2+5)
            # Solid sloping cheeks, cropped to the ground at both ends.
            rings=[]
            for run,h in ((9,l.b+3),(7.5+steps*19,7)):
                rings.append([(x+sign*u,h*.5+v,sign*(d+run)) for u,v in box(5,h*.5,.56)])
            m.skin('curb',rings)
    for x,z in l.outer+l.inner:
        m.turn('base',(x,l.b,z),Y,[(0,24),(1.25,24),(1.8,22),(2.32,18),(3,17)],24)

def shaft(m,l,x,z,short=False,beds=None):
    start,first=len(m.points),len(m.groups['pillar'])
    if beds is None:beds=tie_layout(l)[0]
    h=l.h+l.camber(x,z)
    r=l.r
    k=l.o['batter']
    ox=k*x/l.A if abs(x)==l.A else 0
    oz=k*z/l.D if abs(z)==l.D else 0
    profile=[(3.,1.),(h*.44,1.),(h*.69,.994),(h*.83,.973),(h*.94,.927),(h,.85)]
    if short:profile=profile[-3:]
    m.skin('pillar', [[(x+ox*(1-y/h)+a*r*v,l.b+y,z+oz*(1-y/h)-b*r*v)
                       for a,b in roof.circle(28 if l.o['quality'] else 16)] for y,v in profile])
    mortise_post(m,l,x,z,start,first,beds.get((x,z),()))

def columns(m,l):
    beds,runs=tie_layout(l)
    for x,z in l.outer+l.inner:
        shaft(m,l,x,z,beds=beds)
    for run in runs:rail_between(m,run)

def door_leaf(m,p,t,n,s,half,high,angle):
    # Each leaf rotates about its own pintle. Keep the same boards, battens
    # and ironwork both open and shut. All distances are local to the leaf.
    a=angle*pi/180
    along=add(mul(t,-s*cos(a)),mul(n,-sin(a)))
    face=add(mul(n,cos(a)),mul(t,-s*sin(a)))
    hinge=pt(p,t,s*(half-2.25),n,-1)
    reach=half-2.55
    lo,hi=6.32,high-.32
    def q(x,y,z):return ma(pt(hinge,along,x,Y,y),face,z)
    def strip(key,x,y,z,w,h,d,r=.17):
        bar(m,key,q(x,y,z),along,-w*.5,w*.5,d,h,r)
    # The half-round stile has a flat mating face on the first door board.
    profile=[(-2.*sin(i*pi/10.),2.*cos(i*pi/10.)) for i in range(11)]
    if s<0:profile.reverse()
    m.skin('pivot',[[q(x,y,z) for x,z in profile] for y in (6.,high)])
    width=reach/5
    for j,key in enumerate(('boards','boards2','boards','boards','panel')):
        strip(key,width*(j+.5),(hi+lo)/2,0,width-.09,hi-lo,4,.24)
    strip('jamb',reach-1.36,(hi+lo)/2,2.58,2.7,hi-lo,1.16)
    for f in (.14,.50,.86):
        y=lo+(hi-lo)*f
        strip('batten',reach*.5+2.6,y,-3.2,reach-6.8,6.1,2.4,.32)
        if f==.50:continue
        strip('iron',reach*.155,y,2.29,reach*.29,2.1,.58)
        for u in (.046,.16,.264):
            m.turn('iron',q(reach*u,y,2.58),face,[(0,.54),(.31,.49),(.43,.21)],8)
    x,y=reach-7.,lo+.41*(hi-lo)
    m.turn('iron',q(x,y,2.),face,[(0,3.85),(.67,3.85),(.92,3.2),(1.18,1.12),(2.06,.84)],18)
    ring=[q(x+u*2.74,y+v*2.74-2.74,3.95) for u,v in roof.circle(24)]
    m.tube('iron',ring+[ring[0]],.39,8)

def enclosure(m,l):
    for n,t,d,g in l.lines:
        for i,(a,b) in enumerate(zip(g,g[1:])):
            mid=(a+b)*.5
            w=b-a-2*(l.r+1.5)
            p=pt((0,l.b,0),t,mid,n,d-1)
            h=l.h-21.55-6.
            def plank(k,x,y,out,length,height,thick,rad=.32):
                bar(m,k,ma(pt(p,t,x,Y,y),n,out),t,-length/2,length/2,thick,height,rad)
            # Side fillets follow the taper of the column. Stop above the shoe.
            heads=[]
            for s in (-1,1):
                x,_,z=pt((0,0,0),n,d,t,mid+s*(b-a)*.5)
                rise=l.camber(x,z)
                heads.append(rise)
                rings=[]
                for y,r in ((3.,1.),((l.h+rise)*.44,1.),((l.h+rise)*.69,.994),((l.h+rise)*.83,.973),(h,None)):
                    if r is not None and y>=h-.001:continue
                    if r is None:
                        k=h/(l.h+rise)
                        r=.973-(.046/.11 if k>=.83 else .021/.14)*(k-.83)
                    edge=(b-a)*.5-l.r*r
                    center=ma(p,Y,y)
                    # Keep ring winding independent of wall direction.
                    rings.append([pt(center,t,s*(edge+w/2)*.5+u,n,v-1)
                                  for u,v in box((edge-w/2)*.5,3.,.15)])
                if roof.dot(roof.cross(t,n),Y)<0:rings=[r[::-1] for r in rings]
                m.skin('fillet',rings)
            # Follow the raked underside of the tie rather than burying a level header.
            rings=[]
            for s in (-1,1):
                rise=sum(heads)*.5+s*(heads[1]-heads[0])*w/(2*(b-a))
                c=pt(p,t,s*w*.5,Y,h+3.+rise*.5)
                rings.append([pt(c,roof.cross(Y,t),u,Y,v) for u,v in box(6.,3.+rise*.5,.31)])
            m.skin('header',rings)
            plank('eyewall' if l.fo else 'backing',0,l.h+(l.head-12.)/2,-10,w,l.head-12.,4.)
            door=n==Z and (abs(mid)<1 or (l.fo and 0<i<len(g)-2))
            window=n==Z and not door
            foot=b-a-48
            if not door:
                plank('earth',0,1.5,-4,foot,3,18)
            if not (door or window):
                plank('earth',0,(h+3)/2,-4,w,h-3,1.76*l.r)
                continue
            if window:
                ww=w*(.84 if l.fo else .51)
                low,high=(h*.14,h*.91) if l.fo else (h*.415,h*.826)
                plank('earth',0,(low+3)/2,-4,w,low-3,19)
                plank('earth',0,(high+h)/2,-4,w,h-high,19)
                for s in (-1,1):
                    plank('earth',s*(ww+w)/4,(low+high)/2,-4,(w-ww)/2,high-low,19)
                    plank('jamb',s*(ww/2-3),(low+high)/2,2,6,high-low-12,12)
                for y in (low+3,high-3):plank('jamb',0,y,2,ww,6,14)
                clear=ww-12
                k=max(3,round(clear/7.5))
                for j in range(1,k):
                    plank('slats',clear*(j/k-.5),(low+high)/2,1,2.3,high-low-12,4,.17)
                continue
            wide=min(w*(.94 if l.fo else .81),w-14.)
            high=min(h-10,h*(.956 if l.fo else .79))
            plank('lintel',0,high+5,1,w,10,14)
            if high+10.01<h:plank('panel',0,(high+h+10)/2,-1,w,h-high-10,6)
            plank('sill',0,1.5,1,min(wide,foot),3,15)
            plank('sill',0,4.5,1,wide,3,15)
            if wide<foot:
                for s in (-1,1):plank('panel',s*(wide+foot)/4,1.5,0,(foot-wide)/2,3,6)
            for s in (-1,1):
                plank('panel',s*(w+wide)/4,(high+3)/2,0,(w-wide)/2,high-3,6)
                plank('jamb',s*(wide/2-4),high/2+3,1,8,high-6,14)
                plank('knob',s*wide*.28,high+5,12,8,6,8,.96)
                angle=l.o['doorangle'] if abs(mid)<1 and l.o['open'] else 0.
                door_leaf(m,p,t,n,s,wide/2-8,high,angle)

def dou(m,p,t=X,big=0,w=15,deep=14,seat=6,ear=4.5,key='sandou',wide=10.,other=0.,diag=0,tab=False,post=False,dowel=False,tools=()):
    if big:
        w,deep,seat,ear=(29,26,11,7) if big==1 else (32,30,12,8)
        key='ludou'
        if not other:other=11.
    m.timber.socket(p,t,w,deep,seat,ear,key,wide,other,diag,tab,post,dowel,tools)

def carved(m,key,p,t,a,b,w,h,cut,**opts):
    m.timber.arm(key,p,t,a,b,w,h,cut,**opts)

def crossarm(m,p,t,length,role='ling',blocks=True,lap=None,tab=False):
    keys=blocks and not m.timber.l.fo and role in ('nidao','ling')
    seats=[pt(p,t,s*(length*.5-6.7),Y,15) for s in (-1,1)]
    cuts=[pin_cut(m.timber.l,q,t) for q in seats] if keys else []
    carved(m,role,p,t,-length/2,length/2,10,15,length*.26,lap=lap,tab=tab,tools=cuts)
    if blocks:
        for q in seats:
            dou(m,q,t,wide=12. if role=='ling' else 10.6,dowel=keys)
            if keys:pin(m,q,t)

def nc_return(m,l,p,n,t):
    # Extend the two linggong to a real meeting on the 45-degree block.
    # The inner end crosses the tongue of the straight projection as usual.
    far=pt(p,n,47.,Y,53.)
    cross=ma(far,t,47.)
    cuts=three_way(l,cross,corner_basis(p),(10.,10.,10.))
    start=54.-1230./16.5
    q=pt(far,t,start+6.7,Y,15.)
    m.timber.arm('returnling',far,t,start,54.,10.,15.,17.,lap=(10.,'base',7.5),
                 tools=cuts[0 if t[0] else 1]+[pin_cut(l,q,t)],squarehead=True)
    dou(m,q,t,wide=12.,dowel=True)
    pin(m,q,t)

def rear_stop(side):
    # Rear block extends 7.5 fen along the first arm or 7 across the second.
    return (57.+7.) if side else (32.+7.5)

def small_projection(m,l,p,n,t,diag=False,corner=False):
    k=sqrt(2) if diag else 1.
    side=abs(n[0])>.99
    linked=not (diag or corner or side)
    def seat(x,y):return pt(p,n,x*k,Y,11+y)
    if not diag and not corner:
        crossarm(m,seat(0,0),t,70,'nidao',lap=(11.,'top',7.5))
        crossarm(m,seat(0,21),t,114,'chong',False,lap=(10 if side else 11,'top',l.o['beamseat'] if linked else 7.5))
        if linked:frame_mark(m,36,0)
    if corner and not diag:
        t=corner_basis(p)[1 if side else 0]
    for i,x in enumerate((27,47)):
        inside=(35 if not i else 57) if side else 32
        full=not i or not (diag or side)
        cuts=course(l,p,i)[2 if diag else 0 if side else 1] if corner or diag else ()
        head=None
        if i==1 and not diag:
            head,stamp,socket=silver(l,seat(47,36),n)
            cuts=list(cuts)+[stamp]
            if not linked:m.timber.silvers+=1
        if not (linked and i):
            start=-rear_stop(side) if corner and i==1 else -inside*k-6
            carved(m,'diagonal' if diag else 'huagong',seat(0,21*i),n,start,x*k+7,
                   11 if full else 10,21 if full else 15,21,
                   lap=None if corner or diag else (10.,'base',7.5),pads=full,
                   tools=cuts,heel=corner and not diag and i==1,raise_key=head)
            if head:frame_mark(m,29,0)
        for dist in (x,-inside):
            if not i:
                dou(m,seat(dist,15),n,wide=10. if side or diag else 11.)
                if linked:frame_mark(m,36,0)
            elif diag and dist==x:
                dou(m,seat(dist,36),t,w=21.,deep=21.,wide=0.,ear=0.,key='pingpan')
            else:
                if linked and dist!=x:continue
                lock=not diag and dist==x
                dou(m,seat(dist,36),t,wide=10.,other=10.,tab=lock,tools=[socket] if lock else ())
                if lock:frame_mark(m,29,1,n)
                if linked:frame_mark(m,36,2.)
    tools=()
    if not diag:
        if corner:
            nc_return(m,l,p,n,t)
            # End blocks over the crossed heads share the adjacent return.
            q=seat(47,63)
            pair=through_pair(l,ma(q,t,47.),corner_basis(p)[:2],12.,7.)
            carved(m,'timu',q,t,-28,55,12,7,13,tools=pair[0 if t[0] else 1],squarehead=True)
        else:
            crossarm(m,seat(47,42),t,70,lap=(10.,'base',7.5))
            carved(m,'timu',seat(47,63),t,-44,44,12,7,13)
            if linked:frame_mark(m,37,0)
        if side:crossarm(m,seat(-inside,42),t,62,'rear',lap=(10.,'base',7.5) if corner else (10.,'top',7.5))
    else:
        tools=three_way(l,seat(47,42),corner_basis(p),(10.,10.,10.))[2]
        dou(m,seat(47,57),t,w=18.,deep=18.,wide=0.,ear=0.,key='pingpan')
    coords=[(-20,42,57,10),(56,42,57,10),(59,43,57,10),(66,54,57,10)]
    if not diag:
        g=m.timber.gap*.5
        coords=[(-20,42,57,10),(41.9-g,42,57,10),(42-g,42,49.5,10),
                (44.75-g,42,49.5,10),(44.85-g,46.5,49.5,10),(49.15+g,46.5,49.5,10),
                (49.25+g,42,49.5,10),(52+g,42,49.5,10),(52.1+g,42,57,10),
                (57,43,57,10),(66,54,57,10)]
    if not (corner or diag):
        tools=[band(p,n,10.6+m.timber.gap)+[under(seat(0,49.5))]]
    if corner or diag:
        # A second crossing at the column (inboard of the outer return).
        tools=list(tools)+three_way(l,seat(0,42),corner_basis(p),(10.,10.,10.))[2 if diag else 0 if side else 1]
    m.timber.skin('shuatou',seat(0,0),n,[(x*k,b,h,w) for x,b,h,w in coords],m.timber.radius,tools=tools)

def small_sets(m,l,single):
    for x,z in l.outer:
        p=l.center(x,z)
        if single and (z!=l.D or x!=l.x[l.n//2+1]):continue
        corner=abs(x)==l.A and abs(z)==l.D
        dou(m,p,X if abs(z)==l.D else Z,big=1,wide=11. if corner else 10.,
            diag=(-1 if x*z>0 else 1) if corner else 0,post=True)
        if abs(x)==l.A and abs(z)==l.D:
            n=unit((x/l.A,0,z/l.D))
            small_projection(m,l,p,n,roof.cross(Y,n),diag=True)
    for n,t,d,g in l.lines:
        def pos(x):
            a,_,b=pt((0,0,0),n,d,t,x)
            return l.center(a,b)
        for x in g:
            if single and (n!=Z or x!=l.x[l.n//2+1]):continue
            small_projection(m,l,pos(x),n,t,corner=x in (g[0],g[-1]))
            if n[2] and x not in (g[0],g[-1]) and (single or l.o['pick']==7 or
                    (l.o['pick']==0 and not l.o['showframe'])):
                # Crop at the back for an isolated set. The assembled hall
                # owns the continuous timber in the frame layer only.
                if n[2]>0:eave_beam(m,l,x,sample=True)
                else:eave_beam(m,l,x,sample=-1)
            if not single or n==Z:
                # A small camel's-hump strut over the second architrave.
                q=ma(pos(x),Y,70)
                dh=l.top(l.D)-l.base-70-16-8
                corner=x in (g[0],g[-1])
                cuts=through_pair(l,q,(X,Z),12.,dh)[0 if t[0] else 1] if corner else ()
                hump(m,q,t,51,dh,cuts)
                if not corner or n[2]:
                    dou(m,ma(q,Y,dh),t,w=21,deep=20,seat=8,wide=16.,other=16. if corner else 0.)
        if single:
            if n==Z:
                p=pos(l.x[l.n//2+1])
                for y,h in [(60.5,19)]:
                    bar(m,'fang',ma(p,Y,y),t,-48,48,10.5,h)
            continue
        for x,u in zip(g,g[1:]):
            stages=((0,39.5,15),(0,60.5,19))
            for dist,y,h in stages:
                a,b=[pt(pos(v),n,dist,Y,y) for v in (x,u)]
                if x==g[0]:a=ma(a,t,-dist-4)
                if u==g[-1]:b=ma(b,t,dist+4)
                # First tie is carved in relief. Recess the core behind the
                # 10-fen face, carry it past BOTH tapered tips, and stop clear
                # of the lap. Its back meets the tie above at height 51.
                if y==39.5:
                    length=roof.dot(sub(b,a),t)
                    s=((10. if n[0] else 11.)+m.timber.gap)*.5/length
                    # Back of the second jump now replaces the end of the rail.
                    reach=rear_stop(bool(t[0]))+4.
                    a,b=ma(lerp(a,b,reach/length if x==g[0] else s),Y,2.1),ma(lerp(b,a,reach/length if u==g[-1] else s),Y,2.1)
                    # The relief arm occupies the lower 15 fen. Continue
                    # only the thin upper part of the backing over it.
                    run=roof.dot(sub(b,a),t)
                    grade=(b[1]-a[1])/run
                    r=57.+m.timber.gap*.5
                    first=x!=g[0]
                    last=u!=g[-1]
                    dx=r-s*length
                    pts=[(0.,first)]
                    if first:pts.extend([(dx,True),(dx+.14,False)])
                    if last:pts.extend([(run-dx-.14,False),(run-dx,True)])
                    pts.append((run,last))
                    edge=roof.dot(a,t)-x
                    ends=[(0.,pos(x)[1]-l.base)] if not first else []
                    if not last:ends.append((u-x,pos(u)[1]-l.base))
                    for loc,_ in ends:
                        for threshold in (65.,73.):
                            dx=loc-edge+(threshold if loc==0. else -threshold)
                            if 0.<dx<run:pts.append((dx,False))
                    def cap(v):
                        return l.base+51.-a[1]+sum((2.+rise)*clamp((73.-abs(v+edge-end))/8.,0.,1.)
                                                    for end,rise in ends)
                    m.timber.skin('fang',a,t,[(v,47.+l.base-a[1] if raised else v*grade-9.4,
                                               cap(v),8.8) for v,raised in sorted(pts)],m.timber.radius)
                else:
                    head_tie(m,l,pos(x),pos(u),t,x==g[0],u==g[-1])

def bracket_sets(m,l,view):
    if not l.fo:
        small_sets(m,l,view==3)
        return
    l.eaves.outer(m,view)
    if view in (3,12,14):return
    inner_ring(m,l)

def hump(m,p,t,length,h,tools=()):
    profile=[(-1,.21),(-.87,.25),(-.76,.36),(-.59,.76),(-.51,.87),(-.43,1),
             (.43,1),(.51,.87),(.59,.76),(.76,.36),(.87,.25),(1,.21)]
    m.timber.skin('tuofeng',p,t,[(x*length*.5,0.,k*h,12.) for x,k in profile],m.timber.radius,tools=tools)

def moon(m,p,t,span,top,h,w,key):
    # top is the back datum. Changing the shoulder does not move the upper load.
    m.timber.girder(key,p,t,span,h,w,top-h)

def truss(m,l,x):
    f=l.fo
    d=l.D
    # Upper framework under the ridge.
    z=d/(4 if f else 2)
    hi=l.top(z)-16.
    peak=l.top(0)-12.
    carries_ridge=abs(x)<=l.ridge+.001
    if carries_ridge:
        ph,pw=(18.,16.) if f else (350/16.5,250/16.5)
        brace_frame(m,l,x,z,hi,peak,ph,pw)
    if not f:
        seat,level=frame_backs(m,l,x,z,hi,ph)
        for s in (-1,1):
            p=(x,seat,z*s)
            crossarm(m,ma(p,Y,level+11),X,66,'pengjie')
            brace_at_end(m,l,x,s,seat,d-54.,z,hi,ph)
        return
    # Inner and outer aisles. Two independent visible and concealed frames.
    inn=l.z[-2]
    inner_girder(m,l,x,inn)
    for s in (-1,1):
        milk_beam(m,l,x,s*inn,mul(Z,s),d-inn)
    outer=l.top(d)-26
    inner=min(l.top(inn),l.clearance(x,0))-27
    grass_supports(m,l,x,outer,inner,hi,carries_ridge)

def frame(m,l):
    for x in l.x[1:-1]:truss(m,l,x)
    if l.fo:
        for z in (-l.z[-2],l.z[-2]):transverse_tie(m,l,z)
        inner_ceiling(m,l)
        for s in (-1.,1.):hip_end(m,l,s)
    else:
        for s in (-1.,1.):gable_end_frame(m,l,s)
        segmented_eaves(m,l)
    return_purlins(m,l)

class TangFace(roof.Face):
    def __init__(self,r,i):
        super().__init__(r,i)
        # Per-face station values are shared by all tile profiles in one cook.
        self.stations_cache={}
    def point(self,s,x,z=0):
        r=self.r
        l=r.plan
        row=self.stations_cache.get(s)
        if row is None:
            ss=s/l.u
            d=r.A+r.E-r.setback(s) if self.side else r.S-s
            row=(ss,d,self.width(s)/l.u,l.top(l.S-ss)+l.bed)
            self.stations_cache[s]=row
        ss,d,w,bed=row
        y=bed+l.wing(ss,x/l.u,w,self.side)
        return pt((0,y*l.u+z,0),self.n,d,self.t,x)
    def limit(self,x):
        # Invert the two straight plan runs directly. Stops at the ridge
        # are exact even with a short ridge on a deep three-bay hall.
        r,l=self.r,self.r.plan
        if x<=self.width(self.end):return self.end
        if self.side or not l.fo or x>=r.A:return max(0.,self.W-x)
        return min(self.end,r.E+(r.A-x)*l.D/(l.A-l.ridge))
    def edge_beds(self):
        # A strip of bedding closes the sawtooth between tile ends under
        # each hip. Its lower arris shares the actual lifted deck datum.
        u=self.r.plan.u
        stop=self.end if self.width(self.end)>.01 else self.end-.001
        for sign in (-1,1):
            rings=[]
            for s in self.stations(stop,.135):
                w=self.width(s)
                span=min(w,1.12*self.r.t)
                inside=w-span
                x,y=sorted((sign*w,sign*inside),reverse=True)
                cap=min(7.8*u,.62*span)
                edge=[(x,-.25),(y,-.25),(y,.34),(sign*(w-cap),1.85),(x,1.85)] if sign==1 else [
                      (x,-.25),(y,-.25),(y,1.85),(sign*(w-cap),1.85),(x,.34)]
                rings.append([self.point(s,a,b*u) for a,b in edge])
            self.m.skin('hipbed',rings)
    def roundel(self,p,d,u,v,w):
        # Plain unfigured whorl with raised concentric bands.
        m=self.m
        r=.394*w
        n=20 if self.r.fine else 12
        m.turn('disc',p,d,[(-.079,r*.88),(-.038,r),(.001,r),(.008,r*.88),(-.001,r*.8)],n)
        if self.r.fine:
            m.turn('hub',p,d,[(0,r*.57),(.005,r*.56),(.006,r*.42),(.002,r*.34),(.01,r*.27)],n)
    def drop(self,*args):
        pass
    def deckwood(self):
        l,m,u=self.r.plan,self.m,self.r.plan.u
        if l.fo and l.o['pick'] in (13,15):
            l.eaves.sticks(self,l.o['pick']==13)
            return
        stop=self.end if self.width(self.end)>.01 else self.end-.001
        rows=sorted(set([stop*t for t in seq(17)]+[v*u for v in l.dx if 0<v*u<stop-.001]))
        if l.fo:
            transition=(l.dx[1]+3)*u
            rows=sorted(set(rows+[transition]))
        rings=[]
        n=max(20,ceil(self.W/.195))
        for s in rows:
            row=[self.point(s,self.width(s)*(2*t-1),-.25*u) for t in seq(n)]
            # Take the deck down to the crowns of the rafters. The eave
            # courses have a separate, thin underside above the round sticks.
            depth=(3.4 if s<=transition else 3.75) if l.fo else 3.05
            rings.append(row+[ma(p,Y,-depth*u) for p in reversed(row)])
        m.skin('boards',rings)
        for key,y,d,h,b in [('fascia',-4,1,5,6),('fascia_bead',-1.6,-1,2,4)]:
            rings=[]
            for t in seq(n):
                rings.append([self.point(d*u+a,self.width(d*u+a)*(2*t-1),y*u+k)
                              for a,k in box(b*.5*u,h*.5*u,.29*u)])
            m.skin(key,rings)
        if l.fo:
            l.eaves.boarding(self)
            l.eaves.sticks(self)
            return
        # Allow daylight between adjacent round rafters, including the narrowest tile pitch.
        k=max(5,round(self.W/l.pitch))
        for j in range(-k+1,k):
            x=j*(self.W-2*u)/k
            end=self.limit(abs(x)+8*sqrt(2)*u)
            if end<12*u:continue
            station=sorted(set([4.*u,end]+[t for t in rows if 5.*u<t<end-u]))
            path=[self.point(s,x,-8.65*u) for s in station]
            cs=roof.circle(8 if self.r.fast else 12)
            m.skin('rafters',[[pt(p,self.t,-a*5.35*u,Y,b*5.35*u) for a,b in cs] for p in path])
            d=unit(sub(path[0],path[1]))
            m.turn('cut',path[0],d,[(-u,5.3*u),(.51*u,5.3*u),(.72*u,4.9*u)],12)
        if not self.side:
            for sign in (-1,1):
                path=[self.edge(s,sign,-12*u) for s in rows if s<self.r.L-.002]
                path.append(self.edge(self.r.L,sign,-12*u))
                m.sweep('cornerbeam',path,box(8*u,10*u,.68*u))
                m.sweep('hipboard',[ma(v,Y,8*u) for v in path],box(9.3*u,4*u,.57*u))

class Canopy(roof.Roof):
    def __init__(self,l):
        self.plan=l
        u=l.u
        opts=dict(roof.defaults(),roof=0 if l.fo else 1,width=2*l.A*u,depth=2*l.D*u,overhang=l.E*u,
                  inset=l.gable*u,quality=l.o['quality'],push=0.,pitch=l.pitch,length=14.7*u,
                  ends=True,ornaments=False,wingspan=(l.E+250)*u)
        super().__init__(opts)
        self.D=l.D*u
        self.S=l.S*u
        self.L=self.S if l.fo else (l.E+l.gable)*u
        self.wing=self.L
        self.faces=[TangFace(self,i) for i in range(4)]
    def setback(self,s):
        return self.plan.u*self.plan.side_run(s/self.plan.u)
    def layer(self,m,layer):
        l=self.plan
        self.m=m
        for f in self.faces:
            f.m=m
            if layer=='rafters':f.deckwood()
            if layer=='tiles':
                if self.fast:
                    n=32
                    stop=f.end if f.width(f.end)>.01 else f.end-.001
                    rings=[]
                    for s in f.stations(stop,.32):
                        row=[f.point(s,f.width(s)*(2*t-1),.058) for t in seq(n)]
                        rings.append(row+[ma(p,Y,-.065) for p in reversed(row)])
                    m.skin('pan',rings)
                    k=round(f.W/self.t)
                    for j in range(1-k,k):
                        x=f.W*j/k
                        end=f.limit(abs(x))
                        m.tube('cover',[f.point(end*t,x,.056) for t in seq(11)],(.20 if self.plan.fo else .32)*self.t,5)
                elif l.fo:l.eaves.tiles(f)
                else:f.tiling()
        if layer=='ridges':self.ridges()
    def ridges(self):
        m,l=self.m,self.plan
        u=l.u
        for f in self.faces:f.edge_beds()
        def line(path,main):
            if main:
                # Upper ridge courses rise towards the finials. Cut the foot
                # down to both slopes so this rise cannot open a slot.
                rings=[]
                for x,y,_ in path:
                    edge=self.faces[0].point(self.S-12.5*u,x,-.25*u)[1]
                    crown=self.faces[0].point(self.S,x,-.25*u)[1]
                    top=y+9.5*u
                    rings.append([(x,h,z*u) for z,h in ((12.5,edge),(0,crown),(-12.5,edge),
                                  (-12.5,top-.65*u),(-11.85,top),(11.85,top),(12.5,top-.65*u))])
                m.skin('bed',rings)
            for key,w,y,h in ([('course',19,14,9),('lip',23,20,3),('cap',16,24,6)]
                               if main else [('bed',19,5,7),('course',13,10,6),('cap',15,14,4)]):
                m.sweep(key,[ma(p,Y,y*u) for p in path],box(w*u/2,h*u/2,.7*u),plumb=True)
            for a,b in zip(path,path[1:]):
                c=(27 if main else 16)*u
                r=(5.1 if main else 4.25)*u
                m.tube('armroll',[ma(a,Y,c),ma(b,Y,c)],r,10,[1.10,.96])
                if not self.fast:
                    d=unit(sub(b,a))
                    m.turn('seam',ma(a,Y,c),d,[(-.38*u,1.07*r),(0,1.17*r),(.95*u,1.15*r)],10)
        def peak(x):
            return (x*u,(l.eave+l.lift+l.bed+5*(x/l.ridge)**4)*u,0)
        line([peak((2*t-1)*l.ridge) for t in seq(ceil(l.ridge*.16))],True)
        for f in self.faces[::2]:
            for sign in (1,-1):
                path=[f.edge(self.L*t,sign) for t in seq(ceil(self.L/(u*12)))]
                line(path,False)
                if not l.fo:
                    path=[f.edge(self.L+(self.S-self.L)*t,sign) for t in seq(22)]
                    line(path,False)
                    m.sweep('barge',[ma(p,Y,-9*u) for p in path],box(4.*u,10.*u,.49*u))
                    m.sweep('bargecap',[ma(p,Y,-3*u) for p in path],box(6*u,3*u,.38*u))
        for sign in (-1,1):
            if not l.fo:self.gable_end(sign)
            if l.o['fin']:self.chi(peak(l.ridge*sign),sign)
    def gable_end(self,s):
        l,m,u=self.plan,self.m,self.plan.u
        z=l.D-l.gable
        x=(l.ridge-7)*s
        e=l.top(z)
        # Recessed boarded tympanum follows the exact rake of the roof.
        k=ceil(2*z/18)
        for j in range(k):
            a,b=z*(2*j/k-1),z*(2*(j+1)/k-1)
            high=l.top(max(abs(a),abs(b)))+2
            m.beam('gable',(x*u,(e-6)*u,(a+b)*.5*u),(x*u,high*u,(a+b)*.5*u),
                   5*u,(b-a+.22)*u,.3*u,up=Z)
        m.beam('gabletie',(x*u,e*u,-z*u),(x*u,e*u,z*u),10*u,11*u,.47*u)
        for j in range(-2,3):
            d=j*z/3
            m.beam('gablepost',((x+3*s)*u,e*u,d*u),((x+3*s)*u,l.top(d)*u,d*u),7*u,9*u,.4*u)
        for j in (1,-1):
            m.beam('brace',((x+4*s)*u,e*u,.62*j*z*u),((x+4*s)*u,(l.top(0)-7)*u,0),7*u,7*u,.38*u)
    def chi(self,p,s):
        # Abstract swept tails only. No heads, gilding or figurative ridge ornaments.
        m=self.m
        u=self.plan.u*(1.14 if self.plan.fo else 1.)
        rows=[(7,9,23,14),(12,22,24,15),(16,33,20,12),(16,46,15,9),
              (12,57,11,6),(5,66,8,5),(-3,71,5,3),(-10,74,1.5,1.2)]
        m.skin('chi',[[pt(ma(p,Y,y*u),X,(x*s+a*w)*u,Z,-b*v*u) for a,b in roof.circle(18)] for x,y,w,v in rows])
        for i in (1,-1):
            for k in (-.63,-.18,.26,.64):
                path=[pt(ma(p,Y,y*u),X,s*(x+k*w)*u,Z,i*v*sqrt(1-k*k)*u) for x,y,w,v in rows[1:-1]]
                m.tube('rib',path,1.24*u,7,[1,1,1,.92,.75,.48])

def look(section,key,plain=False):
    if plain:return 'Clay',(.62,.57,.49)
    if section=='base':return 'Stone',(.48,.416,.342) if key!='wall' else (.34,.304,.275)
    if section=='walls':
        if key=='iron':return 'Brass',(.055,.041,.033)
        if key=='eyewall':return 'Clay',(.534,.39,.239)
        if key=='earth':return 'Clay',(.487,.269,.139)
    if section=='tiles' or section=='ridges' and key not in ('gable','barge','bargecap','brace','gablepost','gabletie'):
        return 'Tile',{'pan':(.095,.096,.092),'cover':(.127,.125,.118),'disc':(.144,.134,.117),
                       'seam':(.18,.161,.145),'cap':(.163,.151,.136),'lip':(.187,.177,.162),
                       'doublelip':(.26,.213,.157),'lipcord':(.34,.291,.239),'bed':(.215,.198,.184),'hipbed':(.074,.068,.059)}.get(key,(.109,.101,.088))
    shades={'inmud':(.219,.093,.036),'indiagonal':(.29,.126,.044),'inarm':(.261,.106,.04),
            'inside4':(.252,.105,.045),'inwall':(.196,.071,.026),'indou':(.30,.127,.053),
            'inling':(.265,.115,.042),'infill':(.235,.088,.033),'inrail':(.16,.053,.019),
            'endbeam':(.233,.094,.034),'hipfu':(.237,.092,.036),'taiping':(.209,.074,.027),
            'endfoot':(.284,.125,.049),'endhump':(.27,.112,.043),'dingfu':(.255,.099,.033),
            'chashou':(.249,.105,.043),'zuoxie':(.50,.24,.081),'anxie':(.44,.217,.068),
            'jiaobei':(.258,.114,.046),'tuofeng':(.255,.105,.036),'posttenon':(.245,.095,.036),'doushuan':(.44,.217,.068),'returnling':(.25,.097,.039),
            'pillar':(.172,.056,.023),'tie':(.158,.058,.026),'boards':(.21,.080,.034),
            'boards2':(.188,.065,.024),'panel':(.216,.077,.035),'slats':(.13,.052,.025),
            'cut':(.335,.166,.073),'boardseam':(.229,.116,.061),'wingstick':(.171,.075,.034),'cornerbeam':(.155,.059,.024),'sonhip':(.242,.104,.044),'youang':(.263,.099,.037),'cornerang':(.189,.063,.025),'baoping':(.31,.123,.05),'pingpan':(.31,.13,.052),'yuanyang':(.247,.099,.045),'returnarm':(.186,.071,.024),'bearing':(.151,.057,.026),'rafters':(.127,.051,.022),'fascia':(.207,.092,.053),
            'ling':(.25,.097,.039),'ang':(.179,.055,.023),'sandou':(.289,.119,.055),
            'douear':(.297,.13,.062),'ludou':(.27,.101,.035),'gable':(.373,.19,.095),
            'coffers':(.268,.118,.05),'barge':(.182,.067,.029)}
    return 'Wood',shades.get(key,(.213,.084,.034) if section!='frame' else (.189,.073,.028))

def frame_study(l,pick):
    # Lift only members generated by the production cutters. For post
    # specimens the remote run is shortened past the working surface.
    stock=roof.Mesh()
    wood=Timber(stock,l)
    j=l.n//2+1
    x=l.x[j]
    if pick>=39:
        a,b=l.x[-2],l.z[-2]
        if pick==39:inner_set(stock,l,x,b,regular=True)
        if pick==40:inner_set(stock,l,a,0.)
        if pick==41:inner_set(stock,l,a,b)
        if pick==42:inner_set(stock,l,0.,b,mul(Z,-1))
        if pick==43:
            for col in l.x[-(3 if l.n>=5 else 2):-1]:truss(stock,l,col)
            hip_end(stock,l,1.)
        if pick==44:gable_end_frame(stock,l,1.)
    elif pick in (29,36):
        small_sets(stock,l,True)
    elif pick==37:
        small_sets(stock,l,True)
        segmented_eaves(stock,l,x)
    elif pick==38:
        inner=min(l.top(l.z[-2]),l.clearance(x,0))-27.
        grass_supports(stock,l,x,l.top(l.D)-26.,inner,l.top(l.D*.25)-16.,True,study=True)
    elif pick==30:
        for i in (j-2,j-1):
            a,b=[l.center(u,l.D) for u in l.x[i:i+2]]
            head_tie(stock,l,a,b,X,i==0,i+1==l.n)
            frame_mark(stock,30,0 if i==j-2 else 1)
    elif pick in (32,33):
        if pick==33:x=l.A
        focus=l.center(x,l.D)
        beds,runs=tie_layout(l)
        shaft(stock,l,x,l.D,True,beds)
        frame_mark(stock,pick,0)
        for run in runs:rail_between(stock,run,focus,pick)
    else:truss(stock,l,x)
    m=roof.Mesh()
    w=Timber(m,l)
    ids={}
    step=l.o['framegap']
    for name,a,b,d in wood.members:
        if pick not in d.get('study',{}):continue
        layer,v=d['study'][pick]
        start=len(m.points)
        for i in range(a,b):
            ids[i]=len(m.points)
            m.points.append(ma(stock.points[i],v,layer*step))
            if i in stock.grain:m.grain[ids[i]]=stock.grain[i]
        w.members.append((name,start,len(m.points),dict(d,motion=mul(v,layer))))
        w.cuts+=d.get('cuts',0)
        w.wedges+=int(name=='anxie')
        w.feet+=int(name=='chashou')
        w.scarfs+=int(pick==37 and layer==.68)
        w.stands+=int(pick==38 and name=="shortpost")
        w.mantises+=int(pick==30 and layer==0)
        w.silvers+=int(pick in (29,36) and name=='sichuan')
        w.heads+=int(pick in (29,36) and name=='sichuan')
        w.beams+=int(name in ('sichuan','pingliang'))
        w.arms+=int(name=='huagong')
        if d.get('kind') in w.slots:
            w.slots[d['kind']]+=1
            w.slots['tab']+=int(d.get('tab',False))
    for name,faces in stock.groups.items():
        for f in faces:
            if f[0] in ids:m.groups[name].append(tuple(ids[i] for i in f))
    assert m.points,pick
    return m

def timber_study(l,pick):
    if pick>=29:return frame_study(l,pick)
    # Keep the original vertices, attributes and world coordinates for every study.
    # Only the optional exploded views translate assembled pieces.
    if not l.fo and pick==27:pick=24
    if l.fo and pick==28:pick=27
    stock=roof.Mesh()
    wood=Timber(stock,l)
    if pick in (19,20):truss(stock,l,l.x[l.n//2+1])
    elif pick==25:
        shaft(stock,l,l.x[l.n//2+1],l.D,True)
        bracket_sets(stock,l,3)
    elif pick in (21,22,23,24,26,27):
        if l.fo:l.eaves.outer(stock,12)
        else:small_sets(stock,l,False)
    else:bracket_sets(stock,l,3)
    m=roof.Mesh()
    result=Timber(m,l)
    step=l.o['jointlift' if pick>=22 else 'spread']
    take={}
    anchor=l.center(l.x[l.n//2+1],l.D)
    turn=l.center(l.A,l.D)
    def joint_layer(role,d):
        p=d.get('origin',d.get('bottom'))
        x,h,z=sub(p,turn)
        v=d.get('axis',X)
        along=0 if v[0] else 1
        if pick==25:
            return {'pillar':0,'ludou':1}.get(role)
        if pick==28:
            if abs(p[2]-anchor[2]-l.J)<.25:
                if role=='ling':return 0
                if role=='doushuan':return .5
                if role=='sandou' and d.get('dowel'):return 1
            return
        if pick==27:
            if role=='caofuhip':return 3.
            if role=='youang':return 2.
            if role=='cornerang':return float(d['level'])
            return
        if max(abs(x),abs(z))>50.:return
        axis=abs(x)+abs(z)<.01
        foot=12. if l.fo else 11.
        if pick in (22,23,26):
            first=pick!=23
            if first and role=='ludou' and axis:return 0
            if role=='sandou' and abs(h-foot-15.)<.01 and pick!=22:
                return 4 if pick==26 else 0
            if axis and role in ('cornercross','huagong','diagonal'):
                second=h>foot+10.
                if pick!=26 and second==first:return
                return (5 if second and pick==26 else 1)+(2 if role=='diagonal' else along)
        if pick==24:
            if role=='pingpan' and h<55. and x>46. and z>46.:return 0
            if l.fo:
                if role=='cornerang' and d['level']==0:return 1
                if role=='yuanyang':return 2+along
            else:
                if role=='returnling':return 1+along
                if role=='shuatou' and abs(v[0]*v[2])>.49:return 3
    def layer(role,bounds):
        x,y,z=bounds
        if pick==21:
            return 0 if role=='ludou' and x>l.A-1. and z>l.D-1. else None
        if pick in (16,17):
            if role=='ludou':return 0
            if pick==17:
                if role=='nidao':return 1
                if role=='huagong' and y<anchor[1]+29:return 2
        if pick==18:
            if role=='doushuan' and abs(z-anchor[2]-l.J)<.25:return 2
            if role in ('ling','shuatou','timu'):return {'ling':2,'shuatou':1,'timu':4}[role]
            if abs(z-anchor[2]-l.J)<.25:
                if role=='jiaohu' or role=='sandou' and y<anchor[1]+53:return 0
                if role=='sandou':return 3
        if pick==19 and role==('mingfu' if l.fo else 'sichuan'):return 0
        if pick==20 and role=='pingliang':return 0
    for role,a,b,d in wood.members:
        if pick>=22:index=joint_layer(role,d)
        else:
            pts=stock.points[a:b]
            center=[(min(values)+max(values))*.5 for values in zip(*pts)]
            index=layer(role,center)
        if index is None:continue
        for i in range(a,b):
            j=len(m.points)
            take[i]=j
            m.points.append(ma(stock.points[i],Y,index*step))
            if i in stock.grain:m.grain[j]=stock.grain[i]
        result.members.append((role,len(m.points)-(b-a),len(m.points),d))
        result.cuts+=d.get('cuts',0)
        if 'kind' in d:
            result.sockets+=int(d['dowel'] or d['post'] and bool(l.o['spigot']))
            if d['kind'] in result.slots:result.slots[d['kind']]+=1
            result.slots['tab']+=int(d['tab'])
        elif pick in (19,20):result.beams+=1
        elif role=='doushuan':result.pins+=1
        elif role=='caofuhip':result.beams+=1
        elif role not in ('shuatou','pillar','youang','cornerang'):
            result.arms+=1
            result.laps+=int(role in ('huagong','nidao','ling'))
    for role,polys in stock.groups.items():
        for face in polys:
            if face[0] in take:m.groups[role].append(tuple(take[i] for i in face))
    assert m.points,pick
    return m

def generate(o):
    l=Layout(o)
    canopy=Canopy(l)
    pick=o['pick']
    if pick>=16:
        if l.fo and pick in (29,30,34,35,36,37,44):
            # Explicitly labelled NC-only details. Never silently install
            # those historical choices on the concealed FO frame.
            l=Layout(dict(o,model=0))
        if not l.fo and 38<=pick<=43:l=Layout(dict(o,model=1))
        m=timber_study(l,pick)
        section='frame' if pick in (19,20,31,34,35,37,38,43,44) else 'posts' if pick in (32,33) else 'sets'
        m.points=[mul(v,l.scale) for v in m.points]
        return [(section,m)],dict(l.info(),tang_tiles=0,tang_sections=section,**m.timber.totals())
    special={12:['sets'],13:['rafters'],14:['sets'],15:['posts','sets','frame','rafters']}
    if not l.fo and pick>=12:pick=3 if pick in (12,14) else 9 if pick==13 else 1
    chosen=special[pick] if pick>=12 else ([k for k in LAYERS if o['show'+k]] if not pick else
            [['posts','sets','frame'],['sets','frame'],['sets']][pick-1] if pick<=3 else [LAYERS[pick-4]])
    parts=[]
    counters={}
    for section in chosen:
        m=roof.Mesh()
        if section in LAYERS[5:]:
            canopy.layer(m,section)
            factor=l.scale/l.u
        else:
            if section in ('sets','frame','posts'):Timber(m,l)
            if section=='sets':bracket_sets(m,l,pick)
            else:dict(base=stonework,posts=columns,walls=enclosure,frame=frame)[section](m,l)
            factor=l.scale
        if hasattr(m,'timber'):
            for k,v in m.timber.totals().items():counters[k]=counters.get(k,0)+v
        if factor!=1.:m.points=[mul(p,factor) for p in m.points]
        parts.append((section,m))
    detail=dict(l.info(),**counters)
    if l.fo:detail.update(l.eaves.info())
    return parts,dict(detail,tang_tiles=canopy.tiles,tang_sections=','.join(chosen))
