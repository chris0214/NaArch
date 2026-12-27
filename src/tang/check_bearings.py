"""Check the actual production seats and study samples with plain Python."""
import math,json,sys,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src'/'tang')]
import tang as T
from check_joinery import vertical
from check_wood import closed,near

def local(o,k):
    l=T.Layout(o)
    m=T.timber_study(l,k)
    closed(m)
    x=l.x[l.n//2+1]
    origin=(x,l.base,{36:l.D,37:l.D+47.,38:l.D*.5}[k])
    sample=vertical(m,origin)
    rays=0
    def section(dx,dz):
        nonlocal rays
        rays+=1
        return sample(dx,dz)
    for i in range(-13,14):
        for j in range(-13,14):
            section((i+.031)*(.54 if k==37 else .72),(j+.152)*(.53 if k==37 else .98))
    if k==36:
        assert m.timber.heads==1
        a,b=section(.11,.082)
        assert (a[-1],b[-1])==('chong','sichuan')
        near(a[1],32.+o['beamseat'])
        near(a[1],b[0])
        for station in (-32,27):
            a,b=section(.09,station+.011)
            near(a[1],b[0])
        c,d=section(.071,47.113)
        near(c[1],47.+o['silverh'])
        near(d[0]-c[1],o['fit']*.5)
    if k==37:
        assert m.timber.scarfs==1
        a,b=section(.011,0.)
        assert a[-1]=='timu' and b[-1]=='eavepurlin'
        near(a[1],b[0])
        near(b[1],95.)
        _,i,j,_=next(r for r in m.timber.members if r[0]=='eavepurlin')
        near(max(p[0] for p in m.points[i:j])-x,o['purlink']*.5)
        for dx in (-4.5,-1.,0.,1.,4.5):
            for dz in (-3.11,-1.591,.317,2.11,3.4):
                section(dx+.032,dz)
    if k==38:
        assert m.timber.stands==1
        root,foot,post,cap,beam=section(.049,.073)
        assert [s[-1] for s in (root,foot,post,cap,beam)]==['caofu','tuofeng','shortpost','sandou','sichuan']
        near(root[1],foot[0]);near(cap[1],beam[0])
        near(post[0]-foot[1],o['fit']*.5)
        near(cap[0]-post[1],o['fit']*.5)
        _,a,b,c,_=section(4.75,.301)
        near(a[1],b[0]);near(b[1],c[0])
        near(b[0]-post[0],o['stubdepth']);near(post[1]-b[1],o['stubdepth'])
    return dict(model=int(l.fo),view=k,bays=l.n,sections=rays,members=len(m.timber.members))

def matrix():
    data=[]
    rng=random.Random(857782)
    for j in range(24):
        def value(a,b):return (a if j==1 else b if j==2 else rng.uniform(a,b))
        for k in (36,37,38):
            o=dict(T.defaults(),model=int(k==38))
            if j:
                o.update(quality=j%3,fit=.01*rng.randint(0,45) if j>2 else (0. if j==1 else .45),
                         nbays=j%5,rise=value(0.,1.5),edge=value(.8,1.25),wide=value(.8,1.25),
                         slope=value(.82,1.2),deep=value(.85,1.2),ease=value(0.,.52),
                         beamseat=value(6.,9.),stubdepth=value(1.5,4.),purlink=value(5.,10.),
                         shoulder=value(0.,1.32),silverh=value(1.6,3.2))
            try:data.append(local(o,k))
            except Exception:
                print('FAILED',j,k,o)
                raise
    return data

def installed(fo):
    o=dict(T.defaults(),model=fo,ceiling=False)
    l=T.Layout(o)
    x=l.x[l.n//2+1]
    m=T.roof.Mesh()
    w=T.Timber(m,l)
    if not fo:T.bracket_sets(m,l,0)
    T.frame(m,l)
    # Probe registered solids installed beside the joint. Tubes and unregistered
    # envelope details are checked separately by the plan/regression suite.
    targets=([(x,l.D),(x,l.D+47.),(x,l.D*.5),(l.A+47.,l.D+47.)] if not fo
             else [(x,l.D*f) for f in (.5,.75,.25)])
    allparts=w.members
    rows=[]
    for xx,z in targets:
        w.members=[r for r in allparts if any(abs(X-xx)<130. and abs(Z-z)<100. for X,Y,Z in m.points[r[1]:r[2]])
                   or r[0] in ('caofu','sichuan','pingliang','jiaobei','eavepurlin','sidepurlin','innerbeam')]
        ray=vertical(m,(xx,l.base,z),subset=True)
        for i in range(-18,19):
            for j in range(-32,33):
                ray(i*.68+.041,j*.96+.061)
        rows.append(dict(x=xx,z=z,sections=37*65))
    w.members=allparts
    if fo:
        assert w.stands==32
        for name,a,b,meta in allparts:
            if name=='caofu':
                p=[q[1]-l.base for q in m.points[a:b] if abs(q[2])<=l.z[-2]+1.]
                if not p:continue
                assert min(p)>=124.-1.e-6
        # A section between the two inner supports measures the central clear
        # zone directly, even if the beam has no polygon vertices at midspan.
        r=vertical(m,(x,l.base,0.),subset=True)(.11,.23)
        ends={c:(a,b) for a,b,c in r}
        near(ends['caofu'][0],124.)
        near(ends['mingfu'][1],121.)
    else:
        assert w.heads==4 and w.scarfs==8
        for name,a,b,d in allparts:
            if name=='sichuan':
                zs=[q[2] for q in m.points[a:b]]
                near(min(zs),-l.D-54.);near(max(zs),l.D+54.)
    return dict(model=fo,heads=w.heads,splices=w.scarfs,stands=w.stands,stations=rows)

def extremes():
    from itertools import product
    reports=[]
    for j,(nb,ss,dd,ee) in enumerate(product([1,2,3,4],[.82,1.2],[.85,1.2],[.8,1.25])):
        o=dict(T.defaults(),model=1,nbays=nb,deep=dd,slope=ss,edge=ee,wide=1.25,quality=j%3,
               shoulder=1.32 if j%2 else 0.,ease=[0.,.24,.52][j%3],fit=[0.,.12,.45][j%3])
        l=T.Layout(o)
        m=T.roof.Mesh()
        w=T.Timber(m,l)
        for x in l.x[1:-1]:T.truss(m,l,x)
        closed(m)
        reports.append(dict(bays=l.n,slope=ss,depth=dd,side=ee,stands=w.stands))
    return reports

if __name__=='__main__':
    study=matrix()
    halls=[installed(i) for i in (0,1)]
    ext=extremes()
    out=ROOT/'work'/'tang'/'final'/'seats.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(local=study,halls=halls,extremes=ext),indent=2),encoding='utf8')
    print('PASS',len(study),sum(m['sections'] for m in study),'installed',
          sum(c['sections'] for h in halls for c in h['stations']),'upper frames',len(ext))
