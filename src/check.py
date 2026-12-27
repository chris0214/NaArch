"""Load the saved scene in a new process, change parameters, check outputs, export SOP geometry."""
import hou,sys,time,json,math
from pathlib import Path
from array import array
root=Path(__file__).resolve().parent.parent
work=root/'work'
work.mkdir(parents=True,exist_ok=True)
scene=work/'NaRoof_03.hip' if '--stage' in sys.argv else root/'examples'/'NaRoof.hip'
hou.hipFile.load(scene.as_posix(),suppress_save_prompt=True,ignore_load_warnings=False)
obj=hou.node('/obj/NaRoof')
node=obj.displayNode()
print('Source:',node.type().definition().libraryFilePath(),'| Controls:',obj.parm('roof').menuLabels(),flush=True)
assert node.type().definition().libraryFilePath()=='Embedded'
assert obj.parm('roof').menuLabels()==('庑殿顶','歇山顶','攒尖顶')
results=[]
assert node.type().name()=='naroof::roof::3.0'
assert obj.parm('beasts') is None and node.parm('beasts') is None
obj.setParms(node.hdaModule().defaults())
def check(name,values,export=False):
    start=time.perf_counter()
    obj.setParms(values)
    geo=node.geometry()
    if not geo or node.errors():
        raise RuntimeError([(n.path(),n.errors()) for n in (node,)+node.allSubChildren() if n.errors()])
    attrs={a.name():geo.attribValue(a.name()) for a in geo.globalAttribs()}
    groups=[g.name() for g in geo.primGroups()]
    bbox=geo.boundingBox()
    row={'name':name,'faces':geo.intrinsicValue('primitivecount'),'points':geo.intrinsicValue('pointcount'),
         'bbox':[list(bbox.minvec()),list(bbox.maxvec())],'parameters':values,'groups':groups,**attrs}
    assert row['roof_type']==('wudian','xieshan','zanjian')[obj.parm('roof').eval()]
    assert all(math.isfinite(f) for f in array('f',geo.pointFloatAttribValuesAsString('P')))
    assert row['faces']>0 and geo.findVertexAttrib('N') is not None
    scope=obj.evalParm('assembly')
    assert ('gable' in groups)==(row['roof_type']=='xieshan' and bool(obj.parm('mountain').eval()) and scope in (0,1,3))
    assert not set(groups).intersection(('chiwen','animal'))
    bays=attrs['hip_count'] if obj.evalParm('roof')==2 else 2*(2*obj.evalParm('bays')+1+obj.evalParm('deepbays'))
    if scope in (1,2,3) and obj.evalParm('showdg'):
        assert attrs['corner_sets']==attrs['hip_count']
        assert {'gong','large_dou','diagonal_arm'}.issubset(groups)
        assert ('arm' in groups)==(attrs['bracket_count']>attrs['corner_sets'])
        assert attrs['bracket_count']==bays*(1+obj.evalParm('fillsets'))
    if obj.evalParm('assembly')==0: assert 'gong' not in groups and 'tie_beam' not in groups
    if obj.evalParm('assembly')==2: assert not set(groups).intersection(('deck','pan','ridge_base'))
    if scope in (1,2,3) and obj.evalParm('showframe'):
        assert 'purlin' in groups and 'tie_beam' in groups and attrs['frame_count']>0
    if scope>=3:
        gates=(0,1,2,attrs['hip_count'])[obj.evalParm('access')]
        if obj.evalParm('showbase'):
            assert abs(bbox.minvec()[1])<.0001 and 'coping' in groups
            assert attrs['entry_count']==gates and attrs['riser_count']==gates*obj.evalParm('staircount')
        else: assert not attrs['entry_count'] and 'coping' not in groups and 'stair' not in groups
        assert attrs['column_count']==(bays if scope!=5 and obj.evalParm('showposts') else 0)
        assert attrs['base_count']==(bays if scope!=5 and obj.evalParm('showfeet') else 0)
        assert attrs['bench_count']==(bays-max(1,gates) if scope!=5 and obj.evalParm('seatstyle') else 0)
        if scope in (4,5): assert not set(groups).intersection(('deck','arm','purlin','cover','ridge_cap'))
        if scope==5: assert not set(groups).intersection(('column','drum','spandrel','bench'))
    else: assert not set(groups).intersection(('column','drum','paver','coping'))
    if obj.parm('quality').eval()==0: assert attrs['tile_count']==0
    if 'tile_count' in row and row['tile_count']:
        assert 'pan' in groups and 'cover' in groups
    print(name,row['faces'],attrs['tile_count'],str(bbox),round(time.perf_counter()-start,2),'s',flush=True)
    if export: geo.saveToFile((work/(name+'.obj')).as_posix())
    results.append(row)
    return row

