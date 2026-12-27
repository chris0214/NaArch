"""Common Qing timber datums. Build in a fixed working unit, then convert once to metres.
In the archive layout the doukou is a *derived scale handle*, not a survey claim.
"""
from math import sqrt,ceil,pi,isfinite
from types import SimpleNamespace
import json
if 'SouthRoof' not in globals():
    import roof,qingfit
    from survey import Grid,defaults,SHAKU,PACES
    from study import look
    from roof_study import SouthRoof
    from joinery import columns,block,screen,frame,ceiling,camel,ridge_joinery
    from polychrome import knee_pair
    from brackets import cornice
    from court import stonework
# Keep this independent of study.defaults() once the new interface is installed.
QBASE=defaults()
U=QBASE['postd']/6.
PART_NAMES=('court','columns','frame','brackets','enclosure','ceiling','timber','tiles')
PART_LABELS=('台明与踏步','柱网','梁架与檩条','斗栱、额枋与雀替','门窗、墙身与五金','井口天花','椽架与翼角','屋面与脊饰')
QPARAMS=[
 ('组合与输出',[
    ('outputmode','输出内容',0,('按下方开关组合','只传尺度和参数',*PART_LABELS)),
    ('locals','接线后单独调装饰与开门',False),
    ('quality','生成精度',1,('推敲体量','标准','精细')),
    ('plain','素模检查',False),('unwrap','平铺 UV',True),
    *[('show_'+k,t,True,'{ outputmode != 0 }') for k,t in zip(PART_NAMES,PART_LABELS)]
 ]),
 ('斗口与柱网',[
    ('scheme','柱网方案',0,('三开间','五开间','七开间','乾清门 · 调查比例样板')),
    ('kou','斗口宽（毫米）',84.,54.,110.),
    ('form','屋顶形式',1,('庑殿','歇山','四角攒尖'),'{ scheme == 3 }'),
    ('central','明间（攒档）',6,5,8,'{ scheme == 3 }'),
    ('adjacent','次间（攒档）',5,5,7,'{ scheme == 3 } { scheme == 0 } { form == 2 }'),
    ('edge','两端梢间（攒档）',5,4,6,'{ scheme == 3 }'),
    ('innerdepth','中部进深（攒档）',7,6,9,'{ scheme == 3 } { form == 2 }'),
    ('veranda','每侧廊深（攒档）',2,2,3,'{ scheme == 3 } { form == 2 }'),
    ('heightkou','枋下净高（斗口）',49.,43.,58.,'{ scheme == 3 }'),
    ('basekou','台明高（斗口）',9.,0.,18.,'{ scheme == 3 }'),
    ('setkou','坐斗底至檩下（斗口）',8.,7.,10.,'{ scheme == 3 }'),
    ('projection','出檐（斗口）',21.,17.,27.,'{ scheme == 3 }'),
    ('risegain','举架倍率',1.,.92,1.12,'{ scheme == 3 }'),
    ('liftkou','翼角起翘（斗口）',5.2,3.2,8.,'{ scheme == 3 }'),
    ('setback','歇山收山（斗口）',10.,6.,14.,'{ scheme == 3 } { form != 1 }')
 ]),
 ('围护与彩画',[
    ('frontage','正面装修',0,('当心开门','中三间开门','全排槛窗','每间开门','敞开'),'{ scheme == 3 }'),
    ('backside','背面装修',0,('封墙','与正面相同','敞开'),'{ scheme == 3 }'),
    ('flanks','两山装修',0,('封墙','槛窗','敞开'),'{ scheme == 3 }'),
    ('paint','梁枋彩画',2,('仅底色','金线分区','云纹与退晕')),
    ('headpaint','椽头彩画',True),
    ('kneecarve','雀替卷草',True),
    ('ridgecloud','脊下云纹',True),
    ('tilecolour','瓦色',0,('黄琉璃','青灰瓦','绿琉璃')),
    ('roofpitch','瓦垄间距（斗口）',3.38,2.96,3.8,'{ scheme == 3 }'),
    ('rafterstep','椽心间距（斗口）',3.,2.85,3.45,'{ scheme == 3 }'),
    ('well','井口目标间距（斗口）',6.72,5.8,8.5)
 ]),
 *[(title,[row for row in controls if row[0]!='module']) for title,controls in qingfit.PARTS]]
