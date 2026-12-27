"""Calibrate the virtual camera. 20200110 Gate of Heavenly Purity-1.jpg, Balon Greyjoy, CC0.
Image-space alignment, not a surveyed 3D control network. The upper image features
also informed the model. The museum's frontal view is checked separately.
"""
from math import sin,cos,sqrt
from survey import Grid, defaults

def project(cam,P):
    # Camera aimed relative to front column row at finished terrace level.
    yaw,el,D,h,v,roll=cam
    x,y,z=P
    u=h+cos(yaw)*x-sin(yaw)*z
    q=sin(yaw)*x+cos(yaw)*z
    w=v+cos(el)*y-sin(el)*q
    k=8000/(D-cos(el)*q-sin(el)*y)
    return (2880+k*(u*cos(roll)+w*sin(roll)),1920+k*(u*sin(roll)-w*cos(roll)))

def landmarks(g):
    o=g.o
    items=[]
    def row(name,P,p,w=1.): items.append((name,P,p,w))
    for i,x in enumerate(g.X):
        row('beam%d'%i,(x,o['clearance'],.16),
           ([1421,1835,2355,3016,3603,4116][i],[1998,2004,2010,2018,2023,2026][i]))
        # The rail and visitors obscure some bases, do not let those dominate.
        row('foot%d'%i,(x,0.,0.),([1412,1842,2356,3019,3602,4121][i],
            [2448,2451,2464,2471,2480,2485][i]),.4)
    for s in (-1,1):
        def pair(name,x,y,z,p,q,w): row(name+str(s),(s*x,y,z),p if s<0 else q,w)
        a=g.A-o['inset']
        pair('ridge',a,o['ridge'],-g.D,(1791,1293),(4152,1235),.67)
        pair('chi',a-.21,o['ridge']+o['chi'],-g.D,(1800,1174),(4145,1102),.47)
        e=o['over']+g.rush
        pair('eave',g.A+e,o['eaves']+o['lift'],e,(1088,1816),(4320,1784),.74)
        pair('stair',g.walk,1.09,o['apron']-.19,(2374,2364),(2834,2379),.55)
        pair('flight',g.axis+g.sidewalk,1.09,o['apron']-.19,(1824,2350),(3442,2399),.52)
        pair('window',g.A-o['lastbay']/2,1.054,.14,(1628,2320),(3855,2381),.55)
    # Three observations constrain the line only in y, not at a particular tile.
    for x,y in ((-8.,1849),(0.,1850),(8.,1853)):
        row('eave_line'+str(x),(x,o['eaves'],o['over']),(None,y),.75)
    return items

def errors(cam,g):
    return [(u-v)*w for _,P,p,w in landmarks(g) for u,v in zip(project(cam,P),p) if v is not None]

def fit(g):
    return solve([.323,.027,77.,-1.85,-5.3,-.007],lambda c:errors(c,g))

def solve(cam,residual):
    def dot(a,b): return sum(x*y for x,y in zip(a,b))
    for _ in range(12):
        r=residual(cam)
        rows=[]
        for i in range(len(cam)):
            di=cam[:]
            di[i]+=1e-6
            rows.append([(q-t)*1e6 for q,t in zip(residual(di),r)])
        J=[[dot(a,b) for b in rows]+[-dot(r,a)] for a in rows]
        for i,row in enumerate(J):
            scale=row[i]
            row[:]=[j/scale for j in row]
            for k,other in enumerate(J):
                if k!=i:
                    other[:]=[a-b*other[i] for a,b in zip(other,row)]
        cam=[v+row[-1] for v,row in zip(cam,J)]
    return cam

def diagnostics():
    g=Grid(defaults())
    c=fit(g)
    results=[]
    for name,P,p,w in landmarks(g):
        q=project(c,P)
        results.append(dict(feature=name,observed=p,model=[round(x,2) for x in q],
                            distance=round(sqrt(sum((x-y)**2 for x,y in zip(p,q) if x is not None)),2)))
    # Independent frontal read-off, 4640px PDF page height, cropped from (900,2460).
    axes=[250,489,773,1117,1404,1644]
    normalized=[(x-axes[0])/(axes[-1]-axes[0]) for x in axes]
    return dict(focal_px=8000,camera=c,fit_landmarks=results,
               rms_px=round(sqrt(sum(t['distance']**2 for t in results[:24])/24),2),
               line_y_px=[t['distance'] for t in results[24:]],
               frontal_axes=axes,frontal_model_offsets_px=[
                  round(((x+g.A)/(2*g.A)-a)*(axes[-1]-axes[0]),2) for x,a in zip(g.X,normalized)])

if __name__=='__main__':
    import json
    print(json.dumps(diagnostics(),indent=2))
