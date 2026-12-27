"""Python SOP adapter. Reads only the optional connected geometry."""
from array import array
import hou

def read_source(g,mode):
    if mode==5:
        if g.intrinsicValue('primitivecount')>512: raise ValueError('请输入折线，不要输入建筑网格。')
        paths=[]
        for prim in g.prims():
            if prim.type()!=hou.primType.Polygon: raise ValueError('请使用多边形折线。贝塞尔曲线可先接 Resample。')
            if prim.numVertices()>4096: raise ValueError('折线顶点过多。请先精简折线。')
            paths.append(([tuple(v.point().position()) for v in prim.vertices()],prim.isClosed()))
        return paths,None
    if mode!=6: return None,None
    if not all(g.findGlobalAttrib(k) for k in ('entry_count','floor_y','riser_count','hip_count','roof_type')):
        raise ValueError('沿 NaRoof 台基需要接入 NaRoof 03 的原始输出，并打开台基。')
    def positions(group):
        part=g.findPrimGroup(group)
        if not part: return []
        return [tuple(p.position()) for p in {v.point() for f in part.prims() for v in f.vertices()}]
    return None,(g.attribValue('hip_count'),g.attribValue('floor_y'),positions('floor_bed'),
                 positions('stair'),g.attribValue('entry_count'),g.attribValue('riser_count'))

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
    g=sop.geometry()
    node=sop.parent()
    o={k:node.evalParm(k) for k in defaults()}
    try:
        paths,info=read_source(g,o['mode'])
        r=Rail(o,paths,info)
        mesh=r.build()
    except ValueError as err:
        raise hou.NodeError(str(err)) from None
    g.clear()
    g.createPoints(mesh.points)
    for k,val in [('Cd',(1.,1.,1.)),('name',''),('rail_part',''),('part_id',0)]:
        if not g.findPrimAttrib(k): g.addAttrib(hou.attribType.Prim,k,val)
    if o['uvs']:
        if not g.findVertexAttrib('uv'): g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
        uv=array('f')
    # Part IDs are stable across presets, even when a family is hidden.
    groups='post post_foot post_collar post_frame post_leaf pyramid bud pearl sepal sill panel panel_cap panel_frame handrail vase medallion leaf rosette posy tendril cloud drum_base drum_back drum drum_bead drum_flower stair stair_cheek coping stone_rim'.split()
    names=[]
    ids=array('i')
    colors=array('f')
    parts=[]
    tone=((.808,.799,.755),(.50,.636,.64),(.50,.50,.50))[o['stone']]
    for key,faces in mesh.groups.items():
        if not faces: continue
        polys=[f[::-1] for f in faces]
        name='rail_'+key
        if o['uvs']:
            size=1./o['texsize']
            for f in polys: box_uv(uv,mesh.points,f,size)
        primitives=g.createPolygons(polys)
        g.createPrimGroup(name).add(primitives)
        n=len(primitives)
        ids.extend(array('i',[groups.index(key)])*n)
        names.extend([name]*n)
        parts.extend([key]*n)
        tint=.965 if key in ('sill','post_foot','stair_cheek','drum_base') else 1.
        colors.extend(array('f',[tint*x for x in tone])*n)
        del primitives,polys
    g.setPrimFloatAttribValuesFromString('Cd',colors.tobytes())
    g.setPrimIntAttribValuesFromString('part_id',ids.tobytes())
    g.setPrimStringAttribValues('name',names)
    g.setPrimStringAttribValues('rail_part',parts)
    if o['uvs']: g.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    shader='/mat/NaRail_WhiteMarble'
    if o['stone']!=2 and o['uvs'] and hou.node(shader) is not None:
        g.addAttrib(hou.attribType.Prim,'shop_materialpath','')
        g.setPrimStringAttribValues('shop_materialpath',[shader]*len(names))
    for key,val in r.statistics().items():
        g.addAttrib(hou.attribType.Global,key,val)
        g.setGlobalAttribValue(key,val)
