"""Cycles renders of Houdini's exported geometry. No mesh editing or generated illustrations."""
import bpy,sys,math,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
sys.path.insert(0,str(root/'src'/'tang'))
import tang
series='tang'
work=root/'work'/series/'timber'
work.mkdir(parents=True,exist_ok=True)
(root/'previews'/series).mkdir(parents=True,exist_ok=True)
argv=sys.argv[sys.argv.index('--')+1:]
final='--final' in argv
if final:work=work.parent/'final'
ends='--ends' in argv
bearing_mode='--bearings' in argv or ends
frame_mode='--frame' in argv or bearing_mode
joints='--joints' in argv or frame_mode
if joints:work=work.parent/('ends' if ends else 'bearings' if bearing_mode else 'frame' if frame_mode else 'joints')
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
    lamp=bpy.data.objects.new('Softbox'+str(i),data)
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
def finish(section,key,cut=None):
    socket=key in ('ludou','sandou','douear','jiaohu','qiang')
    family,color=tang.look(section,'ludou' if socket else key,False)
    mat,ns,link,bs=make(key,color,dict(Wood=.52,Paper=.82,Brass=.322,Tile=.69,
                                 Stone=.75,Marble=.62,Glass=.27,Wall=.83,Clay=.68)[family])
    if family=='Brass': bs.inputs['Metallic'].default_value=.43 if key=='iron' else .87
    uv=ns.new('ShaderNodeTexCoord').outputs['UV']
    coord=uv
    if family=='Wood':
        grain=ns.new('ShaderNodeVectorMath')
        grain.operation='MULTIPLY'
        grain.inputs[1].default_value=(12,1.12,1) if key in ('pillar','posttenon','doushuan','anxie','zuoxie','slats','boards','boards2','post','column','pile','prop','baluster','board','board_warm','board_dark') else (1.,14.,1.)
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
        tex.inputs['Scale'].default_value=dict(Glass=24.,Wood=14.,Tile=36.,Brass=177.,Wall=125.,Paper=341.,Clay=12.)[family]
        tex.inputs['Detail'].default_value=3.
        link(coord,tex.inputs['Vector'])
        source=tex.outputs['Fac']
        var=ns.new('ShaderNodeMapRange')
        delta=dict(Glass=.12,Wood=.63,Wall=.36,Tile=.573,Brass=.086,Clay=.319,Paper=.17)[family]
        var.inputs['To Min'].default_value=1.-delta
        var.inputs['To Max'].default_value=1.+delta
        link(source,var.inputs[0])
        mul=ns.new('ShaderNodeVectorMath')
        mul.operation='SCALE'
        mul.inputs[0].default_value=color
        link(var.outputs['Result'],mul.inputs['Scale'])
        tint=mul.outputs[0]
        if family=='Wood' and key not in ('iron','boards','boards2'):
            # Add low-frequency variation using world positions so the patina
            # crosses the UV seams in the same scale on old and new geometry.
            geom=ns.new('ShaderNodeNewGeometry')
            pores=ns.new('ShaderNodeTexNoise')
            pores.inputs['Scale'].default_value=5.4
            pores.inputs['Detail'].default_value=5.5
            pores.inputs['Roughness'].default_value=.78
            link(geom.outputs['Position'],pores.inputs['Vector'])
            ramp=ns.new('ShaderNodeValToRGB')
            ramp.color_ramp.elements[0].position=.26
            ramp.color_ramp.elements[0].color=(.45,.398,.354,1.)
            ramp.color_ramp.elements[1].position=.72
            ramp.color_ramp.elements[1].color=(1.39,1.46,1.67,1.)
            link(pores.outputs['Fac'],ramp.inputs[0])
            stain=ns.new('ShaderNodeVectorMath')
            stain.operation='MULTIPLY'
            link(tint,stain.inputs[0])
            link(ramp.outputs[0],stain.inputs[1])
            tint=stain.outputs[0]
        # Vary weathering with the actual disconnected OBJ islands.
        if family in ('Tile','Wood','Clay') and not socket:
            rand=ns.new('ShaderNodeNewGeometry').outputs.get('Random Per Island')
            if rand is not None:
                dr=ns.new('ShaderNodeMapRange')
                delta=.24 if family=='Tile' else .127 if family=='Wood' else .058
                dr.inputs['To Min'].default_value=1.-delta
                dr.inputs['To Max'].default_value=1.+delta
                link(rand,dr.inputs[0])
                c=ns.new('ShaderNodeVectorMath')
                c.operation='SCALE'
                link(tint,c.inputs[0])
                link(dr.outputs[0],c.inputs['Scale'])
                tint=c.outputs[0]
    if family=='Wood' and cut:
        # Ring axis follows the study timber. Offset the pith from its centre.
        axis,origin=cut
        center=ns.new('ShaderNodeVectorMath')
        center.operation='SUBTRACT'
        link(ns.new('ShaderNodeNewGeometry').outputs['Position'],center.inputs[0])
        center.inputs[1].default_value=origin
        stretch=ns.new('ShaderNodeVectorMath')
        stretch.operation='MULTIPLY'
        stretch.inputs[1].default_value=(.087,1.,1.15) if axis=='X' else (.92,.087,1.08) if axis=='Y' else (.96,1.,.065)
        link(center.outputs[0],stretch.inputs[0])
        wave=ns.new('ShaderNodeTexWave')
        wave.wave_type='RINGS'
        wave.rings_direction=axis
        for title,value in [('Scale',42.),('Distortion',18.),('Detail',4.3),('Detail Scale',.86)]:
            wave.inputs[title].default_value=value
        link(stretch.outputs[0],wave.inputs['Vector'])
        rings=ns.new('ShaderNodeValToRGB')
        rings.color_ramp.elements[0].position=.57
        rings.color_ramp.elements[0].color=(1.025,1.012,.993,1.)
        rings.color_ramp.elements[1].position=1.
        rings.color_ramp.elements[1].color=(.874,.817,.777,1.)
        link(wave.outputs['Fac'],rings.inputs[0])
        wood=ns.new('ShaderNodeVectorMath')
        wood.operation='MULTIPLY'
        link(tint,wood.inputs[0])
        link(rings.outputs[0],wood.inputs[1])
        tint=wood.outputs[0]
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

