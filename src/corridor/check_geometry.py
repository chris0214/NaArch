"""Pure geometry tests for corridor seams, shared posts, walking surface and faces."""
import sys,json,math
from pathlib import Path
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent))
from corridor import Corridor,defaults,seq,sub,add,cross,dot
out=src.parents[1]/'work'/'corridor'
out.mkdir(parents=True,exist_ok=True)
stats=dict(plans=0,joins=0,seam_samples=0,worst_m=0.,tested_faces=0,models=0,invalid=0,walk_faces=0)
def graph(custom=None,**params):
    return Corridor(dict(defaults(),**params),custom)
def check(g):
    stats['plans']+=1
    for a,b in zip(g.spans,g.spans[1:]):
        stats['joins']+=1
        for i in seq(96):
            for u,v in ((a.edge(1,(i*2-1)*g.w),b.edge(0,(i*2-1)*g.w)),
                       (a.at(1,(i*2-1)*g.d),b.at(0,(i*2-1)*g.d))):
                err=math.dist(u,v)
                assert err<1e-7,(i,u,v,g.o)
                stats['worst_m']=max(stats['worst_m'],err)
                stats['seam_samples']+=1
        for z in (-g.c,g.c): assert math.dist(a.at(1,z),b.at(0,z))<1e-8
    for r in g.spans:
        assert abs(r.floor(0)-r.verts[0][1])<1e-7
        assert abs(r.floor(1)-r.verts[-1][1])<1e-7
    g.o['pick']=5
    last=None
    for *_,m in g.build():
        for f in m.groups['walk']:
            a,b,c,d=[m.points[k] for k in f]
            assert cross(sub(b,a),sub(d,a))[1]>0
            if last is not None: assert max(math.dist(last[0],a),math.dist(last[1],b))<1e-6
            last=d,c
            stats['walk_faces']+=1
for sign in (True,False):
    for turn in (22,42,60,85,90,104,116):
        for width in (1.65,2.28,3.6):
            check(graph(flip=sign,bend=turn,width=width))
    for height in (-3.5,-1.1,0.,1.1,3.5,4.5): check(graph(path=3,rise=height,flip=sign))
    for r in (4.2,8.7,24.):
        for angle in (42.,110.,225.):
            check(graph(path=1,radius=r,angle=angle,flip=sign))
    for slope in (-1.,0.,1.):
        x=-1 if sign else 1
        check(graph([(-10,0,0),(-4,0,0),(1,slope,x*6),(11,slope,x*6)],path=4))
dense=[(i*.25,0.,0.) for i in range(-40,1)]+[(0.,0.,i*.25) for i in range(33)]
simplified=graph(dense,path=4,elevate=1.2)
assert len(simplified.path)==3 and simplified.bays==7
check(simplified)
for pts in ([],[(0,0,0),(0,2,0)],[(0,0,0),(1,0,0),(0,0,0)],[(0,0,0),(1,0,0),(1,0,4)],
            [(0,0,0),(9,0,0),(9,0,7),(1,0,7),(1,0,-7)],[(0,0,0),(9,0,0),(1,0,.1)]):
    try: graph(pts,path=4)
    except ValueError: stats['invalid']+=1
    else: raise AssertionError(pts)
cases=[dict(path=2),dict(path=0,foot=2,quality=2,gap=2,length=11.68),
       dict(path=1,flip=True,left=3,angle=127.,radius=8.65,height=.723,post=2.32),
       dict(path=3,rise=2.64,step=.155,length=10.4,landing=3.5,foot=2),
       dict(path=4,gap=3,entrance=1,bay=2.95),
       dict(path=3,rise=-3.,quality=0,foundation=1),dict(path=2,brackets=False,bend=116.,width=3.6),
       dict(path=0,quality=0,left=0,right=0,brackets=False,foot=0,post=1.95,overhang=1.29,height=1.42)]
for case in cases:
    g=graph([(-10,0,3),(-3.6,0,3),(3.6,1.24,-3),(10,1.24,-3)],**case)
    parts=g.build()
    assert g.posts==2*(g.bays+1)
    assert g.brackets==g.posts*g.o['brackets']
    assert not g.o['endpad'] or g.pad>=g.q*1.066
    for i,section,bay,side,m in parts:
        for key,faces in m.groups.items():
            for f in faces:
                p=m.points[f[0]]
                area=(0.,0.,0.)
                for j in range(1,len(f)-1):
                    area=add(area,cross(sub(m.points[f[j]],p),sub(m.points[f[j+1]],p)))
                assert dot(area,area)>1e-20,(case,i,section,key,[m.points[l] for l in f])
                stats['tested_faces']+=1
    stats['models']+=1
    print('OK',case,flush=True)
(out/'geometry.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
print('PASS',stats)
