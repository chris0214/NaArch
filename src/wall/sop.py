"""Houdini geometry adapter. The optional incoming polygon is read before clearing."""
from array import array
import hou

def input_path(g):
    if g.intrinsicValue('primitivecount')!=1:
        raise ValueError('第一个输入需要一条平面折线。请合并相接的线段，并移除其他几何。')
    path=g.prims()[0]
    if path.type()!=hou.primType.Polygon:
        raise ValueError('请接入多边形折线。样条曲线请先用 Resample 转成折线。')
    if path.numVertices()>1024: raise ValueError('输入点数超过 1024，请先重采样。')
    return [tuple(v.point().position()) for v in path.vertices()],path.isClosed()

def box_uv(uv,points,poly,size):
    p=points[poly[0]]
    n=cross(sub(points[poly[1]],p),sub(points[poly[-1]],p))
    x,y,z=map(abs,n)
    if y>=x and y>=z: i,j,sign=0,2,-1. if n[1]>0 else 1.
    elif x>z: i,j,sign=2,1,-1. if n[0]>0 else 1.
    else: i,j,sign=0,1,1. if n[2]>0 else -1.
    for k in poly:
        v=points[k]
        uv.extend((v[i]*size*sign,v[j]*size,0.))

def cook(sop):
    parent=sop.parent()
    o={k:parent.evalParm(k) for k in defaults()}
    target=sop.geometry()
    try:
        c=Wall(o,input_path(target) if o['plan']==4 else None)
        parts=c.build()
    except ValueError as ex:
        raise hou.NodeError(str(ex)) from None
    g=hou.Geometry()
    for key,value in c.data().items():
        g.addAttrib(hou.attribType.Global,key,value)
        g.setGlobalAttribValue(key,value)
    numbers={k:array('i') for k in ('segment_id','section_id','opening_id','opening_shape','motif_id')}
    names={k:[] for k in ('name','section','wall_part','material_class')}
    if all(hou.node('/mat/NaWall_'+mat) for mat in ('Tile','Wood','Stone','Clay','Wall')):
        names['shop_materialpath']=[]
    for k in numbers: g.addAttrib(hou.attribType.Prim,k,0)
    for k in names: g.addAttrib(hou.attribType.Prim,k,'')
    g.addAttrib(hou.attribType.Prim,'Cd',(0.,0.,0.))
    if o['unwrap']: g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
    uv,cd=array('f'),array('f')
    start=0
    groups={}
    for idx,section,opening,style,design,m in parts:
        if not m.points: continue
        g.createPoints(m.points)
        for key,polys in m.groups.items():
            name='wall_'+section+'_'+key
            if name not in groups: groups[name]=g.createPrimGroup(name)
            groups[name].add(g.createPolygons([tuple(start+i for i in reversed(f)) for f in polys]))
            mat,col=look(key,o['paint'])
            count=len(polys)
            for k,v in zip(numbers,(idx,SECTIONS.index(section),opening,style,design)):
                numbers[k].extend(array('i',[v])*count)
            for k,v in zip(names,(name,section,key,mat,'/mat/NaWall_'+mat)): names[k].extend([v]*count)
            cd.extend(array('f',col)*count)
            if o['unwrap']:
                for face in polys: box_uv(uv,m.points,face[::-1],.595)
        start+=len(m.points)
    for k,v in numbers.items(): g.setPrimIntAttribValuesFromString(k,v.tobytes())
    for k,v in names.items(): g.setPrimStringAttribValues(k,v)
    g.setPrimFloatAttribValuesFromString('Cd',cd.tobytes())
    if o['unwrap']: g.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    target.clear()
    target.merge(g)
