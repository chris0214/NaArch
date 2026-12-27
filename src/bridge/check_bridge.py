"""Run with hython, opening only generated files in a fresh process."""
import hou,sys,json,math
from array import array
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'work'/'bridge'
OUT.mkdir(parents=True,exist_ok=True)
lib=OUT if '--stage' in sys.argv else ROOT/'examples'
stats=[]

def errors(node):
    return [(a.path(),a.errors()) for a in (node,)+node.allSubChildren() if a.errors()]
def load(name):
    hou.hipFile.load((lib/(name+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaBridge')
    sop=obj.displayNode()
    assert sop.type().name()=='naroof::bridge::1.0'
    assert sop.type().definition().libraryFilePath()=='Embedded'
    assert obj.parm('kind').menuLabels()==('石梁平桥','单孔拱桥','多孔拱桥')
    assert obj.parm('part').menuLabels()[5]=='栏杆中心线'
    assert obj.parm('head').menuLabels()[1]=='仰莲宝珠'
    if lib==ROOT/'examples':
        for name in ('Stone','Marble'):
            for parm in ('basecolor_texture','rough_texture'):
                assert Path(hou.node('/mat/NaBridge_'+name).evalParm(parm)).is_file()
    return obj,sop
def check(name,changes=None,groups=(),export=False):
    if changes: obj.setParms(changes)
    g=sop.geometry()
    if not g or errors(sop): raise RuntimeError(errors(sop))
    opts={k:obj.evalParm(k) for k in sop.hdaModule().bridge_defaults()}
    part=opts['part']
    found={p.name() for p in g.primGroups()}
    attribs={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name() in
            ('bridge_type','bridge_length','deck_width','deck_ends_y','deck_peak_y','bridge_base_y','opening_count',
             'pier_count','arch_blocks','arch_depth','deck_camber','span_widths','rail_stations',
             'rail_posts','rail_bays','rail_drums','rail_vases','rail_reliefs')}
    row=dict(name=name,points=g.intrinsicValue('pointcount'),faces=g.intrinsicValue('primitivecount'),
             bbox=[list(g.boundingBox().minvec()),list(g.boundingBox().maxvec())],
             groups=sorted(found),options=opts,**attribs)
    assert found.issuperset(groups),(groups,found)
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    n=(opts['bays'],1,opts['count'])[opts['kind']]
    assert row['opening_count']==n and row['pier_count']==n-1
    widths=list(map(float,row['span_widths'].split()))
    assert len(widths)==n and widths==widths[::-1]
    assert abs(row['bridge_length']-sum(widths)-(n-1)*opts['pier']-2*opts['wing'])<.002
    assert abs(row['deck_peak_y']-row['deck_ends_y']-row['deck_camber'])<.0001
    assert abs(row[('bridge_base_y','deck_ends_y','deck_peak_y')[opts['datum']]]-opts['offsety'])<.0001
    if part==5:
        assert row['faces']==2 and all(not p.isClosed() for p in g.prims())
        assert all(p.numVertices()==row['rail_stations'] for p in g.prims())
    else:
        assert g.findVertexAttrib('N') and g.findPrimAttrib('bridge_part') and g.findPrimAttrib('part_id')
        assert set(g.primStringAttribValues('name'))==found
        assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
        if opts['mapping'] and part!=6:
            assert g.findVertexAttrib('uv')
            assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
            if opts['tone']!=2:
                assert g.findPrimAttrib('shop_materialpath')
                assert all(hou.node(p) for p in set(g.primStringAttribValues('shop_materialpath')))
        else: assert not g.findVertexAttrib('uv')
        if part==4 or part==0 and opts['rails']:
            assert row['rail_posts']==row['rail_bays']+2==row['rail_stations']*2
            assert row['rail_drums']==4*int(opts['drums'])
            assert ('rail_vase' in found)==bool(opts['vases'])
        else: assert not any(k.startswith('rail_') for k in found)
        if part==4: assert all(k.startswith('rail_') for k in found)
        if part==6: assert found=={'bridge_collision'}
    if export and '--no-export' not in sys.argv: g.saveToFile((OUT/(name+'.obj')).as_posix())
    stats.append(row)
    print(name,row['faces'],row['opening_count'],row.get('rail_posts',0),'posts',flush=True)
    return row

obj,sop=load('NaBridge_Flat')
row=check('flat',groups=('bridge_girder','bridge_pier','rail_cloud','rail_pyramid'),export=True)
assert row['arch_blocks']==0 and row['deck_camber']==0 and 'bridge_arch' not in row['groups']
check('one_beam',dict(bays=1,quality=0,drums=0,datum=1,offsety=1.3,road=1.8,wing=.9,flatspan=1.4))
obj,sop=load('NaBridge_Multi')
row=check('multi',groups=('bridge_arch','bridge_ashlar','bridge_cutwater','bridge_inlay','bridge_paving_rosette','rail_pearl'),export=True)
assert row['opening_count']==3
row=check('five',dict(count=5,middle=5.1,grade=.61,lift=1.45,ratio=.41,wing=1.51,
         pier=.94,road=3.6,head=2,panel=2,spacing=1.55),export=True)
assert len(set(row['span_widths'].split()))==3
check('equal',dict(count=4,grade=1.,quality=0,datum=2,lift=0.,drums=0,mapping=0,prow=0))
row=check('seventeen',dict(count=17,middle=3.85,grade=.52,lift=2.,pier=.67,ring=.65,
         quality=0,spacing=2.2,offsety=-.32,datum=1))
assert row['arch_depth']<.65
check('paired',dict(count=2,ratio=.5,quality=1,tone=1,part=1))
obj,sop=load('NaBridge')
row=check('single',groups=('bridge_arch','bridge_medallion','bridge_end_wall','rail_bud','rail_drum'),export=True)
assert row['opening_count']==1 and row['arch_blocks']%2==1
check('straight',dict(smoothback=0),export=True)
obj.setParms({'smoothback':1})
check('fine',dict(quality=2),('rail_drum_bead','rail_post_leaf','rail_sepal'),True)
check('bare',dict(quality=1,rails=0,ratio=.293,opening=8.2,lift=.94,wing=1.83,paving=2),export=True)
check('body',dict(part=2,crown=0),('bridge_wall_bed','bridge_arch'))
assert 'bridge_rosette' not in stats[-1]['groups']
check('deck_only',dict(part=3,datum=1),('bridge_flagstone','bridge_coping'))
check('rail_only',dict(part=4,drums=0,vases=0,panel=0,tone=2))
check('collision',dict(part=6))
check('paths',dict(part=5,smoothback=0,drums=1),('rail_path_front','rail_path_back'))
# Actual external NaRail consumer, with a clean input in the validation process only.
hou.hda.installFile((ROOT/'assets/otls'/'NaRail.hda').as_posix())
consumer=obj.createNode('naroof::stone_rail::1.0','NaRailCheck')
consumer.setInput(0,sop)
consumer.setParms({'mode':5,'detail':0,'spacing':3.0,'height':obj.evalParm('height'),'postwidth':obj.evalParm('postwidth')})
g=consumer.geometry()
assert g and not errors(consumer),errors(consumer)
assert g.attribValue('rail_posts')==stats[-1]['rail_stations']*2 and g.attribValue('rail_drums')==4
print('NaRail connection PASS',flush=True)
for kind in (0,1,2):
    row=check('fit_'+str(kind),dict(kind=kind,part=6,sizeby=1,targetlen=14.8,wing=1.7,datum=1,
                                   offsety=0.,smoothback=1,quality=0))
    assert abs(row['bridge_length']-14.8)<1e-5 and abs(row['bbox'][0][0]+7.4)<1.e-5
obj.setParms({'count':17,'targetlen':3.2})
try: sop.cook(force=True)
except hou.OperationFailed: pass
assert '桥头间距' in str(errors(sop)),errors(sop)
row=check('fit_recovered',dict(count=5,targetlen=27.4))
assert abs(row['bridge_length']-27.4)<1e-5
(OUT/('stage_checks.json' if lib!=ROOT/'examples' else 'checks.json')).write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(stats),flush=True)
