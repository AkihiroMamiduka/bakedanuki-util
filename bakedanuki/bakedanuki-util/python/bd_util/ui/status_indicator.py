# coding: utf-8
"""状態を色で示す円形の表示部品。"""

from . import qt

__all__ = ["StatusIndicator"]


class StatusIndicator(qt.QWidget):
    """指定した色と直径の円を描く。状態の判定や説明は呼び出し側で行う。"""

    def __init__(
        self,
        parent: qt.QWidget | None = None,
        *,
        color: str = "#00A496",
        diameter: int = 8,
    ) -> None:
        """入力フォーカスを取らない円形の表示を作成する。

        Args:
            parent: 配置先の親ウィジェット。
            color: `QColor` が受け付ける不透明な色名または RGB 文字列。
            diameter: 円の直径を表す正の整数。単位は論理ピクセル。
        """
        super().__init__(parent)
        self._color = qt.QColor()
        self.set_color(color)
        self.set_diameter(diameter)

    @property
    def color(self) -> str:
        """現在の色を大文字の `#RRGGBB` 形式で返す。"""
        return self._color.name().upper()

    def set_color(self, color: str) -> None:
        """色が変わった場合だけ再描画を予約する。

        Raises:
            ValueError: `color` が不透明な色を表さない場合。
        """
        value = qt.QColor(color)
        if not value.isValid() or value.alpha() != 255:
            raise ValueError("不透明な色を指定してください")
        if value != self._color:
            self._color = value
            self.update()

    @property
    def diameter(self) -> int:
        """直径を論理ピクセルで返す。"""
        return self.width()

    def set_diameter(self, diameter: int) -> None:
        """円が引き伸ばされないように縦横の寸法を揃える。

        Raises:
            ValueError: `diameter` が正の整数でない場合。
        """
        if type(diameter) is not int or diameter <= 0:
            raise ValueError("直径には正の整数を指定してください")
        self.setFixedSize(diameter, diameter)

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """親の背景に枠線のない円を重ねる。"""
        painter = qt.QPainter(self)
        try:
            painter.setRenderHint(qt.QPainter.RenderHint.Antialiasing)
            painter.setPen(qt.Qt.PenStyle.NoPen)
            painter.setBrush(self._color)
            painter.drawEllipse(self.rect())
        finally:
            painter.end()
