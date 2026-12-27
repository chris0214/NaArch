"""Studio previews. All meshes come directly from Houdini check.py OBJ outputs."""
from pathlib import Path
import bpy,sys,math
import numpy as np
from mathutils import Vector
from math import sin,cos,radians
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'src'))
sys.dont_write_bytecode=True
import roof
args=sys.argv[sys.argv.index('--')+1:]
draft='--draft' in args
names=[s for s in args if not s.startswith('--')] or ['trial','trial_color','base','stairs','octagon','square','lower','terrace','glaze']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='CUDA'
    prefs.get_devices()
    for d in prefs.devices: d.use=(d.type=='CUDA')
    if any(d.use for d in prefs.devices): scene.cycles.device='GPU'
except Exception as e: print(e)
print('CYCLES',scene.cycles.device,flush=True)
scene.render.use_persistent_data=True
scene.cycles.samples=5 if draft else 28
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=2
scene.cycles.sample_clamp_indirect=4
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.024
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio')
world=scene.world
world.use_nodes=True
n=world.node_tree.nodes
link=world.node_tree.links.new
ambient=n['Background']
ambient.inputs[0].default_value=(.51,.6,.73,1)
ambient.inputs[1].default_value=.49
camera_bg=n.new('ShaderNodeBackground')
tex=n.new('ShaderNodeTexCoord')
sep=n.new('ShaderNodeSeparateXYZ')
mix=n.new('ShaderNodeMixShader')
lp=n.new('ShaderNodeLightPath')
ramp=n.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(.024,.031,.042,1)
ramp.color_ramp.elements[1].color=(.086,.111,.142,1)
link(tex.outputs['Window'],sep.inputs[0])
link(sep.outputs['Y'],ramp.inputs[0])
link(ramp.outputs[0],camera_bg.inputs[0])
link(lp.outputs['Is Camera Ray'],mix.inputs[0])
link(ambient.outputs[0],mix.inputs[1])
link(camera_bg.outputs[0],mix.inputs[2])
link(mix.outputs[0],n['World Output'].inputs[0])
def aim(obj,p): obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(p,energy,size,rgb):
    data=bpy.data.lights.new('Panel','AREA')
    data.energy=energy
    data.color=rgb
    data.shape='DISK'
    data.size=size
    o=bpy.data.objects.new('Softbox',data)
    scene.collection.objects.link(o)
    o.location=p
    aim(o,(0,0,1.5))
    return o
light((-8,-10,17),3700,7,(1,.90,.755))
light((8,8,15),3650,7,(.76,.85,1.))
light((11,-10,5.8),1180,7,(.90,.94,1.))
light((-2,-10,3.5),470,6,(1.,.93,.86))
cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Portrait'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type='ORTHO'
cam.data.clip_end=200.
def material(key,palette):
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    bs=mat.node_tree.nodes['Principled BSDF']
    family=roof.PARTS[key][0]
    color=(.54,.532,.512) if not palette else roof.colour(key,palette)
    if palette and family=='gold': bs.inputs['Metallic'].default_value=.72
    bs.inputs['Roughness'].default_value=.58 if not palette else (.285 if family in ('glaze','gold') else .49)
    ao=mat.node_tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=.25
    ao.inputs['Color'].default_value=(*color,1.)
    ao.samples=3
    links=mat.node_tree.links
    nodes=mat.node_tree.nodes
    links.new(ao.outputs['Color'],bs.inputs['Base Color'])
    if palette and family in ('stone','wood','lacquer','glaze'):
        if family=='lacquer': bs.inputs['Roughness'].default_value=.36
        if family=='stone': bs.inputs['Roughness'].default_value=.74
        coord=nodes.new('ShaderNodeTexCoord')
        noise=nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=47. if family=='stone' else 23.
        noise.inputs['Detail'].default_value=3.
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.33 if family=='stone' else .125
        bump.inputs['Distance'].default_value=.009 if family=='stone' else .004
        links.new(coord.outputs['Object'],noise.inputs['Vector'])
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        if family=='stone':
            speck=nodes.new('ShaderNodeValToRGB')
            speck.color_ramp.elements[0].color=(*[v*.58 for v in color],1.)
            speck.color_ramp.elements[1].color=(*[v*1.24 for v in color],1.)
            links.new(noise.outputs['Fac'],speck.inputs['Fac'])
            links.new(speck.outputs[0],ao.inputs['Color'])
    return mat
