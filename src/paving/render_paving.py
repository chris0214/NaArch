"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
import roof
sys.path.insert(0,str(root/'src'/'wall'))
sys.path.insert(0,str(root/'src'/'screen'))
sys.path.insert(0,str(root/'src'/'rail'))
import wall
sys.path.insert(0,str(root/'src'/'paving'))
import paving
work=root/'work'/'paving'
work.mkdir(parents=True,exist_ok=True)
(root/'previews'/'paving').mkdir(parents=True,exist_ok=True)
mats=root/'examples'/'materials'/'white_marble'
argv=sys.argv[sys.argv.index('--')+1:]
draft='--draft' in argv
shots=[x for x in argv if not x.startswith('-')]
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
sc.cycles.samples=5 if draft else 21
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
bg.inputs['Color'].default_value=(.19,.237,.30,1)
bg.inputs['Strength'].default_value=.58
def aim(obj,p): obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam)
sc.camera=cam
cam.data.type='ORTHO'
cam.data.sensor_fit='HORIZONTAL'
cam.data.clip_end=2800.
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
            ((-1.16,-.725,1.35),2010,.688,(1.,.865,.695)),
            ((.86,-1.13,.65),530,1.16,(.745,.865,1.)),
            ((.33,.67,1.245),1775,.67,(.746,.92,1.)),
            ((-.32,-1.9,.44),319,.82,(1.,.975,.915))]):
        lamp(i,[k*v for v in position],power*(k/6.)**2,size*k,color,(0,0,k*.366))
def make(name,base,rough):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*base,1.)
    bs.inputs['Roughness'].default_value=rough
    return mat,nodes,links.new,bs
