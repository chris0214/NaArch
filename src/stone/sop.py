"""Optional NaBridge input, read-only. The output contains the stonework alone."""
STONE_PARTS=('footing foot_mould lower_bed bottom_beam string lower_ogee waist upper_ogee neck upper_bed '
             'top_beam cap_lip coping pilaster pilaster_cap waist_frame waist_jewel medallion rosette tendril '
             'leaf posy cloud lotus_up lotus_down bed paving paving_alt ramp ramp_edge ramp_frame ramp_scroll '
             'ramp_leaf ramp_blossom step_core tread nosing cheek cheek_lid cheek_bead shoe drum_step walk '
             'flank_block flank_base flank_trim').split()
RAIL_PARTS='post post_foot post_collar post_frame post_leaf pyramid bud pearl sepal sill panel panel_cap panel_frame handrail vase medallion leaf rosette posy tendril cloud drum_base drum_back drum drum_bead drum_flower'.split()

def bridge_input(g):
    required=('bridge_length','bridge_base_y','deck_ends_y','deck_width')
    if not all(g.findGlobalAttrib(k) for k in required) or not g.findPrimGroup('bridge_coping'):
        raise ValueError('接桥模式需要第一输入连接 NaBridge 生成的整桥或桥身与桥面。不要在两节点间变换坐标。')
    length,base,top,width=[g.attribValue(k) for k in required]
    pad=.19
    axis=width/2-.188
    posts=g.findPrimGroup('rail_post')
    if posts:
        points=[tuple(p.position()) for p in {v.point() for f in posts.prims() for v in f.vertices()}]
        end=max(x for x,y,z in points)
        zs=[z for x,y,z in points if z>0]
        if zs:
            axis=.5*(min(zs)+max(zs))
            pad=length*.5-end+(max(zs)-min(zs))*.5
    return dict(length=length,top=top,base=base,axis=axis,pad=pad,join=bool(posts and not g.findPrimGroup('rail_drum')))

def cook(sop):
    node=sop.parent()
    g=sop.geometry()
    opts={p:node.evalParm(p) for p in stone_defaults()}
    try:
        data=bridge_input(g) if opts['mode']==3 else None
        stone=Terrace(opts,data)
        mesh=stone.build()
    except ValueError as error:
        raise hou.NodeError(str(error)) from None
    # An input bridge may have attributes of its own. Do not merge it into the stairs.
    work=hou.Geometry()
    for key,val in stone.stats().items():
        work.addAttrib(hou.attribType.Global,key,val)
        work.setGlobalAttribValue(key,val)
    write_mesh(work,mesh,opts)
    g.clear()
    g.merge(work)

def write_mesh(g,mesh,opts):
    g.createPoints(mesh.points)
    for key,init in [('name',''),('stone_part',''),('part_id',0),('Cd',(1.,1.,1.))]:
        g.addAttrib(hou.attribType.Prim,key,init)
    mapping=opts['uvs'] and opts['outputpart']!=5
    mats=('/mat/NaStone_Stone','/mat/NaStone_Marble')
    shaded=mapping and opts['tone']!=3 and all(hou.node(path) is not None for path in mats)
    if mapping:
        g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
        uv=array('f')
    ids=array('i')
    colors=array('f')
    names,parts,paths=[],[],[]
    for key,faces in mesh.groups.items():
        if not faces: continue
        is_rail=key.startswith('rail_')
        name=key if is_rail else 'stone_'+key
        ident=100+RAIL_PARTS.index(key[5:]) if is_rail else STONE_PARTS.index(key)
        trim=key not in ('paving','paving_alt','bed','step_core','tread','nosing','footing','waist',
                          'lower_bed','upper_bed','cheek','bottom_beam','top_beam','flank_block','flank_base','ramp')
        marble=opts['tone']==1 or opts['tone']==0 and (trim or is_rail)
        if opts['tone']==3: tone=(.56,.56,.56)
        elif marble: tone=(.864,.856,.802)
        elif key in ('waist','footing','bed','step_core'): tone=(.51,.543,.56)
        elif key in ('paving_alt','cheek'): tone=(.714,.735,.745)
        else: tone=(.815,.84,.838)
        polys=[f[::-1] for f in faces]
        if mapping:
            scale=1./opts['texsize']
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
    g.setPrimStringAttribValues('stone_part',parts)
    if mapping: g.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    if shaded:
        g.addAttrib(hou.attribType.Prim,'shop_materialpath','')
        g.setPrimStringAttribValues('shop_materialpath',paths)
