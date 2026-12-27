"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
import roof
work=root/'work'/'stone'
work.mkdir(parents=True,exist_ok=True)
mats=root/'examples'/'materials'/'white_marble'
argv=sys.argv[sys.argv.index('--')+1:]
draft='--draft' in argv
shots=[x for x in argv if not x.startswith('-')] or ['terrace','steps','court','octagon','double','link']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='CUDA'
    prefs.get_devices()
    for device in prefs.devices: device.use=(device.type=='CUDA')
    if any(x.use for x in prefs.devices): sc.cycles.device='GPU'
except Exception as exc: print(exc)
print('CYCLES',sc.cycles.device,flush=True)
sc.render.use_persistent_data=True
sc.cycles.samples=5 if draft else 34
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.021
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.cycles.glossy_bounces=2
sc.cycles.diffuse_bounces=2
sc.cycles.sample_clamp_indirect=5.
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Silk')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.169,.221,.239,1)
bg.inputs['Strength'].default_value=.58
def aim(obj,p): obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam)
sc.camera=cam
cam.data.type='ORTHO'
cam.data.clip_end=250.
def lamp(i,p,w,size,tint,target):
    data=bpy.data.lights.new('Softbox'+str(i),'AREA')
    data.energy=w
    data.size=size
    data.color=tint
    lamp=bpy.data.objects.new('Softbox',data)
    sc.collection.objects.link(lamp)
    lamp.location=p
    aim(lamp,target)
def lighting(span):
    for obj in list(sc.objects):
        if obj.type=='LIGHT': bpy.data.objects.remove(obj,do_unlink=True)
    k=span
    for i,(position,power,size,color) in enumerate([
            ((-1.16,-.605,1.35),2050,.485,(1.,.865,.695)),
            ((.86,-1.13,.65),416,1.16,(.745,.865,1.)),
            ((.33,.67,1.245),1775,.67,(.746,.92,1.)),
            ((-.32,-1.9,.44),305,.82,(1.,.975,.915))]):
        lamp(i,[k*v for v in position],power*(k/6.)**2,size*k,color,(0,0,k*.136))
def make(name,base,rough):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*base,1.)
    bs.inputs['Roughness'].default_value=rough
    return mat,nodes,links.new,bs
