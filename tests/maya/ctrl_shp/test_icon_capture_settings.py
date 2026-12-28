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


def test_distributed_settings_match_shapes():
    """各形状の現在の構図が共有用の形式で再現でき、他の形状と混ざらない。"""
    root = Path(ctrl_shp.__file__).resolve().parent / "shapes"
    paths = {p for p in root.rglob(_FILE)}
    expected = {
        root / key.lower() / _FILE: getattr(ctrl_shp.names, key)
        for key in ctrl_shp.icons.__all__
    }
    assert paths == set(expected)
    assert set(expected.values()) == set(ctrl_shp.shape_names())
    assert len(expected) == 32

    # 構図の調整後も、配布ファイルと同じ形状・角度・初期値との差分を使う
    for path, name in expected.items():
        assert (
            ctrl_shp.shape_definition(name).icon_capture_settings_path == path
        )
        settings = ctrl_shp.icon_capture_settings(name)
        assert settings.shape_type == name
        assert json.loads(path.read_text(encoding="utf-8")) == json.loads(
            settings.to_json()
        ), name
        assert (
            ctrl_shp.IconCaptureSettings.from_json(settings.to_json())
            == settings
        )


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


def test_capture_draw_style_difference():
    """ColorCube の Fill を整数で共有し、Line は従来の JSON と同じ形にする。"""
    shape = {"wide": True, "wideWidth": 0.32}
    for style in (0, 1):
        settings = ctrl_shp.IconCaptureSettings(
            "ColorCube", 32, 24, attributes={**shape, "drawStyle": style}
        )
        text = settings.to_json()
        expected = {**shape, "drawStyle": 1} if style else shape
        assert json.loads(text)["attributes"] == expected
        assert "lineWidthRatio" not in json.loads(text)
        assert ctrl_shp.IconCaptureSettings.from_json(text) == settings


@pytest.mark.parametrize("width", [1, 4.25, 57])
def test_capture_line_width_round_trip(width):
    """割合と元の線幅を別々に共有し、1pxのときも割合だけは保持する。"""
    ratio = 0.3290669284519905
    settings = ctrl_shp.IconCaptureSettings(
        "ColorCube",
        32,
        24,
        attributes={"drawStyle": 0, "drawWidth": width},
        line_width_ratio=ratio,
    )
    text = settings.to_json()
    assert json.loads(text) == {
        "shapeType": "ColorCube",
        "camera": {"azimuth": 32, "elevation": 24, "roll": 0},
        "attributes": {"drawWidth": width} if width != 1 else {},
        "lineWidthRatio": ratio,
    }
    assert ctrl_shp.IconCaptureSettings.from_json(text) == settings


@pytest.mark.parametrize(
    "ratio", [True, 0, -0.5, float("nan"), float("inf"), "0.1"]
)
def test_invalid_line_width_ratio(ratio):
    """直接指定と JSON のどちらでも正の有限数以外の割合を拒否する。"""
    with pytest.raises(ValueError, match="lineWidthRatio"):
        ctrl_shp.IconCaptureSettings("Cube", 32, 24, line_width_ratio=ratio)
    data = ctrl_shp.IconCaptureSettings("Cube", 32, 24).to_dict()
    data["lineWidthRatio"] = ratio
    with pytest.raises(ValueError, match="lineWidthRatio"):
        ctrl_shp.IconCaptureSettings.from_json(json.dumps(data))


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
        {"attributes": {"drawStyle": -1}},
        {"attributes": {"drawStyle": 2}},
        {"attributes": {"drawStyle": True}},
        {"attributes": {"drawStyle": 1.0}},
        {"attributes": {"drawStyle": "Fill"}},
        {"attributes": {"drawWidth": 57}},
        {"attributes": {"drawWidth": 1}},
        {"lineWidthRatio": None},
        {"lineWidthRatio": 0.1, "attributes": {"drawStyle": 1}},
        {"lineWidthRatio": 0.1, "attributes": {"drawWidth": 0.99}},
        {"lineWidthRatio": 0.1, "attributes": {"drawWidth": True}},
        {"lineWidthRatio": 0.1, "attributes": {"drawWidth": float("nan")}},
        {"lineWidthRatio": 0.1, "attributes": {"drawWidth": 1e40}},
        {"attributes": {"deformType": 1}},
        {"attributes": {"geoOffset": [1, 2, 3]}},
        {"attributes": {"axis1": 999}},
        {"attributes": {"fin": 1}},
        {"attributes": {"rootSize": float("inf")}},
    ],
)
def test_invalid_capture_json(invalid):
    """撮影対象外の属性と、型や範囲の不正な値を拒否する。"""
    data = json.loads(ctrl_shp.IconCaptureSettings("Cube", 32, 24).to_json())
    with pytest.raises(ValueError):
        ctrl_shp.IconCaptureSettings.from_json(json.dumps({**data, **invalid}))
