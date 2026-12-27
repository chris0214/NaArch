"""Run in a fresh hython process, without any prior asset installations."""
import sys,hou
from pathlib import Path
root=Path(__file__).resolve().parents[2]
path=root/('work/tower' if '--stage' in sys.argv else 'assets/otls')/'NaTower.hda'
hou.hipFile.clear(suppress_save_prompt=True)
hou.hda.installFile(path.as_posix())
obj=hou.node('/obj').createNode('geo','TowerTest',run_init_scripts=False)
node=obj.createNode('naroof::tower::1.0')
assert node.type().maxNumInputs()==node.type().minNumInputs()==0
assert Path(node.type().definition().libraryFilePath()).resolve()==path.resolve()
assert {'roof_PythonModule','screen_PythonModule','stone_PythonModule'}<=set(node.type().definition().sections())
assert node.parm('pick').menuLabels()[-1]=='木梯与洞口护栏'
for k,n in enumerate((4,6,8)):
    node.setParms(dict(roof=2,sides=k,quality=0,levels=3,rail=k,stair=False))
    g=node.geometry()
    assert g and not node.errors() and g.attribValue('tower_sides')==n
    assert g.attribValue('tower_waists')==2
    assert g.findVertexAttrib('uv') and g.findPrimAttrib('Cd') and not g.findPrimAttrib('shop_materialpath')
    print('polygon',n,g.intrinsicValue('primitivecount'))
node.setParms(dict(roof=1,levels=2,quality=1,pick=9,stair=True))
assert node.geometry().attribValue('tower_wood_steps')>0 and not node.errors()
print('PASS self-contained NaTower HDA')
