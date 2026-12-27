from timber import WOOD,COVER,GATE
TYPES={WOOD:'naroof::wood_bridge::1.0',COVER:'naroof::covered_bridge::1.0',GATE:'naroof::paifang::1.0'}
EXAMPLES=[
 (WOOD,'','wood',dict(quality=2)),
 (WOOD,'_Flat','flat',dict(length=12.8,spans=3,support=1,drop=1.94,rise=0.,pattern=1,scheme=1,width=2.35,cap=1,space=1.52)),
 (COVER,'','covered',dict(quality=2)),
 (COVER,'_Creek','creek',dict(length=12.,spans=1,drop=3.32,arch=2.1,bay=2.4,width=3.52,scheme=1,post=2.26,left=3,right=1,lift=.445,overhang=.825)),
 (GATE,'','gate',dict(quality=2)),
 (GATE,'_Single','single',dict(opening=0,extra=False,center=4.64,scheme=0,titletext='听雨',clear=3.43)),
 (GATE,'_Five','five',dict(opening=2,shape=1,scheme=4,clear=4.78,center=5.42,flank=3.39,titletext='清风明月',columnwidth=.548,quality=2))
]
