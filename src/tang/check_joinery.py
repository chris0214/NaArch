"""Probe the actual cut faces. All tests run in plain Python, in local fen."""
import json,math,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'src'),str(root/'src'/'tang')]
import tang as T
from check_wood import closed,near
from tang_joinery import spigot,peg_data

def vertical(m,origin,subset=False):
    # Index non-vertical triangles by their 2D bounding boxes, then intersect
    # a plumb line. This also detects a cap left across the mouth of a bore.
    pts=[T.sub(p,origin) for p in m.points]
    pieces=m.timber.members
    lookup={i:k for k,(_,a,b,_) in enumerate(pieces) for i in range(a,b)}
    tris=[]
    for group in m.groups.values():
        for f in group:
            if subset and f[0] not in lookup:continue
            ident=lookup[f[0]]
            assert all(lookup[i]==ident for i in f)
            x,y,z=pts[f[0]]
            for i in range(2,len(f)):
                u,v,w=T.sub(pts[f[i-1]],pts[f[0]])
                a,b,c=T.sub(pts[f[i]],pts[f[0]])
                d=u*c-a*w
                if abs(d)<1.e-10:continue
                tris.append((x+min(0,u,a),x+max(0,u,a),z+min(0,w,c),z+max(0,w,c),
                             x,y,z,c/d,-a/d,-w/d,u/d,v,b,ident))
    def section(x,z):
        hits={}
        for x0,x1,z0,z1,X,Y,Z,r,s,t,u,A,B,key in tris:
            if x<x0 or x>x1 or z<z0 or z>z1:continue
            dx,dz=x-X,z-Z
            i,j=dx*r+dz*s,dx*t+dz*u
            if min(i,j,1.-i-j)<-1.e-7:continue
            hits.setdefault(key,set()).add(round(Y+A*i+B*j,6))
        intervals=[]
        for k,yy in hits.items():
            heights=sorted(yy)
            role=pieces[k][0]
            assert len(yy)%2==0,('open',role,x,z,heights)
            intervals.extend((a,b,role) for a,b in zip(heights[::2],heights[1::2]))
        intervals.sort()
        for left,right in zip(intervals,intervals[1:]):
            assert left[1]<=right[0]+2.e-5,('clash',x,z,left,right)
        return intervals
    return section

