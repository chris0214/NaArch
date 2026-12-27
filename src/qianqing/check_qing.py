"""Reopen both distributed scenes and clean-install the standalone HDA in hython.
No modifications to the saved scenes. Run with --stage for the construction copies.
"""
import sys,hou,json,math
import numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
work=root/'work'/'qing'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
path=work if stage else root/'examples'
asset=(work if stage else root/'assets/otls')/'NaQing.hda'
kind='naroof::qing_assembly::1.0'
report=dict(houdini=hou.applicationVersionString(),source=asset.name,cases=[])
def geom(n):
    try:
        g=n.geometry()
        assert g is not None
        assert not n.errors()
        return g
    except Exception:
        print([(a.path(),a.errors(),a.warnings()) for a in [n,*n.allSubChildren()] if a.errors() or a.warnings()])
        raise
def points(g):
    return np.frombuffer(g.pointFloatAttribValuesAsString('P'),dtype=np.float32).reshape((-1,3))
def inspection(n,label):
    g=geom(n)
    a={t.name():g.attribValue(t.name()) for t in g.globalAttribs() if t.name().startswith(('qing_','fit_')) and t.name()!='qing_contract'}
    count=g.intrinsicValue('primitivecount')
    assert a['qing_planned_sets']==a['qing_built_sets']
    assert a['qing_hip_beams']==4
    assert g.findVertexAttrib('N') and g.findVertexAttrib('uv') and g.findPrimAttrib('Cd')
    assert bool(g.findPrimAttrib('shop_materialpath'))==(n.type().definition().libraryFilePath()=='Embedded')
    assert not any('dragon' in k.name() for k in g.primGroups())
    pos=points(g)
    assert np.isfinite(pos).all()
    assert abs(pos[:,1].max()-a['qing_crown_m'])<.00005
    assert abs(pos[:,1].min())<.00005
    assert len(a['qing_X_m'].split())==a['qing_bays']+1
    assert abs(a['qing_post_d_m']-.006*a['qing_kou_mm'])<.00001
    if a['qing_form']=='square_zanjian':
        assert g.findPrimGroup('qing_tiles_finial') and g.findPrimGroup('qing_frame_apex_post')
        assert a['qing_ridge_len_m']==0. and not g.findPrimGroup('qing_frame_ridge_purlin')
        assert abs(a['qing_depth_m']-a['qing_width_m'])<.0001
    else:
        assert g.findPrimGroup('qing_frame_ridge_purlin')
        assert bool(g.findPrimGroup('qing_tiles_gable'))==(a['qing_form']=='xieshan')
    report['cases'].append(dict(case=label,faces=count,points=len(pos),groups=len(g.primGroups()),**a))
    print('PASS',label,count,a['qing_form'],a['qing_width_m'],a['qing_built_sets'],flush=True)
    return g
def paired(obj,label):
    node=obj.node('Assembly')
    g=inspection(node,label)
    master=geom(obj.node('Scale'))
    assert not master.intrinsicValue('primitivecount')
    assert not master.intrinsicValue('pointcount')
    branches=obj.node('Combine').inputs()
    assert len(branches)==8
    total=0
    for index,q in enumerate(branches):
        layer=geom(q)
        for key in ('qing_X_m','qing_Z_m','qing_kou_mm','qing_post_d_m','qing_tie_bottom_m',
                    'qing_purlin_heights_m','qing_set_h_m','qing_crown_m','qing_form','qing_ridge_len_m'):
            assert layer.attribValue(key)==master.attribValue(key)==g.attribValue(key),(q.name(),key)
        assert q.evalParm('outputmode')==2+index
        total+=layer.intrinsicValue('primitivecount')
    joined=geom(obj.node('Combine'))
    assert total==joined.intrinsicValue('primitivecount')==g.intrinsicValue('primitivecount')
    assert np.array_equal(points(g),points(joined)),label
    assert g.primStringAttribValues('name')==joined.primStringAttribValues('name')
    report['cases'][-1]['linked_comparison']='eight modules, same point coordinates and per-primitive names'
    print('MATCH',label,len(points(g)),flush=True)
    return g
def reset():
    hou.hipFile.clear(suppress_save_prompt=True)
