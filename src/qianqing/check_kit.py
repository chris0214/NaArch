"""Houdini file and motion checks, always in a fresh process. No scene saves."""
import sys,math,json,hou
from pathlib import Path
from array import array
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
stage=root/'work'/'qianqing'
stage.mkdir(parents=True,exist_ok=True)
testing='--stage' in sys.argv
hip=stage if testing else root/'examples'
otl=stage if testing else root/'assets/otls'
asset='NaQingFit'
kind='naroof::qing_fit::1.0'
source=(root/'src'/'qingfit.py').read_text(encoding='utf8').strip()
def check_source(definition):
    code=definition.sections()['QingFit.py'].contents()
    assert code.replace('\r\n','\n').strip()==source
for file in (asset,'NaRoof_Qianqing'):
    defs=hou.hda.definitionsInFile((otl/(file+'.hda')).as_posix())
    check_source(next(d for d in defs if 'QingFit.py' in d.sections()))
path=(otl/(asset+'.hda')).as_posix()
hou.hda.installFile(path)
scene=hou.node('/obj').createNode('geo',run_init_scripts=False)
node=scene.createNode(kind)
assert Path(node.type().definition().libraryFilePath())==Path(path)
defaults=node.hdaModule().defaults()
checks=[]
def test(label,target,**options):
    p=dict(defaults,**options)
    target.setParms(p)
    g=node.geometry()
    errors=[(n.path(),n.errors()) for n in (node,)+node.allSubChildren() if n.errors()]
    assert g and not errors,(label,errors)
    assert g.intrinsicValue('primitivecount')>0
    assert g.findVertexAttrib('N') and bool(g.findVertexAttrib('uv'))==p['unwrap']
    assert all(g.findPrimAttrib(a) for a in ('name','material_class','section','component','Cd'))
    assert bool(g.findPrimAttrib('shop_materialpath'))==(target!=node)
    assert all(map(math.isfinite,array('f',g.pointFloatAttribValuesAsString('P'))))
    if p['unwrap']:assert all(map(math.isfinite,array('f',g.vertexFloatAttribValuesAsString('uv'))))
    data={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith('fit_')}
    mode=p['layout']
    n=1 if mode<3 else 2*mode-3
    doors=0 if mode in (1,2) else 3 if mode>=4 and p['triple'] else 1
    windows=0 if mode==2 else (n-doors)*(3,2,4)[p['lights']]
    active=p['quality']>0 and p['finish']!=2
    assert n==data['fit_bays']
    assert abs(data['fit_span_m']-p['bay']*(1+(n-1)*p['ratio']))<1e-4
    assert data['fit_door_bays']==doors and data['fit_door_leaves']==doors*2
    assert data['fit_window_units']==windows
    assert data['fit_studs']==doors*2*active*(81,63,49,25,0)[p['studgrid']]
    assert data['fit_pulls']==doors*2*active
    assert data['fit_locked_bays']==doors*int(active and p['openness']==0. and p['bolted'])
    if doors:
        D=p['postd']
        assert abs(data['fit_clear_height_m']-(p['clearance']-(1.72+.8*p['threshold'])*D))<.0001
        spans=[p['bay']] if doors==1 else [p['bay']*p['ratio'],p['bay'],p['bay']*p['ratio']]
        for w,v in zip(spans,data['fit_widths_m'].split(),strict=True):
            assert abs(float(v)-min(p['passage']*w,w-4.58*D))<.0001
    def has(key):return bool(g.findPrimGroup('qing_'+key))
    assert has('enclosure_post')==bool(mode!=2 and p['posts'])
    assert has('enclosure_thresh')==bool(doors and p['threshold'])
    assert has('enclosure_lattice')==bool(windows and p['quality'])
    assert has('enclosure_veil')==bool(windows and p['lining']==0)
    assert has('enclosure_glass')==bool(windows and p['lining']==1)
    assert has('enclosure_stud')==bool(data['fit_studs'] and not p['finish'])
    assert has('enclosure_iron_pull')==bool(data['fit_pulls'] and p['finish']==1)
    assert has('ceiling_hat')==bool(data['fit_coffers'])==bool(mode==2 or p['overhead'])
    assert has('ceiling_ink_gold')==bool(data['fit_coffers'] and p['quality']==2 and p['soffit']==2)
    if p['soffit']==0: assert not has('ceiling_gold')
    assert not any('dragon' in g0.name() for g0 in g.primGroups())
    checks.append(dict(label=label,primitives=g.intrinsicValue('primitivecount'),params=options,**data))
    print('PASS',label,checks[-1]['primitives'],flush=True)
    return g
