# coding: utf-8
"""個別形状の定義と配布プラグインの対応を確認する。"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import FrozenInstanceError
from importlib import import_module
from pathlib import Path
from typing import Final, Literal, get_args, get_origin, get_type_hints

import pytest

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya

_AXIS_COLOR_NAMES = (
    "ColorCube",
    "ColorCornerCube",
    "ColorCrossLine3Axis",
    "ColorSphere",
)


def test_shape_definitions_do_not_load_plugin(maya_cmds, monkeypatch):
    """定義の参照にはプラグインのロードが不要で、同じ定義を共有する。"""

    def reject_load(*args, **kwargs):
        """照会途中のプラグインロードを検出する。"""
        pytest.fail("形状定義の照会で loadPlugin が呼び出されました")

    monkeypatch.setattr(maya_cmds, "loadPlugin", reject_load)
    names = ctrl_shp.shape_names()
    assert isinstance(names, tuple)
    assert names[0] == ctrl_shp.names.CUBE == "Cube"
    assert len(names) == len(set(names)) == 32
    cube = ctrl_shp.shape_definition(ctrl_shp.names.CUBE)
    assert ctrl_shp.shape_definition("Cube") is cube
    assert cube == ctrl_shp.ShapeDefinition(
        "Cube", "bdCtrlShp_Cube", "bdCtrlShp_DeformableCube"
    )
    assert ctrl_shp.definition_for_node_type(cube.node_type) is cube
    assert cube.role == "main"
    focus = ctrl_shp.FOCUS_DEFINITION
    assert focus.name == "FocusBoundingBox" and focus.role == "focus"
    assert focus.has_deform_type and not focus.scale_only
    assert focus.name not in names
    for deformable in (False, True):
        node_type = focus.node_type_for(deformable=deformable)
        assert ctrl_shp.definition_for_node_type(node_type) is None
        assert (
            ctrl_shp.definition_for_node_type(node_type, include_focus=True)
            is focus
        )
    assert (
        ctrl_shp.definition_for_node_type(
            "bdCtrlShp_Gallery", include_focus=True
        )
        is None
    )
    with pytest.raises(FrozenInstanceError):
        setattr(cube, "name", "Sphere")


def test_shape_category_display_order():
    """カテゴリ内とカテゴリ間の順序を固定し、全本体が1回ずつ現れることを確認する。"""
    categories = ctrl_shp.shape_categories()
    assert tuple((c.label, c.shape_names) for c in categories) == (
        ("1D", ("Line",)),
        ("2D", ("CrossLine", "Triangle", "Square", "Diamond", "Circle")),
        (
            "3D",
            (
                "CrossLine3Axis",
                "Cube",
                "Octahedron",
                "Sphere",
                "Cylinder",
                "Capsule",
            ),
        ),
        ("円弧", ("ArcRadial", "ArcAxial", "CrossArcRadial", "CrossArcAxial")),
        (
            "矢印2D",
            (
                "ArrowPlanar",
                "SquareArrowPlanar",
                "DiamondArrowPlanar",
                "CircleArrowPlanar",
            ),
        ),
        (
            "矢印3D",
            (
                "SquareArrowAxial",
                "DiamondArrowAxial",
                "CircleArrowAxial",
                "ArrowSpatial",
                "SquareArrowSpatial",
                "DiamondArrowSpatial",
                "CircleArrowSpatial",
            ),
        ),
        ("軸カラー", _AXIS_COLOR_NAMES),
        ("その他", ("Gear",)),
    )
    display = ctrl_shp.editable_shape_names()
    assert display == tuple(name for c in categories for name in c.shape_names)
    assert len(display) == len(set(display)) == 32
    assert set(display) == set(ctrl_shp.shape_names())
    with pytest.raises(FrozenInstanceError):
        setattr(categories[0], "label", "変更")


def test_shape_constants_match_literal_and_registry():
    """全形状の大文字スネークケースの定数と `ShapeName` の過不足を検出する。"""
    names = ctrl_shp.shape_names()
    assert ctrl_shp.ShapeName is ctrl_shp.names.ShapeName
    assert get_origin(ctrl_shp.ShapeName) is Literal
    assert get_args(ctrl_shp.ShapeName) == names
    constants = {
        key: value
        for key, value in vars(ctrl_shp.names).items()
        if key.isupper()
    }
    assert constants == {
        re.sub(r"(?<!^)(?=[A-Z])", "_", name).upper(): name for name in names
    }
    assert set(ctrl_shp.names.__all__) == {"ShapeName", *constants}
    assert len(ctrl_shp.names.__all__) == len(constants) + 1


def test_shape_packages_match_registry():
    """形状別の定義と公開名を照合し、ディレクトリと登録の過不足を検出する。"""
    root = Path(ctrl_shp.__file__).resolve().parent / "shapes"
    assert (root / "__init__.py").is_file()
    expected = {
        key.lower(): getattr(ctrl_shp.names, key)
        for key in ctrl_shp.names.__all__
        if key != "ShapeName"
    }

    # 未登録の形状や定義ファイルの欠落も検出するため、ディレクトリから調べる
    directories = {
        path.name
        for path in root.iterdir()
        if path.is_dir()
        and path.name != "__pycache__"
        and not path.name.startswith(".")
    }
    assert directories == set(expected)
    required = {"__init__.py", "icon.png", "icon_capture_settings.json"}
    for folder, name in expected.items():
        files = {p.name for p in (root / folder).iterdir() if p.is_file()}
        assert required <= files, folder
        assert "definition.py" not in files, folder

        # 個別の定数とリテラル型が公開名に一致することを確認する
        module = import_module(f".shapes.{folder}", ctrl_shp.__name__)
        assert set(module.__all__) == {"Name", "NAME", "DEFINITION"}
        assert len(module.__all__) == 3
        assert module.NAME == name
        assert get_origin(module.Name) is Literal
        assert get_args(module.Name) == (name,)
        hints = get_type_hints(module)
        assert get_origin(hints["NAME"]) is Final
        assert get_args(hints["NAME"]) == (module.Name,)
        assert hints["DEFINITION"] == Final[ctrl_shp.ShapeDefinition]

        # 名前からの検索で各形状の定義そのものを返す
        definition = ctrl_shp.shape_definition(name)
        assert definition is module.DEFINITION
        assert type(definition) is ctrl_shp.ShapeDefinition
        assert definition.name == name and definition.role == "main"
        assert definition.scale_only is (name in _AXIS_COLOR_NAMES)

        # 従来のコンストラクタから同名の定義を作っても同じ設定を参照できる
        direct = ctrl_shp.ShapeDefinition(
            name, definition.node_type, definition.deformable_node_type
        )
        assert direct.scale_only is definition.scale_only
        assert direct.icon_path == definition.icon_path


@pytest.mark.parametrize("first_import", ["cube", "ctrl_shp"])
def test_shape_package_reload(tmp_path: Path, first_import: str) -> None:
    """個別定義と公開APIの両方から、初期化前後と再読込後の参照を確認する。"""
    script = tmp_path / "reload_shapes.py"
    script.write_text(
        """
