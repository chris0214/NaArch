"""NaTower HDA adapter. Local points are used for UVs even on moving sashes."""
import hou
from array import array
def cook(sop):
    node=sop.parent()
    opts={k:node.evalParm(k) for k in tower_defaults()}
    target=sop.geometry()
    try:
        gen=Tower(opts)
        pieces=gen.build()
    except ValueError as exc:
        raise hou.NodeError(str(exc)) from None
    g=hou.Geometry()
    for k,v in gen.stats.items():
        g.addAttrib(hou.attribType.Global,k,v)
        g.setGlobalAttribValue(k,v)
    ints={k:array('i') for k in ('level','section_id','bay_id','side_id','leaf_id','zone_id')}
    floats={k:array('f') for k in ('Cd','pivot','axis','open_angle')}
    texts={k:[] for k in ('name','section','tower_part','material_class')}
    if all(hou.node('/mat/NaTower_'+k) for k in ('Wood','Stone','Brass','Paper','Wall','Marble','Tile','Clay')):
        texts['shop_materialpath']=[]
    for k in ints: g.addAttrib(hou.attribType.Prim,k,0)
    for k in floats: g.addAttrib(hou.attribType.Prim,k,0. if k=='open_angle' else (0.,0.,0.))
    for k in texts: g.addAttrib(hou.attribType.Prim,k,'')
    uv=array('f')
    if opts['uvs']: g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
    start=0
    buckets={}
    for level,section,mesh,y,tag in pieces:
        if tag:
            pts,bay,side,zone,leaf,pivot,axis,turn=tag
            if leaf: leaf+=level*1000
            pivot=ma(pivot,Y,y)
        else:
            pts=mesh.points
            bay=side=-1
            zone=leaf=0
            pivot=axis=(0.,0.,0.)
            turn=0.
        g.createPoints([(x,h+y,z) for x,h,z in pts])
        sid=SECTIONS.index(section)
        for k,faces in mesh.groups.items():
            if not faces: continue
            name='tower_'+section+'_'+k
            if name not in buckets: buckets[name]=g.createPrimGroup(name)
            polys=[tuple(start+i for i in reversed(f)) for f in faces]
            buckets[name].add(g.createPolygons(polys))
            count=len(faces)
            mat,col=look(section,k,opts['scheme'],opts['gild'],opts['rail']==2)
            for key,val in zip(ints,(level,sid,bay,side,leaf,zone)):
                ints[key].extend(array('i',[val])*count)
            for key,val in zip(floats,(col,pivot,axis,(turn,))):
                floats[key].extend(array('f',val)*count)
            for key,val in zip(texts,(name,section,k,mat,'/mat/NaTower_'+mat)):
                texts[key].extend([val]*count)
            if opts['uvs']:
                for f in faces: screen.box_uv(uv,mesh.points,f[::-1],.447)
        start+=len(pts)
    for k,v in ints.items(): g.setPrimIntAttribValuesFromString(k,v.tobytes())
    for k,v in floats.items(): g.setPrimFloatAttribValuesFromString(k,v.tobytes())
    for k,v in texts.items(): g.setPrimStringAttribValues(k,v)
    if opts['uvs']: g.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    target.clear()
    target.merge(g)
