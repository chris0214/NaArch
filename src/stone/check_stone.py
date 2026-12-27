"""Houdini 22 scene and linkage checks, run only in a disposable hython process."""
from pathlib import Path
from array import array
import sys,json,math,hou
root=Path(__file__).resolve().parents[2]
out=root/'work'/'stone'
out.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=out if stage else root/'examples'
records=[]

def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def load(scene):
    hou.hipFile.load((base/('NaStone'+scene+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaStone')
    node=obj.displayNode()
    assert node.type().name()=='naroof::stone::1.0'
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert obj.parm('mode').menuLabels()[2]=='独立须弥座'
    assert obj.parm('outputpart').menuLabels()[5]=='行走碰撞体'
    assert obj.parm('pattern').menuLabels()[1]=='莲池卷草'
    if not stage:
        for shader in ('Stone','Marble'):
            for channel in ('basecolor_texture','rough_texture'):
                p=hou.node('/mat/NaStone_'+shader).evalParm(channel)
                assert Path(p).is_file(),p
    return obj,node

def inspect(name,changes=None,groups=(),save=False):
    if changes: obj.setParms(changes)
    g=node.geometry()
    assert g and not errors(node),errors(node)
    opts={k:obj.evalParm(k) for k in node.hdaModule().stone_defaults()}
    attr={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith(('rail_','stone_'))}
    found=set(g.primStringAttribValues('name'))
    assert found.issuperset(groups),(groups,found)
    assert all(k.startswith(('stone_','rail_')) for k in found),found
    assert g.findPrimAttrib('part_id') and g.findPrimAttrib('stone_part') and g.findVertexAttrib('N')
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
    part=opts['outputpart']
    if opts['uvs'] and part!=5:
        assert g.findVertexAttrib('uv')
        assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
        if opts['tone']!=3:
            assert g.findPrimAttrib('shop_materialpath')
            assert all(hou.node(k) for k in set(g.primStringAttribValues('shop_materialpath')))
    if part==5: assert found=={'stone_walk'}
    if part==3: assert all(k.startswith('rail_') for k in found)
    if part in (1,2,4,5) or not opts['rails'] and part==0: assert not any(k.startswith('rail_') for k in found)
    if part==4: assert 'stone_tread' not in found
    mode=opts['mode']
    L=opts['tiers'] if mode in (0,2) else 1
    if mode!=3:
        levels=opts['rise']*L
        assert abs(attr['stone_top']-attr['stone_base']-levels)<1.e-4
        assert abs(attr['stone_top' if opts['datum'] else 'stone_base']-opts['elevate'])<1.e-4
    if mode==0: assert attr['stone_flights']==(1,2,attr['stone_sides'])[opts['gates']]*L
    if mode==1: assert attr['stone_tiers']==0 and attr['stone_flights']==1
    if mode==2: assert attr['stone_flights']==0 and 'stone_cheek' not in found
    if mode==3:
        bridge=hou.node('/obj/NaBridge').displayNode().geometry()
        assert abs(attr['stone_top']-bridge.attribValue('deck_ends_y'))<1.e-5
        expected=opts['bankheight'] if opts['ground'] else bridge.attribValue('bridge_base_y')
        assert abs(attr['stone_base']-expected)<1.e-5
        assert attr['stone_flights']==(2 if not opts['ends'] else 1)
        if part==0:
            extent=bridge.attribValue('bridge_length')/2
            p=[tuple(v.point().position()) for f in g.findPrimGroup('stone_tread').prims() for v in f.vertices()]
            assert abs(min(abs(x) for x,y,z in p)-extent+.002)<.0001
            assert abs(max(y for x,y,z in p)-attr['stone_top'])<.0001
            if bridge.findPrimGroup('rail_post') and not bridge.findPrimGroup('rail_drum') and opts['rails']:
                tops=set(tuple(v.point().position()) for f in bridge.findPrimGroup('rail_post').prims() for v in f.vertices())
                zaxis=(max(v[2] for v in tops)+min(v[2] for v in tops if v[2]>0))*.5
                assert abs(attr['stone_opening']+.215-2*zaxis)<.0001
                rail=attr['rail_posts']
                assert rail==attr['rail_bays'],(rail,attr['rail_bays'])
    if attr['stone_flights']:
        assert abs(attr['stone_steps']*attr['stone_riser']*L+attr['stone_base']-attr['stone_top'])<.0001
    if opts['rails'] and not part:
        assert attr['rail_drums']==attr['stone_flights']*2*opts['drums']
    if save and '--no-export' not in sys.argv: g.saveToFile((out/(name+'.obj')).as_posix())
    faces=g.intrinsicValue('primitivecount')
    records.append(dict(name=name,options=opts,faces=faces,points=g.intrinsicValue('pointcount'),groups=sorted(found),
                        bounds=[list(g.boundingBox().minvec()),list(g.boundingBox().maxvec())],**attr))
    print(name,faces,'steps',attr['stone_steps'],'top',round(attr['stone_top'],4),flush=True)
    return records[-1]

obj,node=load('')
main=inspect('terrace',groups=('stone_lotus_up','stone_lotus_down','stone_waist_frame','stone_flank_block','rail_drum','stone_ramp_scroll'))
assert main['stone_steps']==9 and main['stone_flights']==1 and main['stone_ramp_width']>1.
inspect('plain',dict(field=0,petals=0,panel=0,pattern=0,head=0,masonry=0),save=True)
inspect('triple',dict(tiers=3,rise=.81,opening=2.96,shape=0,front=6.98,deep=4.2,rest=1.11,
               head=1,tread=.304,field=1,panel=2,spacing=1.82,carpet=.89,petals=1,masonry=1,pattern=2),save=True)
inspect('base_only',dict(tiers=1,outputpart=1,shape=2,gates=2,radius=3.6),('stone_paving',))
inspect('stair_only',dict(outputpart=2,gates=1),('stone_tread',))
inspect('rail_only',dict(outputpart=3,detail=0,datum=1,elevate=.65,uvs=0))
inspect('walk',dict(outputpart=5,tiers=2,gates=2))
tiny=inspect('narrow',dict(steps=5,detail=0,tiers=1,outputpart=0,shape=2,radius=2.2,gates=2,postwidth=.26,uvs=1))
assert tiny['stone_flights']==8 and tiny['stone_ramp_width']==0. and tiny['rail_post_width']<.26
inspect('octagon',dict(mode=2,detail=1,shape=2,radius=2.85,rise=1.23,field=2,rails=0,datum=0,elevate=0.,postwidth=.197))
obj,node=load('_Steps')
inspect('steps',groups=('stone_tread','rail_post_leaf','stone_ramp_edge','rail_drum_bead','stone_ramp_blossom'))
inspect('cloud',dict(pattern=2,slopepanel=1,head=1,opening=3.54,carpet=1.11,rise=1.38,panel=2),save=True)
inspect('ramp_only',dict(outputpart=4,pattern=1,stairsizing=1,steps=8),('stone_ramp',))
inspect('no_slope',dict(outputpart=0,slopepanel=0,drums=0,rails=0,uvs=0,detail=1,stairsizing=0,tone=3))
obj,node=load('_Double')
inspect('double',groups=('stone_paving','stone_cheek','stone_pilaster'))
obj,node=load('_Court')
roof=hou.node('/obj/NaRoof')
for label,params in [('court',None),('court8',dict(detail=0,radius=3.84,tiers=2,rise=.84,shape=2,elevate=.12)),
                     ('court4',dict(shape=0,front=8.2,deep=7.82,tiers=1,datum=1,elevate=.72))]:
    if params: roof.setParms({'quality':0})
    row=inspect(label,params)
    slab=roof.displayNode().geometry()
    assert roof.displayNode().type().definition().libraryFilePath()=='Embedded'
    assert not slab.findPrimGroup('floor_bed') and not slab.findPrimGroup('stair')
    assert abs(slab.attribValue('floor_y')+roof.evalParm('ty')-row['stone_top'])<1.e-4
    assert slab.attribValue('hip_count')==row['stone_sides']
    feet=slab.findPrimGroup('plinth')
    assert feet and abs(min(v.point().position()[1] for f in feet.prims() for v in f.vertices())+roof.evalParm('ty')-row['stone_top']+.002)<.0001
obj,node=load('_Bridge')
road=hou.node('/obj/NaBridge')
assert road.displayNode().type().definition().libraryFilePath()=='Embedded'
inspect('link',groups=('stone_flank_block','rail_post','stone_tread'))
road.setParms(dict(kind=0,bays=2,quality=0,road=2.72,clear=1.16,offsety=.27))
inspect('flat_link',dict(detail=0,ends=1,ground=1,bankheight=.55))
road.setParms(dict(kind=2,count=5,road=4.2,lift=1.6,datum=1,offsety=1.67))
inspect('multi_link',dict(ends=2,ground=0))
road.setParms(dict(drums=1,datum=0,offsety=0.))
inspect('drum_end',dict(ends=0))
road.setParms(dict(part=1))
inspect('bridge_body',dict(detail=0,ground=1,bankheight=.26))
obj.setParms({'bankheight':18.})
try: node.cook(force=True)
except hou.OperationFailed: pass
assert '地面' in str(errors(node)),errors(node)
inspect('recovered',dict(ground=0))
(out/('stage_checks.json' if stage else 'checks.json')).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(records),flush=True)
