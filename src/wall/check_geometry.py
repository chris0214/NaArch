"""Exercise actual NaWall polygon boundaries, openings, mitres and input validation."""
import sys,json,math
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(src),str(src/'rail'),str(src/'screen')]
from wall import Wall,defaults,Mesh,wall_solid,stonework,rim,tracery,sub,dot,cross,closed,pairs

stats=Counter()
def shell(m,r):
    edges=Counter()
    for kind,faces in m.groups.items():
        for face in faces:
            f=list(face)
            edges.update(pairs(closed(f)))
            ps=[m.points[i] for i in f]
            normal=cross(sub(ps[1],ps[0]),sub(ps[-1],ps[0]))
            assert dot(normal,normal)>1e-20,(kind,ps)
            if kind=='plaster' and all(abs(dot(sub(p,ps[0]),r.n))<1e-8 for p in ps):
                assert dot(normal,r.n)*dot(sub(ps[0],r.p),r.n)>0,(r.w.o,ps)
    assert all(edges[u,v]==edges[v,u]==1 for u,v in edges)
    stats['closed_run_shells']+=1

def cross_section(m,y):
    for kind,faces in m.groups.items():
        for face in faces:
            p=[m.points[i] for i in face]
            xs=[x+(u-x)*(y-v)/(t-v) for (x,v,_),(u,t,_) in pairs(closed(p)) if (v>y)!=(t>y)]
            if xs: yield kind,min(xs),max(xs)

def passage(gate,quality,foot):
    o=dict(defaults(),gate=gate,foot=foot,quality=quality,windows=0)
    w=Wall(o)
    r,h=w.gates[0]
    shell_m,frame=Mesh(),Mesh()
    wall_solid(r,shell_m,False)
    rim(frame,h,w.D,quality>0,quality>0)
    stonework(r,frame)
    assert min(y for x,y,z in frame.points)>=-1e-8
    expect=o['width']*(1. if gate==4 else foot)
    assert abs(h.foot-expect)<1e-6
    for fraction in (.00001,.04,.16,.28,.39,.57,.73,.88,.995):
        y=h.top*fraction
        clear=h.half_at(y)
        assert clear>0
        for mesh,centre in [(shell_m,0.),(frame,h.x)]:
            intervals=[(k,l-centre,u-centre) for k,l,u in cross_section(mesh,y)]
            assert intervals
            bad=[(k,l,u) for k,l,u in intervals if l<clear-.0001 and u>-clear+.0001]
            assert not bad,(gate,quality,foot,y,clear,bad[:4])
            for sign in (-1,1):
                x=sign*h.half_at(y,.023)
                assert any(l<=x<=u for _,l,u in intervals),(gate,quality,y,x)
            stats['gate_sections']+=1

for quality in range(3):
    for gate in range(1,5):
        for foot in (.46,.55,.75):
            passage(gate,quality,foot)
        for plan in range(4):
            w=Wall(dict(defaults(),gate=gate,quality=quality,plan=plan,center=.095,turn=116,
                        shape=4,pattern=5,gateside=2 if plan==2 else 1,rear=True))
            for r in w.runs:
                for proxy in (False,True):
                    m=Mesh()
                    wall_solid(r,m,proxy)
                    shell(m,r)
                for a,b in pairs(r.openings):
                    assert max(x for x,y in a.row(a.trim))<min(x for x,y in b.row(b.trim))
                    stats['adjacent_openings']+=1
            for r,s in pairs(closed(w.runs) if w.loop else w.runs):
                for z in (-w.W,-w.D,0.,w.D,w.W):
                    assert math.dist(r.point(r.L,w.H,z),s.point(0.,w.H,z))<1e-8
                    stats['corner_pairs']+=1
for shape in range(4):
    for pattern in range(1,5):
        w=Wall(dict(defaults(),gate=0,shape=shape,pattern=pattern,length=3.,spacing=4.))
        h=w.runs[0].openings[0]
        m=Mesh()
        tracery(m,h,w.o)
        assert m.groups['tracery']
        for x,y,z in m.points:
            assert abs(x-h.x)<h.rx+.034 and abs(y-h.y)<h.ry+.034 and abs(z)<w.D
        edges=Counter((a,b) for fs in m.groups.values() for f in fs for a,b in pairs(closed(list(f))))
        assert all(edges[u,v]==edges[v,u]==1 for u,v in edges)
        stats['window_combinations']+=1

for pts,text in [
    ([(0,0,0),(0,1,8)],'水平面'),
    ([(0,0,0),(0,0,5),(0,0,0),(6,0,0)],'过尖'),
    ([(0,0,0),(8,0,0),(8,0,-5),(2,0,-5),(2,0,5)],'交叉'),
    ([(0,0,0),(.2,0,0)],'太短'),
    ([(0,0,0),(170,0,0)],'160'),
    ([(0,0,0),(0,0,0)],'增加不同')]:
    try: Wall(dict(defaults(),plan=4,gate=0),(pts,False))
    except ValueError as ex: assert text in str(ex),str(ex)
    else: raise AssertionError(pts)
    stats['invalid_paths']+=1
print('PASS',stats)
(src.parent/'work'/'wall'/'geometry.json').parent.mkdir(parents=True,exist_ok=True)
(src.parent/'work'/'wall'/'geometry.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
