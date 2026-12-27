"""Run in a NEW hython process. Writes the portable demo and reusable SOP library."""
import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
import hou
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))
import roof
os.chdir(ROOT)
(ROOT/'work').mkdir(exist_ok=True)
HDA=(ROOT/'work'/'NaRoof_03.hda').as_posix()
TYPE='naroof::roof::3.0'
SCENE=(ROOT/'work'/'NaRoof_03.hip').as_posix()
def interface():
    folders=[]
    for k,(label,items) in enumerate(roof.PARAMS):
        tabs=[]
        for spec in items:
            name,title,val,*data=spec
            if not data:
                t=hou.ToggleParmTemplate(name,title,default_value=val)
            elif isinstance(data[0],tuple):
                names=data.pop(0)
                t=hou.MenuParmTemplate(name,title,tuple(map(str,range(len(names)))),names,default_value=val)
            else:
                lo,hi=data[:2]
                cls=hou.IntParmTemplate if type(val)==int else hou.FloatParmTemplate
                t=cls(name,title,1,default_value=(val,),min=lo,max=hi,min_is_strict=True,max_is_strict=True)
                data=data[2:]
            if data: t.setConditional(hou.parmCondType.HideWhen,data[0])
            if name in HELP: t.setHelp(HELP[name])
            tabs.append(t)
        f=hou.FolderParmTemplate('naroof_page'+str(k),label,tabs,folder_type=hou.folderType.Tabs)
        folders.append(f)
    folders[-1].setEndsTabGroup(True)
    return folders

HELP={
 'depth':'柱网短边尺寸，自动限制在面阔减 0.60 米以内，避免正脊消失。实际进深见 effective_depth 属性。',
 'width':'柱网长边尺寸。屋面两端另加出檐和翼角冲出。',
 'profile':'计算檐至脊四段的高差，用单调三次曲线穿过各檩位。这里是比例示例，非施工图。',
 'inset':'从山面柱线向内退至山花位置。为保留山花，最大取半进深的 67%。',
 'rise':'同时缩放四步举架的相对高度。翼角起翘单独控制。',
 'push':'从外到内，每步山面水平长度按这个比例逐步缩短，增大可加长正脊。',
 'quality':'调形用轮廓档。标准档保留逐垄瓦件。精细档增加瓦节、瓦当花纹、檐椽端头等几何。',
 'length':'沿中部坡面弧长分排，末排截到脊线。',
 'pitch':'按实际檐宽取整后均分。减小间距会增加模型面数。',
 'crestlift':'正脊两端向上收束的高度，以正脊模数为单位。设为零即平直封头。',
 'ornaments':'控制正脊的上扬端头或攒尖宝顶。关闭后保留脊身。',
 'assembly':'完整亭子和底层组件以地面为零。旧版三个屋架模式保留檐口中心为零，方便继续组合。',
 'postheight':'从柱础顶到柱头与檐枋的交接处。修改时屋顶、斗拱与梁架整体升降，地面固定。',
 'diameter':'窄开间或柱外留边不足时自动收窄，实际值见 effective_diameter。',
 'taper':'柱身从柱脚向上逐渐变细的比例，零为直柱。',
 'apron':'从柱轴线到台基最外沿的水平距离。多边形台基按每一边分别向外偏移。',
 'access':'单个入口占用一间，坐凳栏自动让开。偶数开间时选靠近中心的一间，避免正对柱子。不设台阶时保留正面出入空位。',
 'stairwidth':'按入口两根柱子之间能用的净距自动限制，不包含两侧垂带石。',
 'paversize':'按半砖错缝排列，在边缘按台基轮廓裁切。轮廓档仅保留底板。',
 'dgscale':'按开间宽度自动约束，避免窄开间内斗拱相互穿插。',
 'reach':'斗拱出挑距离按出檐比例计算。小开间时受斗拱实际尺寸限制。',
 'fillsets':'在相邻柱头斗拱之间，均匀插入指定组数。每个转角只计算一组。',
 'bays':'矩形面阔按等宽分间。攒尖顶按每条边一间计算。',
 'palette':'写入面颜色 Cd。颜色供选型用，不含贴图和外部材质库。'
}
def build():
    hou.hipFile.clear(suppress_save_prompt=True)
    obj=hou.node('/obj')
    demo=obj.createNode('geo','NaRoof',run_init_scripts=False)
    tmp=demo.createNode('subnet','Roof',run_init_scripts=False)
    gen=tmp.createNode('python','Form')
    normal=tmp.createNode('normal','Edges')
    normal.setInput(0,gen)
    normal.parm('cuspangle').set(37.)
    out=tmp.createNode('output','OUT_ROOF')
    out.setInput(0,normal)
    out.setDisplayFlag(True)
    out.setRenderFlag(True)
    tmp.layoutChildren()
    asset=tmp.createDigitalAsset(name=TYPE,hda_file_name=HDA,description='NaRoof  中式亭榭与屋顶',min_num_inputs=0,max_num_inputs=0)
    d=asset.type().definition()
    d.setIcon('SOP_polyloft')
    d.setParmTemplateGroup(hou.ParmTemplateGroup(interface()))
    d.addSection('PythonModule',(ROOT/'src'/'roof.py').read_text(encoding='utf-8'))
    asset.allowEditingOfContents()
    asset.node('Form').parm('python').set('hou.pwd().parent().hdaModule().cook(hou.pwd())')
    d.updateFromNode(asset)
    asset.matchCurrentDefinition()
    asset.setName('Roof',unique_name=True)
    asset.setDisplayFlag(True)
    asset.setRenderFlag(True)
    asset.setColor(hou.Color((.12,.45,.44)))
    d.copyToHDAFile('Embedded')
    hou.hda.installFile('Embedded')
    for ed in hou.hda.definitionsInFile('Embedded'):
        if ed.nodeTypeName()==TYPE: ed.setIsPreferred(True)
    # Mirror controls at object level so the first selection shows the Chinese panel.
    pg=demo.parmTemplateGroup()
    for folder in reversed(interface()): pg.insertBefore((0,),folder)
    demo.setParmTemplateGroup(pg)
    for key in roof.defaults():
        asset.parm(key).set(demo.parm(key))
    demo.setColor(hou.Color((.12,.45,.44)))
    demo.setDisplayFlag(True)
    demo.setCurrent(True,clear_all_selected=True)
    demo.setPosition(hou.Vector2((0.,0.)))
    asset.setPosition(hou.Vector2((0.,0.)))
    asset.cook(force=True)
    for a in [asset]+list(asset.allSubChildren()):
        if a.errors(): raise RuntimeError(a.path()+' '+str(a.errors()))
    g=asset.geometry()
    print('SOP',asset.type().definition().libraryFilePath(),g.intrinsicValue('primitivecount'),g.boundingBox(),flush=True)
    assert g.intrinsicValue('primitivecount')>10000
    hou.hipFile.save(SCENE,save_to_recent_files=False)
    print('Saved',SCENE,flush=True)
if __name__=='__main__': build()
