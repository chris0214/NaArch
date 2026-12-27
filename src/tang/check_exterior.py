"""Independent fit checks on generated exterior meshes, in project fen."""
import json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src'/'tang')]
import tang as T

def vertices(m,key):
    return [m.points[i] for i in sorted({i for face in m.groups[key] for i in face})]

def near(a,b):
    assert abs(a-b)<1.e-6,(a,b)

def check(o):
    l=T.Layout(o)
    c=T.Canopy(l)
    u=l.u
    m=T.roof.Mesh()
    T.stonework(m,l)
    for key in ('coping','flags','steps'):
        near(max(v[1] for v in vertices(m,key)),l.b)
    near(min(v[1] for v in vertices(m,'base')),l.b)
    near(max(v[1] for v in vertices(m,'base')),l.b+3.)
    near(min(v[1] for v in vertices(m,'curb')),0)
    m=T.roof.Mesh()
    T.enclosure(m,l)
    near(min(v[1] for v in vertices(m,'sill')),l.b)
    near(max(v[1] for v in vertices(m,'sill')),l.b+6)
    slats=vertices(m,'slats')
    frames=vertices(m,'jamb')
    height=l.h-27.55
    lo,hi=(height*.14,height*.91) if l.fo else (height*.415,height*.826)
    assert len(slats)%16==0
    for idx in range(0,len(slats),16):
        heights=[y-l.b for x,y,z in slats[idx:idx+16]]
        near(min(heights),lo+6)
        near(max(heights),hi-6)
    for s in (-1,1):
        piece=[p for p in slats if p[0]*s>0]
        x1,x2=min(p[0] for p in piece),max(p[0] for p in piece)
        rails=[p for p in frames if x1-12<p[0]<x2+12 and p[2]>l.D-9]
        for y in (lo+6,hi-6):
            at=[x for x,v,z in rails if abs(v-l.b-y)<1.e-6]
            assert min(at)<x1<x2<max(at)
    door=(l.x[l.n//2+1]-l.x[l.n//2])-2*(l.r+1.5)
    half=min(door*(.94 if l.fo else .81),door-14.)*.5-8
    high=min(height-10,height*(.956 if l.fo else .79))
    free=1.e6
    for side in (-1,1):
        ref=None
        for a in range(0,91,5):
            leaf=T.roof.Mesh()
            T.door_leaf(leaf,(0,0,0),T.X,T.Z,side,half,high,a)
            ca,sa=math.cos(math.radians(a)),math.sin(math.radians(a))
            shape=[]
            for x,y,z in leaf.points:
                assert x*side>0 and 6.-1.e-6<=y<=high+.000001
                if z>=-6:free=min(free,half-x*side)
                dx=x*side-half+2.25
                shape.append((-dx*ca-(z+1)*sa,y,(z+1)*ca-dx*sa))
            if ref is None:ref=shape
            assert len(ref)==len(shape) and max(map(math.dist,ref,shape))<1.e-6
            assert leaf.groups['batten'] and leaf.groups['iron']
    assert free>0.,free
    m=T.roof.Mesh()
    c.layer(m,'ridges')
    bed=vertices(m,'bed')
    # Check the bottom arris of the main bed on both slopes, including its ends.
    n=math.ceil(l.ridge*.16)+1
    for i in range(n):
        p,q,r=bed[i*7:i*7+3]
        for a in (p,q,r):
            top=c.faces[0].point(c.S-abs(a[2]),a[0],-.25*u)
            near(a[1],top[1])
    strips=vertices(m,'hipbed')
    assert len(strips)%5==0
    for i in range(0,len(strips),5):
        b=strips[i:i+5]
        assert all(math.dist(p,q)>1.e-7 for p,q in zip(b,b[1:]+b[:1]))
    # Inverse width is used for the actual ends of each tile row and rafter.
    count=0
    for face in c.faces:
        for j in range(1,100):
            s=face.end*j/100
            x=face.width(s)
            stop=face.limit(x)
            near(face.width(stop),x)
            if l.fo or face.side or s<c.L-1.e-6:near(stop,s)
            count+=1
    m=T.roof.Mesh()
    c.layer(m,'rafters')
    assert len(vertices(m,'cut'))>0
    assert all(math.isfinite(sum(p)) for p in m.points)
    if l.fo:
        assert l.eaves.sons==4 and min(l.eaves.ray_pitch)>7.45
        assert max(abs(ray[5]) for ray in l.eaves.wings)<3.e-5
    # Generate actual four-sided tiles on the defaults and the preview variants.
    m=T.roof.Mesh()
    c.layer(m,'tiles')
    assert m.groups['pan'] and m.groups['cover']
    assert all(math.isfinite(sum(p)) for p in m.points)
    if o['quality']:
        assert c.tiles>0
        assert ('disc' in m.groups)==(not l.fo)
        assert ('doublelip' in m.groups)==(l.fo and o['rim'])
    return dict(model=int(l.fo),bays=l.n,quality=o['quality'],door_positions_per_pair=19,
                min_jamb_vertex_gap_fen=round(free,5),window_slats=len(slats)//16,
                ridge_foot_points=3*n,hip_bed_sections=len(strips)//5,
                width_checks=count,tile_count=c.tiles,options={k:v for k,v in o.items() if T.defaults()[k]!=v})

if __name__=='__main__':
    results=[]
    for model in (0,1):
        for c in [{},*[dict(nbays=n,quality=0,edge=.8 if n%2 else 1.25,wide=1.25 if n%2 else .8,
                tall=.85 if n%2 else 1.25,deep=1.2 if n%2 else .85,over=.75 if n%2 else 1.25,
                tile=12. if n%2 else 29.,slope=.82 if n%2 else 1.2,corner=1.6,inset=125.,rise=1.5,batter=4.,fan=.58)
                for n in range(1,5)],dict(nbays=1,quality=2,wide=.86,deep=.85,tile=29.,inset=32.,rim=False,fan=0.)]:
            r=check(dict(T.defaults(),model=model,**c))
            results.append(r)
            print('PASS',model,r['bays'],r['quality'],flush=True)
    (ROOT/'work/tang/final/exterior.json').parent.mkdir(parents=True,exist_ok=True)
    (ROOT/'work/tang/final/exterior.json').write_text(json.dumps(results,indent=2),encoding='utf8')
