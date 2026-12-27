"""Optional untransformed NaRoof input. Emit the infill only."""
SCREEN_PARTS=('post foot cap mortar brick brick_alt plaster head frieze fillet jamb threshold sill midrail '
              'stile rail skirt belt cove bead return gilt rosette medallion cloud leaf scroll posy tendril '
              'boss muntin white amber prop hinge hinge_plate pin stud lockplate pull socket prop_foot infill panel').split()
def roof_input(g,infill):
    attrs=('hip_count','column_count','floor_y','effective_diameter','bench_count')
    if not all(g.findGlobalAttrib(k) for k in attrs) or not g.findPrimGroup('column'):
        raise ValueError('沿柱网时，请接入 NaRoof 03 完整亭子或柱网输出并开启檐柱。')
    n,expect,floor_y,d,benches=[g.attribValue(k) for k in attrs]
    if benches:
        raise ValueError('柱间已有坐凳栏。请将 NaRoof 的坐凳栏设为不设，给门窗让出位置。')
    centers={}
    top=-1.e6
    for prim in g.findPrimGroup('column').prims():
        if prim.numVertices()<8: continue
        pts=[tuple(v.point().position()) for v in prim.vertices()]
        x,y,z=(sum(a)/len(pts) for a in zip(*pts))
        centers[round(x,4),round(z,4)]=(x,0.,z)
        top=max(y,top)
    if len(centers)!=expect:
        raise ValueError('未找到完整柱端面，请直接接原始 NaRoof 几何，不要先三角化。')
    # The post top extends 41 mm above its nominal head. Keep operable leaves below any brackets.
    head=top-.041
    group=g.findPrimGroup('spandrel')
    if group: head=min(head,min(v.point().position()[1] for f in group.prims() for v in f.vertices())-.008)
    bands=[]
    if infill:
        if top-.041>head+.025:
            bands.append((head-floor_y,top-.041-floor_y))
        foot=g.findPrimGroup('large_dou')
        bearing=g.findPrimGroup('ring_beam')
        if foot and bearing:
            low=min(v.point().position()[1] for f in foot.prims() for v in f.vertices())
            # The head ring is centred above the column line, unlike the projecting fascia.
            depth=max(p[2] for p in centers.values())
            levels=[]
            for f in bearing.prims():
                pts=[v.point().position() for v in f.vertices()]
                z=[p[2] for p in pts]
                if min(z)<depth-.05 and max(z)>depth+.05 and max(z)-min(z)<.24:
                    levels.extend(p[1] for p in pts if p[1]>low+.08)
            if levels:
                bands.append((low-floor_y-.003,(min(levels)+max(levels))*.5-floor_y))
    return find_bays(list(centers.values()),n,floor_y,head,d),n,d,bands

def material(key):
    f=family(key)
    if f in ('white','amber'): return 'Paper'
    if f in ('metal','gold'): return 'Brass'
    if f in NEUTRAL: return 'Wall'
    return 'Wood'

def cook(sop):
    node=sop.parent()
    target=sop.geometry()
    o={p:node.evalParm(p) for p in screen_defaults()}
    try:
        data=roof_input(target,o['infill']) if o['mode']==4 else None
        generator=Screens(o,data)
        sections=generator.build()
    except ValueError as err:
        raise hou.NodeError(str(err)) from None
    g=hou.Geometry()
    for key,val in generator.stats().items():
        g.addAttrib(hou.attribType.Global,key,val)
        g.setGlobalAttribValue(key,val)
    attrs=('part_id','bay_id','side_id','zone_id','leaf_id')
    ids={a:array('i') for a in attrs}
    vects={k:array('f') for k in ('Cd','pivot','axis','open_angle')}
    for k in attrs: g.addAttrib(hou.attribType.Prim,k,0)
    for k in vects: g.addAttrib(hou.attribType.Prim,k,0. if k=='open_angle' else (0.,0.,0.))
    for k in ('name','screen_part'): g.addAttrib(hou.attribType.Prim,k,'')
    if o['uvs']: g.addAttrib(hou.attribType.Vertex,'uv',(0.,0.,0.))
    uv=array('f')
    names,parts,paths=[],[],[]
    bind=all(hou.node('/mat/NaScreen_'+n) is not None for n in ('Wood','Brass','Wall','Paper')) and o['palette']!=3
    points=[]
    groups={}
    for _,verts,*_ in sections: points.extend(verts)
    g.createPoints(points)
    offset=0
    for m,verts,bay,side,zone,leaf,pivot,axis,angle in sections:
        for k,faces in m.groups.items():
            if not faces: continue
            n=len(faces)
            polys=[tuple(i+offset for i in reversed(f)) for f in faces]
            name='screen_'+k
            if name not in groups: groups[name]=g.createPrimGroup(name)
            groups[name].add(g.createPolygons(polys))
            for a,value in zip(attrs,(SCREEN_PARTS.index(k),bay,side,zone,leaf)):
                ids[a].extend(array('i',[value])*n)
            for a,value in zip(vects,(paint(k,o['palette'],o['gild']),pivot,axis,(angle,))):
                vects[a].extend(array('f',value)*n)
            names.extend([name]*n)
            parts.extend([k]*n)
            if bind:
                shader='Wood' if not o['gild'] and family(k)=='gold' else material(k)
                paths.extend(['/mat/NaScreen_'+shader]*n)
            if o['uvs']:
                # Project before rotation so that details stick to the same leaf through the whole swing.
                for f in faces: box_uv(uv,m.points,f[::-1],1./o['texsize'])
        offset+=len(verts)
    for k,v in ids.items(): g.setPrimIntAttribValuesFromString(k,v.tobytes())
    for k,v in vects.items(): g.setPrimFloatAttribValuesFromString(k,v.tobytes())
    for k,v in (('name',names),('screen_part',parts)): g.setPrimStringAttribValues(k,v)
    if bind:
        g.addAttrib(hou.attribType.Prim,'shop_materialpath','')
        g.setPrimStringAttribValues('shop_materialpath',paths)
    if o['uvs']: g.setVertexFloatAttribValuesFromString('uv',uv.tobytes())
    target.clear()
    target.merge(g)
