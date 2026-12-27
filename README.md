# NaArch

用 Houdini 搭中式古建筑。可以从整座殿堂开始，也可以单独做屋顶、斗栱、栏杆和桥。

[下载工程](https://github.com/chris0214/NaArch/archive/refs/heads/main.zip) · [图册与 52 个示例](docs/CATALOG.md) · [English](README.en.md)

[![唐式七间庑殿，参考佛光寺东大殿](docs/images/tang/final/fo.webp)](docs/CATALOG.md#natang)

## 使用

**试用示例**　解压后，用 Houdini 打开 `examples/NaTang_Foguang.hip`，选中 `/obj/NaTang`。在「分层输出 → 观察范围」里选「露明木构」，就能看到屋顶下的梁架。

所有示例都自带生成器，不用另装。移动示例时，把 `materials/` 文件夹和 `.hip` 文件放在一起。

**在自己的工程里使用**　点 **Assets → Install Asset Library**，选择 `assets/otls/` 下的 `.hda` 文件。进入 Geometry 节点，按 Tab 搜索工具名。

| [唐式梁架](docs/CATALOG.md#natang) | [转角斗栱](docs/唐式殿堂使用说明.md) |
| --- | --- |
| [![卸去屋面的木构架](docs/images/tang/final/foframe.webp)](docs/CATALOG.md#natang) | [![从檐下看转角斗栱](docs/images/tang/final/fobelow.webp)](docs/唐式殿堂使用说明.md) |
| **[清式歇山](docs/CATALOG.md#naqing)** | **[三孔石桥](docs/CATALOG.md#nabridge)** |
| [![清式三间歇山](docs/images/qing/hall.webp)](docs/CATALOG.md#naqing) | [![三孔石拱桥](docs/images/bridge/multi.webp)](docs/CATALOG.md#nabridge) |

效果图用 Blender Cycles 渲染。解压后用浏览器打开 `docs/index.html`，可以看更多角度，也能拆看榫卯。

Windows · Houdini 22.0.368 · 中文参数面板 · [MITNC 1.1](LICENSE) · [素材来源](THIRD_PARTY_NOTICES.md)
