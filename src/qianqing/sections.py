"""Read the delivered Houdini mesh and cut three physical sections. Model drawings only."""
from collections import defaultdict
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work'/'qianqing'
OUT=ROOT/'previews'/'qianqing'
meta=json.loads((WORK/'host.json').read_text(encoding='utf-8'))['cases']
model=next(item for item in meta if item['case']=='full detail')
axes=[float(z) for z in model['qq_z_m'].split()]
bx=float(model['qq_x_m'].split()[3])
# Tiny offsets avoid sampling vertices exactly on a symmetry plane.
offsets=[bx+.00019,.00019,(model['qq_width_m']-model['qq_depth_m'])/2+.00019*2**.5]
def plane(p,j):
    return p[0]-p[2] if j==2 else p[0]
def cut():
    raw=[defaultdict(list) for _ in offsets]
    pts=[None]
    n=0
    with (WORK/'gate.obj').open('rb') as f:
        for line in f:
            if line.startswith(b'v '):
                pts.append(tuple(map(float,line.split()[1:4])))
            elif line.startswith(b'g '):
                group=line[2:].strip().decode('ascii')
            elif line.startswith(b'f '):
                n+=1
                # Paint is a finish, not a solid timber in a section.
                if '_ink_' in group:continue
                ids=[int(a.split(b'/')[0]) for a in line.split()[1:]]
                x=[pts[i][0] for i in ids]
                lo,hi=min(x),max(x)
                for j,xx in enumerate(offsets):
                    if j==2:
                        distances=[plane(pts[i],j) for i in ids]
                        lo,hi=min(distances),max(distances)
                    if not lo<xx<hi: continue
                    edges=[(min(a,b),max(a,b)) for a,b in zip(ids[-1:]+ids[:-1],ids)
                           if (plane(pts[a],j)<xx)!=(plane(pts[b],j)<xx)]
                    assert len(edges)%2==0
                    # On a concave face sort intersections along the section line.
                    if len(edges)>2:
                        def hit(t):
                            a,b=[pts[i] for i in t]
                            q=(xx-plane(a,j))/(plane(b,j)-plane(a,j))
                            return (a[1]+q*(b[1]-a[1]),a[2]+q*(b[2]-a[2]))
                        coords=list(map(hit,edges))
                        axis=max(range(2),key=lambda k:max(p[k] for p in coords)-min(p[k] for p in coords))
                        edges.sort(key=lambda t:hit(t)[axis])
                    raw[j][group].extend(zip(edges[::2],edges[1::2]))
    assert n==model['primitives']
    for j,items in enumerate(raw):
        contours=[]
        xx=offsets[j]
        for group,pairs in items.items():
            if j==2 and group.startswith(('qq_court','qq_enclosure')):continue
            graph=defaultdict(list)
            for u,v in pairs:
                graph[u].append(v)
                graph[v].append(u)
            seen=set()
            for seed in sorted(graph,key=lambda v:len(graph[v])):
                if seed in seen: continue
                p=seed
                loop=[]
                while p not in seen:
                    seen.add(p)
                    a,b=(pts[i] for i in p)
                    t=(xx-plane(a,j))/(plane(b,j)-plane(a,j))
                    loop.append(tuple((1-t)*a[k]+t*b[k] for k in (2,1)))
                    visit=next((v for v in graph[p] if v not in seen),None)
                    if visit is None: break
                    p=visit
                # Clip by complete path. Dropping individual polygons early
                # cuts open otherwise closed roof and ceiling sections.
                if j==2 and max(p[0] for p in loop)<axes[0]-3.2:continue
                if len(loop)>1:
                    contours.append((group,loop,len(loop)>2 and seed in graph[p]))
        yield j,contours

