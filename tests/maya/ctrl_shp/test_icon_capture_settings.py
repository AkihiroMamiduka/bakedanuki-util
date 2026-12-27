# coding: utf-8
"""形状別のアイコン撮影条件と、ファイル・共有用 JSON の共通形式を確認する。"""

import json
from pathlib import Path

import pytest

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya

_FILE = "icon_capture_settings.json"


def test_only_requested_settings_are_read(monkeypatch, maya_cmds):
    """定義照会では JSON を読まず、指定した形状だけをプラグインなしで取得する。"""
    reads = []
    original_open = Path.open

    def record_open(path, *args, **kwargs):
        """撮影条件のファイルだけを記録する。"""
        if path.name == _FILE:
            reads.append(path)
        return original_open(path, *args, **kwargs)

    def reject_load(*args, **kwargs):
        """撮影条件の読み取りでのプラグインロードを検出する。"""
        pytest.fail("撮影条件の取得中に loadPlugin が呼び出されました")

    monkeypatch.setattr(Path, "open", record_open)
    monkeypatch.setattr(maya_cmds, "loadPlugin", reject_load)
    for name in ctrl_shp.shape_names():
        definition = ctrl_shp.shape_definition(name)
        assert definition.icon_capture_settings_path == (
            definition.icon_path.with_name(_FILE)
        )
    assert not reads
    assert ctrl_shp.icon_capture_settings("Cube").shape_type == "Cube"
    assert reads == [ctrl_shp.icons.CUBE.with_name(_FILE)]


def test_distributed_settings_match_original_capture():
    """従来の全32形状の撮影角度・追加属性が個別の JSON に移っている。"""
    root = Path(ctrl_shp.__file__).resolve().parent / "shapes"
    assert {p.relative_to(root).as_posix() for p in root.rglob(_FILE)} == {
        f"{key.lower()}/{_FILE}" for key in ctrl_shp.icons.__all__
    }
    directions = {
        (0, 90): (
            "Square Circle Diamond Triangle Line CrossLine Gear ArrowPlanar "
            "SquareArrowPlanar DiamondArrowPlanar CircleArrowPlanar ArcRadial"
        ),
        (0, 30): "CrossArcRadial Octahedron",
        (42, 14): "ArcAxial",
        (-35, 34): "CrossArcAxial",
        (-28, 17): (
            "Cylinder Capsule ArrowSpatial SquareArrowSpatial "
            "DiamondArrowSpatial CircleArrowSpatial SquareArrowAxial "
            "DiamondArrowAxial CircleArrowAxial"
        ),
        (32, 24): (
            "Cube CrossLine3Axis Sphere ColorCube ColorCornerCube "
            "ColorCrossLine3Axis ColorSphere"
        ),
    }
    seen = set()
    for (azimuth, elevation), names in directions.items():
        for name in names.split():
            attrs = {}
            if "Arc" in name:
                attrs = {"wide": True, "wideWidth": 0.23}
            elif name == "ColorCornerCube":
                attrs = {"cornerWidth": 0.28}
            settings = ctrl_shp.icon_capture_settings(name)
            assert settings == ctrl_shp.IconCaptureSettings(
                name, azimuth, elevation, attributes=attrs
            ), name
            path = ctrl_shp.shape_definition(name).icon_capture_settings_path
            assert json.loads(path.read_text(encoding="utf-8")) == json.loads(
                settings.to_json()
            ), name
            seen.add(name)
    assert seen == set(ctrl_shp.shape_names())
    assert len(seen) == 32


def test_capture_json_round_trip():
    """度・cm、ロール、列挙値と真偽値を維持し、初期値の属性は省く。"""
    attrs = {"axis1": 4, "fin": True, "geoOffsetX": 1.25, "geoRotateY": -42.5}
    settings = ctrl_shp.IconCaptureSettings(
        "Cube", -15.5, 24.0, roll=7.25, attributes={**attrs, "rootSize": 1.0}
    )
    text = settings.to_json()
    assert json.loads(text) == {
        "shapeType": "Cube",
        "camera": {"azimuth": -15.5, "elevation": 24.0, "roll": 7.25},
        "attributes": attrs,
    }
    restored = ctrl_shp.IconCaptureSettings.from_json(text)
    assert restored == settings
    assert restored.attributes["fin"] is True
    assert type(restored.attributes["axis1"]) is int


