# NaArch　/　图册与工程 · Illustrated catalog

[中文](../README.md)　·　[English](../README.en.md)　·　[离线图册 / Offline gallery](index.html)

每张图对应一个生成器。表中链接可查看示例文件，使用时请下载完整仓库，保留 `examples/materials`。解压后用浏览器打开 `docs/index.html` 可浏览更多视角，查看参数和唐式木构拆解。

Each section pairs a generator with its example files. Download the whole repository to keep the textures next to the scenes. Open `docs/index.html` locally in a browser for more views and interactive timber studies. The detailed guides and parameter panels are in Chinese.

## NaTang

**唐式殿堂 · 双样板 · Tang halls**

![唐式殿堂 · 双样板 / Tang halls](images/tang/final/fo.webp)

三间歇山与七间庑殿。从两种柱网出发，分别生成铺作、明暗梁架和逐片瓦面，可切换木构与单朵斗栱。

Switch between a three-bay open hall and a seven-bay hall with an inner column ring. Isolate a bracket set or the truss above the ceiling.

[中文手册](唐式殿堂使用说明.md)　·　[NaTang.hda](../assets/otls/NaTang.hda)　·　`naroof::tang_hall::1.7`

| 示例 | Example | HIP |
| --- | --- | --- |
| 南禅寺大殿 | Nanchan type | [NaTang_Nanchan.hip](../examples/NaTang_Nanchan.hip) |
| 佛光寺东大殿 | Foguang East Hall type | [NaTang_Foguang.hip](../examples/NaTang_Foguang.hip) |

## NaQing

**清式营造 · 组合生成 · Qing assembly**

![清式营造 · 组合生成 / Qing assembly](images/qing/hall.webp)

改一次斗口，联动柱网、斗栱、梁架、屋面和门窗。可在同一柱网上分八层拼装，也可用调查尺寸测试乾清门。

Set the bracket module and column grid once. Switch individual layers on and off without moving their origins.

[中文手册](清式营造使用说明.md)　·　[NaQing.hda](../assets/otls/NaQing.hda)　·　`naroof::qing_assembly::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 三间歇山 | Three-bay hall | [NaQing.hip](../examples/NaQing.hip) |
| 乾清门联动测试 | Qianqing layout | [NaQing_Qianqing.hip](../examples/NaQing_Qianqing.hip) |

## NaQingFit

**清式门窗与天花 · Qing joinery & ceilings**

![清式门窗与天花 / Qing joinery & ceilings](images/qianqing/fit.webp)

按柱距、柱径和枋下净高排实榻门、槛窗和井口天花。门扇带着五金转动，可做单件，也能排三间、五间和七间。

Fit panel doors, lattice windows, hardware and ceiling coffers to a bay.

[中文手册](清式门窗与天花使用说明.md)　·　[NaQingFit.hda](../assets/otls/NaQingFit.hda)　·　`naroof::qing_fit::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 三间一门 | Central doorway | [NaQingFit.hip](../examples/NaQingFit.hip) |

## NaRoof_Qianqing

**乾清门 · 研究样板 · Qianqing Gate study**

![乾清门 · 研究样板 / Qianqing Gate study](images/qianqing/court.webp)

单独保留第 05 版的调查尺度、梁架和门窗。做通用清式建筑时，从清式营造的柱网开始。

Inspect the studied proportions of the gate, its paintings and timber details. Use NaQing for a new design.

[中文手册](乾清门研究.md)　·　[NaRoof_Qianqing.hda](../assets/otls/NaRoof_Qianqing.hda)　·　`naroof::qianqing_study::5.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 乾清门研究工程 | Research scene | [NaRoof_Qianqing.hip](../examples/NaRoof_Qianqing.hip) |

## NaRoof

**亭榭与屋顶 · Pavilions & roofs**

![亭榭与屋顶 / Pavilions & roofs](images/teal.webp)

庑殿、歇山和四角、六角、八角攒尖。可连同柱架和亭座一起生成。

Try a hipped, hip-and-gable or pyramidal roof. Separate the roof and frame from the base.

[中文手册](使用说明.md)　·　[NaRoof.hda](../assets/otls/NaRoof.hda)　·　`naroof::roof::3.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 亭榭主工程 | Pavilion | [NaRoof.hip](../examples/NaRoof.hip) |

## NaTower

**多层楼阁 · Towers**

![多层楼阁 / Towers](images/tower/double.webp)

做一至四层的楼阁，调收分和腰檐，选择木梯、平座、栏杆和各层门窗。

Stack floors and compare a closed upper hall with open galleries.

