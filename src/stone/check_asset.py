"""Load the HDA without materials, other assets, or the source modules on the import path."""
from pathlib import Path
import sys,hou
root=Path(__file__).resolve().parents[2]
file=root/('work/stone' if '--stage' in sys.argv else 'assets/otls')/'NaStone.hda'
hou.hipFile.clear(suppress_save_prompt=True)
hou.hda.installFile(file.as_posix())
geo=hou.node('/obj').createNode('geo','Standalone',run_init_scripts=False)
node=geo.createNode('naroof::stone::1.0')
assert node.type().maxNumInputs()==1 and node.type().minNumInputs()==0
assert Path(node.type().definition().libraryFilePath()).resolve()==file.resolve()
assert 'from panels' not in node.type().definition().sections()['PythonModule'].contents()
for mode in (0,1,2):
    node.setParms(dict(mode=mode,detail=1 if mode==0 else 0))
    g=node.geometry()
    assert g and not node.errors() and g.findPrimGroup('rail_post') and g.findVertexAttrib('uv')
    assert not g.findPrimAttrib('shop_materialpath')
    print(mode,g.intrinsicValue('primitivecount'))
node.setParms(dict(mode=3))
try: node.cook(force=True)
except hou.OperationFailed: pass
assert any('NaBridge' in str(a.errors()) for a in node.allSubChildren())
node.setParms(dict(mode=1,detail=0))
assert node.geometry().findPrimGroup('stone_tread') and not node.errors()
print('PASS standalone')
