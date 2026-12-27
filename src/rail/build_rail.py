"""Run in a fresh hython process. No files in use by the live Houdini session are edited."""
from pathlib import Path
import sys,os,ast,textwrap
sys.dont_write_bytecode=True
import hou
SRC=Path(__file__).resolve().parent
ROOT=SRC.parent.parent
sys.path[:0]=[str(SRC),str(ROOT/'src')]
import build as roof_builder
import layout
OUT=ROOT/'work'/'rail'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::stone_rail::1.0'
ASSET=(OUT/'NaRail.hda').as_posix()
def module_source():
    # Package the specific shared routines in the asset so no imports from the project are required at runtime.
    text=(ROOT/'src'/'roof.py').read_text(encoding='utf8')
    tree=ast.parse(text)
    mesh=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Mesh')
    stairs=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Pavilion')
    stair=next(x for x in stairs.body if isinstance(x,ast.FunctionDef) and x.name=='stair')
    head=text[:text.index('# The key is also')].replace('NaRoof • standalone Houdini SOP. Metres, Y up. Complete pavilions stand on Y=0.','NaRail. Standalone SOP. Metres, Y up.')
    parts=[head,ast.get_source_segment(text,mesh),textwrap.dedent(ast.get_source_segment(text,stair)).replace('def stair(','def stone_stairs(')]
    for path in ('layout.py','carving.py','panels.py','sop.py'):
        code=(SRC/path).read_text(encoding='utf8')
        # The offline import guards are not needed in the embedded module.
        for chunk in ast.parse(code).body:
            if isinstance(chunk,ast.If) and "globals()" in ast.unparse(chunk.test):
                code=code.replace(ast.get_source_segment(code,chunk),'')
        parts.append(code)
    result='\n\n'.join(parts)
    compile(result,'NaRail PythonModule','exec')
    return result

HELP={
 'mode':'直栏和折角的主边以原点为中心。沿输入折线时在每处折点立柱。沿 NaRoof 台基读取 03 版的铺地底层、入口和踏步，只输出栏杆。',
 'spacing':'按水平长度取整再均分，转角处共用一根望柱。过密时会减少分段。',
 'division':'只覆盖直栏或折角的第一条边。设为零时采用目标间距。',
 'height':'地面或踏面参考线到扶手顶部的垂直高度，柱头另计。',
 'level':'所有构件一起升降。台基联动时直接取上游高度。',
 'margin':'望柱中线距台基外沿的距离。较小时自动收小柱宽。',
 'opening':'独立围栏会给柱脚、抱鼓让出位置。短边无法容纳时先取消入口抱鼓，再限制开口。楼梯模式为两侧垂带石之间的踏步宽度。',
 'enddrums':'直栏和折角两端、输入开放线的端点以及楼梯下端可生成。短开口自动取消抱鼓，避免堵住通道。',
 'endcaps':'控制入口和楼梯下端的抱鼓石，需要同时开启端部抱鼓石。',
 'flights':'仅在沿 NaRoof 台基时生效。关闭后仍然给楼梯留出开口。',
 'panelratio':'华板上沿占栏杆总高的比例，越小则瓶形支撑之间的净空越大。',
 'uvs':'按面朝向进行等比例投影，适合重复石纹。不是无重叠光照贴图。',
 'pieces':'仅输出选中的构件。全局的柱位和栏板数记录整个布置。',
 'stone':'汉白玉或青白石使用石纹与底色。灰石素模不绑定石纹材质。单独使用 HDA 时保留颜色与平铺坐标。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(layout.PARAMS):
        body=[]
        for key,label,d,*meta in items:
            if not meta or type(d)==bool:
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
        pages.append(hou.FolderParmTemplate('narail_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def promote(obj,sop,pages,options):
    grp=obj.parmTemplateGroup()
    for folder in reversed(pages): grp.insertBefore((0,),folder)
    obj.setParmTemplateGroup(grp)
    for k in options: sop.parm(k).set(obj.parm(k))
    for key in options: assert obj.parm(key) is not None
    obj.setColor(hou.Color((.31,.475,.51)))
    obj.setDisplayFlag(True)
    sop.setDisplayFlag(True)
    sop.setRenderFlag(True)
def embed(definition):
    definition.copyToHDAFile('Embedded')
    hou.hda.installFile('Embedded')
    for d in hou.hda.definitionsInFile('Embedded'):
        d.setIsPreferred(True)
def report(node):
    node.cook(force=True)
    for a in [node]+list(node.allSubChildren()):
        if a.errors(): raise RuntimeError(a.path()+' '+str(a.errors()))
    g=node.geometry()
    print(node.type().name(),node.type().definition().libraryFilePath(),g.intrinsicValue('primitivecount'),g.boundingBox(),flush=True)
    assert g.intrinsicValue('primitivecount')>100
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    shader=hou.node('/mat').createNode('principledshader::2.0','NaRail_WhiteMarble')
    for stem,mapname in [('basecolor','diff'),('rough','rough')]:
        shader.parm(stem+'_useTexture').set(1)
        shader.parm(stem+'_texture').set('$HIP/materials/white_marble/white_marble_'+mapname+'_2k.jpg')
    shader.parmTuple('basecolor').set((.97,.97,.97))
    shader.setParms({'rough':.66,'ior':1.47,'basecolor_usePointColor':1})
    obj=hou.node('/obj').createNode('geo','NaRail',run_init_scripts=False)
    subnet=obj.createNode('subnet','Rail',run_init_scripts=False)
    form=subnet.createNode('python','Stonework')
    form.setInput(0,subnet.indirectInputs()[0])
    normal=subnet.createNode('normal','StoneNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_STONE')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    subnet.layoutChildren()
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaRail  汉白玉栏杆',
                                    min_num_inputs=0,max_num_inputs=1)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    d.addSection('PythonModule',module_source())
    sop.allowEditingOfContents()
    sop.node('Stonework').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Rail',unique_name=True)
    embed(d)
    promote(obj,sop,interface(),layout.defaults())
    report(sop)
    save(obj,'NaRail')
    # Second, separate example. Everything stays embedded, including a copy of the roof HDA.
    file=(ROOT/'assets/otls'/'NaRoof.hda').as_posix()
    hou.hda.installFile(file)
    embed(next(d for d in hou.hda.definitionsInFile(file) if d.nodeTypeName()=='naroof::roof::3.0'))
    roof=hou.node('/obj').createNode('geo','NaRoof',run_init_scripts=False)
    upper=roof.createNode('naroof::roof::3.0','Roof')
    promote(roof,upper,roof_builder.interface(),roof_builder.roof.defaults())
    roof.setParms({'roof':2,'sides':1,'radius':3.32,'palette':1,'overhang':1.39,'apron':1.38,
                   'podiumheight':.96,'tread':.34,'staircount':6,'stairwidth':2.32,'seatstyle':0,'postheight':3.46})
    report(upper)
    source=obj.createNode('object_merge','PLATFORM')
    source.setParms({'objpath1':'/obj/NaRoof/Roof','xformtype':1})
    sop.setInput(0,source)
    obj.setParms({'mode':6,'detail':1,'spacing':1.62,'height':.896,'postwidth':.191})
    obj.setPosition(hou.Vector2((2.6,0.)))
    roof.setPosition(hou.Vector2((0.,0.)))
    obj.layoutChildren()
    sop.setDisplayFlag(True)
    sop.setRenderFlag(True)
    report(sop)
    save(obj,'NaRail_Court')
if __name__=='__main__': make()
