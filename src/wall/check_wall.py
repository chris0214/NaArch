"""Reopen the delivered HIP files in hython, exercise the Chinese controls and export closeups."""
import sys,json,math,hou,time
from array import array
from pathlib import Path
root=Path(__file__).resolve().parents[2]
work=root/'work'/'wall'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=work if stage else root/'examples'
report=[]
def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def open_scene(suffix):
    global obj,node
    hou.hipFile.load((base/('NaWall'+suffix+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaWall')
    node=obj.displayNode()
    assert node.type().name()=='naroof::wall::1.0'
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert node.parm('pick').menuLabels()[2]=='墙脚与墙垛' and obj.parm('plan').menuLabels()[4]=='输入折线'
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
    rows={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith(('wall_','gate'))}
    for k,v in want.items(): assert rows[k]==v,(name,k,rows[k],v)
    assert all(g.findPrimAttrib(k) for k in ('name','section','section_id','wall_part','material_class',
             'Cd','segment_id','opening_id','opening_shape','motif_id'))
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
    assert bool(g.findVertexAttrib('uv'))==bool(opts['unwrap'])
    if opts['unwrap']: assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
    assert g.findPrimAttrib('shop_materialpath')
    assert all(hou.node(k) for k in g.findPrimAttrib('shop_materialpath').strings())
    classes=set(g.findPrimAttrib('section').strings())
    assert classes.issuperset(parts),(name,classes,parts)
    segs=set(array('i',g.primIntAttribValuesAsString('segment_id')))
    if opts['segment']: assert segs=={opts['segment']}
    if opts['pick']: assert classes=={node.hdaModule().SECTIONS[opts['pick']]},classes
    assert g.boundingBox().minvec()[1]>=rows['wall_y']-.00001
    if opts['pick']==7: assert set(g.findPrimAttrib('wall_part').strings())<={'plaster','reveal'}
    if opts['pick']==5: assert set(array('i',g.primIntAttribValuesAsString('motif_id')))<={1,2,3,4}
    if opts['pick']==3: assert set(array('i',g.primIntAttribValuesAsString('opening_id')))<={1,2}
    if export and '--no-export' not in sys.argv: g.saveToFile((work/(name+'.obj')).as_posix())
    count=g.intrinsicValue('primitivecount')
    report.append(dict(case=name,faces=count,seconds=round(seconds,3),values=rows,parts=sorted(classes),parameters=opts))
    print(name,count,round(seconds,2),flush=True)
    return g
def run():
    open_scene('')
    g=check('moon',parts=('body','plinth','cap','window','gate','lattice'),wall_gates=1,wall_segments=1,wall_windows=4)
    for key,expected in (('gate1_foot',1.408),('gate1_height',2.34901076),('gate1_width',2.56)):
        assert abs(g.attribValue(key)-expected)<1e-5
    assert set(array('i',g.primIntAttribValuesAsString('motif_id')))=={0,1,2,3,4}
    assert math.dist(g.attribValue('gate1_origin'),(0.,0.,0.))<1.e-5
    assert 'lattice' not in check('clear',dict(pattern=0),True).findPrimAttrib('section').strings()
    check('body',dict(pick=1,pattern=5))
    check('base',dict(pick=2,brick=0,ends=0))
    check('gate',dict(pick=3,center=.01,voussoirs=0))
    check('rim',dict(pick=4,center=.5,sill=0))
    check('bars',dict(pick=5,pattern=2,seed=117))
    check('flat',dict(pick=6,capping=0),wall_tiles=0)
    failure('这一段没有',pick=5,pattern=0)
    failure('洞口顶部空间不足',pick=0,height=1.7)
    failure('漏窗下沿太低',height=2.95,winy=.81)
    failure('没有这一墙段',winy=1.49,segment=2)
    failure('放不下门套',segment=0,length=3.)
    failure('一条平面折线',length=9.,plan=4)
    check('three',dict(plan=2,gateside=2,quality=0,unwrap=0,paint=3,windows=2),wall_segments=3,gate1_span=2,wall_tiles=0)
    open_scene('_Begonia')
    check('begonia',wall_gates=1,wall_windows=2)
    check('high',dict(pick=6,elevate=2.,tiles=0),wall_tiles=0,wall_y=2.)
    open_scene('_Oct')
    check('oct',wall_segments=2,gate1_span=1)
    check('second',dict(turn=61.,segment=2,windows=3),wall_segments=2)
    open_scene('_Window')
    g=check('windows',wall_windows=4,wall_gates=0)
    assert set(array('i',g.primIntAttribValuesAsString('opening_shape')))=={0,1,2,3,4}
    open_scene('_Path')
    geo=check('path',wall_segments=3,gate1_span=2)
    guide=obj.node('Guide')
    assert node.inputs()[0]==guide
    guide.parm('coords').set('-8,0,0 -1,0,0 -1,1.7,-8')
    failure('同一水平面')
    guide.parm('coords').set('-8,2,0 -1,2,0 -1,2,-8')
    geo=check('changed',dict(quality=0),wall_segments=2,wall_y=2.)
    assert math.dist(geo.attribValue('gate1_origin'),(-1.,2.,-4.))<1e-5
    guide.setParms(dict(close=1,coords='-8,0,0 -1,0,0 -1,0,-8 -8,0,-8'))
    check('closed',wall_closed=1,wall_segments=4,wall_gates=1)
    guide.setParms(dict(close=0,coords='-8,0,0 0,0,0 0,0,0 7,0,0'))
    check('recovered',wall_segments=1,gate1_span=1)
    open_scene('_Court')
    geo=check('court',wall_closed=1,wall_segments=4,wall_gates=2,gate1_span=1,gate2_span=3)
    assert math.dist(geo.attribValue('gate1_origin'),(0.,0.,5.86))<1e-5
    assert math.dist(geo.attribValue('gate2_origin'),(0.,0.,-5.86))<1e-5
    pavilion=hou.node('/obj/NaRoof/Pavilion')
    assert pavilion.type().definition().libraryFilePath()=='Embedded'
    assert pavilion.geometry().intrinsicValue('primitivecount')>500 and not errors(pavilion)
    check('proxy',dict(pick=7,paint=3),True,wall_closed=1,wall_gates=2)
    check('sidegate',dict(pick=3,gateside=2),gate1_span=2,gate2_span=4)
    target='stage_checks' if stage else 'checks'
    (work/(target+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',len(report),'cooks + 7 rejected inputs, 6 embedded examples')
run()
