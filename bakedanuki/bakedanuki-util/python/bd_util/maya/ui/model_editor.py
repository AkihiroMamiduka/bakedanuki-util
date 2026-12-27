# coding: utf-8
"""Qt のレイアウトに埋め込む専用の Maya モデルビュー。"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import cast
from uuid import uuid4

from maya import cmds, mel
from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui

from ..._dev.reload import register_reload_owner
from ...ui import qt
from .._viewport_image import read_rgba
from ._node_picker_name import resolve_dag_path
from .selection_highlighting import set_embedded_panel

__all__ = ["ModelEditorWidget"]


@contextmanager
def _panel_edit() -> Generator[None]:
    """パネル・表示対象の操作をシーンの Undo 履歴に残さない。"""
    enabled = cmds.undoInfo(query=True, state=True)
    if enabled:
        cmds.undoInfo(stateWithoutFlush=False)
    try:
        yield
    finally:
        if enabled:
            cmds.undoInfo(stateWithoutFlush=True)


def _camera_path(name: str) -> str:
    """カメラ本体か、直下にカメラを1つ持つ親のパスを受け付ける。"""
    path = resolve_dag_path(name)
    if not path.node().hasFn(om.MFn.kCamera):
        cameras = [
            path.child(i)
            for i in range(path.childCount())
            if path.child(i).hasFn(om.MFn.kCamera)
        ]
        if len(cameras) != 1:
            raise ValueError(f"カメラを1つ指定してください: {name}")
        path.push(cameras[0])
    return cast(str, path.fullPathName())


class _Panel:
    """Qt の破棄通知からも解放できるように Maya の所有物だけを保持する。"""

    def __init__(self) -> None:
        """他の画面と共有しないパネル名を準備する。"""
        self.name = "bdModelPanel" + uuid4().hex
        self.connection = self.name + "Objects"
        self.disposed = False

    def create(self, layout: str, camera: str) -> None:
        """専用パネルを指定レイアウトに作り、Maya の UI 作成先を戻す。"""
        # 初回のバー更新より先に閉じても Maya が終了処理を呼べるようにする
        if not mel.eval('exists "cleanupModelPanelBar"'):
            mel.eval('source "updateModelPanelBar.mel"')
        previous = cast(str, cmds.setParent(query=True))
        menu = cast(str, cmds.setParent(query=True, menu=True))
        try:
            cmds.modelPanel(self.name, parent=layout, camera=camera)
            set_embedded_panel(self.name, True)
            cmds.modelPanel(self.name, edit=True, menuBarVisible=False)
            bar = cmds.modelPanel(self.name, query=True, barLayout=True)
            if isinstance(bar, str) and bar:
                cmds.layout(bar, edit=True, manage=False, visible=False)
            cmds.selectionConnection(self.connection)
        finally:
            cmds.setParent(previous)
            cmds.setParent(menu, menu=True)

    def dispose(self) -> None:
        """Qt の親子破棄だけでは残るパネルと表示対象リストを解放する。"""
        if self.disposed:
            return
        self.disposed = True
        set_embedded_panel(self.name, False)
        with _panel_edit():
            try:
                if cmds.modelPanel(self.name, exists=True):
                    cmds.deleteUI(self.name, panel=True)
            finally:
                if cmds.selectionConnection(self.connection, exists=True):
                    cmds.deleteUI(self.connection)


class ModelEditorWidget(qt.QWidget):
    """Maya 本体のウィンドウに埋め込む、独立したモデルパネル。

    カメラはシーンの既存ノードを使用する。カメラの移動は共有先にも反映される。
    表示対象、グリッド、HUD、選択ハイライトはこのパネルだけで設定する。
    親ウィンドウと親レイアウトには生成前に `setObjectName()` で名前を付ける。
    """

    def __init__(
        self,
        parent: qt.QWidget | None = None,
        *,
        camera: str = "persp",
        grid: bool = False,
        heads_up_display: bool = False,
        selection_highlighting: bool = False,
    ) -> None:
        """メニューとツールバーを省いたモデルビューを作る。

        Args:
            parent: 埋め込み先の親ウィジェット。
            camera: 既存カメラのシェイプ名または親の名前。DAG パスも指定できる。
            grid: グリッドを表示する。
            heads_up_display: HUD を表示する。
            selection_highlighting: 選択項目をハイライトする。

        Raises:
            RuntimeError: Maya 本体の対話環境でない場合。
            ValueError: カメラを一意に特定できない場合。
        """
        if om.MGlobal.mayaState() != om.MGlobal.kInteractive:
            raise RuntimeError("Maya 本体でビューを作成してください。")
        camera_path = _camera_path(camera)
        super().__init__(parent)
        panel = self._panel = _Panel()

        # Maya は Qt のレイアウト名を親としてパネルを組み込む
        layout = qt.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setObjectName(panel.name + "Layout")
        try:
            with _panel_edit():
                panel.create(layout.objectName(), camera_path)
                cmds.modelEditor(
                    panel.name,
                    edit=True,
                    rendererName="vp2Renderer",
                    displayAppearance="smoothShaded",
                    grid=grid,
                    headsUpDisplay=heads_up_display,
                    selectionHiliteDisplay=selection_highlighting,
                )
        except Exception:
            panel.dispose()
            raise

        # QWidget 自体のメソッドは destroyed 通知時には呼べない
        self.destroyed.connect(lambda: panel.dispose())
        register_reload_owner(panel)

    @property
    def is_disposed(self) -> bool:
        """専用パネルが解放済みかを返す。"""
        return self._panel.disposed

    @property
    def panel(self) -> str:
        """Maya のコマンドや撮影に渡せる専用の modelPanel 名を返す。"""
        if self.is_disposed or not cmds.modelPanel(
            self._panel.name, exists=True
        ):
            raise RuntimeError("モデルパネルは破棄されています。")
        return self._panel.name

    @property
    def camera(self) -> str:
        """現在のカメラを Maya のパネルから取得する。"""
        return cast(str, cmds.modelPanel(self.panel, query=True, camera=True))

    def set_camera(self, camera: str) -> None:
        """このビューで使うシーンのカメラを切り替える。

        Args:
            camera: カメラのシェイプ名または親の名前。DAG パスも指定できる。
        """
        panel = self.panel
        path = _camera_path(camera)
        with _panel_edit():
            cmds.modelPanel(panel, edit=True, camera=path)

    def set_objects(self, *node_names: str) -> None:
        """シーンの選択を保ったまま、このビューに表示する対象を切り替える。

        Args:
            *node_names: 表示する DAG ノード名。引数を省略すると制限を解除する。

        Raises:
            ValueError: 一意に特定できない名前や DAG 外のノードを指定した場合。
        """
        panel = self.panel
        # 全件を解決してから専用リストを更新し、無効な指定では前の表示を保つ
        paths = [resolve_dag_path(name).fullPathName() for name in node_names]
        connection = self._panel.connection
        with _panel_edit():
            cmds.selectionConnection(connection, edit=True, clear=True)
            for path in paths:
                cmds.selectionConnection(connection, edit=True, select=path)
            cmds.modelEditor(
                panel,
                edit=True,
                mainListConnection=connection,
                viewSelected=bool(paths),
            )

    def set_display(
        self,
        *,
        grid: bool | None = None,
        heads_up_display: bool | None = None,
        selection_highlighting: bool | None = None,
    ) -> None:
        """指定した表示項目だけを変更する。背景色は Maya の設定を維持する。

        Args:
            grid: グリッドを表示するか。
            heads_up_display: HUD を表示するか。
            selection_highlighting: 選択項目をハイライトするか。
        """
        panel = self.panel
        with _panel_edit():
            if grid is not None:
                cmds.modelEditor(panel, edit=True, grid=grid)
            if heads_up_display is not None:
                cmds.modelEditor(
                    panel, edit=True, headsUpDisplay=heads_up_display
                )
            if selection_highlighting is not None:
                cmds.modelEditor(
                    panel,
                    edit=True,
                    selectionHiliteDisplay=selection_highlighting,
                )

    def capture(self) -> qt.QImage:
        """表示中のビューを再描画し、実際の描画サイズで不透明な画像を返す。

        Raises:
            RuntimeError: ビューが非表示または描画できない場合。
        """
        panel = self.panel
        if not self.isVisible():
            raise RuntimeError("ビューを表示してから撮影してください。")
        view = omui.M3dView.getM3dViewFromModelPanel(panel)
        width, height, data = read_rgba(view)
        # Maya は左下原点で、アルファは画面の不透明度を表さない
        image = qt.QImage(
            data, width, height, width * 4, qt.QImage.Format.Format_RGBA8888
        )
        return image.convertedTo(qt.QImage.Format.Format_RGB32).mirrored()

    def dispose(self) -> None:
        """専用パネルを解放する。再利用する場合は破棄せず非表示にする。"""
        self._panel.dispose()
