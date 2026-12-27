"""Build HDA and HIP examples in work/timber in an isolated hython session."""
import sys,hou
from pathlib import Path
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent),str(SRC.parent/'rail'),str(SRC.parent/'corridor')]
import build_rail as rb
import timber
from examples import EXAMPLES,TYPES
OUT=ROOT/'work'/'timber'
OUT.mkdir(parents=True,exist_ok=True)

def modules(d,kind):
    # Each asset embeds the shared profiles, not references to other installed HDAs.
    code=(SRC.parent/'roof.py').read_text(encoding='utf8').split('def cook(sop):')[0]
    d.addSection('roof_PythonModule',code)
    hall=(SRC.parent/'corridor'/'corridor.py').read_text(encoding='utf8')
    if kind!=timber.COVER: hall=hall[hall.index('def look('):]
    d.addSection('profiles.py',hall)
    main="""import types,toolutils
KIND=%r
roof=toolutils.createModuleFromSection(KIND+'_roof',kwargs['type'],'roof_PythonModule')
corridor=types.ModuleType(KIND+'_profiles')
corridor.roof=roof
corridor.mul=roof.mul
exec(kwargs['type'].definition().sections()['profiles.py'].contents(),vars(corridor))
"""%kind
    main+=(SRC/'timber.py').read_text(encoding='utf8')+'\n'+(SRC/'sop.py').read_text(encoding='utf8')
    compile(main,kind+' PythonModule','exec')
    d.addSection('PythonModule',main)
HELP={
 'spans':'在两个端支点之间均分，单跨不小于 3.6 米。桥太短时减少跨数。排桩平梁需至少两跨才有水中排桩。',
 'rise':'桥头路面以零为准，中点达到拱高。为限制坡度，最多取桥长的 10.75%。设为零可做平桥。',
 'arch':'拱肋两端相对于桥面下沉，受单跨长度和基底深度限制。中墩与拱脚位置同步更新。',
 'drop':'从桥头走面量到统一的基础底面。接地时也可关闭两端石台，使用自己的桥台。',
 'width':'铺板两边的总宽度，扶手、柱脚和长凳占用其中一部分。廊桥柱轴距两边各 0.42 米。',
 'fontfile':'选择本机的中文字体文件。默认使用 Windows 楷体。切换机器后可改用本机其他字体，或清空题字。',
 'titletext':'正常输入 1 至 12 个字。“从右向左读”会自动调整字序。留空生成素匾。',
 'clear':'地面到明间下额枋底部。两侧雀替和柱础会局部占用通行空间。',
 'extra':'在明间正反面加一对披檐。次间根据明间高度逐级退低。',
 'pick':'单独生成所需分件。行走碰撞面只覆盖桥面。关闭相应部件时请切回完整模型。',
 'quality':'轮廓档适合调尺寸。标准档增加瓦件，精雕档补充雕花、座脚和金属细部。',
 'explode':'只抬起瓦顶，导出完整模型前请复位。',
 'unwrap':'按主要面向生成可平铺的 UV 坐标。不可直接当作无重叠烘焙 UV。'
}
def interface(kind):
    pages=[]
    for idx,(title,items) in enumerate(timber.params(kind)):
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
            if key in HELP: p.setHelp(HELP[key])
            body.append(p)
        pages.append(hou.FolderParmTemplate(kind.lower()+'_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make(kind):
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,metal,rough in [('Wood',0.,.37),('Paper',0.,.82),('Wall',0.,.78),('Brass',.83,.316),('Tile',.0,.272),('Marble',.0,.6),('Stone',.0,.79),('Clay',0.,.71)]:
        shader=hou.node('/mat').createNode('principledshader::2.0',kind+'_'+name)
        shader.parmTuple('basecolor').set((1.,1.,1.))
        shader.setParms({'basecolor_usePointColor':1,'rough':rough,'metallic':metal})
    obj=hou.node('/obj').createNode('geo',kind,run_init_scripts=False)
    subnet=obj.createNode('subnet',kind[2:],run_init_scripts=False)
    form=subnet.createNode('python','Model')
    if kind==timber.GATE:
        font=subnet.createNode('font','Inscription')
        font.setParms(dict(type=2,hole=1,lod=1.4))
        divide=subnet.createNode('divide','LetterTriangles')
        divide.setInput(0,font)
        form.setInput(0,divide)
        font.setPosition(hou.Vector2(0,2.5))
        divide.setPosition(hou.Vector2(0,1.25))
    normal=subnet.createNode('normal','JoineryNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_MODEL')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    sop=subnet.createDigitalAsset(name=TYPES[kind],hda_file_name=(OUT/(kind+'.hda')).as_posix(),description=kind+'  '+timber.LABELS[kind],
                                   min_num_inputs=0,max_num_inputs=0)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface(kind)))
    modules(d,kind)
    sop.allowEditingOfContents()
    sop.node('Model').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    if kind==timber.GATE:
        font=sop.node('Inscription')
        font.parm('file').setExpression("hou.evalParm('../fontfile') if hou.evalParm('../plaque') and hou.evalParm('../titletext').strip() else 'Lato'",hou.exprLanguage.Python)
        font.parm('text').setExpression("""t=hou.evalParm('../titletext').strip()[:12] if hou.evalParm('../plaque') else ''
return t[::-1] if hou.evalParm('../reverse') else t""",hou.exprLanguage.Python)
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName(kind[2:],unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(kind),timber.defaults(kind))
    for group,suffix,key,values in EXAMPLES:
        if group!=kind: continue
        name=kind+suffix
        if '--only' in sys.argv and key not in sys.argv[sys.argv.index('--only')+1:]: continue
        print('EXAMPLE',key,flush=True)
        obj.setParms(dict(timber.defaults(kind),**values))
        try:
            rb.report(sop)
        except hou.OperationFailed:
            for item in sop.allSubChildren():
                if item.errors(): print(item.path(),item.errors(),flush=True)
            raise
        save(obj,name)
        if '--hips-only' not in sys.argv:
            sop.geometry().saveToFile((OUT/(key+'.obj')).as_posix())

if __name__=='__main__':
    for kind in TYPES:
        if '--asset' in sys.argv and kind!=sys.argv[sys.argv.index('--asset')+1]: continue
        make(kind)
