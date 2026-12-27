"""Probe fitted solids by member, at the actual overlap of their projections.
python -B src/tang/check_ends.py
"""
import math,sys,json,itertools
from pathlib import Path
from collections import defaultdict,Counter
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'work'/'tang'/'final'
OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src'/'tang')]
import tang as T
from check_wood import closed,near

def build(o,layers):
    l=T.Layout(o)
    m=T.roof.Mesh()
    w=T.Timber(m,l)
    if 'p' in layers:T.columns(m,l)
    if 's' in layers:T.bracket_sets(m,l,0)
    if 'f' in layers:T.frame(m,l)
    # The older turned and swept pieces carry no carpentry metadata.
    # Include these actual meshes too, by contiguous vertex ranges.
    known={i for _,a,b,d in w.members for i in range(a,b)}
    for key,faces in m.groups.items():
        ids=sorted({i for f in faces if f[0] not in known for i in f})
        if not ids:continue
        assert key in ('diagonalmilk','baoping'),key
        for _,group in itertools.groupby(enumerate(ids),lambda item:item[1]-item[0]):
            q=list(group)
            w.members.append((key,q[0][1],q[-1][1]+1,{'extra':True}))
    assert sum(b-a for _,a,b,_ in w.members)==len(m.points)
    return m,l

def solids(m):
    faces=[[] for _ in m.points]
    for name,group in m.groups.items():
        for f in group:faces[f[0]].append(f)
    for role,i,j,meta in m.timber.members:
        vs=m.points[i:j]
        low=tuple(map(min,zip(*vs)))
        high=tuple(map(max,zip(*vs)))
        yield role,low,high,faces[i:j],meta,i,j

def _triangles(m,piece):
    ts=[]
    pts=m.points
    for polys in piece[3]:
        for f in polys:
            x,y,z=pts[f[0]]
            for j in range(2,len(f)):
                u,v,w=T.sub(pts[f[j-1]],pts[f[0]])
                a,b,c=T.sub(pts[f[j]],pts[f[0]])
                d=u*c-a*w
                if abs(d)<1.e-10:continue
                ts.append((x+min(0,u,a),x+max(0,u,a),z+min(0,w,c),z+max(0,w,c),
                           x,y,z,c/d,-a/d,-w/d,u/d,v,b))
    return ts

def cut(ts,x,z):
    hits=set()
    for x0,x1,z0,z1,X,Y,Z,r,s,t,u,A,B in ts:
        if x<x0 or x>x1 or z<z0 or z>z1:continue
        dx,dz=x-X,z-Z
        i,j=dx*r+dz*s,dx*t+dz*u
        if min(i,j,1.-i-j)<-1.e-9:continue
        hits.add(round(Y+A*i+B*j,6))
    ys=sorted(hits)
    if len(ys)%2:raise ArithmeticError('unpaired face hit',x,z,ys)
    return list(zip(ys[::2],ys[1::2]))

def probes(m,l,steps=3,portion=True,active=None):
    indexed=list(solids(m))
    cache={}
    def section(k,x,z):
        if k not in cache:cache[k]=_triangles(m,indexed[k])
        return cut(cache[k],x,z)
    samples=0
    collisions=Counter()
    worst={}
    todo=[]
    for i,p in enumerate(indexed):
        if portion and (p[2][0]<-.5 or p[2][2]<-.5):continue
        todo.append((p[1][0],i))
    todo.sort()
    for pos,(_,i) in enumerate(todo):
        p=indexed[i]
        for xmin,j in todo[pos+1:]:
            if xmin>=p[2][0]-1.e-5:break
            q=indexed[j]
            if active and not active(p,q):continue
            x0,y0,z0=map(max,p[1],q[1])
            x1,y1,z1=map(min,p[2],q[2])
            if min(x1-x0,y1-y0,z1-z0)<1.e-5:continue
            key='/'.join(sorted((p[0],q[0])))
            depth=0.
            for u in range(steps):
                for v in range(steps):
                    x=x0+(x1-x0)*((u+.486216)/steps)
                    z=z0+(z1-z0)*((v+.512991)/steps)
                    samples+=1
                    for (a,b),(c,d) in itertools.product(section(i,x,z),section(j,x,z)):
                        if min(b,d)-max(a,c)>max(.00005,depth):
                            depth=min(b,d)-max(a,c)
                            hit=(depth,x,z,a-l.base,b-l.base,c-l.base,d-l.base,i,j)
            if depth:
                collisions[key]+=1
                if worst.get(key,[0])[0]<depth:
                    worst[key]=[round(t,3) for t in hit]
    return samples,collisions,worst