test('defaults',node)
test('small four sashes',node,layout=1,quality=2,bay=4.25,postd=.54,clearance=3.55,lights=2,lining=2,gridsize=.78,posts=False)
test('seven bays',node,layout=5,lights=1,lining=1,ratio=1.10,bay=7.5,postd=.32,clearance=5.45,triple=True,finish=2,threshold=False)
test('five bays iron',node,layout=4,quality=2,triple=True,openness=32.,finish=1,studgrid=2,lights=2)
test('three bays no lining',node,layout=3,quality=0,overhead=True,soffit=0,lining=2,unwrap=False,plain=True)
test('six petals',node,layout=2,quality=2,flower=6,module=.47)
test('twelve petals',node,layout=2,quality=2,flower=12,module=.73,roomdepth=9.1)
test('plain timber',node,layout=2,quality=2,soffit=0)
test('trim',node,layout=2,quality=2,soffit=1)
test('unbolted',node,layout=0,bolted=False,boardcount=3,studgrid=1)
test('no studs',node,layout=0,boardcount=5,studgrid=4)
test('narrow door',node,layout=0,bay=4.25,postd=.54,passage=.56,clearance=3.55,quality=2,studgrid=3)
# Compare all moving vertices in the actual SOP at multiple angles against a
# rigid transform of the closed mesh. Retracted bolt stays in the same position.
def moving(g):
    keys='door back_rail edge_plate wrap stud rosette petal pull eye rivet keeper bolt'.split()
    indexes=sorted({v.point().number() for key in keys for p in g.findPrimGroup('qing_enclosure_'+key).prims() for v in p.vertices()})
    xyz=array('f',g.pointFloatAttribValuesAsString('P'))
    return [tuple(xyz[i*3:i*3+3]) for i in indexes]
motion=[]
for angle in (0.,1.,15.,45.,76.,90.):
    g=test('inward '+str(angle),node,layout=0,openness=angle,quality=2,bolted=False)
    vertices=moving(g)
    if angle==0:
        ref=vertices
        continue
    a=math.radians(angle)
    co=math.cos(a);si=math.sin(a)
    az=-.445*defaults['postd']
    ax=g.attribValue('fit_clear_width_m')*.5+.2*defaults['postd']
    delta=0.
    for (x,y,z),(u,v,w) in zip(ref,vertices,strict=True):
        side=1 if x>0 else -1
        dx=x-side*ax;dz=z-az
        delta=max(delta,math.dist((side*ax+co*dx-side*si*dz,y,az+side*si*dx+co*dz),(u,v,w)))
        assert side*u>0
    assert delta<2e-6,(angle,delta)
    motion.append(dict(degrees=angle,vertices=len(vertices),max_error_m=delta))
node.setParms(dict(defaults,layout=4,triple=True,bay=4.25,ratio=.76,postd=.54))
try:node.geometry()
except hou.OperationFailed:pass
assert any(n.errors() for n in (node,)+node.allSubChildren())
test('recovered after impossible passage',node)
scene.destroy()
hou.hda.uninstallFile(path)
hou.hipFile.clear(suppress_save_prompt=True)
hou.hipFile.load((hip/(asset+'.hip')).as_posix(),suppress_save_prompt=True)
obj=hou.node('/obj/'+asset)
node=obj.displayNode()
assert node.type().definition().libraryFilePath()=='Embedded'
check_source(node.type().definition())
assert all(obj.parm(k) and obj.evalParm(k)==node.evalParm(k) for k in defaults)
assert '单间实榻门'==obj.parm('layout').menuLabels()[0]
test('embedded',obj)
assert checks[0]['primitives']==checks[-1]['primitives']
test('embedded combined',obj,layout=3,overhead=True,quality=2,openness=60.)
log=stage/('stage_kit_host.json' if testing else 'kit_host.json')
log.write_text(json.dumps(dict(version=hou.applicationVersionString(),checks=checks,motion=motion,matching_source=True,invalid_dimensions_rejected=True),ensure_ascii=False,indent=2),encoding='utf8')
print('CHECKED',len(checks),hou.applicationVersionString(),flush=True)
