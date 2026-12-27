"""Offline linkage checks, including extreme parameter combinations and actual timber spans."""
from pathlib import Path
import sys,json,math
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(src/s) for s in ('','stone','rail','qianqing')]
import qing
def near(a,b):assert abs(a-b)<1.e-6,(a,b)
def bounds(m,key):
    ids={i for f in m.groups[key] for i in f}
    return [(min(v),max(v)) for v in zip(*(m.points[i] for i in ids))]
def check(p,label):
    parts,d,g,r=qing.qbuild(p)
    k=g.scale
    m=dict(parts)
    new=g.o
    assert all(math.isfinite(a) for _,part in parts for pt in part.points for a in pt)
    assert len(r.sets)==len({tuple(round(t,5) for t in s[0]) for s in r.sets})==d['qing_planned_sets']
    assert sum(s[1]=='corner' for s in r.sets)==4
    assert len(r.angles)==4
    assert all(b>a for a,b in zip(r.stations,r.stations[1:]))
    assert all(b>a for a,b in zip(r.levels,r.levels[1:]))
    for i in range(1,6):near(r.height(r.stations[i])-.495,r.y_purlin(i))
    tie=bounds(m['brackets'],'tie')[1]
    plate=bounds(m['brackets'],'plate')[1]
    near(tie[0],d['qing_tie_bottom_m'])
    near(tie[1],plate[0])
    near(plate[1],bounds(m['brackets'],'seat_pillar')[1][0])
    near(plate[1]+d['qing_set_h_m'],(g.base+r.y_purlin(1)-.164)*k)
    near(d['qing_post_d_m'],.006*p['kou'])
    near(d['qing_crown_m'],max(y for x,y,z in m['tiles'].points))
    if p['scheme']!=3:
        near(d['qing_set_h_m'],p['setkou']*.001*p['kou'])
        near(d['qing_width_m'],sum(g.intervals)*.011*p['kou'])
        near(d['qing_depth_m'],sum(g.ends)*.011*p['kou'])
        for pt,kind,h,pitch in r.sets:near(pitch*k,.011*p['kou'])
        for idx in range(len(g.X)-1):near((g.X[idx+1]-g.X[idx])*k,g.intervals[idx]*.011*p['kou'])
        if p['frontage']!=4:near(bounds(m['enclosure'],'header')[1][1],tie[0])
        if p['frontage']==3:assert d['fit_door_bays']==(len(g.X)-1)*(2 if p['backside']==1 else 1)
        if r.gable:
            # A retracted gable can put the upper bearing OUTSIDE the previous
            # lower bent. Its transverse support must reach both edges.
            t=m['frame']
            ext=(g.A-g.o['inset']-.192)*k
            if 'transfer_tie' in t.groups:
                lo,hi=bounds(t,'transfer_tie')[0]
                assert lo<=-ext and hi>=ext
        else:assert len(m['timber'].groups['upper_hip'])==4*(32*8+2)
        if r.pavilion:
            near(d['qing_width_m'],d['qing_depth_m'])
            near(bounds(m['frame'],'apex_cap')[1][0],bounds(m['frame'],'apex_post')[1][1])
        else:
            assert d['qing_ridge_len_m']>0.
            near(bounds(m['frame'],'ridge_purlin')[1][1],(g.base+r.y_purlin(5)+.164)*k)
        assert len(r.fit['panels'])>0
    print('PASS',label,d['qing_form'],d['qing_bays'],len(r.sets),flush=True)
    return dict(name=label,**{k:v for k,v in d.items() if k!='qing_contract'})
def main():
    rows=[]
    for sch,form in ((0,1),(0,0),(0,2),(1,0),(1,1),(2,0),(2,1)):
        for alt in range(2):
            p=qing.qdefaults()
            for _,controls in qing.QPARAMS:
                for key,_,value,*args in controls:
                    if type(value) in (float,int) and not isinstance(args[0],tuple):p[key]=args[alt]
            p.update(scheme=sch,form=form,quality=0,frontage=3,flanks=1,backside=1,lights=2)
            rows.append(check(p,'bounds '+str((sch,form,alt))))
    for opt in (dict(),dict(central=7),dict(kou=96.),dict(heightkou=55.),dict(setkou=10.),dict(risegain=1.12),
                dict(scheme=3,kou=1000*qing.U,well=.564/qing.U,openness=88.)):
        rows.append(check(dict(qing.qdefaults(),**opt,quality=0),str(opt)))
    base,wide,large,tall,high,steep,archive=rows[-7:]
    near(wide['qing_width_m']-base['qing_width_m'],.924)
    near(wide['qing_depth_m'],base['qing_depth_m'])
    assert wide['qing_built_sets']==base['qing_built_sets']+2
    near(large['fit_clear_width_m']/base['fit_clear_width_m'],96/84)
    for key in ('qing_tie_bottom_m','qing_seat_m','qing_eave_m','qing_crown_m','fit_clear_height_m'):
        near(tall[key]-base[key],6*.084)
    near(high['qing_crown_m']-base['qing_crown_m'],2*.084)
    near(high['fit_clear_height_m'],base['fit_clear_height_m'])
    near(steep['qing_eave_m'],base['qing_eave_m'])
    assert steep['qing_crown_m']>base['qing_crown_m']
    near(archive['qing_width_m'],91.9/3.3)
    assert archive['qing_built_sets']==84
    (src.parent/'work'/'qing'/'geometry.json').parent.mkdir(parents=True,exist_ok=True)
    (src.parent/'work'/'qing'/'geometry.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS ALL',len(rows))
if __name__=='__main__':main()
