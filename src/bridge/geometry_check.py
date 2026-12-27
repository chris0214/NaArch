"""Cross-section and mesh regressions. No running Houdini or project-specific installation needed."""
from pathlib import Path
import sys,math,random,json
from collections import Counter
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'rail'),str(here.parent)]
from bridge import Bridge,bridge_defaults,cross,sub,dot
from seams import surface

def transverse_hit(points,x,y):
    # Parity test on each projected front or rear face, including concave arch spandrels.
    odd=False
    prev=points[-1]
    for p in points:
        if (prev[1]>y)!=(p[1]>y):
            cross=prev[0]+(p[0]-prev[0])*(y-prev[1])/(p[1]-prev[1])
            if cross>x: odd=not odd
        prev=p
    return odd

def clearance(b,m):
    probes=[]
    for i,(a,c) in enumerate(b.gaps):
        for f in (.225,.475,.78):
            x=a+f*(c-a)
            probes.append((x,b.H*.694))
            if not b.flat:
                v=b.arches[i]
                ceiling=v.cy+math.sqrt(v.R**2-(x-v.x)**2)
                probes.append((x,b.H+(ceiling-b.H)*.82))
    for key,faces in m.groups.items():
        if key.startswith('rail_'): continue
        for face in faces:
            pts=[m.points[j] for j in face]
            x0=min(p[0] for p in pts)
            x1=max(p[0] for p in pts)
            y0=min(p[1] for p in pts)
            y1=max(p[1] for p in pts)
            for x,y in probes:
                y+=b.shift
                if x0<x<x1 and y0<y<y1:
                    assert not transverse_hit(pts,x,y),('obstructed',key,x,y)
    return len(probes)

def plan(b):
    assert b.widths==b.widths[::-1]
    assert abs(b.deck(0)-b.peak)<1e-6
    for x in b.deck.x+b.lower.x:
        assert b.deck(x)-b.lower(x)>=b.bed+.20199
        assert abs(b.deck(x)-b.deck(-x))<1e-6
    for i,v in enumerate(b.arches):
        assert v.n%2==1
        x0,x1=b.gaps[i]
        assert math.dist(v.point(-1.,0.),(x0,b.H))<1e-6
        assert math.dist(v.point(1.,0.),(x1,b.H))<1e-6
        if i:
            assert v.point(-1.,b.t)[0]-b.arches[i-1].point(1.,b.t)[0]>.149*b.o['pier']
    for pts,_ in b.paths:
        assert all(abs(y-b.deck(x))<1e-7 and abs(z)<b.D for x,y,z in pts)

def check(case):
    b=Bridge(dict(bridge_defaults(),**case))
    plan(b)
    mesh=b.build()
    area=surface(mesh)
    pts=mesh.points
    assert all(all(map(math.isfinite,p)) for p in pts)
    for name in ('ashlar','wall_bed','arch','arch_trim','keystone'):
        for face in mesh.groups.get(name,[]):
            p=pts[face[-1]]
            n=cross(sub(pts[face[-2]],p),sub(pts[face[0]],p))
            assert dot(n,n)>1e-23,('undefined UV projection',name,face)
    if 'rail_sill' in mesh.groups:
        counts=Counter()
        for face in mesh.groups['rail_sill']:
            for j in face:
                x,y,z=pts[j]
                diff=y-b.shift-b.deck(x)
                assert diff>-.00001
                if abs(diff)<1e-6: counts[round(z,4)]+=1
        assert len(counts)>=4
    if b.o['part']==6:
        assert len(mesh.groups)==1
        edges=Counter((a,c) for face in mesh.groups['collision'] for a,c in zip(face,face[1:]+face[:1]))
        assert all(v==1 and edges[(j,i)]==1 for (i,j),v in edges.items())
        return 0,area
    return clearance(b,mesh),area

if __name__=='__main__':
    rng=random.Random(1208)
    cases=[{},dict(quality=2,rails=False),dict(kind=0,bays=1,drums=False),dict(kind=2,count=3,paving=2,head=1),
           dict(kind=2,count=5,grade=.54,panel=2,quality=0,datum=1),
           dict(kind=2,count=2,quality=1,middle=2.2,road=1.8,ring=.72,ratio=.19,wing=.9,pier=.58,datum=2),
           dict(kind=1,opening=2.,road=1.8,ratio=.5,postwidth=.29,wing=.9,ring=.72,lift=4.6,height=1.25),
           dict(kind=1,part=6,ratio=.42,spacing=2.48),
           dict(kind=2,count=17,part=2,quality=0,middle=3.,grade=.62),
           dict(kind=0,bays=3,head=0,panel=2,quality=1,offsety=-1.93),
           dict(kind=1,smoothback=False,datum=1,opening=10.,spacing=2.1,lift=3.1)]
    for _ in range(18):
        cases.append(dict(kind=rng.randrange(3),count=rng.randint(2,6),quality=rng.randrange(3),rails=False,
                     ratio=rng.uniform(.19,.5),middle=rng.uniform(2.2,8.),wing=rng.uniform(.9,3.6),
                     grade=rng.uniform(.45,1.),pier=rng.uniform(.58,1.6),course=rng.uniform(.18,.52),
                     ring=rng.uniform(.17,.72),lift=rng.uniform(0.,4.6),road=rng.uniform(1.8,5.6)))
    for _ in range(400):
        plan(Bridge(dict(bridge_defaults(),kind=2,count=rng.randrange(2,18),middle=rng.uniform(2.2,11.),
                         quality=rng.randrange(3),ratio=rng.uniform(.19,.5),smoothback=rng.choice((True,False)),
                         pier=rng.uniform(.58,2.4),grade=rng.uniform(.45,1.),ring=rng.uniform(.17,.72),
                         spacing=rng.uniform(.95,2.48),lift=rng.uniform(0.,4.6))))
    out=[]
    for i,c in enumerate(cases):
        samples,area=check(c)
        out.append(dict(case=i,probes=samples,min_area=area))
    summary=dict(meshes=len(cases),layouts=400,probes=sum(r['probes'] for r in out),min_area=min(r['min_area'] for r in out))
    print('PASS',summary)
    (here.parents[1]/'work'/'bridge'/'geometry.json').parent.mkdir(parents=True,exist_ok=True)
    (here.parents[1]/'work'/'bridge'/'geometry.json').write_text(json.dumps(dict(summary=summary,results=out),indent=2),encoding='utf8')
