"""Houdini checks in a disposable process. Reopens the exact deliverables and exports their meshes."""
from pathlib import Path
import hou,sys,math,json,os
from array import array
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'work'/'rail'
OUT.mkdir(parents=True,exist_ok=True)
lib=OUT if '--stage' in sys.argv else ROOT/'examples'
write='--no-export' not in sys.argv
stats=[]
def load(name):
    hou.hipFile.load((lib/(name+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaRail')
    sop=obj.displayNode()
    assert sop.type().name()=='naroof::stone_rail::1.0' and sop.type().definition().libraryFilePath()=='Embedded'
    assert len(obj.parm('mode').menuLabels())==7 and '折线' in obj.parm('mode').menuLabels()[5]
    assert obj.parm('head').menuLabels()[2]=='莲花苞'
    if lib==ROOT/'examples':
        for k in ('basecolor_texture','rough_texture'):
            assert Path(hou.node('/mat/NaRail_WhiteMarble').evalParm(k)).is_file()
    return obj,sop
def test(name,opts=None,counts=None,save=False,expected_groups=()):
    if opts: obj.setParms(opts)
    g=sop.geometry()
    if not g or sop.errors():
        raise RuntimeError([(a.path(),a.errors()) for a in (sop,)+sop.allSubChildren() if a.errors()])
    attrs={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith('rail_')}
    groups=[p.name() for p in g.primGroups()]
    row=dict(name=name,points=g.intrinsicValue('pointcount'),faces=g.intrinsicValue('primitivecount'),
             bbox=[list(g.boundingBox().minvec()),list(g.boundingBox().maxvec())],groups=groups,**attrs)
    row['options']={k:obj.evalParm(k) for k in sop.hdaModule().defaults()}
    assert row['faces'] and g.findVertexAttrib('N') and all(x.startswith('rail_') for x in groups),groups
    assert g.findPrimAttrib('rail_part') and g.findPrimAttrib('Cd')
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert not any(x in groups for x in ('rail_beast','column','drum','animal','panel','floor_bed'))
    assert set(expected_groups).issubset(groups)
    if obj.evalParm('uvs'):
        assert g.findVertexAttrib('uv')
        assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
        if obj.evalParm('stone')!=2: assert g.findPrimAttrib('shop_materialpath')
    else: assert not g.findVertexAttrib('uv')
    values=tuple(attrs['rail_'+k] for k in ('posts','bays','drums','gates','slopes'))
    if counts: assert values==counts,(name,values,counts)
    if save and write: g.saveToFile((OUT/(name+'.obj')).as_posix())
    stats.append(row)
    print(name,row['faces'],values,flush=True)
    return row
obj,sop=load('NaRail')
base=sop.hdaModule().defaults()
a=test('straight',None,(4,3,2,0,0),True,('rail_sepal','rail_rosette','rail_drum','rail_medallion'))
assert a['rail_vases']==12 and a['rail_reliefs']==6
test('stairs',{'mode':4},(4,2,2,1,2),True,('rail_stair','rail_stair_cheek'))
test('corner',{'mode':1,'panel':2,'head':1},(6,5,2,0,0),True,('rail_cloud','rail_pearl'))
test('plain',{**base,'panel':0,'head':0,'hand':1,'enddrums':0,'posttrim':0},(4,3,0,0,0),True,('rail_pyramid',))
test('loop',{**base,'mode':3,'ngon':2,'detail':1,'gates':1,'inradius':4.6,'opening':1.68},None,True)
test('dense',{**base,'mode':0,'runlength':1.,'division':15,'detail':0})
test('single_side',{**base,'carved':0,'division':1,'runlength':1.22,'enddrums':False},(2,1,0,0,0))
assert stats[-1]['rail_reliefs']==1
test('square',{**base,'mode':2,'gates':0,'runlength':4.,'returnlen':4.,'spacing':1.,'detail':0},(16,16,0,0,0))
test('narrow_steps',{**base,'mode':4,'treads':0,'risers':2,'tread':.26,'opening':.86,'detail':1},(4,2,2,1,2))
assert 'rail_stair' not in stats[-1]['groups']
for piece in (1,2,3,4):
    test('only'+str(piece),{**base,'pieces':piece,'mode':4,'detail':1})
    assert ('rail_post' in stats[-1]['groups'])==(piece==1)
    assert ('rail_sill' in stats[-1]['groups'])==(piece==2)
    assert ('rail_drum' in stats[-1]['groups'])==(piece==3)
    assert ('rail_stair' in stats[-1]['groups'])==(piece==4)
test('simple',{**base,'detail':0,'uvs':0,'enddrums':False,'stone':2},(4,3,0,0,0))
# Exercise the actual connected HDA input, including a shared endpoint.
stash=obj.createNode('stash','Path_Check')
def wires(paths):
    g=hou.Geometry()
    for coords,closed in paths:
        poly=g.createPolygon(is_closed=closed)
        for v in g.createPoints(coords): poly.addVertex(v)
    stash.parm('stash').set(g)
    sop.setInput(0,stash)
wires([([(-3.,0.,0.),(-1.5,0.,0.),(0.,.51,0.),(1.5,.51,-.6),(3.,.0,-.6)],False)])
test('path',{**base,'mode':5,'detail':1,'spacing':1.65},(5,4,2,0,2),True)
wires([([(0.,0.,0.),(1.,0.,0.),(1.,0.,0.),(1.,0.,-1.),(0.,0.,-1.)],True)])
test('closed_input',None,(4,4,0,0,0))
wires([([(0.,0.,0.),(1.,0.,0.)],False),([(1.,0.,0.),(2.,0.,0.)],False)])
test('connected',None,(3,2,2,0,0))
obj,sop=load('NaRail_Court')
roof=hou.node('/obj/NaRoof')
upper=roof.displayNode()
assert upper.type().definition().libraryFilePath()=='Embedded'
court=test('court',None,None,True)
assert court['rail_gates']==2 and court['rail_flights']==2 and court['rail_slopes']==4
if write: upper.geometry().saveToFile((OUT/'pavilion.obj').as_posix())
roof.setParms({'assembly':5,'access':1,'roof':1,'width':8.,'depth':5.,'apron':1.08,'podiumheight':.88,'staircount':5})
scene=test('facade',{'detail':2},None,True)
assert scene['rail_gates']==1 and scene['rail_drums']==2 and scene['rail_slopes']==2
if write: upper.geometry().saveToFile((OUT/'terrace.obj').as_posix())
obj.setParms({'detail':0})
for idx,(kind,sides,entry) in enumerate([(0,0,2),(1,0,3),(2,0,0),(2,1,1),(2,2,2),(2,2,3)]):
    roof.setParms({'roof':kind,'sides':sides,'access':entry,'staircount':4,'podiumheight':.72})
    row=test('linked'+str(idx))
    want=(0,1,2,(4,6,8)[sides] if kind==2 else 4)[entry]
    assert row['rail_gates']==row['rail_flights']==want
    assert row['rail_drums']==2*want and row['rail_slopes']==2*want
    assert row['rail_posts']==row['rail_bays']+want
test('skip_slopes',{'flights':False})
assert stats[-1]['rail_flights']==0 and stats[-1]['rail_gates']==8 and not stats[-1]['rail_slopes']
(OUT/'checks.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
print('PASS',len(stats),flush=True)
