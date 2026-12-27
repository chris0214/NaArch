"""Numerical checks for closed fretwork, motion and leaf identity. Ordinary CPython."""
from collections import Counter
from math import dist,hypot,isfinite
from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parent
sys.path[:0]=[str(src),str(src.parent),str(src.parent/'rail')]
from screen import JoineryMesh,Screens,screen_defaults
from seams import surface

def assembly(**p):
    gen=Screens(dict(screen_defaults(),**p))
    return gen.build()

def test_fret():
    # Every directed edge must have exactly one opposite half-edge.
    for n in range(70):
        m=JoineryMesh(n%3)
        cnt=m.ice_grid(0.,0.,0.,.77+.21*(n%3),1.1034,.112,n*77,.020,.029)
        assert cnt>0
        edges=Counter((a,b) for f in m.groups['muntin'] for a,b in zip(f,f[1:]+f[:1]))
        assert all(v==1 and edges[b,a]==1 for (a,b),v in edges.items()),n
        surface(m)
    return 70

def test_door():
    minimum=1.
    tests=0
    for width in (1.2,1.9,2.4,2.62,3.42,6.8):
        for doors in (0,1,2):
            options=dict(baywidth=width,doors=doors,pick=2,detail=2)
            closed=assembly(**options)
            assert len(closed)<=2*(doors+1)
            assert sum(item[7]!=(0.,0.,0.) for item in closed)==2
            for m,pts,_,_,_,leaf,p,axis,_ in closed:
                if axis==(0.,0.,0.): continue
                # Bound the swept x coordinate analytically, also between sampled angles.
                for x,y,z in pts:
                    travel=hypot(x-p[0],min(0.,z-p[2]))
                    minimum=min(minimum,abs(p[0])-travel)
            assert minimum>0,(width,doors,minimum)
            for angle in (4.,11.,39.,68.,90.):
                opened=assembly(**options,swing=angle)
                for start,end in zip(closed,opened):
                    m,pts,_,_,_,leaf,p,axis,a=end
                    assert start[5:8]==end[5:8] and len(start[1])==len(pts)
                    if axis==(0.,0.,0.): assert start[1]==pts
                    else:
                        assert abs(a)==angle and all(x*p[0]>0 for x,y,z in pts)
                        assert all(abs(dist(s,p)-dist(t,p))<1.e-8 for s,t in zip(start[1],pts))
                tests+=1
    return tests,minimum*2.

def test_windows():
    minimum=100.
    tests=0
    for H,sill in ((1.95,1.58),(2.12,.84),(3.32,.792),(5.6,.35)):
        for ratio in (.40,.596,.70):
            base=dict(mode=1,height=H,windows=3,upper=ratio,sill=sill,windowmotif=3,detail=1)
            for angle in (0.,6.,18.,52.,81.):
                sec=assembly(**base,awning=angle)
                stripped=assembly(**base,awning=angle,remove=True,pick=3)
                uppers=[s for s in sec if s[4]==3 and s[7]!=(0.,0.,0.)]
                assert len(uppers)==len(stripped)==3
                for s,t in zip(uppers,stripped):
                    assert s[1:]==t[1:] and s[0].groups==t[0].groups
                frame=next(s[0] for s in sec if 'midrail' in s[0].groups)
                divider=min(frame.points[j][1] for f in frame.groups['midrail'] for j in f)+.064
                for m,pts,_,_,_,_,p,_,_ in uppers:
                    assert all(abs(dist(s,p)-dist(t,p))<1.e-8 for s,t in zip(m.points,pts))
                    # Lowest possible rear corner on its arc, measured from the top of the divider.
                    rear=p[1]-min(y for x,y,z in m.points)
                    minimum=min(minimum,p[1]-hypot(rear,.0795)-divider)
                    assert minimum>0,(base,minimum)
                if angle==0: assert 'prop' not in frame.groups
                if angle>=52: assert 'prop' in frame.groups
                tests+=1
    return tests,minimum

def test_scales():
    total=0
    faces=0
    for detail in range(3):
        for config in (dict(mode=0,swing=10.,baywidth=1.2),dict(mode=0,ornament=2),
                       dict(mode=3,swing=47.,awning=50.),dict(mode=1,windows=6,height=1.95,upper=.4,awning=18.,sill=1.58),
                       dict(mode=2),dict(mode=1,baywidth=6.8,windows=1,windowmotif=3,awning=52.)):
            for m,points,*_ in assembly(**config,detail=detail):
                assert all(isfinite(k) for p in points for k in p)
                surface(m)
                faces+=sum(len(g) for g in m.groups.values())
            total+=1
    return total,faces
if __name__=='__main__':
    tests={}
    tests['ice_closed']=test_fret()
    tests['swing_cases'],tests['pair_clearance_m']=test_door()
    tests['window_cases'],tests['divider_clearance_m']=test_windows()
    tests['surface_cases'],tests['faces_checked']=test_scales()
    out=src.parents[1]/'work'/'screen'
    out.mkdir(parents=True,exist_ok=True)
    (out/'geometry.json').write_text(json.dumps(tests,indent=2),encoding='utf8')
    print('PASS',tests)