def diagnostic(o,layers='sf',steps=3,active=None):
    m,l=build(o,layers)
    rays,clashes,detail=probes(m,l,steps,active=active)
    print('SAMPLES',rays,len(clashes),len(m.timber.members),flush=True)
    for key in sorted(clashes):print(key,clashes[key],*detail[key])
    return m,l,detail

if __name__=='__main__' and '--show' in sys.argv:
    for f in (0,1):
        diagnostic(dict(T.defaults(),model=f,quality=0))

def contacts(m,l):
    # Probe inside the width of each flat and within 0.002 fen of the axis of
    # a round member, so a tangent is not lost on a triangulation boundary.
    ss=list(solids(m))
    traces=[]
    def stack(x,z,*keys):
        x+=.00117
        z+=.00173
        seq=sorted((a-l.base,b-l.base,p[0]) for p in ss
                   if p[1][0]<x<p[2][0] and p[1][2]<z<p[2][2]
                   for a,b in cut(_triangles(m,p),x,z))
        ids=[n for _,_,n in seq]
        i=ids.index(keys[0])
        assert ids[i:i+len(keys)]==list(keys),(x,z,seq,keys)
        chosen=seq[i:i+len(keys)]
        error=max(abs(a[1]-b[0]) for a,b in zip(chosen,chosen[1:]))
        assert error<.001,(x,z,chosen,error)
        traces.append(dict(x=x,z=z,contact=list(keys),max_gap_fen=round(error,7)))
    a,b=l.x[-2],l.z[-2]
    y=l.base
    for s in (-1.,1.):
        if not l.fo:
            mid=min(l.A-84.,l.ridge-23.,max(a+42.,a+(l.ridge-a)*l.o['headpos']))
            stack(s*mid,0.,'endbeam','endhump','enddou','endridge','purlin')
            for j in (-1.,1.):
                stack(s*a,j*b,'sichuan','jiaobei','dingfu')
                stack(s*mid,j*b,'dingfu','endfoot','endprop','endcap','endbeam')
                stack(s*(l.A-57.),j*b,'huagong','sandou','rear','dingfu')
                stack(s*mid,j*l.D*.5,'endbeam','daqian','purlin')
                stack(s*a,j*l.D*.5,'pingliang','daqian','purlin')
        else:
            reach=l.o['injump']
            stack(s*a,0.,'insidehead','mingfu','incap','caofu')
            stack(s*(a-reach),0.,'inarm','indou','inarm','indou','inwing','indou','inling','pingqi')
            x1,x2,x3=T.end_rows(l)[2:5]
            stack(s*x3,0.,'hipfu','endfoot','hipprop','endcap','sidepurlin')
            stack(s*x1,0.,'hipstep','endfoot','hipprop','endcap','sidepurlin')
            stack(s*l.A,1.,'press','presscap','sidepurlin')
            for j in (-1.,1.):
                stack(s*(a-reach),j*(b-reach),'inwing','indou','inling','inling','pingqi')
                stack(s*a,j*b*.5,'sichuan','hipfu')
                if l.n>=5:
                    row=l.x[-3]*s
                    stack(row,j*b,'inside4','inheel','mingfu','innerbeam','incap','caofu','tuofeng')
                    stack(row,j*(b-90.),'inside4','inheel','mingfu')
                    stack(s*l.ridge,j*b*.5,'hipfu','endfoot','hipprop','endcap','taiping','purlin')
                    stack(row+1.,j*l.D,'press','presscap','purlin')
                if l.o['innerfield']:
                    stack(0.,j*(b-reach),'infill','indou','inling','pingqi')
    return traces