import sys
from importlib import import_module

import maya.standalone

sys.path.insert(0, sys.argv[1])
if sys.argv[2] == "cube":
    from bd_util.maya.ctrl_shp.shapes.cube import DEFINITION
    from bd_util.maya import ctrl_shp as before
else:
    from bd_util.maya import ctrl_shp as before
    from bd_util.maya.ctrl_shp.shapes.cube import DEFINITION
import bd_util

# 初回に読み込むのは各形状のパッケージと共通の定義だけ
prefix = f"{before.__name__}.shapes."
loaded = {
    key.removeprefix(prefix) for key in sys.modules if key.startswith(prefix)
}
expected = {key.lower() for key in before.icons.__all__}
assert loaded == expected | {"_shape_definition"}, loaded

# この時点では maya.cmds の撮影用コマンドは使えない
assert before.shape_definition("Cube") is DEFINITION
assert before.icon_capture.shape_order() == before.editable_shape_names()
settings = {}
for name in before.shape_names():
    capture = before.icon_capture_settings(name)
    assert capture.shape_type == name
    settings[name] = capture.to_json()
assert "bd_util.maya.ctrl_shp.icon_capture._image" not in sys.modules

maya.standalone.initialize(name="python")
try:
    assert before.shape_definition("Cube") is DEFINITION
    bd_util.reload_package()
    from bd_util.maya import ctrl_shp as after

    assert before.shape_names() == after.shape_names()
    for key in after.icons.__all__:
        name = getattr(after.names, key)
        module = import_module(f"{after.__name__}.shapes.{key.lower()}")
        item = after.shape_definition(name)
        assert item is module.DEFINITION and item is not before.shape_definition(name)
        assert item.icon_path == getattr(after.icons, key)
        assert after.icon_capture_settings(name).to_json() == settings[name]
        for node_type in (item.node_type, item.deformable_node_type):
            assert after.definition_for_node_type(node_type) is item
    assert "bd_util.maya.ctrl_shp.icon_capture._image" not in sys.modules
