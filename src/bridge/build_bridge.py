"""Use a fresh hython process to assemble the three embedded bridge examples."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import hou
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent/'rail'),str(SRC.parent)]
import build_rail as rb
import bridge
OUT=ROOT/'work'/'bridge'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::bridge::1.0'
ASSET=(OUT/'NaBridge.hda').as_posix()

def module_source():
    shared=rb.module_source().split('def cook(sop):')[0]
    shared=shared[:shared.index('def read_source(')]+shared[shared.index('def box_uv('):]
    text=(SRC/'bridge.py').read_text(encoding='utf8').replace("if 'Rail' not in globals():\n    from panels import *","")
    result='\n\n'.join([shared,text,(SRC/'sop.py').read_text(encoding='utf8')])
    compile(result,'NaBridge PythonModule','exec')
    return result

HELP={
    'kind':'桥沿 X 轴布置，Y 轴向上。平桥采用整跨石梁，拱桥按净跨和拱高推算圆弧。',
    'targetlen':'量两端铺地外沿之间的水平距离。固定两端桥台、桥墩和分孔比例后，反求可用净跨。基础外挑不计入间距。',
    'grade':'设为 1 时等跨。偶数孔保留中间两个等宽主孔，两端按孔位对称缩小。',
    'wing':'从最外孔的内缘量至桥头，桥长还包括所有桥孔和中间墩身。',
    'lift':'两端水平，中段起伏。为限制过陡的坡，实际值最多为单侧坡长的 38%。石层厚度不足时会自动抬高两端。',
    'ring':'相邻券石过近时自动减薄，实际厚度见全局属性 arch_depth。',
    'pitch':'沿内弧取接近的奇数块，让锁石居中。轮廓模式只显示拱圈。',
    'spacing':'按半桥长度均分，桥面与栏杆共用分段点，切换输出时分段不变。',
    'smoothback':'开启后桥面和栏板沿同一弧线细分。若用栏杆中心线外接 NaRail，请关闭以便直栏和桥面贴合。',
    'rails':'只控制完整石桥的组合。单独输出栏杆或中心线时仍保留栏杆布置。',
    'mapping':'生成按米平铺的石纹坐标。独立使用 HDA 时可在下游按组绑定材质。',
    'part':'中心线可接 NaRail 的沿输入折线模式。碰撞体保留桥面坡度，不包括两侧栏杆。',
    'datum':'用于对接路面、水岸或场景中的基准点。整体升降在对齐后生效。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(bridge.BRIDGE_PARAMS):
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
        pages.append(hou.FolderParmTemplate('nabridge_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,tex in [('Stone','rock_01'),('Marble','white_marble')]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaBridge_'+name)
        for stem,mapname in [('basecolor','diff'),('rough','rough')]:
            shader.parm(stem+'_useTexture').set(1)
            shader.parm(stem+'_texture').set('$HIP/materials/'+tex+'/'+tex+'_'+mapname+'_2k.jpg')
        shader.parmTuple('basecolor').set((.98,.98,.98))
        shader.setParms({'rough':.74,'ior':1.48,'basecolor_usePointColor':1})
    hou.node('/mat').layoutChildren()
    obj=hou.node('/obj').createNode('geo','NaBridge',run_init_scripts=False)
    subnet=obj.createNode('subnet','Bridge',run_init_scripts=False)
    form=subnet.createNode('python','Stonework')
    normal=subnet.createNode('normal','StoneNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_BRIDGE')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    subnet.layoutChildren()
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaBridge  中式石桥',
                                   min_num_inputs=0,max_num_inputs=0)
    d=sop.type().definition()
    d.setIcon('SOP_sweep')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    d.addSection('PythonModule',module_source())
    sop.allowEditingOfContents()
    sop.node('Stonework').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Bridge',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),bridge.bridge_defaults())
    for name,settings in [
        ('NaBridge',{}),
        ('NaBridge_Multi',dict(kind=2,count=3,grade=.69,middle=5.8,ratio=.415,lift=1.33,wing=1.85,
                               head=1,road=3.68,spacing=1.51,paving=2)),
        ('NaBridge_Flat',dict(kind=0,bays=3,wing=1.17,pier=.82,road=2.86,head=0,panel=2,
                              clear=1.51,spacing=1.42,paving=0,height=.83))]:
        obj.setParms(dict(bridge.bridge_defaults(),**settings))
        rb.report(sop)
        save(obj,name)
        sop.geometry().saveToFile((OUT/({'NaBridge':'single','NaBridge_Multi':'multi','NaBridge_Flat':'flat'}[name]+'.obj')).as_posix())
if __name__=='__main__': make()