def marble(key,clay):
    mat,ns,link,bs=make('Alabaster',(.774,.754,.70),.62)
    uv=ns.new('ShaderNodeTexCoord')
    ao=ns.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=.12
    ao.samples=4
    ao.inputs['Color'].default_value=(.773,.755,.728,1.)
    link(ao.outputs['Color'],bs.inputs['Base Color'])
    if clay: return mat
    def tex(suffix):
        t=ns.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(str(mats/('white_marble_'+suffix+'_2k.jpg')),check_existing=True)
        if suffix=='rough': t.image.colorspace_settings.name='Non-Color'
        t.extension='REPEAT'
        link(uv.outputs['UV'],t.inputs['Vector'])
        return t.outputs['Color']
    mix=ns.new('ShaderNodeMixRGB')
    mix.inputs[0].default_value=.50
    mix.inputs[1].default_value=(.778,.771,.755,1)
    link(tex('diff'),mix.inputs[2])
    link(mix.outputs[0],ao.inputs['Color'])
    rough=ns.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value=.39
    rough.inputs['To Max'].default_value=.78
    link(tex('rough'),rough.inputs['Value'])
    link(rough.outputs[0],bs.inputs['Roughness'])
    noise=ns.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=376.
    noise.inputs['Detail'].default_value=2.
    link(uv.outputs['Object'],noise.inputs[0])
    bump=ns.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.165
    bump.inputs['Distance'].default_value=.00122
    link(noise.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat

def rock(key):
    if key in ('mortar','wall_bed','support_bed','deck_bed'): tint=(.159,.178,.19)
    elif key in ('arch','arch_trim','medallion','rosette','keystone','cornice','drip','springer',
                 'quoin','prow_cap','coping','lintel'): tint=(.74,.737,.672)
    elif key in ('flagstone','tread','paving','step_core','nosing'): tint=(.62,.65,.64)
    elif key=='paving_alt': tint=(.539,.591,.585)
    elif key=='waist': tint=(.533,.58,.58)
    elif key=='ramp': tint=(.859,.864,.811)
    elif key in ('flank_block','flank_base'): tint=(.56,.593,.593)
    elif key in ('bed','lower_bed','upper_bed'): tint=(.355,.406,.421)
    elif key in ('top_beam','bottom_beam','cheek'): tint=(.548,.60,.604)
    elif key=='inlay' or key.startswith('paving_'): tint=(.169,.211,.235)
    elif key in ('footing','cutwater'): tint=(.356,.415,.43)
    else: tint=(.469,.519,.535)
    mat,ns,link,bs=make(key,tint,.72)
    uv=ns.new('ShaderNodeTexCoord')
    def tex(suffix):
        t=ns.new('ShaderNodeTexImage')
        path=root/'examples'/'materials'/'rock_01'/('rock_01_'+suffix+'_2k.jpg')
        t.image=bpy.data.images.load(str(path),check_existing=True)
        if suffix=='rough': t.image.colorspace_settings.name='Non-Color'
        link(uv.outputs['UV'],t.inputs['Vector'])
        return t.outputs['Color']
    obj=ns.new('ShaderNodeNewGeometry')
    rock=tex('diff')
    mix=ns.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.62
    mix.inputs[1].default_value=(*tint,1)
    link(rock,mix.inputs[2])
    var=ns.new('ShaderNodeMapRange')
    var.inputs['To Min'].default_value=.837
    var.inputs['To Max'].default_value=1.08
    link(obj.outputs['Random Per Island'],var.inputs[0])
    mul=ns.new('ShaderNodeVectorMath')
    mul.operation='SCALE'
    link(mix.outputs[0],mul.inputs[0])
    link(var.outputs[0],mul.inputs['Scale'])
    ao=ns.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=.205
    ao.samples=5
    link(mul.outputs[0],ao.inputs['Color'])
    link(ao.outputs[0],bs.inputs['Base Color'])
    link(tex('rough'),bs.inputs['Roughness'])
    bump=ns.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.42
    bump.inputs['Distance'].default_value=.016
    link(rock,bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat
def assembly(key):
    family,rgb=roof.PARTS[key]
    if family=='stone': rgb=tuple(x*.846 for x in rgb)
    mat,ns,link,bs=make(key,rgb,.31 if family in ('glaze','gold') else .57)
    ao=ns.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Color'].default_value=(*rgb,1.)
    ao.inputs['Distance'].default_value=.24
    ao.samples=3
    link(ao.outputs[0],bs.inputs['Base Color'])
    if family=='gold': bs.inputs['Metallic'].default_value=.7
    return mat
def load(model):
    for o in list(sc.objects):
        if o.type!='MESH': continue
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    pts=[]
    main=marble(model,False)
    for name in [model]+{'court':['pavilion'],'link':['bridge']}.get(model,[]):
        bpy.ops.wm.obj_import(filepath=str(work/(name+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',
                              use_split_objects=False,use_split_groups=True)
        for ob in list(bpy.context.selected_objects):
            if ob.type!='MESH': continue
            if name=='pavilion':
                key=next((k for k in sorted(roof.PARTS,key=len,reverse=True) if ob.name.split('.')[0].endswith(k)),None)
                if not key: raise ValueError('Unexpected group '+ob.name)
                mat=assembly(key)
            elif 'rail_' in ob.name: mat=main
            elif 'bridge_' in ob.name: mat=rock(ob.name.split('bridge_')[-1].split('.')[0])
            elif 'stone_' in ob.name:
                key=ob.name.split('stone_')[-1].split('.')[0]
                mat=rock(key) if key in ('paving','paving_alt','bed','step_core','tread','nosing','footing','waist',
                     'lower_bed','upper_bed','cheek','bottom_beam','top_beam','flank_block','flank_base','ramp') else main
            else: raise ValueError('Unexpected group '+ob.name)
            if name!='pavilion' and not ob.data.uv_layers: raise ValueError('UVs missing for '+ob.name)
            ob.data.materials.clear()
            ob.data.materials.append(mat)
            v=np.empty(len(ob.data.vertices)*3,dtype='f')
            ob.data.vertices.foreach_get('co',v)
            matrix=np.array(ob.matrix_world)
            pts.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
    points=np.concatenate(pts)
    lighting(max(6.6,np.ptp(points[:,0])*.904))
    bpy.ops.mesh.primitive_plane_add(size=1300,location=(0,0,-.003))
    ground=bpy.context.object
    ground.data.materials.append(make('Ink stone',(.038,.064,.079),.64)[0])
    print('MESH',model,len(points),points.min(axis=0),points.max(axis=0),flush=True)
    return points

views={
 'terrace':('terrace',-28,19,None,None,1.83),
 'facade':('terrace',-6,10,None,None,2.28),
 'waist':('terrace',-22,7,(-3.21,-2.72,.776),2.53,1.62),
 'mould':('terrace',-53,12,(-4.06,-2.69,.878),3.05,1.38),
 'steps':('steps',-32,26,None,None,1.52),
 'ramp':('steps',8,43,(0.,-2.07,1.),3.42,1.08),
 'terminal':('steps',-38,11,(-2.09,-3.78,.63),2.054,1.27),
 'court':('court',-24,14,None,None,1.19),
 'floor':('court',17,18,(.0,-4.481,1.46),6.92,1.71),
 'double':('double',-30,18,None,None,1.76),
 'octagon':('octagon',16,20,None,None,1.92),
 'link':('link',-30,15,None,None,2.36),
 'join':('link',-55,18,(-5.17,-.634,2.11),5.787,1.76),
 'plain':('plain',-28,19,None,None,1.83),
 'cloud':('cloud',26,23,None,None,1.56),
 'triple':('triple',-30,21,None,None,1.76)}
last=None
for name in shots:
    model,az,el,target,scale,ratio=views[name]
    if model=='plain':
        # Match the carved version pixel for pixel, even with lower post caps.
        cloud=load('terrace')
        load(model)
    elif last!=model: cloud=load(model)
    last=model
    a,e=radians(az),radians(el)
    v=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.location=40*v
    aim(cam,(0,0,0))
    if target is None:
        R=cam.rotation_euler.to_matrix()
        arr=cloud@np.asarray(R)
        lo=arr.min(axis=0)
        hi=arr.max(axis=0)
        target=R@Vector((lo+hi)/2.)
        size=hi-lo
        scale=max(size[0],size[1]*ratio)*1.113
    cam.location=Vector(target)+40*v
    cam.data.ortho_scale=scale
    sc.render.resolution_x=960 if draft else 2240
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    sc.render.filepath=str((work if draft else root/'previews'/'stone')/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
print('RENDER COMPLETE',flush=True)
