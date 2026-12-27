# coding: utf-8
"""Maya 専用パネルの管理と、Qt に渡す表示内容を検証する。"""

from collections.abc import Iterator
from types import SimpleNamespace
from unittest.mock import MagicMock, call

import pytest
from maya.api import OpenMaya as om

from bd_util.maya import _viewport_objects, ui
from bd_util.maya.ui import model_editor, selection_highlighting
from bd_util.ui import qt


@pytest.fixture
def panels(
    maya_standalone: None, monkeypatch: pytest.MonkeyPatch
) -> Iterator[MagicMock]:
    """DAG の解決は実際の Maya で行い、対話環境専用の UI 操作を記録する。"""
    commands = MagicMock()
    commands.setParent.side_effect = ["layout", "menu", None, None] * 3
    commands.modelPanel.return_value = True
    commands.selectionConnection.return_value = True
    commands.undoInfo.return_value = True
    monkeypatch.setattr(model_editor, "cmds", commands)
    monkeypatch.setattr(_viewport_objects, "cmds", commands)
    monkeypatch.setattr(model_editor, "mel", MagicMock())
    monkeypatch.setattr(selection_highlighting, "cmds", commands)
    interactive = SimpleNamespace(kInteractive=0, mayaState=lambda: 0)
    monkeypatch.setattr(
        model_editor, "om", SimpleNamespace(MGlobal=interactive, MFn=om.MFn)
    )
    yield commands
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_batch_has_no_model_panel(maya_standalone: None) -> None:
    """QApplication が存在しても standalone でパネルを作らない。"""
    with pytest.raises(RuntimeError, match="Maya 本体"):
        ui.ModelEditorWidget()


def test_first_panel_prepares_cleanup(
    panels: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """バーを更新せず閉じても、終了用の標準 MEL が未定義にならない。"""
    evaluate = MagicMock(side_effect=[0, None, 1])
    monkeypatch.setattr(model_editor.mel, "eval", evaluate)
    for _ in range(2):
        view = ui.ModelEditorWidget()
        view.dispose()
        view.deleteLater()
    assert evaluate.call_args_list == [
        call('exists "cleanupModelPanelBar"'),
        call('source "updateModelPanelBar.mel"'),
        call('exists "cleanupModelPanelBar"'),
    ]


def test_camera_objects_and_display(panels: MagicMock) -> None:
    """対象を全件検証し、指定したビューだけの表示条件を変える。"""
    view = ui.ModelEditorWidget(camera="persp")
    try:
        panel = view.panel
        assert panels.setParent.call_args_list[-2:] == [
            call("layout"),
            call("menu", menu=True),
        ]
        assert panels.modelPanel.call_args_list[0].kwargs["camera"] == (
            "|persp|perspShape"
        )
        view.set_camera("frontShape")
        panels.modelPanel.assert_called_with(
            panel, edit=True, camera="|front|frontShape"
        )
        with pytest.raises(ValueError):
            view.set_camera("notACamera")
        view.set_display(grid=True)
        panels.modelEditor.assert_called_with(panel, edit=True, grid=True)

        view.set_objects("front", "top")
        connection = panels.modelEditor.call_args.kwargs["mainListConnection"]
        assert panels.selectionConnection.call_args_list[-2:] == [
            call(connection, edit=True, select="|front"),
            call(connection, edit=True, select="|top"),
        ]
        panels.selectionConnection.reset_mock()
        with pytest.raises(ValueError):
            view.set_objects("top", "defaultRenderGlobals")
        panels.selectionConnection.assert_not_called()
        view.set_objects()
        assert panels.modelEditor.call_args.kwargs["viewSelected"] is False
        panels.select.assert_not_called()
    finally:
        view.dispose()
        view.deleteLater()


def test_capture_is_top_down_and_opaque(
    panels: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """表示後だけ読み出し、左下原点の RGB と不定のアルファを変換する。"""
    view = ui.ModelEditorWidget()
    monkeypatch.setattr(model_editor, "omui", MagicMock())
    rgba = bytes((255, 0, 0, 0, 0, 0, 255, 127))
    read = MagicMock(return_value=(1, 2, rgba))
    monkeypatch.setattr(model_editor, "read_rgba", read)
    try:
        with pytest.raises(RuntimeError, match="表示"):
            view.capture()
        read.assert_not_called()
        view.show()
        image = view.capture()
        read.assert_called_once()
    finally:
        view.dispose()
        view.deleteLater()
    assert image.pixelColor(0, 0).getRgb() == (0, 0, 255, 255)
    assert image.pixelColor(0, 1).getRgb() == (255, 0, 0, 255)


def test_dispose_and_parent_destruction(panels: MagicMock) -> None:
    """明示破棄と親からの破棄が重なっても、リソースごとに1回だけ解放する。"""
    parent = qt.QWidget()
    first = ui.ModelEditorWidget(parent)
    second = ui.ModelEditorWidget(parent)
    names = first.panel, second.panel
    connections = [
        entry.args[0] for entry in panels.selectionConnection.call_args_list
    ]
    panels.getPanel.return_value = ["modelPanel1", *names]
    assert ui.get_model_panels() == ("modelPanel1",)
    first.dispose()
    first.dispose()
    assert first.is_disposed and not second.is_disposed
    with pytest.raises(RuntimeError, match="破棄"):
        first.set_objects()
    parent.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert panels.deleteUI.call_args_list == [
        call(names[0], panel=True),
        call(connections[0]),
        call(names[1], panel=True),
        call(connections[1]),
    ]
    assert ui.get_model_panels() == ("modelPanel1", *names)


def test_failed_setup_restores_state(panels: MagicMock) -> None:
    """初期化中の例外時に作成済みの UI だけを片付け、Undo を元に戻す。"""
    panels.modelEditor.side_effect = RuntimeError("描画設定に失敗")
    with pytest.raises(RuntimeError, match="描画設定に失敗"):
        ui.ModelEditorWidget()
    name = panels.modelPanel.call_args_list[0].args[0]
    connection = panels.selectionConnection.call_args_list[0].args[0]
    assert panels.deleteUI.call_args_list == [
        call(name, panel=True),
        call(connection),
    ]
    panels.undoInfo.assert_called_with(stateWithoutFlush=True)
    panels.getPanel.return_value = [name]
    assert ui.get_model_panels() == (name,)
