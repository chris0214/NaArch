# NaArch · Procedural Chinese Architecture for Houdini

[简体中文](README.md) · **English**　　[Download the project](https://github.com/chris0214/NaArch/archive/refs/heads/main.zip) · [Browse all 52 scenes](docs/CATALOG.md) · [Contribute](CONTRIBUTING.md)

Build a temple hall from a column grid, inspect a single corner bracket, or add a marble balustrade to a bridge. NaArch gives each structure its own Houdini generator. Change the bay spacing or the eaves and the connected parts update together.

[![Seven-bay Tang hall with a hipped roof, based on the East Hall of Foguang Temple](docs/images/tang/final/fo.webp)](docs/CATALOG.md#natang)

*Seven-bay Tang hall · Foguang East Hall type*　[Scene](examples/NaTang_Foguang.hip) · [Timber frame](docs/images/tang/final/foframe.webp) · [Under the eaves](docs/images/tang/final/fobelow.webp)

## Look inside a hall

1. Extract the entire download. Open [NaTang_Nanchan.hip](examples/NaTang_Nanchan.hip) in Houdini and select `/obj/NaTang` at object level. The scene embeds the generator. The panel labels are in Chinese.
2. Under **几何精度** (geometry detail), choose **推敲体量 · 简瓦** (simplified tiles). Switch **参考殿型** (hall type) from Nanchan to Foguang. Watch the inner columns and the roof change as you move from three to seven bays.
3. Under **分层输出 → 观察范围** (layers → view), select **露明木构** to expose the frame. Choose **转角铺作 · 正侧与角昂** to see how the brackets from two sides meet at a corner post.

| Column grid and timber frame | Bracket sets and corner rafters |
| --- | --- |
| [![Frame with roofing removed](docs/images/tang/final/foframe.webp)](docs/images/tang/final/foframe.webp) | [![Corner viewed from below](docs/images/tang/final/fobelow.webp)](docs/images/tang/final/fobelow.webp) |

For a Qing hall, open [NaQing.hip](examples/NaQing.hip) and select `/obj/NaQing`. In **斗口与柱网**, change **斗口宽** (the reference bracket dimension) from 84 to 96 mm. The width across the three bays grows from 14.784 to 16.896 m, measured between column centres. To widen only the central bay, keep the module fixed and adjust **明间档数** (intervals in the central bay).

## More examples

| [Qing hall](docs/CATALOG.md#naqing) | [Paifang gateway](docs/CATALOG.md#napaifang) |
| --- | --- |
| [![Qing hip-and-gable hall](docs/images/qing/hall.webp)](docs/images/qing/hall.webp) | [![Three-bay gateway](docs/images/timber/gate.webp)](docs/images/timber/gate.webp) |
| **[Stone arch bridge](docs/CATALOG.md#nabridge)** | **[Covered bridge](docs/CATALOG.md#nacoveredbridge)** |
| [![Three stone arches](docs/images/bridge/multi.webp)](docs/images/bridge/multi.webp) | [![Two-span covered bridge](docs/images/timber/covered.webp)](docs/images/timber/covered.webp) |

Use the [illustrated catalog](docs/CATALOG.md) to find a scene. Open `docs/index.html` locally for additional views, parameter notes and interactive joinery studies. The images show geometry exported from Houdini with separate lighting and materials in Blender Cycles. Expect simpler colours in the viewport.

## Choose a generator

The collection includes 15 reusable tools and one study of Qianqing Gate. **HIP** files are example scenes. **HDA** files are Houdini Digital Assets you can install in your own projects. Each row links to one starting scene. Select the module name for all variants.

| Module | Example HIP | Standalone HDA | Chinese manual |
| --- | --- | --- | --- |
| [Tang halls](docs/CATALOG.md#natang) | [NaTang_Nanchan.hip](examples/NaTang_Nanchan.hip) | [NaTang](assets/otls/NaTang.hda) | [Guide](docs/唐式殿堂使用说明.md) |
| [Qing assembly](docs/CATALOG.md#naqing) | [NaQing.hip](examples/NaQing.hip) | [NaQing](assets/otls/NaQing.hda) | [Guide](docs/清式营造使用说明.md) |
| [Qing joinery & ceilings](docs/CATALOG.md#naqingfit) | [NaQingFit.hip](examples/NaQingFit.hip) | [NaQingFit](assets/otls/NaQingFit.hda) | [Guide](docs/清式门窗与天花使用说明.md) |
| [Qianqing Gate study](docs/CATALOG.md#naroof_qianqing) | [NaRoof_Qianqing.hip](examples/NaRoof_Qianqing.hip) | [NaRoof_Qianqing](assets/otls/NaRoof_Qianqing.hda) | [Guide](docs/乾清门研究.md) |
| [Pavilions & roofs](docs/CATALOG.md#naroof) | [NaRoof.hip](examples/NaRoof.hip) | [NaRoof](assets/otls/NaRoof.hda) | [Guide](docs/使用说明.md) |
| [Towers](docs/CATALOG.md#natower) | [NaTower.hip](examples/NaTower.hip) | [NaTower](assets/otls/NaTower.hda) | [Guide](docs/多层楼阁使用说明.md) |
| [Covered walkways](docs/CATALOG.md#nacorridor) | [NaCorridor.hip](examples/NaCorridor.hip) | [NaCorridor](assets/otls/NaCorridor.hda) | [Guide](docs/中式游廊使用说明.md) |
| [Doors, windows & walls](docs/CATALOG.md#nascreen) | [NaScreen.hip](examples/NaScreen.hip) | [NaScreen](assets/otls/NaScreen.hda) | [Guide](docs/门窗与墙体使用说明.md) |
| [Garden walls](docs/CATALOG.md#nawall) | [NaWall.hip](examples/NaWall.hip) | [NaWall](assets/otls/NaWall.hda) | [Guide](docs/院墙与园林门洞使用说明.md) |
| [Garden paving](docs/CATALOG.md#napave) | [NaPave.hip](examples/NaPave.hip) | [NaPave](assets/otls/NaPave.hda) | [Guide](docs/园林铺地与园路使用说明.md) |
| [Stairs & plinths](docs/CATALOG.md#nastone) | [NaStone.hip](examples/NaStone.hip) | [NaStone](assets/otls/NaStone.hda) | [Guide](docs/石阶与须弥座使用说明.md) |
| [Marble balustrades](docs/CATALOG.md#narail) | [NaRail.hip](examples/NaRail.hip) | [NaRail](assets/otls/NaRail.hda) | [Guide](docs/汉白玉栏杆使用说明.md) |
| [Paifang gateways](docs/CATALOG.md#napaifang) | [NaPaifang.hip](examples/NaPaifang.hip) | [NaPaifang](assets/otls/NaPaifang.hda) | [Guide](docs/木桥廊桥与牌坊使用说明.md) |
| [Stone bridges](docs/CATALOG.md#nabridge) | [NaBridge.hip](examples/NaBridge.hip) | [NaBridge](assets/otls/NaBridge.hda) | [Guide](docs/石桥使用说明.md) |
| [Timber bridges](docs/CATALOG.md#nawoodbridge) | [NaWoodBridge.hip](examples/NaWoodBridge.hip) | [NaWoodBridge](assets/otls/NaWoodBridge.hda) | [Guide](docs/木桥廊桥与牌坊使用说明.md) |
| [Covered bridges](docs/CATALOG.md#nacoveredbridge) | [NaCoveredBridge.hip](examples/NaCoveredBridge.hip) | [NaCoveredBridge](assets/otls/NaCoveredBridge.hda) | [Guide](docs/木桥廊桥与牌坊使用说明.md) |

### Use an asset in your own scene

Choose **Assets → Install Asset Library** and select an HDA from `assets/otls/`. Inside a Geometry object, press Tab and search for the tool. The [catalog](docs/CATALOG.md) lists the exact node types. NaArch retains the `naroof::` namespace for compatibility with existing scenes.

- **Environment**　Tested in headless Houdini 22.0.368 on Windows. One unit is one metre. Y is up. Other versions and platforms are unverified.
- **Textures and lettering**　Keep the `materials/` folder beside the HIP files. The gateway inscription defaults to Windows KaiTi. Choose a local Chinese font or clear the inscription if the glyphs are missing.
- **Detail**　The standard three- and seven-bay Tang scenes contain about 250,000 and 800,000 primitives respectively. Use simplified tiles while editing. Check geometry, materials and collisions before using the results in a real-time application.
- **Scope**　The Tang and Qing tools follow separate dimensional rules. Nanchan Temple, the East Hall of Foguang Temple and Qianqing Gate are study and test cases. The manuals distinguish reference dimensions from modelling assumptions. These models are intended for visualisation and study. Do not use them for construction, conservation work or structural assessment.

## Source and license

[Generator source and builds](src/) · [Verification](tools/) · [Contributing](CONTRIBUTING.md) · [Third-party assets](THIRD_PARTY_NOTICES.md)

NaArch uses [MIT + No Capture 1.1](LICENSE) (`LicenseRef-MITNC-1.1`). This source-available license restricts certain parties and uses. It does not meet the [OSI Open Source Definition](https://opensource.org/osd). Commercial use is permitted subject to the terms. Read the license and preserve the required notices when redistributing. The bundled Poly Haven textures remain CC0.