def finish(key,style,paver=False):
    family,color=('Stone',paving.look(key,style)) if paver else wall.look(key,style)
    mat,ns,link,bs=make(key,color,dict(Wood=.40,Paper=.82,Brass=.322,Tile=.282,
                                 Stone=.75,Marble=.62,Wall=.83,Clay=.68)[family])
    if paver:
        bs.inputs['Roughness'].default_value=.46 if not key.startswith('mortar') else .85
    if family=='Brass': bs.inputs['Metallic'].default_value=.87
    if family=='Paper':
        bs.inputs['Emission Color'].default_value=(*color,1.)
        bs.inputs['Emission Strength'].default_value=.17
    uv=ns.new('ShaderNodeTexCoord').outputs['UV']
    coord=uv
    if family=='Wood':
        grain=ns.new('ShaderNodeVectorMath')
        grain.operation='MULTIPLY'
        grain.inputs[1].default_value=(12,1.12,1) if key in ('post','column','stile','jamb','baluster') else (1.,14.,1.)
        link(uv,grain.inputs[0])
        coord=grain.outputs[0]
    if family in ('Stone','Marble'):
        tex=ns.new('ShaderNodeTexImage')
        path='white_marble' if family=='Marble' else 'rock_01'
        tex.image=bpy.data.images.load(str(root/'examples'/'materials'/path/(path+'_diff_2k.jpg')),check_existing=True)
        link(uv,tex.inputs['Vector'])
        mix=ns.new('ShaderNodeMixRGB')
        mix.inputs[0].default_value=.44 if paver else .497
        mix.inputs[1].default_value=(*color,1.)
        if family=='Stone': mix.blend_type='MULTIPLY'
        link(tex.outputs['Color'],mix.inputs[2])
        tint=mix.outputs[0]
        source=tex.outputs['Color']
    else:
        tex=ns.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=dict(Wood=14.,Tile=36.,Brass=177.,Wall=125.,Paper=341.,Clay=80.)[family]
        tex.inputs['Detail'].default_value=3.
        link(coord,tex.inputs['Vector'])
        source=tex.outputs['Fac']
        var=ns.new('ShaderNodeMapRange')
        delta=dict(Wood=.314,Wall=.36,Tile=.176,Brass=.086,Clay=.006,Paper=.17)[family]
        var.inputs['To Min'].default_value=1.-delta
        var.inputs['To Max'].default_value=1.+delta
        link(source,var.inputs[0])
        mul=ns.new('ShaderNodeVectorMath')
        mul.operation='SCALE'
        mul.inputs[0].default_value=color
        link(var.outputs['Result'],mul.inputs['Scale'])
        tint=mul.outputs[0]
    ao=ns.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=.175 if family not in ('Paper','Brass') else .064
    ao.samples=3
    link(tint,ao.inputs['Color'])
    link(ao.outputs['Color'],bs.inputs['Base Color'])
    bump=ns.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.006 if paver else .014 if family=='Stone' else .0023 if family=='Wall' else .00078
    bump.inputs['Strength'].default_value=.254 if family=='Stone' else .134
    link(source,bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat

def load(model):
    for o in list(sc.objects):
        if o.type!='MESH': continue
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    style={'pebble':1,'brick':2,'walk':3,'court_walk':3}.get(model,0)
    meshes=[]
    for key in (('court','wall','pavilion') if model=='court' else ('court',) if model=='plan' else (model,)):
        bpy.ops.wm.obj_import(filepath=str(work/(key+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',
                              use_split_objects=False,use_split_groups=True)
        meshes.extend(bpy.context.selected_objects)
    points=[]
    faces=0
    for ob in meshes:
        if ob.type!='MESH': continue
        ob.data.materials.clear()
        if 'pave_' in ob.name:
            part,key=ob.name.split('pave_')[-1].split('.')[0].split('_',1)
            if not ob.data.uv_layers: raise ValueError('missing UVs '+ob.name)
            ob.data.materials.append(finish(key,style,True))
        elif 'wall_' in ob.name:
            part,key=ob.name.split('wall_')[-1].split('.')[0].split('_',1)
            if not ob.data.uv_layers: raise ValueError('missing UVs '+ob.name)
            ob.data.materials.append(finish(key,style))
        elif model=='court':
            key=ob.name.split('.')[0]
            family,color=roof.PARTS[key]
            ob.data.materials.append(make(key,color,.31 if family=='glaze' else .53)[0])
        else: raise ValueError('Unexpected group '+ob.name)
        v=np.empty(len(ob.data.vertices)*3,dtype='f')
        ob.data.vertices.foreach_get('co',v)
        matrix=np.array(ob.matrix_world)
        points.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
        faces+=len(ob.data.polygons)
    pts=np.concatenate(points)
    span=max(7.2,np.ptp(pts[:,0]),np.ptp(pts[:,1])*.8,np.ptp(pts[:,2])*.89)
    lighting(span)
    anchor=(pts[:,2].min()+pts[:,2].max())*.5
    lamp(6,(-span*.35,-span*.98,anchor*.91),2.34*span*span,.63*span,(1.,.862,.748),(0.,0.,anchor))
    bpy.ops.mesh.primitive_plane_add(size=4200,location=(0,0,-.122 if model not in ('court','walk') else -.003))
    bpy.context.object.data.materials.append(make('Slate',(.021,.036,.046),.71)[0])
    print('MESH',model,faces,pts.min(axis=0),pts.max(axis=0),flush=True)
    return pts

views={
 'lotus':('lotus',12,61,None,None,1.46),
 'over':('lotus',0,89.99,None,None,1.38),
 'petals':('lotus',-21,50,(0.,0.,0.),3.78,1.37),
 'vein':('lotus',12,29,(-.48,-.51,0.),1.28,1.53),
 'fret':('lotus',-17,36,(-1.59,-2.038,0.),1.971,1.84),
 'plain':('plain',0,89.99,None,None,1.38),
 'stone':('stone',-18,41,None,None,1.736),
 'bond':('stone',14,27,(-2.59,-1.032,0.),2.154,1.68),
 'brick':('brick',-14,60,None,None,1.59),
 'corner':('brick',29,47,(2.57,-1.746,0.),2.94,1.473),
 'pebble':('pebble',-12,61,None,None,1.38),
 'plum':('pebble',0,89.99,(0.,0.,0.),2.99,1.17),
 'grain':('pebble',-13,26,(-1.54,-.096,0.),1.238,1.598),
 'path':('path',-14,46,None,None,1.899),
 'turn':('path',-19,67,(-2.69,-2.42,0.),5.88,1.49),
 'trace':('path',0,89.99,None,None,1.98),
 'walk':('walk',0,89.99,None,None,1.98),
 'bend':('bend',10,51,None,None,2.03),
 'court':('court',26,38,None,None,1.47),
 'plan':('plan',0,89.99,None,None,1.143),
 'above':('court',0,69,None,None,1.316),
 'framed':('court',0,0,(0.,0.,1.56),4.8,1.43),
 'inside':('court',0,0,(0.,0.,1.56),4.8,1.58),
 'landing':('court',0,0,(0.,0.,.41),3.99,1.72),
 'court_walk':('court_walk',0,89.99,None,None,1.143),
 'entry':('court',-8,50,(0.,-5.117,0.),4.76,1.374)}
last=None
for name in shots or sorted(views,key=lambda k: views[k][0]):
    model,az,el,target,scale,ratio=views[name]
    if last!=model: cloud=load(model)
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
        scale=max(size[0],size[1]*ratio)*1.124
    cam.data.type='ORTHO'
    cam.location=Vector(target)+40*v
    cam.data.ortho_scale=scale
    sc.view_settings.exposure=.59 if name=='framed' else 0.
    if name=='framed':
        cam.data.type='PERSP'
        cam.data.lens=31.
        cam.location=(0.,-10.45,1.28)
        aim(cam,(0.,0.,.796))
    if name=='inside':
        cam.data.type='PERSP'
        cam.data.lens=23.
        cam.location=(1.635,-4.92,1.51)
        aim(cam,(4.11,.15,.32))
        sc.view_settings.exposure=.48
    if name=='landing':
        cam.data.type='PERSP'
        cam.data.lens=21.
        cam.location=(.487,-5.18,1.229)
        aim(cam,(-.04,-3.576,.122))
        sc.view_settings.exposure=.38
    sc.render.resolution_x=880 if draft else 2240
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    sc.render.filepath=str((work if draft else root/'previews'/'paving')/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
print('RENDER COMPLETE',flush=True)