QHELP=dict(qingfit.HELP,
    scheme='常规柱网每档十一斗口。四角攒尖始终使用三乘三间方柱网。乾清门使用原调查开间比例和五间三门布局，斗口为柱径除六的换算量。',
    kou='每个斗口的实际宽度，1 米 = 1000 毫米。改变此值会同步缩放各层，包括台明、榫座和五金。乾清门样板基准约 83.838 毫米。',
    outputmode='输入可接另一个本节点。上游选择只传尺度，多个下游分别选单层即可共用柱网。输出层的切换不会改变其他构件的坐标。',
    locals='接入上游后，尺寸与组装形式始终沿用上游。勾选后本节点单独控制门扇角度、五金、彩画和瓦色。未接线时全部参数生效。',
    central='每一档是两攒斗栱的中心距离。五档时两柱之间排四攒平身科。',
    innerdepth='三间大进深组合若比面阔过长，保留廊深，自动收窄中部并在 qing_note 中说明。',
    heightkou='从台面算到大额枋下皮。柱头、平板枋、斗栱、檩、椽及屋面均跟随。',
    setkou='斗栱示意为一跳，檩下空间随此数值改变。檩与上方全部屋面同步升降。',
    basekou='可设为 0 直接落地。隐藏台明只关闭几何，保留统一的台面标高。',
    well='在每个梁间按净距整分。独立版 NaQingFit 的井口参数以米计，此处由斗口换算。')
QDEFAULT={k:v for _,ctrl in QPARAMS for k,_,v,*_ in ctrl}
def qdefaults():return QDEFAULT.copy()
QLOCAL={'openness','finish','studgrid','bolted','paint','headpaint','kneecarve','ridgecloud',
        'lining','soffit','flower','tilecolour'}
def resolve(d,packet=None):
    p=qdefaults()
    p.update(d)
    if packet is None:return p
    try:
        raw=json.loads(packet)
        if raw['schema']!='NaQing/1':raise ValueError
        src=raw['values']
        for k,default in QDEFAULT.items():
            if k.startswith('show_') or k in ('outputmode','locals') or (p['locals'] and k in QLOCAL):continue
            val=src[k]
            if not isinstance(val,(int,float)) or not isfinite(val):raise ValueError
            p[k]=val
    except (KeyError,ValueError,TypeError):
        raise ValueError('请连接清式组合节点，输入中缺少有效的尺度数据。') from None
    return p