a=check('wudian',{'roof':0},True)
b=check('xieshan',{'roof':1},True)
c=check('zanjian',{'roof':2},True)
upper=check('upper',{'assembly':1,'roof':1},True)
assert upper['tile_count']==b['tile_count'] and upper['eave_y']==0
check('frame',{'assembly':2,'roof':1},True)
check('pure',{'assembly':0,'roof':0},True)
check('lower',{'assembly':4,'roof':2,'sides':1},True)
check('terrace',{'assembly':5,'roof':2,'sides':2,'access':3},True)
check('square',{'assembly':3,'roof':2,'sides':0,'radius':2.27,'access':1,'footstyle':1,'seatstyle':1,'postheight':2.88},True)
check('octagon',{'assembly':3,'roof':2,'sides':2,'radius':3.33,'access':2,'footstyle':2,'seatstyle':2,'postheight':3.12},True)
if (work/'trial.json').exists():
    trial=check('trial',{**node.hdaModule().defaults(),**json.loads((work/'trial.json').read_text(encoding='utf-8-sig'))},True)
    drum=check('drum',{'footstyle':0},True)
    bowl=check('bowl',{'footstyle':1},True)
    assert drum['eave_y'] < bowl['eave_y'] < trial['eave_y']
    assert 'petal' in trial['groups'] and all('petal' not in row['groups'] for row in (drum,bowl))
    assert all(row['column_count']==trial['column_count'] and row['floor_y']==trial['floor_y'] for row in (drum,bowl))
    wide=check('wide_octagon',{'roof':2,'footstyle':2,'sides':2,'radius':7.62},True)
    assert wide['column_count']==8 and wide['entry_count']==2 and wide['bench_count']==6
obj.setParms(node.hdaModule().defaults())
if '--quick' not in sys.argv:
    for i,n in enumerate([4,6,8]):
        row=check('corners'+str(n),{'roof':2,'sides':i,'radius':2.8+i*.14,'quality':1})
        assert row['hip_count']==n and 'finial' in row['groups']
    check('shell',{'quality':0,'roof':0,'width':7.5,'depth':9.,'profile':1})
    b1=check('no_push',{'width':12.,'depth':8.,'push':0.0,'profile':0})
    assert abs(b1['ridge_length']-4.)<.0001
    assert abs(a['ridge_length']-5.122)<.001
    check('gable_min',{'roof':1,'depth':3.,'inset':2.,'profile':2,'grade1':.385,'palette':1,'quality':1})
    d=check('wood',{'tiles':False,'ridges':False,'ornaments':False,'mountain':False})
    assert 'pan' not in d['groups'] and 'ridge_cap' not in d['groups']
    obj.setParms(node.hdaModule().defaults())
    check('dense',{'roof':1,'bays':3,'deepbays':5,'fillsets':3,'width':7.2,'depth':5.5,'quality':1,'tiers':0})
    check('frame_only',{'assembly':2,'showdg':False,'showframe':True})
    check('brackets_only',{'assembly':2,'showdg':True,'showframe':False,'roof':2,'sides':2,'fillsets':0})
    check('ridge_plain',{'assembly':0,'roof':0,'ornaments':False,'quality':0})
    obj.setParms(node.hdaModule().defaults())
    check('post_spacing',{'assembly':4,'roof':1,'fillsets':0,'access':0,'footstyle':0})
    check('more_brackets',{'fillsets':3,'access':3,'footstyle':1})
    check('no_podium',{'showbase':False,'access':2,'showfeet':False})
    obj.setParms({'showbase':True,'showfeet':True})
    check('open_bays',{'bays':0,'deepbays':1,'seatstyle':0,'showposts':False})
    check('narrow',{'assembly':5,'depth':3.,'width':6.,'deepbays':6,'bays':3,'apron':.46,'podiumheight':.28,'staircount':10})
    check('upper_legacy',{'assembly':1,'roof':2,'quality':0,'radius':2.5})
    geo=hou.node('/obj').createNode('geo','Asset_Test',run_init_scripts=False)
    asset=geo.createNode(node.type().name())
    asset.setParms({'roof':2,'sides':2,'quality':1})
    assert asset.geometry().attribValue('hip_count')==8 and not asset.errors()
    print('New SOP instance OK',flush=True)
(work/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
print('PASS',len(results),'cases',flush=True)