def isolated(model):
    if frame_mode and model.endswith('frame'):return False
    return joints or model.endswith(('set','join','apart','ling','beam','block','mitre','ridge','field','corner','wing'))
def load(model):
    for o in list(sc.objects):
        if o.type!='MESH': continue
        mesh=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.meshes.remove(mesh)
    meshes=[]
    for key in (model,):
        obj=work.parent/(key[3:]+'.obj') if key.startswith('old') else work/(key+'.obj')
        if key.startswith('v11'):obj=work.parent/'refine'/(key[3:]+'.obj')
        bpy.ops.wm.obj_import(filepath=str(obj),forward_axis='NEGATIVE_Z',up_axis='Y',
                              use_split_objects=False,use_split_groups=True)
        meshes.extend(bpy.context.selected_objects)
    points=[]
    faces=0
    socket_origin=np.zeros(3)
    if model.endswith(('block','mitre','apart','join')):
        for obj in meshes:
            if obj.type=='MESH' and 'ludou' in obj.name:
                socket_origin=np.mean([np.array(obj.matrix_world@Vector(p)) for p in obj.bound_box],axis=0)
    for ob in meshes:
        if ob.type!='MESH': continue
        if 'tang_' not in ob.name:raise ValueError(ob.name)
        part,key=ob.name.split('tang_')[-1].split('.')[0].split('_',1)
        if not ob.data.uv_layers:raise ValueError(ob.name)
        ob.data.materials.clear()
        # Use the timber bounds to centre the grain.
        v=np.empty(len(ob.data.vertices)*3,dtype='f')
        ob.data.vertices.foreach_get('co',v)
        matrix=np.array(ob.matrix_world)
        world=v.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
        points.append(world)
        cut=None
        if isolated(model) and not model.endswith(('corner','wing','field')):
            along='Y' if key in ('huagong','shuatou','sichuan','mingfu','pingliang','ang','huatou') else 'X'
            mid=(world.min(axis=0)+world.max(axis=0))*.5
            if key in ('ludou','sandou','douear','jiaohu','qiang'):
                mid=socket_origin
            cut=along,tuple(mid+np.array([.028,-.047,-.062]))
            if joints:
                # Use the OBJ UVs for crossed, oblique or sloping members.
                if key in ('pillar','posttenon','doushuan','shortpost'):cut='Z',tuple(np.mean(world,axis=0)+np.array([.032,.041,0.]))
                elif key in ('ludou','ling','fang'):cut='X',tuple(np.mean(world,axis=0)+np.array([.028,-.047,-.062]))
                else:cut=None
        ob.data.materials.append(finish(part,key,cut))
        faces+=len(ob.data.polygons)
    pts=np.concatenate(points)
    span=max(7.2,np.ptp(pts[:,0]),np.ptp(pts[:,1])*.8,np.ptp(pts[:,2])*.89)
    anchor=(pts[:,2].min()+pts[:,2].max())*.5
    floor_z=pts[:,2].min()
    lighting(span)
    lamp(6,(-span*.35,-span*.98,anchor*.91),2.34*span*span,.63*span,(1.,.862,.748),(0.,0.,anchor))
    lamp(7,(span*.61,-span*1.08,.12*span),3.8*span*span,.68*span,(1.,.82,.65),(0.,-span*.27,anchor))
    if isolated(model):
        for obj in list(sc.objects):
            if obj.type=='LIGHT':bpy.data.objects.remove(obj,do_unlink=True)
        mid=(pts.min(axis=0)+pts.max(axis=0))*.5
        x,y,z=map(float,mid)
        for j,(position,power,size,tint) in enumerate([
              ((-4.5,-3.5,4.7),1042,2.68,(1.,.87,.693)),((3.7,-3.4,1.7),473,4.25,(.72,.88,1.)),
              ((.4,2.1,3.6),667,2.1,(.88,1.,.95)),((-.4,-4.5,-.7),230,3.,(1.,.936,.846))]):
            extra=max(1.,span/4.) if bearing_mode and model.endswith(('truss','long','hipend','hipapart','return','spread','skeleton','ceiling','fiveend')) else 1.
            lamp(j,(x+position[0]*extra,y+position[1]*extra,z+position[2]*extra),
                 power*extra*extra,size*extra,tint,mid)
    else:
        bpy.ops.mesh.primitive_plane_add(size=4200,location=(0,0,floor_z-.005))
        bpy.context.object.visible_camera=not model.endswith('frame')
        bpy.context.object.data.materials.append(make('Slate',(.093,.10,.109),.83)[0])
    print('MESH',model,faces,pts.min(axis=0),pts.max(axis=0),flush=True)
    return pts

