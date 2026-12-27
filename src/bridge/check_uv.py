"""Detect collapsed stone projections in exported Houdini files, including clipped n-gons."""
from pathlib import Path
import json
folder=Path(__file__).resolve().parents[2]/'work'/'bridge'
results={}
for name in ('single','fine','multi','five','bare','straight'):
    uv=[(0.,0.)]
    faces=0
    group=''
    with (folder/(name+'.obj')).open('rt',encoding='utf8') as f:
        for line in f:
            if line.startswith('vt '):
                uv.append(tuple(map(float,line.split()[1:3])))
            elif line.startswith('g '):
                group=line.strip()
                if group.startswith('g rail_'): break
            elif line.startswith('f ') and group in ('g bridge_ashlar','g bridge_arch','g bridge_wall_bed','g bridge_arch_trim','g bridge_keystone'):
                poly=[uv[int(item.split('/')[1])] for item in line.split()[1:]]
                area=sum(x*v-y*u for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]))
                assert abs(area)>1e-12,(name,group,poly)
                faces+=1
    assert faces>0
    results[name]=faces
print('PASS',sum(results.values()),'UV polygons',results)
(folder/'uv_checks.json').write_text(json.dumps(results,indent=2),encoding='utf8')
