"""Verify the HDA in an otherwise empty Houdini session with no example materials."""
import sys,hou
from pathlib import Path
root=Path(__file__).resolve().parents[2]
file=(root/('work/paving' if '--stage' in sys.argv else 'assets/otls')/'NaPave.hda').as_posix()
hou.hda.installFile(file)
obj=hou.node('/obj').createNode('geo',run_init_scripts=False)
h=obj.createNode('naroof::paving::1.0')
assert Path(h.type().definition().libraryFilePath())==Path(file)
assert len(h.hdaModule().defaults())==len(set(h.hdaModule().defaults()))
for i in range(4):
    if i==2:
        curve=obj.createNode('curve',exact_type_name=True)
        curve.setParms(dict(coords='-12,0,0 -6,0,0 0,0,0 0,0,7 6,0,7',close=0))
        h.setInput(0,curve)
    h.setParms(dict(plan=i,quality=0,unwrap=0,width=2. if i==2 else 4.68,radius=2.5 if i==2 else 3.13))
    g=h.geometry()
    assert g and not h.errors() and g.findPrimAttrib('Cd') and not g.findPrimAttrib('shop_materialpath')
    assert g.attribValue('pave_bends')==[0,2,2,0][i] and g.attribValue('pave_stones')>0
    print('mode',i,g.intrinsicValue('primitivecount'),g.attribValue('pave_end'))
print('PASS standalone NaPave,',len(h.hdaModule().defaults()),'parameters')