def probe(o,k):
    l=T.Layout(o)
    m=T.timber_study(l,k)
    closed(m)
    home=l.center(l.x[l.n//2+1],l.D) if k in (25,28) else l.center(l.A,l.D)
    ray=vertical(m,home)
    count=0
    def check(x,z):
        nonlocal count
        count+=1
        return ray(x,z)
    if k in (22,23,24,26):
        mid=47 if k==24 else 0
        for i in range(-9,10):
            for j in range(-9,10):
                check(mid+i*1.393+.149,mid+j*1.473-.237)
        stack=check(mid+.13,mid+.19)
        if k in (22,23,26):
            timber=[(a,b) for a,b,r in stack if r in ('huagong','diagonal','cornercross')]
            assert len(timber)==(6 if k==26 else 3),stack
            for i in range(0,len(timber),3):
                a,b,c=timber[i:i+3]
                near(a[1],b[0])
                near(b[1],c[0])
                near(a[1]-a[0],(21. if not l.fo and k!=23 and i==0 else 15.)*o['lapshare'])
        if k==24:
            assert len(stack)==4,stack
            for i,(a,b) in enumerate(zip(stack,stack[1:])):
                if i or not l.fo or l.eaves.grade*47.16>=21.:near(a[1],b[0])
    if k==25:
        r,h=spigot(l)
        g=o['fit']*.5
        for i in range(16):
            a=i*math.pi/8+.037
            for q in (.52,.96,1.12,1.4):
                check(max(r,.5)*math.cos(a)*q,max(r,.5)*math.sin(a)*q)
        post,block=check(.053,-.042)
        near(post[1],h)
        near(block[0],h+g if h else 0.)
        edge=check(r+g+.3,.013)
        near(edge[0][1],0.)
        near(edge[1][0],0.)
    if k==28:
        w,d,h=peg_data()
        assert m.timber.pins==2
        g=o['fit']*.5
        for s in (-1,1):
            x=s*(35.-6.7)
            arm,dowel,block=check(x+.13,l.J+.23)
            near(arm[1],68.-h-g)
            near(dowel[0],68.-h)
            near(dowel[1],68.+h)
            near(block[0],68.+h+g)
            for i in range(-8,9):
                for j in range(-7,8):check(x+i*.142+.034,l.J+j*.173-.047)
    if k==27:
        slope=l.eaves.grade
        H=min(120.,l.top(l.D)-l.base-22.)
        key=o['tailkey']
        gap=o['fit']*.5
        for j,h in enumerate((75.,90.,105.)):
            end=13.5-(H-h)/slope
            stack=check(end+.031,end-.09)
            near(stack[-2][1],H+key)
            near(stack[-1][0],H+key+gap if key else H)
            # The side shoulders touch and the key ends below a solid roof.
            stack=check(end+2.51,end-2.46)
            near(stack[-2][1],H)
            near(stack[-1][0],H)
            for a in range(-8,9):
                for b in range(-6,7):check(end+a*.72+.045,end+b*.82-.093)
    return count

def assemblies(o):
    # Check every physical corner, retaining the adjacent arms, ties, blocks,
    # angular levers and rear beam. Skip independent, non-timber decorations.
    l=T.Layout(o)
    stock=T.roof.Mesh()
    wood=T.Timber(stock,l)
    T.bracket_sets(stock,l,0)
    allpieces=list(wood.members)
    shell=T.roof.Mesh()
    T.Timber(shell,l)
    T.columns(shell,l)
    available=set(shell.points)|set(stock.points)
    for k in range(22,29):
        study=T.timber_study(l,k)
        assert set(study.points)<=available,(k,len(set(study.points)-available))
        lifted=T.timber_study(T.Layout(dict(o,jointlift=24.)),k)
        assert study.groups==lifted.groups
        moves=[T.sub(b,a) for a,b in zip(study.points,lifted.points)]
        assert all(x==z==0 and y>=0. for x,y,z in moves)
        assert max(y for x,y,z in moves)>=24.-1.e-6
    count=0
    stations=[(0,0),(47,47),(47,0),(0,47)]
    if l.fo:stations+=[(94,94),(94,0),(0,94),(-13,-13)]
    else:stations+=[(-57,0),(0,-32)]
    for sx,sz in ((1,1),(1,-1),(-1,1),(-1,-1)):
        p=l.center(sx*l.A,sz*l.D)
        wood.members=[m for m in allpieces if any(abs(x-p[0])<125 and abs(z-p[2])<125
                                for x,y,z in stock.points[m[1]:m[2]])]
        ray=vertical(stock,p,subset=True)
        for u,v in stations:
            for x in (-5.31,-3.81,-.214,.12,2.06,4.02,5.34):
                for z in (-5.43,-4.03,-2.31,.38,2.32,3.97,5.129):
                    try:ray((u+x)*sx,(v+z)*sz)
                    except AssertionError:
                        print('Failed around',p,(u,v))
                        raise
                    count+=1
    return count
def main():
    studies=rays=assembled=0
    configs=[]
    for f in (0,1):
        for q,r,g,a,p,n,s in [(1,.24,.1,1.,1/3,0,0.),(0,0.,0.,.94,.26,2,8.),
                        (2,.52,.45,1.06,.39,4,30.),(1,.1,.04,.975,.34,3,19.)]:
            o=dict(T.defaults(),model=f,quality=q,ease=r,fit=g,anggrade=a,lapshare=p,
                   nbays=n,fenmm=s,deep=.85 if q==0 else 1.2 if q==2 else 1.,
                   spigot=0. if n==3 else 1.35 if q==2 else 1.,
                   tailkey=0. if n==3 else 5. if q==2 else 3.2)
            for k in (22,23,24,25,26,27 if f else 28):
                rays+=probe(o,k)
                studies+=1
            configs.append(dict(model=f,quality=q,bays=T.Layout(o).n,fit=g,lapshare=p,anggrade=a))
            print('PASS',configs[-1],flush=True)
        assembled+=assemblies(dict(T.defaults(),model=f))
    report=dict(studies=studies,sections=rays,assembled_sections=assembled,settings=configs)
    out=root/'work'/'tang'/'final'/'joinery.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding='utf8')
    print('PASS',studies,'closed studies,',rays,'vertical sections,',assembled,'installed sections.')
if __name__=='__main__':main()
