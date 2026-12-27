"""Run with python -B. No external Python libraries.
Separation checks over the *actual* exported shaft vertices, not just the foot stations.
A strictly separating plane bounds all triangles in both shafts, including their end caps.
"""
from pathlib import Path
import sys, math, json
from collections import defaultdict, Counter
sys.dont_write_bytecode=True
src=Path(__file__).resolve().parents[1]
out=src.parent/'work'/'qianqing'
out.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(src/p) for p in ('','rail','stone','qianqing')]
import study,projection

# x is local eave tangent, z points out. Each pair may need a different separating plane.
def flat(p,i):
    x,_,z=p
    return ((x,z),(-z,x),(-x,-z),(z,-x))[i]

def separation(shafts):
    checks={}
    for (i,kind),items in shafts.items():
        gaps=[]
        for (a,sa),(b,sb) in zip(items,items[1:]):
            slopes=[0.,sa,sb,(sa+sb)/2]
            margin=max((min(x-v*z for x,z in b)-max(x-v*z for x,z in a))/math.hypot(1.,v)
                       for v in slopes)
            gaps.append(margin)
        if not gaps: continue
        assert min(gaps)>0.,(i,kind,min(gaps))
        checks[kind+str(i)]=dict(pairs=len(gaps),lower_bound_mm=round(1000*min(gaps),3))
    return checks

def shaft_groups(r,meshes=None):
    shafts=defaultdict(list)
    for i,kind,j,path in r.paths:
        line=[flat(p,i) for p in path]
        slope=(line[-1][0]-line[0][0])/(line[-1][1]-line[0][1])
        if meshes is None:
            radius=dict(fly=math.hypot(.067,.068),rafter=.079,upper=.077)[kind]
            # Circumscribing square covers each ring, irrespective of orientation.
            hull=[(x+dx*radius,z+dz*radius) for x,z in line for dx in (-1,1) for dz in (-1,1)]
        else:
            points=next(meshes[kind])
            hull=[flat(p,i) for p in points]
            n=dict(fly=8,rafter=12 if r.fine else 9,upper=10)[kind]
            assert len(points)==len(path)*n
            for k in (0,len(path)-1):
                c=[sum(t)/n for t in zip(*points[k*n:(k+1)*n])]
                t=path[k]
                assert math.dist(c,(t[0],t[1]+r.grid.base,t[2]))<.00002
        shafts[i,kind].append((hull,slope))
    if meshes is not None: assert all(next(q,None) is None for q in meshes.values())
    return shafts

def check_east_treads(points,ids,r):
    # East stair only. Independent of the control points fed to projection.fit.
    # Read the top front edge of each stone from the exported OBJ. Sample at
    # visible x positions, rather than at the centres hidden behind people.
    pts=[points[i] for i in ids if points[i][0]>0]
    g=r.grid
    camera=projection.fit(g)
    observations=[(3220,2521),(3080,2556),(3060,2577),(3060,2601),(3060,2626),
                  (3075,2649),(3090,2671),(3100,2697),(3100,2724),(3100,2750),(3100,2777)]
    assert len(observations)==g.o['wings']
    rows=[]
    for j,(u,v) in enumerate(observations):
        top=g.base*(1-j/len(observations))
        rim=[p for p in pts if abs(p[1]-top)<1e-5]
        z=max(p[2] for p in rim)
        xs=[p[0] for p in rim if abs(p[2]-z)<1e-5]
        a,b=[projection.project(camera,(x,top-g.base,z-g.D)) for x in (min(xs),max(xs))]
        assert a[0]<=u<=b[0]
        y=a[1]+(b[1]-a[1])*(u-a[0])/(b[0]-a[0])
        rows.append(dict(step_from_top=j+1,read_off_px=[u,v],model_y_px=round(y,2),
                         difference_y_px=round(y-v,2)))
    return dict(image_size=[5760,3840],method='visual approximations, not fitted camera landmarks',
                east_treads=rows)

