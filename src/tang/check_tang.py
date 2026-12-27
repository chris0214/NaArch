"""Reopen both distributed scenes and clean-install the standalone HDA in hython.
No modifications to the saved scenes. Run with --stage for the construction copies.
"""
import sys,hou,json,math
import numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
work=root/'work'/'tang'/'final'
work.mkdir(parents=True,exist_ok=True)
stage='--stage' in sys.argv
path=work if stage else root/'examples'
asset=(work if stage else root/'assets/otls')/'NaTang.hda'
kind='naroof::tang_hall::1.7'
report=dict(houdini=hou.applicationVersionString(),source=asset.name,cases=[])
def geom(n):
    try:
        g=n.geometry()
        assert g is not None
        assert not n.errors()
        return g
    except Exception:
        print([(a.path(),a.errors(),a.warnings()) for a in [n,*n.allSubChildren()] if a.errors() or a.warnings()])
        raise
def points(g):
    return np.frombuffer(g.pointFloatAttribValuesAsString('P'),dtype=np.float32).reshape((-1,3))
def inspect(node,case,model,count=None,uv=True):
    g=geom(node)
    assert not node.warnings(),node.warnings()
    assert g.findVertexAttrib('N') and g.findPrimAttrib('Cd')
    assert bool(g.findVertexAttrib('uv'))==uv
    assert bool(g.findPrimAttrib('shop_materialpath'))==(node.type().definition().libraryFilePath()=='Embedded')
    p=points(g)
    assert np.isfinite(p).all()
    names=[v.name() for v in g.primGroups()]
    info={t.name():g.attribValue(t.name()) for t in g.globalAttribs() if t.name().startswith('tang_')}
    assert info['tang_model'].startswith(('Nanchan','Foguang')[model])
    if count:assert (info['tang_outer'],info['tang_inner'],info['tang_field'])==count
    if 'posts' in info['tang_sections']:
        # Each shaft retains its bottom polygon. Count components from
        # face connectivity because the mortises split a variable number of rings.
        faces=g.findPrimGroup('tang_posts_pillar').prims()
        parents={}
        def root_of(a):
            while parents.setdefault(a,a)!=a:
                parents[a]=parents[parents[a]]
                a=parents[a]
            return a
        for face in faces:
            ids=[v.number() for v in face.points()]
            r=root_of(ids[0])
            for a in ids[1:]:parents[root_of(a)]=r
        pillars=1 if node.evalParm('pick') in (32,33) else info['tang_outer']+info['tang_inner']
        assert len({root_of(a) for a in parents})==pillars
        assert ('tang_posts_posttenon' in names)==bool(node.evalParm('spigot'))
    if node.evalParm('pick')>=16:
        assert 'tang_socket_straight' in info
    elif 'sets' in info['tang_sections']:
        assert ('tang_sets_ang' in names)==(bool(model) and node.evalParm('pick')!=14)
        if model and node.evalParm('pick') not in (3,12,14):
            assert info['tang_actual_ang']==2*(info['tang_outer']+4)
            assert info['tang_youang']==info['tang_junctions']==4
            assert info['tang_built_field']==info['tang_field']
            assert 'tang_sets_yuanyang' in names and 'tang_sets_baoping' in names
    if model and 'rafters' in info['tang_sections']:
        assert info['tang_sons']==(1 if node.evalParm('pick')==13 else 4)
        assert info['tang_wing_rafters']>0 and 'tang_rafters_wingstick' in names
        assert info['tang_min_spacing_fen']>7.45
    if model and 'tiles' in info['tang_sections'] and node.evalParm('quality')>0:
        assert ('tang_tiles_doublelip' in names)==bool(node.evalParm('rim'))
    if 'frame' in info['tang_sections'] and node.evalParm('pick')<16:
        assert ('tang_frame_rufu' in names)==bool(model)
        assert 'tang_frame_chashou' in names
    nf=g.intrinsicValue('primitivecount')
    report['cases'].append(dict(case=case,points=len(p),primitives=nf,groups=names,**info))
    print('PASS',case,nf,flush=True)
    return p

