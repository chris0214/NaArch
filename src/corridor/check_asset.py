"""Verify the HDA in an otherwise empty Houdini session with no example materials."""
import sys,hou
from pathlib import Path
root=Path(__file__).resolve().parents[2]
file=(root/('work/corridor' if '--stage' in sys.argv else 'assets/otls')/'NaCorridor.hda').as_posix()
hou.hda.installFile(file)
obj=hou.node('/obj').createNode('geo',run_init_scripts=False)
h=obj.createNode('naroof::corridor::1.0')
assert Path(h.type().definition().libraryFilePath())==Path(file)
assert len(h.hdaModule().defaults())==len(set(h.hdaModule().defaults()))
for i in range(5):
    if i==4:
        curve=obj.createNode('curve',exact_type_name=True)
        curve.setParms(dict(coords='-12,0,0 -6,0,0 0,0,0 0,1.25,7 6,1.25,7',close=0))
        h.setInput(0,curve)
    h.setParms(dict(path=i,quality=0,unwrap=0))
    g=h.geometry()
    assert g and not h.errors() and g.findPrimAttrib('Cd') and not g.findPrimAttrib('shop_materialpath')
    assert g.attribValue('corridor_posts')==2*(1+g.attribValue('corridor_bays'))
    print('mode',i,g.intrinsicValue('primitivecount'),g.attribValue('corridor_end'))
print('PASS standalone NaCorridor,',len(h.hdaModule().defaults()),'parameters')
