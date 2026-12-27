"""Inspect the actual timbers and their seats. python -B src/tang/check_wood.py"""
from collections import Counter
from pathlib import Path
import math,sys,json
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'src'),str(root/'src'/'tang')]
import tang as T

def near(x,y):
    assert abs(x-y)<1.e-6,(x,y)
def closed(m):
    # Count both uses of each edge, including the shared sill/ear boundary.
    edges=Counter()
    for key,polys in m.groups.items():
        for face in polys:
            assert len(set(face))==len(face) and len(face)>2
            for j,b in enumerate(face):
                a=face[j-1]
                edges[a,b]+=1
                assert math.dist(m.points[a],m.points[b])>1.e-8,(key,a,b)
            a,b,c=(m.points[face[i]] for i in (0,1,-1))
            area=T.roof.cross(T.sub(b,a),T.sub(c,a))
            assert T.roof.dot(area,area)>1.e-24,(key,face)
    assert not any(edges[b,a]!=1 or n!=1 for (a,b),n in edges.items())
    assert len({a for a,_ in edges})==len(m.points)
def indices(m,name):
    return {v for poly in m.groups[name] for v in poly}
def study(o,k,spread=0.):
    return T.generate(dict(o,pick=k,spread=spread))[0][0][1]
def inspect(o):
    l=T.Layout(o)
    x=l.x[l.n//2+1]
    center=l.center(x,l.D)
    width=10 if l.fo else 11
    seat=12 if l.fo else 11
    gap=o['fit']
    def local(p):return T.sub(T.mul(p,1/l.scale),center)
    items={k:study(o,k) for k in range(16,22)}
    for m in items.values():closed(m)
    loaded=T.generate(dict(o,pick=2))[0]
    assembled={k:set(m.points) for k,m in loaded}
    if not l.fo:
        # The recessed tie must continue behind the tip of each carved face.
        sets=loaded[0][1]
        front=[local(sets.points[i]) for i in indices(sets,'fang')]
        # The first rail steps over the carved arm. It fills the gap from
        # the arm at +47 to the upper fascia at +51, then drops at its tip.
        on_line=[(a,h,z) for a,h,z in front if 32.<h<53. and abs(z)<=4.41]
        for sign in (-1,1):
            for level in (47.,51.):
                assert any(5.49<sign*a<6.5 and abs(h-level)<.00001 for a,h,z in on_line)
            assert any(57.1<sign*a<58. and h<34. for a,h,z in on_line)
    for k,m in items.items():
        assert set(m.points)<=assembled['sets' if k not in (19,20) else 'frame'],k
    # Actual clear opening, measured below the eased lip on both axes.
    block=items[16]
    ears=[local(block.points[j]) for j in indices(block,'douear')]
    near(min(abs(p[0]) for p in ears)*2,width+gap)
    near(min(abs(p[2]) for p in ears)*2,10.+gap)
    near(min(p[1] for p in ears),seat)
    near(max(p[1] for p in ears),20 if l.fo else 18)
    m=items[17]
    # Both half laps meet at exactly the same height over the post axis.
    for key,idx,height,fn in [('nidao',0,7.5,max),('huagong',2,7.5,min)]:
        q=[local(m.points[i]) for i in indices(m,key)]
        mid=[p[1] for p in q if abs(p[idx])<=(width+gap if idx==0 else 10+gap)*.5+1.e-6]
        near(fn(mid),seat+height)
    for k in (17,18):
        s=study(o,k,24.)
        sep=[T.sub(b,a) for a,b in zip(items[k].points,s.points)]
        assert len(items[k].points)==len(s.points)
        assert max(abs(dx)+abs(dz) for dx,dy,dz in sep)==0.
        assert {round(q[1]/(24.*l.scale),6) for q in sep}==set(range(3 if k==17 else 5))
    # Measure sections at the straight part of the beam, away from the shoulder.
    sizes=[]
    for k,(height,thick) in zip((19,20),[(600/21.,20.4),(18,16)] if l.fo else [(420/16.5,320/16.5),(350/16.5,250/16.5)]):
        pts=items[k].points
        z=min(abs(p[2]) for p in pts)
        mid=[p for p in pts if abs(abs(p[2])-z)<1.e-6]
        w,h=[(max(axis)-min(axis))/l.scale for axis in list(zip(*mid))[:2]]
        near(w,thick)
        near(h,height)
        sizes.append([round(t*l.scale*1000.,3) for t in (h,w)])
    return dict(fo=l.fo,bays=l.n,quality=o['quality'],gap_fen=gap,edge_fen=o['ease'],
                socket_fen=[width+gap,10+gap],center_sections_mm=sizes,studies=len(items))

def main():
    results=[]
    for f in (0,1):
        results.append(inspect(dict(T.defaults(),model=f)))
        for n in range(1,5):
            for q,r,g in [(0,0.,0.),(1,.24,.1),(2,.52,.45)]:
                results.append(inspect(dict(T.defaults(),model=f,quality=q,ease=r,fit=g,nbays=n,
                                            fenmm=8.+q*11,deep=.85+q*.175,wide=.84+.19*q,edge=1.24-.22*q,
                                            armroll=q,scallop=q*.8,shoulder=q*.66,anggrade=.94+.06*q)))
    # Measure 5 sag depths normal to the reference chord at native NC scale.
    l=T.Layout(T.defaults())
    m=T.roof.Mesh()
    wood=T.Timber(m,l)
    shape=wood.roll_shape(18.2,15.,.27,True)
    sag=[]
    for (x,y),(j,k),(u,v) in zip(shape[::2],shape[1::2],shape[2::2]):
        mm=((u-x)*(k-y)-(v-y)*(j-x))/math.hypot(u-x,v-y)*l.scale*1000
        near(mm,3.)
        sag.append(round(mm,6))
    assert len(sag)==5
    out=root/'work'/'tang'/'final'/'wood.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(profiles=results,sag_mm=sag),indent=2),encoding='utf8')
    print('PASS',len(results),'settings',sum(i['studies'] for i in results),'closed studies. NC sag (mm)',sag)
if __name__=='__main__':main()
