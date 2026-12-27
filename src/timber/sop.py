"""Adapter shared by the three independent geometry assets."""
from array import array
import hou
import os

def text_triangles(g,o):
    if not o['plaque'] or not o['titletext'].strip(): return None
    if not os.path.isfile(o['fontfile']):
        raise ValueError('请选用本机可用的中文字体文件，或清空匾额题字。')
    if len(o['titletext'].strip())>12:
        raise ValueError('匾额请使用一至十二个字，或清空题字。')
    pts=[tuple(p.position())[:2] for p in g.points()]
    polys=[tuple(v.point().number() for v in face.vertices()) for face in g.prims()]
    if not pts or not polys or any(len(p)!=3 for p in polys):
        raise ValueError('未获得题字三角面，请检查字体与字形。')
    if min(max(a)-min(a) for a in zip(*pts))<.0001:
        raise ValueError('题字尺寸无效，请检查字体。')
    return pts,polys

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
    o={k:parent.evalParm(k) for k in defaults(KIND)}
    target=sop.geometry()
    try:
        c=Paifang(KIND,o,text_triangles(target,o)) if KIND==GATE else Bridge(KIND,o)
        parts=c.build()
    except ValueError as ex:
        raise hou.NodeError(str(ex)) from None
    g=hou.Geometry()
    for key,value in c.data().items():
        g.addAttrib(hou.attribType.Global,key,value)
        g.setGlobalAttribValue(key,value)
    numbers={k:array('i') for k in ('span_id','section_id','bay_id','side_id')}
    names={k:[] for k in ('name','section','timber_part','material_class')}
    if all(hou.node('/mat/'+KIND+'_'+mat) for mat in ('Tile','Wood','Stone','Clay','Brass','Marble')):
        names['shop_materialpath']=[]
    for k in numbers: g.addAttrib(hou.attribType.Prim,k,0)
    for k in names: g.addAttrib(hou.attribType.Prim,k,'')
    g.addAttrib(hou.attribType.Prim,'Cd',(0.,0.,0.))
    if o['unwrap']: g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
    uv,cd=array('f'),array('f')
    start=0
    groups={}
    for idx,section,bay,sign,m in parts:
        if not m.points: continue
        g.createPoints(m.points)
        for key,polys in m.groups.items():
            name='timber_'+section+'_'+key
            if name not in groups: groups[name]=g.createPrimGroup(name)
            groups[name].add(g.createPolygons([tuple(start+i for i in reversed(f)) for f in polys]))
            mat,col=look(key,o['scheme'],o['gild'])
            count=len(polys)
            for k,v in zip(numbers,(idx,SECTIONS[KIND].index(section),bay,sign)):
                numbers[k].extend(array('i',[v])*count)
            for k,v in zip(names,(name,section,key,mat,'/mat/'+KIND+'_'+mat)): names[k].extend([v]*count)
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