def load_model(model,palette):
    for o in list(scene.objects):
        if o.type=='MESH':
            mesh=o.data
            bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.meshes.remove(mesh)
    bpy.ops.wm.obj_import(filepath=str(root/'work'/(model+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',use_split_objects=False,use_split_groups=True)
    coords=[]
    for ob in list(scene.objects):
        if ob.type!='MESH': continue
        group=ob.name.split('.')[0].split('_')[-1]
        key=next((k for k in sorted(roof.PARTS,key=len,reverse=True) if ob.name.split('.')[0].endswith(k)),None)
        if not key:
            print('Unexpected group',ob.name,flush=True)
            key='deck'
        ob.data.materials.clear()
        ob.data.materials.append(material(key,palette))
        v=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
        ob.data.vertices.foreach_get('co',v)
        matrix=np.array(ob.matrix_world)
        coords.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
    cloud=np.concatenate(coords)
    if model not in ('pure','frame','upper'):
        bpy.ops.mesh.primitive_plane_add(size=700,location=(0,0,-.004))
        ground=bpy.context.object
        ground.name='StudioFloorPlane'
        mat=bpy.data.materials.new('StudioFloor')
        mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(.092,.113,.128,1.) if palette else (.066,.087,.103,1.)
        bs.inputs['Roughness'].default_value=.71
        ground.data.materials.append(mat)
    print('MESH',model,len(coords),len(cloud),cloud.min(axis=0),cloud.max(axis=0),flush=True)
    return cloud
# model, azimuth from front, elevation, focus, view width, aspect, palette
views={
'wudian':('wudian',25,11,None,None,1.46,0),
'xieshan':('xieshan',39,9,None,None,1.46,0),
'zanjian':('zanjian',13,10,None,None,1.19,0),
'trial':('trial',29,8,None,None,1.32,0),
'trial_color':('trial',30,8,None,None,1.32,1),
'square':('square',24,9,None,None,1.13,1),
'octagon':('octagon',14,9,None,None,1.16,1),
'wide_octagon':('wide_octagon',12,8,None,None,1.53,1),
'lower':('lower',16,14,None,None,1.45,0),
'terrace':('terrace',16,33,None,None,1.53,0),
'column':('trial',21,4,(1.,-2.7,2.33),3.71,.91,1),
'braces':('trial',11,-8,(1.,-2.7,4.19),3.28,1.66,1),
'base':('trial',26,13,(1.,-2.7,1.074),2.08,1.48,1),
'drum':('drum',26,13,(1.,-2.7,1.074),2.08,1.48,1),
'bowl':('bowl',26,13,(1.,-2.7,1.074),2.08,1.48,1),
'seat':('trial',28,7,(2.,-2.65,1.28),3.35,1.57,1),
'stairs':('trial',25,19,(0.,-3.91,.62),4.94,1.63,1),
'interior':('trial',0,1.7,(0.,0.,2.54),7.77,1.59,1),
'stage':('lower',18,24,None,None,1.44,1),
'front':('trial',0,4,None,None,1.24,1),
'glaze':('xieshan',34,10,None,None,1.44,1),
'gold':('wudian',24,11,None,None,1.42,2),
'teal':('zanjian',14,12,None,None,1.19,1),
'pure':('pure',20,14,None,None,1.93,0),
'under':('upper',39,-23,None,None,1.7,0),
'frame':('frame',31,20,None,None,1.87,0),
'frame_color':('frame',31,19,None,None,1.85,1),
'joint':('frame',32,2,(4.7,-4.0,-.67),5.15,1.58,0),
'bracket':('wudian',18,-8,(3.1,-4.29,-1.00),5.55,1.7,1),
'joint_color':('wudian',39,-10,(5.7,-4.02,-.68),5.98,1.62,1),
'eave':('wudian',23,-17,(4.92,-4.54,-.73),6.4,1.72,0),
'detail':('wudian',-4,10,(5.86,-4.42,1.08),5.0,1.78,0),
'gable':('xieshan',69,5,(5.12,-.07,2.07),8.8,1.68,0),
'ridge':('wudian',-11,3,(6.0,-4.7,.69),4.5,1.68,0),
'crown':('zanjian',9,6,(0.,0.,3.45),3.3,1.5,0),
'crest':('xieshan',28,4,(4.22,0,3.49),3.82,1.65,0)}
import json
heights={x['name']:x['eave_y'] for x in json.loads((root/'work'/'results.json').read_text(encoding='utf8'))}
last=None
for name in names:
    model,az,el,target,scale,ratio,palette=views[name]
    if target and name in ('joint','bracket','joint_color','eave','detail','gable','ridge','crown','crest'):
        target=(*target[:2],target[2]+heights[model])
    if last!=(model,palette): points=load_model(model,palette)
    last=model,palette
    floor_obj=bpy.data.objects.get('StudioFloorPlane')
    if floor_obj: floor_obj.visible_camera=el>=2.
    az,el=map(radians,(az,el))
    d=Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
    cam.location=36*d
    aim(cam,(0,0,0))
    rotation=cam.rotation_euler.to_matrix()
    if target is None:
        arr=points@np.array(rotation)
        low=arr.min(axis=0)
        high=arr.max(axis=0)
        mid=(low+high)/2
        target=rotation@Vector(mid)
        size=high-low
        scale=max(size[0],size[1]*ratio)*1.105
    cam.location=Vector(target)+36*d
    cam.data.ortho_scale=scale
    scene.render.resolution_x=1050 if draft else 2100
    scene.render.resolution_y=round(scene.render.resolution_x/ratio)
    scene.render.filepath=str(root/('work' if draft else 'previews')/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,scene.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
print('RENDER COMPLETE',flush=True)