views={
 'nan':('nan',-29.,10.,None,None,1.68),
 'nanentry':('nanentry',0.,2.,(0.,-4.94,2.45),8.,1.75),
 'nanwindow':('nanentry',0.,0.,(-4.05,-4.94,2.8),3.25,1.46),
 'fofrontage':('fo',0.,1.,(7.4,-8.8,4.1),15.8,1.92),
 'fohips':('fo',33.,29.,(16.8,-8.7,9.45),12.,1.78),
 'nanground':('nan',0.,1.,None,None,1.78),
 'nanfront':('nan',0,1.8,None,None,1.90),
 'nangable':('nan',67.,9.,None,None,1.815),
 'naneave':('nan',-30.,-21.,(2.49,-5.35,5.19),4.18,1.68),
 'focorner':('focorner',26.,12.,None,None,1.55),
 'foreturn':('focorner',115.,-13.,None,None,1.66),
 'fojoint':('focorner',25.,-12.,(17.73,-9.67,7.33),6.87,1.64),
 'fotop':('fowing',89.,-82.,None,None,1.35),
 'foangle':('fo',20.,-16.,(17.61,-9.38,7.87),9.85,1.75),
 'oldangle':('oldfo',20.,-16.,(17.61,-9.38,7.87),9.85,1.75),
 'fowing':('fowing',38.,-39.,None,None,1.82),
 'fofield':('fofield',-46.,14.,None,None,1.59),
 'fofive':('fofive',-32.,11.2,None,None,1.89),
 'foprofile':('foset',-90.,0.,None,None,1.61),
 'foaxis':('foset',-79.,6.,None,None,1.63),
 'fostruct':('forafters',34.,-17.,(17.72,-9.65,7.56),8.72,1.66),
 'fobelow':('fo',39.,-22.,(17.94,-9.87,7.51),7.68,1.69),
 'oldbelow':('oldfo',39.,-22.,(17.94,-9.87,7.51),7.68,1.69),
 'oldprofile':('oldfoset',-90.,0.,None,None,1.61),
 'fo':('fo',24.,10.,None,None,2.04),
 'foground':('fo',0.,1.,None,None,2.42),
 'fofront':('fo',0,1.8,None,None,2.58),
 'foeave':('fo',-30.,-21.,(2.32,-9.52,6.98),7.18,1.67),
 'nanframe':('nanframe',-33,22,None,None,1.74),
 'foframe':('foframe',29,19,None,None,2.02),
 'nanset':('nanset',-52,12,None,None,1.26),
 'foset':('foset',-54,12,None,None,1.38),
 'nansection':('nanframe',90,0,None,None,1.63),
 'fosection':('foframe',90,0,None,None,1.89)
}
detail_views={}
for tag in ('nan','fo'):
    for suffix,az,el,ratio in [
            ('block',29.,29.,1.36),('mitre',-25.,37.,1.36),
            ('join',31.,23.,1.52),('apart',33.,26.,1.04),('ling',-27.,24.,1.13),
            ('beam',-71.,14.,2.45),('ridge',-64.,15.,2.45)]:
        k=tag+suffix
        detail_views[k]=(k,az,el,None,None,ratio)
    detail_views[tag+'jointlow']=(tag+'join',-15.,-20.,None,None,1.65)
    # Same camera and reference lights for both actual OBJ exports.
    isfo=tag=='fo'
    u=.021 if isfo else .0165
    x,y,z=(120.,282.5,420.) if isfo else (150.,37.+3900./16.5,300.)
    for stage,src in (('old','v11'),('new','')):
        detail_views[tag+stage]=(src+tag+'set',31.,12.,(x*u,-(z+15)*u,(y+29)*u),u*104,1.67)
        detail_views[tag+stage+'arm']=(src+tag+'set',25.,-16.,((x+25)*u,-(z+4)*u,(y+18)*u),u*44,1.57)
    detail_views[tag+'end']=(tag+'beam',-42.,16.,(x*u,-(215. if isfo else 310.5)*u+u*(40 if isfo else 44),(y+(105 if isfo else 52))*u),u*121,1.78)
    detail_views[tag+'roll']=(tag+'apart',14.,-18.,((x+24)*u,-(z+2)*u,(y+(12 if isfo else 11)+27)*u),u*37,1.55)