hou.hda.installFile(asset.as_posix())
net=hou.node('/obj').createNode('geo',run_init_scripts=False)
node=net.createNode(kind,'test_tang')
definition=node.type().definition()
assert Path(definition.libraryFilePath())==asset
payload=definition.sections()['PythonModule'].contents().replace('\r\n','\n')
assert (root/'src'/'tang'/'tang.py').read_text(encoding='utf8').strip() in payload
assert (root/'src'/'tang'/'tang_wood.py').read_text(encoding='utf8').strip() in payload
assert (root/'src'/'tang'/'tang_joinery.py').read_text(encoding='utf8').strip() in payload
assert (root/'src'/'tang'/'tang_frame.py').read_text(encoding='utf8').strip() in payload
assert (root/'src'/'tang'/'tang_bearings.py').read_text(encoding='utf8').strip() in payload
assert (root/'src'/'tang'/'tang_ends.py').read_text(encoding='utf8').strip() in payload
assert len(node.parm('pick').menuLabels())==45
assert len(node.parm('model').menuLabels())==2
assert '南禅寺' in node.parm('model').menuLabels()[0]
assert (root/'src'/'tang'/'tang_eaves.py').read_text(encoding='utf8').strip() in payload
inspect(node,'standalone',0,(12,0,0))
node.setParms(dict(quality=0,deep=1.15,nbays=2,fenmm=16.))
p1=inspect(node,'five',0,(16,0,0))
node.parm('fenmm').set(24.)
p2=inspect(node,'rescale',0,(16,0,0))
err=float(np.max(abs(p2-1.5*p1)))
assert err<.00001,err
report['max_scale_error_m']=err
node.setParms(dict(model=1,nbays=1,field=0,pick=1,unwrap=False))
inspect(node,'three bays without field sets',1,(14,6,0),False)
node.setParms(dict(nbays=4,field=1,unwrap=True,pick=0,showwalls=0,showbase=0,showrafters=0,showtiles=0,showridges=0))
inspect(node,'nine bays dry frame',1,(26,18,26))
assert geom(node).attribValue('tang_sections')=='posts,sets,frame'
for k,key in enumerate(node.hdaModule().LAYERS):
    node.setParms(dict(nbays=0,pick=4+k))
    g=geom(node)
    assert g.attribValue('tang_sections')==key and g.intrinsicValue('primitivecount')>0
    assert all(gr.name().startswith('tang_'+key+'_') for gr in g.primGroups())
report['all_eight_layers']=True
for k,label in enumerate(('corner set','hip and rafters','two field arms','open framework'),12):
    node.setParms(dict(pick=k,quality=1,nbays=0,deep=1.,fenmm=0.))
    inspect(node,label,1)
    g=geom(node)
    if k==12:
        assert g.attribValue('tang_actual_ang')==4 and g.attribValue('tang_corner_ang')==2
        assert g.attribValue('tang_youang')==1
    if k==14:
        assert not g.attribValue('tang_actual_ang') and not g.findPrimGroup('tang_sets_ludou')
