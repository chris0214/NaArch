"""Export local, rotatable inspection meshes using the production study outputs."""
import base64,json,struct,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src'/'tang')]
import tang as T
LABELS={'ludou':'栌斗','sandou':'散斗','diagonal':'角华栱','cornercross':'华栱',
 'huagong':'华栱','pingpan':'平盘斗','returnling':'令栱','shuatou':'耍头',
 'yuanyang':'瓜子栱','pillar':'柱头','ling':'令栱','doushuan':'斗栓',
 'chashou':'叉手','pingliang':'平梁','zuoxie':'叉手侧楔','anxie':'暗木楔','tie':'阑额',
 'ridgepad':'脊下承托','jiaobei':'缴背','sichuan':'四椽栿','tuofeng':'驼峰','fang':'柱头枋',
 'chong':'横栱','eavepurlin':'挑檐槫','timu':'替木','caofu':'草栿','shortpost':'短柱',
 'caofuhip':'角草栿','youang':'由昂','cornerang':'角昂'}
LABELS.update(inarm='华栱',inside4='第四跳华栱',indou='承托小斗',inheel='梁下承垫',
              inwall='柱头横栱',inmud='泥道栱',inwing='翼形栱头',inling='令栱',inreturn='转角横栱',
              indiagonal='斜华栱',infill='补间华栱',hipfu='山面丁栿',hipprop='短柱',endfoot='驼峰座',
              endcap='柱顶垫木',taiping='太平梁',endprop='山面短柱',endbeam='门系头栿',dingfu='丁栿',
              daqian='搭牵',endhump='驼峰',enddou='承脊斗',endridge='脊下替木')
def encode(fmt,values):
    return base64.b64encode(struct.pack('<'+str(len(values))+fmt,*values)).decode('ascii')
def cavity(points,indices):
    """Estimate local light loss from the solid angle of this piece alone.
    Keep the other, movable pieces out of the bake. A flat surface occupies
    half a sphere. Wood around a re-entrant edge occupies more than that.
    A separate, smaller term captures folded faces seen across the opening.
    """
    tris=list(zip(*[iter(indices)]*3))
    result=[]
    for p in points:
        directions=[T.roof.unit(T.sub(q,p)) if q!=p else (0.,0.,0.) for q in points]
        positive=negative=0.
        for i,j,k in tris:
            a,b,c=directions[i],directions[j],directions[k]
            det=T.roof.dot(a,T.roof.cross(b,c))
            if abs(det)<1.e-11:continue
            denom=1.+T.roof.dot(a,b)+T.roof.dot(b,c)+T.roof.dot(c,a)
            area=math.atan2(det,denom)/(2.*math.pi)
            if area>0.:positive+=area
            else:negative-=area
        inside=abs(positive-negative)
        blocked=min(positive,negative)
        visibility=max(.13,1.-2.06*max(0.,inside-.5)-.92*blocked)
        result.append(round(255*visibility))
    return encode('B',result)

def study(model,k):
    o=dict(T.defaults(),model=model,quality=2)
    l=T.Layout(o)
    m=T.timber_study(l,k)
    split=T.timber_study(T.Layout(dict(o,jointlift=1.,framegap=1.)),k)
    assert m.groups==split.groups
    origin=l.center(l.x[l.n//2+1],l.D) if k in (25,28) else l.center(l.A,l.D)
    if k>=39:
        lo,hi=zip(*[(min(v),max(v)) for v in zip(*m.points)])
        origin=T.lerp(lo,hi,.5)
    elif k>=29:
        # The inspection orbit is centred on the actual joint, in fen.
        x=l.x[l.n//2+1]
        z=l.D/(4 if l.fo else 2)
        origin={29:(x,l.base+47.,l.D+47.),30:(-x+18.,l.base+60.5,l.D),
                31:(x,l.top(z)-16.,z-24.),32:(x,l.base-11.,l.D),
                33:(l.A,l.base+l.camber(l.A,l.D)-11.,l.D),
                34:(x,l.base+66.,l.D*.235),35:(x,l.base+89.,z),36:(x,l.base+40.,l.D+9.),
                37:(x,l.eave-7.,l.D+l.J),38:(x,(l.top(l.D)+l.top(l.D/2.))*.5-26.,l.D/2.)}[k]
    items=[]
    for role,a,b,meta in m.timber.members:
        dy=round(split.points[a][1]-m.points[a][1],3)
        pts=[c for p in m.points[a:b] for c in T.sub(p,origin)]
        tri=[]
        for group in m.groups.values():
            for face in group:
                if not a<=face[0]<b:continue
                for u,v in zip(face[1:],face[2:]):tri.extend((face[0]-a,u-a,v-a))
        assert min(tri)==0 and max(tri)==b-a-1
        name=LABELS[role]
        if k==29 and role=='sandou':name='交互斗'
        if k==36 and role=='sandou':name='交互斗' if dy>1. else '承梁小斗'
        if k in (29,36) and role=='sichuan':name='四椽栿 · 出跳梁头'
        if k==37 and role=='eavepurlin':name+=' · 卯口' if dy>1. else ' · 榫头'
        if k==38 and role=='sandou':name='柱顶斗'
        if k==30:name+=(' · 榫头' if meta['tip'] and not items else ' · 卯口')
        if k==35:name+=(' · 前' if meta['origin' if 'origin' in meta else 'bottom'][2]>0 else ' · 后') if role!='jiaobei' else ''
        if role=='cornerang':name=('第一层','第二层')[meta['level']]+name
        elif role in ('huagong','cornercross','returnling','yuanyang'):
            name+=(' · 面阔向' if meta['axis'][0] else ' · 进深向')
        axis=meta.get('axis',T.X)
        if role in ('doushuan','pillar','anxie','zuoxie'):axis=T.Y
        items.append(dict(name=name,y=dy,motion=meta.get('motion',(0.,dy,0.)), v=encode('f',pts),t=encode('H',tri),
                          axis=axis,rgb=T.look('sets',role,False)[1]))
        if k>=29:items[-1]['occlusion']=cavity(m.points[a:b],tri)
    return sorted(items,key=lambda item:item['y'])
def main():
    frame='--frame' in sys.argv
    bearing='--bearings' in sys.argv
    ends='--ends' in sys.argv
    scenes={}
    for f in (0,1):
        views=((31,32,33) if f else range(29,36)) if frame else (22,23,24,25,26,27 if f else 28)
        if ends:views=range(39,44) if f else [44]
        if bearing:views=(38,) if f else (36,37)
        for k in views:scenes[str(f)+'-'+str(k)]=study(f,k)
    path=ROOT/'previews'/'tang'/('ends' if ends else 'bearings' if bearing else 'frame' if frame else 'joints')/'parts.js'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('const timberParts='+json.dumps(scenes,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    print(len(scenes),'assemblies',sum(len(p) for p in scenes.values()),'members',path.stat().st_size,'bytes')
if __name__=='__main__':main()
