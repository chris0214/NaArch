"""Probe the assembled members in fen, including socket depths and key positions."""
import sys,math,json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src'/'tang')]
import tang as T
from check_joinery import vertical
from check_wood import closed,near

def inspect(o,k):
    l=T.Layout(o)
    m=T.frame_study(l,k)
    closed(m)
    x=l.x[l.n//2+1]
    d=l.D
    z=d/(4 if l.fo else 2)
    high=l.top(z)-16.-l.base
    home=(x,l.base,0.)
    section=vertical(m,home)
    counts=Counter(name for name,a,b,data in m.timber.members)
    rays=0
    def ray(a,b):
        nonlocal rays
        rays+=1
        return section(a,b)
    def grid(cx,cz,sx,sz):
        for i in range(-8,9):
            for j in range(-8,9):
                ray(cx+(i+.1732)*sx,cz+(j-.1337)*sz)
    if k==29:
        grid(0,d+47,.49,.83)
        stack=ray(.11,d+47.51)
        near(stack[0][1],47.+o['silverh'])
        near(stack[1][0]-stack[0][1],.5*o['fit'])
        near(ray(3.34,d+47.11)[0][1],47.)
    if k==30:
        grid(-2*x+14.+.5*o['mantislen'],d,.92,.71)
        assert counts['fang']==2
        key=[p[0] for p in m.points[m.timber.members[0][1]:m.timber.members[0][2]]]
        near(max(key),-x+14.+o['mantislen'])
    if k==31:
        assert counts['zuoxie']==counts['chashou']==2
        grid(0,0.,.7,1.43)
        for s in (-1,1):
            foot=s*(z-24.)
            grid(0,foot,.77,1.36)
            bed=high-max(1.6,1.72*o['shoulder'])
            stack=ray(.18,foot+.05)
            assert stack[-1][-1]=='chashou'
            near(stack[-1][0],round(bed-o['footin'],6))
            near(stack[0][1],round(bed-o['footin']-.5*o['fit'],6))
            assert ray(.11,foot+s*4.91)[-1][-1]=='zuoxie'
    if k in (32,33):
        assert counts['tie']==2
        cx=0 if k==32 else l.A-x
        grid(cx,d,1.78,1.747)
        for dx,dz in [(-1.,0.),(1.,0.) if k==32 else (0.,-1.)]:
            stack=ray(cx+dx*l.r*.74+.031,d+dz*l.r*.74+.041)
            assert [name for a,b,name in stack]==['pillar','tie','pillar'],stack
            near(stack[1][1]-stack[1][0],20.)
    if k in (34,35):
        assert counts['anxie']==(4 if k==34 else 6)
        for name,a,b,meta in m.timber.members:
            if name!='anxie':continue
            u,_,v=T.sub(meta['origin'],home)
            grid(u,v,.19,.42)
            stack=ray(u+.034,v-.14)
            i=next(i for i,row in enumerate(stack) if row[2]=='anxie')
            near(round(stack[i][0]-stack[i-1][1],5),round(o['fit']*.5,5))
            near(round(stack[i+1][0]-stack[i][1],5),round(o['fit']*.5,5))
    return rays
def run():
    report=[]
    for f in (0,1):
        for n,q,e,g,s,j,depth in ((0,1,.24,.1,1.,1.,1.),(1,0,0.,0.,.82,0.,1.2),(4,2,.52,.45,1.2,1.32,.85),
                                 (2,2,.4,.12,.82,1.32,.85),(3,1,.06,.26,1.2,0.,1.2)):
            o=dict(T.defaults(),model=f,nbays=n,quality=q,ease=e,fit=g,deep=depth,slope=s,
                   shoulder=j,lanin=(2.5 if q==0 else 6.5 if n else 4.),
                   footin=8. if q==2 else 3. if q==0 else 5.8,
                   pegsize=1.25 if q==2 else .72 if q==0 else 1.,
                   mantislen=12. if q==2 else 7. if q==0 else 9.,
                   silverh=3.2 if q==2 else 1.6 if q==0 else 2.35,
                   batter=4. if n else 1.5,rise=1.5 if n else 1.)
            for k in ((29,30,31,32,33,34,35) if not f else (31,32,33)):
                try:rays=inspect(o,k)
                except Exception:
                    print('FAIL',f,n,k,flush=True)
                    raise
                report.append(dict(model=f,bays=T.Layout(o).n,view=k,sections=rays))
    print('PASS',len(report),sum(r['sections'] for r in report))
    return report

def varied():
    # Between the control limits, vary pitch and span independently.
    import random
    rng=random.Random(781857)
    report=[]
    ranges=[('ease',0,.52),('deep',.85,1.2),('tall',.85,1.25),('rise',0.,1.5),('slope',.82,1.2),('batter',0.,4.),('shoulder',0.,1.32),('lanin',2.5,6.5),('footin',3.,8.),('mantislen',7.,12.),('silverh',1.6,3.2),('pegsize',.72,1.25)]
    for i in range(20):
        f=i%2
        opts=dict(model=f,nbays=rng.randint(0,4),quality=rng.randint(0,2),fit=.01*rng.randint(0,45),
                  **{key:rng.uniform(lo,hi) for key,lo,hi in ranges})
        o=dict(T.defaults(),**opts)
        for k in ([31,32,33] if f else range(29,36)):
            report.append(dict(options=opts,view=k,sections=inspect(o,k)))
    print('VARIED',len(report),sum(r['sections'] for r in report))
    return report

def assembly(f):
    o=dict(T.defaults(),model=f)
    l=T.Layout(o)
    parts,info=T.generate(dict(o,pick=1))
    groups={k:set(m.points) for k,m in parts}
    assert info['tang_feet']==sum(2 for x in l.x[1:-1] if abs(x)<=l.ridge+.001)+(4 if f and l.n>=5 else 0)
    assert info['tang_hidden_wedges']==(0 if f else 10*(l.n-1))
    assert info['tang_silver']==(0 if f else len(l.outer)+4)
    assert info['tang_mantis']==(0 if f else len(l.outer)-4)
    for k in ((29,30,31,32,33,34,35) if not f else (31,32,33)):
        def model(g):return T.generate(dict(o,pick=k,framegap=g))[0][0]
        key,m=model(0.)
        _,lift=model(17.)
        assert lift.groups==m.groups and len(lift.points)==len(m.points)
        for name,a,b,meta in m.timber.members:
            for i in range(a,b):
                p,q=m.points[i],lift.points[i]
                assert math.dist(q,T.ma(p,meta['motion'],17.*l.scale))<1.e-7
                if name=='sichuan' and k==29:
                    # The continuous beam now owns this tip in the frame.
                    # Only the far cut (94 fen back) is local to the study.
                    if p[2]/l.scale>l.D-93.:assert p in groups['frame'],(name,i)
                elif name!='tie':assert p in groups[key],(name,i)
            if name=='tie':
                # The distant end is cropped. Test the true end at the post.
                assert sum(p in groups[key] for p in m.points[a:b])>=(b-a)//2
    return {k:info[k] for k in ('tang_model','tang_feet','tang_hidden_wedges','tang_silver','tang_mantis')}

if __name__=='__main__':
    data=dict(local=run(),varied=varied(),halls=[assembly(f) for f in (0,1)])
    output=ROOT/'work'/'tang'/'final'/'contacts.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(data,indent=2),encoding='utf8')
    print('INSTALLED',data['halls'])
