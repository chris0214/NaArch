# NaArch ｜ 中式古建筑生成器

**简体中文** · [English](README.en.md)　　[下载完整工程](https://github.com/chris0214/NaArch/archive/refs/heads/main.zip) · [查看全部 52 个示例](docs/CATALOG.md) · [参与开发](CONTRIBUTING.md)

NaArch 是一套用于 Houdini 的中式古建筑生成器。可以从一座殿堂开始，改开间、进深和出檐，也可以只取一朵斗栱、一段石栏或一座桥，放进自己的场景。

[![唐式七间庑殿，佛光寺东大殿型](docs/images/tang/final/fo.webp)](docs/唐式殿堂使用说明.md)

*七间庑殿 · 佛光寺东大殿型*　[打开对应工程](examples/NaTang_Foguang.hip) · [查看木构](docs/images/tang/final/foframe.webp) · [查看檐下](docs/images/tang/final/fobelow.webp)

## 先拆开一座殿

1. 下载并完整解压。用 Houdini 打开 [NaTang_Nanchan.hip](examples/NaTang_Nanchan.hip)，选中物体层的 `/obj/NaTang`。示例已内嵌生成器，直接调中文面板即可。
2. 在 **几何精度** 里选择 **推敲体量 · 简瓦**，把 **参考殿型** 从三间歇山切到七间庑殿。观察屋面、内柱和出檐怎样一起变化。
3. 在 **分层输出 → 观察范围** 里选 **露明木构**，卸去瓦面和围护。再选 **转角铺作 · 正侧与角昂**，单看两面屋檐如何在角柱上相接。

| 卸去瓦面后的柱网与梁架 | 转角铺作与翼角椽 |
| --- | --- |
| [![七间殿木架](docs/images/tang/final/foframe.webp)](docs/images/tang/final/foframe.webp) | [![从檐下看转角](docs/images/tang/final/fobelow.webp)](docs/images/tang/final/fobelow.webp) |

清式建筑从 [NaQing.hip](examples/NaQing.hip) 开始。选中 `/obj/NaQing`，在 **斗口与柱网** 中把 **斗口宽** 从 84 改到 96 毫米，三间柱心总宽随之从 14.784 增至 16.896 米。若只想加宽中间一间，保留斗口宽，改 **明间档数**。详见[清式营造手册](docs/清式营造使用说明.md)。

## 更多实模

| [清式三间歇山](docs/CATALOG.md#naqing) | [三间牌坊](docs/CATALOG.md#napaifang) |
| --- | --- |
| [![清式建筑](docs/images/qing/hall.webp)](docs/images/qing/hall.webp) | [![三间牌坊](docs/images/timber/gate.webp)](docs/images/timber/gate.webp) |
| **[三孔石拱桥](docs/CATALOG.md#nabridge)** | **[双跨廊桥](docs/CATALOG.md#nacoveredbridge)** |
| [![石拱桥](docs/images/bridge/multi.webp)](docs/images/bridge/multi.webp) | [![廊桥](docs/images/timber/covered.webp)](docs/images/timber/covered.webp) |

[在线图册](docs/CATALOG.md)按模块列出工程文件。解压后用浏览器打开 `docs/index.html`，可以离线切换视角、查参数、拆看唐式榫卯。效果图使用 Houdini 输出的模型，在 Blender Cycles 中另配灯光和材质。Houdini 视口主要显示构件底色。

## 选一个起点

15 个通用工具和 1 个乾清门研究样板各有独立文件。**HIP** 是能直接打开的示例工程，**HDA** 是能装进自己工程的 Houdini 数字资产。每行列出一个入门示例，点击模块名查看其余变体。

| 模块 | 示例 HIP | 独立 HDA | 中文手册 |
| --- | --- | --- | --- |
| [唐式殿堂 · 双样板](docs/CATALOG.md#natang) | [NaTang_Nanchan.hip](examples/NaTang_Nanchan.hip) | [NaTang](assets/otls/NaTang.hda) | [参数与用法](docs/唐式殿堂使用说明.md) |
| [清式营造 · 组合生成](docs/CATALOG.md#naqing) | [NaQing.hip](examples/NaQing.hip) | [NaQing](assets/otls/NaQing.hda) | [参数与用法](docs/清式营造使用说明.md) |
| [清式门窗与天花](docs/CATALOG.md#naqingfit) | [NaQingFit.hip](examples/NaQingFit.hip) | [NaQingFit](assets/otls/NaQingFit.hda) | [参数与用法](docs/清式门窗与天花使用说明.md) |
| [乾清门 · 研究样板](docs/CATALOG.md#naroof_qianqing) | [NaRoof_Qianqing.hip](examples/NaRoof_Qianqing.hip) | [NaRoof_Qianqing](assets/otls/NaRoof_Qianqing.hda) | [参数与用法](docs/乾清门研究.md) |
| [亭榭与屋顶](docs/CATALOG.md#naroof) | [NaRoof.hip](examples/NaRoof.hip) | [NaRoof](assets/otls/NaRoof.hda) | [参数与用法](docs/使用说明.md) |
| [多层楼阁](docs/CATALOG.md#natower) | [NaTower.hip](examples/NaTower.hip) | [NaTower](assets/otls/NaTower.hda) | [参数与用法](docs/多层楼阁使用说明.md) |
| [中式游廊](docs/CATALOG.md#nacorridor) | [NaCorridor.hip](examples/NaCorridor.hip) | [NaCorridor](assets/otls/NaCorridor.hda) | [参数与用法](docs/中式游廊使用说明.md) |
| [门窗与墙体](docs/CATALOG.md#nascreen) | [NaScreen.hip](examples/NaScreen.hip) | [NaScreen](assets/otls/NaScreen.hda) | [参数与用法](docs/门窗与墙体使用说明.md) |
| [院墙与园林门洞](docs/CATALOG.md#nawall) | [NaWall.hip](examples/NaWall.hip) | [NaWall](assets/otls/NaWall.hda) | [参数与用法](docs/院墙与园林门洞使用说明.md) |
| [园林铺地与园路](docs/CATALOG.md#napave) | [NaPave.hip](examples/NaPave.hip) | [NaPave](assets/otls/NaPave.hda) | [参数与用法](docs/园林铺地与园路使用说明.md) |
| [石阶与须弥座](docs/CATALOG.md#nastone) | [NaStone.hip](examples/NaStone.hip) | [NaStone](assets/otls/NaStone.hda) | [参数与用法](docs/石阶与须弥座使用说明.md) |
| [汉白玉栏杆](docs/CATALOG.md#narail) | [NaRail.hip](examples/NaRail.hip) | [NaRail](assets/otls/NaRail.hda) | [参数与用法](docs/汉白玉栏杆使用说明.md) |
| [牌坊](docs/CATALOG.md#napaifang) | [NaPaifang.hip](examples/NaPaifang.hip) | [NaPaifang](assets/otls/NaPaifang.hda) | [参数与用法](docs/木桥廊桥与牌坊使用说明.md) |
| [石桥](docs/CATALOG.md#nabridge) | [NaBridge.hip](examples/NaBridge.hip) | [NaBridge](assets/otls/NaBridge.hda) | [参数与用法](docs/石桥使用说明.md) |
| [木桥](docs/CATALOG.md#nawoodbridge) | [NaWoodBridge.hip](examples/NaWoodBridge.hip) | [NaWoodBridge](assets/otls/NaWoodBridge.hda) | [参数与用法](docs/木桥廊桥与牌坊使用说明.md) |
| [廊桥](docs/CATALOG.md#nacoveredbridge) | [NaCoveredBridge.hip](examples/NaCoveredBridge.hip) | [NaCoveredBridge](assets/otls/NaCoveredBridge.hda) | [参数与用法](docs/木桥廊桥与牌坊使用说明.md) |

### 放进自己的工程

在 Houdini 的 **Assets → Install Asset Library** 里选择 `assets/otls/` 下需要的 HDA，进入 Geometry 对象，在几何节点网络中按 Tab 搜索相应工具。找不到时，可在[图册](docs/CATALOG.md)核对完整节点类型。NaArch 沿用原工程的 `naroof::` 类型名，方便旧场景识别。

- **环境**　已在 Windows、Houdini 22.0.368 的后台进程验证。长度单位为米，Y 轴向上。其他版本与系统尚未验证。
- **贴图和题字**　移动示例时，把 `examples/materials/` 与 HIP 放在同一层。牌坊默认使用 Windows 楷体，缺字时可指定自己的中文字体或清空题字。
- **精度**　唐式三间和七间示例在标准档分别约有 25 万和 80 万个面。先用简瓦调比例，最后切到逐片瓦或近景档。用于实时场景前请按目标平台检查面数、材质和碰撞。
- **适用范围**　唐式按构件模数和柱网推演，清式用斗口联动各层。南禅寺、佛光寺东大殿和乾清门用于研究与测试。手册区分资料取值和推定做法，模型用于场景美术与构造观察，不可直接作为修缮、下料或结构安全依据。

## 源码与许可

[生成算法和构建脚本](src/) · [验证工具](tools/) · [贡献指南](CONTRIBUTING.md) · [第三方素材](THIRD_PARTY_NOTICES.md)

NaArch 采用 [MIT + No Capture 1.1](LICENSE)（`LicenseRef-MITNC-1.1`）。这是源码可见许可，限制特定主体及用途，不符合 [OSI 开源定义](https://opensource.org/osd)。符合条款的使用者可以商用。分发前请阅读许可全文，保留所需声明。随附的 Poly Haven 贴图沿用 CC0。
