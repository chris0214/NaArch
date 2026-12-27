"""Reopen the delivered HIP files in hython, exercise the Chinese controls and export closeups."""
import sys,json,math,hou,time
from array import array
from pathlib import Path
root=Path(__file__).resolve().parents[2]
work=root/'work'/'corridor'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=work if stage else root/'examples'
report=[]
def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def open_scene(suffix):
    global obj,node
    hou.hipFile.load((base/('NaCorridor'+suffix+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaCorridor')
    node=obj.displayNode()
    assert node.type().name()=='naroof::corridor::1.0'
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert node.parm('pick').menuLabels()[2]=='柱梁与斗拱' and obj.parm('path').menuLabels()[4]=='输入折线'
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
    rows={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith('corridor_')}
    for k,v in want.items(): assert rows[k]==v,(name,k,rows[k],v)
    assert all(g.findPrimAttrib(k) for k in ('name','section','section_id','corridor_part','material_class',
             'Cd','segment_id','side_id','bay_id'))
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
    if not opts['segment'] and opts['pick'] in (0,2): assert rows['corridor_posts']==2*(rows['corridor_bays']+1)
    if opts['pick']==5: assert set(g.findPrimAttrib('corridor_part').strings())=={'walk'}
    if export and '--no-export' not in sys.argv: g.saveToFile((work/(name+'.obj')).as_posix())
    count=g.intrinsicValue('primitivecount')
    report.append(dict(case=name,faces=count,seconds=round(seconds,3),values=rows,parts=sorted(classes),parameters=opts))
    print(name,count,round(seconds,2),flush=True)
    return g
def run():
    open_scene('')
    check('bend',parts=('frame','roof','seat','stone'),corridor_segments=2,corridor_posts=16,corridor_bays=7,corridor_seats=14)
    check('lifted',dict(explode=1.73),True)
    check('frame',dict(pick=2,explode=0.,scheme=3),True,corridor_brackets=16)
    check('first',dict(pick=1,segment=1,scheme=0))
    check('second',dict(segment=2,pick=0))
    check('gates',dict(segment=0,pick=3,gap=3,entrance=7),corridor_seats=12)
    check('rail',dict(left=3,right=0,gap=0),corridor_seats=0,corridor_rails=7)
    failure('所选段没有',left=0)
    failure('没有这一段',segment=3)
    check('outline',dict(quality=0,segment=0,pick=0,tile=1,unwrap=0,brackets=0,bend=68.,flip=1),corridor_tiles=0,corridor_brackets=0)
    check('bare',dict(quality=1,pick=1,unwrap=1,tile=0,endboard=0),corridor_tiles=0)
    check('flush',dict(path=0,pick=5,endpad=0.),corridor_endpad=0.)
    failure('一根开放折线',path=4)
    open_scene('_Straight')
    check('straight',corridor_bays=4,corridor_seats=7,corridor_steps=0)
    check('post',dict(pick=2),corridor_posts=10)
    open_scene('_Arc')
    check('arc',corridor_segments=1)
    check('reverse',dict(flip=0,angle=210.,pick=4,foundation=1))
    open_scene('_Hill')
    check('hill',corridor_segments=3,corridor_steps=17)
    check('stairs',dict(pick=4),True)
    check('deck',dict(pick=4,segment=2),True)
    check('walk',dict(pick=5,segment=0),True,corridor_steps=17)
    check('down',dict(pick=0,rise=-2.64,quality=0),corridor_steps=17)
    failure('坡度过陡',rise=5.,length=4.)
    open_scene('_Path')
    geo=check('path',corridor_segments=3,corridor_steps=8)
    guide=obj.node('Guide')
    assert node.inputs()[0]==guide
    assert math.dist(geo.attribValue('corridor_end'),(10.,1.24,-3.))<1e-5
    guide.parm('coords').set('-8,0,0 -1,0,0 -1,1.7,-8')
    geo=check('changed',corridor_segments=2,corridor_steps=11)
    assert math.dist(geo.attribValue('corridor_end'),(-1.,1.7,-8.))<1e-5
    guide.parm('close').set(1)
    failure('开放的多边形')
    guide.setParms(dict(close=0,coords='-8,0,0 0,0,0 0,0,0 7,0,0'))
    check('recovered',corridor_segments=1,corridor_steps=0)
    target='stage_checks' if stage else 'checks'
    (work/(target+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',len(report),'cooks + 5 rejected inputs, 5 embedded examples')
run()
