"""Portable geometry regression for levels, step heights, railing, UV bases and walk shells."""
from pathlib import Path
from collections import Counter
import sys,random,math,json
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parent
sys.path[:0]=[str(src),str(src.parent),str(src.parent/'rail')]
from stone import Terrace,stone_defaults,dot,cross,sub
from seams import surface
rng=random.Random(1162)
def test(opts,link=None):
    b=Terrace(dict(stone_defaults(),**opts),link)
    m=b.build()
    stats=b.stats()
    assert all(math.isfinite(x) for p in m.points for x in p)
    area=surface(m)
    for key,polys in m.groups.items():
        for f in polys:
            a=m.points[f[-1]]
            n=cross(sub(m.points[f[-2]],a),sub(m.points[f[0]],a))
            assert dot(n,n)>1.e-23,('UV basis',key,f)
    header=stats['stone_top']
    if b.part==5:
        assert set(m.groups)=={'walk'}
        edges=Counter((a,c) for f in m.groups['walk'] for a,c in zip(f,f[1:]+f[:1]))
        assert all(v==1 and edges[(j,i)]==1 for (i,j),v in edges.items())
        assert abs(max(p[1] for p in m.points)-header)<1.e-5
        assert abs(min(p[1] for p in m.points)-stats['stone_base'])<1.e-5
    if b.part==0:
        if b.has_steps:
            # Each planned height must have a horizontal tread face at that actual elevation.
            ys=set()
            for face in m.groups['tread']:
                y=[m.points[j][1] for j in face]
                if max(y)-min(y)<1.e-6: ys.add(round(y[0],6))
            for flight in b.flights:
                for i in range(1,b.count+1):
                    assert round(b.shift+flight.y+i*b.dh,6) in ys
            assert abs(max(ys)-header)<1.e-5
            if b.panel: assert b.width-b.panel>=1.36999
        if b.has_base:
            cap='coping' if b.q else 'waist'
            assert abs(max(m.points[j][1] for f in m.groups[cap] for j in f)-header)<1.e-5
            for sides in b.floors:
                for s in sides:
                    if s.gate: assert s.half-s.k*b.inset-b.axis>=.28
        if b.o['rails']:
            assert stats['rail_drums']==2*len(b.flights)*int(b.o['drums'])
            assert stats['rail_flights']==len(b.flights)
    return area

cases=[{},dict(mode=1,opening=4.16,carpet=1.38,rise=1.73,detail=2),
       dict(mode=2,shape=2,field=2),dict(mode=1,opening=1.21,rise=.42,stairsizing=1,steps=2,tread=.245,postwidth=.26),
       dict(shape=2,gates=2,radius=2.2,opening=7.2,postwidth=.26,detail=0),
       dict(rails=False,detail=2,shape=1,tiers=1,gates=1,rise=.86),
       dict(rails=False,shape=0,tiers=2,gates=0,field=2,pattern=2),dict(rails=False,shape=1,tiers=3,detail=0)]
for i in range(32):
    cases.append(dict(mode=i%3,shape=i%7%3,detail=i%2,gates=i%5%3,tiers=i%3+1,outputpart=5 if i%2 else 0,
                      radius=rng.uniform(2.2,8.),rise=rng.uniform(.42,2.4),elevate=rng.uniform(-3.,5.),datum=i%2,
                      rails=bool(i%4),opening=rng.uniform(.95,6.),postwidth=rng.uniform(.15,.26)))
areas=[test(case) for case in cases]
for i in range(6):
    link=dict(length=12.,top=3.2,base=-.38,axis=1.27,pad=.24,join=i%2)
    areas.append(test(dict(mode=3,ends=i%3,ground=i%2,bankheight=1.05,outputpart=5 if i>2 else 0,detail=0),link))
record=dict(cases=len(areas),min_area=min(areas))
(src.parents[1]/'work'/'stone'/'geometry.json').parent.mkdir(parents=True,exist_ok=True)
(src.parents[1]/'work'/'stone'/'geometry.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print('PASS',record)
