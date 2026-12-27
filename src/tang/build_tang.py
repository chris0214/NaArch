"""Rebuild NaTang in hython. All output stays in work/tang until verified."""
import hou,sys
from pathlib import Path
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent),str(SRC.parent/'rail'),str(SRC.parent/'stone')]
import tang
import build_rail as rb
OUT=ROOT/'work'/'tang'/'final'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::tang_hall::1.7'
NAME='NaTang'
def interface(source=tang):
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
        pages.append(hou.FolderParmTemplate('tang_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def embed_sources(d):
    def read(p): return (SRC/p).read_text(encoding='utf8')
    d.addSection('Roof_PythonModule',read('../roof.py').split('def cook(sop):')[0])
    adapter=read('../qianqing/sop.py')
    code="""import toolutils
roof=toolutils.createModuleFromSection('tang_roof',kwargs['type'],'Roof_PythonModule')
"""
    assert 'box_uv(uv,m.points,face[::-1],.565)' in adapter
    adapter=adapter.replace('box_uv(uv,m.points,face[::-1],.565)','wood_uv(uv,m,face[::-1],box_uv)')
    code+=read('tang_joinery.py')+'\n'+read('tang_wood.py')+'\n'+read('tang_frame.py')+'\n'+read('tang_bearings.py')+'\n'+read('tang_ends.py')+'\n'+read('tang_eaves.py')+'\n'+read('tang.py')+'\n'+adapter.split('def cook(')[0]+'def emit('+adapter.split('def emit(')[1]
    code+="""
def cook(sop):
    geo=sop.geometry()
    geo.clear()
    o={name:sop.parent().evalParm(name) for name in defaults()}
    parts,info=generate(o)
    emit(geo,parts,info,o,look,'tang_','Tang_')
"""
    compile(code,'NaTang','exec')
    d.addSection('PythonModule',code)

def make():
    src,name,kind,short,matprefix=tang,NAME,TYPE,'Hall','Tang_'
    label='NaRoof  唐式殿堂 · 南禅寺与佛光寺'
    hou.hipFile.clear(suppress_save_prompt=True)
    for mat,rough in [('Tile',.68),('Marble',.638),('Wood',.441),('Stone',.787),('Brass',.336),
                      ('Clay',.67),('Glass',.246)]:
        sh=hou.node('/mat').createNode('principledshader::2.0',matprefix+mat)
        sh.parmTuple('basecolor').set((1.,1.,1.))
        sh.setParms(dict(basecolor_usePointColor=1,rough=rough,metallic=.76 if mat=='Brass' else 0.))
    obj=hou.node('/obj').createNode('geo',name,run_init_scripts=False)
    subnet=obj.createNode('subnet',short,run_init_scripts=False)
    model=subnet.createNode('python','Build')
    normal=subnet.createNode('normal','JoineryNormals')
    normal.setInput(0,model)
    normal.parm('cuspangle').set(38.)
    out=subnet.createNode('output','OUT_TANG')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    node=subnet.createDigitalAsset(name=kind,hda_file_name=(OUT/(name+'.hda')).as_posix(),
                      description=label,min_num_inputs=0,max_num_inputs=0)
    d=node.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface(src)))
    embed_sources(d)
    node.allowEditingOfContents()
    method='cook'
    node.node('Build').parm('python').set(f'hou.pwd().parent().hdaModule().{method}(hou.pwd())')
    d.updateFromNode(node)
    node.matchCurrentDefinition()
    node.setName(short,unique_name=True)
    rb.embed(d)
    rb.promote(obj,node,interface(src),src.defaults())
    for f,tag,label in ((0,'nan','Nanchan'),(1,'fo','Foguang')):
        settings=dict(src.defaults(),model=f)
        if '--fo-only' in sys.argv and not f:continue
        details=[('focorner',dict(pick=12)),('fowing',dict(pick=13,quality=2)),
                 ('fofield',dict(pick=14)),('forafters',dict(pick=15,ceiling=False)),
                 ('fofive',dict(nbays=2,deep=.92,edge=.87,wide=1.04,over=1.14,corner=.62,quality=1))]
        studies=[(tag+title,dict(pick=view,quality=2,spread=sep)) for title,view,sep in (
            ('block',16,0.),('join',17,0.),('apart',17,21.),('ling',18,13.),
            ('beam',19,0.),('ridge',20,0.),('mitre',21,0.))]
        joints=[(tag+title,dict(pick=view,quality=2,jointlift=sep)) for title,view,sep in (
            ('trip',22,29.),('lock',22,0.),('two',23,20.),('tier',26,0.),
            ('high',24,20.),('highfit',24,0.),('round',25,21.),
            *([('tails',27,24.),('seat',27,0.)] if f else [('dowel',28,13.)]))]
        timber=[(tag+title,dict(pick=view,quality=2,framegap=sep)) for title,view,sep in (
            ('brace',31,0.),('bracelift',31,18.),('tie',32,0.),('tieapart',32,13.),
            ('post',33,0.),('postopen',33,13.),*([('silver',29,0.),('slide',29,17.),
            ('splice',30,0.),('split',30,18.),('back',34,0.),('deck',34,20.),
            ('hump',35,0.),('wedges',35,12.)] if not f else []))]
        bearing=[(tag+title,dict(pick=view,quality=2,framegap=sep,ceiling=False)) for title,view,sep in (
                 [('stand',38,0.),('open',38,14.)] if f else
                 [('through',36,0.),('tiered',36,16.),('roundfit',37,0.),('keyed',37,21.),('long',19,0.)])]
        bearing.append((tag+'frame',dict(pick=1,quality=2,framegap=0.,ceiling=False)))
        ends=[(tag+title,dict(pick=view,quality=2,framegap=sep,ceiling=False)) for title,view,sep in (
              [('inside',39,0.),('stack',39,9.),('side',40,0.),('mitred',41,0.),('spokes',41,12.),
               ('between',42,0.),('hipend',43,0.),('hipapart',43,28.)] if f else
              [('return',44,0.),('spread',44,21.)])]
        ends.extend([(tag+'frame',dict(pick=1,quality=2,ceiling=False,framegap=0.)),
                     (tag+'skeleton',dict(pick=8,quality=2,ceiling=False))])
        if f:ends.extend([('foceiling',dict(pick=1,quality=2,ceiling=True)),
                          ('fofiveend',dict(nbays=2,pick=1,edge=.85,deep=.95,wide=.89,ceiling=False))])
        finals=[(tag,dict(quality=2))]
        if not f:finals.append(('nanentry',dict(quality=1,doorangle=38.)))
        archive=(ends if '--ends' in sys.argv else [])+(bearing if '--bearings' in sys.argv else [])+timber+joints+studies+(details if f else [])+[
                    (tag+'set',dict(pick=3,quality=2)),(tag+'frame',dict(pick=1,ceiling=False)),
                    (tag,dict(quality=1 if '--draft' in sys.argv else 2)),('',{})]
        for shot,extra in (finals+[('',{})] if '--final' in sys.argv else archive):
            if '--ends' in sys.argv and shot and (shot,extra) not in ends:continue
            if '--bearings' in sys.argv and shot:
                if shot not in [k for k,_ in bearing] or (shot==tag+'frame' and 'framegap' not in extra):continue
            if '--frame' in sys.argv and shot not in [k for k,_ in timber]+['']:continue
            if '--detail' in sys.argv and shot not in [k for k,_ in joints]+['focorner','']:continue
            if '--samples' in sys.argv and shot not in [k for k,_ in studies]+[tag+'set','focorner']:continue
            if '--draft' in sys.argv and shot=='fofive':continue
            if '--no-export' in sys.argv and shot:continue
            if '--nan-frame-update' in sys.argv and shot and shot not in ('nan','nanframe'):continue
            obj.setParms(dict(settings,**extra))
            try:
                node.cook(force=True)
                if node.errors():raise RuntimeError(node.errors())
                geo=node.geometry()
                print('COOK',shot or label,geo.intrinsicValue('primitivecount'),geo.attribValue('tang_tiles'),flush=True)
            except Exception:
                print([a.errors() for a in node.allSubChildren()],flush=True)
                raise
            if shot:
                geo.saveToFile((OUT/(shot+'.obj')).as_posix())
                print('EXPORTED',shot,flush=True)
            else:
                obj.setCurrent(True,clear_all_selected=True)
                hou.hipFile.save((OUT/(name+'_'+label+'.hip')).as_posix(),save_to_recent_files=False)
    print('BUILT',name,flush=True)
if __name__=='__main__':make()
