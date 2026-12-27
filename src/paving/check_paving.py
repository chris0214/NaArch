"""Reopen the delivered HIP files in hython, exercise the Chinese controls and export closeups."""
import sys,json,math,hou,time
from array import array
from pathlib import Path
root=Path(__file__).resolve().parents[2]
work=root/'work'/'paving'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=work if stage else root/'examples'
report=[]
def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def open_scene(suffix):
    global obj,node
    hou.hipFile.load((base/('NaPave'+suffix+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaPave')
    node=obj.displayNode()
    assert node.type().name()=='naroof::paving::1.0'
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert node.parm('pick').menuLabels()[2]=='主铺石材' and obj.parm('plan').menuLabels()[2]=='输入折线'
    assert all(obj.parm(k) and obj.evalParm(k)==node.evalParm(k) for k in node.hdaModule().defaults())
def failure(message,**opts):
    obj.setParms(opts)
    try: node.cook(force=True)
    except hou.OperationFailed: pass
    assert message in str(errors(node)),errors(node)
def check(name,changes=None,export=False,parts=(),**want):
    if changes: obj.setParms(changes)
    start=time.monotonic()
    g=node.geometry()
    assert g and not errors(node),errors(node)
    seconds=time.monotonic()-start
    opts={k:obj.evalParm(k) for k in node.hdaModule().defaults()}
    rows={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith(('pave_','flower'))}
    for k,v in want.items(): assert rows[k]==v,(name,k,rows[k],v)
    assert all(g.findPrimAttrib(k) for k in ('name','section','section_id','pave_part','material_class',
             'Cd','panel_id','piece_id'))
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
    assert bool(g.findVertexAttrib('uv'))==bool(opts['unwrap'])
    if opts['unwrap']: assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
    assert g.findPrimAttrib('shop_materialpath')
    assert all(hou.node(k) for k in g.findPrimAttrib('shop_materialpath').strings())
    classes=set(g.findPrimAttrib('section').strings())
    assert classes.issuperset(parts),(name,classes,parts)
    if opts['pick']: assert classes=={node.hdaModule().SECTIONS[opts['pick']]},classes
    count=rows['pave_stones']+rows['pave_bedding_pieces']+rows['pave_walk_pieces']
    ids=set(array('i',g.primIntAttribValuesAsString('piece_id')))
    assert ids==set(range(1,count+1))
    assert g.boundingBox().maxvec()[1]<=rows['pave_level']+.00001
    assert g.boundingBox().minvec()[1]>=rows['pave_level']-opts['thickness']-.00001
    if export and '--no-export' not in sys.argv: g.saveToFile((work/(name+'.obj')).as_posix())
    count=g.intrinsicValue('primitivecount')
    report.append(dict(case=name,faces=count,seconds=round(seconds,3),values=rows,parts=sorted(classes),parameters=opts))
    print(name,count,round(seconds,2),flush=True)
    return g

def run():
    open_scene('')
    g=check('lotus',parts=('bedding','field','flower','border'),pave_flowers=1,pave_bends=0)
    assert math.dist(g.attribValue('flower1_centre'),(0.,0.,0.))<1e-5
    check('plain',dict(flower=0),True,pave_flowers=0)
    check('bed',dict(pick=1),pave_bedding_pieces=1)
    check('slabs',dict(pick=2,flower=1))
    check('fret',dict(pick=3))
    check('centre',dict(pick=4))
    failure('没有所选构件',pick=5)
    failure('没有所选构件',pick=4,flower=0)
    failure('一条平面折线',plan=2,pick=0)
    check('bend',dict(plan=1,width=2.54,length=12.5,radius=3.2,bend=1.957,pattern=0,module=.404,
          aspect=1.73,finish=0,border=3,rim=.223),True,pave_bends=2)
    failure('增大转弯半径',radius=.7)
    failure('延长短段',radius=16.)
    check('sketch',dict(quality=0,radius=3.,unwrap=0,flower=2,border=1))
    check('unframed',dict(plan=0,pick=0,level=-1.25,border=0,flower=0),pave_level=-1.25,pave_border_pieces=0)
    open_scene('_Stone')
    check('stone',pave_flowers=0)
    check('stacked',dict(shift=0,pattern=0,border=0,level=2.),pave_border_pieces=0)
    open_scene('_Brick')
    check('brick',pave_flowers=0)
    check('imperial',dict(module=.43,width=2.7,pattern=1,flower=1,size=4.),pave_flowers=1)
    open_scene('_Pebble')
    check('pebble',pave_flowers=1)
    check('cobbles',dict(pick=2,quality=1,seed=501,flower=0))
    open_scene('_Path')
    guide=obj.node('Guide')
    assert node.inputs()[0]==guide
    g=check('path',pave_bends=3,pave_flowers=3)
    assert math.dist(g.attribValue('pave_start'),(-7.,0.,3.))<1.e-5
    assert math.dist(g.attribValue('pave_end'),(8.,0.,0.))<1.e-5
    check('walk',dict(pick=6),True,pave_walk_pieces=1,pave_stones=0)
    guide.parm('coords').set('-7,0,3 -2,1,3 -2,0,-5')
    failure('Y 坐标')
    guide.parm('coords').set('-7,0,3 -2,0,3 -2,0,-5')
    guide.parm('close').set(1)
    failure('开放折线')
    guide.setParms(dict(close=0,coords='-7,2,3 -2,2,3 -2,2,-5'))
    g=check('reroute',dict(pick=0,level=.5),pave_bends=1,pave_level=2.5)
    assert math.dist(g.attribValue('pave_end'),(-2.,2.5,-5.))<1e-5
    open_scene('_Court')
    w=hou.node('/obj/NaWall')
    wall=w.displayNode()
    pavilion=hou.node('/obj/NaRoof').displayNode()
    assert all(n.type().definition().libraryFilePath()=='Embedded' and n.geometry() and not errors(n) for n in (wall,pavilion))
    g=check('court',parts=('field','border','flower','aisle'),pave_flowers=2,pave_bedding_pieces=3)
    gate=wall.geometry().attribValue('gate1_foot')
    assert abs(g.attribValue('pave_passage')-gate+.05)<1e-5
    seat=max(abs(p.position()[0]) for p in pavilion.geometry().points() if p.position()[1]<.6)
    for i in (1,2):
        assert abs(g.attribValue('flower%d_centre'%i)[0])-g.attribValue('pave_diameter')*.5285>seat
    print('PAVILION EXTENT',round(seat,5),flush=True)
    check('entry_only',dict(pick=5))
    g=check('court_walk',dict(pick=6),True,pave_walk_pieces=1,pave_stones=0)
    assert g.intrinsicValue('primitivecount')==5 and g.intrinsicValue('pointcount')==12
    w.setParms(dict(length=15.,depth=12.,width=2.5,foot=.6,thick=.38,elevate=.2))
    g=check('linked',dict(pick=0),pave_length=15.,pave_width=12.)
    assert abs(g.attribValue('pave_level')-.2)<1.e-6
    assert abs(g.attribValue('pave_passage')-1.45)<1.e-5
    assert abs(obj.evalParm('inset')-.28)<1.e-6
    failure('门脚比中轴',aisle=1.)
    check('narrower',dict(aisle=2.,pick=5))
    name='stage_checks' if stage else 'checks'
    (work/(name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',len(report),'cooks, 8 rejected inputs, 6 embedded examples')
run()
