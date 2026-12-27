"""Export the isolated views from both saved NaTang examples. Does not save the HIP."""
from pathlib import Path
import hou

out=Path(__file__).resolve().parents[2]/'work'/'tang'/'final'
for tag,name in (('nan','Nanchan'),('fo','Foguang')):
    hou.hipFile.load((out/('NaTang_'+name+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaTang')
    node=obj.displayNode()
    assert node.type().name()=='naroof::tang_hall::1.7'
    for pick,suffix in ((1,'frame'),(3,'set')):
        obj.setParms(dict(pick=pick,quality=2,ceiling=False))
        geo=node.geometry()
        assert not node.errors() and geo.intrinsicValue('primitivecount')>0
        geo.saveToFile((out/(tag+suffix+'.obj')).as_posix())
        print(tag+suffix,geo.intrinsicValue('primitivecount'),flush=True)
