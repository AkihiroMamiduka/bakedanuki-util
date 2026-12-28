# coding: utf-8
"""本体の撮影順、カメラと一時ノード、縮小見本を確認する。"""

from types import SimpleNamespace
from unittest.mock import Mock

from maya import cmds
from maya.api import OpenMaya as om
import numpy as np
import pytest

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import icon_capture, operation
from bd_util.maya.ctrl_shp.icon_capture import _image, capture
from bd_util.ui import qt

pytestmark = pytest.mark.maya


def test_capture_order(monkeypatch):
    """指定順や重複に影響されず、未対応の本体は型ID順で末尾に加える。"""
    assert icon_capture.shape_order() == ctrl_shp.editable_shape_names()
    assert icon_capture.shape_order("Cube", "Line", "Cube") == ("Line", "Cube")
    with pytest.raises(ValueError, match="未定義"):
        icon_capture.shape_order("Cube", "FocusBoundingBox")

    first = ("Sphere", "Square")
    monkeypatch.setattr(operation, "editable_shape_names", lambda: first)
    rest = tuple(n for n in ctrl_shp.shape_names() if n not in first)
    assert icon_capture.shape_order() == first + rest


def test_preview_sizes():
    """配布画像の透明部分を残し、元画像を変えずに各寸法の見本を返す。"""
    image = qt.QImage(64, 64, qt.QImage.Format.Format_RGBA8888)
    image.fill(qt.QColor(200, 100, 60, 0))
    for y in range(16, 48):
        for x in range(16, 48):
            image.setPixelColor(x, y, qt.QColor(200, 100, 60))
    for size in (16, 32, 64):
        preview = icon_capture.preview_image(image, size)
        assert preview.width() == preview.height() == size
        assert preview.pixelColor(0, 0).alpha() == 0
        assert preview.pixelColor(size // 2, size // 2).alpha() == 255
    assert image.width() == 64
    with pytest.raises(ValueError, match="見本サイズ"):
        icon_capture.preview_image(image, 48)
    with pytest.raises(ValueError, match="撮影画像"):
        icon_capture.preview_image(image.copy(0, 0, 32, 32), 16)


@pytest.fixture(params=[("cm", "deg"), ("m", "rad")])
def scene_units(bd_util_nodes, request):
    """撮影に使う表示単位を切り替え、テスト終了時に戻す。"""
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(linear=request.param[0], angle=request.param[1])
        yield
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


@pytest.mark.parametrize("residual", [False, True])
@pytest.mark.parametrize(
    "style,ratio",
    [(0, None), (0, 0.26), (0, 0.001), (1, None)],
    ids=["auto", "viewport", "minimum", "fill"],
)
def test_capture_session(scene_units, monkeypatch, residual, style, ratio):
    """線幅と撮影回数、残像検出時もカメラ、履歴と選択が戻ることを確認する。"""
    # standalone に存在しないパネルとカラーバッファだけを置き換える
    view = SimpleNamespace(
        portWidth=lambda: 512, portHeight=lambda: 256, refresh=Mock()
    )
    views = SimpleNamespace(getM3dViewFromModelPanel=lambda panel: view)
    monkeypatch.setattr(capture, "omui", SimpleNamespace(M3dView=views))
    panel = {"camera": "persp", "grid": True}

    def options(name, query=False, edit=False, **kwargs):
        """パネルのカメラと表示オプションの変更を記録する。"""
        assert name == "testPanel"
        if query:
            return panel.get(next(iter(kwargs)), False)
        assert edit
        panel.update(kwargs)

    monkeypatch.setattr(cmds, "modelPanel", options)
    monkeypatch.setattr(cmds, "modelEditor", options)
    images = []
    # 自動調整だけ本撮影の前に線幅を測り、他は背景・本撮影・削除後の3回
    shot = 2 if style == 0 and ratio is None else 1

    def pixels(target):
        """実ノードの撮影時の描画スタイルと線幅、削除後の状態を確認する。"""
        assert target is view
        camera = panel["camera"]
        assert not panel["grid"]
        angles = cmds.getAttr(camera + ".rotate")[0]
        degrees = tuple(
            om.MAngle(n, om.MAngle.uiUnit()).asDegrees() for n in angles
        )
        assert degrees == pytest.approx((-24, 32, 9))
        lens = cmds.listRelatives(camera, shapes=True)[0]
        assert cmds.getAttr(lens + ".orthographic")
        for name, value in (
            ("orthographicWidth", 5.2),
            ("nearClipPlane", 0.1),
            ("farClipPlane", 10000),
        ):
            actual = cmds.getAttr(f"{lens}.{name}")
            assert om.MDistance.uiToInternal(actual) == pytest.approx(value)
        image = np.zeros((256, 512, 3), dtype=np.uint8)
        shapes = cmds.ls(type="bdCtrlShp_ColorCornerCube")
        index = len(images)
        if 1 <= index <= shot:
            assert len(shapes) == 1
            shape = shapes[0]
            corner = cmds.getAttr(shape + ".cornerWidth")
            assert om.MDistance.uiToInternal(corner) == pytest.approx(0.28)
            assert cmds.getAttr(shape + ".overrideEnabled")
            assert cmds.getAttr(shape + ".drawStyle") == style
            width = 5.8 if index == 2 else 1.0
            if ratio is not None:
                # 実カメラから見た一辺1cmの立方体の外寸と短辺256pxで検算する
                bounds = om.MBoundingBox(
                    om.MPoint(-0.5, -0.5, -0.5), om.MPoint(0.5, 0.5, 0.5)
                )
                path = om.MSelectionList().add(lens).getDagPath(0)
                bounds.transformUsing(path.inclusiveMatrixInverse())
                length = max(bounds.width, bounds.height) * 256 / 2.6
                width = max(1.0, ratio * length)
            assert cmds.getAttr(shape + ".drawWidth") == pytest.approx(width)
            image[10:118, 10:118] = 255
        else:
            assert not shapes
            if residual and index == shot + 1:
                image[5, 5] = 1
        images.append(image)
        return image

    monkeypatch.setattr(_image, "capture", pixels)
    attributes = {"cornerWidth": 0.28, "drawStyle": style}
    if ratio is not None:
        # 復元用の元の線幅と撮影用に換算した線幅を区別する
        attributes["drawWidth"] = 57.0
    settings = ctrl_shp.IconCaptureSettings(
        "ColorCornerCube", 32, 24, 9, attributes, line_width_ratio=ratio
    )
    current = cmds.createNode("transform", name="selected")
    before = sorted(cmds.ls(dag=True, long=True))
    undo = cmds.undoInfo(query=True, state=True)
    previous = cmds.undoInfo(query=True, undoName=True)
    if residual:
        with pytest.raises(RuntimeError, match="ColorCornerCube の削除後"):
            with icon_capture.session("testPanel") as take:
                take(settings)
    else:
        with icon_capture.session("testPanel") as take:
            assert take(settings).width() == 64
    assert len(images) == shot + 2
    view.refresh.assert_not_called()
    assert sorted(cmds.ls(dag=True, long=True)) == before
    assert cmds.ls(selection=True) == [current]
    assert cmds.undoInfo(query=True, state=True) == undo
    assert cmds.undoInfo(query=True, undoName=True) == previous
    assert panel["camera"] == "persp" and panel["grid"]
    with pytest.raises(RuntimeError, match="終了"):
        take(settings)


@pytest.mark.parametrize(
    "height,error", [(255, "撮影領域が不足"), (256, "再描画失敗")]
)
def test_preview_before_setup(monkeypatch, height, error):
    """寸法不足なら再描画せず、再描画の失敗時も撮影準備を始めない。"""
    view = SimpleNamespace(
        portWidth=lambda: 512,
        portHeight=lambda: height,
        refresh=Mock(side_effect=RuntimeError("再描画失敗")),
    )
    views = SimpleNamespace(getM3dViewFromModelPanel=lambda name: view)
    monkeypatch.setattr(capture, "omui", SimpleNamespace(M3dView=views))
    commands = Mock()
    monkeypatch.setattr(capture, "cmds", commands)
    settings = ctrl_shp.icon_capture_settings("Cube")
    with pytest.raises(RuntimeError, match=error):
        icon_capture.capture_preview("dedicated", settings)
    if height < 256:
        view.refresh.assert_not_called()
    else:
        view.refresh.assert_called_once_with(False, True)
    assert commands.mock_calls == []


@pytest.mark.parametrize("modified", [False, True])
@pytest.mark.parametrize("fails", [False, True])
@pytest.mark.parametrize("filtered", [False, True])
def test_preview_isolation(
    bd_util_nodes, monkeypatch, modified, fails, filtered
):
    """元の表示を一度描いてから撮影用の親に限定し、例外時も元に戻す。"""
    current = cmds.createNode("transform", name="keep")
    before = sorted(cmds.ls(dag=True, long=True))
    cmds.file(modified=modified)
    panel = {
        "camera": "|persp|perspShape",
        "mainListConnection": "dedicatedObjects" if filtered else None,
        "viewSelected": filtered,
        "manipulators": True,
    }
    original = panel.copy()
    connection = {"dedicatedObjects": [current, "top"]} if filtered else {}
    events = []

    def assert_original_state():
        """再描画時と撮影終了時の表示とシーンを、開始前と照合する。"""
        assert connection == (
            {"dedicatedObjects": [current, "top"]} if filtered else {}
        )
        assert all(panel[key] == value for key, value in original.items())
        assert cmds.file(query=True, modified=True) == modified
        assert cmds.ls(selection=True) == [current]
        assert sorted(cmds.ls(dag=True, long=True)) == before
        assert cmds.undoInfo(query=True, state=True)

    def refresh(all_views, force):
        """撮影用ノードの作成や表示の切り替えに先立ち、指定ビューだけを描く。"""
        assert all_views is False and force is True
        assert panel == original
        assert_original_state()
        events.append("refresh")

    view = SimpleNamespace(
        portWidth=lambda: 512,
        portHeight=lambda: 512,
        refresh=refresh,
        getCamera=lambda: SimpleNamespace(
            fullPathName=lambda: original["camera"]
        ),
    )
    lookup = Mock(return_value=view)
    views = SimpleNamespace(getM3dViewFromModelPanel=lookup)
    monkeypatch.setattr(capture, "omui", SimpleNamespace(M3dView=views))

    def options(name, query=False, edit=False, **kwargs):
        """パネルとカメラの変更を追跡する。"""
        assert name == "dedicated"
        if query:
            return panel.get(next(iter(kwargs)), False)
        assert edit
        if filtered:
            assert "mainListConnection" not in kwargs
        panel.update(kwargs)

    def select(name=None, edit=False, select=None, clear=False, **kwargs):
        """撮影用に作ったリストと専用パネルの既存リストを区別する。"""
        if kwargs.get("query"):
            assert kwargs["object"]
            return connection[name].copy()
        if not edit:
            assert not filtered
            connection["temp"] = []
            return "temp"
        if clear:
            connection[name].clear()
        else:
            connection[name].append(select)

    def render(target, camera, parent, settings):
        """撮影時の対象を確認し、描画が失敗する場合も再現する。"""
        assert target is view
        events.append("capture")
        name = "dedicatedObjects" if filtered else "temp"
        assert connection == {name: [parent]}
        assert panel["mainListConnection"] == name
        assert panel["viewSelected"] and not panel["manipulators"]
        assert cmds.ls(selection=True) == [current]
        assert not cmds.undoInfo(query=True, state=True)
        if fails:
            raise RuntimeError("描画失敗")
        return qt.QImage(64, 64, qt.QImage.Format.Format_RGBA8888)

    monkeypatch.setattr(cmds, "modelPanel", options)
    monkeypatch.setattr(cmds, "modelEditor", options)
    monkeypatch.setattr(cmds, "selectionConnection", select)
    monkeypatch.setattr(cmds, "deleteUI", connection.pop)
    monkeypatch.setattr(capture, "_capture", render)
    settings = ctrl_shp.icon_capture_settings("Cube")
    if fails:
        with pytest.raises(RuntimeError, match="描画失敗"):
            icon_capture.capture_preview("dedicated", settings)
    else:
        assert (
            icon_capture.capture_preview("dedicated", settings).width() == 64
        )
    lookup.assert_called_once_with("dedicated")
    assert events == ["refresh", "capture"]
    assert_original_state()