joint_views={}
if joints:
    for tag in ('nan','fo'):
        for name,az,el,ratio in [('trip',-31.,20.,.94),('lock',-21.,36.,1.42),
                 ('two',114.,19.,1.26),('tier',-26.,19.,1.56),('high',-28.,18.,1.42),
                 ('highfit',-31.,31.,1.54),('round',32.,22.,.94)]:
            joint_views[tag+name]=(tag+name,az,el,None,None,ratio)
        joint_views[tag+'socket']=(tag+'round',-35.,-27.,None,None,1.03)
    joint_views.update({
        'fodesk':('focorner',-24.,17.,None,None,1.54),
        'foeast':('focorner',6.,-17.,None,None,1.68),
        'fotails':('fotails',-52.,16.,None,None,1.65),
        'foseat':('foseat',-39.,-19.,None,None,1.87),
        'foeyes':('fotails',-55.,-32.,None,None,1.73),
        'nandowel':('nandowel',25.,19.,None,None,1.61),
        'nankey':('nandowel',33.,23.,((150+28.3)*.0165,-347*.0165,(37+3900/16.5+74.5)*.0165),.63,1.05),
        'nanpocket':('nandowel',-36.,-24.,((150+28.3)*.0165,-347*.0165,(37+3900/16.5+74.)*.0165),.59,1.05),
        'folap':('fotrip',-34.,32.,(810*.021,-420*.021,(45+237.5+7+78)*.021),2.17,1.18),
        'fomouth':('fotails',-52.,-36.,((810.-57)*.021,-(420.-57)*.021,(45+237.5+7+185)*.021),3.88,2.31),
        'foblock':('fotrip',18.,23.,None,None,1.1),
        'nanblocknew':('nantrip',-49.,13.,None,None,1.08),
        'nanparts':('nantrip',114.,26.,None,None,1.08),
        'nanangle':('nantrip',-64.,19.,None,None,1.05),
        'nanslant':('nanlock',116.,25.,None,None,1.54),
        'nanouter':('nanhigh',12.,24.,None,None,1.22),
        'foupper':('fohigh',-18.,28.,((810+44)*.021,-(420+44)*.021,(45+237.5+7+91)*.021),2.31,1.25),
        'fogroove':('fohigh',-64.,-18.,((810+44)*.021,-(420+44)*.021,(45+237.5+7+91)*.021),2.11,1.36),
        'fomerged':('fohighfit',-18.,26.,((810+47)*.021,-(420+47)*.021,(45+237.5+7+64)*.021),2.05,1.7),
        'fojoinery':('focorner',12.,15.,((810+30)*.021,-(420+28)*.021,(45+237.5+7+63)*.021),6.3,1.68),
        'focrossing':('focorner',59.,-12.,((810+41)*.021,-(420+41)*.021,(45+237.5+7+62)*.021),5.5,1.55),
        'foback':('focorner',-107.,26.,((810+12)*.021,-(420+10)*.021,(45+237.5+7+61)*.021),6.1,1.6),
        'fohead':('fotails',-43.,18.,((810.-61)*.021,-(420.-61)*.021,(45+237.5+7+159)*.021),4.05,1.68)
    })
    detail_views.update(joint_views)
