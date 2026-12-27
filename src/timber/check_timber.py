"""Reopen the delivered HIP files in hython, exercise the Chinese controls and export closeups."""
import sys,json,math,hou,time
from array import array
from pathlib import Path
root=Path(__file__).resolve().parents[2]
work=root/'work'/'timber'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
base=work if stage else root/'examples'
sys.dont_write_bytecode=True
sys.path[:0]=[str(root/'src'/k) for k in ('timber','corridor','')]
import timber
from examples import EXAMPLES,TYPES,WOOD,COVER,GATE
report=[]
def errors(sop):
    return [(n.path(),n.errors()) for n in (sop,)+sop.allSubChildren() if n.errors()]
def open_scene(kind,suffix=''):
    global obj,node
    hou.hipFile.load((base/(kind+suffix+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/'+kind)
    node=obj.displayNode()
    assert node.type().name()==TYPES[kind]
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert node.parm('pick').menuLabels()[0]=='完整'+timber.LABELS[kind]
    assert all(obj.parm(k) and obj.evalParm(k)==node.evalParm(k) for k in timber.defaults(kind))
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
    opts={k:obj.evalParm(k) for k in timber.defaults(obj.name())}
    rows={a.name():g.attribValue(a.name()) for a in g.globalAttribs() if a.name().startswith(('bridge_','gate_','model_','base_level'))}
    for k,v in want.items(): assert rows[k]==v,(name,k,rows[k],v)
    assert all(g.findPrimAttrib(k) for k in ('name','section','section_id','timber_part','material_class',
             'Cd','span_id','side_id','bay_id'))
    assert all(math.isfinite(x) for x in array('f',g.pointFloatAttribValuesAsString('P')))
    assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('N')))
    assert bool(g.findVertexAttrib('uv'))==bool(opts['unwrap'])
    if opts['unwrap']: assert all(math.isfinite(x) for x in array('f',g.vertexFloatAttribValuesAsString('uv')))
    assert g.findPrimAttrib('shop_materialpath')
    assert all(hou.node(k) for k in g.findPrimAttrib('shop_materialpath').strings())
    classes=set(g.findPrimAttrib('section').strings())
    assert classes.issuperset(parts),(name,classes,parts)
    assert rows['model_type']==obj.name()
    if opts['pick']: assert classes=={timber.SECTIONS[obj.name()][opts['pick']]},classes
    if 'walk' in classes:
        assert classes=={'walk'}
        assert all(n>.89 for n in array('f',g.vertexFloatAttribValuesAsString('N'))[1::3])
    assert g.intrinsicValue('primitivecount')>0
    if export and '--no-export' not in sys.argv: g.saveToFile((work/(name+'.obj')).as_posix())
    count=g.intrinsicValue('primitivecount')
    report.append(dict(case=name,faces=count,seconds=round(seconds,3),values=rows,parts=sorted(classes),parameters=opts))
    print(name,count,round(seconds,2),flush=True)
    return g

def run():
    for kind,suffix,key,values in EXAMPLES:
        open_scene(kind,suffix)
        for k,v in values.items():
            actual=obj.evalParm(k)
            assert abs(actual-v)<.0001 if isinstance(v,(float,int)) else actual==v,(key,k,v,actual)
        g=check(key)
        if kind==GATE:
            assert g.attribValue('gate_openings')==1+2*obj.evalParm('opening')
            assert node.node('Inscription').evalParm('text')==values.get('titletext','山高水长')[::-1]
            assert g.findPrimGroup('timber_plaque_script')
        else:
            assert g.attribValue('bridge_spans')==values.get('spans',2 if kind==COVER else 1)
            assert g.attribValue('bridge_start')[1]==g.attribValue('bridge_end')[1]==0.
            if kind==COVER: assert g.attribValue('bridge_columns')==2*(g.attribValue('bridge_bays')+1)
    for kind in TYPES:
        open_scene(kind)
        for i,section in enumerate(timber.SECTIONS[kind][1:],1):
            name={(WOOD,'truss'):'truss',(COVER,'frame'):'bare'}.get((kind,section),kind+'_'+section)
            check(name,dict(pick=i,quality=1 if name!='bare' else 2),export=name in ('truss','bare'))
        if kind==GATE:
            g=check('rename',dict(pick=4,titletext='月照松间',reverse=False),gate_inscription='月照松间')
            assert node.node('Inscription').evalParm('text')=='月照松间' and g.findPrimGroup('timber_plaque_script')
            g=check('blank',dict(titletext=''),gate_inscription='')
            assert not g.findPrimGroup('timber_plaque_script')
            failure('没有所选构件',pick=5,shape=1)
            check('no_text',dict(pick=0,opening=0,plaque=0,unwrap=0,quality=0),gate_columns=2,gate_roofs=0)
            check('tiered',dict(pick=0,shape=0,opening=2,stepdown=.45,clear=3.2,center=3.4,flank=2.25,columnwidth=.65,quality=1,tile=0),gate_columns=6,gate_roofs=6)
            check('top',dict(timber.defaults(kind),pick=5,explode=.5,quality=2),export=True)
        else:
            check(kind+'_short',dict(pick=0,spans=6,length=7.,width=2.85,drop=1.6,arch=3.9,quality=0,unwrap=False,elevate=2.),
                  bridge_spans=1,base_level=2.)
            check(kind+'_piles',dict(spans=6,length=36.,width=5.6,support=1,abutments=False),bridge_spans=6)
            if kind==COVER:
                failure('没有所选构件',pick=4,left=0,right=0)
                check('rail_only',dict(pick=4,right=3,quality=1,railheight=1.27))
            else:
                check('peak',dict(pick=0,support=0,length=7.,rise=3.5,pattern=2,quality=1))
                failure('没有所选构件',pick=4,pattern=3)
                check('level',dict(pick=5,rise=0.,quality=2),bridge_rise=0.)
    (work/('stage.json' if stage else 'checks.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('PASS',len(report),'cases and expected diagnostics')
run()