def verify(o,default=False):
    m,l=build(o,'psf')
    if default:closed(m)
    counts=Counter(k for k,_,_,_ in m.timber.members)
    views={}
    if default:
        allpts=set(m.points)
        for k in (range(39,44) if l.fo else [44]):
            a=T.timber_study(l,k)
            closed(a)
            assert set(a.points)<=allpts,k
            b=T.timber_study(T.Layout(dict(o,framegap=11.)),k)
            assert a.groups==b.groups
            for _,i,j,meta in a.timber.members:
                for p,q in zip(a.points[i:j],b.points[i:j]):
                    assert math.dist(T.ma(p,meta['motion'],11.),q)<1.e-7
            views[k]=len(a.timber.members)
    if l.fo:
        assert counts['hipfu']==6 and counts['taiping']==(2 if l.n>3 else 0)
        assert counts['indiagonal']==16 and counts['inside4']==2*(l.n-3)
        assert counts['infill']==(3*len(l.inner) if o['innerfield'] else 0)
        assert bool(counts['coffers'])==o['ceiling']
    else:assert counts['dingfu']==4 and counts['endbeam']==2
    traces=contacts(m,l)
    rays,clashes,detail=probes(m,l,6 if default else 4,portion=False)
    print('END',int(l.fo),l.n,rays,len(traces),dict(clashes),detail,flush=True)
    return dict(model=int(l.fo),bays=l.n,parameters={k:v for k,v in o.items() if v!=T.defaults()[k]},
                members=len(m.timber.members),whole_hall=True,closed_mesh_checked=default,
                views=views,stacks=traces,pair_sections=rays,overlaps=detail)

if __name__=='__main__' and '--show' not in sys.argv:
    cases=[{},dict(nbays=1,quality=0,deep=.85,edge=.8,wide=.8,shoulder=0.,slope=.82,fit=0.,rise=0.,injump=70.,inset=125.,headpos=.66,ease=0.),
           dict(nbays=2,quality=0,deep=1.2,edge=.8,wide=1.25,shoulder=1.32,slope=1.2,fit=.45,rise=1.5,injump=59.,headpos=.32,ease=.52),
           dict(nbays=3,quality=0,deep=.85,edge=1.25,wide=.8,shoulder=1.32,slope=.82,fit=.45,rise=1.5,injump=70.,inset=32.,headpos=.66,ease=.52),
           dict(quality=0,deep=.91,edge=1.,wide=1.13,anggrade=1.06,nbays=1,rise=1.5,fit=.35,shoulder=.7,injump=64.5,field=False,innerfield=False),
           dict(quality=0,rise=1.5,deep=1.2,edge=1.25,anggrade=.94,nbays=4,fit=.45,shoulder=1.2,hiplap=9.,injump=69.85),
           dict(quality=0,rise=.5,deep=.85,edge=.8,anggrade=.94,nbays=2,fit=.45,shoulder=1.32,hiplap=9.,injump=69.85,wide=.8,slope=1.2),
           dict(quality=2,nbays=2,edge=.85,deep=.95,wide=.89,ceiling=False,hiplap=5.,headpos=.39)]
    rows=[]
    for i,c in enumerate(cases):
        for f in (0,1):
            opts=dict(T.defaults(),model=f,**c)
            try:rows.append(verify(opts,not i))
            except Exception:
                print('FAILED',i,f,c,flush=True)
                raise
    assert not any(r['overlaps'] for r in rows)
    (OUT/'ends.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    print('PASS',len(rows),sum(r['pair_sections'] for r in rows),sum(len(r['stacks']) for r in rows))