if frame_mode:
    joint_views.clear()
    for tag,f in [('nan',0),('fo',1)]:
        plan=tang.Layout(dict(tang.defaults(),model=f))
        u=plan.scale
        x=plan.x[plan.n//2+1]
        d=plan.D
        z=d/(4 if f else 2)
        hi=plan.top(z)-16.-plan.base
        top=plan.top(0)-20.-plan.base
        def camera(name,source,az,el,ratio=1.56,focus=None,span=0.):
            target=None
            if focus:
                a,b,c=focus
                target=(a*u,-b*u,(plan.base+c)*u)
            joint_views[tag+name]=(tag+source,az,el,target,span*u,ratio)
        if ends:
            camera('skeleton','skeleton',29.,26.,1.97 if f else 1.7)
            camera('axial','skeleton',70.,19.,1.6)
            if f:
                camera('inside','inside',127.,14.,1.36)
                camera('stack','stack',128.,16.,1.22)
                camera('side','side',-53.,13.,1.21)
                camera('mitred','mitred',-112.,18.,1.28)
                camera('spokes','spokes',-103.,28.,1.18)
                camera('between','between',130.,16.,1.13)
                camera('hipend','hipend',54.,24.,1.75)
                camera('hipback','hipend',-39.,36.,1.62)
                camera('hipapart','hipapart',58.,18.,1.68)
                camera('hipnotch','hipapart',-46.,25.,1.48,(plan.x[-3]+18.,0.,212.),110.)
                camera('ceiling','ceiling',33.,-31.,1.95)
                camera('aisle','ceiling',90.,2.,1.74)
                camera('viewer','ceiling',90.,2.,1.74)
                camera('innerhall','ceiling',90.,2.,1.85)
                camera('bare','frame',90.,2.,1.74)
                camera('fiveend','fiveend',-39.,19.,1.99)
            else:
                camera('loft','frame',90.,2.,1.8)
                camera('gablebay','frame',90.,2.,1.7)
                camera('return','return',50.,19.,1.83)
                camera('spread','spread',57.,19.,1.7)
                camera('housed','spread',-44.,32.,1.6,(plan.A-57.,plan.z[-2],65.),118.)
                camera('head','return',-38.,14.,1.64,(plan.x[-2]+71.,0.,171.),155.)
            continue
        if bearing_mode:
            camera('truss','truss',77.,11.,2.37 if not f else 2.52)
            camera('sideview','truss',90.,.5,2.78)
            if not f:
                camera('through','through',44.,21.,1.64)
                camera('tiered','tiered',47.,23.,1.64)
                camera('sockethead','tiered',52.,29.,1.49,(x,d+1.,53.),82.)
                camera('underlap','tiered',48.,-25.,1.6,(x,d+4.,51.),81.)
                camera('joined','through',57.,14.,1.63,(x,d+9.,42.),125.)
                camera('long','long',75.,13.,3.26)
                camera('roundfit','roundfit',-36.,29.,1.88)
                camera('keyed','keyed',-44.,42.,1.42)
                camera('scarph','keyed',-46.,51.,1.38,(x,d+47.,114.),64.)
                camera('bird','keyed',-35.,37.,1.35,(x,d+47.,115.),60.)
                camera('seam','roundfit',-34.,41.,1.6,(x,d+47.,88.),43.)
            else:
                camera('stand','stand',59.,16.,1.21)
                camera('open','open',60.,16.,1.05)
                camera('heel','open',63.,24.,1.38,(x,d*.5,174.),74.)
                camera('cap','open',53.,-27.,1.41,(x,d*.5,218.),64.)
                camera('tenon','open',112.,32.,1.23,(x,d*.5,178.),61.)
            continue
        camera('brace','brace',74.,10.,2.03)
        camera('bracelift','bracelift',69.,15.,1.94)
        camera('root','bracelift',62.,23.,1.35,(x,z-23.,9.+hi),73.)
        camera('foot','brace',61.,22.,1.57,(x,z-23.,hi-2.),58.)
        camera('crown','bracelift',108.,-12.,1.47,(x,0.,top+22.),79.)
        camera('lock','brace',112.,17.,1.52,(x,0.,top-6.),68.)
        camera('tie','tie',-32.,14.,1.56)
        camera('tieapart','tieapart',-33.,21.,1.67)
        camera('post','post',-46.,23.,1.43)
        camera('postopen','postopen',-47.,24.,1.56)
        if f:continue
        camera('slide','slide',61.,27.,1.59,(x,d+52.,50.),55.)
        camera('socket','slide',119.,-28.,1.42,(x,d+51.,47.),43.)
        camera('silver','silver',54.,21.,1.61,(x,d+45.,48.),45.)
        camera('splice','splice',-18.,52.,1.69,(-x+18.,d,66.),60.)
        camera('split','split',-22.,49.,1.41,(-x+18.,d,72.),63.)
        camera('notch','split',26.,-39.,1.55,(-x+18.,d,69.),53.)
        camera('back','back',77.,17.,2.85)
        camera('deck','deck',78.,20.,2.81)
        camera('key','deck',66.,21.,1.40,(x,d*.235,84.),95.)
        camera('hump','hump',65.,19.,1.61,(x,z,87.),124.)
        camera('wedges','wedges',71.,20.,1.19,(x,z,116.),153.)
        camera('pins','wedges',53.,19.,1.33,(x,z,84.),69.)
        camera('mantis','mantis',-35.,58.,1.31,(-x+18.,d,78.),67.)
        camera('male','mantis',-49.,35.,1.27,(-x+18.,d,72.),75.)
        camera('female','mantis',43.,-36.,1.42,(-x+18.,d,77.),77.)
        camera('corner','corner',-136.,22.,1.69)
        camera('mouths','corner',-138.,19.,1.63,(plan.A,d,-8.),65.)
        camera('peak','feet',44.,35.,1.39,(x,0.,top+38.),96.)
        camera('front','feet',65.,28.,1.62,(x,0.,top+37.),104.)
        camera('heel','wedges',109.,-24.,1.52,(x,z,106.),80.)
    detail_views.update(joint_views)
views.update(detail_views)
# Start with current production views. The original eave atlas is an archived comparison.
if not shots:
    if final:shots=('nan nanfront nanground naneave nangable nanentry nanwindow nanframe nansection nanset '
                    'fo fofront foground foeave fofrontage fobelow fohips foframe fosection foset').split()
    elif bearing_mode:
        shots=list(joint_views)+['nanframe','foframe']
    elif frame_mode:
        # Only the published cameras and their corresponding study sources.
        shots=('nanroot nanfoot nanbrace nanbracelift nanpeak nanlock '
               'nancrown fobrace foroot nansilver nanslide nansocket '
               'nanmantis nanmale nansplice nantie nantieapart nanpost '
               'nancorner nanmouths nandeck nankey nanhump nanwedges '
               'nanpins nanheel nanframe foframe ').split()
    else:
        shots=list(joint_views) if joints else [k for k in views if not k.startswith('old') and k not in ('nanentry','nanwindow','fofrontage','fohips')]
    argv.append('--wood')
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
    cam.data.shift_x=cam.data.shift_y=0.
    cam.location=Vector(target)+40*v
    cam.data.ortho_scale=scale
    for ob in sc.objects:
        if ob.type=='MESH' and ob.name.startswith('Plane'):
            ob.visible_camera=el>0
    if name in ('nan','fo','nangable','fofive'):
        cam.data.type='PERSP'
        cam.data.lens=68.
        # Refit after perspective projection so the near plinth and all eave
        # tips have the same safe margin as the far roof silhouette.
        distance=scale*cam.data.lens/36.
        coords=arr-(lo+hi)*.5
        for _ in range(4):
            uv=coords[:,:2]*(cam.data.lens/36.)/(distance-coords[:,2:3])
            bmin,bmax=uv.min(0),uv.max(0)
            dx,dy=bmax-bmin
            if max(dx,dy*ratio)<.916:break
            distance*=max(dx,dy*ratio)/.906
        cam.data.shift_x,cam.data.shift_y=(bmax+bmin)*.5
        cam.location=Vector(target)+v*distance
    if name in ('fowing','fotop','fojoint'):
        lamp(29,(target[0]+1.5,target[1]-.9,target[2]-4.5),760.,5.6,(1.,.885,.74),target)
    if name in ('fobelow','oldbelow','fostruct','foangle','oldangle'):
        lamp(27,(21.,-16.,4.),1060.,6.8,(1.,.90,.77),target)
        lamp(28,(27.,-10.,7.5),492.,4.6,(.86,.91,1.),target)
    if name in ('naneave','foeave'):
        k=1. if name=='naneave' else 1.71
        lamp(29,(2.,-8.8*k,3.18),186.*k*k,3.4*k,(1.,.94,.82),target)
    if name in ('nanground','foground'):
        cam.data.type='PERSP'
        cam.data.lens=34. if name=='nanground' else 38.
        if name=='nanground':
            cam.location=(-7.7,-24.9,1.68)
            aim(cam,(0.,0.,4.28))
        else:
            cam.location=(13.0,-58.6,1.8)
            aim(cam,(0.,0.,6.1))
    inside_view={
        'nanentry':((-2.95,-12.96,1.78),(.08,-4.45,2.69),35.),
        'fofrontage':((12.4,-23.1,2.),(7.1,-8.23,4.5),35.),
        'foaisle':((7.25,1.05,4.6),(12.6,-3.2,7.05),31.),
        'foviewer':((4.5,-.55,4.7),(7.3,-4.36,6.98),36.),
        'foinnerhall':((-.1,0.,3.48),(9.67,-2.,6.71),28.),
        'fobare':((6.,.2,4.23),(12.64,-3.8,7.17),31.),
        'nanloft':((7.69,-1.73,9.12),(3.37,.0,6.54),33.),
        'nangablebay':((5.21,1.6,3.3),(2.71,.06,6.41),28.)}
    if name in inside_view:
        eye,point,lens=inside_view[name]
        cam.data.type='PERSP'
        cam.data.lens=lens
        cam.location=eye
        aim(cam,point)
        lamp(26,Vector(eye)+Vector((.75,-.5,.63)),128. if name.startswith('fo') else 54.,3.5,(1.,.87,.67),point)
        lamp(27,Vector(point)+Vector((-.8,2.2,-1.9)),65.,2.75,(.83,.92,1.),point)
    if joints and el<0:
        lamp(26,Vector(target)+Vector((-.51,-.37,-2.1)),115.,1.98,(.98,.916,.835),target)
    wide_timber=bearing_mode and model.endswith(('truss','long','hipend','hipapart','return','spread','skeleton','ceiling','fiveend'))
    if name in detail_views and not wide_timber:
        a=Vector(target)
        for i,(p,w,d,tint) in enumerate([((-.8,-.6,-.34),8.3,.45,(1.,.83,.67)),((.45,.9,.48),12.,.52,(.88,.94,1.))]):
            lamp(27+i,a+Vector(p)*1.32,w*1.32**2,d*1.32,tint,a)
    if name in detail_views and name.endswith(('end','beam','ridge')):
        lamp(26,Vector(target)+Vector((.56,-2.3,1.)),48.,1.25,(.91,.94,1.),target)
    sc.view_settings.exposure=.12 if wide_timber else -1.04 if name in detail_views else -.56 if isolated(model) else .08
    if name in inside_view:sc.view_settings.exposure=.05
    sc.render.resolution_x=1080 if draft else 2560
    sc.render.resolution_y=round(sc.render.resolution_x/ratio)
    dest=work if draft else root/'previews'/series/('final' if final else 'ends' if ends else 'bearings' if bearing_mode else 'frame' if frame_mode else 'joints' if joints else 'wood' if name in detail_views or '--wood' in argv else '')
    dest.mkdir(parents=True,exist_ok=True)
    sc.render.filepath=str(dest/(('test_' if draft else '')+name+'.png'))
    print('SHOT',name,sc.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
    for ob in list(sc.objects):
        if ob.type=='LIGHT' and ob.name in ('Softbox26','Softbox27','Softbox28','Softbox29'):bpy.data.objects.remove(ob,do_unlink=True)
print('RENDER COMPLETE',flush=True)
