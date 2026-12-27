# NaArch

Build traditional Chinese architecture in Houdini, from a complete timber hall to a single roof, bracket set, balustrade or bridge.

[Download ZIP](https://github.com/chris0214/NaArch/archive/refs/heads/main.zip) · [Gallery and 52 example scenes](docs/CATALOG.md) · [简体中文](README.md)

[![Seven-bay Tang hall based on the East Hall of Foguang Temple](docs/images/tang/final/fo.webp)](docs/CATALOG.md#natang)

## Getting started

**Open an example.** Extract the ZIP, open `examples/NaTang_Foguang.hip` in Houdini and select `/obj/NaTang`. To see the timber frame beneath the roof, choose **分层输出 → 观察范围 → 露明木构** (Layers → View → Exposed frame).

All scenes in `examples/` have the tools built in. If you move a `.hip` file, keep the `materials/` folder beside it.

**Use a tool in your own scene.** Choose **Assets → Install Asset Library** and select an `.hda` file from `assets/otls/`. Inside a Geometry node, press Tab and search for the tool by name.

| [Tang timber frame](docs/CATALOG.md#natang) | [Corner brackets](docs/唐式殿堂使用说明.md) |
| --- | --- |
| [![Timber frame with the roof removed](docs/images/tang/final/foframe.webp)](docs/CATALOG.md#natang) | [![Corner brackets seen from below](docs/images/tang/final/fobelow.webp)](docs/唐式殿堂使用说明.md) |
| **[Qing hall](docs/CATALOG.md#naqing)** | **[Stone bridge](docs/CATALOG.md#nabridge)** |
| [![Three-bay Qing hall](docs/images/qing/hall.webp)](docs/CATALOG.md#naqing) | [![Three-arch stone bridge](docs/images/bridge/multi.webp)](docs/CATALOG.md#nabridge) |

Images rendered in Blender Cycles. Open `docs/index.html` locally for more views and interactive joinery studies.

Windows · Houdini 22.0.368 · Chinese parameter labels · [MITNC 1.1](LICENSE) · [Asset credits](THIRD_PARTY_NOTICES.md)
