"""Qianqingmen | geometric study 05. Y up, front (+Z) faces south.
All observations, assumptions and scale ambiguities are listed in 乾清门研究.md.
Ito, pp.251-252 and figs.492,532-533. A separate fit supplies roof elevations.
"""
from math import sin, cos, radians, sqrt, pi

if 'qingfit' not in globals():import qingfit

SHAKU=10./33.    # historical Japanese kanejaku, working conversion
SPAN=(91.9-2*(18.6+16.0))*SHAKU  # reconcile the misprinted centre span with the total
PACES=(5,6,7,6,5)
PARAMS = [
 ('定标与对照',[
    ('anchor','定标依据',0,('早期调查 · 尺寸折算','馆方约高 · 上部等比缩放')),
    ('targeth','含吻参考高度（米）',16.0,14.,17.,'{ anchor == 0 }'),
    ('baseh','院地至台面（米）',7*SHAKU,1.30,2.30),
    ('quality','细节',1,('推敲体量','标准瓦作','精细瓦作和木作')),
    ('pick','看哪一层',0,('全貌','台基与三路踏跺','裸柱网与台基','梁架与斗栱（含柱）','门窗槛墙','完整歇山顶','去瓦顶看梁架','仅椽架与角梁','格井天花与柱列','角梁与承托梁架','正脊与两端正吻','檐口瓦当与滴水','南檐斗栱、彩枋与雀替','柱头与平身科对照','脊下祥云与斗栱','明间实榻门','梢间槛窗','井口天花单间')),
    ('ceiling','全貌显示早期图录的格井天花',True),
    ('plain','素模检查比例',False),
    ('unwrap','生成分面平铺 UV',True)
 ]),
 ('柱网与台明',[
    ('middle','明间轴距（米）',SPAN,6.00,7.12),
    ('nextbay','次间轴距（米）',18.6*SHAKU,5.05,6.02),
    ('lastbay','梢间轴距（米）',16*SHAKU,4.16,5.18),
    ('deep','南北檐柱轴距（米）',40.65*SHAKU,11.96,15.4),
    ('aisle','前后廊深估值（米）',1.95,1.76,2.55),
    ('postd','内外柱下径（米）',1.66*SHAKU,.42,.54),
    ('clearance','台面至大额枋底（米）',4.37,3.96,4.54),
    ('platform','台明侧出（米）',4.00,3.25,4.70),
    ('apron','台明南出（米）',2.25,1.94,3.04),
    ('back','台明北出（米）',4.22,3.60,5.10),
    ('levels','明间踏步级数',14,8,16),
    ('wings','两侧踏步级数',11,8,12),
    ('run','侧阶水平总长（米）',4.40,3.22,5.15),
    ('centralrun','御路水平总长（米）',6.90,4.10,7.50)
 ]),
 ('屋面推定值',[
    ('over','檐柱至连檐（米）',2.01,1.72,2.32),
    ('inset','收山（米）',.92,.43,1.18),
    ('eaves','台面至正身瓦当心（米）',5.92,5.76,6.16),
    ('ridge','台面至正脊上皮（米）',11.90,11.24,12.86),
    ('chi','脊端轮廓高出正脊（米）',1.30,1.03,1.56),
    ('lift','檐角升起（米）',.53,.38,.84),
    ('wing','翼角长（米）',4.54,3.45,5.10),
    ('rush','仔角梁冲出（椽径倍数）',3.,1.5,3.5),
    ('pitch','瓦垄目标间距（米）',.284,.24,.31),
    ('length','每节瓦露明（米）',.345,.285,.39),
    ('rafter','椽心目标间距（米）',.245,.226,.28)
 ]),
 ('檐下木作与彩画',[
    ('tieh','大额枋高度估值（米）',.69,.54,.75),
    ('kneelen','雀替横向长度（米）',1.12,.91,1.30),
    ('kneeh','雀替靠柱高度（米）',.55,.42,.64),
    ('kneecarve','雀替卷草与沿边',True),
    ('paint','彩画层次',2,('木作底色','分区与金线','分区、金线与云纹')),
    ('heart','枋心占净宽比例',.354,.305,.439,'{ paint == 0 }'),
    ('ridgecloud','脊檩与正心枋祥云',True,'{ paint == 0 }')
 ]),
 *[(title,[(k,label,88. if k=='openness' else d,*tail) for k,label,d,*tail in rows])
   for title,rows in qingfit.PARTS],
 ('正吻与檐口',[
    ('chinwidth','正吻横向比例',1.,.86,1.14),
    ('chisculpt','正吻剑把分瓣与边饰',True),
    ('tiechain','吻钩与吻索（位置推定）',False),
    ('headpaint','椽头万寿与边框',True)
 ])
]
HELP={
 **qingfit.HELP,
 'chinwidth':'只改变正吻横向比例，不移动正脊端点。默认参考图 528 和实景投影，缺少本门单件尺寸。',
 'chisculpt':'保留咬脊轮廓和卷尾。可开关剑把分瓣、边饰。样板不生成龙雕。',
 'tiechain':'历史图 528 画有斜向连接。参照故宫论文试排挂钩与环链，默认关闭。仅标准与精细档可见。',
 'headpaint':'方头绿地万字与圆头蓝地团寿，精细档可见线纹。关闭时退回木色。',
 'tieh':'从实景枋底和上缘反算。低檐极限下先留出斗栱净高，输出读 qq_tie_height_m。',
 'kneelen':'从靠柱处量到外端。按实景前檐估读，前后暂同。',
 'kneeh':'量至靠柱处最低点。收头为多瓣弧形，未取得背面详图。',
 'kneecarve':'按卷草构图试排浅浮雕。关闭后保留底板和卷瓣外缘。',
 'paint':'用独立色面勾画枋心、找头、箍头和线脚，不画龙。素模检查仅改变材质。',
 'heart':'枋心在两端边框以内所占的宽度。左右交界随开间伸缩。',
 'ridgecloud':'据乾清门脊步实物图。保留脊檩、正心枋两层，脊枋和斗栱留木色。',
 'anchor':'默认按伊东忠太重刊本第 251 页折算。切到馆方约高时，台面以上和平面一起缩放，放弃原来的柱距。台高另设。',
 'baseh':'早期调查约七尺暂换算 2.12 米。故宫介绍的须弥座高 1.50 米，未确定两者起算面相同。可改为 1.50 比较。',
 'ceiling':'第 252 页和图 532 记格天井。是否保留至今待核，必要时关闭。去瓦顶模式始终移除天花。',
 'rush':'按清式角梁常例，沿 45 度对角线量取。老角梁冲出为仔角梁的三分之二，未获本门节点实测。',
 'middle':'重刊本明间疑误，按总宽扣除左右次间和梢间反算。原图各跨比例用于复核。',
 'targeth':'指定的是地面到正吻轮廓的高度。其余面板尺寸均为缩放前数值，实出尺寸见几何体的 qq_ 属性。',
 'pick':'木作、屋顶和台基共同使用同一套柱心坐标。单看椽架时可检查翼角收头。',
 'deep':'早期调查梁间四十尺六寸五分，图 492 的外柱轴网比例相符。',
 'aisle':'据图 492 量读，两端廊深取平均。前金柱在明间两侧减去，门扇位于后金柱线。',
 'clearance':'从铺地上皮量起。面板内米数均为早期调查模式下的基准米数。',
 'inset':'按正脊端、山花和檐柱的位置关系推定。外檐桁径不能直接代替本门实测值。',
 'levels':'按实地调查叙述与图 492 采用 14 级，旧文另有九级的记载。',
 'wings':'早期调查两侧各十一级，东侧用 2020 年照片单独复核。',
 'back':'北面台明较宽，中间留甬路，两边下阶，按图 492 比例估计。',
 'plain':'保留全部构件及组名，仅切换几何颜色。',
 'unwrap':'适合分件贴材质，不是无重叠的光照贴图。'
}
def defaults():
    return {k:v for _,rows in PARAMS for k,_,v,*_meta in rows}

