"""Geometric regressions for coincident hip guide curves and valid faces. CPython 3."""
import sys,math,gc
sys.dont_write_bytecode=True
from roof import Roof,defaults,sub,dot,cross
def seams(r):
    worst=0.
    for i,face in enumerate(r.faces):
        other=r.faces[(i+1)%len(r.faces)]
        for j in range(101):
            s=min(face.end,other.end)*j/100
            a=face.edge(s,1)
            b=other.edge(s,-1)
            worst=max(worst,math.dist(a,b))
    assert worst<1e-7, (r.kind,r.n,worst)
    return worst
def assembly_check(full,p):
    """Scope 1 plus scope 4 at its reported eave height must reproduce scope 3."""
    upper=Roof(dict(p,assembly=1)).build()
    support=Roof(dict(p,assembly=4))
    lower=support.build()
    assert full.eave_y==support.eave_y and full.floor_y==support.floor_y
    split=len(upper.points)
    assert len(full.m.points)==split+len(lower.points)
    for i,(x,y,z) in enumerate(upper.points):
        assert full.m.points[i]==(x,y+support.eave_y,z), ('upper',i)
    for i,pt in enumerate(lower.points):
        assert full.m.points[split+i]==pt, ('lower',i)
    assert set(full.m.groups)==set(upper.groups)|set(lower.groups)
    for name,polys in full.m.groups.items():
        top=upper.groups.get(name,[])
        bottom=lower.groups.get(name,[])
        assert len(polys)==len(top)+len(bottom) and polys[:len(top)]==top
        for j,face in enumerate(bottom):
            assert polys[len(top)+j]==tuple(index+split for index in face)
    return len(full.m.points)
def surface(m):
    worst=999.
    for key,polys in m.groups.items():
        for f in polys:
            origin=m.points[f[0]]
            normal=[0.,0.,0.]
            prev=sub(m.points[f[1]],origin)
            for i in f[2:]:
                cur=sub(m.points[i],origin)
                xyz=cross(prev,cur)
                normal[0]+=xyz[0]
                normal[1]+=xyz[1]
                normal[2]+=xyz[2]
                prev=cur
            area=math.sqrt(dot(normal,normal))*.5
            if area<1e-12: raise ValueError((key,f,area,origin))
            worst=min(worst,area)
    return worst
if __name__=='__main__':
    for shape in (0,1,2,3,4):
        p=dict(defaults(),roof=min(shape,2),sides=max(0,shape-2))
        r=Roof(p)
        distance=seams(r)
        for variant in (dict(depth=3.,width=6.,inset=3.,radius=1.8,lift=1.5,overhang=.52,flare=.6),
                        dict(depth=11.,width=14.,push=.22,overhang=2.,lift=0.,profile=1),
                        dict(wingrun=1.,wingspan=1.,profile=2,push=0.,overhang=.8,flare=0)):
            distance=max(distance,seams(Roof({**p,**variant})))
        area=surface(r.build())
        matched=assembly_check(r,p)
        print('shape',shape,'max seam error',distance,'minimum area',area,'matched points',matched,flush=True)
        del r
        gc.collect()
