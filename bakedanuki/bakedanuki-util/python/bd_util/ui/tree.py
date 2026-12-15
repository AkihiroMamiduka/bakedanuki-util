# coding: utf-8
"""展開矢印のShiftクリックで子孫も開閉するツリー。"""

from collections.abc import Callable
from typing import cast

from . import qt

__all__ = ["TreeWidget"]


class TreeWidget(qt.QTreeWidget):
    """展開矢印のShift＋左クリックで、配下の枝も同じ状態に揃える。

    矢印の判定と選択処理はQtに任せる。項目名へのShiftクリックでは
    通常の範囲選択を維持し、子孫の開閉時にはQt標準のシグナルが届く。
    """

    def mousePressEvent(self, event: qt.QtGui.QMouseEvent) -> None:
        """押下で展開を切り替えるスタイルの操作を処理する。"""
        self._handle_click(event, super().mousePressEvent)

    def mouseReleaseEvent(self, event: qt.QtGui.QMouseEvent) -> None:
        """解放で展開を切り替えるスタイルの操作を処理する。"""
        self._handle_click(event, super().mouseReleaseEvent)

    def _handle_click(
        self,
        event: qt.QtGui.QMouseEvent,
        dispatch: Callable[[qt.QtGui.QMouseEvent], None],
    ) -> None:
        """クリックした項目をQtが開閉した場合だけ子孫にも反映する。"""
        if (
            event.button() != qt.Qt.MouseButton.LeftButton
            or not event.modifiers() & qt.Qt.KeyboardModifier.ShiftModifier
        ):
            dispatch(event)
            return

        # 矢印の位置を座標から推測せず、標準処理の前後で開閉を確認する
        item = cast(
            qt.QTreeWidgetItem | None, self.itemAt(event.position().toPoint())
        )
        before = item is not None and item.isExpanded()
        dispatch(event)
        if (
            item is None
            or not qt.isValid(item)
            or item.treeWidget() is not self
        ):
            return
        expanded = item.isExpanded()
        if expanded == before:
            return

        # 開閉のシグナルを受けた利用側がツリーを再構築する場合もある
        stack = [item]
        while stack:
            branch = stack.pop()
            if not qt.isValid(branch) or branch.treeWidget() is not self:
                continue
            stack.extend(branch.child(i) for i in range(branch.childCount()))
            if branch is not item and branch.childCount():
                branch.setExpanded(expanded)