def inspect_assembly(g,r):
    # Fig.492 read after CCW rotation of NDL 1058875, canvas 35, native
    # 3922x2593. Rotated crop (513,644,1620,1120) displayed 1690px wide.
    xs=[389,543,723,943,1122,1276]
    zs=[802,740,472,410]
    def relative(obs,actual):
        return [round(obs[0]+(p-actual[0])*(obs[-1]-obs[0])/(actual[-1]-actual[0])-q,2)
                for p,q in zip(actual,obs)]
    xerr=relative(xs,g.X)
    zerr=relative(zs,g.Z)
    assert len(g.posts)==18 and (2,1) not in g.posts and (3,1) not in g.posts
    assert g.door_z==g.Z[2]
    assert len(r.angles)==4
    for sx,sz,old,young,seat,profile in r.angles:
        assert abs(seat[0]*sx-(g.A-g.o['aisle']))<1e-7
        assert abs(seat[2]*sz-g.Z[1])<1e-7
        for p,rush in ((old,g.rush*2/3),(young,g.rush)):
            assert abs(sx*p[0]-g.A-r.E-rush)<1e-7 and abs(sz*p[2]-g.D-r.E-rush)<1e-7
        assert profile[0]<profile[1]<=seat[1]-.164 and profile[3]>profile[2]>=seat[1]+.164
        assert abs(profile[0]-r.gold_bed())<1e-7
    return dict(plan_x_residual_px=xerr,plan_z_residual_px=zerr,post_count=len(g.posts),
                corner_pairs=len(r.angles),gold_contact_m=[round((v+g.base if i==1 else v)*g.scale,5)
                            for i,v in enumerate(seat)],tail_opening_m=(profile[2]-profile[1])*g.scale)

def check_ridge_photo(points,ids,r):
    # Top-ring centres from exported castings, in the original 5760px frame.
    # These rough image measurements were used to adjust the inward bend.
    g=r.grid
    camera=projection.fit(g)
    pairs=[]
    for sign,peaks in ((-1,[(1796,1171),(1864,1174)]),(1,[(4177,1107),(4079,1106)])):
        items=[]
        for part,(u,v) in zip(('chi_hilt','chi_tail'),peaks):
            pts=[points[i] for i in ids[part] if sign*points[i][0]>0]
            top=max(q[1] for q in pts)
            rim=[q for q in pts if q[1]>top-.0001]
            x,y,z=(sum(t)/len(t) for t in zip(*rim))
            a,b=projection.project(camera,(x,y-g.base,z-g.D))
            items.append(dict(part=part,observed_px=[u,v],projected_px=[round(a,2),round(b,2)],
                              delta_px=[round(a-u,2),round(b-v,2)]))
        span=abs(items[0]['projected_px'][0]-items[1]['projected_px'][0])
        expected=abs(peaks[0][0]-peaks[1][0])
        assert abs(span-expected)<11,(items,span)
        pairs.append(dict(end='west' if sign<0 else 'east',centres=items,
                          estimated_span_px=expected,projected_span_px=round(span,2)))
    return dict(method='approximate landmark read-off used in tuning; not independent survey',ends=pairs)

def check_eave_meshes(r,pieces):
    # Actual cap-to-cap vertex ranges in Houdini export order. Project onto
    # the local horizontal eave axis, testing only same-kind neighbours.
    results={}
    for key,total in [('disc',340),('drip',336)]:
        count=len(pieces[key])
        assert count==total
        dims=[(113 if key=='disc' else 112),(57 if key=='disc' else 56)]*2
        start=0
        gaps=[]
        for i,n in enumerate(dims):
            row=pieces[key][start:start+n]
            start+=n
            limits=[]
            for pts in row:
                vals=[flat(p,i)[0] for p in pts]
                limits.append((min(vals),max(vals)))
            gaps.extend(b[0]-a[1] for a,b in zip(limits,limits[1:]))
        assert start==count and min(gaps)>0.,(key,count,min(gaps))
        results[key]=dict(count=count,pairs=len(gaps),min_horizontal_gap_mm=round(min(gaps)*1000,3))
    # Check that the central tongue of a representative south drip actually
    # returns up through the lower plane of its pan. The front course's
    # nine-sided cap has an edge running across the bottom of the trough.
    pan=next(pts for pts in pieces['pan'] if abs(pts[4][0]-.14147)<.001 and pts[4][2]>r.S+.109)
    y0=min(p[1] for p in pan[:9])
    z0=pan[4][2]
    cap=pieces['drip'][56]
    mid=[p for p in cap if abs(p[0]-pan[4][0])<1e-4 and abs(p[2]-z0)<.006]
    assert mid and max(p[1] for p in mid)>y0,(pan[:9],mid)
    results['centre_drip_return_mm']=round(1000*(max(p[1] for p in mid)-y0),2)
    return results

