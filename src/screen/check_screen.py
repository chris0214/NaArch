"""Check embedded scenes and create the extra gallery variants from Houdini geometry."""
from array import array
import json,math,sys,hou
from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=root/'work'/'screen'
out.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=out if stage else root/'examples'
records=[]
def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def load(scene):
    hou.hipFile.load((base/('NaScreen'+scene+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaScreen')
    node=obj.displayNode()
    assert node.type().name()=='naroof::screen::1.0'
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert obj.parm('mode').menuLabels()[1]=='支摘窗与槛墙'
    assert obj.parm('motif').menuLabels()==('直棂','步步锦','万字纹','冰裂纹')
    assert node.parm('pick').menuLabels()[-1]=='仅窗纸'
    assert all(obj.parm(p) and node.evalParm(p)==obj.evalParm(p) for p in node.hdaModule().screen_defaults())
    return obj,node
def expect_error(fragment):
    try: node.cook(force=True)
    except hou.OperationFailed: pass
    assert fragment in str(errors(node)),errors(node)
def check(name,changes=None,groups=(),export=False,**want):
    if changes: obj.setParms(changes)
    g=node.geometry()
    assert g and not errors(node),errors(node)
    opts={k:obj.evalParm(k) for k in node.hdaModule().screen_defaults()}
    attr={a.name()[7:]:g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith('screen_')}
    for k,v in want.items(): assert attr[k]==v,(name,k,v,attr)
    assert attr['doors']+attr['upper']+attr['lower']==attr['leaf_count']
    assert attr['linked']==(opts['mode']==4)
    found=set(g.primStringAttribValues('screen_part'))
    assert found.issuperset(groups),(name,groups,found)
    assert all(g.findPrimGroup('screen_'+k) for k in found)
    assert set(g.primStringAttribValues('name'))=={'screen_'+k for k in found}
    assert all(g.findPrimAttrib(k) for k in ('part_id','bay_id','side_id','zone_id','leaf_id','Cd','pivot','axis','open_angle'))
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
    assert bool(g.findVertexAttrib('uv'))==bool(opts['uvs'])
    if opts['uvs']: assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
    if opts['palette']!=3:
        assert g.findPrimAttrib('shop_materialpath')
        assert all(hou.node(k) for k in set(g.primStringAttribValues('shop_materialpath')))
    else: assert not g.findPrimAttrib('shop_materialpath')
    p=opts['pick']
    if not p:
        assert len(set(g.primIntAttribValues('bay_id')))==attr['bays']
        assert len(set(g.primIntAttribValues('leaf_id'))-{0})==attr['leaf_count']
    if 1<=p<=4: assert set(g.primIntAttribValues('zone_id'))=={p}
    if p==5: assert found=={'muntin'}
    if p==6: assert found<=node.hdaModule().HARDWARE
    if p==7: assert found<={'white','amber'}
    if not opts['metal']: assert not node.hdaModule().HARDWARE.intersection(found)
    if not opts['paper']: assert not found.intersection(('white','amber'))
    if export and '--no-export' not in sys.argv: g.saveToFile((out/(name+'.obj')).as_posix())
    count=g.intrinsicValue('primitivecount')
    print(name,count,attr['bays'],attr['leaf_count'],flush=True)
    records.append(dict(case=name,faces=count,options=opts,values=attr,parts=sorted(found)))
    return g
obj,node=load('')
check('facade',groups=('pull','muntin','brick','prop','skirt'),bays=3,doors=4,upper=6,lower=6,walls=2)
for i in range(1,8): check('pick'+str(i),dict(pick=i))
check('row_7',dict(row=3,pick=0,detail=0,metal=False,uvs=False,paper=0,palette=3),bays=7)
check('row_5',dict(row=2,pillars=False,doors=0,windows=2,awning=0),bays=5,doors=2,upper=8)
obj.setParms(dict(pick=7))
expect_error('当前开间')
check('recover',dict(pick=0,row=0),bays=1)
obj,node=load('_Door')
g=check('closed',groups=('hinge_plate','rosette','scroll','pull','gilt'),export=True,doors=4,hinged=2,upper=0)
uv=g.vertexFloatAttribValuesAsString('uv')
pivots=g.primFloatAttribValuesAsString('pivot')
g=check('opened',dict(swing=76.),export=True,doors=4,hinged=2)
assert g.vertexFloatAttribValuesAsString('uv')==uv and g.primFloatAttribValuesAsString('pivot')==pivots
assert set(g.primFloatAttribValues('open_angle'))=={0.,76.,-76.}
check('blue',dict(palette=2,baywidth=4.42,doors=2,ornament=2,motif=2,swing=0.,fanmotif=0),
      ('cloud','white'),True,doors=6,hinged=2)
check('empty',dict(palette=1,baywidth=4.07,doors=1,motif=1,paper=0,swing=31.,fanmotif=2),export=True,doors=4)
g=check('narrow',dict(baywidth=1.2,height=1.95,doors=2,swing=90.,metal=False,gild=False),doors=2,hinged=2,fans=0)
assert '/mat/NaScreen_Brass' not in g.primStringAttribValues('shop_materialpath')
obj,node=load('_Window')
check('window',groups=('prop','prop_foot','amber','brick'),upper=3,lower=3,walls=1)
g=check('removed',dict(remove=1),export=True,upper=3,lower=0,walls=1)
assert set(g.primIntAttribValues('leaf_id'))=={0,1,3,5}
for i in range(4):
    check('pattern'+str(i),dict(baywidth=2.,height=2.94,fanlight=False,sill=.35,upper=.70,windows=1,
          pillars=False,awning=0.,remove=False,windowmotif=i,detail=2,density=.141,palette=0,paper=1),
          ('white','muntin'),True,upper=1,lower=1,fans=0)
check('tall',dict(baywidth=3.84,height=5.60,windows=6,awning=81.,sill=1.58,fanlight=True),upper=6,lower=6)
obj,node=load('_Wall')
check('wall',groups=('plaster','brick','foot'),walls=1,leaf_count=0)
check('gray',dict(wallstyle=2,elevate=-.25,pillars=False),('plaster',),bricks=0)
check('brick',dict(wallstyle=0,brick=.062,depth=.42),('brick','mortar'))
obj,node=load('_Hall')
roof=hou.node('/obj/NaRoof')
stone=hou.node('/obj/NaStone')
for x in (roof,stone): assert x.displayNode().type().definition().libraryFilePath()=='Embedded'
if not stage:
    for shader in ('Stone','Marble'):
        for channel in ('basecolor_texture','rough_texture'):
            p=hou.node('/mat/NaStone_'+shader).evalParm(channel)
            assert Path(p).is_file(),p
def hall(name,n,**want):
    g=check(name,**want)
    src=roof.displayNode().geometry()
    slab=stone.displayNode().geometry()
    assert src and slab and not errors(stone.displayNode()) and not errors(roof.displayNode())
    assert src.attribValue('hip_count')==slab.attribValue('stone_sides')==n
    assert abs(src.attribValue('floor_y')+roof.evalParm('ty')-slab.attribValue('stone_top'))<1.e-4
    assert abs(g.boundingBox().minvec()[1]+obj.evalParm('ty')-slab.attribValue('stone_top'))<1.e-4
    assert not g.findPrimGroup('column') and not g.findPrimGroup('floor_bed')
    if obj.evalParm('faceset')==2 and obj.evalParm('flanks')!=3:
        assert g.attribValue('screen_bays')==src.attribValue('column_count')
    return g
g=hall('hall',4,bays=10,doors=8,upper=12,lower=12,walls=8,infill=10)
assert g.findPrimGroup('screen_infill')
# Even the outside edge of the front leaves stays inside the nearest edge of the rail.
rail=stone.displayNode().geometry().findPrimGroup('rail_post')
assert rail
near=min(v.point().position()[2] for f in rail.prims() for v in f.vertices() if v.point().position()[2]>4.)
assert g.boundingBox().maxvec()[2]<near
records[-1]['front_post_clearance']=near-g.boundingBox().maxvec()[2]
obj.setParms(dict(infill=False))
assert not hall('open_band',4,infill=0).findPrimGroup('screen_infill')
obj.setParms(dict(detail=0,uvs=False,flanks=2,infill=True))
stone.setParms(dict(detail=0,rise=.83))
roof.setParms(dict(assembly=4,quality=0,bays=2,deepbays=2,roof=0,width=12.6))
hall('five_bays',4,bays=14,hinged=4)
obj.setParms(dict(faceset=0))
hall('front',4,bays=5,hinged=2)
obj.setParms(dict(faceset=1,rear=False))
hall('front_back',4,bays=10,hinged=2)
obj.setParms(dict(faceset=2,flanks=0,rear=True))
for sides in (0,1,2):
    roof.setParms(dict(roof=2,sides=sides,radius=3.3))
    n=(4,6,8)[sides]
    hall('pavilion_'+str(n),n,bays=n,hinged=4)
roof.setParms(dict(spandrels=1))
hall('brackets',8,bays=8,infill=8)
roof.setParms(dict(assembly=3))
hall('full_brackets',8,bays=8,infill=16)
roof.setParms(dict(assembly=4))
roof.setParms(dict(seatstyle=2))
expect_error('坐凳栏')
roof.setParms(dict(seatstyle=0,spandrels=0,showposts=0))
expect_error('檐柱')
roof.setParms(dict(showposts=1))
hall('recovered',8,bays=8)
(out/('stage_checks.json' if stage else 'checks.json')).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(records),'cases in five HIP files')
