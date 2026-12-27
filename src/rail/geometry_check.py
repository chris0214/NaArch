"""Offline geometric checks against NaRoof terrace output. Uses no Houdini session."""
import sys,math,json,gc
from pathlib import Path
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parent
sys.path[:0]=[str(src),str(src.parent)]
import roof
from seams import surface
from panels import Rail
from layout import defaults,platform,Layout,station,pt,Y,dot,ma

def check_platform(kind,side,access):
    opts=dict(roof.defaults(),assembly=5,roof=kind,sides=side,access=access,
              apron=1.1,radius=2.95,deepbays=2,tread=.385,staircount=7)
    r=roof.Roof(opts)
    podium=roof.Pavilion(r,roof.Joinery(r))
    mesh=r.build()
    def points(name):
        keys={j for face in mesh.groups.get(name,[]) for j in face}
        return [mesh.points[j] for j in keys]
    data=(r.n,r.floor_y,points('floor_bed'),points('stair'),r.entries,r.risers)
    H,edges=platform(data)
    plan=Layout(dict(defaults(),mode=6),info=data)
    assert H==opts['podiumheight']
    assert plan.gates==plan.flight_count==len(podium.gates)
    assert len(plan.drums)==plan.gates*2
    assert len(plan.posts)-len(plan.spans)==plan.gates
    for face,d,offset,width in podium.gates:
        t,n,edge,(x,w,step,count)=edges[face.i]
        assert abs(x-offset)<1e-6 and abs(w-width)<1e-6
        assert abs(step-opts['tread'])<1e-6 and count==opts['staircount']
        assert abs(edge-(d+opts['apron']))<1e-6
        for sign in (1.,-1.):
            base=pt((0.,0.,0.),t,x+sign*(w+min(.215,.144*w))*.5,n,edge)
            start=pt(base,Y,H,n,-plan.o['margin'])
            foot=pt(base,Y,H/count,n,step*count-.038)
            assert station(start) in plan.posts and station(foot) in plan.drums
    return len(plan.posts)

def check_opening():
    for width in (3.1,4.56,9.):
        o=dict(defaults(),mode=2,runlength=width,opening=1.57,gates=1,detail=1)
        rail=Rail(o)
        m=rail.build()
        # Only points on the front edge, excluding the back run through X=0.
        gap=2*min(abs(x) for x,y,z in m.points if z>o['returnlen']*.5-.21)
        assert gap>=o['opening']-.001,(gap,width)
        if width==3.1: assert not rail.drum_total
        else: assert rail.drum_total==2
        print('Opening',width,'clear',round(gap,5),'terminals',rail.drum_total)
def main():
    counts=[]
    for shape in range(5):
        for access in range(4): counts.append(check_platform(min(2,shape),max(0,shape-2),access))
    print('NaRoof edge / opening / toe matches',len(counts),flush=True)
    check_opening()
    for i,extra in enumerate([{},dict(mode=1,turnangle=-42.,head=1,panel=2),
                  dict(mode=4,risers=11,tread=.39,riser=.145),dict(mode=2,gates=3,detail=1),
                  dict(mode=3,ngon=2,gates=0,detail=0),
                  dict(height=.64,mode=4,risers=2,riser=.21,tread=.23,opening=.86),
                  dict(height=1.38,postwidth=.315,mode=1,returnlen=.78,relief=30.)]):
        g=Rail(dict(defaults(),**extra)).build()
        assert all(all(math.isfinite(v) for v in p) for p in g.points)
        print('surface',i,'minimum polygon area',surface(g),flush=True)
        del g
        gc.collect()
    print('PASS',flush=True)
if __name__=='__main__': main()
