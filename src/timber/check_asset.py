"""Check standalone definitions with no HIP, sidecar modules or example materials."""
import sys,hou
from pathlib import Path
root=Path(__file__).resolve().parents[2]
folder=root/('work/timber' if '--stage' in sys.argv else 'assets/otls')
for name,token in [('NaWoodBridge','wood_bridge'),('NaCoveredBridge','covered_bridge'),('NaPaifang','paifang')]:
    file=folder/(name+'.hda')
    hou.hda.installFile(file.as_posix())
    obj=hou.node('/obj').createNode('geo',run_init_scripts=False)
    h=obj.createNode('naroof::'+token+'::1.0')
    assert Path(h.type().definition().libraryFilePath())==file
    assert h.hdaModule().KIND==name
    for quality in (1,0):
        h.setParms(dict(quality=quality,unwrap=quality))
        g=h.geometry()
        assert g and not h.errors() and g.intrinsicValue('primitivecount')>0,(name,h.errors())
        assert g.findPrimAttrib('Cd') and not g.findPrimAttrib('shop_materialpath')
        assert g.attribValue('model_type')==name and bool(g.findVertexAttrib('uv'))==bool(quality)
        if token=='paifang': assert g.findPrimGroup('timber_plaque_script')
        print(name,'quality',quality,g.intrinsicValue('primitivecount'),flush=True)
    print('PASS standalone',name,len(h.hdaModule().defaults(name)),'parameters')