node.setParms(dict(pick=13,fan=.33,spacing=13.,fenmm=14.))
a=points(geom(node))
node.parm('fenmm').set(21.)
err=float(np.max(abs(points(geom(node))-1.5*a)))
assert err<1.e-5,err
report['wing_max_scale_error_m']=err
node.setParms(dict(pick=10,rim=0,tile=18.,nbays=1))
inspect(node,'narrow tiles, single lip',1)
node.setParms(dict(pick=1,nbays=2,anggrade=.94,over=1.14,edge=.87,wide=1.04))
inspect(node,'five bay hip',1,(18,10,18))
hou.hipFile.clear(suppress_save_prompt=True)
if asset.as_posix() in hou.hda.loadedFiles():hou.hda.uninstallFile(asset.as_posix())
for f,name in enumerate(('Nanchan','Foguang')):
    hou.hipFile.load((path/('NaTang_'+name+'.hip')).as_posix(),suppress_save_prompt=True)
    obj=hou.node('/obj/NaTang')
    node=obj.displayNode()
    assert node.name()=='Hall' and node.type().name()==kind
    assert node.type().definition().libraryFilePath()=='Embedded'
    assert node.type().definition().sections()['PythonModule'].contents().replace('\r\n','\n')==payload
    assert all(node.evalParm(k)==obj.evalParm(k) for k in node.hdaModule().defaults())
    p=inspect(node,'reopen '+name,f,(22,14,22) if f else (12,0,0))
    assert abs(p[:,1].min())<1e-5
    g=geom(node)
    assert g.attribValue('tang_beam_heads')==(0 if f else 4)
    assert g.attribValue('tang_purlin_splices')==(0 if f else 8)
    assert g.attribValue('tang_grass_stands')==(32 if f else 0)
    assert g.attribValue('tang_tiles')>8000
    assert abs(g.attribValue('tang_front_m')-(34.02 if f else 11.55))<1.e-5
    obj.setParms(dict(pick=6,open=False,doorangle=38.))
    closed=inspect(node,'closed doors '+name,f)
    assert geom(node).attribValue('tang_door_angle_deg')==0.
    assert geom(node).findPrimGroup('tang_walls_pivot') and geom(node).findPrimGroup('tang_walls_iron')
    obj.parm('open').set(True)
    partly=inspect(node,'open 38 degrees '+name,f)
    assert geom(node).attribValue('tang_door_angle_deg')==38.
    obj.parm('doorangle').set(90.)
    full=inspect(node,'full opening '+name,f)
    assert full.shape==partly.shape==closed.shape
    assert np.max(abs(full-partly))>.4 and np.max(abs(partly-closed))>.4
    obj.parm('doorangle').set(0.)
    assert np.array_equal(points(geom(node)),closed)
    obj.setParms(dict(pick=11,doorangle=90.,quality=2))
    inspect(node,'bedded ridge '+name,f)
    assert geom(node).findPrimGroup('tang_ridges_hipbed')
    obj.setParms(dict(pick=3,quality=2))
    inspect(node,'isolated set '+name,f)
    for i in range(16,22):
        obj.setParms(dict(pick=i,spread=0.))
        v=inspect(node,'wood '+name+' '+str(i),f)
        if i in (17,18):
            obj.parm('spread').set(16.)
            u=points(geom(node))
            assert np.max(abs(u[:,[0,2]]-v[:,[0,2]]))==0
            assert abs(np.max(u[:,1]-v[:,1])-(.021 if f else .0165)*16*(2 if i==17 else 4))<.00001
    for i in range(22,29):
        obj.setParms(dict(pick=i,jointlift=0.))
        v=inspect(node,'joint '+name+' '+str(i),f)
        obj.parm('jointlift').set(20.)
        u=points(geom(node))
        assert np.array_equal(v[:,[0,2]],u[:,[0,2]]) and (u[:,1]>=v[:,1]).all()
        assert np.max(u[:,1]-v[:,1])>.32
        if i==25:assert geom(node).findPrimGroup('tang_sets_posttenon')
    assert p.shape[0]>0
    for i in range(29,45):
        obj.setParms(dict(pick=i,framegap=0.,jointlift=0.))
        ref=0 if i in (29,30,34,35,36,37,44) else 1 if i>=38 else f
        v=inspect(node,'frame '+name+' '+str(i),ref)
        obj.parm('framegap').set(14.)
        u=points(geom(node))
        assert v.shape==u.shape and np.max(np.abs(v-u))>.19
        if i in (32,33):assert np.allclose(u[:,1],v[:,1])
        obj.parm('framegap').set(0.)
        assert np.array_equal(v,points(geom(node)))
    for i,key,value in ((36,'beamseat',8.9),(37,'purlink',9.6),(38,'stubdepth',3.9)):
        obj.setParms(dict(pick=i,quality=2,framegap=0.))
        old=points(geom(node))
        obj.parm(key).set(value)
        new=inspect(node,'bearing edit '+name+' '+str(i),int(i==38))
        assert old.shape!=new.shape or np.max(np.abs(old-new))>.005
        obj.parm(key).set(node.hdaModule().defaults()[key])
    for i,key,value in ((40,'injump',69.),(43,'hiplap',8.5),(44,'headpos',.39)):
        obj.setParms(dict(pick=i,quality=1,framegap=0.))
        p0=points(geom(node))
        obj.parm(key).set(value)
        p1=inspect(node,'end edit '+name+' '+key,int(i!=44))
        assert p0.shape!=p1.shape or np.max(np.abs(p1-p0))>.005
        obj.parm(key).set(node.hdaModule().defaults()[key])
    if f:
        obj.setParms(dict(pick=1,innerfield=False,ceiling=True))
        inspect(node,'inner fields off',1)
        assert not geom(node).findPrimGroup('tang_sets_infill')
        assert geom(node).findPrimGroup('tang_frame_coffers')
        obj.setParms(dict(innerfield=True,ceiling=False))
        inspect(node,'open ceiling',1)
        assert geom(node).findPrimGroup('tang_sets_infill')
        assert not geom(node).findPrimGroup('tang_frame_coffers')
    obj.setParms(dict(pick=31,footin=8.,slope=.82,quality=0,fit=0.,ease=0.,deep=1.2))
    inspect(node,'deep seats '+name,f)
    obj.setParms(dict(pick=33,lanin=6.4,batter=4.,rise=1.5,spigot=1.35))
    inspect(node,'corner sockets '+name,f)
    obj.setParms(dict(pick=25,spigot=0.,jointlift=0.,quality=2,fit=.1,ease=.24,deep=1.,slope=1.))
    inspect(node,'flat seat '+name,f)
    assert not geom(node).findPrimGroup('tang_sets_posttenon')
    if f:
        obj.setParms(dict(pick=27,tailkey=0.,anggrade=1.06))
        inspect(node,'plain tails',f)
    obj.setParms(dict(pick=17,armroll=1,scallop=1.5,ease=0.,fit=.22))
    inspect(node,'custom cut '+name,f)
    obj.setParms(dict(pick=1,model=1-f,ceiling=False))
    inspect(node,'switch in '+name,1-f)
    hou.hipFile.clear(suppress_save_prompt=True)
(work/('host_stage.json' if stage else 'host.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('PASS ALL',hou.applicationVersionString(),flush=True)