def check_timber(points,ids,r):
    # Check centres on the *bottom* of the exported seats. Looking at the
    # procedural station counts alone would miss duplicate corner meshes.
    g=r.grid
    front=[]
    counts=Counter()
    centers=set()
    for seat in ('pillar','field','corner'):
        pts=[points[i] for i in sorted(ids['qq_frame_seat_'+seat])]
        assert pts
        floor=min(y for x,y,z in pts)
        assert abs(floor-(g.base+g.o['clearance']+r.tie_height+.14))<2e-5
        ring=[(x,z) for x,y,z in pts if abs(y-floor)<.00001]
        assert len(ring)%8==0
        for j in range(0,len(ring),8):
            x,z=(sum(axis)/8 for axis in zip(*ring[j:j+8]))
            address=(round(x,4),round(z,4))
            assert address not in centers,address
            centers.add(address)
            counts[seat]+=1
            if abs(z-g.D)<.0001:front.append((x,seat))
    assert centers=={(round(p[0],4),round(p[2],4)) for p,kind,depth,pitch in r.sets}
    fields=[sum(l<x<u and kind=='field' for x,kind in front) for l,u in zip(g.X,g.X[1:])]
    assert fields==[4,5,6,5,4] and len(front)==30 and counts==dict(pillar=12,field=68,corner=4)
    assert len(r.knees)==12
    assert len(ids['qq_frame_post_tip'])==4*16
    cam=projection.fit(g)
    def photo(p):
        x,y,z=p
        return projection.project(cam,(x,y-g.base,z-g.D))
    frontbeam=[points[i] for i in ids['qq_frame_tie']
                if abs(points[i][0])<g.X[3]+.0001 and points[i][2]>g.D+.14]
    bottom=min(y for x,y,z in frontbeam)
    top=max(y for x,y,z in frontbeam)
    z=max(z for x,y,z in frontbeam)
    assert abs(top-bottom-r.tie_height)<2.e-5
    knees=[points[i] for i in ids['qq_enclosure_knee'] if 0.<points[i][0]<g.X[3] and points[i][2]>g.D]
    heel=min(knees,key=lambda p:(p[1],-p[2],-p[0]))
    tip=min(knees,key=lambda p:(p[0],-p[2]))
    # Resolve the front centre-right spandrel by its station, independent of bay iteration.
    (target,)= [pair for pair in r.knees if 0.<pair[0][0]<g.X[3] and pair[0][2]>g.D]
    assert abs(tip[0]-target[1][0])<.00002 and abs(heel[1]-g.base-target[0][1])<.00002
    # Mid-span arrises reconstructed at the intersection of the face planes.
    a=photo((0.,top,z))[1]
    b=photo((0.,bottom,z))[1]
    old=b-photo((0.,bottom+.484,z))[1]
    rows={}
    for key,value,ref in [('beam_top_y',a,1944),('beam_bottom_y',b,2014),
                          ('beam_height',b-a,70),('knee_tip_x',photo(tip)[0],2882),
                          ('knee_floor_y',photo(heel)[1],2070)]:
        rows[key]=dict(estimated_px=ref,projected_px=round(value,2),delta_px=round(value-ref,2))
        assert abs(value-ref)<10,(key,rows[key])
    assert abs(b-a-70)<abs(old-70)
    return dict(method='2020 front image 5760x3840; fitted visual targets, not independent measurement',
                seats=dict(counts),south_total=len(front),south_field=fields,knees=len(r.knees),
                former_beam_height_px=round(old,2),landmarks=rows)

