"""Read-only reopen and geometry check for the example set accompanying the independent bridge and paifang assets.
Run in a fresh hython process. No scene is saved or modified on disk.
"""
import hou,json,math,sys,time
from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=root/'work'/'timber'/'suite.json'
out.parent.mkdir(parents=True,exist_ok=True)
presets={
 'NaRoof':[''],
 'NaRail':['','_Court'],
 'NaStone':['','_Steps','_Court','_Bridge','_Double'],
 'NaBridge':['','_Flat','_Multi'],
 'NaScreen':['','_Door','_Window','_Wall','_Hall'],
 'NaTower':['','_Three','_Loft','_Oct','_Hex','_Study'],
 'NaCorridor':['','_Arc','_Hill','_Straight','_Path'],
 'NaWall':['','_Begonia','_Oct','_Window','_Path','_Court'],
 'NaPave':['','_Stone','_Brick','_Pebble','_Path','_Court'],
 'NaWoodBridge':['','_Flat'],
 'NaCoveredBridge':['','_Creek'],
 'NaPaifang':['','_Single','_Five']}
records=[]
for group,variants in presets.items():
    for suffix in variants:
        file=group+suffix+'.hip'
        record={'file':file,'objects':[],'issues':[]}
        print('OPEN',file,flush=True)
        t0=time.monotonic()
        try:
            try: hou.hipFile.load((root/'examples'/file).as_posix(),suppress_save_prompt=True)
            except hou.LoadWarning as exc: record['issues'].append(str(exc))
            for obj in hou.node('/obj').children():
                if obj.type().name()!='geo' or not obj.isDisplayFlagSet(): continue
                n=obj.displayNode()
                if n is None: raise RuntimeError('Missing display node at '+obj.path())
                geo=n.geometry()
                for child in (n,)+n.allSubChildren():
                    if child.errors(): record['issues'].append(child.path()+' '+str(child.errors()))
                count=geo.intrinsicValue('primitivecount')
                box=geo.boundingBox()
                if count<1 or not all(math.isfinite(x) for x in (*box.minvec(),*box.maxvec())): raise RuntimeError(n.path()+' invalid geometry')
                record['objects'].append({'path':n.path(),'type':n.type().name(),'primitives':count})
            if not record['objects']: raise RuntimeError('No displayed geometry in '+file)
        except Exception as exc: record['issues'].append(str(exc))
        record['seconds']=round(time.monotonic()-t0,2)
        records.append(record)
        print('CHECK',file,[o['primitives'] for o in record['objects']],record['issues'],flush=True)
        out.write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf8')
errors=[row for row in records if row['issues']]
print(len(records),'scenes checked;',len(errors),'with issues')
if errors: sys.exit(1)
