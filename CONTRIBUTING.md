# 参与开发 · Contributing

[中文首页](README.md) · [English home](README.en.md) · [License](LICENSE)

欢迎提交可复现的问题和改进。请在 [Issues](https://github.com/chris0214/NaArch/issues) 里写明 Houdini 版本、系统、示例文件、修改的参数、预期结果与实际结果。遇到穿插或悬空时，请附同一角度的近景和能看清所在开间的全景。

For a bug report, include your Houdini version, OS, example filename, changed parameters, expected result and actual result. For a contact or overlap problem, include both the joint and a wider view showing which bay it belongs to.

## 源码入口 · Source map

| 内容 / Scope | 入口 / Entry |
| --- | --- |
| 亭榭与屋顶 / Roofs and pavilions | [roof.py](src/roof.py) · [build.py](src/build.py) |
| 唐式木构 / Tang timber | [tang](src/tang/) · [build_tang.py](src/tang/build_tang.py) |
| 清式营造、装修与乾清门 / Qing assembly, fittings and study | [build_qing.py](src/qianqing/build_qing.py) · [build_study.py](src/qianqing/build_study.py) |
| 楼阁、游廊、门窗 / Towers, walkways and openings | [tower](src/tower/) · [corridor](src/corridor/) · [screen](src/screen/) |
| 园林与石作 / Gardens and stonework | [wall](src/wall/) · [paving](src/paving/) · [stone](src/stone/) · [rail](src/rail/) |
| 桥与牌坊 / Bridges and gateways | [bridge](src/bridge/) · [timber](src/timber/) |

## 检查 · Checks

从仓库根目录运行。前一组命令只用普通 Python。第一条检查本地文档链接、模块文件、贴图和脚本语法。后两条检查五种屋面组合及两种唐式柱网的外部接合。

Run from the repository root with Python 3.10 or newer. The first command checks local links, catalog coverage, texture hashes and Python syntax. The other two exercise roof seams and Tang exterior geometry.

```sh
python -B tools/check_repo.py
python -B src/seams.py
python -B src/tang/check_exterior.py
```

完整检查用 Houdini 自带的 Python 解释器 `hython`。从 Houdini 命令行环境启动独立进程，避免预先安装同名资产。检查脚本依次测试单独创建 HDA 和直接打开 HIP，比较嵌入脚本与独立节点，检查坐标、几何数量及贴图。成功后生成 `work/verification.json`。

Run the full check in a fresh Houdini command-line environment using `hython`, Houdini’s Python interpreter. Avoid preloading another copy of the assets. The script tests the standalone assets, opens the example scenes, compares embedded modules, checks finite coordinates and texture references, and writes `work/verification.json` upon success. It does not save the scenes.

```sh
hython tools/verify.py
```

## 重建唐式示例 · Rebuild the Tang examples

```sh
hython src/tang/build_tang.py --final --no-export
hython src/tang/check_tang.py --stage
```

这两条命令重建并复测 `work/tang/final/` 下的 HDA 和两个 HIP，不改发布目录。其他模块的构建入口见各自手册。修改 `src/` 后，原有 HIP 和 HDA 中嵌入的代码仍是旧版。要更新发布文件，须分别更新两处并再次验证。

The build writes an HDA and two HIPs under `work/tang/final/`. The second command tests those staged files. Editing `src/` alone leaves embedded code unchanged. When updating a distributed asset, refresh its scenes and standalone definition together, then run the full check again.

## 提交前 · Before a pull request

- 先试默认值，再改至少一个开间或尺度。注明实测过的参数组合、未验证之处和依据。几何改动请附同机位对照图。
- 保留通用生成逻辑。把样板专用取值放在预设或研究模块中，区分原始记录、换算尺寸和推定做法。
- 请阅读 [MITNC-1.1](LICENSE)。仅提交你有权按本项目许可提供的内容。发布二进制文件前检查本机路径、会话记录和第三方素材。
- Test the default and at least one changed dimension or bay count. State what you tested and what remains uncertain. Include matching views for geometry changes.
- Keep building-specific choices in presets or studies. Distinguish source measurements from conversions and inferred details.
- Read [MITNC-1.1](LICENSE). Submit only work you have the right to contribute under its terms. Check binary files for private paths, session metadata and third-party material.