[中文手册](多层楼阁使用说明.md)　·　[NaTower.hda](../assets/otls/NaTower.hda)　·　`naroof::tower::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 两层歇山 | Two storeys | [NaTower.hip](../examples/NaTower.hip) |
| 三层庑殿 | Three storeys | [NaTower_Three.hip](../examples/NaTower_Three.hip) |
| 六角阁 | Hexagonal | [NaTower_Hex.hip](../examples/NaTower_Hex.hip) |
| 八角阁 | Octagonal | [NaTower_Oct.hip](../examples/NaTower_Oct.hip) |
| 敞阁 | Open gallery | [NaTower_Loft.hip](../examples/NaTower_Loft.hip) |
| 楼层分解 | Exploded floors | [NaTower_Study.hip](../examples/NaTower_Study.hip) |

## NaCorridor

**中式游廊 · Covered walkways**

![中式游廊 / Covered walkways](images/corridor/bend.webp)

沿一条线搭廊。试着移动引导点，让柱梁、坐凳和屋顶一起转弯，在高差处铺出石阶。

Choose a route before adjusting bay spacing and turns.

[中文手册](中式游廊使用说明.md)　·　[NaCorridor.hda](../assets/otls/NaCorridor.hda)　·　`naroof::corridor::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 直角折廊 | Right angle | [NaCorridor.hip](../examples/NaCorridor.hip) |
| 金瓦直廊 | Straight | [NaCorridor_Straight.hip](../examples/NaCorridor_Straight.hip) |
| 弧形曲廊 | Arc | [NaCorridor_Arc.hip](../examples/NaCorridor_Arc.hip) |
| 爬山廊 | Hillside | [NaCorridor_Hill.hip](../examples/NaCorridor_Hill.hip) |
| 自定折线 | Custom path | [NaCorridor_Path.hip](../examples/NaCorridor_Path.hip) |

## NaScreen

**门窗与墙体 · Doors, windows & walls**

![门窗与墙体 / Doors, windows & walls](images/screen/hall.webp)

按柱间尺寸布置门扇、支窗、棂格和墙面，可调开启角度。

Work with an individual opening or place a complete façade between columns.

[中文手册](门窗与墙体使用说明.md)　·　[NaScreen.hda](../assets/otls/NaScreen.hda)　·　`naroof::screen::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 三开间 | Three bays | [NaScreen.hip](../examples/NaScreen.hip) |
| 隔扇门 | Folding panels | [NaScreen_Door.hip](../examples/NaScreen_Door.hip) |
| 支摘窗 | Lattice windows | [NaScreen_Window.hip](../examples/NaScreen_Window.hip) |
| 墙体 | Wall | [NaScreen_Wall.hip](../examples/NaScreen_Wall.hip) |
| 厅堂试装 | Hall assembly | [NaScreen_Hall.hip](../examples/NaScreen_Hall.hip) |

## NaWall

**院墙与园林门洞 · Garden walls**

![院墙与园林门洞 / Garden walls](images/wall/court.webp)

沿折线布置粉墙黛瓦，在墙上开月洞门、海棠门、八角门和圆角方门。试着移动门心，看两边怎样重新排窗。

Cut shaped openings along a garden wall or enclose a courtyard.

[中文手册](院墙与园林门洞使用说明.md)　·　[NaWall.hda](../assets/otls/NaWall.hda)　·　`naroof::wall::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 月洞门 | Moon gate | [NaWall.hip](../examples/NaWall.hip) |
| 海棠门 | Begonia gate | [NaWall_Begonia.hip](../examples/NaWall_Begonia.hip) |
| 八角门 | Octagonal gate | [NaWall_Oct.hip](../examples/NaWall_Oct.hip) |
| 四式漏窗 | Openwork windows | [NaWall_Window.hip](../examples/NaWall_Window.hip) |
| 折线院墙 | Wall path | [NaWall_Path.hip](../examples/NaWall_Path.hip) |
| 六角亭合院 | Pavilion courtyard | [NaWall_Court.hip](../examples/NaWall_Court.hip) |

## NaPave

**园林铺地与园路 · Garden paving**

![园林铺地与园路 / Garden paving](images/paving/lotus.webp)

青石板、金砖、冰裂纹和散铺卵石都可以逐块生成。移动园路折线，看看团花和围边怎样随弯道排布。

Lay a pattern in a court, around a pavilion or along a winding path.

