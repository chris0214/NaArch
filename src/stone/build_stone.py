"""Use a fresh hython process to assemble the embedded stone examples."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import hou
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent/'rail'),str(SRC.parent/'bridge'),str(SRC.parent)]
import build_rail as rb
import stone
import build_bridge as bb
OUT=ROOT/'work'/'stone'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::stone::1.0'
ASSET=(OUT/'NaStone.hda').as_posix()

def module_source():
    shared=rb.module_source().split('def cook(sop):')[0]
    shared=shared[:shared.index('def read_source(')]+shared[shared.index('def box_uv('):]
    text=(SRC/'stone.py').read_text(encoding='utf8').replace("if 'Rail' not in globals():\n    from panels import *","")
    result='\n\n'.join([shared,text,(SRC/'sop.py').read_text(encoding='utf8')])
    compile(result,'NaStone PythonModule','exec')
    return result

HELP={
    'mode':'台基以原点为中心，正面沿 +Z。独立石阶顶端在 Z=0，沿 +Z 向下。接桥模式只输出新石阶，可与原桥合并。',
    'rise':'每层高度乘以台基层数得到总高。独立石阶使用此值作为总高。接桥模式取桥头路面和地面的高差。',
    'tiers':'输入尺寸为最高一层。下层向四周退让，留出上层石阶、抱鼓和层间平台。',
    'rest':'两层之间，扣除上层踏面进深后留出的宽度。抱鼓和栏杆会占用部分余量。',
    'stairsizing':'在目标高度附近选整数级，最后一级与台面齐平。指定级数后，调整台高会等分每级高度。',
    'opening':'两垂带之间包含御路石。靠近台基转角时为了容纳角柱会自动限宽，实际净宽见 stone_opening。',
    'slopepanel':'两侧各留至少 0.685 米踏步，不足时先缩窄御路石，低于 0.46 米时取消。',
    'ground':'默认接到桥基底面。若河岸高于桥基，可勾选并指定地面标高。',
    'detail':'轮廓用于调形，标准增加束腰、莲瓣、铺石与浮雕，精雕增加花蕊、叶片和柱身细节。',
    'outputpart':'行走碰撞体用简化斜坡代替踏步。接桥模式只输出新加的构件。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(stone.STONE_PARAMS):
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
        pages.append(hou.FolderParmTemplate('nastone_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,tex in [('Stone','rock_01'),('Marble','white_marble')]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaStone_'+name)
        for stem,mapname in [('basecolor','diff'),('rough','rough')]:
            shader.parm(stem+'_useTexture').set(1)
            shader.parm(stem+'_texture').set('$HIP/materials/'+tex+'/'+tex+'_'+mapname+'_2k.jpg')
        shader.parmTuple('basecolor').set((.98,.98,.98))
        shader.setParms({'rough':.74,'ior':1.48,'basecolor_usePointColor':1})
    hou.node('/mat').layoutChildren()
    obj=hou.node('/obj').createNode('geo','NaStone',run_init_scripts=False)
    subnet=obj.createNode('subnet','Stone',run_init_scripts=False)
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
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaStone  石阶与须弥座',
                                   min_num_inputs=0,max_num_inputs=1)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    d.addSection('PythonModule',module_source())
    sop.allowEditingOfContents()
    sop.node('Stonework').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Stone',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),stone.stone_defaults())
    def settings(values):
        obj.setParms(dict(stone.stone_defaults(),**values))
        rb.report(sop)
    def export(node,key):
        if '--hips-only' in sys.argv: return
        node.geometry().saveToFile((OUT/(key+'.obj')).as_posix())
    settings({})
    save(obj,'NaStone')
    export(sop,'terrace')
    settings(dict(mode=1,rise=1.73,opening=4.16,carpet=1.38,detail=2,carved=2,height=.91))
    save(obj,'NaStone_Steps')
    export(sop,'steps')
    settings(dict(mode=2,shape=2,radius=2.85,rise=1.23,field=2,rails=False,detail=1))
    export(sop,'octagon')
    settings(dict(tiers=2,front=7.56,deep=4.56,rise=.96,rest=1.12,opening=3.12,
                  tread=.313,head=1,panel=0,carved=0,field=1,spacing=1.74))
    save(obj,'NaStone_Double')
    export(sop,'double')
    # A live pavilion with its former platform disabled.
    settings(dict(shape=1,radius=4.44,rise=1.26,opening=2.42,head=1,spacing=1.43,
                  slopepanel=0,field=1,carved=0))
    pavilion,upper=install('NaRoof','Roof','naroof::roof::3.0',rb.roof_builder.interface(),rb.roof_builder.roof.defaults())
    pavilion.setParms(dict(assembly=3,roof=2,sides=1,palette=1,quality=1,overhang=1.32,postheight=3.14,
                           apron=1.30,seatstyle=0,showbase=0,access=1))
    pavilion.parm('radius').setExpression('if(ch("../NaStone/shape")==0,min(ch("../NaStone/front"),ch("../NaStone/deep"))/2,ch("../NaStone/radius"))-ch("apron")')
    pavilion.parm('podiumheight').setExpression('ch("../NaStone/rise")')
    pavilion.parm('sides').set(obj.parm('shape'))
    pavilion.parm('ty').setExpression('detail("/obj/NaStone/Stone","stone_top",0)-ch("podiumheight")')
    rb.report(upper)
    save(obj,'NaStone_Court')
    export(sop,'court')
    export(upper,'pavilion')
    # Reopen the clean standalone example in this disposable process.
    hou.hipFile.load((OUT/'NaStone.hip').as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaStone')
    sop=obj.displayNode()
    road,bridge=install('NaBridge','Bridge','naroof::bridge::1.0',bb.interface(),bb.bridge.bridge_defaults())
    road.setParms(dict(kind=1,opening=5.9,wing=2.02,road=3.18,ratio=.317,ring=.322,lift=1.33,
                       spring=.83,drums=0,height=.89,head=2,postwidth=.197,panel=1,side=0))
    for mat in ('Stone','Marble'):
        hou.node('/mat').copyItems((hou.node('/mat/NaStone_'+mat),))[0].setName('NaBridge_'+mat)
    rb.report(bridge)
    source=obj.createNode('object_merge','BRIDGE_INPUT')
    source.setParms({'objpath1':'/obj/NaBridge/Bridge','xformtype':1})
    sop.setInput(0,source)
    obj.setParms(dict(mode=3,carpet=.92,pattern=2))
    for key in ('height','postwidth','head','panel','spacing'): obj.parm(key).set(road.parm(key))
    obj.layoutChildren()
    sop.setDisplayFlag(True)
    sop.setRenderFlag(True)
    rb.report(sop)
    save(obj,'NaStone_Bridge')
    export(sop,'link')
    export(bridge,'bridge')
def install(name,sopname,typeid,pages,opts):
    path=(ROOT/'assets/otls'/(name+'.hda')).as_posix()
    hou.hda.installFile(path)
    rb.embed(next(d for d in hou.hda.definitionsInFile(path) if d.nodeTypeName()==typeid))
    item=hou.node('/obj').createNode('geo',name,run_init_scripts=False)
    sub=item.createNode(typeid,sopname)
    rb.promote(item,sub,pages,opts)
    item.setPosition(hou.Vector2((-2.85,0.)))
    return item,sub
if __name__=='__main__': make()
