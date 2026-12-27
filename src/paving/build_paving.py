"""Run in a new hython process. Existing projects are only opened read-only."""
import sys,hou
from pathlib import Path
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent),str(SRC.parent/'rail')]
import build_rail as rb
import paving
OUT=ROOT/'work'/'paving'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::paving::1.0'
ASSET=(OUT/'NaPave.hda').as_posix()

def modules(d):
    code=(SRC/'paving.py').read_text(encoding='utf8')+'\n'+(SRC/'sop.py').read_text(encoding='utf8')
    compile(code,'NaPave PythonModule','exec')
    d.addSection('PythonModule',code)

HELP={
 'plan':'矩形长边沿 X 轴。输入折线使用单条开放水平线。合院的长度和宽度按墙中心线计算。',
 'radius':'内侧太窄时加大半径。相邻转角之间的直线太短时，拉开两个拐点或减小半径。',
 'level':'完成面最高点。输入折线时叠加到引导线高度。面层和垫层向下生成。',
 'size':'拼花按可用净宽缩小，实际直径记录在 pave_diameter。园路采用展开尺寸。',
 'reserve':'在合院中心预留给亭座的横向宽度。两侧拼花摆在余下净地的中间，铺地仍连续铺到亭子下方。',
 'opening':'门脚落地处的净宽。门洞内的路面在左右各退 2.5 厘米，留出门套余量。',
 'module':'金砖尽量保持正方形，余量平分到两侧。冰裂纹用它控制石块疏密。',
 'pick':'行走面省去砖缝与起伏。分件模式使用完整铺地的坐标。',
 'seed':'控制冰裂纹排布、逐块色差和表面高差。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(paving.PARAMS):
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
        pages.append(hou.FolderParmTemplate('napave_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def create_object():
    for name,rough in [('Stone',.596),('Joint',.92),('Pebble',.41)]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaPave_'+name)
        shader.parmTuple('basecolor').set((1.,1.,1.))
        shader.setParms({'basecolor_usePointColor':1,'rough':rough})
    return hou.node('/obj').createNode('geo','NaPave',run_init_scripts=False)

def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    obj=create_object()
    subnet=obj.createNode('subnet','Pave',run_init_scripts=False)
    form=subnet.createNode('python','GardenPave')
    form.setInput(0,subnet.indirectInputs()[0])
    normal=subnet.createNode('normal','PaveNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_PAVE')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaPave  中式园林铺地与园路',
                                   min_num_inputs=0,max_num_inputs=1)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    modules(d)
    sop.allowEditingOfContents()
    sop.node('GardenPave').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Pave',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),paving.defaults())
    for name,key,values in EXAMPLES:
        if '--only' in sys.argv and key not in sys.argv[sys.argv.index('--only')+1:]: continue
        print('EXAMPLE',key,flush=True)
        if key=='path':
            guide=obj.createNode('curve','Guide',exact_type_name=True)
            guide.setParms({'coords':'-7,0,3 -3,0,3 1,0,-2.5 5.4,0,-2.5 8,0,0','close':0})
            guide.setPosition(hou.Vector2(0.,1.52))
            sop.setInput(0,guide)
        if key=='court':
            # Reopen the existing two-object HIP in this fresh process. Only
            # the new combined demonstration is saved to the staging area.
            hou.hipFile.load((ROOT/'examples'/'NaWall_Court.hip').as_posix(),suppress_save_prompt=True)
            hou.hda.installFile(ASSET)
            rb.embed(next(x for x in hou.hda.definitionsInFile(ASSET) if x.nodeTypeName()==TYPE))
            obj=create_object()
            obj.setPosition(hou.Vector2(0.,-2.))
            sop=obj.createNode(TYPE,'Pave')
            rb.promote(obj,sop,interface(),paving.defaults())
            for objname,stem in [('NaWall','wall'),('NaRoof','pavilion')]:
                node=hou.node('/obj/'+objname).displayNode()
                rb.report(node)
                if '--hips-only' not in sys.argv: node.geometry().saveToFile((OUT/(stem+'.obj')).as_posix())
        obj.setParms(dict(paving.defaults(),**values))
        if key=='court':
            for k,expr in {'length':'ch("../NaWall/length")','width':'ch("../NaWall/depth")',
                           'inset':'ch("../NaWall/thick")*0.5+0.09','level':'ch("../NaWall/elevate")',
                           'opening':'ch("../NaWall/width")*ch("../NaWall/foot")'}.items():
                obj.parm(k).setExpression(expr,language=hou.exprLanguage.Hscript)
        try: rb.report(sop)
        except Exception:
            for item in sop.allSubChildren():
                if item.errors(): print(item.path(),item.errors(),flush=True)
            raise
        save(obj,name)
        if '--hips-only' not in sys.argv: sop.geometry().saveToFile((OUT/(key+'.obj')).as_posix())

EXAMPLES=[
 ('NaPave','lotus',{}),
 ('NaPave_Stone','stone',dict(length=7.82,width=3.813,pattern=0,flower=0,border=2,
      quality=2,rim=.231,module=.447,aspect=2.24,palette=0,seed=78,shift=2,chamfer=4.2)),
 ('NaPave_Brick','brick',dict(length=6.8,width=4.85,pattern=1,flower=0,border=3,
      rim=.302,module=.614,palette=2,joint=5.5,chamfer=3.1,seed=307)),
 ('NaPave_Pebble','pebble',dict(length=4.21,width=3.71,pattern=3,size=2.31,flower=2,
      palette=1,rim=.192,border=2,quality=2,cobble=.109,seed=102,joint=6.8)),
 ('NaPave_Path','path',dict(plan=2,width=2.16,pattern=2,module=.38,border=2,rim=.189,
      flower=1,petals=7,radius=2.47,spacing=5.78,size=1.45,palette=0,seed=44)),
 ('NaPave_Court','court',dict(plan=3,length=13.28,width=11.72,pattern=2,flower=1,petals=8,
      border=2,rim=.268,module=.585,aspect=1.79,aisle=2.36,reserve=6.52,size=2.49,lead=2.02,seed=361))
]
if __name__=='__main__': make()
