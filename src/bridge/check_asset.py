"""Check the HDA alone in an empty scene, outside of the three sample HIP files."""
from pathlib import Path
import sys,hou
root=Path(__file__).resolve().parents[2]
path=root/('work/bridge' if '--stage' in sys.argv else 'assets/otls')/'NaBridge.hda'
hou.hipFile.clear(suppress_save_prompt=True)
hou.hda.installFile(path.as_posix())
obj=hou.node('/obj').createNode('geo','TestBridge',run_init_scripts=False)
sop=obj.createNode('naroof::bridge::1.0','Bridge')
assert sop.type().maxNumInputs()==0
assert Path(sop.type().definition().libraryFilePath()).resolve()==path.resolve()
assert not hou.node('/mat/NaBridge_Stone')
assert 'from panels' not in sop.type().definition().sections()['PythonModule'].contents()
for i in range(3):
    sop.setParms(dict(kind=i,quality=0,sizeby=1,targetlen=14.,datum=1))
    g=sop.geometry()
    assert g and not sop.errors() and g.findPrimGroup('rail_handrail')
    assert g.findVertexAttrib('uv') and g.findPrimAttrib('Cd') and not g.findPrimAttrib('shop_materialpath')
    assert abs(g.attribValue('deck_ends_y'))<1.e-5
    print('standalone',g.attribValue('bridge_type'),g.intrinsicValue('primitivecount'),flush=True)
print('PASS standalone HDA')
