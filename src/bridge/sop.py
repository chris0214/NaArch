"""Houdini adapter for a standalone, zero-input digital asset."""
BRIDGE_PARTS='footing support_bed pier abutment springer cutwater prow_cap quoin girder lintel mortar arch keystone arch_trim medallion rosette wall_bed ashlar deck_bed cornice drip coping flagstone inlay collision'.split()
BRIDGE_PARTS.extend(['end_wall','end_cap','paving_medallion','paving_rosette'])
RAIL_PARTS='post post_foot post_collar post_frame post_leaf pyramid bud pearl sepal sill panel panel_cap panel_frame handrail vase medallion leaf rosette posy tendril cloud drum_base drum_back drum drum_bead drum_flower'.split()

def cook(sop):
    node=sop.parent()
    g=sop.geometry()
    g.clear()
    opts={p:node.evalParm(p) for p in bridge_defaults()}
    try:
        bridge=Bridge(opts)
        mesh=bridge.build()
    except ValueError as error:
        raise hou.NodeError(str(error)) from None
    for key,val in bridge.stats().items():
        g.addAttrib(hou.attribType.Global,key,val)
        g.setGlobalAttribValue(key,val)
    if opts['part']==5:
        for i,(path,_) in enumerate(bridge.paths):
            pts=g.createPoints([(x,y+bridge.shift,z) for x,y,z in path])
            line=g.createPolygon(is_closed=False)
            for p in pts: line.addVertex(p)
            g.createPrimGroup(('rail_path_front','rail_path_back')[i]).add(line)
        return
    g.createPoints(mesh.points)
    for key,init in [('name',''),('bridge_part',''),('part_id',0),('Cd',(1.,1.,1.))]:
        g.addAttrib(hou.attribType.Prim,key,init)
    mapping=opts['mapping'] and opts['part']!=6
    mats=('/mat/NaBridge_Stone','/mat/NaBridge_Marble')
    shaded=mapping and opts['tone']!=2 and all(hou.node(path) is not None for path in mats)
    if mapping:
        g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
        uv=array('f')
    ids=array('i')
    colors=array('f')
    names,parts,paths=[],[],[]
    for key,faces in mesh.groups.items():
        if not faces: continue
        is_rail=key.startswith('rail_')
        name=key if is_rail else 'bridge_'+key
        ident=100+RAIL_PARTS.index(key[5:]) if is_rail else BRIDGE_PARTS.index(key)
        marble=is_rail or opts['tone']==1
        if opts['tone']==2: tone=(.56,.56,.56)
        elif marble: tone=(.87,.85,.817)
        elif key in ('arch','keystone','arch_trim','medallion','rosette','coping','cornice','drip','springer','prow_cap'):
            tone=(.94,.927,.87)
        elif key in ('wall_bed','support_bed','mortar','deck_bed','inlay','footing'): tone=(.38,.411,.42)
        else: tone=(.72,.762,.765)
        polys=[f[::-1] for f in faces]
        if mapping:
            scale=1./opts['repeat']
            for f in polys: box_uv(uv,mesh.points,f,scale)
        primitives=g.createPolygons(polys)
        g.createPrimGroup(name).add(primitives)
        n=len(polys)
        names.extend([name]*n)
        parts.extend([key]*n)
        if shaded: paths.extend([mats[int(marble)]]*n)
        ids.extend(array('i',[ident])*n)
        colors.extend(array('f',tone)*n)
        del primitives,polys
    g.setPrimFloatAttribValuesFromString('Cd',colors.tobytes())
    g.setPrimIntAttribValuesFromString('part_id',ids.tobytes())
    g.setPrimStringAttribValues('name',names)
    g.setPrimStringAttribValues('bridge_part',parts)
    if mapping: g.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    if shaded:
        g.addAttrib(hou.attribType.Prim,'shop_materialpath','')
        g.setPrimStringAttribValues('shop_materialpath',paths)
