"""Houdini geometry adapter. The optional incoming polygon is read before clearing."""
from array import array
import hou

def input_path(g):
    if g.intrinsicValue('primitivecount')!=1:
        raise ValueError('第一个输入需要一条平面折线。请合并相接的线段，并移除其他几何。')
    path=g.prims()[0]
    if path.type()!=hou.primType.Polygon:
        raise ValueError('请接入多边形折线。样条曲线请先用 Resample 转成折线。')
    if path.isClosed(): raise ValueError('园路需要开放折线，请断开末端。')
    return [tuple(v.point().position()) for v in path.vertices()]

def box_uv(uv,points,poly,size):
    p=points[poly[0]]
    a,b=points[poly[1]],points[poly[-1]]
    u,v,w=a[0]-p[0],a[1]-p[1],a[2]-p[2]
    i,j,k=b[0]-p[0],b[1]-p[1],b[2]-p[2]
    n=(v*k-w*j,w*i-u*k,u*j-v*i)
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
        c=Paving(o,input_path(target) if o['plan']==2 else None).build()
    except ValueError as exc:
        raise hou.NodeError(str(exc)) from None
    geo=hou.Geometry()
    geo.createPoints(c.points)
    for k,v in c.data().items():
        geo.addAttrib(hou.attribType.Global,k,v)
        geo.setGlobalAttribValue(k,v)
    numbers={k:array('i') for k in ('section_id','panel_id','piece_id')}
    strings={k:[] for k in ('name','section','pave_part','material_class')}
    if all(hou.node('/mat/NaPave_'+s) for s in ('Stone','Joint','Pebble')):
        strings['shop_materialpath']=[]
    for k in strings: geo.addAttrib(hou.attribType.Prim,k,'')
    for k in numbers: geo.addAttrib(hou.attribType.Prim,k,0)
    geo.addAttrib(hou.attribType.Prim,'Cd',(1.,1.,1.))
    cd,uv=array('f'),array('f')
    if o['unwrap']: geo.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
    for (sec,key),parts in c.groups.items():
        section=SECTIONS[sec]
        name='pave_'+section+'_'+key
        style=key.rsplit('_',1)[0]
        mat='Joint' if sec==1 else 'Pebble' if sec==4 or (sec==2 and o['pattern']==3) else 'Stone'
        polys=[]
        for start,ident,panel,faces in parts:
            for k,v in zip(numbers,(sec,panel,ident)): numbers[k].extend(array('i',[v])*len(faces))
            polys.extend(tuple(start+i for i in reversed(f)) for f in faces)
        group=geo.createPrimGroup(name)
        group.add(geo.createPolygons(polys))
        for k,value in zip(strings,(name,section,style,mat,'/mat/NaPave_'+mat)):
            strings[k].extend([value]*len(polys))
        cd.extend(array('f',look(key,o['palette']))*len(polys))
        if o['unwrap']:
            for poly in polys: box_uv(uv,c.points,poly,.68)
    for k,v in numbers.items(): geo.setPrimIntAttribValuesFromString(k,v.tobytes())
    for k,v in strings.items(): geo.setPrimStringAttribValues(k,v)
    geo.setPrimFloatAttribValuesFromString('Cd',cd.tobytes())
    if o['unwrap']: geo.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    target.clear()
    target.merge(geo)
