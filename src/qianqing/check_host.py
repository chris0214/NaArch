"""Run under hython. Never save the edited test nodes or the scene."""
import sys,hou,math,json
from array import array
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
stage=root/'work'/'qianqing'
stage.mkdir(parents=True,exist_ok=True)
name='NaRoof_Qianqing'
typ='naroof::qianqing_study::5.0'
hip=stage if '--stage' in sys.argv else root/'examples'
otl=stage if '--stage' in sys.argv else root/'assets/otls'
cases=[]
def verify(case,node,material):
    g=node.geometry()
    errors=[(n.path(),n.errors()) for n in (node,)+node.allSubChildren() if n.errors()]
    assert g and not errors,errors
    assert bool(g.findPrimAttrib('shop_materialpath'))==material
    assert all(g.findPrimAttrib(a) for a in ('Cd','name','section','component','material_class'))
    assert g.findVertexAttrib('N')
    assert g.intrinsicValue('primitivecount')>0
    assert all(map(math.isfinite,array('f',g.pointFloatAttribValuesAsString('P'))))
    assert bool(g.findVertexAttrib('uv'))==bool(node.evalParm('unwrap'))
    if node.evalParm('unwrap'):
        assert all(map(math.isfinite,array('f',g.vertexFloatAttribValuesAsString('uv'))))
    data={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith(('qq_','fit_'))}
    hi=g.boundingBox().maxvec()[1]
    if node.evalParm('pick') in (0,5):
        assert abs(hi-data['qq_top_m'])<.0001,(case,hi,data)
    if node.evalParm('pick') in (0,1,2,6):
        assert abs(g.boundingBox().minvec()[1])<.0001
    if node.evalParm('pick')==0:
        assert g.findPrimGroup('qq_enclosure_door') and g.findPrimGroup('qq_court_imperial_ramp')
        assert g.findPrimGroup('qq_timber_rafter') and g.findPrimGroup('qq_frame_ridge_dou')
        assert g.findPrimGroup('qq_frame_hall_beam') and g.findPrimGroup('qq_court_north_tread')
        assert bool(g.findPrimGroup('qq_ceiling_rib'))==bool(node.evalParm('ceiling'))
    if node.evalParm('pick')==9:
        assert all(g.findPrimGroup(k) for k in ('qq_timber_old_angle','qq_timber_young_angle','qq_frame_gold_return'))
        assert not g.findPrimGroup('qq_timber_fly')
    def group(key): return bool(g.findPrimGroup('qq_'+key))
    pick,level=node.evalParm('pick'),node.evalParm('quality')
    bays=3 if pick in (0,4,6) else int(pick==15)
    windows=2 if pick in (0,4,6) else int(pick==16)
    hardware=(level>0 and node.evalParm('finish')!=2)
    studs=(81,63,49,25,0)[node.evalParm('studgrid')]
    assert data['fit_door_bays']==bays and data['fit_door_leaves']==2*bays
    assert data['fit_studs']==2*bays*studs*hardware
    assert data['fit_pulls']==2*bays*hardware
    assert data['fit_locked_bays']==bays*int(hardware and node.evalParm('bolted') and node.evalParm('openness')==0.)
    assert data['fit_window_units']==windows*(3,2,4)[node.evalParm('lights')]
    assert bool(data['fit_coffers'])==bool(pick in (8,17) or (pick==0 and node.evalParm('ceiling')))
    assert group('enclosure_door')==bool(bays) and group('enclosure_shutter')==bool(windows)
    assert data['qq_ridge_source'].endswith('fig. 528')
    assert group('tiles_chi')==(pick in (0,5,10))
    if pick in (0,5,10):
        assert group('tiles_chi_hilt') and group('tiles_chi_tail') and group('tiles_ridge_base')
        assert group('tiles_chain')==bool(level and node.evalParm('tiechain'))
    has_ends=bool(pick==11 or (pick in (0,5) and level))
    assert group('tiles_disc')==group('tiles_drip')==has_ends
    assert bool(data['qq_end_discs'])==bool(data['qq_end_drips'])==has_ends
    assert data['qq_relief_source']=='plain' and data['qq_dragons']==0
    banned=('dragon','chi_fang','chi_brow','chi_eye','chi_scale','chi_socket','drop_relief','round_relief')
    assert not any(k in t.name() for t in g.primGroups() for k in banned)
    if pick==11:assert {t.name() for t in g.primGroups()}=={'qq_tiles_disc','qq_tiles_drip'}
    assert data['qq_set_source'].endswith('532-533')
    if pick in (0,3,6,9,12,13):
        assert group('frame_seat_pillar') and group('frame_seat_field')
        assert group('frame_out_arm')==group('frame_in_arm')==bool(level)
        assert group('frame_diagonal_ang')==bool(level and pick!=13)
        assert group('frame_ink_gold')==bool(level and node.evalParm('paint'))
        assert data['qq_set_height_m']>0
        assert data['qq_set_count']==sum(data[k] for k in ('qq_seat_field','qq_seat_pillar','qq_seat_corner'))
        panels=data['qq_set_count']-int(pick in (12,13))
        assert len(g.findPrimGroup('qq_frame_backing').prims())==panels*10
        assert group('frame_post_tip')==(pick!=13)
        if pick==12: assert data['qq_set_count']==30
        if pick==13: assert data['qq_set_count']==2
    if pick==14:
        assert group('frame_ridge_purlin') and group('frame_ridge_binder')
        assert group('frame_ink_pearl')==bool(node.evalParm('paint') and node.evalParm('ridgecloud') and level)
    expected=6 if pick==12 else 12 if pick in (0,4,6) else 0
    assert data['qq_knees']==expected
    where='frame_' if pick==12 else 'enclosure_'
    assert group(where+'knee_leaf')==bool(level and expected and node.evalParm('kneecarve'))
    if pick in (0,5,7):
        assert group('timber_big_lian') and group('timber_small_lian') and group('timber_fist')
        paint=bool(node.evalParm('headpaint'))
        assert group('timber_head_field')==group('timber_head_round')==bool(level and paint)
        assert group('timber_ink_pale')==bool(level==2 and paint)
        assert group('timber_jade')==group('timber_angle_tip')==paint
        assert group('timber_bare_tip')!=paint
        if not paint:
            assert not group('timber_head_keyline') and not group('timber_head_border')
            color=g.findPrimGroup('qq_timber_bare_tip').prims()[0].attribValue('Cd')
            assert abs(color[0]-.22)<1e-5 and abs(color[1]-.044)<1e-5
    if case in ('standalone','embedded','full detail'):
        assert (data['qq_seat_corner'],data['qq_seat_field'],data['qq_seat_pillar'])==(4,68,12)
        assert abs(data['qq_tie_height_m']-.69)<1e-5
        assert (data['qq_end_discs'],data['qq_end_drips'],data['qq_ridge_units'])==(340,336,38)
        assert (data['qq_fly_heads'],data['qq_round_heads'])==(384,368)
    assert data['qq_posts']==18
    if node.evalParm('anchor'):
        assert abs(data['qq_top_m']-node.evalParm('targeth'))<.0001
    else: assert abs(data['qq_width_m']-node.evalParm('middle')-2*(node.evalParm('nextbay')+node.evalParm('lastbay')))<.0001
    cases.append(dict(case=case,bounds=str(g.boundingBox()),primitives=g.intrinsicValue('primitivecount'),
                      groups=len(g.primGroups()),asset=node.type().definition().libraryFilePath(),**data))
    print('PASS',case,cases[-1]['primitives'],round(hi,4),data['qq_width_m'],data['qq_depth_m'],flush=True)