def read_houdini_obj(r):
    mapping={b'qq_timber_fly':'fly',b'qq_timber_rafter':'rafter',b'qq_timber_upper_rafter':'upper'}
    mapping.update({b'qq_tiles_disc':'disc',b'qq_tiles_drip':'drip'})
    wood={k:set() for k in ('qq_frame_seat_pillar','qq_frame_seat_field','qq_frame_seat_corner',
                             'qq_frame_post_tip','qq_frame_tie','qq_enclosure_knee')}
    track=None
    crowns=defaultdict(set)
    trims={k:Counter() for k in ('head_keyline','head_border')}
    points=[None]
    pieces=defaultdict(list)
    kind=None
    corners=defaultdict(set)
    angle=None
    treads=set()
    tread=False
    with (out/'gate.obj').open('rb') as f:
        for row in f:
            if row.startswith(b'v '): points.append(tuple(map(float,row.split()[1:4])))
            elif row.startswith(b'g '):
                group=row[2:].strip()
                track=wood.get(group.decode('ascii'))
                trim=trims.get(group[10:].decode('ascii')) if group.startswith(b'qq_timber_head_') else None
                tread=group==b'qq_court_outer_tread'
                angle=group if group in (b'qq_timber_old_angle',b'qq_timber_young_angle',b'qq_frame_gold_return',b'qq_frame_gold_pad',b'qq_frame_gold_seat',b'qq_frame_gold_post') else None
                peak={b'qq_tiles_chi_hilt':'chi_hilt',b'qq_tiles_chi_tail':'chi_tail'}.get(group)
                kind='pan' if group.startswith(b'qq_tiles_pan') else mapping.get(group)
                if kind is not None: start=None
            elif row.startswith(b'f '):
                if track is not None:track.update(int(t.split(b'/')[0]) for t in row.split()[1:])
                if trim is not None:
                    ids=[int(t.split(b'/')[0]) for t in row.split()[1:]]
                    trim.update(zip(ids[-1:]+ids[:-1],ids))
                if peak: crowns[peak].update(int(t.split(b'/')[0]) for t in row.split()[1:])
                if tread: treads.update(int(t.split(b'/')[0]) for t in row.split()[1:])
                if angle: corners[angle].update(int(t.split(b'/')[0]) for t in row.split()[1:])
                if kind is None: continue
                face=[int(t.split(b'/')[0]) for t in row.split()[1:]]
                if len(face)>4:
                    if start is None: start=min(face)
                    else:
                        pieces[kind].append(points[start:max(face)+1])
                        start=None
    for key,edges in trims.items():
        assert edges and all(n==edges[b,a]==1 for (a,b),n in edges.items()),key
    record['closed_trim_edges']={k:len(edges)//2 for k,edges in trims.items()}
    # Sample the actual OBJ rings where the two projected centre lines cross.
    for sx,sz,old,young,seat,profile in r.angles:
        for key,expected in zip((b'qq_timber_old_angle',b'qq_timber_young_angle'),(profile[:2],profile[2:])):
            pts=[points[i] for i in corners[key]]
            bearing=[y-r.grid.base for x,y,z in pts
                     if abs((x-seat[0])*sx+(z-seat[2])*sz)<1e-5]
            assert bearing and max(abs(a-b) for a,b in zip((min(bearing),max(bearing)),expected))<.00002
        assert any(math.dist(points[i],(seat[0]+.164,seat[1]+r.grid.base,points[i][2]))<.00002
                   and points[i][2]*sz>sz*seat[2] for i in corners[b'qq_frame_gold_return'])
        bearing=profile[0]+r.grid.base
        for part in ('gold_pad','gold_seat','gold_post'):
            actual=[points[i][1] for i in corners[('qq_frame_'+part).encode('ascii')]
                    if sx*points[i][0]>0 and sz*points[i][2]>0]
            assert abs(bearing-max(actual))<.00002,(part,bearing,max(actual))
            bearing=min(actual)
    record['check_against_photo']=check_east_treads(points,treads,r)
    record['check_against_photo']['ridge']=check_ridge_photo(points,crowns,r)
    record['check_against_photo']['timber']=check_timber(points,wood,r)
    record['eave_ends']=check_eave_meshes(r,pieces)
    for key in ('pan','disc','drip'): del pieces[key]
    assert len(pieces)==3
    return separation(shaft_groups(r,{key:iter(parts) for key,parts in pieces.items()}))

def check(opts,index):
    parts,g,r=study.build(opts)
    assert g.X==tuple(-a for a in reversed(g.X))
    assert g.Z==tuple(-a for a in reversed(g.Z))
    assert all(r.levels[i+1]>val for i,val in enumerate(r.levels[:-1]))
    assert all(abs(r.height(d)-h)<1e-8 for d,h in zip(r.stations,r.levels))
    for j,f in enumerate(r.faces):
        other=r.faces[(j+1)%4]
        for i in range(51):
            d=r.L*i/50.
            assert math.dist(f.edge(d,1),other.edge(d,-1))<.00001
    heights=[]
    for name,m in parts:
        assert all(math.isfinite(v) for p in m.points for v in p)
        if name=='frame':
            # Every end of every tie must stay on its eaves axis. A local name
            # accidentally reused inside the inner arm loop used to shift them.
            for idx in {p for poly in m.groups['tie'] for p in poly}:
                x,y,z=m.points[idx]
                assert min(abs(abs(x)/g.scale-g.A),abs(abs(z)/g.scale-g.D))<.16
            assert len(m.groups['hall_beam'])==20 and len(m.groups['gold_return'])==52
        if name=='tiles': heights.append(max(y for x,y,z in m.points))
        if name=='court':
            assert abs(min(y for x,y,z in m.points))<1e-7
            assert m.groups['outer_tread'] and m.groups['imperial_tread'] and m.groups['imperial_ramp']
        if name=='enclosure':
            assert len(m.groups['door'])==6*10*(1 if r.fast else opts['boardcount'])
            assert len(r.fit['leaves'])==6
            assert r.fit['studs']==(0 if r.fast else 486)
            assert len(r.fit['windows'])==6
    assert abs(heights[0]-g.data()['qq_top_m'])<.0001
    assembly=inspect_assembly(g,r)
    if index==0:
        assert max(map(abs,assembly['plan_x_residual_px']+assembly['plan_z_residual_px']))<5
    # A square bounding a rotated bevelled section can overlap its neighbour
    # even when their meshes are clear. Test all actual section vertices.
    timber=dict(parts)['timber']
    vertex_ids={k:iter(sorted({v for f in timber.groups[group] for v in f}))
                 for k,group in [('fly','fly'),('rafter','rafter'),('upper','upper_rafter')]}
    rings={k:[] for k in vertex_ids}
    for _,kind,_,path in r.paths:
        sides=dict(fly=8,rafter=12 if r.fine else 9,upper=10)[kind]
        ids=[next(vertex_ids[kind]) for _ in range(sides*len(path))]
        rings[kind].append([tuple(q/g.scale for q in timber.points[j]) for j in ids])
    assert all(next(q,None) is None for q in vertex_ids.values())
    gaps=separation(shaft_groups(r,{key:iter(chunk) for key,chunk in rings.items()}))
    if index==0:
        assert r.end_counts==[336,340] and r.head_counts==[384,368]
        assert r.tiles>12000 and r.ridge_units==38
        record['obj']=read_houdini_obj(r)
    return dict(scenario=index,assembly=assembly,data=g.data(),tiles=r.tiles,profile=r.levels,runs=r.stations,
                min_separation_mm=min(s['lower_bound_mm'] for s in gaps.values()),
                pairs=sum(s['pairs'] for s in gaps.values()))
if __name__=='__main__':
    record=dict(projection=projection.diagnostics(),cases=[])
    limits=[(k,meta) for _,rows in study.PARAMS for k,_,d,*meta in rows if type(d)==float]
    for i in range(9):
        options=study.defaults()
        if i==0: options['quality']=2
        elif i==1: options.update(anchor=1)
        else:
            for j,(key,meta) in enumerate(limits):
                flag=i-2 if i<4 else ((j+3)*(j+i)+i//2)%5<2
                options[key]=meta[int(flag)]
            options.update(anchor=i%2,quality=i%2,levels=14 if i%2 else 8,wings=8 if i%2 else 12)
        record['cases'].append(check(options,i))
        print('case',i,record['cases'][-1]['min_separation_mm'],'mm',flush=True)
    (out/'geometry.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    print('PASS',record['obj'],flush=True)