class Grid:
    def __init__(self,o):
        self.o=o
        self.scale=(o['targeth']-o['baseh'])/(o['ridge']+o['chi']) if o['anchor'] else 1.
        # Scale around the terrace datum. The documented base is independent.
        self.base=o['baseh']/self.scale
        a=o['middle']/2
        b=a+o['nextbay']
        self.A=b+o['lastbay']
        self.D=o['deep']/2
        self.X=(-self.A,-b,-a,a,b,self.A)
        self.Z=(self.D,self.D-o['aisle'],o['aisle']-self.D,-self.D)
        self.front=self.D+o['apron']
        self.rear=self.D+o['back']
        self.side=self.A+o['platform']
        # Wall cores in plate 492 are blacked out. Count only modeled free & gate posts.
        self.posts=[(i,j) for j,indices in enumerate((range(6),(1,4),(1,2,3,4),range(6))) for i in indices]
        self.door_z=self.Z[2]
        self.rush=.158*o['rush']/sqrt(2.)
        self.axis=(a+b)*.5
        self.rearstep=min(1.54,o['nextbay']*.28)
        self.rearaxis=self.axis+.82
        self.rearwalk=self.rearaxis-self.rearstep
        self.walk=a*.70
        self.sidewalk=o['nextbay']*.35
        self.doorheight=o['clearance']-1.72*o['postd']
        # The outer and central stair rails must leave a level stone panel between them.
        if self.axis-self.sidewalk-self.walk < .72:
            raise ValueError('两阶之间留给望柱和栏板的宽度不足。')
    def data(self):
        o=self.o
        k=self.scale
        return dict(qq_status='study_05_qing_joinery',qq_plan='NDL 1058875 fig.492',
                    qq_posts=len(self.posts),qq_door_z_m=self.door_z*k,qq_post_d_m=o['postd']*k,
                    qq_front_m=self.front*k,qq_rear_m=self.rear*k,qq_side_m=self.side*k,
                    qq_underside_m=(self.base+o['clearance'])*k,qq_over_m=o['over']*k,
                    qq_young_rush_m=self.rush*sqrt(2.)*k,qq_old_rush_m=self.rush*sqrt(2.)*k*2/3,
                    qq_front_brackets='4 5 6 5 4',qq_scale=float(k),
                    qq_width_m=2*self.A*k,qq_depth_m=2*self.D*k,qq_terrace_m=float(o['baseh']),
                    qq_eave_m=(self.base+o['eaves'])*k,qq_ridge_m=(self.base+o['ridge'])*k,
                    qq_top_m=(self.base+o['ridge']+o['chi'])*k,
                    qq_central_steps=int(o['levels']),qq_side_steps=int(o['wings']),
                    qq_after_scale=' | '.join('%.3f'%((b-a)*k) for a,b in zip(self.X,self.X[1:])),
                    qq_x_m=' '.join('%.4f'%(x*k) for x in self.X),
                    qq_z_m=' '.join('%.4f'%(z*k) for z in self.Z),
                    qq_anchor=('ito_shaku_hypothesis','approx_height_hypothesis')[o['anchor']])