def reopen(name):
    reset()
    hou.hipFile.load((path/(name+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaQing')
    n=obj.displayNode()
    assert n.name()=='Assembly' and n.type().name()==kind
    assert n.type().definition().libraryFilePath()=='Embedded'
    assert all(n.evalParm(k)==obj.evalParm(k) for k in n.hdaModule().QDEFAULT)
    assert '乾清门' in obj.parm('scheme').menuLabels()[3]
    return obj
hou.hda.installFile(asset.as_posix())
net=hou.node('/obj').createNode('geo',run_init_scripts=False)
a=net.createNode(kind,'A')
assert Path(a.type().definition().libraryFilePath())==asset
defaults=a.hdaModule().qdefaults()
assert a.hdaModule().qdefaults()['scheme']==0
assert a.type().definition().sections()['PythonModule'].contents().replace('\r\n','\n').endswith((root/'src'/'qianqing'/'qing.py').read_text(encoding='utf8'))
inspection(a,'standalone')
a.setParms(dict(quality=0,kou=60.))
small=points(inspection(a,'60 mm'))
a.parm('kou').set(90.)
big=points(inspection(a,'90 mm'))
err=float(np.max(abs(big-1.5*small)))
assert err<.00001,err
report['scale_60_to_90_max_error_m']=err
a.setParms(dict(outputmode=1,scheme=1,form=0,frontage=1,kou=82.,openness=0.,quality=1))
b=net.createNode(kind,'B')
b.setInput(0,a)
b.setParms(dict(outputmode=6,openness=54.,finish=1))
s=geom(b)
assert s.attribValue('fit_locked_bays')==3 and s.attribValue('fit_studs')==486 and s.attribValue('qing_bays')==5
b.parm('locals').set(1)
t=geom(b)
assert t.attribValue('fit_locked_bays')==0 and t.findPrimGroup('qing_enclosure_iron_pull')
assert t.attribValue('qing_width_m')==geom(a).attribValue('qing_width_m')
c=net.createNode(kind,'C')
c.setInput(0,b);c.parm('outputmode').set(3)
g=geom(c)
assert g.findPrimGroup('qing_columns_post') and not g.findPrimGroup('qing_enclosure_door')
assert g.attribValue('fit_door_leaves')==0
assert g.attribValue('qing_X_m')==t.attribValue('qing_X_m')
assert json.loads(g.attribValue('qing_contract'))['values']['openness']==54.
a.parm('central').set(8)
assert abs(geom(c).attribValue('qing_width_m')-28*.082*11)<.00005
report['daisy_chain_and_overrides']=True
c.setInput(0,net.createNode('box'))
try:c.geometry()
except hou.OperationFailed:pass
assert c.errors() or any(child.errors() for child in c.allSubChildren())
c.setInput(0,b);assert geom(c).attribValue('qing_bays')==5
report['wrong_source_recovered']=True
net.destroy()
hou.hda.uninstallFile(asset.as_posix())
obj=reopen('NaQing')
paired(obj,'embedded three-bay xieshan')
obj.setParms(dict(quality=0,scheme=1,form=0,central=7,kou=96.,heightkou=55.,innerdepth=8,frontage=1))
paired(obj,'five-bay wudian')
obj.setParms(dict(quality=0,scheme=2,form=1,frontage=3,flanks=1,backside=1,edge=4,passage=.34))
paired(obj,'seven-bay linked widths')
obj.setParms(dict(quality=1,form=2,central=5,edge=4,frontage=4,backside=2,flanks=2))
paired(obj,'open square pavilion')
obj.setParms(dict(defaults,outputmode=0,show_frame=False,show_court=False,show_brackets=False,
    show_tiles=False,show_timber=False,show_ceiling=False,unwrap=False))
g=geom(obj.displayNode())
assert g.attribValue('qing_output')=='columns enclosure' and not g.findVertexAttrib('uv')
assert g.boundingBox().minvec()[1]>.74
report['selective_layers_no_rebase']=True
obj=reopen('NaQing_Qianqing')
g=paired(obj,'archive plan linked')
archive=points(g)
nf=g.intrinsicValue('primitivecount')
assert (g.attribValue('qing_built_sets'),g.attribValue('fit_studs'),g.attribValue('fit_coffers'))==(84,486,792)
assert abs(g.attribValue('qing_width_m')-91.9/3.3)<.0001
assert abs(g.attribValue('qing_depth_m')-40.65/3.3)<.0001
reset()
hou.hipFile.load((root/'examples'/'NaRoof_Qianqing.hip').as_posix(),suppress_save_prompt=True)
old=geom(hou.node('/obj/NaRoof_Qianqing').displayNode())
assert nf==old.intrinsicValue('primitivecount')
reference=points(old)
assert len(archive)==len(reference)
# The part order changed. Compare sorted marginal coordinates and face counts
# against the untouched prior scene; this is not a claim of mesh identity.
delta=np.max(abs(np.sort(archive,axis=0)-np.sort(reference,axis=0)),axis=0)
assert max(delta)<.00005,delta
report['comparison_05']=dict(faces=nf,points=len(reference),max_sorted_axis_delta_m=delta.tolist())
(work/('host_stage.json' if stage else 'host.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('PASS ALL',report['comparison_05'],flush=True)
