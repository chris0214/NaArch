"""Build the independent modular HDA and two examples. Run with hython -B."""
from pathlib import Path
import sys,hou
sys.dont_write_bytecode=True
import build_study as b
import qing
b.OUT=b.ROOT/'work'/'qing'
b.OUT.mkdir(parents=True,exist_ok=True)
OUT=b.OUT
QTEST=dict(scheme=3,kou=qing.U*1000,well=.564/qing.U,openness=88.)
PICS={
    'hall':dict(quality=2),
    'bones':dict(quality=2,show_tiles=False,show_enclosure=False,show_ceiling=False,show_timber=False),
    'hip':dict(quality=2,scheme=1,form=0,frontage=1,openness=42.,tilecolour=1,paint=1),
    'spire':dict(quality=2,form=2,central=5,edge=4,frontage=4,backside=2,flanks=2,basekou=5.,tilecolour=2),
    'layers':dict(quality=1),
    'archive':dict(QTEST,quality=2),
    'wide':dict(quality=1,scheme=2,central=7,adjacent=6,edge=5,frontage=1,openness=65.,kou=75.)
}
def cook(n):
    try:
        g=n.geometry()
        assert g is not None and not n.errors(),n.errors()
        return g
    except Exception:
        print([(v.path(),v.errors(),v.warnings()) for v in [n,*n.allSubChildren()] if v.errors() or v.warnings()])
        raise
def stamp(n):
    g=cook(n)
    print(n.name(),g.attribValue('qing_form'),g.attribValue('qing_bays'),
          g.intrinsicValue('primitivecount'),round(g.attribValue('qing_width_m'),4),
          g.attribValue('qing_output'),flush=True)
    return g
def assemble():
    obj,n=b.make(linked=True)
    obj.setParms(dict(quality=0))
    n.setColor(hou.Color((.16,.48,.36)))
    n.setPosition(hou.Vector2(-5.,1.))
    n.setComment('物体层中文面板 · 默认输出')
    n.setGenericFlag(hou.nodeFlag.DisplayComment,True)
    scale=obj.createNode(n.type().name(),'Scale')
    scale.setPosition(hou.Vector2(6.,3.))
    scale.setColor(hou.Color((.77,.48,.19)))
    for key in qing.QDEFAULT:
        if key=='outputmode':scale.parm(key).set(1)
        else:scale.parm(key).setExpression('ch("../'+key+'")',hou.exprLanguage.Hscript)
    scale.setComment('只传尺度 · 右侧八层取用同一柱网')
    scale.setGenericFlag(hou.nodeFlag.DisplayComment,True)
    comb=obj.createNode('merge','Combine')
    comb.setPosition(hou.Vector2(6.,-2.5))
    comb.setComment('自由接入各分层 · 合并全部八层')
    comb.setGenericFlag(hou.nodeFlag.DisplayComment,True)
    for j,key in enumerate(qing.PART_NAMES):
        part=obj.createNode(n.type().name(),key.title())
        part.parm('outputmode').set(j+2)
        part.setInput(0,scale)
        # Visible working input values follow the same live controller as the packet.
        # Local finish controls deliberately stay editable for optional overrides.
        for parm in qing.QDEFAULT:
            if parm not in qing.QLOCAL and parm not in ('outputmode','locals') and not parm.startswith('show_'):
                part.parm(parm).setExpression('ch("../Scale/'+parm+'")',hou.exprLanguage.Hscript)
        part.setPosition(hou.Vector2(-2.75+j*2.5,.2))
        part.setComment(qing.PART_LABELS[j])
        part.setGenericFlag(hou.nodeFlag.DisplayComment,True)
        part.setColor(hou.Color((.22,.36,.49) if j%2 else (.26,.45,.42)))
        comb.setInput(j,part)
    n.setDisplayFlag(True)
    n.setRenderFlag(True)
    obj.setCurrent(True,clear_all_selected=True)
    stamp(scale)
    stamp(obj.node('Enclosure'))
    return obj,n
def build():
    obj,node=assemble()
    if '--probe' in sys.argv:
        stamp(node)
        print('MERGE',cook(obj.node('Combine')).intrinsicValue('primitivecount'),flush=True)
        return
    for name,settings in [('NaQing',{}),('NaQing_Qianqing',QTEST)]:
        obj.setParms(dict(qing.qdefaults(),**settings))
        stamp(node)
        hou.hipFile.save((OUT/(name+'.hip')).as_posix(),save_to_recent_files=False)
    print('HIP SAVED',flush=True)
    if '--no-obj' in sys.argv:return
    for tag,values in PICS.items():
        if tag=='archive' and '--keep-archive' in sys.argv:continue
        obj.setParms(dict(qing.qdefaults(),**values))
        stamp(node).saveToFile((OUT/(tag+'.obj')).as_posix())
        print('EXPORTED',tag,flush=True)
if __name__=='__main__':build()
