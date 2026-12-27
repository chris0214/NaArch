"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
import roof
work=root/'work'/'rail'
work.mkdir(parents=True,exist_ok=True)
mats=root/'examples'/'materials'/'white_marble'
argv=sys.argv[sys.argv.index('--')+1:]
draft='--draft' in argv
shots=[x for x in argv if not x.startswith('-')] or ['straight','relief','drum','stairs','court']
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
bg.inputs['Color'].default_value=(.128,.19,.24,1)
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
            ((-1.16,-.605,1.35),2100,1.06,(1.,.888,.753)),
            ((.86,-1.13,.65),660,.96,(.745,.865,1.)),
            ((.33,.67,1.245),1980,.69,(.746,.92,1.)),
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
def load(model,clay=False):
    for o in list(sc.objects):
        if o.type!='MESH': continue
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    pts=[]
    main=marble(model,clay)
    for name in [model]+({'court':['pavilion'],'facade':['terrace']}.get(model,[])):
        bpy.ops.wm.obj_import(filepath=str(work/(name+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',
                              use_split_objects=False,use_split_groups=True)
        for ob in list(bpy.context.selected_objects):
            if ob.type!='MESH': continue
            mat=main
            if name!=model:
                key=next((k for k in sorted(roof.PARTS,key=len,reverse=True) if ob.name.split('.')[0].endswith(k)),None)
                if not key: raise ValueError('Unexpected group '+ob.name)
                mat=assembly(key)
            elif not ob.data.uv_layers and not clay: raise ValueError('UVs missing for '+ob.name)
            ob.data.materials.clear()
            ob.data.materials.append(mat)
            v=np.empty(len(ob.data.vertices)*3,dtype='f')
            ob.data.vertices.foreach_get('co',v)
            matrix=np.array(ob.matrix_world)
            pts.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
    points=np.concatenate(pts)
    lighting(6.2 if model not in ('loop','court','facade') else 12.5)
    bpy.ops.mesh.primitive_plane_add(size=1300,location=(0,0,-.002))
    ground=bpy.context.object
    ground.data.materials.append(make('Ink stone',(.036,.064,.079),.61)[0])
    print('MESH',model,len(points),points.min(axis=0),points.max(axis=0),flush=True)
    return points

# Name, camera azimuth and elevation, target (Blender Z up), width, image aspect ratio.
views={
 'straight':('straight',-17,10,None,None,2.44),
 'front':('straight',0,3,None,None,3.04),
 'relief':('straight',12,8,(0.,-.03,.565),1.979,1.72),
 'clay':('straight',12,8,(0.,-.03,.565),1.979,1.72),
 'bud':('straight',-33,16,(-.76,.0,1.074),.867,1.21),
 'drum':('straight',25,9,(2.405,0.,.663),1.597,1.06),
 'corner':('corner',31,19,None,None,1.8),
 'cloud':('corner',-7,9,(-.026,-.015,.711),2.42,1.48),
 'plain':('plain',-15,12,None,None,2.44),
 'loop':('loop',21,28,None,None,1.67),
 'stairs':('stairs',39,21,None,None,1.51),
 'side':('stairs',72,9,None,None,1.64),
 'path':('path',-16,13,None,None,2.34),
 'court':('court',19,9,None,None,1.238),
 'facade':('facade',20,23,None,None,1.806),
 'gate':('facade',25,16,(.0,-4.33,1.1),6.47,1.75),
 'vase':('straight',20,7,(.25,-.04,.775),1.08,2.04)}
last=None
for name in shots:
    model,az,el,target,scale,ratio=views[name]
    if last!=(model,name=='clay'): cloud=load(model,name=='clay')
    last=model,name=='clay'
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
        scale=max(size[0],size[1]*ratio)*1.108
    cam.location=Vector(target)+40*v
    cam.data.ortho_scale=scale
    sc.render.resolution_x=1060 if draft else 2240
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    sc.render.filepath=str((work if draft else root/'previews'/'rail')/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
print('RENDER COMPLETE',flush=True)
