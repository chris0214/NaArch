"""Layout adapter for the independent Qing joinery HDA. No site survey required."""
if 'qingfit' not in globals():import qingfit,roof
from types import SimpleNamespace

PARAMS=[('开间与输出',[
 ('layout','装配范围',3,('单间实榻门','单间槛窗','单间天花','三间门窗','五间门窗','七间门窗')),
 ('bay','明间柱距（米）',5.65,4.25,7.5),
 ('ratio','其余开间宽度倍数',.85,.76,1.10,'{ layout < 3 }'),
 ('postd','柱径（米）',.418,.32,.54),
 ('clearance','枋下净高（米）',4.12,3.55,5.45),
 ('triple','中间三间开门',False,'{ layout < 4 }'),
 ('posts','显示定位柱',True,'{ layout == 2 }'),
 ('overhead','同时做天花',False,'{ layout == 2 }'),
 ('roomdepth','天花前后轴距（米）',4.80,3.25,9.1),
 ('quality','细节',1,('体量','标准','精细')),
 ('plain','素模检查',False),
 ('unwrap','平铺 UV',True)
 ]),*qingfit.PARTS]
HELP=dict(qingfit.HELP,bay='量两侧柱子的中心距。多间时明间居中，两边按倍数对称展开。',
          layout='本地 X 轴沿面阔，向 +Z 看为室外。原点落在明间中点的台面。单间可直接放到已有柱间。',
          posts='只显示檐面定位柱。嵌入已有大木作时可以关闭。',
          overhead='室内为负 Z。井口随每间净距重新分配，屋架与墙身另行搭建。')
def defaults():
    return {k:v for _,rows in PARAMS for k,_,v,*_ in rows}
def build_fit(o):
    r=SimpleNamespace(fast=o['quality']==0,fine=o['quality']==2,fit=qingfit.new_stats())
    mode=o['layout'];n=1 if mode<3 else 2*mode-3
    xs=[o['bay']*.5+i*o['bay']*o['ratio'] for i in range(n//2+1)]
    xs=[-a for a in reversed(xs)]+xs
    parts=[]
    if mode!=2:
        m=roof.Mesh()
        if o['posts']:
            for x in xs:m.turn('post',(x,0.,0.),roof.Y,[(0.,o['postd']*.5),(o['clearance'],o['postd']*.5)],32)
        for i,(a,b) in enumerate(zip(xs,xs[1:])):
            door=mode!=1 and abs(i-n//2)<=int(o['triple'] and mode>=4)
            if door:qingfit.gate(m,r,o,a,b,0.)
            else:qingfit.window(m,r,o,a,b,0.)
        parts.append(('enclosure',m))
    if mode==2 or o['overhead']:
        m=roof.Mesh()
        qingfit.ceiling(m,r,o,xs,[-o['roomdepth'],0.],o['clearance']+.375*qingfit.eave_height(o))
        parts.append(('ceiling',m))
    info=qingfit.report(r,1.)
    info.update(fit_bays=n,fit_span_m=xs[-1]-xs[0],fit_axes_m=' '.join('%.4f'%x for x in xs))
    return parts,info,r

def kit_look(section,key,plain):
    if plain:return 'Clay',(.54,.525,.49)
    return qingfit.look(key) or ('Wood',(.335,.016,.01))
def cook(sop):
    o={k:sop.parent().evalParm(k) for k in defaults()}
    try:parts,info,r=build_fit(o)
    except ValueError as err:raise hou.NodeError(str(err)) from None
    geo=sop.geometry()
    geo.clear()
    emit(geo,parts,info,o,kit_look,'qing_','Fit_')
