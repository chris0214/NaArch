"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
import roof
sys.path[:0]=[str(root/"src"/"rail"),str(root/"src"/"screen")]
sys.path[:0]=[str(root/'src'/'tower'),str(root/'src'/'stone')]
import tower
work=root/'work'/'tower'
work.mkdir(parents=True,exist_ok=True)
mats=root/'examples'/'materials'/'white_marble'
argv=sys.argv[sys.argv.index('--')+1:]
draft='--draft' in argv
shots=[x for x in argv if not x.startswith('-')] or ['double','triple','hex','oct','study']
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
sc.cycles.samples=5 if draft else 28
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
def finish(section,key,style,stone_guard):
    family,color=tower.look(section,key,style,True,stone_guard)
    mat,ns,link,bs=make(key,color,dict(Wood=.40,Paper=.82,Brass=.322,Tile=.282,
                                 Stone=.75,Marble=.62,Wall=.83,Clay=.68)[family])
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
        mix.inputs[0].default_value=.497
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
    bump.inputs['Distance'].default_value=.014 if family=='Stone' else .0023 if family=='Wall' else .00078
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
    style={'triple':1,'hex':2,'loft':2,'study':3,'cut':3}.get(model,0)
    meshes=[]
    for key in (('deck','stairs') if model=='landing' else (model,)):
        bpy.ops.wm.obj_import(filepath=str(work/(key+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',
                              use_split_objects=False,use_split_groups=True)
        meshes.extend(bpy.context.selected_objects)
    points=[]
    faces=0
    for ob in meshes:
        if ob.type!='MESH': continue
        if 'tower_' not in ob.name: raise ValueError('Unexpected group '+ob.name)
        part,key=ob.name.split('tower_')[-1].split('.')[0].split('_',1)
        if not ob.data.uv_layers: raise ValueError('missing UVs '+ob.name)
        ob.data.materials.clear()
        ob.data.materials.append(finish(part,key,style,model=='oct'))
        v=np.empty(len(ob.data.vertices)*3,dtype='f')
        ob.data.vertices.foreach_get('co',v)
        matrix=np.array(ob.matrix_world)
        points.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
        faces+=len(ob.data.polygons)
    pts=np.concatenate(points)
    span=max(7.2,np.ptp(pts[:,0]),np.ptp(pts[:,2])*.89)
    lighting(span)
    anchor=(pts[:,2].min()+pts[:,2].max())*.5
    lamp(6,(-span*.35,-span*.98,anchor*.91),2.34*span*span,.63*span,(1.,.862,.748),(0.,0.,anchor))
    bpy.ops.mesh.primitive_plane_add(size=4200,location=(0,0,min(0.,pts[:,2].min())-.005))
    bpy.context.object.data.materials.append(make('Slate',(.037,.06,.073),.71)[0])
    print('MESH',model,faces,pts.min(axis=0),pts.max(axis=0),flush=True)
    return pts

views={
 'double':('double',-26,13,None,None,1.20),
 'front':('double',0,4,None,None,1.20),
 'promenade':('double',24,9,(0.,-3.99,8.35),11.64,1.83),
 'corner':('double',-44,23,(-5.02,-3.96,6.67),6.78,1.497),
 'bracket':('double',-13,2,(1.46,-4.53,4.92),6.76,1.76),
 'triple':('triple',-30,13,None,None,1.025),
 'gold':('triple',34,23,(-1.,-2.,14.74),19.36,1.58),
 'hex':('hex',-14,13,None,None,.89),
 'open':('hex',-18,10,(0.,-2.21,9.21),12.28,1.37),
 'oct':('oct',-19,16,None,None,1.135),
 'marble':('oct',15,13,(0.,-3.58,8.02),10.54,1.627),
 'study':('study',-29,19,None,None,.928),
 'loft':('loft',29,15,None,None,1.18),
 'indoor':('loft',19,4,(0.,1.0,3.69),9.24,1.39),
 'stairs':('stairs',32,24,None,None,1.035),
 'landing':('landing',-26,62,(-.15,1.74,7.32),7.6,1.36),
 'walkway':('landing',-31,41,(0.,0.,6.62),19.42,1.36),
 'well':('deck',41,61,(-.16,1.42,7.12),7.61,1.44),
 'deck':('deck',-31,41,(0.,0.,6.62),19.42,1.36),
 'waist':('waist',-28,48,None,None,1.33),
 'floor':('floor',-27,22,None,None,1.53),
 'frame':('frame',-28,17,None,None,1.201),
 'rail':('rail',27,11,(1.66,-4.77,7.66),4.03,1.863),
 'fine':('fine',-19,-5,(1.12,-6.45,6.05),4.17,1.77)}
last=None
for name in shots:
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
    cam.location=Vector(target)+40*v
    cam.data.ortho_scale=scale
    sc.render.resolution_x=880 if draft else 2240
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    sc.render.filepath=str((work if draft else root/'previews'/'tower')/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
print('RENDER COMPLETE',flush=True)
