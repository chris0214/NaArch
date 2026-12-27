"""Run in a fresh hython process. This opens scenes and never saves them."""
from hashlib import sha256
import json
from pathlib import Path

import hou
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
ASSETS = ROOT / "assets" / "otls"
NAMESPACE = "naroof::"


def require(ok, reason):
    if not ok:
        raise RuntimeError(str(reason))


def signature(definition):
    return {
        key: sha256(section.binaryContents()).hexdigest()
        for key, section in definition.sections().items()
        if "PythonModule" in key
    }


def cook(node, library, modules):
    node.cook(force=True)
    geo = node.geometry()
    for item in (node, *node.allSubChildren()):
        require(not item.errors(), (item.path(), item.errors()))
        require(not item.warnings(), (item.path(), item.warnings()))
    require(geo is not None, node.path())
    points = geo.intrinsicValue("pointcount")
    prims = geo.intrinsicValue("primitivecount")
    require(points and prims, f"Empty output at {node.path()}")
    xyz = np.frombuffer(geo.pointFloatAttribValuesAsString("P"), dtype=np.float32)
    require(np.isfinite(xyz).all(), f"Invalid coordinates at {node.path()}")
    name = node.type().name()
    if name.startswith(NAMESPACE):
        definition = node.type().definition()
        path = definition.libraryFilePath()
        if library is None:
            require(path == "Embedded", f"{name} resolved to {path}, expected Embedded")
        else:
            require(Path(path).resolve() == library, path)
        require(signature(definition) == modules[name], f"Module mismatch for {name}")
    return dict(node=node.path(), type=name, points=points, primitives=prims)


def verify_asset(file, modules):
    hou.hipFile.clear(suppress_save_prompt=True)
    hou.hda.installFile(file.as_posix())
    try:
        definitions = hou.hda.definitionsInFile(file.as_posix())
        require(len(definitions) == 1, f"Expected one definition in {file}")
        definition = definitions[0]
        name = definition.nodeTypeName()
        require(name.startswith(NAMESPACE) and name not in modules, name)
        modules[name] = signature(definition)
        require(modules[name], f"Missing PythonModule in {file}")
        obj = hou.node("/obj").createNode("geo", run_init_scripts=False)
        try:
            node = obj.createNode(name, exact_type_name=True)
            return [cook(node, file, modules)]
        finally:
            obj.destroy()
    finally:
        hou.hda.uninstallFile(file.as_posix())


def verify_scene(file, modules):
    hou.hipFile.clear(suppress_save_prompt=True)
    hou.hipFile.load(file.as_posix(), suppress_save_prompt=True)
    require(Path(hou.hipFile.path()).resolve() == file, file)
    results = []
    for obj in hou.node("/obj").children():
        if obj.type().name() != "geo" or not obj.isDisplayFlagSet():
            continue
        node = obj.displayNode()
        require(node is not None, obj.path())
        results.append(cook(node, None, modules))
    require(any(g["type"].startswith(NAMESPACE) for g in results), file)
    for parm, value in hou.fileReferences():
        if parm is None or not value or value.startswith(("$HFS", "opdef:", "op:")):
            continue
        suffix = Path(value).suffix.lower()
        if suffix in {".ttf", ".otf", ".ttc"}:
            if not Path(parm.evalAsString()).is_file():
                print(f"Optional font missing in {file.name} at {parm.path()}")
        if suffix in {".jpg", ".jpeg", ".png", ".exr", ".rat", ".bgeo", ".obj", ".fbx", ".abc", ".usd"}:
            path = Path(parm.evalAsString()).resolve()
            require(path.is_file() and path.is_relative_to(EXAMPLES), (parm.path(), value))
    return results


def main():
    assets = sorted(ASSETS.glob("*.hda"))
    scenes = sorted(EXAMPLES.glob("*.hip"))
    require(assets and scenes, "Missing assets or examples")
    preloaded = {Path(f).name for f in hou.hda.loadedFiles()} & {f.name for f in assets}
    require(not preloaded, f"Start hython in a clean directory without preloaded HDAs: {preloaded}")
    modules = {}
    report = {}
    print("Houdini", hou.applicationVersionString(), flush=True)
    for files, verify in ((assets, verify_asset), (scenes, verify_scene)):
        for file in files:
            print(file.name, flush=True)
            report[file.name] = verify(file, modules)
    out = ROOT / "work" / "verification.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(houdini=hou.applicationVersionString(),
                                  modules=modules, files=report), indent=2), encoding="utf-8")
    print(f"PASS {len(assets)} assets, {len(scenes)} scenes, {sum(map(len, report.values()))} outputs")


if __name__ == "__main__":
    main()