S=44
def x(z):return 815-z*S
def y(h):return 733-h*S
def corner_section(items):
    # The true diagonal projection uses the sum of the x and z displacements.
    def xy(z,h):
        return (799+(z-axes[0])*2**.5*174,448-(h-8.13)*174)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1580 880" width="1580" height="880">',
         '<rect width="1580" height="880" fill="#f2efe5"/><g fill="#193d39" font-family="Microsoft YaHei UI, sans-serif">',
         '<defs><clipPath id="frame"><rect x="36" y="95" width="1508" height="626"/></clipPath></defs>',
         '<text x="36" y="48" font-size="26">乾清门　/　东南翼角 · 过角柱 45° 斜剖</text>',
         '<text x="1544" y="47" text-anchor="end" fill="#923820" font-size="18">模型切面　 ·　扣金做法推定　 /　 米</text>',
         '<path d="M36 72H1544" stroke="#a8aba1"/><g clip-path="url(#frame)">']
    add=svg.append
    for y0 in (7.,8.,9.,10.):
        y=xy(0,y0)[1]
        add(f'<path d="M36 {y}H1544" stroke="#c9c9bd" stroke-dasharray="4 7"/>')
    palette={'qq_timber_old_angle':('#ab5339','#661c11'),'qq_timber_young_angle':('#eeaf5c','#835219'),
             'qq_frame_gold_return':('#82b1a7','#30554c'),'qq_frame_cantilever':('#82b1a7','#30554c'),
             'qq_frame_purlin':('#82b1a7','#30554c')}
    keys=set()
    for key,pts,closed in sorted(items,key=lambda t:t[0] in palette and t[0].startswith('qq_timber')):
        keys.add(key)
        col,edge=palette.get(key,('#e5d4b5','#928572') if '_tiles_' in key else ('#d7dfd8','#658078'))
        path='M'+'L'.join('%.2f %.2f'%xy(*p) for p in pts)+('Z' if closed else '')
        if not closed:col='none'
        add(f'<path d="{path}" fill="{col}" stroke="{edge}" stroke-width="1.3" stroke-linejoin="round"/>')
    assert set(palette)<=keys
    add('</g>')
    for z,caption in [(axes[1],'搭交金桁'),(axes[0],'正心桁'),(axes[0]+.329,'挑檐桁')]:
        x=xy(z,0)[0]
        h=9.189 if z==axes[1] else 8.143 if z==axes[0] else 8.089
        y=xy(z,h)[1]
        shift=-57 if z==axes[0] else 56 if z>axes[0] else 0
        add(f'<path d="M{x} {y}V733l{shift} 18" fill="none" stroke="#1e584a" stroke-width="1.4" stroke-dasharray="5 4"/>')
        add(f'<circle cx="{x}" cy="{y}" r="4" fill="#184b43"/>')
        add(f'<text x="{x+shift}" y="777" font-size="21" text-anchor="middle">{caption}</text>')
    for x,color,caption in [(38,'#ab5339','老角梁　下托'),(296,'#eeaf5c','仔角梁　上扣'),(555,'#82b1a7','檩木交接')]:
        add(f'<rect x="{x}" y="823" width="38" height="16" fill="{color}"/><text x="{x+49}" y="839" font-size="19">{caption}</text>')
    add('<text x="1544" y="837" text-anchor="end" font-size="19">内侧在左　 ·　沿角梁向外看至檐头　 ·　未复原榫卯</text></g></svg>')
    (OUT/'corner_section.svg').write_text('\\n'.join(svg),encoding='utf8')
    print('corner_section',len(items),'contours')

