"""Build only into work/corridor using standalone hython. Bundle the NaRoof profiles."""
import sys,hou
from pathlib import Path
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent),str(SRC.parent/'rail')]
import build_rail as rb
import corridor
OUT=ROOT/'work'/'corridor'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::corridor::1.0'
ASSET=(OUT/'NaCorridor.hda').as_posix()

def modules(d):
    code=(SRC.parent/'roof.py').read_text(encoding='utf8').split('def cook(sop):')[0]
    d.addSection('roof_PythonModule',code)
    main="import toolutils\nroof=toolutils.createModuleFromSection('corridor_roof',kwargs['type'],'roof_PythonModule')\n"
    main+=(SRC/'corridor.py').read_text(encoding='utf8')+'\n'+(SRC/'sop.py').read_text(encoding='utf8')
    compile(main,'NaCorridor PythonModule','exec')
    d.addSection('PythonModule',main)

HELP={
 'path':'内置四种路径。输入折线模式读取第一输入的一条开放多边形，按顶点顺序搭建。Y 为路面标高。',
 'bay':'按水平长度估算开间数，转角与平坡相接的位置保留柱对，内侧较窄时自动减少柱数。',
 'length':'直廊全长、折廊转弯前长度，或爬山廊两端平台之间的水平 X 距离。',
 'rise':'负数向下。石阶按高差自动分级，坡段有坐凳的一侧自动替换为斜扶栏。',
 'flip':'反转内置廊的转弯方向，不会交换左右坐凳的参数。',
 'quality':'用轮廓档调整路径，再开标准档。精雕档增加瓦头花纹、柱脚和雀替的细部。',
 'width':'柱心到柱心。柱础、坐凳和边角会占用其中一部分宽度。',
 'entrance':'从路线起点全程连续编号。超出总间数时取最后一间。对应一间会去掉所选侧的坐凳或扶手。两端一直可通行。',
 'endpad':'端柱到铺地端头的长度。非零时至少容纳完整柱础，设为零可与已有平台贴接，请在外部托住端柱。',
 'base':'从路面向下量。统一落地时所有段底面平齐，等厚随坡则每级保持相同厚度。',
 'segment':'按转折或变坡划段。连续圆弧算一段。设为零显示全部。',
 'explode':'只抬起瓦顶和山花以便检查。拼装及模型导出前恢复零。',
 'pick':'行走碰撞面是贯通廊道的简化坡面，踏步被斜面取代，不含侧面和栏杆。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(corridor.PARAMS):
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
        pages.append(hou.FolderParmTemplate('nacorridor_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,metal,rough in [('Wood',0.,.37),('Paper',0.,.82),('Wall',0.,.78),('Brass',.83,.316),('Tile',.0,.272),('Marble',.0,.6),('Stone',.0,.79),('Clay',0.,.71)]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaCorridor_'+name)
        shader.parmTuple('basecolor').set((1.,1.,1.))
        shader.setParms({'basecolor_usePointColor':1,'rough':rough,'metallic':metal})
    obj=hou.node('/obj').createNode('geo','NaCorridor',run_init_scripts=False)
    subnet=obj.createNode('subnet','Corridor',run_init_scripts=False)
    form=subnet.createNode('python','Walkway')
    form.setInput(0,subnet.indirectInputs()[0])
    normal=subnet.createNode('normal','JoineryNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_CORRIDOR')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaCorridor  中式游廊',
                                   min_num_inputs=0,max_num_inputs=1)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    modules(d)
    sop.allowEditingOfContents()
    sop.node('Walkway').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Corridor',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),corridor.defaults())
    for name,key,values in EXAMPLES:
        if '--only' in sys.argv and key not in sys.argv[sys.argv.index('--only')+1:]: continue
        if key=='path':
            path=obj.createNode('curve','Guide',exact_type_name=True)
            path.setParms({'coords':'-10,0,3 -3.6,0,3 3.6,1.24,-3 10,1.24,-3','close':0})
            path.setPosition(hou.Vector2(0,1.5))
            sop.setInput(0,path)
        print('EXAMPLE',key,flush=True)
        obj.setParms(dict(corridor.defaults(),**values))
        try:
            rb.report(sop)
        except hou.OperationFailed:
            for item in sop.allSubChildren():
                if item.errors(): print(item.path(),item.errors(),flush=True)
            raise
        save(obj,name)
        if '--hips-only' not in sys.argv:
            sop.geometry().saveToFile((OUT/(key+'.obj')).as_posix())

EXAMPLES=[
 ('NaCorridor','bend',dict()),
 ('NaCorridor_Straight','straight',dict(path=0,quality=2,foot=2,scheme=2,gap=2,entrance=2,length=11.68)),
 ('NaCorridor_Arc','arc',dict(path=1,scheme=1,left=3,right=2,height=.723,flip=True,angle=127.,radius=8.65,post=2.32)),
 ('NaCorridor_Hill','hill',dict(path=3,rise=2.64,length=10.4,landing=3.5,foot=2,step=.155)),
 ('NaCorridor_Path','path',dict(path=4,scheme=1,foot=1,gap=3,entrance=1,bay=2.95))
]
if __name__=='__main__': make()
