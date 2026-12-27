"""Analytic layer seams, stair voids, moving leaf clearances and surface regressions."""
from pathlib import Path
import sys,math,json
from collections import Counter
src=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(src),str(src.parent),str(src.parent/'rail'),str(src.parent/'screen'),str(src.parent/'stone')]
from tower import *
from seams import surface

def closed(m):
    edges=Counter((a,b) for faces in m.groups.values() for f in faces for a,b in zip(f,f[1:]+f[:1]))
    assert all(k==1 and edges[b,a]==1 for (a,b),k in edges.items())
    surface(m)

def plans():
    joins=samples=0
    worst=0.
    for shape in range(5):
        for count in range(1,5):
            for s,w,depth in ((0.,1.15,9.),(.64,1.37,8.42),(1.24,.96,4.8)):
                o=dict(tower_defaults(),roof=min(2,shape),sides=max(0,shape-2),levels=count,retreat=s,
                       walkwidth=w,depth=depth,quality=count%3)
                items=layout(o)
                assert len(items)==count and items[-1].d>=2.08-1.e-6
                for a,b in zip(items,items[1:]):
                    assert a.a>=b.a and a.d>=b.d and abs(a.world+a.above-b.world)<1.e-7
                    r=a.r
                    assert abs(r.wing-.987*r.run)<1.e-8
                    for i,f in enumerate(r.faces):
                        next_face=r.faces[(i+1)%r.n]
                        for j in range(31):
                            d=r.run*j/30.
                            worst=max(worst,math.dist(f.edge(d,1),next_face.edge(d,-1)))
                            samples+=1
                        v=f.edge(r.run,-1)
                        u=list(corners(b,w,0.))[i]
                        assert math.hypot(v[0]-u[0],v[2]-u[2])<1.e-7
                        assert abs(v[1]+a.eave+.393-a.above)<1.e-7
                    joins+=1
    assert worst<1.e-7
    return dict(plans=60,level_joins=joins,corner_samples=samples,worst_hip_m=worst)

def stairs():
    n=0
    for shape in range(5):
        for levels in (2,3,4):
            for width in (.76,.90,1.23):
                p=dict(tower_defaults(),levels=levels,quality=1,roof=min(2,shape),sides=max(0,shape-2),
                       radius=5.88,retreat=.47,stair=True,stairwidth=width)
                items=layout(p)
                for t in items:
                    w=t.well
                    if t.index>1:
                        for proxy in (False,True):
                            m=floor_mesh(t,p,proxy)
                            closed(m)
                            # Every upper plate and board polygon lies outside one side of the opening.
                            for k in ('board','board_alt','floor_core','walk'):
                                for f in m.groups.get(k,[]):
                                    x,_,z=zip(*(m.points[i] for i in f))
                                    assert (max(x)<=w.left+1e-6 or min(x)>=w.right-1e-6 or
                                        max(z)<=w.low+1e-6 or min(z)>=w.high-1e-6),(t.index,k,f)
                    if not t.top:
                        proxy=stair_mesh(t,p,True)
                        assert set(proxy.groups)=={'walk'}
                        closed(proxy)
                        y=max(v[1] for v in proxy.points)
                        assert abs(y+t.world-items[t.index].world)<1.e-7
                        if t.index>1:
                            prev=items[t.index-2]
                            assert abs(t.world+t.post_start-prev.world-.5*prev.above)<1.e-7
                        n+=1
    return dict(stair_plans=45,openings=n)

def clearance():
    room=100.
    count=0
    for shape in range(5):
        for width in (.96,1.37,1.93):
            for doors in (0,1,2):
                opt=dict(tower_defaults(),roof=min(2,shape),sides=max(0,shape-2),quality=0,doors=doors,
                         walkwidth=width,upswing=90.,awning=74.,rail=2)
                t=layout(opt)[-1]
                infill,_,_=screens(t,opt)
                for m,pts,bay,side,zone,leaf,pivot,axis,angle in infill.build():
                    if not angle: continue
                    face=t.r.faces[side]
                    reach=max(dot(p,face.n) for p in pts)-t.j.plan(face)[0]
                    room=min(room,width-.161-.157-reach)
                    count+=1
    assert room>0.,room
    return dict(max_open_cases=45,moving_leaves=count,minimum_clearance_m=room)

def meshes():
    n=0
    for p in (dict(),dict(roof=2,sides=2,rail=2,levels=3,walls=3),
              dict(levels=4,quality=0,retreat=1.24,walkwidth=.96,depth=4.8,width=6.4,doors=0),
              dict(quality=2,level=1,pick=2),dict(levels=3,stair=True,pick=9),
              dict(roof=2,sides=1,level=2,pick=5,quality=2,scheme=2,gild=False)):
        o=dict(tower_defaults(),**p)
        for i,part,m,y,tag in Tower(o).build():
            surface(m)
            for k,faces in m.groups.items():
                n+=len(faces)
                look(part,k,o['scheme'],o['gild'],o['rail']==2)
            assert all(math.isfinite(a) for v in (tag[0] if tag else m.points) for a in v)
    return dict(face_cases=6,faces=n)
if __name__=='__main__':
    data={**plans(),**stairs(),**clearance(),**meshes()}
    out=src.parents[1]/'work'/'tower'
    out.mkdir(parents=True,exist_ok=True)
    (out/'geometry.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print('PASS',data)
