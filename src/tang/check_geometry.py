"""Pure geometry tests. python -B src/tang/check_geometry.py"""
import sys,math,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'src'),str(root/'src'/'tang')]
import tang as T

def close(a,b):
    assert abs(a-b)<.0000001,(a,b)
def test(o):
    l=T.Layout(o)
    assert len(l.outer)==2*(l.n+len(l.z)-1)
    assert len(l.inner)==(2*l.n if l.fo else 0)
    r=T.Canopy(l)
    # Opposite parameterizations meet along all four seams.
    for i in range(4):
        a,b=r.faces[i],r.faces[(i+1)%4]
        for t in T.seq(80):
            close(math.dist(a.edge(r.L*t,1),b.edge(r.L*t,-1)),0.)
    for q in l.purls:
        close(r.faces[0].point((l.S-q)*l.u,0)[1],(l.top(q)+l.bed)*l.u)
    for i,(n,t,d,g) in enumerate(l.lines):
        for v in g:
            x,_,z=T.pt((0,0,0),n,d,t,v)
            k=l.wing(l.dx[1],v,g[-1]+l.J,bool(n[0]))
            close(l.eave+k,l.center(x,z)[1]+l.head)
    # Compare actual frame and bracket vertices to the same raised surface as the tile layer.
    # Include the type-specific offset and the full camber at the queried location.
    parts,meta=T.generate(dict(o,pick=1))
    highs={}
    for key,m in parts[1:]:
        for x,y,z in m.points:
            assert math.isfinite(x+y+z)
        h=max(y/l.scale-l.clearance(x/l.scale,z/l.scale,lifted=True) for x,y,z in m.points)
        assert h<l.bed-.25,(o,key,h)
        highs[key]=round(l.bed-h,3)
    sets,frame=parts[1][1],parts[2][1]
    assert ('ang' in sets.groups)==l.fo and ('rufu' in frame.groups)==l.fo
    assert ('dingfu' in frame.groups)!=l.fo
    if l.fo:
        assert meta['tang_actual_ang']==2*(len(l.outer)+4)
        assert meta['tang_corner_ang']==8 and meta['tang_youang']==4
        assert meta['tang_built_field']==len(l.outer)
    if o['nbays']==0:
        f=l.fo
        assert (meta['tang_outer'],meta['tang_inner'],meta['tang_field'])==((22,14,22) if f else (12,0,0))
        for key,vals in [('front',(11.55,34.02)),('depth',(9.9,17.64)),('dougong',(1.5675,2.457)),
                         ('height',(3.9,4.9875)),('overhang',(2.34,3.738)),('rise',(2.145,4.851))]:
            close(meta['tang_'+key+'_m'],vals[f])
        close(l.top(l.D/2)-l.eave,113. if f else 130*197/347.-10.)
    return dict(model=meta['tang_model'],bays=l.n,parameters={k:v for k,v in o.items() if T.defaults()[k]!=v},
                minimum_cover_margin_fen=highs,hip_samples=324)

def main():
    cases=[]
    for f in range(2):
        cases.append(test(dict(T.defaults(),model=f)))
        for n in range(1,5):
            for sign in (-1,1):
                for s in (.82,1.2):
                    cases.append(test(dict(T.defaults(),model=f,nbays=n,wide=1.+.2*sign,edge=1.+.2*sign,
                       deep=1.-.15*sign,over=1.+.25*sign,slope=s,anggrade=1.+.06*sign,corner=1.6,rise=1.5,inset=125.,
                       fenmm=12.5 if sign==-1 else 25.)))
    out=root/'work'/'tang'/'final'/'geometry.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(cases,indent=2),encoding='utf8')
    print('PASS',len(cases),'plans,',sum(c['hip_samples'] for c in cases),'shared points')
if __name__=='__main__':main()