def write(j,items):
    if j==2:return corner_section(items)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1580" height="880" viewBox="0 0 1580 880"><rect width="1580" height="880" fill="#f2efe5"/>',
         '<g font-family="Microsoft YaHei UI, Noto Sans CJK SC, sans-serif" fill="#163c36">']
    add=svg.append
    def line(a,b,c,d,col='#a8aba1',dash='',w=1):
        add(f'<path d="M{a:.2f} {b:.2f}L{c:.2f} {d:.2f}" stroke="{col}" stroke-width="{w}" stroke-dasharray="{dash or "none"}"/>')
    def label(a,b,name,size=18,anc='start',c='#193d39'):
        add(f'<text x="{a:.2f}" y="{b:.2f}" text-anchor="{anc}" font-size="{size}" fill="{c}">{name}</text>')
    label(36,44,'乾清门    /    '+('明间东侧柱列横剖' if j==0 else '门楼中轴横剖'),26)
    label(1544,43,'精细模型切面    ·    梁架推定    /    米',18,'end','#923820')
    line(36,64,1544,64)
    for i in (0,model['qq_terrace_m'],3,6,9,12):
        line(52,y(i),1509,y(i),'#d4d1c6','4 7')
    for z in axes:
        line(x(z),y(2),x(z),803,'#a7a89c','5 5')
    line(815,78,815,735,'#cba899','12 5 2 5')
    for k,p,closed in items:
        category=k.split('_')[1]
        color,edge={'columns':('#c0775b','#722e26'),'enclosure':('#cb8d74','#7c4237'),
                    'ceiling':('#aabcb7','#386565'),'court':('#dedacd','#616969'),'frame':('#ebc59d','#823b2c'),
                    'timber':('#ccddd2','#214d4a'),'tiles':('#f2c16f','#775221')}[category]
        if 'purlin' in k or 'ridge_' in k and category=='frame':color,edge='#91b6ac','#174e4a'
        if 'deck' in k:color,edge='#ceaf8a','#764831'
        if not closed: color='none'
        path='M'+'L'.join(f'{x(z):.2f} {y(h):.2f}' for z,h in p)+('Z' if closed else '')
        add(f'<path d="{path}" fill="{color}" stroke="{edge}" stroke-linejoin="round" stroke-width="1.05"/>')
    line(60,733,1510,733,'#50493d','',1.7)
    for z in axes:
        a=x(z)
        line(a,767,a,792,'#534739')
        line(a-4,785,a+4,775,'#534739','',1.5)
    for u,v in zip(axes,axes[1:]):
        label(x((u+v)*.5),771,f'{u-v:.2f}',18,'middle','#923820')
    line(x(axes[0]),780,x(axes[-1]),780,'#534739')
    label(815,821,'柱线间距合计   '+format(axes[0]-axes[-1],'.2f')+'   /   廊深按图 492 估读',17,'middle')
    def guide(z,h,text,b,side=False):
        a,c=x(z),y(h)
        end=1299 if side else 287
        foot=1523 if side else 57
        col='#536f66'
        label(foot,b-9,text,18,'end' if side else 'start')
        line(foot,b,end,b,col)
        line(end,b,a,c,col)
        add(f'<circle cx="{a}" cy="{c}" r="3.6" fill="#9a412a" stroke="#fdfaf0"/>')
    def level(z,h,what,b,side=False):guide(z,h,f'{what}   +{h:.2f}',b,side)
    base=model['qq_terrace_m']
    ridge=model['qq_ridge_m']
    level(0,ridge,'正脊上皮',120,True)
    level(0,ridge-1.266948,'脊檩中心',163)
    level(axes[0]+model['qq_over_m'],model['qq_eave_m'],'瓦当中心参考高',371)
    level(axes[3],model['qq_underside_m'],'大额枋底',482,True)
    level(-9,base,'台面',671,True)
    label(1523,723,'院地   ±0.00',18,'end')
    if not j:
        guide(axes[1],base+6.12,'补承前部梁架的驼峰',280)
        guide(axes[2],base+2.63,'后金柱与门线',575,True)
        guide(axes[0],base+2.4,'南檐柱',517)
        guide(axes[1],base+5.51,'门厅跨梁 · 推定',430)
    else:
        guide(axes[2],base+3.87,'后部门楣',551,True)
        guide(11.63,base*.57,'御路石',581)
    label(57,786,'南   /   正面',18)
    label(1523,786,'北   /   后檐',18,'end')
    for k in range(5):
        add(f'<rect x="{60+k*S}" y="824" width="{S}" height="8" stroke="#52645c" fill="{("#52645c" if k%2==0 else "#f2efe5")}"/>')
    label(60,855,'0',15)
    label(60+5*S,855,'5 m',15,'end')
    label(1523,855,'剖切面以外的构件未画出    ·    未按实测还原榫卯',16,'end','#566759')
    add('</g></svg>')
    key='post_section' if not j else 'center_section'
    (OUT/(key+'.svg')).write_text('\n'.join(svg),encoding='utf8')
    print(key,len(items),'contours, open paths',sum(not p[2] for p in items))
    assert any(k=='qq_frame_purlin' for k,_,_ in items)
    assert any(k=='qq_court_imperial_ramp' for k,_,_ in items)==bool(j)
    assert any(k=='qq_columns_post' for k,_,_ in items)==(not j)
if __name__=='__main__':
    audit={}
    for index,paths in cut():
        audit[index]=dict(contours=len(paths),open_groups=[k for k,_,closed in paths if not closed])
        assert not any(k.startswith('qq_timber_head_') for k in audit[index]['open_groups'])
        write(index,paths)
    (WORK/'sections.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
