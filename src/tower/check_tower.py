"""Reopen the delivered HIP files in hython, exercise the Chinese controls and export closeups."""
import sys,json,math,hou,time
from array import array
from pathlib import Path
root=Path(__file__).resolve().parents[2]
work=root/'work'/'tower'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=work if stage else root/'examples'
report=[]
def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def open_scene(suffix):
    global obj,node
    hou.hipFile.load((base/('NaTower'+suffix+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaTower')
    node=obj.displayNode()
    assert node.type().name()=='naroof::tower::1.0'
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert node.parm('pick').menuLabels()[2]=='层间腰檐' and obj.parm('rail').menuLabels()[2]=='汉白玉石栏'
    assert all(obj.parm(k) and obj.evalParm(k)==node.evalParm(k) for k in node.hdaModule().tower_defaults())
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
    opts={k:obj.evalParm(k) for k in node.hdaModule().tower_defaults()}
    rows={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith(('level','stair','tower','effective'))}
    for k,v in want.items(): assert rows[k]==v,(name,k,rows[k],v)
    n=opts['levels']
    assert n==rows['tower_levels']
    assert all(rows['level%d_y'%j]>rows['level%d_y'%(j-1)] for j in range(2,n+1))
    assert all(g.findPrimAttrib(k) for k in ('name','section','level','section_id','tower_part','material_class',
             'Cd','pivot','axis','open_angle','leaf_id','zone_id','side_id','bay_id'))
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
    assert bool(g.findVertexAttrib('uv'))==bool(opts['uvs'])
    if opts['uvs']: assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
    assert g.findPrimAttrib('shop_materialpath')
    assert all(hou.node(k) for k in g.findPrimAttrib('shop_materialpath').strings())
    classes=set(g.findPrimAttrib('section').strings())
    assert classes.issuperset(parts),(name,classes,parts)
    levels=set(array('i',g.primIntAttribValuesAsString('level')))
    if opts['level']: assert levels=={opts['level']}
    if opts['pick']:
        assert classes=={node.hdaModule().SECTIONS[opts['pick']]},classes
    elif not opts['level']:
        assert 'crown' in classes and levels==set(range(1,n+1))
        assert rows['tower_waists']==n-1
        assert ('deck' in classes)==(n>1)
        assert ('guard' in classes)==(n>1 and opts['rail']!=3)
        assert ('stair' in classes)==(n>1 and opts['stair']==1)
    if opts['pick']==8:
        assert set(g.findPrimAttrib('tower_part').strings())=={'walk'}
    if export and '--no-export' not in sys.argv: g.saveToFile((work/(name+'.obj')).as_posix())
    count=g.intrinsicValue('primitivecount')
    report.append(dict(case=name,faces=count,seconds=round(seconds,3),values=rows,parts=sorted(classes),parameters=opts))
    print(name,count,round(seconds,2),flush=True)
    return g
def run():
    open_scene('')
    check('double',parts=('screen','stair','deck','guard','waist','base'),tower_wood_steps=32,tower_bays=20)
    if '--examples' not in sys.argv:
        for name,choice in [('stairs',9),('deck',4),('rail',5),('waist',2),('frame',3)]:
            check(name,dict(pick=choice),True)
        check('proxy',dict(pick=8),tower_wood_steps=32)
        check('crown',dict(pick=1,quality=0),tower_tiles=0)
        check('base',dict(pick=7,quality=0),tower_flights=1)
        check('screen',dict(pick=6,quality=0),tower_bays=20)
        check('fine',dict(level=1,pick=2,quality=2),True,tower_waists=1)
        check('floor',dict(level=2,pick=0,quality=1,levels=3),True,tower_waists=1)
        failure('超出',level=4)
        check('four',dict(level=0,levels=4,quality=0,stair=False,
              walkwidth=.98,retreat=1.1,upswing=90.,swing=90.,doors=0,uvs=False),tower_waists=3)
        v=report[-1]['values']
        assert v['level2_swing']<90 and v['effective_retreat']<1.
        check('one',dict(levels=1,base=0,walls=3,quality=0,rail=3),tower_waists=0,tower_doors=0)
        failure('没有所选构件',pick=2)
        failure('木梯',levels=4,pick=0,stair=True,roof=2,sides=2,radius=2.38)
        check('recover',dict(stair=False,levels=2,scheme=2,walls=2,rail=1),tower_sides=8)
        check('square',dict(sides=0,base=2,uvs=True),tower_sides=4,tower_flights=0)
        check('six',dict(sides=1,radius=4.6,entry=2,rail=2,base=1),tower_flights=6)
        check('no_tiles',dict(quality=1,tile=False,pick=2),tower_tiles=0)
        check('seven',dict(quality=0,tile=True,pick=6,width=18.,roof=1,bays=2,deepbays=3,walls=0,flanks=1),
              tower_bays=40)
        check('compact',dict(bays=2,depth=4.8,width=6.4,pick=0,levels=4,base=0,separate=1.22,flanks=2))
    for scene,name,levels,sides in [('_Three','triple',3,4),('_Hex','hex',3,6),('_Oct','oct',2,8),('_Loft','loft',2,4),('_Study','study',3,4)]:
        open_scene(scene)
        check(name,tower_levels=levels,tower_sides=sides)
    dest='delivery' if '--examples' in sys.argv else 'stage_checks' if stage else 'checks'
    (work/(dest+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',len(report),'cases, six embedded examples')
if __name__=='__main__': run()
