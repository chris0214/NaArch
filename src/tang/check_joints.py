"""Probe the actual swept timbers and the angle seats in fen, not just counts."""
import sys,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'src'),str(root/'src'/'tang')]
import tang as T

def inspect(o):
    l=T.Layout(o)
    e=l.eaves
    m=T.roof.Mesh()
    e.outer(m,0)
    assert len(e.angles)==2*(len(l.outer)+4)+12
    # Two tiers in two directions at four corners. The wall arm may only
    # appear at ordinary pillars. Check the exported topology as well as counts.
    for role,count in (('cornercross',4*2*2),('nidao',len(l.outer)-4)):
        # Count disconnected timbers, independent of edge or facet resolution.
        pieces=[(a,b) for name,a,b,_ in m.timber.members if name==role]
        assert len(pieces)==count
        assert {i for a,b in pieces for i in range(a,b)}=={i for f in m.groups[role] for i in f}
    # The face and diagonal pieces share the same slope in projection.
    for key,j,p,v,arc,H in e.angles:
        front=arc[-1]
        factor=1 if key=='ang' else math.sqrt(2)
        assert all(a[0]<b[0] for a,b in zip(arc,arc[1:])),(key,j,arc)
        assert all(b>a for _,a,b,_ in arc)
        assert abs(arc[0][2]-H)<1e-7 and abs(arc[1][2]-H)<1e-7
        for u,base,top,w in arc:
            assert abs(base+u/factor*e.grade-(75,90,105)[j])<1e-6
        assert abs(front[0]/factor-(89,114,123)[j])<1e-6
    # Each bottle cap must meet the underside vertices on the hip that was
    # actually meshed. Reflection is checked independently for all four corners.
    c=T.Canopy(l)
    wood=T.roof.Mesh()
    for f in c.faces:
        f.m=wood
        e.sticks(f)
    ids={v for face in wood.groups['cornerbeam'] for v in face}
    feet=[]
    for x,y,z in e.cups:
        # Box corners lie a half-width either side of the post, so project
        # both bottom edges onto the corresponding radial plane.
        sx,sz=math.copysign(1,x),math.copysign(1,z)
        bottom=[]
        for i in ids:
            X,Y,Z=(v/l.u for v in wood.points[i])
            if abs(sx*(X-x)+sz*(Z-z))<1.e-5 and abs(X-x)<10:bottom.append(Y)
        assert bottom
        feet.append(abs(min(bottom)-y))
    assert len(feet)==4 and max(feet)<1.e-5
    assert len(wood.groups['cut'])==e.rafters and e.sons==4
    assert len(e.wings)>0 and min(e.ray_pitch)>7.5
    assert all(abs(z[5])<.00003 for z in e.wings)
    for face in range(4):
        pos=[(abs(a),abs(b),s) for i,sign,a,b,s,_ in e.wings if i==face and sign>0]
        neg=[(abs(a),abs(b),s) for i,sign,a,b,s,_ in e.wings if i==face and sign<0]
        assert pos==neg[::-1] and len(pos)>2
        assert all(a<=b+.000001 for (_,a,_),(_,b,_) in zip(pos,pos[1:])),(face,pos)
        if o['fan']==0:assert all(a==b for a,b,_ in pos)
    return dict(bays=l.n,options={k:v for k,v in o.items() if T.defaults()[k]!=v},
                **e.info(),max_bearing_gap_mm=max(feet)*1000*l.scale,
                max_wing_axis_error_mm=max(abs(z[5]) for z in e.wings)*1000*l.scale)

cases=[inspect(dict(T.defaults(),model=1))]
for n in range(1,5):
    for a in (-1,1):
        for fan in (0.,.58):
            cases.append(inspect(dict(T.defaults(),model=1,nbays=n,anggrade=1+a*.06,
                  over=1.+a*.25,deep=1-a*.15,wide=1+a*.2,edge=1+a*.2,spacing=12.5 if a<0 else 19.,
                  corner=0. if a<0 else 1.6,rise=1.5,fan=fan,field=bool(fan),slope=.82 if a<0 else 1.2)))
out=root/'work'/'tang'/'final'/'joints.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(cases,indent=2),encoding='utf8')
print('PASS',len(cases),'joint configurations',cases[0])