[中文手册](园林铺地与园路使用说明.md)　·　[NaPave.hda](../assets/otls/NaPave.hda)　·　`naroof::paving::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 莲瓣团花 | Lotus medallion | [NaPave.hip](../examples/NaPave.hip) |
| 青石板 | Flagstones | [NaPave_Stone.hip](../examples/NaPave_Stone.hip) |
| 金砖方铺 | Square bricks | [NaPave_Brick.hip](../examples/NaPave_Brick.hip) |
| 卵石梅花 | Plum blossom | [NaPave_Pebble.hip](../examples/NaPave_Pebble.hip) |
| 三弯园路 | Winding path | [NaPave_Path.hip](../examples/NaPave_Path.hip) |
| 六角亭铺地 | Pavilion court | [NaPave_Court.hip](../examples/NaPave_Court.hip) |

## NaStone

**石阶与须弥座 · Stairs & plinths**

![石阶与须弥座 / Stairs & plinths](images/stone/terrace.webp)

单独做石阶、御路和台基，也可对照亭座、桥头的组合方式。

Match steps and carved mouldings to a terrace or a bridge landing.

[中文手册](石阶与须弥座使用说明.md)　·　[NaStone.hda](../assets/otls/NaStone.hda)　·　`naroof::stone::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 单层台基 | Platform | [NaStone.hip](../examples/NaStone.hip) |
| 精雕石阶 | Carved stairs | [NaStone_Steps.hip](../examples/NaStone_Steps.hip) |
| 双层台基 | Two tiers | [NaStone_Double.hip](../examples/NaStone_Double.hip) |
| 亭座 | Pavilion base | [NaStone_Court.hip](../examples/NaStone_Court.hip) |
| 桥头 | Bridge landing | [NaStone_Bridge.hip](../examples/NaStone_Bridge.hip) |

## NaRail

**汉白玉栏杆 · Marble balustrades**

![汉白玉栏杆 / Marble balustrades](images/rail/relief.webp)

排布望柱与栏板，沿直线、转角、台阶或亭座边缘留出入口。

Adjust post spacing, carved panels and end treatments.

[中文手册](汉白玉栏杆使用说明.md)　·　[NaRail.hda](../assets/otls/NaRail.hda)　·　`naroof::stone_rail::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 石栏主工程 | Balustrade | [NaRail.hip](../examples/NaRail.hip) |
| 六角亭试装 | Hexagonal pavilion | [NaRail_Court.hip](../examples/NaRail_Court.hip) |

## NaPaifang

**牌坊 · Paifang gateways**

![牌坊 / Paifang gateways](images/timber/gate.webp)

从一间二柱到五间六柱，选楼顶式或冲天式。题字可改，正反两面都有立体字。

Set the bay count, upper roofs and plaque. The inscription uses a local font.

[中文手册](木桥廊桥与牌坊使用说明.md)　·　[NaPaifang.hda](../assets/otls/NaPaifang.hda)　·　`naroof::paifang::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 三间金瓦 | Three bays | [NaPaifang.hip](../examples/NaPaifang.hip) |
| 听雨小坊 | Single bay | [NaPaifang_Single.hip](../examples/NaPaifang_Single.hip) |
| 冲天式石坊 | Stone gateway | [NaPaifang_Five.hip](../examples/NaPaifang_Five.hip) |

## NaBridge

**石桥 · Stone bridges**

![石桥 / Stone bridges](images/bridge/multi.webp)

从平梁到多孔拱桥，调桥面宽度、孔数和两侧石栏。

Compare a flat deck with one or more arches and the corresponding rail layout.

[中文手册](石桥使用说明.md)　·　[NaBridge.hda](../assets/otls/NaBridge.hda)　·　`naroof::bridge::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 单孔拱桥 | Single arch | [NaBridge.hip](../examples/NaBridge.hip) |
| 平桥 | Flat deck | [NaBridge_Flat.hip](../examples/NaBridge_Flat.hip) |
| 多孔拱桥 | Three arches | [NaBridge_Multi.hip](../examples/NaBridge_Multi.hip) |

## NaWoodBridge

**木桥 · Timber bridges**

![木桥 / Timber bridges](images/timber/wood.webp)

朱漆单跨拱桥或栗木平桥。调整桥面起伏，再换桥下木拱和排桩。桥面、桥台、木构和栏杆可以分开输出。

Compare curved and straight spans with timber supports and railings.

[中文手册](木桥廊桥与牌坊使用说明.md)　·　[NaWoodBridge.hda](../assets/otls/NaWoodBridge.hda)　·　`naroof::wood_bridge::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 朱漆拱桥 | Arched | [NaWoodBridge.hip](../examples/NaWoodBridge.hip) |
| 栗木平桥 | Flat | [NaWoodBridge_Flat.hip](../examples/NaWoodBridge_Flat.hip) |

## NaCoveredBridge

**廊桥 · Covered bridges**

![廊桥 / Covered bridges](images/timber/covered.webp)

桥下按跨数排拱，桥上按柱距排廊。左右两侧都能单独选择长凳、回纹坐凳或直棂栏杆。

Inspect how deck, posts and roof meet across one or two spans.

[中文手册](木桥廊桥与牌坊使用说明.md)　·　[NaCoveredBridge.hda](../assets/otls/NaCoveredBridge.hda)　·　`naroof::covered_bridge::1.0`

| 示例 | Example | HIP |
| --- | --- | --- |
| 青瓦双跨 | Two spans | [NaCoveredBridge.hip](../examples/NaCoveredBridge.hip) |
| 溪上单跨 | Single span | [NaCoveredBridge_Creek.hip](../examples/NaCoveredBridge_Creek.hip) |
