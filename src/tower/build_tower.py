"""Use a fresh hython process to assemble the embedded tower examples."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import hou
SRC=Path(__file__).resolve().parent
ROOT=SRC.parents[1]
sys.path[:0]=[str(SRC),str(SRC.parent/'screen'),str(SRC.parent/'rail'),str(SRC.parent/'stone'),str(SRC.parent/'bridge'),str(SRC.parent)]
import build_rail as rb
import build_screen as wb
import tower
import build_stone as sb
OUT=ROOT/'work'/'tower'
OUT.mkdir(parents=True,exist_ok=True)
TYPE='naroof::tower::1.0'
ASSET=(OUT/'NaTower.hda').as_posix()

def modules(d):
    # Snapshot these engines in separate modules. No imports from disk when using the HDA.
    roof_src=(SRC.parent/'roof.py').read_text(encoding='utf8').split('def cook(sop):')[0]
    code={'roof':roof_src,'stone':sb.module_source().split('def bridge_input(')[0],
          'screen':wb.module_source().split('def roof_input(')[0]}
    main='import toolutils\n'
    for k,src in code.items():
        compile(src,k,'exec')
        d.addSection(k+'_PythonModule',src)
        main+=f"{k}=toolutils.createModuleFromSection('tower_{k}',kwargs['type'],'{k}_PythonModule')\n"
    body=(SRC/'tower.py').read_text(encoding='utf8').replace("if 'roof' not in globals():\n    import roof, screen, stone","")
    main+='\n'+body+'\n'+(SRC/'sop.py').read_text(encoding='utf8')
    compile(main,'Tower PythonModule','exec')
    d.addSection('PythonModule',main)

HELP={
 'levels':'从一层到四层。每加一层，增设一圈腰檐、平座和回廊。首层标高由台基决定。',
 'retreat':'单边收进，面阔与进深各减少两倍。保留顶层柱圈与平座接缝，过大时自动限制。实际值见 effective_retreat。',
 'quality':'先用轮廓调体量，再切标准或精雕。精雕时建议先单看一层或一类构件。',
 'reach':'平座外沿到腰檐滴水线的水平距离。腰檐向内只铺到上层平座，中央无瓦面。',
 'walkwidth':'从上层檐柱轴线向外量到木楼板边缘，栏杆位于外沿内侧。转角共用望柱。',
 'walls':'按整层控制门窗。敞开层改用柱头雀替。封闭层由柱距确定每间宽度。',
 'upswing':'门扇外开。廊道狭窄时会按当前可用宽度减小角度，实值见对应楼层的 swing 属性。',
 'pick':'可按构件拆分。碰撞体只含楼面、室外石阶与开启的木梯斜坡，保留梯井。',
 'stair':'在所有上层楼板的同一位置开洞，加入折返木梯、半层平台和洞口护栏。梯井按顶层柱圈计算。',
 'level':'筛出指定楼层，保留原标高。腰檐属于下层，平座、栏杆属于上层。台基随首层。',
 'separate':'把每层连同本层的构件整体抬高，查看层间关系。归零后恢复装配。',
 'overhang':'顶层柱轴至正面檐口。回廊较宽时可以适当加大顶层出檐。'
}
def interface():
    pages=[]
    for idx,(title,items) in enumerate(tower.TOWER_PARAMS):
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
        pages.append(hou.FolderParmTemplate('natower_page'+str(idx),title,body,folder_type=hou.folderType.Tabs))
    pages[-1].setEndsTabGroup(True)
    return pages
def save(obj,name):
    obj.setCurrent(True,clear_all_selected=True)
    hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
def make():
    hou.hipFile.clear(suppress_save_prompt=True)
    for name,metal,rough in [('Wood',0.,.37),('Paper',0.,.82),('Wall',0.,.78),('Brass',.83,.316),('Tile',.0,.272),('Marble',.0,.6),('Stone',.0,.79),('Clay',0.,.71)]:
        shader=hou.node('/mat').createNode('principledshader::2.0','NaTower_'+name)
        shader.parmTuple('basecolor').set((1.,1.,1.))
        shader.setParms({'basecolor_usePointColor':1,'rough':rough,'metallic':metal})
    obj=hou.node('/obj').createNode('geo','NaTower',run_init_scripts=False)
    subnet=obj.createNode('subnet','Tower',run_init_scripts=False)
    form=subnet.createNode('python','Storeys')
    normal=subnet.createNode('normal','JoineryNormals')
    normal.setInput(0,form)
    normal.parm('cuspangle').set(39.)
    out=subnet.createNode('output','OUT_TOWER')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    normal.setPosition(hou.Vector2(0,-1.25))
    out.setPosition(hou.Vector2(0,-2.5))
    sop=subnet.createDigitalAsset(name=TYPE,hda_file_name=ASSET,description='NaTower  中式多层楼阁',
                                   min_num_inputs=0,max_num_inputs=0)
    d=sop.type().definition()
    d.setIcon('SOP_polyextrude')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    modules(d)
    sop.allowEditingOfContents()
    sop.node('Storeys').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(sop)
    sop.matchCurrentDefinition()
    sop.setName('Tower',unique_name=True)
    rb.embed(d)
    rb.promote(obj,sop,interface(),tower.tower_defaults())
    for name,key,values in EXAMPLES:
        if '--only' in sys.argv and key not in sys.argv[sys.argv.index('--only')+1:]: continue
        print('EXAMPLE',key,flush=True)
        obj.setParms(dict(tower.tower_defaults(),**values))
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
 ('NaTower','double',dict(stair=True)),
 ('NaTower_Three','triple',dict(levels=3,width=14.44,depth=10.24,bays=1,deepbays=3,retreat=.79,stair=True,
      roof=0,scheme=1,flanks=2,entry=1,upswing=16.,post=3.21,walkwidth=1.51,reach=1.64,overhang=2.22,
      opening=3.76,rail=1,window=1,awning=0.,lower=.215)),
 ('NaTower_Hex','hex',dict(levels=3,roof=2,sides=1,radius=4.36,walls=1,retreat=.57,entry=1,
      window=3,rail=0,scheme=2,post=2.84,lower=.176,reach=1.33,walkwidth=1.22,overhang=1.93,
      lift=1.08,podium=.924,baserail=True,apron=1.44)),
 ('NaTower_Oct','oct',dict(levels=2,roof=2,sides=2,radius=4.65,retreat=.727,walls=3,rail=2,
      overhang=2.08,walkwidth=1.31,lift=1.127,post=3.02,entry=0,apron=1.37,podium=.927,baserail=False)),
 ('NaTower_Loft','loft',dict(levels=2,stair=True,width=10.32,depth=7.94,retreat=.52,
      overhang=1.82,walkwidth=1.27,scheme=2,walls=3,rail=0,bays=0,post=2.96,reach=1.29,apron=1.3,entry=0,
      podium=.83,baserail=False,opening=3.05)),
 ('NaTower_Study','study',dict(levels=3,scheme=3,separate=2.48,walls=1,base=0,quality=0,retreat=.56,stair=True,
      width=12.06,depth=8.65,reach=1.34,overhang=2.08))
]
if __name__=='__main__': make()
