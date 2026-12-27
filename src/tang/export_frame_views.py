"""Export extra close-ups from the embedded generator without writing the HIP."""
import hou
from pathlib import Path
out=Path(__file__).resolve().parents[2]/'work'/'tang'/'frame'
hou.hipFile.load((out/'NaTang_Nanchan.hip').as_posix(),suppress_save_prompt=True)
obj=hou.node('/obj/NaTang')
node=obj.displayNode()
for key,pick,gap in [('mantis',30,33.),('corner',33,28.),('feet',31,34.)]:
    obj.setParms(dict(pick=pick,quality=2,framegap=gap))
    geo=node.geometry()
    assert not node.errors() and geo.intrinsicValue('primitivecount')>0
    geo.saveToFile((out/('nan'+key+'.obj')).as_posix())
    print('OK',key,geo.intrinsicValue('primitivecount'))

for model,tag in enumerate(('nan','fo')):
    obj.setParms(dict(model=model,pick=1,quality=2,framegap=0.,ceiling=False))
    geo=node.geometry()
    assert not node.errors() and geo.intrinsicValue('primitivecount')>10000
    assert geo.attribValue('tang_feet')>0
    geo.saveToFile((out/(tag+'frame.obj')).as_posix())
    print('OK',tag,geo.intrinsicValue('primitivecount'))
