"""Build the survey sample and reusable Qing joinery, each in an isolated hython process."""
import hou,sys
from pathlib import Path
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent),str(SRC.parent/'rail'),str(SRC.parent/'stone')]
import study,kit
import build_rail as rb
OUT=ROOT/'work'/'qianqing'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::qianqing_study::5.0'
NAME='NaRoof_Qianqing'
def interface(source=study):
    pages=[]
    for idx,(title,items) in enumerate(source.PARAMS):
        body=[]
        for key,label,d,*meta in items:
            if type(d)==str:
                typ=hou.stringParmType.FileReference if key=='fontfile' else hou.stringParmType.Regular
                p=hou.StringParmTemplate(key,label,1,default_value=(d,),string_type=typ)
            elif type(d)==bool:
                p=hou.ToggleParmTemplate(key,label,default_value=d)
            elif isinstance(meta[0],tuple):
                choices=meta.pop(0)
                p=hou.MenuParmTemplate(key,label,tuple(str(i) for i in range(len(choices))),choices,default_value=d)
            else:
                a,b=meta[:2]
                meta=meta[2:]
                cls=hou.IntParmTemplate if isinstance(d,int) else hou.FloatParmTemplate
                p=cls(key,label,1,default_value=(d,),min=a,max=b,min_is_strict=True,max_is_strict=True)
            if meta: p.setConditional(hou.parmCondType.HideWhen,meta[0])
            if key in source.HELP: p.setHelp(source.HELP[key])
            body.append(p)
        pages.append(hou.FolderParmTemplate('qianqing_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def embed_sources(d,standalone=False,linked=False):
    def read(p): return (SRC/p).read_text(encoding='utf8')
    d.addSection('Roof_PythonModule',read('../roof.py').split('def cook(sop):')[0])
    d.addSection('QingFit.py',read('../qingfit.py'))
    common="""import toolutils,types
roof=toolutils.createModuleFromSection('qianqing_roof',kwargs['type'],'Roof_PythonModule')
qingfit=types.ModuleType('qing_fit')
qingfit.roof=roof
exec(kwargs['type'].definition().sections()['QingFit.py'].contents(),vars(qingfit))
"""
    if standalone:
        adapter=read('sop.py')
        code=common+adapter.split('def cook(')[0]+'def emit('+adapter.split('def emit(')[1]+'\n'+read('kit.py')
        compile(code,'QingFit','exec')
        d.addSection('PythonModule',code)
        return
    # NaStone and NaRail keep their own namespaces. No file-system imports at runtime.
    stone_source='\n'.join(read('../rail/'+s+'.py') for s in ('layout','carving','panels'))
    d.addSection('Stone.py',stone_source+'\n'+read('../stone/stone.py'))
    code=common+"""stone=types.ModuleType('qianqing_stone')
for name in 'X Y Z Mesh add sub mul ma pt dot cross unit seq lerp frame box circle bez clamp sin cos pi sqrt floor ceil tan atan2'.split():
    setattr(stone,name,getattr(roof,name))
exec(kwargs['type'].definition().sections()['Stone.py'].contents(),vars(stone))
"""
    code+='\n'.join(read(s+'.py') for s in ('survey','glaze','polychrome','brackets','roof_study','court','joinery','study','sop'))
    if linked:code+='\n'+read('qing.py')
    compile(code,'Qianqingmen','exec')
    d.addSection('PythonModule',code)

def make(standalone=False,linked=False):
    src=kit if standalone else study
    name='NaQingFit' if standalone else NAME
    kind='naroof::qing_fit::1.0' if standalone else TYPE
    label='NaRoof  清式门窗、五金与井口天花' if standalone else 'NaRoof  乾清门 · 实榻门、槛窗与天花 05'
    short='Fitout' if standalone else 'Qianqing'
    matprefix='Fit_' if standalone else 'QQ_'
    if linked:
        import qing
        src=qing.SimpleNamespace(PARAMS=qing.QPARAMS,HELP=qing.QHELP,defaults=qing.qdefaults)
        name,short,matprefix='NaQing','Assembly','Qing_'
        kind='naroof::qing_assembly::1.0'
        label='NaRoof  清式营造 · 柱网与分层组合'
    hou.hipFile.clear(suppress_save_prompt=True)
    for mat,rough in [('Tile',.297),('Marble',.638),('Wood',.441),('Stone',.787),('Brass',.336),
                      ('Clay',.67),('Glass',.246)]:
        sh=hou.node('/mat').createNode('principledshader::2.0',matprefix+mat)
        sh.parmTuple('basecolor').set((1.,1.,1.))
        sh.setParms(dict(basecolor_usePointColor=1,rough=rough,metallic=.76 if mat=='Brass' else 0.))
    obj=hou.node('/obj').createNode('geo',name,run_init_scripts=False)
    subnet=obj.createNode('subnet',short,run_init_scripts=False)
    model=subnet.createNode('python','Build')
    if linked:model.setInput(0,subnet.indirectInputs()[0])
    normal=subnet.createNode('normal','JoineryNormals')
    normal.setInput(0,model)
    normal.parm('cuspangle').set(38.)
    out=subnet.createNode('output','OUT_STUDY')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    node=subnet.createDigitalAsset(name=kind,hda_file_name=(OUT/(name+'.hda')).as_posix(),
                      description=label,min_num_inputs=0,max_num_inputs=int(linked))
    d=node.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface(src)))
    embed_sources(d,standalone,linked)
    node.allowEditingOfContents()
    method='qcook' if linked else 'cook'
    node.node('Build').parm('python').set(f'hou.pwd().parent().hdaModule().{method}(hou.pwd())')
    d.updateFromNode(node)
    node.matchCurrentDefinition()
    node.setName(short,unique_name=True)
    rb.embed(d)
    rb.promote(obj,node,interface(src),src.defaults())
    if linked:return obj,node
    details=[('frieze',dict(quality=2,pick=12)),('dougong',dict(quality=2,pick=13)),
             ('ridgewood',dict(quality=2,pick=14))]
    exports=details+[('angles',dict(quality=2,pick=9)),('timbers',dict(quality=2,pick=6)),
             ('gate',dict(quality=2)),('initial',{})]
    if '--eave-review' in sys.argv: exports=details
    if '--ridge-review' in sys.argv: exports=[('detail',dict(quality=2,pick=10))]
    if standalone:
        exports=[('fit',dict(quality=2)),('fitfive',dict(quality=2,layout=4,triple=True,finish=1,studgrid=2,openness=32.,lights=2)),
                 ('fitopen',dict(quality=2,layout=0,openness=62.,studgrid=3,finish=1)),('initial',{})]
    else:
        if '--fit-review' in sys.argv:exports=[]
        exports=[('doorwork',dict(quality=2,pick=15,openness=0.)),
                 ('sash',dict(quality=2,pick=16)),('coffer',dict(quality=2,pick=17))]+exports
    for label,values in exports:
        obj.setParms(dict(src.defaults(),**values))
        try: rb.report(node)
        except hou.OperationFailed:
            print(node.errors(),[a.errors() for a in node.allSubChildren()])
            raise
        if label!='initial':
            node.geometry().saveToFile((OUT/(label+'.obj')).as_posix())
        else:
            obj.setCurrent(True,clear_all_selected=True)
            hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
    print('BUILT',name)
if __name__=='__main__':
    if '--gate-only' not in sys.argv:make(True)
    if '--kit-only' not in sys.argv:make(False)
