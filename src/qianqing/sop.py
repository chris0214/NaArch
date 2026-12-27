"""Houdini adapter, isolated in an embedded definition."""
from array import array
import hou
cross,sub=roof.cross,roof.sub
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
    node=sop.parent()
    o={name:node.evalParm(name) for name in defaults()}
    try:
        parts,dims,r=build(o)
    except ValueError as exc:
        raise hou.NodeError(str(exc)) from None
    geo=sop.geometry()
    geo.clear()
    info=dims.data()
    info.update(qq_end_discs=r.end_counts[1],qq_end_drips=r.end_counts[0],
                qq_fly_heads=r.head_counts[0],qq_round_heads=r.head_counts[1],
                qq_ridge_units=r.ridge_units,qq_ridge_source='NDL 1058875 fig. 528',
                qq_relief_source='plain',qq_dragons=0,qq_set_count=len(r.sets),
                qq_seat_field=sum(int(q[1]=='field') for q in r.sets),
                qq_seat_pillar=sum(int(q[1]=='pillar') for q in r.sets),
                qq_seat_corner=sum(int(q[1]=='corner') for q in r.sets),
                qq_knees=len(r.knees),qq_tie_height_m=r.tie_height*dims.scale,
                qq_set_height_m=(r.y_purlin(1)-o['clearance']-r.tie_height-.304)*dims.scale,
                qq_set_source='NDL 1058875 figs. 532-533',qq_finish='No dragon reliefs or figurative paint')
    info.update(qingfit.report(r,dims.scale))
    emit(geo,parts,info,o,look)

def emit(geo,parts,info,o,look,prefix='qq_',material_prefix='QQ_'):
    for key,value in info.items():
        if not geo.findGlobalAttrib(key):geo.addAttrib(hou.attribType.Global,key,value)
        geo.setGlobalAttribValue(key,value)
    names={k:[] for k in ('name','section','component','material_class')}
    if all(hou.node('/mat/'+material_prefix+mat) for mat in ('Wood','Stone','Tile','Marble','Clay','Brass','Glass')):
        names['shop_materialpath']=[]
    for k in names: geo.addAttrib(hou.attribType.Prim,k,'')
    geo.addAttrib(hou.attribType.Prim,'Cd',(1.,1.,1.))
    if o['unwrap']: geo.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
    uv,cd=array('f'),array('f')
    start=0
    for section,m in parts:
        geo.createPoints(m.points)
        for key,faces in m.groups.items():
            if not faces: continue
            group=prefix+section+'_'+key
            polys=[tuple(start+i for i in reversed(face)) for face in faces]
            geo.createPrimGroup(group).add(geo.createPolygons(polys))
            material,color=look(section,key,o['plain'])
            for k,v in zip(names,(group,section,key,material,'/mat/'+material_prefix+material)):
                names[k].extend([v]*len(faces))
            cd.extend(array('f',color)*len(faces))
            if o['unwrap']:
                for face in faces: box_uv(uv,m.points,face[::-1],.565)
        start+=len(m.points)
    for k,values in names.items(): geo.setPrimStringAttribValues(k,values)
    geo.setPrimFloatAttribValuesFromString('Cd',cd.tobytes())
    if o['unwrap']: geo.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
