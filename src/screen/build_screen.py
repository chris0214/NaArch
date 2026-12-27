"""Use a fresh hython process to assemble the embedded screen examples."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import hou
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent/'rail'),str(SRC.parent/'stone'),str(SRC.parent/'bridge'),str(SRC.parent)]
import build_rail as rb
import screen
import build_stone as sb
OUT=ROOT/'work'/'screen'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::screen::1.0'
ASSET=(OUT/'NaScreen.hda').as_posix()

def module_source():
    shared=rb.module_source()
    base=shared[:shared.index('def stone_stairs(')]
    axes=shared[shared.index('def axes('):shared.index('def platform(')]
    carve=shared[shared.index('def edge_box('):shared.index('def square_turn(')]
    uv=shared[shared.index('def box_uv('):shared.index('def cook(sop):')]
    code=(SRC/'screen.py').read_text(encoding='utf8').replace("if 'Relief' not in globals():\n    from carving import *","")
    body='\n\n'.join([base,'from math import dist\nfrom array import array\nimport hou',axes,carve,uv,code,
                      (SRC/'sop.py').read_text(encoding='utf8')])
    compile(body,'NaScreen PythonModule','exec')
    return body
HELP={
 'mode':'独立开间正面朝 +Z，地面在 Y=0。沿 NaRoof 柱网时接入完整亭子或柱网，输出新增的装修构件。',
 'swing':'只有明间中央两扇向外打开，外侧门扇不动。设置多个关键帧即可预览开合。',
 'doors':'每扇至少预留约 0.4 米，遇到窄柱距会自动减少到可容纳的偶数扇。',
 'awning':'绕窗扇上沿的水平轴向外支起。支杆落在横档上，开口太小时自动收起。',
 'remove':'移去下方整扇，保留窗框和槛墙。',
 'fanlight':'开间净高低于 2.12 米时自动取消横披。',
 'density':'棂格随可用范围整分，数值越小，棂格越密。冰裂纹种子独立可调。',
 'paper':'透空不生成任何背板。绢白与暖杏生成独立可筛选的薄片，和门窗一起开合。',
 'pick':'拆分时保持相同的尺寸和开合参数。面属性 leaf_id 区分扇，pivot 与 axis 记录转轴。',
 'pillars':'独立时可添加两端和相邻开间共用的立柱。沿已有柱网布置时不再生成柱子。',
 'flanks':'支摘窗、实墙、两者交替或留空。正面居中布门，背面可选第二道门。',
 'infill':'沿完整柱网时，在斗拱后面与雀替背后补封板。只有柱子时不添加悬空上板。封板归入固定框架。',
 'ornament':'素面只保留框线。缠枝莲或如意卷云用于绦环板，裙板带角花和团花。',
 'detail':'轮廓适合调整开间，省去五金与浮雕。精雕增加背面线脚、双层花瓣与卷草。',
 'sill':'设置从地面到窗下墙顶的高度，最高取当前开间净高的 41.1%。',
 'windows':'柱距较窄时自动减少窗列数，保留立框和铰链的空间。',
 'uvs':'在开合变换之前沿主要平面投影。适合平铺材质，烘焙光照需单独展开。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(screen.SCREEN_PARAMS):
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
        pages.append(hou.FolderParmTemplate('nascreen_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,metal,rough in [('Wood',0.,.37),('Paper',0.,.82),('Wall',0.,.78),('Brass',.83,.316)]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaScreen_'+name)
        shader.parmTuple('basecolor').set((1.,1.,1.))
        shader.setParms({'basecolor_usePointColor':1,'rough':rough,'metallic':metal})
    hou.node('/mat').layoutChildren()
    obj=hou.node('/obj').createNode('geo','NaScreen',run_init_scripts=False)
    subnet=obj.createNode('subnet','Screen',run_init_scripts=False)
    form=subnet.createNode('python','Woodwork')
    form.setInput(0,subnet.indirectInputs()[0])
    normal=subnet.createNode('normal','JoineryNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_SCREEN')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    subnet.layoutChildren()
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaScreen  中式门窗与墙体',
                                   min_num_inputs=0,max_num_inputs=1)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    d.addSection('PythonModule',module_source())
    sop.allowEditingOfContents()
    sop.node('Woodwork').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Screen',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),screen.screen_defaults())
    def settings(values):
        obj.setParms(dict(screen.screen_defaults(),**values))
        try:
            rb.report(sop)
        except hou.OperationFailed:
            for item in sop.allSubChildren():
                if item.errors(): print(item.path(),item.errors(),flush=True)
            raise
    def export(node,key):
        if '--hips-only' in sys.argv: return
        node.geometry().saveToFile((OUT/(key+'.obj')).as_posix())
    settings(dict(mode=3,swing=58.,awning=34.,windowmotif=3))
    save(obj,'NaScreen')
    export(sop,'facade')
    settings(dict(mode=0,detail=2))
    save(obj,'NaScreen_Door')
    export(sop,'door')
    settings(dict(mode=1,baywidth=3.02,palette=1,awning=52.,detail=2,windowmotif=3,
                  fanmotif=1,wallstyle=0,paper=2,seed=131))
    save(obj,'NaScreen_Window')
    export(sop,'window')
    settings(dict(mode=2,baywidth=3.16,height=2.87,wallstyle=1,palette=2))
    save(obj,'NaScreen_Wall')
    export(sop,'wall')
    # Embed standalone snapshots. The samples never depend on external live scenes.
    roof,upper=install('NaRoof','Roof','naroof::roof::3.0',rb.roof_builder.interface(),rb.roof_builder.roof.defaults())
    roof.setParms(dict(assembly=3,roof=1,bays=1,deepbays=2,width=10.36,depth=6.16,overhang=1.46,
                      palette=1,quality=1,postheight=3.12,seatstyle=0,spandrels=0,showbase=0,apron=1.49,access=2))
    stone,base=install('NaStone','Stone','naroof::stone::1.0',sb.interface(),sb.stone.stone_defaults())
    stone.setPosition(hou.Vector2((2.95,0.)))
    stone.setParms(dict(rise=1.16,opening=3.12,head=1,panel=1,gates=1,field=1,slopepanel=0,spacing=1.68,height=.837))
    for name,tex in [('Stone','rock_01'),('Marble','white_marble')]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaStone_'+name)
        for stem,mapname in [('basecolor','diff'),('rough','rough')]:
            shader.parm(stem+'_useTexture').set(1)
            shader.parm(stem+'_texture').set('$HIP/materials/'+tex+'/'+tex+'_'+mapname+'_2k.jpg')
        shader.parmTuple('basecolor').set((.98,.98,.98))
        shader.setParms({'rough':.74,'ior':1.48,'basecolor_usePointColor':1})
    hou.node('/mat').layoutChildren()
    stone.parm('shape').setExpression('if(ch("../NaRoof/roof")==2,ch("../NaRoof/sides"),0)')
    stone.parm('radius').setExpression('ch("../NaRoof/radius")+ch("../NaRoof/apron")')
    stone.parm('front').setExpression('if(ch("../NaRoof/roof")==2,2*ch("../NaRoof/radius"),ch("../NaRoof/width"))+2*ch("../NaRoof/apron")')
    stone.parm('deep').setExpression('if(ch("../NaRoof/roof")==2,2*ch("../NaRoof/radius"),min(ch("../NaRoof/depth"),ch("../NaRoof/width")-0.6))+2*ch("../NaRoof/apron")')
    roof.parm('podiumheight').set(stone.parm('rise'))
    roof.parm('ty').setExpression('detail("/obj/NaStone/Stone","stone_top",0)-ch("podiumheight")')
    obj.parm('ty').set(roof.parm('ty'))
    source=obj.createNode('object_merge','POST_LAYOUT')
    source.setParms({'objpath1':'/obj/NaRoof/Roof','xformtype':0})
    sop.setInput(0,source)
    obj.layoutChildren()
    sop.setDisplayFlag(True)
    sop.setRenderFlag(True)
    rb.report(upper)
    rb.report(base)
    settings(dict(mode=4,motif=1,windowmotif=0,fanmotif=2,swing=64.,awning=24.,
                  flanks=1,doors=1,windows=3,wallstyle=0,faceset=2))
    save(obj,'NaScreen_Hall')
    export(sop,'hall')
    export(base,'platform')
    export(upper,'roof')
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
