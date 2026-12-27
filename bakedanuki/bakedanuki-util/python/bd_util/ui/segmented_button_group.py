# coding: utf-8
"""選択の前後で配置が変わらない、等幅の排他ボタン群。"""

from collections.abc import Sequence

from . import qt
from .compact_control import STANDARD_CONTROL_HEIGHT

__all__ = ["SegmentedButtonGroup"]

_BUTTON_STYLE = """
QToolButton {
    border: none;
    border-right: 1px solid palette(window);
    border-bottom: 1px solid palette(window);
    padding: 0;
    background: palette(button);
    color: palette(button-text);
}
QToolButton:hover { background: palette(midlight); }
QToolButton:checked, QToolButton:pressed {
    background: palette(highlight);
    color: palette(highlighted-text);
}
"""


class SegmentedButtonGroup(qt.QWidget):
    """固定した位置に並ぶボタンから常に1項目を選択する。

    `activated` は選択中の項目の再クリックも含め、押したボタンの
    0始まりの番号を通知する。`set_current_index()` では通知しない。
    """

    activated = qt.Signal(int)

    def __init__(
        self,
        labels: Sequence[str],
        parent: qt.QWidget | None = None,
        *,
        columns: int | None = None,
        button_height: int = STANDARD_CONTROL_HEIGHT,
    ) -> None:
        """左上の項目を選び、左から右、上から下へボタンを配置する。

        Args:
            labels: 表示順の項目名。1項目以上を指定する。
            parent: 配置先の親ウィジェット。
            columns: 1行の最大項目数。`None` なら全項目を1行に並べる。
            button_height: 1行の高さ（論理px）。既定値は16。

        Raises:
            ValueError: 項目がない場合、または指定した列数や高さが
                正の整数でない場合。
        """
        if not labels:
            raise ValueError("項目を1つ以上指定してください")
        if columns is None:
            columns = len(labels)
        if type(columns) is not int or columns <= 0:
            raise ValueError("列数には正の整数を指定してください")
        if type(button_height) is not int or button_height <= 0:
            raise ValueError("高さには正の整数を指定してください")
        super().__init__(parent)

        # 最終行の項目が少なくても上の行と同じ列幅に揃える
        grid = qt.QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(0)
        for column in range(min(columns, len(labels))):
            grid.setColumnStretch(column, 1)
        self.setStyleSheet(_BUTTON_STYLE)
        self.setSizePolicy(
            qt.QSizePolicy.Policy.Expanding, qt.QSizePolicy.Policy.Fixed
        )

        # 表示名の長さに依存せず、各列を同じ最小幅まで縮められるようにする
        self._group = qt.QtWidgets.QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: list[qt.QToolButton] = []
        for index, label in enumerate(labels):
            button = qt.QToolButton(self)
            button.setText(label.replace("&", "&&"))
            button.setAccessibleName(label)
            button.setCheckable(True)
            button.setFocusPolicy(qt.Qt.FocusPolicy.ClickFocus)
            button.setContextMenuPolicy(qt.Qt.ContextMenuPolicy.NoContextMenu)
            button.setSizePolicy(
                qt.QSizePolicy.Policy.Expanding, qt.QSizePolicy.Policy.Fixed
            )
            button.setMinimumWidth(1)
            button.setFixedHeight(button_height)
            self._group.addButton(button, index)
            self._buttons.append(button)
            grid.addWidget(button, *divmod(index, columns))

        # コードからの選択変更では発火しないクリック通知だけを転送する
        self.set_current_index(0)
        self._group.idClicked.connect(self.activated)

    def current_index(self) -> int:
        """選択中の項目の0始まりの番号を返す。"""
        return self._group.checkedId()

    def set_current_index(self, index: int) -> None:
        """`activated` を通知せず、0始まりの `index` の項目を選択する。

        Raises:
            IndexError: `index` が範囲外の場合。
        """
        self.button(index).setChecked(True)

    def button(self, index: int) -> qt.QToolButton:
        """0始まりの `index` に対応するボタンを返す。

        Raises:
            IndexError: `index` が範囲外の場合。
        """
        if not 0 <= index < len(self._buttons):
            raise IndexError("項目番号が範囲外です")
        return self._buttons[index]
