"""Read the embedded asset and export the unmodified central transverse
frame from each hall. No nodes or files in the user's session are edited."""
from pathlib import Path
import hou
stage=Path(__file__).resolve().parents[2]/'work'/'tang'/'bearings'
for model,label,tag in ((0,'Nanchan','nan'),(1,'Foguang','fo')):
    hou.hipFile.load((stage/('NaTang_'+label+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaTang')
    obj.setParms(dict(pick=8,quality=2,ceiling=False))
    sop=obj.displayNode()
    lib=sop.hdaModule()
    opts={k:sop.evalParm(k) for k in lib.defaults()}
    plan=lib.Layout(opts)
    assert opts['model']==model
    piece=lib.roof.Mesh()
    lib.Timber(piece,plan)
    lib.truss(piece,plan,plan.x[plan.n//2+1])
    piece.points=[lib.mul(p,plan.scale) for p in piece.points]
    geo=hou.Geometry()
    lib.emit(geo,[('frame',piece)],{},opts,lib.look,'tang_','Tang_')
    def positions(g):
        data=g.pointFloatAttribValues('P')
        return set(zip(*[iter(data)]*3))
    assert positions(geo)<=positions(sop.geometry())
    geo.saveToFile((stage/(tag+'truss.obj')).as_posix())
    print('PASS',label,geo.intrinsicValue('primitivecount'),'primitives, all vertices present in frame')