def test_capture_settings_reload_and_validation(tmp_path, monkeypatch):
    """ファイル変更を反映し、初期値と同じ値と重複したキーを区別する。"""
    path = tmp_path / _FILE
    monkeypatch.setattr(
        ctrl_shp.ShapeDefinition, "icon_capture_settings_path", path
    )
    attrs = {"arcAngle": 120}
    original = ctrl_shp.IconCaptureSettings(
        "ArcRadial", 0, 90, attributes=attrs
    )
    attrs["arcAngle"] = 180
    assert original.attributes["arcAngle"] == 120.0
    with pytest.raises(TypeError):
        original.attributes["arcAngle"] = 90.0

    # 同じパスから毎回読み込み、既定値を指定し直したら差分から除く
    data = json.loads(original.to_json())
    for angle in (120, 180):
        data["attributes"]["arcAngle"] = angle
        path.write_text(json.dumps(data), encoding="utf-8")
        current = ctrl_shp.icon_capture_settings("ArcRadial")
        assert current.attributes == (
            {} if angle == 180 else {"arcAngle": 120.0}
        )

    duplicate = original.to_json().replace(
        '"arcAngle":', '"arcAngle": 90, "arcAngle":'
    )
    with pytest.raises(ValueError, match="arcAngle"):
        ctrl_shp.IconCaptureSettings.from_json(duplicate)


def test_unavailable_capture_settings(tmp_path, monkeypatch):
    """未定義のパス、ファイル欠落、破損、別形状の混入を検出する。"""
    unknown = ctrl_shp.ShapeDefinition("Other", "normal", "deformable")
    for definition in (ctrl_shp.FOCUS_DEFINITION, unknown):
        with pytest.raises(ValueError):
            _ = definition.icon_capture_settings_path

    # 配布ファイルを変更せず、一時ディレクトリで異常時の動作を確認する
    path = tmp_path / _FILE
    monkeypatch.setattr(
        ctrl_shp.ShapeDefinition, "icon_capture_settings_path", path
    )
    with pytest.raises(FileNotFoundError):
        ctrl_shp.icon_capture_settings("Cube")
    other = ctrl_shp.IconCaptureSettings("Sphere", 32.0, 24.0)
    for text in ("{", other.to_json()):
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError):
            ctrl_shp.icon_capture_settings("Cube")


@pytest.mark.parametrize(
    "invalid",
    [
        {"shapeType": "FocusBoundingBox"},
        {"shapeType": "Unknown"},
        {"extra": 1},
        {"camera": {"azimuth": 32, "elevation": 24}},
        {"camera": {"azimuth": 32, "elevation": 24, "roll": "0"}},
        {"camera": {"azimuth": 32, "elevation": 24, "roll": True}},
        {"camera": {"azimuth": float("nan"), "elevation": 24, "roll": 0}},
        {"attributes": {"cornerWidth": 0.28}},
        {"attributes": []},
        {"attributes": {"wideWidth": -1.0}},
        {"attributes": {"rootSize": True}},
        {"attributes": {"overrideEnabled": True}},
        {"attributes": {"drawStyle": 1}},
        {"attributes": {"deformType": 1}},
        {"attributes": {"geoOffset": [1, 2, 3]}},
        {"attributes": {"axis1": 999}},
        {"attributes": {"fin": 1}},
        {"attributes": {"rootSize": float("inf")}},
    ],
)
def test_invalid_capture_json(invalid):
    """本体の静的な形状属性に含まれない入力や不正な値を拒否する。"""
    data = json.loads(ctrl_shp.IconCaptureSettings("Cube", 32, 24).to_json())
    with pytest.raises(ValueError):
        ctrl_shp.IconCaptureSettings.from_json(json.dumps({**data, **invalid}))
