"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
import roof
sys.path[:0]=[str(root/'src'/d) for d in ('qianqing','rail','stone')]
import study,projection,qing
linked='--linked' in sys.argv
series='qing' if linked else 'qianqing'
work=root/'work'/series
work.mkdir(parents=True,exist_ok=True)
(root/'previews'/series).mkdir(parents=True,exist_ok=True)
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
sc.cycles.samples=5 if draft else 24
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
    return lamp
def lighting(span):
    for obj in list(sc.objects):
        if obj.type=='LIGHT': bpy.data.objects.remove(obj,do_unlink=True)
    k=span
    for i,(position,power,size,color) in enumerate([
            ((-1.29,-.69,1.64),2160,.264,(1.,.902,.775)),
            ((.86,-1.13,.65),330,1.16,(.745,.865,1.)),
            ((.87,1.24,1.71),1105,.78,(.746,.92,1.)),
            ((-.32,-1.9,.44),226,.82,(1.,.975,.915))]):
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
    family,color=qing.q_material(section,key,False,style) if linked else study.look(section,key,False)
    mat,ns,link,bs=make(key,color,dict(Wood=.40,Paper=.82,Brass=.322,Tile=.361,
                                 Stone=.75,Marble=.62,Glass=.27,Wall=.83,Clay=.68)[family])
    if family=='Brass': bs.inputs['Metallic'].default_value=.43 if key.startswith(('ink_','head_','knee_','ang_')) else .87
    if family=='Paper':
        bs.inputs['Emission Color'].default_value=(*color,1.)
        bs.inputs['Emission Strength'].default_value=.17
    uv=ns.new('ShaderNodeTexCoord').outputs['UV']
    coord=uv
    if family=='Wood':
        grain=ns.new('ShaderNodeVectorMath')
        grain.operation='MULTIPLY'
        grain.inputs[1].default_value=(12,1.12,1) if key in ('post','column','pile','prop','baluster','board','board_warm','board_dark') else (1.,14.,1.)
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
        tex.inputs['Scale'].default_value=dict(Glass=24.,Wood=14.,Tile=36.,Brass=177.,Wall=125.,Paper=341.,Clay=80.)[family]
        tex.inputs['Detail'].default_value=3.
        link(coord,tex.inputs['Vector'])
        source=tex.outputs['Fac']
        var=ns.new('ShaderNodeMapRange')
        delta=dict(Glass=.12,Wood=.245,Wall=.36,Tile=.276,Brass=.086,Clay=.006,Paper=.17)[family]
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
    style={'hip':1,'spire':2}.get(model,0) if linked else 0
    meshes=[]
    for key in (model,):
        bpy.ops.wm.obj_import(filepath=str(work/(key+'.obj')),forward_axis='NEGATIVE_Z',up_axis='Y',
                              use_split_objects=False,use_split_groups=True)
        meshes.extend(bpy.context.selected_objects)
    points=[]
    faces=0
    for ob in meshes:
        if ob.type!='MESH': continue
        if ob.name.startswith('qing_'):ob.name='qq_'+ob.name[5:]
        if 'qq_' not in ob.name: raise ValueError('Unexpected group '+ob.name)
        part,key=ob.name.split('qq_')[-1].split('.')[0].split('_',1)
        if not ob.data.uv_layers: raise ValueError('missing UVs '+ob.name)
        if linked and model=='layers':
            # Exploded assembly plate. Only translate intact exported groups.
            matrix=ob.matrix_world.copy()
            matrix.translation.z+=dict(court=0.,columns=1.72,enclosure=1.72,brackets=5.0,
                                       ceiling=8.4,frame=11.2,timber=17.6,tiles=25.)[part]
            ob.matrix_world=matrix
        ob.data.materials.clear()
        ob.data.materials.append(finish(part,key,style,False))
        v=np.empty(len(ob.data.vertices)*3,dtype='f')
        ob.data.vertices.foreach_get('co',v)
        matrix=np.array(ob.matrix_world)
        points.append(v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
        faces+=len(ob.data.polygons)
    pts=np.concatenate(points)
    span=max(7.2,np.ptp(pts[:,0]),np.ptp(pts[:,1])*.8,np.ptp(pts[:,2])*.89)
    anchor=(pts[:,2].min()+pts[:,2].max())*.5
    floor_z=min(0.,pts[:,2].min())
    lighting(span)
    lamp(6,(-span*.35,-span*.98,anchor*.91),2.34*span*span,.63*span,(1.,.862,.748),(0.,0.,anchor))
    lamp(7,(.3,-3.35,3.34),128.,4.76,(1.,.82,.65),(-1.,2.7,6.64))
    lamp(8,(span*.6,-span*1.12,span*.156),1.276*span*span,.653*span,(.74,.882,1.),(0,-6.7,4.12))
    if model in ('dougong','frieze','ridgewood'):
        for lampobj in list(sc.objects):
            if lampobj.type=='LIGHT':bpy.data.objects.remove(lampobj,do_unlink=True)
        mid=(pts.min(axis=0)+pts.max(axis=0))*.5
        x,y,z=map(float,mid)
        for j,(position,power,size,tint) in enumerate([
              ((-4.5,-3.5,4.7),1042,2.68,(1.,.87,.693)),((3.7,-3.4,1.7),473,4.25,(.72,.88,1.)),
              ((.4,2.1,3.6),667,2.1,(.88,1.,.95)),((-.4,-4.5,-.7),230,3.,(1.,.936,.846))]):
            lamp(j,(x+position[0],y+position[1],z+position[2]),power,size,tint,mid)
    if model in ('sash','doorwork','fit','fitopen','fitfive','coffer'):
        for obj in list(sc.objects):
            if obj.type=='LIGHT':bpy.data.objects.remove(obj,do_unlink=True)
        tgt=tuple((pts.max(axis=0)+pts.min(axis=0))*.5)
        x,y,z=tgt
        k=span/7.2
        for j,(px,py,pz,wid,pwr,col) in enumerate([
                (-3.7,-3.9,3.1,3.25,698,(1.,.889,.707)), (4.1,-2.4,1.,2.6,417,(.746,.831,1.)),
                (2.,3.87,3.57,3.8,713,(1.,.856,.685)), (-3.5,4.1,1.19,2.,433,(.71,.862,1.)),
                (.0,-4.,.6,4.91,267,(1.,.938,.874))]):
            lamp(13+j,(x+px*k,y+py*k,z+pz*k),pwr*k*k,wid*k,col,tgt)
        if model=='coffer':
            lamp(21,(-3.,-1.6,z-4.7),821.,4.,(1.,.855,.691),tgt)
            lamp(22,(3.,2.4,z-2.7),367.,3.84,(.64,.806,1.),tgt)
    if model!='coffer':
        bpy.ops.mesh.primitive_plane_add(size=4200,location=(0,0,floor_z-.005))
        bpy.context.object.data.materials.append(make('Slate',(.037,.06,.073),.71)[0])
    print('MESH',model,faces,pts.min(axis=0),pts.max(axis=0),flush=True)
    return pts

views={
 'doors':('doorwork',-8.,3.,None,None,1.52),
 'backdoor':('doorwork',164.,5.,None,None,1.55),
 'pull':('doorwork',-17.,6.,(0.,.152,3.856),1.327,1.705),
 'bolts':('doorwork',168.,7.,(0.,.33,3.864),2.52,1.96),
 'cap':('doorwork',-18.,6.,(1.063,.054,5.537),2.279,1.78),
 'sash':('sash',-8.,4.,None,None,1.216),
 'fret':('sash',-23.,9.,(.92,-.01,3.28),2.32,1.67),
 'coffers':('coffer',-3.,-66.,None,None,1.245),
 'lotus':('coffer',-19.,-66.,(-.15,.217,7.01),2.873,1.72),
 'cofferback':('coffer',-24.,26.,None,None,1.86),
 'fit':('fit',-4.,2.,None,None,2.78),
 'fitfive':('fitfive',-10.,6.,None,None,3.415),
 'fitopen':('fitopen',-30.,13.,None,None,1.534),
 'timber':('gate',-5,-8,(3.29,-6.32,7.113),5.57,1.974),
 'sets':('dougong',-19,14,(-2.956,-6.22,7.683),2.71,1.765),
 'rearsets':('dougong',164,-4,(-2.956,-6.17,7.694),2.65,1.77),
 'fascia':('frieze',0,0,(0.,-6.259,7.026),8.54,3.065),
 'carve':('frieze',-12,-5,(3.44,-6.265,6.84),3.51,1.865),
 'ridgecloud':('ridgewood',-7,-5,(0.,0.,12.449),3.72,2.52),
 'south':('gate',0,0,None,None,2.03),
 'entry':('gate',-2,4.5,None,None,2.05),
 'court':('gate',20,8.8,None,None,1.936),
 'reverse':('gate',-151,10,None,None,1.96),
 'window':('gate',-17,2,(-10.39,-6.35,4.66),9.02,1.60),
 'wing':('gate',42,-6,(13.62,-7.15,8.55),8.52,1.57),
 'detail':('detail',-11,4,(12.56,0.,14.29),3.25,1.36),
 'profile':('detail',4,3,(12.56,0.,14.29),3.12,1.35),
 'kiss':('gate',-9,4,(12.62,-.01,14.23),3.37,1.32),
 'eaves':('gate',-14,-10,(.48,-8.20,7.96),1.83,1.8),
 'wingtip':('gate',24,-17,(15.29,-8.15,8.31),3.74,1.48),
 'corner':('angles',-10,33,(13.78,-6.12,8.48),8.73,1.46),
 'bones':('timbers',26,21,None,None,1.97),
 'match':('gate',0,0,None,None,1.5),
 'central':('gate',0,0,(0.,-6.,4.61),20.12,2.18),
 'gable':('gate',90,0,None,None,1.37),
 'inside':('gate',0,0,None,None,1.76)
}
if linked:
    views={
       'hall':('hall',26.,13.,None,None,1.51),
       'south':('hall',0.,2.,None,None,1.59),
       'join':('hall',-23.,1.,(-2.64,-5.55,5.44),6.2,1.65),
       'bones':('bones',29.,19.,None,None,1.48),
       'bearing':('bones',-22.,15.,(-4.16,-4.39,5.88),10.24,1.42),
       'hip':('hip',24.,14.,None,None,1.825),
       'spire':('spire',29.,14.,None,None,1.36),
       'layers':('layers',27.,14.,None,None,.813),
       'archive':('archive',25.,12.,None,None,1.78),
       'wide':('wide',-18.,9.,None,None,2.41)
    }
    if not shots:shots=list(views)
if not shots:
    # "detail" and "profile" require the separate --ridge-review export.
    shots=[key for mesh in ('gate','timbers','angles','dougong','frieze','ridgewood','doorwork','sash','coffer','fit','fitfive','fitopen') for key,v in views.items() if v[0]==mesh]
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
    cam.data.type='ORTHO'
    cam.location=Vector(target)+(12 if name=='wingtip' else 40)*v
    cam.data.ortho_scale=scale
    sc.view_settings.exposure=1.12 if name=='inside' else -.29
    if name in ('detail','profile','kiss','eaves','wingtip'):sc.view_settings.exposure=-.48 if name in ('detail','profile','kiss') else .14
    if model in ('frieze','dougong','ridgewood'):sc.view_settings.exposure=-.74
    if model in ('doorwork','sash','fit','fitfive','fitopen','coffer'):sc.view_settings.exposure=-.35
    if name=='match':
        grid=study.Grid(study.defaults())
        yaw,el,D,h,shift,roll=projection.fit(grid)
        direction=Vector((sin(yaw)*cos(el),-cos(yaw)*cos(el),sin(el)))
        right=Vector((cos(yaw),sin(yaw),0))
        up=direction.cross(right)
        center=Vector((0,-grid.D,grid.base))
        cam.data.type='PERSP'
        cam.data.sensor_width=36.
        cam.data.lens=50.
        cam.location=center+D*direction-h*right-shift*up
        aim(cam,cam.location-direction)
        cam.rotation_euler.rotate_axis('Z',roll)
    if name=='entry':
        cam.data.type='PERSP'
        cam.data.lens=52.
        cam.location=(-4.5,-65.,3.8)
        aim(cam,(0.,-1.,7.60))
    if name=='rearsets':
        fill=lamp(13,(-3.78,-3.59,7.47),272.,2.08,(1.,.956,.86),(-2.95,-6.2,7.74))
    if name=='timber':
        fill=lamp(12,(2.35,-10.1,5.58),413.,3.31,(1.,.93,.834),(3.3,-6.34,7.44))
        sc.view_settings.exposure=.04
    if name=='inside':
        lamp(11,(-1.55,-.39,3.68),650.,2.79,(1.,.831,.605),(0,.04,9.32))
        cam.data.type='PERSP'
        cam.data.lens=24.
        cam.location=(.34,-7.46,3.77)
        aim(cam,(.10,0.,6.37))
    if linked and name in ('join','bearing'):sc.view_settings.exposure=.25
    if linked and name=='layers':sc.view_settings.exposure=.24
    sc.render.resolution_x=(1440 if draft else 3840) if name=='match' else (1080 if draft else 2560)
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    sc.render.filepath=str((work if draft else root/'previews'/series)/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
    if name in ('rearsets','timber'):bpy.data.objects.remove(fill,do_unlink=True)
print('RENDER COMPLETE',flush=True)