def make_plan(p):
    o=dict(QBASE,**{k:v for k,v in p.items() if k in QBASE})
    o.update(pick=0,anchor=0,module=p['well']*U)
    scale=p['kou']/(U*1000.)
    if p['scheme']==3:
        g=Grid(o)
        g.form=1
        g.scale=scale
        g.note='乾清门五间样板，斗口由旧版柱径除六换算'
        g.intervals=PACES
        g.ends=tuple(round((a-b)/.96) for a,b in zip(g.Z,g.Z[1:]))
        return g
    form=p['form']
    n=3 if form==2 else (3,5,7)[p['scheme']]
    mid=p['central']
    left=[p['edge']]+[p['adjacent']]*(n//2-1)
    sections=left+[mid]+left[::-1]
    porch=p['edge'] if form==2 else p['veranda']
    deep=mid if form==2 else min(p['innerdepth'],sum(sections)-2*porch-2)
    if min(sections)<4 or deep<4:raise ValueError('请增加开间或减小廊深。')
    note='每档十一斗口'
    if form==2:note='四角攒尖采用三乘三间方柱网，无水平正脊'
    elif deep!=p['innerdepth']:note='中部进深已收至 %d 档，给正脊预留两档'%deep
    x=[-.5*sum(sections)*11*U]
    for step in sections:x.append(x[-1]+step*11*U)
    # Use mirrored axes, avoiding tiny floating point drift under reflection.
    x=tuple(x[:n//2+1]+[-q for q in reversed(x[:n//2+1])])
    a=x[-1]
    b=mid*5.5*U if form==2 else deep*5.5*U
    if form==2:b=x[2]
    depth=a if form==2 else b+porch*11*U
    z=(depth,b,-b,-depth)
    H=p['heightkou']*U
    o.update(postd=6*U,clearance=H,tieh=6*U,baseh=p['basekou']*U,over=p['projection']*U,
             lift=p['liftkou']*U,inset=p['setback']*U if form==1 else depth,
             pitch=p['roofpitch']*U,rafter=p['rafterstep']*U,aisle=depth-b,deep=2*depth,
             middle=mid*11*U,lastbay=sections[0]*11*U,nextbay=sections[1]*11*U,
             wing=min(4.54,depth*.79),kneelen=min(1.12,.26*min(sections)*11*U))
    # Datum order: post -> main tie -> plate -> set -> first purlin -> eave.
    # .140, .164 and .495 are the corresponding sections of the existing joinery
    # in working coordinates. They scale by exactly the same factor as everything else.
    first=H+o['tieh']+.14+p['setkou']*U+.164
    o['eaves']=first+.495+.056-.325*o['over']
    slopes=tuple(p['risegain']*f for f in (.50,.65,.75,.90))
    runs=(depth-b,b*.362,b*.333,b*.305)
    o['ridge']=first+.495+sum(v*l for v,l in zip(slopes,runs))+.36*o['pitch']+.424*1.35*1.17
    posts=[(i,j) for i in range(n+1) for j in range(4)]
    return SimpleNamespace(o=o,X=x,Z=z,A=a,D=depth,front_steps=sections,east_steps=(porch,deep,porch),
        intervals=sections,ends=(porch,deep,porch),posts=posts,inner={(i,j) for i in range(1,n) for j in (1,2)},
        base=o['baseh'],form=form,scale=scale,throw=3*U,rush=.158*o['rush']/sqrt(2.),
        slopes=slopes,door_z=depth,note=note)

def q_cornice(g,r):
    m=roof.Mesh()
    for side in (-1,1):
        cornice(m,g,r,roof.mul(roof.Z,side),roof.mul(roof.X,side),g.X)
        cornice(m,g,r,roof.mul(roof.X,side),roof.mul(roof.Z,-side),tuple(reversed(g.Z)))
        for i,(l,u) in enumerate(zip(g.X,g.X[1:])):
            if hasattr(g,'inner') or 0<i<len(g.X)-2:knee_pair(m,g,r,side,l,u)
    return m

def q_frame(g,r):
    if not hasattr(g,'inner'):return frame(g,r,with_cornice=False)
    m=roof.Mesh()
    H=g.o['clearance']
    # Short ties above both colonnades. Upper beams inherit the *same* run
    # and y coordinate arrays as the tiles, common rafters and hip tails.
    for x in g.X[1:-1]:
        for side in (-1,1):
            m.beam('short_beam',(x,H+.247,side*(g.D+.106)),
                   (x,H+.247,side*(g.Z[1]-.113)),.277,.372,.012)
    for side in (-1,1):
        for z in g.Z[1:3]:
            block(m,'return_beam',(side*(g.X[-2]+g.A)/2,H+.247,z),g.A-g.X[-2]+.128,.372,.277)
    def radius(i):
        run=r.stations[i]-r.E
        return g.A-run if not r.gable else g.A-g.o['inset']-.192
    prev=None
    for i in (2,3,4):
        half=radius(i)
        off=r.S-r.stations[i]
        y=r.y_purlin(i)
        # Hip ends draw inward at every level. A gabled end has a fixed verge.
        end=g.A-g.o['aisle'] if i==2 else half
        for sg in (-1,1):
            z=sg*off
            m.tube('purlin',[(-half,y,z),(half,y,z)],.164,24)
            block(m,'under_purlin',(0.,y-.246,z),2*half-.08,.202,.169)
            key='gold_return' if i==2 else 'return_purlin'
            m.tube(key,[(sg*end,y,-off-.060),(sg*end,y,off+.060)],.164,24)
        # Maintain central bents. At the two ends, add a return bent, then
        # support its feet on the previous tier rather than through a slope.
        positions=[x for x in g.X[1:-1] if abs(x)<half-.29]
        for side in (-1,1):
            if all(abs(side*end-x)>.275 for x in positions):positions.append(side*end)
        transferred=False
        for x in positions:
            m.beam('beam',(x,y-.372,-off-.165),(x,y-.372,off+.165),.341,.432,.017)
            if prev:
                z0,y0,old=prev
                adjacent=min(old,key=lambda q:abs(q-x))
                if abs(adjacent-x)>.28 and not transferred:
                    transferred=True
                    # Bridge the retracted beam on a pair of axial ties.
                    for sign in (-1,1):
                        block(m,'transfer_tie',(0.,y0-.372,sign*off),2*max(abs(v) for v in old+positions)+.36,.432,.272)
                for sign in (-1,1):camel(m,x,y0-.156,sign*off,y-.588-y0+.156)
        if i==2:
            for side in (-1,1):
                for sign in (-1,1):
                    bottom=H+.433
                    ledge=y-.588
                    if min(abs(side*end-v) for v in g.X[1:-1])>.275:
                        block(m,'gold_post',(side*end,(bottom+ledge)*.5,sign*off),.281,ledge-bottom,.274)
                    block(m,'gold_pad',(side*end,r.gold_bed()-.035,sign*off),.192,.070,.191,.004)
        prev=off,y,positions
    off,y,positions=prev
    yr=r.y_purlin(5)
    if r.pavilion:
        # A square cap supported between the last two bents. No miniature
        # horizontal main ridge or overlapping ridge ornaments at the apex.
        block(m,'apex_bridge',(0,y-.372,0),2*off+.18,.432,.393)
        h=yr-y+.156+.157
        block(m,'apex_post',(0,y-.156+h*.5,0),.31,h,.31)
        block(m,'apex_cap',(0,yr+.244,0),.59,.174,.59)
    else:
        a=g.A-g.o['inset']
        if yr-y>=.798:
            ridge_joinery(m,g,r,a)
            seat=yr-.9115
        else:
            # A low top run cannot accommodate a second full painted set.
            m.tube('ridge_purlin',[(-a+.165,yr,0.),(a-.165,yr,0.)],.164,24)
            block(m,'ridge_binder',(0,yr-.241,0),2*a-.398,.154,.191)
            seat=yr-.318
        end=a-.312
        if not r.gable:
            block(m,'top_beam',(0.,y-.372,0.),2*max(abs(v) for v in positions)+.26,.432,.342)
        xs=[x for x in positions if abs(x)<end-.37]+[-end,end]
        for x in xs:
            h=seat-(y-.156)
            if h>.035:block(m,'ridge_post',(x,y-.156+.5*h,0),.278,h,.265)
    return m

def q_rafters(g,r):
    m=r.make(True)
    if r.gable:return m
    # Continue the hip behind the lower angle beam. Carry the shortened
    # rafters on both pitches to the same arris up to the cap or ridge.
    for sx in (-1,1):
        for sz in (-1,1):
            cross=roof.unit((sz,0.,-sx))
            start=r.stations[2]+.14
            finish=r.S-(.16 if r.pavilion else .09)
            rings=[]
            for j in range(33):
                s=finish+(start-finish)*j/32.
                p=(sx*(g.A+r.E-s),r.height(s)-.244,sz*(r.S-s))
                rings.append([roof.pt(p,cross,u,roof.Y,v) for u,v in roof.box(r.half_angle,.087,.006)])
            m.skin('upper_hip',rings)
    return m

def q_facade(g,r,p):
    if not hasattr(g,'inner'):return screen(g,r,with_knees=False)
    o=g.o
    m=roof.Mesh()
    def elevation(axis,offset,kind):
        if kind==4:return
        count=len(axis)-1
        for i,(a,b) in enumerate(zip(axis,axis[1:])):
            if kind==5:
                h=o['clearance']
                block(m,'side_wall',((a+b)*.5,h*.5,offset),b-a-o['postd']*.86,h,.294)
                block(m,'kick',((a+b)*.5,.219,offset),b-a-o['postd']*.82,.438,.331)
            elif kind==3 or (kind in (0,1) and abs(i-count//2)<=kind):
                minimum=max(1.12,2.55*o['postd'])+.0001
                ratio=max(o['passage'],minimum/(b-a))
                if ratio>o['passage'] and '门洞' not in g.note:g.note+=' / 窄间门洞已留出安装净宽'
                qingfit.gate(m,r,dict(o,passage=ratio),a,b,offset)
            else:
                pair=b-a<2.5*11*U and o['lights']!=1
                if pair and '双扇' not in g.note:g.note+=' / 两山窄廊改用双扇窗'
                qingfit.window(m,r,dict(o,lights=1) if pair else o,a,b,offset)
    elevation(g.X,g.D,p['frontage'])
    n=len(m.points)
    elevation(g.X,g.D,(5,p['frontage'],4)[p['backside']])
    m.points[n:]=[(-x,y,-z) for x,y,z in m.points[n:]]
    for sign in (-1,1):
        n=len(m.points)
        elevation(tuple(reversed(g.Z)),g.A,(5,2,4)[p['flanks']])
        m.points[n:]=[(sign*z,y,-sign*x) for x,y,z in m.points[n:]]
    return m

def q_base(g):
    if not hasattr(g,'inner'):return stonework(g)
    m=roof.Mesh()
    if g.base<.0001:return m
    h=g.base
    a=g.A+1.35
    b=g.D+1.35
    block(m,'bed',(0,.46*h,0),2*a,.92*h,2*b)
    for dy,dy2,pad in [(0.,.116,.082),(.807,.89,.069),(.89,1.,.133)]:
        block(m,'paving',(0,h*(dy+dy2)/2,0),2*(a+pad),h*(dy2-dy),2*(b+pad))
    n=max(1,ceil(h/.158))
    width=g.o['middle']*.68
    for side in (-1,1):
        for k in range(n):
            y=h*(1.-k/n)
            block(m,'tread',(0,.5*y,side*(b+.133+.164+.328*k)),width,y,.328)
        for sign in (-1,1):
            m.beam('cheek',(sign*(width+.213)*.5,h-.025,side*(b+.13)),
                (sign*(width+.213)*.5,.086,side*(b+.13+n*.328)),.213,.168,.012)
    return m

def q_material(section,key,plain,tint):
    if section=='brackets':section='frame'
    if not plain and key in ('finial','lotus'):return 'Brass',(.63,.295,.054)
    family,tone=look(section,key,plain)
    if not plain and section=='tiles' and tint and family=='Tile':
        y=max(.16,min(1.,tone[0]+.34*tone[1]))
        tone=tuple(v*(.78+.49*y) for v in ((.089,.101,.112) if tint==1 else (.014,.173,.093)))
    return family,tone

def qbuild(p):
    g=make_plan(p)
    r=SouthRoof(g)
    r.fit=qingfit.new_stats()
    # Computed data are scalar so a scale-only output never holds a mesh.
    k=g.scale
    o=g.o
    parts=[]
    mode=p['outputmode']
    recipes=(lambda:q_base(g),lambda:columns(g,r),lambda:q_frame(g,r),lambda:q_cornice(g,r),
             lambda:q_facade(g,r,p),lambda:ceiling(g,r),lambda:q_rafters(g,r),lambda:r.make(False))
    for idx,(section,recipe) in enumerate(zip(PART_NAMES,recipes)):
        if (mode==0 and p['show_'+section]) or mode==idx+2:
            m=recipe()
            if not m.points:continue
            y0=0. if idx==0 else g.base
            m.points=[(x*k,(y+y0)*k,z*k) for x,y,z in m.points]
            parts.append((section,m))
    def metres(vals):return ' '.join('%.6f'%(v*k) for v in vals)
    def height(q):return (q+g.base)*k
    data=dict(qing_contract=json.dumps(dict(schema='NaQing/1',values=p),sort_keys=True,separators=(',',':')),
        qing_note=g.note,qing_scheme=('three','five','seven','qianqing')[0 if g.form==2 else p['scheme']],
        qing_form=('wudian','xieshan','square_zanjian')[g.form],qing_output=' '.join(s for s,_ in parts),
        qing_kou_mm=float(p['kou']),qing_bays=len(g.X)-1,qing_X_m=metres(g.X),qing_Z_m=metres(g.Z),
        qing_steps=' '.join(str(x) for x in g.intervals),qing_width_m=g.A*2*k,qing_depth_m=g.D*2*k,
        qing_axis_count=len(g.posts),qing_base_m=g.base*k,qing_post_d_m=o['postd']*k,
        qing_purlin_offsets_m=metres(r.S-s for s in r.stations[1:]),
        qing_purlin_heights_m=metres(r.y_purlin(i)+g.base for i in range(1,6)),
        qing_tie_bottom_m=height(o['clearance']),qing_tie_h_m=r.tie_height*k,qing_seat_m=height(o['clearance']+r.tie_height+.14),
        qing_set_h_m=(r.y_purlin(1)-.164-o['clearance']-r.tie_height-.14)*k,
        qing_eave_m=height(o['eaves']),qing_projection_m=o['over']*k,
        qing_ridge_len_m=0. if r.pavilion else (g.A-o['inset'])*2*k,
        qing_ridge_m=height(o['ridge']) if not r.pavilion else 0.,
        qing_crown_m=height(r.height(r.S)+.30*r.t+3.92*r.f) if r.pavilion else height(o['ridge']+o['chi']),
        qing_planned_sets=2*(sum(g.intervals)+sum(g.ends)),qing_built_sets=len(r.sets),
        qing_hip_beams=len(r.angles),qing_palette=p['tilecolour'])
    data.update(qingfit.report(r,k))
    return parts,data,g,r

def qcook(sop):
    node=sop.parent()
    local={name:node.evalParm(name) for name in QDEFAULT}
    geo=sop.geometry()
    packet=None
    if node.inputs() and node.inputs()[0] is not None:
        if not geo.findGlobalAttrib('qing_contract'):raise hou.NodeError('输入需要清式组合节点的尺度数据。')
        packet=geo.attribValue('qing_contract')
    try:
        p=resolve(local,packet)
        parts,data,_,_=qbuild(p)
    except ValueError as exc:raise hou.NodeError(str(exc)) from None
    geo.clear()



    def color(section,key,plain):return q_material(section,key,plain,p['tilecolour'])
    emit(geo,parts,data,p,color,'qing_','Qing_')
