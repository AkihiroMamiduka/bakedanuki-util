# coding: utf-8
"""Mayaのモデルビューごとの選択ハイライトと右クリックメニュー。"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import cast

from maya import cmds
from maya.api import OpenMaya as om

from ...ui import add_menu_section, qt

__all__ = [
    "get_model_panels",
    "get_active_model_panel",
    "get_selection_highlighting",
    "set_selection_highlighting",
    "set_all_selection_highlighting",
    "add_selection_highlighting_menu",
]

# ModelEditorWidget が管理する専用ビューの表示条件を一括操作から保護する
_embedded_panels: set[str] = set()


def set_embedded_panel(panel: str, embedded: bool) -> None:
    """専用パネルの生成・解放に合わせて一括操作からの除外を切り替える。"""
    if embedded:
        _embedded_panels.add(panel)
    else:
        _embedded_panels.discard(panel)


def get_model_panels() -> tuple[str, ...]:
    """非表示のビューも含む通常の `modelPanel` 名を返す。

    Returns:
        `ModelEditorWidget` の埋め込みビューを除いたパネル名。対象がなければ空のタプル。
    """
    panels = cmds.getPanel(type="modelPanel") or ()
    return tuple(panel for panel in panels if panel not in _embedded_panels)


def _active_panel(panels: tuple[str, ...]) -> str | None:
    """ツールにフォーカスがあっても、Mayaのアクティブなビューを探す。"""
    active = None
    for panel in panels:
        try:
            if not cmds.modelEditor(panel, query=True, activeView=True):
                continue
        except RuntimeError:
            # レイアウト切替中に破棄されたビューは対象から外す
            continue
        if active is not None:
            return None
        active = panel
    return active


def get_active_model_panel() -> str | None:
    """通常ビューのうちアクティブなパネル名を返す。特定できなければ `None`。"""
    return _active_panel(get_model_panels())


def get_selection_highlighting(panel: str) -> bool:
    """指定したモデルビューの「選択項目のハイライト」が有効かを返す。

    Args:
        panel: 埋め込みビューを含む任意の `modelPanel` 名。
    """
    return bool(
        cmds.modelEditor(panel, query=True, selectionHiliteDisplay=True)
    )


def set_selection_highlighting(panel: str, enabled: bool) -> None:
    """指定したモデルビューの「選択項目のハイライト」を切り替える。

    Args:
        panel: 埋め込みビューを含む任意の `modelPanel` 名。
        enabled: 選択色で表示する場合は `True`。
    """
    if get_selection_highlighting(panel) != enabled:
        cmds.modelEditor(panel, edit=True, selectionHiliteDisplay=enabled)


def set_all_selection_highlighting(enabled: bool) -> None:
    """`get_model_panels()` が返す全ての通常ビューの選択ハイライトを揃える。

    Args:
        enabled: 選択色で表示する場合は `True`。

    Raises:
        RuntimeError: 変更できないビューがある場合。他のビューの処理後に通知する。
    """
    errors: list[str] = []
    for panel in get_model_panels():
        try:
            set_selection_highlighting(panel, enabled)
        except RuntimeError as error:
            errors.append(f"{panel}  {error}")
    if errors:
        raise RuntimeError("\n".join(errors))


def _apply(panel: str | None, enabled: bool) -> None:
    """対象が閉じられても他のビューに振り替えず、メニューからの失敗を通知する。"""
    try:
        if panel is None:
            set_all_selection_highlighting(enabled)
        else:
            set_selection_highlighting(panel, enabled)
    except RuntimeError as error:
        om.MGlobal.displayWarning(
            f"選択項目のハイライトを変更できません。{error}"
        )


def _action(menu: qt.QMenu, label: str) -> qt.QAction:
    """親メニューと一緒に破棄される項目を末尾に追加する。"""
    action = qt.QAction(label, menu)
    cast(Callable[[qt.QAction], None], getattr(menu, "addAction"))(action)
    return action


def add_selection_highlighting_menu(menu: qt.QMenu) -> None:
    """現在のビューのチェック項目と全ビューのON／OFFを末尾に追加する。

    Args:
        menu: 呼び出し側が表示・破棄するメニュー。開くたびに作り直す。
    """
    panels = get_model_panels()
    panel = _active_panel(panels)
    add_menu_section(menu, "選択項目のハイライト")
    active = _action(menu, "アクティブビュー")
    active.setCheckable(True)
    active.setEnabled(False)

    # 表示したカメラに対応するパネルを、このメニューの操作先に固定する
    if panel is not None:
        try:
            enabled = get_selection_highlighting(panel)
            camera = cmds.modelPanel(panel, query=True, camera=True)
        except RuntimeError:
            pass
        else:

            def apply_active(checked: bool) -> None:
                """メニューを開いた時点の通常ビューにチェック状態を反映する。"""
                _apply(panel, checked)

            if isinstance(camera, str) and camera:
                name = camera.rpartition("|")[2]
                active.setText(f"アクティブビュー（{name}）")
            active.setChecked(enabled)
            active.setEnabled(True)
            active.triggered.connect(apply_active)

    # 一括操作では、ビューごとの現在値が混在していても指定した値に揃える
    all_views = qt.QMenu("全てのビュー", menu)
    menu.addMenu(all_views)
    all_views.menuAction().setEnabled(bool(panels))
    for label, value in (("ON", True), ("OFF", False)):
        _action(all_views, label).triggered.connect(
            partial(_apply, None, value)
        )