finally:
    maya.standalone.uninitialize()
""",
        encoding="utf-8",
    )
    # 実行中の pytest が保持しているクラスやプラグインの参照を壊さない
    python_root = Path(ctrl_shp.__file__).resolve().parents[3]
    result = subprocess.run(
        [sys.executable, "-B", str(script), str(python_root), first_import],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_all_main_node_types_match_plugin(maya_cmds, maya_om, bd_util_nodes):
    """配布中の本体型を通常版・変形版の両方から漏れなく逆引きできる。"""
    registered = maya_cmds.pluginInfo(
        bd_util_nodes, query=True, dependNode=True
    )
    expected = {
        node_type
        for node_type in registered
        if node_type.startswith("bdCtrlShp_")
    } - {
        "bdCtrlShp_Gallery",
        "bdCtrlShp_FocusBoundingBox",
        "bdCtrlShp_DeformableFocusBoundingBox",
    }

    actual = set()
    type_ids = []
    for name in ctrl_shp.shape_names():
        definition = ctrl_shp.shape_definition(name)
        assert definition.node_type == f"bdCtrlShp_{name}"
        assert definition.deformable_node_type == f"bdCtrlShp_Deformable{name}"
        deformed = maya_om.MNodeClass(definition.deformable_node_type)
        assert deformed.hasAttribute("deformScale"), name
        assert definition.has_deform_type == deformed.hasAttribute(
            "deformType"
        )
        assert definition.scale_only == (
            not deformed.hasAttribute("deformMatrix")
        )
        for deformable in (False, True):
            node_type = definition.node_type_for(deformable=deformable)
            type_ids.append(maya_om.MNodeClass(node_type).typeId.id())
            assert ctrl_shp.definition_for_node_type(node_type) is definition
            assert (
                ctrl_shp.definition_for_node_type(
                    node_type, include_focus=True
                )
                is definition
            )
            actual.add(node_type)
    assert actual == expected
    assert len(actual) == len(type_ids) == 2 * len(ctrl_shp.shape_names())
    assert type_ids == sorted(set(type_ids))


@pytest.mark.parametrize(
    "name",
    ["", "cube", "bdCtrlShp_Cube", "Gallery", "FocusBoundingBox", "Mixed"],
)
def test_undefined_shape_name(name):
    """ノード型名や管理対象外の名前を本体の形状名として受理しない。"""
    with pytest.raises(ValueError):
        ctrl_shp.shape_definition(name)


@pytest.mark.parametrize(
    "node_type",
    [
        "Cube",
        "nurbsCurve",
        "bdCtrlShp_FocusBoundingBox",
        "bdCtrlShp_DeformableFocusBoundingBox",
        "bdCtrlShp_Gallery",
        "bdCtrlShp_Cube1",
        "bdCtrlShp_DeformableUnknown",
    ],
)
def test_non_main_node_type(node_type):
    """本体のノード型名に完全一致しない場合は `None` を返す。"""
    assert ctrl_shp.definition_for_node_type(node_type) is None
