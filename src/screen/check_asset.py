"""Open only the exported HDA in a new hython session."""
from pathlib import Path
import sys,hou
root=Path(__file__).resolve().parents[2]
file=root/('work/screen' if '--stage' in sys.argv else 'assets/otls')/'NaScreen.hda'
hou.hipFile.clear(suppress_save_prompt=True)
hou.hda.installFile(file.as_posix())
obj=hou.node('/obj').createNode('geo','Standalone',run_init_scripts=False)
node=obj.createNode('naroof::screen::1.0')
assert node.type().maxNumInputs()==1 and node.type().minNumInputs()==0
assert Path(node.type().definition().libraryFilePath()).resolve()==file.resolve()
assert 'from carving' not in node.type().definition().sections()['PythonModule'].contents()
for mode,part in enumerate(('pull','prop','plaster','belt')):
    node.setParms(dict(mode=mode,detail=1,awning=33.,swing=45.))
    g=node.geometry()
    assert g and not node.errors() and g.findPrimGroup('screen_'+part)
    assert g.findVertexAttrib('uv') and g.findPrimAttrib('Cd')
    assert not g.findPrimAttrib('shop_materialpath')
    print(mode,g.intrinsicValue('primitivecount'))
node.setParms(dict(mode=4))
try: node.cook(force=True)
except hou.OperationFailed: pass
assert any('NaRoof' in str(n.errors()) for n in node.allSubChildren())
node.setParms(dict(mode=0,detail=0))
assert node.geometry().findPrimGroup('screen_stile') and not node.errors()
print('PASS standalone HDA and missing input recovery')
