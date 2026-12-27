"""Build only into work/wall using standalone hython. Bundle the NaRoof profiles."""
import sys,hou
from pathlib import Path
sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent),str(SRC.parent/'rail')]
import build_rail as rb
sys.path.insert(0,str(SRC.parent/'screen'))
import wall
OUT=ROOT/'work'/'wall'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::wall::1.0'
ASSET=(OUT/'NaWall.hda').as_posix()

def modules(d):
    code=(SRC.parent/'roof.py').read_text(encoding='utf8').split('def cook(sop):')[0]
    d.addSection('roof_PythonModule',code)
    main="import toolutils\nroof=toolutils.createModuleFromSection('wall_roof',kwargs['type'],'roof_PythonModule')\n"
    patterns=(SRC.parent/'screen'/'screen.py').read_text(encoding='utf8')
    main+='from random import Random\nfrom collections import defaultdict\n'
    main+=patterns[patterns.index('def bisect_cell('):patterns.index('HARDWARE=')]+'\n'
    main+=(SRC/'wall.py').read_text(encoding='utf8')+'\n'+(SRC/'sop.py').read_text(encoding='utf8')
    compile(main,'NaWall PythonModule','exec')
    d.addSection('PythonModule',main)

HELP={
 'plan':'按路线顶点顺序编号。直墙从左到右，三面围合的正面是第 2 段，四面合院的正面是第 1 段。',
 'gate':'月洞门保持圆形，依据门洞最宽处和门脚比例计算净高。其余门洞可单调高度。',
 'center':'从所选墙段的起点开始量。靠近端头时会为墙垛和门套留边，实际比例见 gate1_fraction。',
 'foot':'门脚落地处净宽除以洞口最宽处。圆角方门底部没有收窄。',
 'gateside':'从 1 开始编号，超过墙段数时取最后一段。合院可在相对面再开一处门。',
 'windows':'先给门洞、墙垛和端头留出空间，再按窗距分配漏窗。不够放完整一扇的短段留白。',
 'shape':'逐窗轮换依次组合圆、八角、海棠和圆角方窗。',
 'pattern':'棂花沿窗洞实切。透空不设棂可以只保留洞口与窗套。',
 'capping':'起伏云墙沿每一墙段分别起伏，转角共用同一条收口线。墙身高度不含墙帽。',
 'pick':'简化阻挡墙保留可通行的门洞，封住漏窗。单独输出时可以按构件分配材质。',
 'segment':'只看一段时仍保留原始坐标。拼整墙请把段号设为零。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(wall.PARAMS):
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
        pages.append(hou.FolderParmTemplate('nawall_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,metal,rough in [('Wood',0.,.37),('Paper',0.,.82),('Wall',0.,.78),('Brass',.83,.316),('Tile',.0,.272),('Marble',.0,.6),('Stone',.0,.79),('Clay',0.,.71)]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaWall_'+name)
        shader.parmTuple('basecolor').set((1.,1.,1.))
        shader.setParms({'basecolor_usePointColor':1,'rough':rough,'metallic':metal})
    obj=hou.node('/obj').createNode('geo','NaWall',run_init_scripts=False)
    subnet=obj.createNode('subnet','Wall',run_init_scripts=False)
    form=subnet.createNode('python','GardenWall')
    form.setInput(0,subnet.indirectInputs()[0])
    normal=subnet.createNode('normal','WallNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_WALL')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaWall  中式院墙与园林门洞',
                                   min_num_inputs=0,max_num_inputs=1)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    modules(d)
    sop.allowEditingOfContents()
    sop.node('GardenWall').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Wall',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),wall.defaults())
    for name,key,values in EXAMPLES:
        if '--only' in sys.argv and key not in sys.argv[sys.argv.index('--only')+1:]: continue
        if key=='path':
            path=obj.createNode('curve','Guide',exact_type_name=True)
            path.setParms({'coords':'-8,0,2.5 -2.6,0,2.5 2.6,0,-2.5 8,0,-2.5','close':0})
            path.setPosition(hou.Vector2(0,1.5))
            sop.setInput(0,path)
        if key=='court':
            sop.setInput(0,None)
            if obj.node('Guide'): obj.node('Guide').destroy()
            file=(ROOT/'assets/otls'/'NaRoof.hda').as_posix()
            hou.hda.installFile(file)
            rb.embed(next(d for d in hou.hda.definitionsInFile(file) if d.nodeTypeName()=='naroof::roof::3.0'))
            obj2=hou.node('/obj').createNode('geo','NaRoof',run_init_scripts=False)
            obj2.setPosition(hou.Vector2(3.,0.))
            pavilion=obj2.createNode('naroof::roof::3.0','Pavilion')
            pavilion.setParms(dict(assembly=3,roof=2,sides=1,quality=1,palette=1,radius=2.06,postheight=2.47,
                   overhang=.949,lift=.609,diameter=.285,apron=.63,podiumheight=.459,staircount=3,
                   reach=.48,access=2,stairwidth=1.93,footstyle=1))
            pavilion.setDisplayFlag(True)
            pavilion.setRenderFlag(True)
            obj2.setDisplayFlag(True)
            rb.report(pavilion)
            if '--hips-only' not in sys.argv: pavilion.geometry().saveToFile((OUT/'pavilion.obj').as_posix())
        print('EXAMPLE',key,flush=True)
        obj.setParms(dict(wall.defaults(),**values))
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
 ('NaWall','moon',{}),
 ('NaWall_Begonia','begonia',dict(gate=2,quality=2,capping=2,waves=1,wave=.345,paint=1,length=9.4,width=2.69,
    doorheight=2.51,shape=0,pattern=4,winwidth=1.46,winy=1.57,spacing=3.4,trim=.175,seed=15)),
 ('NaWall_Oct','oct',dict(plan=1,depth=6.8,length=10.35,gate=3,paint=2,doorheight=2.45,width=2.398,foot=.57,
    center=.427,shape=1,pattern=3,winwidth=1.25,winy=1.48,spacing=2.37,turn=90.,peak=.235)),
 ('NaWall_Window','windows',dict(gate=0,quality=2,length=9.76,height=2.62,winy=1.34,winwidth=1.34,
    spacing=2.28,socle=.358,shape=4,pattern=5,peak=.133,bar=.032)),
 ('NaWall_Path','path',dict(plan=4,gate=4,gateside=2,width=2.05,doorheight=2.32,shape=2,pattern=2,
    capping=2,waves=1,wave=.29,length=11.,spacing=2.4,paint=0,peak=.112)),
 ('NaWall_Court','court',dict(plan=3,length=13.28,depth=11.72,height=2.87,width=2.67,foot=.541,trim=.193,
    gate=1,rear=True,shape=4,pattern=5,spacing=3.06,winwidth=1.32,winy=1.504))
]
if __name__=='__main__': make()
