"""Offline tests for the paving routines. No DCC or geometry dependencies."""
import sys,json,math
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
from paving import Paving,Route,defaults,scatter,area,edges,dist,pairs,Random

root=Path(__file__).resolve().parents[2]
work=root/'work'/'paving'
work.mkdir(parents=True,exist_ok=True)
counts=Counter()
route=[(-7.,0.,3.),(-3.,0.,3.),(1.,0.,-2.5),(5.4,0.,-2.5),(8.,0.,0.)]

def footprint(p):
    return p[0],p[2]

def inspect(p):
    assert all(math.isfinite(v) for pt in p.points for v in pt)
    for (sec,key),pieces in p.groups.items():
        for start,idx,panel,faces in pieces:
            seen=Counter()
            for f in faces:
                assert len(set(f))==len(f)>=3
                seen.update(edges(f))
            if sec==6:
                surfaces=faces
                for a,b in pairs(faces):
                    if not p.court: assert len(set(a)&set(b))==2
                assert sum(len(set(f)&set(g))==2 for j,f in enumerate(faces) for g in faces[j+1:])==len(faces)-1
                counts['walk_meshes']+=1
            else:
                assert all(seen[a,b]==seen[b,a]==1 for a,b in seen),(key,idx)
                counts['closed_pieces']+=1
                surfaces=[faces[-1]]
                if sec==1: continue
            surface=0.
            for f in surfaces:
                top=[footprint(p.points[start+k]) for k in f]
                assert area(top)<-1.e-10,(sec,key,idx,top)
                assert all(dist(a,b)>1.e-7 for a,b in edges(top))
                surface-=area(top)
            if sec==6:
                assert abs(surface-p.walk_area)<max(.0001,surface*.0009),(surface,p.walk_area)
            counts['upward_faces']+=len(surfaces)

def actual(p,idx):
    out=[]
    for (sec,key),pieces in p.groups.items():
        if idx!=sec: continue
        for start,ident,panel,faces in pieces:
            pts=[p.points[start+i] for i in range(1+max(k for face in faces for k in face))]
            out.append((key,panel,pts,faces))
    return out

def run_cases():
    data=json.loads((work/'stage_checks.json').read_text(encoding='utf8'))
    cases={v['case']:v for v in data}
    for name in ('lotus','plain','stone','brick','pebble','bend','path','court'):
        o=cases[name]['parameters']
        guide=route if name=='path' else None
        p=Paving(o,guide).build()
        inspect(p)
        count=sum(len(faces) for pieces in p.groups.values() for *_,faces in pieces)
        assert count==cases[name]['faces'],(name,count,cases[name]['faces'])
        simple=Paving(dict(o,pick=6),guide).build()
        inspect(simple)
        assert abs(p.walk_area-simple.walk_area)<.0001
        if name in ('court','lotus','path'):
            for sec in range(1,6):
                if not p.counts[sec]: continue
                part=Paving(dict(o,pick=sec),guide).build()
                assert actual(part,sec)==actual(p,sec),(name,sec)
                counts['matching_sections']+=1
        if name=='court':
            assert abs(2*p.gatehalf+.05-o['opening'])<1e-6
            for x,y,r in p.centres:
                assert abs(x-p.L*.5)-r*1.057>o['reserve']*.5
                assert abs(x-p.L*.5)+r*1.057<p.L*.5-p.margin-p.cap
            assert p.approaches[1][2]>5.86 and p.approaches[0][2]<-5.86
        if name=='path':
            origins=[p.route.place(a,b) for a,b,r in p.centres]
            # The central discs are the only amber pieces with a 24-sided profile before rounding.
            discs=[(offset,fs[0]) for (sec,key),pieces in p.groups.items() if key.startswith('amber_')
                   for offset,idx,panel,fs in pieces if len(fs[0])==24*2**o['quality']]
            assert len(discs)==len(origins)
            for origin,(offset,f) in zip(origins,discs):
                radii=[dist(footprint(p.points[offset+i]),origin) for i in f]
                assert max(radii)-min(radii)<1.e-7
                counts['round_discs']+=1
        counts['examples']+=1
    for ratio in (.6,1.,1.1,3.7,9.):
        for seed in range(12):
            cells=list(scatter(0.,0.,ratio,3.,.35,Random(seed)))
            assert abs(sum(map(area,cells))-3.*ratio)<1e-7
            assert min(map(area,cells))>.0001
            counts['area_checks']+=1
    for pts,expected in [
       ([(0,0,0),(1,0,0),(1,0,5)],'半径'),
       ([(0,0,0),(2,0,0),(1,0,0)],'折返'),
       ([(0,0,0),(0,1,0),(7,0,0)],'水平'),
       ([(0,0,0),(99,0,0)],'96'),
       ([(0,0,0),(12,0,0),(12,0,-9),(6,0,-9),(6,0,7)],'交叉'),
       ([(0,0,0),(7,0,0),(0,0,0)],'开放')]:
        try: Route(dict(defaults(),plan=2,width=1.8,radius=2.),pts)
        except ValueError as e: assert expected in str(e),str(e)
        else: raise AssertionError(pts)
        counts['invalid_paths']+=1
    print('PASS',counts)
    (work/'geometry.json').write_text(json.dumps(counts,indent=2),encoding='utf8')
if __name__=='__main__': run_cases()