path=otl/(name+'.hda')
hou.hda.installFile(path.as_posix())
container=hou.node('/obj').createNode('geo',run_init_scripts=False)
node=container.createNode(typ)
assert Path(node.type().definition().libraryFilePath())==path
assert '早期调查' in node.parm('anchor').menuLabels()[0]
verify('standalone',node,False)
assert (cases[-1]['qq_central_steps'],cases[-1]['qq_side_steps'])==(14,11)
assert abs(cases[-1]['qq_width_m']-91.9/3.3)<.0002 and abs(cases[-1]['qq_depth_m']-40.65/3.3)<.0002, cases[-1]
node.setParms({'quality':0,'unwrap':False,'plain':1,'levels':9,'wings':9,'baseh':1.50,'ceiling':False,'anchor':1})
verify('standalone height and alternate stairs',node,False)
container.destroy()
hou.hda.uninstallFile(path.as_posix())
hou.hipFile.clear(suppress_save_prompt=True)
hou.hipFile.load((hip/(name+'.hip')).as_posix(),suppress_save_prompt=True)
obj=hou.node('/obj/'+name)
node=obj.displayNode()
assert node.type().definition().libraryFilePath()=='Embedded'
params=node.hdaModule().defaults()
assert all(obj.parm(k) and obj.evalParm(k)==node.evalParm(k) for k in params)
verify('embedded',node,True)
assert (cases[-1]['qq_central_steps'],cases[-1]['qq_side_steps'])==(14,11)
assert cases[-1]['primitives']==cases[0]['primitives']
obj.setParms(dict(quality=2))
verify('full detail',node,True)
for values,case in [
        (dict(pick=15,quality=2,openness=0.),'shut doors with bolt'),
        (dict(pick=15,quality=2,openness=45.,studgrid=1,finish=1),'open iron doors'),
        (dict(pick=16,quality=2,lights=2,lining=2),'four open lattices'),
        (dict(pick=17,quality=2,flower=12),'painted ceiling'),
        (dict(pick=11,quality=2),'plain eave moulds'),
        (dict(pick=10,quality=1,chisculpt=False,tiechain=True,chinwidth=1.14),'unadorned ridge with chain'),
        (dict(pick=12,quality=2,paint=0,kneecarve=False),'no paint or carved knees'),
        (dict(pick=12,quality=2,paint=1,heart=.431,tieh=.74,kneelen=1.26,kneeh=.63),'reframed frieze'),
        (dict(pick=13,quality=2,over=1.72,eaves=5.76,tieh=.75,clearance=4.54),'low eaves'),
        (dict(pick=14,quality=2,ridgecloud=False),'unpainted ridge'),
        (dict(pick=7,quality=2,headpaint=False),'plain rafter ends')]:
    obj.setParms(dict(params,**values))
    verify(case,node,True)
for i in range(1,18):
    obj.setParms(dict(params,quality=1,pick=i,openness=0.,plain=1,anchor=1))
    verify('section '+str(i),node,True)
obj.setParms(dict(params,quality=1,deep=12.55,aisle=2.32,middle=6.79,over=2.18,levels=13,wings=11,openness=23.))
verify('free dimensions',node,True)
out=stage/('stage_host.json' if '--stage' in sys.argv else 'host.json')
out.write_text(json.dumps(dict(version=hou.applicationVersionString(),cases=cases),ensure_ascii=False,indent=2),encoding='utf8')
print('CHECKED',len(cases),hou.applicationVersionString(),flush=True)
