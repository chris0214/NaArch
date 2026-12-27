"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
work=root/'work'/'bridge'
work.mkdir(parents=True,exist_ok=True)
mats=root/'examples'/'materials'/'white_marble'
argv=sys.argv[sys.argv.index('--')+1:]
draft='--draft' in argv
shots=[x for x in argv if not x.startswith('-')] or ['single','multi','flat','deck','crown','pier']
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
bg.inputs['Color'].default_value=(.195,.258,.31,1)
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
    elif key=='flagstone': tint=(.57,.596,.573)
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
def water():
    mat,ns,link,bs=make('Still water',(.014,.052,.058),.096)
    uv=ns.new('ShaderNodeTexCoord')
    mul=ns.new('ShaderNodeVectorMath')
    mul.operation='MULTIPLY'
    mul.inputs[1].default_value=(1.18,3.67,1.)
    link(uv.outputs['Object'],mul.inputs[0])
    noise=ns.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=2.05
    noise.inputs['Detail'].default_value=3.1
    noise.inputs['Roughness'].default_value=.475
    link(mul.outputs[0],noise.inputs[0])
    bump=ns.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.625
    bump.inputs['Distance'].default_value=.0145
    link(noise.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    bs.inputs['IOR'].default_value=1.342
    bs.inputs['Metallic'].default_value=.104
    return mat
def load(model,dry=False,below=False):
    for o in list(sc.objects):
        if o.type!='MESH': continue
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    pts=[]
    main=marble(model,False)
    bpy.ops.wm.obj_import(filepath=str(work/(model+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',
                          use_split_objects=False,use_split_groups=True)
    for ob in list(bpy.context.selected_objects):
        if ob.type!='MESH': continue
        if 'rail_' in ob.name: mat=main
        elif 'bridge_' in ob.name: mat=rock(ob.name.split('bridge_')[-1].split('.')[0])
        else: raise ValueError('Unexpected group '+ob.name)
        if not ob.data.uv_layers: raise ValueError('UVs missing for '+ob.name)
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        v=np.empty(len(ob.data.vertices)*3,dtype='f')
        ob.data.vertices.foreach_get('co',v)
        matrix=np.array(ob.matrix_world)
        pts.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
    points=np.concatenate(pts)
    lighting(max(7.,np.ptp(points[:,0])*.75))
    bpy.ops.mesh.primitive_plane_add(size=1300,location=(0,0,-.002 if dry else .362))
    ground=bpy.context.object
    ground.data.materials.append(make('Ink stone',(.045,.067,.081),.73)[0] if dry else water())
    if below: ground.visible_camera=False
    print('MESH',model,len(points),points.min(axis=0),points.max(axis=0),flush=True)
    return points

views={
 'single':('single',-24,11,None,None,1.72),
 'straight':('straight',-24,11,None,None,1.72),
 'lateral':('single',0,4,None,None,1.84),
 'multi':('multi',18,10,None,None,2.165),
 'flat':('flat',-33,18,None,None,2.09),
 'deck':('multi',-57,37,(-1.82,0.,4.58),8.41,1.59),
 'inlay':('multi',-66,56,(-.05,0.,4.38),4.17,1.48),
 'pier':('multi',-27,16,(-3.45,-1.12,1.64),5.72,1.74),
 'crown':('single',22,9,(0.,-1.514,4.76),3.91,1.63),
 'under':('single',-36,-11,(1.27,-.22,3.07),6.72,1.71),
 'five':('five',-18,12,None,None,2.8),
 'bare':('bare',-24,22,None,None,2.01),
 'detail':('fine',12,6,(0.,-1.514,5.19),4.47,1.54),
 'profile':('multi',0,3,None,None,2.66)}
last=None
for name in shots:
    model,az,el,target,scale,ratio=views[name]
    view=(model,name in ('lateral','bare','profile','under','detail'),name=='under')
    if last!=view: cloud=load(*view)
    last=view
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
        scale=max(size[0],size[1]*ratio)*1.148
        if name in ('single','flat','straight'): target.z-=scale*.004
        elif name in ('multi','five'): target.z-=scale*.018
    cam.location=Vector(target)+40*v
    cam.data.ortho_scale=scale
    sc.render.resolution_x=960 if draft else 2240
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    sc.render.filepath=str((work if draft else root/'previews'/'bridge')/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
print('RENDER COMPLETE',flush=True)
