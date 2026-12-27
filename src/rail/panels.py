"""Stone panels, vertical openwork, rails, and terminal drum stones."""
if 'Masonry' not in globals():
    from carving import *

class Rail(Masonry):
    def panel(self,p,q,t,stair,landing):
        h,w,o,m,s=self.h,self.w,self.o,self.m,self.sc
        n=cross(t,Y)
        length_x=dot(sub(q,p),t)
        slope=(q[1]-p[1])/length_x
        def base(x,y=0):
            return pt(p,t,x,Y,y+slope*x)
        left=.468*w
        right=length_x-left
        clear=right-left
        thick=min(.062*s,.334*w)
        band=h*o['panelratio']
        low=.151*s
        def beam(key,profile,a=left,b=right):
            # The profile is vertical, including on a flight. Both ends meet a plumb post.
            m.skin(key,[[pt(base(x),n,-z,Y,y) for z,y in profile] for x in (a,b)])
        def section(key,levels):
            beam(key,[(r,y) for y,r in levels]+[(-r,y) for y,r in reversed(levels)])
        if o['plinth']:
            r=min(.112*s,w*.547)
            rows=[(.0,.914),(.019,1.),(.07,1.),(.079,.945),(.092,.756),
                  (.114,.738),(.126,.876),(.149,.876),(.159,.796)]
            if stair: rows=[(.104,.816),(.133,.933),(.149,.91),(.16,.77)]
            if self.fast: rows=[rows[0],rows[-1]]
            section('sill',[(a*s if not stair else a+(s-1)*.073,b*r) for a,b in rows])
        elif stair: low=max(low,.121)
        # Two broad arrises, then an inset plain field with applied relief.
        top=band-.049*s
        beam('panel',[(z,(low+top)*.5+y) for z,y in box(thick,(top-low)*.5,.008*s)])
        r=min(w*.46,.084*s)
        section('panel_cap',[(band+a*s,b*r) for a,b in [(-.063,.78),(-.047,.83),(-.03,.99),(-.006,1),(.0,.86)]])
        if not self.fast and clear>.132:
            ph=(top-low)*.5-.017*s
            pw=.5*(length_x-w)-.021*s
            bead=min(.031*s,pw*.21,ph*.27)
            if pw>.036 and ph>.031:
                for sign in (1,-1):
                    front=mul(n,sign)
                    field=Relief(m,ma(base(.5*length_x,(low+top)*.5),front,thick-.0006),
                                 mul(ma(t,Y,slope),sign),Y,front,self.depth,self.fine)
                    field.border('panel_frame',pw,ph,min(ph*.32,pw*.34),bead)
                    if o['panel']==0 or (o['carved']!=2 and sign!=(1 if o['carved']==0 else -1)): continue
                    if pw>.105 and ph>.065 and not landing:
                        field.sprigs(pw-bead-.014*s,ph-bead-.012*s,o['panel']==2)
                        self.carves+=1
        rail_r=min(.063*s,.315*w)
        rail_y=h-rail_r
        if o['hand']==0:
            beam('handrail',[(x*rail_r,rail_y+y*rail_r) for x,y in circle(self.sides)])
        else:
            beam('handrail',[(x,rail_y+y) for x,y in box(rail_r*1.13,rail_r,rail_r*.23)])
        if not o['vases']: return
        count=max(1,floor(clear/o['vasepitch']+.5))
        count=max(1,min(count,int((clear-.028)/(.15*s))))
        space=clear/(count+1)
        rad=min(.058*s,space*.475,.113*clear if count==1 else .165*s)
        # The circular ends of the bottles are cut at the same pitch as the supporting rails.
        z0=band-.005
        z1=rail_y-rail_r+.003
        levels=[(0,.88),(.044,.995),(.100,.99),(.138,.78),(.176,.64),(.25,.55),
                (.30,.555),(.349,.641),(.443,.839),(.542,.902),(.621,.836),(.691,.642),
                (.741,.426),(.811,.347),(.852,.405),(.88,.656),(.924,.875),(.957,1.05),(1.,1.05)]
        if not self.fine: levels=levels[::3]
        if self.fast: levels=[levels[0],levels[3],levels[-1]]
        circ=circle(24 if self.fine else 12 if not self.fast else 6)
        for i in range(1,count+1):
            x=left+i*space
            self.bottles+=1
            rings=[]
            for f,b in levels:
                # A saddle-shaped contact patch hugs the underside of the round handrail.
                radius=min(rad*b,rail_r*.797) if f>.87 else rad*b
                ring=[]
                for j,k in circ:
                    y=z0+(z1-z0)*f
                    if f>.87 and o['hand']==0:
                        y+=(rail_r-sqrt(max(0.,rail_r*rail_r-(radius*k)**2)))*((f-.87)/.13)
                    ring.append(ma(base(x+radius*j,y),n,-radius*k))
                rings.append(ring)
            m.skin('vase',rings)
    def terminal(self,p,t,drop):
        # The terminal drum is backed by a full-depth carved stone. The drum axis crosses the path.
        o,m=self.o,self.m
        n=cross(t,Y)
        self.drum_total+=1
        size=self.h*o['drumscale']
        width=min(self.w*.565,size*.117)
        a=ma(p,t,.47*self.w)
        def b(x,y): return pt(a,t,x*size,Y,y*size)
        r=.229*size
        c=b(.182,.421)
        # Stepped rectangular foot, extended to the ground at a stair toe.
        origin=b(.229,0)
        foot=[(-drop,.23,1.13),(.024*size-drop,.244,1.16),(.062*size,.244,1.16),
              (.081*size,.214,1.),(.118*size,.207,.979),(.164*size,.226,1.062),(.18*size,.219,1.01)]
        m.skin('drum_base',[[pt(ma(origin,Y,h),t,x,n,-z) for x,z in edge_box(dx*size,w*width,.014*size)]
                             for h,dx,w in foot])
        outline=[(-.008,.17),(.438,.17),(.468,.19),(.469,.211),(.437,.226),(.397,.248),
                 (.355,.293),(.306,.382),(.165,.482),(.076,.579),(.037,.711),(-.01,.756)]
        m.skin('drum_back',[[ma(b(x,y),n,z*width) for x,y in outline] for z in (-.85,.85)])
        rings=[(-1.118,.846),(-1.085,.941),(-.991,.983),(-.846,.989),(-.796,.958),
               (-.679,.984),(-.462,1.025),(.0,1.057),(.462,1.025),(.679,.984),
               (.796,.958),(.846,.989),(.991,.983),(1.085,.941),(1.118,.846)]
        if self.fast: rings=[rings[0],rings[7],rings[-1]]
        m.turn('drum',c,n,[(z*width,k*r) for z,k in rings],48 if self.fine else 24,Y)
        if self.fast: return
        for sign in (-1,1):
            face=mul(n,sign)
            field=Relief(m,ma(c,face,1.118*width-.0006),mul(t,sign),Y,face,self.depth,self.fine)
            if o['drumflower']: field.medallion(0,0,r*.672)
            if self.fine:
                for x,y in circle(24):
                    m.turn('drum_bead',field.p(x*r*.768,y*r*.768),face,
                           [(-.003,.041*r),(.002,.046*r),(.007,.032*r),(.009,.009*r)],8)
                cut=Relief(m,ma(b(.379,.217),face,width*.844),mul(t,sign),Y,face,
                           self.depth*.70,True)
                cut.flower(0,0,.029*size,'drum_flower')
    def build(self):
        pick=self.o['pieces']
        if pick==4 and self.o['mode']!=4: raise ValueError('仅踏步适用于楼梯两侧模式，并需勾选同时生成踏步。')
        if pick not in (0,4): self.m=Mesh()
        if pick in (0,1):
            for values in self.posts.values(): self.pillar(*values)
        if pick in (0,2):
            for seg in self.spans: self.panel(*seg)
        if pick in (0,3):
            for anchor in self.drums.values(): self.terminal(*anchor)
        if not self.m.points: raise ValueError('当前布置没有选中的构件。请换用全套输出或打开对应构件。')
        offset=self.o['level'] if self.o['mode']!=6 else 0.
        if offset: self.m.points=[ma(p,Y,offset) for p in self.m.points]
        return self.m
    def statistics(self):
        return dict(rail_posts=len(self.posts),rail_bays=len(self.spans),rail_slopes=self.slope_count,
                    rail_gates=self.gates,rail_flights=self.flight_count,rail_drums=self.drum_total,
                    rail_reliefs=self.carves,rail_vases=self.bottles,rail_post_width=self.w,
                    rail_merged_points=self.dropped,rail_clamped=self.shortened)
