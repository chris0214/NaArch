"""Assembly and stable material/part names for the Qianqingmen study."""
if 'Grid' not in globals():
    from polychrome import PIGMENT
    from survey import PARAMS,HELP,Grid,defaults
    from roof_study import SouthRoof
    from court import stonework
    from joinery import columns,frame,screen,ceiling
    import roof,qingfit

WOOD={
 'post_tip':(.081,.192,.149),'ridge_purlin':(.222,.048,.022),
 'seat_pillar':(.064,.222,.149),'seat_corner':(.063,.168,.122),'seat_field':(.027,.083,.157),
 'dou_ear':(.107,.218,.154),'sheng':(.035,.105,.184),'wing_sheng':(.063,.245,.167),
 'upper_sheng':(.035,.183,.136),'wing_dou':(.024,.125,.188),'corner_dou':(.046,.149,.192),
 'corner_wing':(.032,.199,.138),'return_arm':(.083,.225,.145),'return_upper':(.045,.147,.189),
 'brace':(.039,.14,.101),'pillar_end':(.055,.162,.132),'through_cap':(.037,.157,.143),
 'diagonal_ang':(.391,.065,.032),'return_ang':(.261,.056,.026),'diagonal':(.043,.142,.163),
 'return_cap':(.079,.193,.142),'tail_scroll':(.09,.198,.16),'head_round':(.016,.041,.171),
 'heel':(.087,.159,.137),'knee_leaf':(.456,.302,.108),'knee_vein':(.583,.413,.166),
 'gold_return':(.192,.041,.017),'gold_post':(.211,.043,.018),'gold_seat':(.318,.082,.022),
 'hall_beam':(.218,.045,.019),'hall_seat':(.121,.094,.052),'in_arm':(.053,.161,.142),
 'in_tail':(.061,.187,.149),'in_plate':(.059,.141,.125),'jack':(.207,.045,.021),
 'angle_tip':(.087,.211,.174),'old_angle':(.205,.046,.017),'young_angle':(.33,.081,.026),
 'big_lian':(.039,.132,.123),'small_lian':(.067,.152,.139),'lian_bead':(.288,.119,.033),
 'head_border':(.029,.111,.122),'head_field':(.027,.164,.128),'head_core':(.207,.099,.04),
 'fist':(.245,.037,.02),'bare_tip':(.22,.044,.019),
 'post':(.429,.029,.016),'inner':(.334,.019,.011),'vermilion':(.418,.026,.017),
 'door':(.307,.014,.008),'trim':(.379,.029,.015),'lattice':(.254,.019,.009),
 'side_wall':(.422,.062,.029),'jambwall':(.299,.031,.017),'divider':(.247,.018,.012),
 'head':(.15,.022,.011),'tail':(.122,.197,.155),
 'tie':(.043,.117,.113),'field':(.019,.079,.12),'panel':(.022,.141,.113),
 'small_tie':(.031,.132,.118),'plate':(.014,.052,.138),'cushion':(.028,.089,.131),
 'out_plate':(.037,.133,.18),'knee':(.027,.061,.082),'ang':(.111,.041,.019),
 'dou':(.073,.158,.121),'gong':(.041,.112,.143),'out_arm':(.058,.173,.139),
 'upper_arm':(.055,.152,.113),'tip':(.042,.103,.145),'arm_end':(.076,.226,.189),
 'purlin':(.201,.032,.016),'cantilever':(.038,.145,.116),'ridge_binder':(.06,.152,.145),
 'fly':(.125,.155,.099),'rafter':(.22,.044,.019),'upper_rafter':(.207,.045,.021),
 'backing':(.018,.048,.058),'jade':(.104,.246,.192),'eave_trim':(.075,.172,.159),'bead':(.078,.18,.148),
 'gable':(.199,.024,.012),'barge':(.202,.031,.015),'fascia':(.193,.041,.021)
}
TILES={'pan':(.322,.114,.011),'cover':(.669,.247,.019),'disc':(.774,.322,.039),
       'drip':(.588,.194,.024),'ridge_base':(.532,.183,.017),
       'ridge_cap':(.837,.343,.031),'ridge_band':(.622,.212,.027),
       'ridge_bed':(.255,.127,.051),
       'chi':(.591,.218,.019),'chi_base':(.548,.182,.018),'chi_tail':(.611,.219,.021),
       'chi_hilt':(.632,.236,.022),'chi_roll':(.753,.293,.041),'chi_flute':(.784,.307,.038),
       'chi_snout':(.72,.262,.026),'chi_lip':(.682,.241,.02),'chi_bead':(.826,.331,.034)}
def look(section,key,plain=False):
    if plain: return 'Clay',(.54,.525,.49)
    if key.startswith('ink_'):
        pigment=key[4:]
        return ('Brass' if pigment in ('gold','pale') else 'Wood'),PIGMENT[pigment]
    if section=='court':
        if key in ('paving','paving_alt','bed'):
            return 'Stone',(.33,.313,.289) if key=='paving' else (.294,.279,.254)
        return 'Marble',(.627,.599,.545)
    if section in ('enclosure','ceiling'):
        finish=qingfit.look(key)
        if finish:return finish
    if key=='strap':return 'Brass',(.391,.189,.029)
    if key=='chain':return 'Brass',(.057,.044,.027)
    if key=='foot': return 'Marble',(.456,.449,.401)
    if key=='glass': return 'Glass',(.046,.066,.067)
    if key in ('brick','brick_face','kick','threshold'): return 'Stone',(.275,.255,.228)
    if key in ('band','line','dot','stud','gable_line','carving','boss','head_keyline','knee_rim','ang_edge'):
        return 'Brass',(.724,.404,.094)
    if key.startswith('ridge_') and key.endswith(('_ochre','_light')):
        parent,tone=key.rsplit('_',1)
        return 'Tile',tuple(c*(.78 if tone=='ochre' else 1.11) for c in TILES[parent])
    if key.startswith(('cover_','pan_')):
        base,tone=key.split('_')
        gain={'ochre':(.72,.739,.87),'amber':(.87,.856,.88),'light':(1.094,1.124,1.04)}[tone]
        return 'Tile',tuple(c*s for c,s in zip(TILES[base],gain))
    if key in TILES: return 'Tile',TILES[key]
    if key=='deck': return 'Wood',(.124,.028,.018)
    return 'Wood',WOOD.get(key,(.222,.049,.024))

def build(o):
    g=Grid(o)
    r=SouthRoof(g)
    r.fit=qingfit.new_stats()
    parts=[]
    pick=o['pick']
    for section,options,make in [
        ('court',(0,1,2,6),lambda:stonework(g)),
        ('columns',(0,2,3,6,8,9),lambda:columns(g,r)),
        ('frame',(0,3,6,9,12,13,14),lambda:frame(g,r)),
        ('enclosure',(0,4,6,15,16),lambda:screen(g,r)),
        ('ceiling',(0,8,17) if o['ceiling'] else (8,17),lambda:ceiling(g,r)),
        ('timber',(0,5,7,9),lambda:r.make(True,pick==9)),
        ('tiles',(0,5,10,11),lambda:r.make(False))
    ]:
        if pick not in options: continue
        m=make()
        dy=0. if section=='court' else g.base
        k=g.scale
        m.points=[(x*k,(y+dy)*k,z*k) for x,y,z in m.points]
        parts.append((section,m))
    return parts,g,r
