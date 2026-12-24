# coding: utf-8
"""接続先の型に合わせて接続元の属性と論理インデックスを指定する。"""

from __future__ import annotations

from typing import cast

from maya.api import OpenMaya as om

from ..._dev.reload import register_reload_owner
from ...ui import SearchableComboBox, apply_standard_control_style, qt
from ..attr.connection import (
    SourceCandidate,
    candidate_name,
    source_candidates,
)
from ..node._attribute_lookup import find_attribute_plug
from ._node_picker_name import resolve_node
from .callback import MayaCallbackRegistry
from .compact_control import maya_standard_control_height

__all__ = ["AttributePicker"]

_MAX_INDEX = 2_147_483_647
_STRUCTURE = (
    om.MNodeMessage.kAttributeAdded
    | om.MNodeMessage.kAttributeRemoved
    | om.MNodeMessage.kAttributeRenamed
)


def _object(handle: om.MObjectHandle | None) -> om.MObject | None:
    """同名で作り直された別の実体を拾わず、生存中の対象だけを返す。"""
    if handle is None or not handle.isValid():
        return None
    return cast(om.MObject, handle.object())


def _live_plug(
    node: om.MObjectHandle | None, attr: om.MObjectHandle | None
) -> om.MPlug | None:
    """同じノードに同じ属性が残っている場合だけプラグを返す。"""
    obj, definition = _object(node), _object(attr)
    if obj is None or definition is None:
        return None
    try:
        fn = om.MFnDependencyNode(obj)
        # Undo 履歴に残る追加属性は、現在のノード上の定義と照合する
        attr_fn = om.MFnAttribute(definition)
        if attr_fn.dynamic:
            current = find_attribute_plug(fn, attr_fn.pathName())
            return current if current.attribute() == definition else None
        return cast(om.MPlug, fn.findPlug(definition, False))
    except (AttributeError, RuntimeError, ValueError):
        return None


def _destination(value: str | om.MPlug) -> om.MPlug:
    """配列の要素指定を必要としない単一の接続先に解決する。"""
    if isinstance(value, str):
        node_name, _, path = value.partition(".")
        node = resolve_node(node_name)
        try:
            value = find_attribute_plug(om.MFnDependencyNode(node), path)
        except AttributeError as exc:
            raise ValueError(str(exc)) from exc
    if value.isNull or not om.MObjectHandle(value.node()).isValid():
        raise ValueError("有効な接続先を指定してください")
    current = value
    while True:
        if current.isArray or current.isElement:
            raise ValueError("接続先には配列を含まない属性を指定してください")
        if not current.isChild:
            return value
        current = current.parent()


class _IndexSpinBox(qt.QSpinBox):
    """親をスクロール中に誤って接続元の番号を切り替えない。"""

    def wheelEvent(self, event: qt.QtGui.QWheelEvent) -> None:
        """フォーカスがあるときだけホイールで番号を変える。"""
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class AttributePicker(qt.QWidget):
    """接続元の属性を選ぶ。接続・切断や値の書き換えは行わない。

    `changed` は表示の同期を含む指定の変更、`committed` はユーザーが候補
    または番号を確定したときだけ通知する。どちらも引数を取らず、通知時に
    `source` から接続元を取得できる。
    """

    changed = qt.Signal()
    committed = qt.Signal()

    def __init__(
        self,
        parent: qt.QWidget | None = None,
        *,
        destination: str | om.MPlug | None = None,
    ) -> None:
        """検索欄と、配列専用の番号欄を用意する。

        Args:
            parent: 親ウィジェット。省略時は単独で表示できる。
            destination: 接続先のプラグか `node.attribute`。未指定時は無効。
        """
        super().__init__(parent)
        self._node: om.MObjectHandle | None = None
        self._target: om.MObjectHandle | None = None
        self._target_attr: om.MObjectHandle | None = None
        self._selected: om.MObjectHandle | None = None
        self._candidates: tuple[SourceCandidate, ...] = ()
        self._name = ""
        self._index: int | None = None
        self._unavailable = ""
        self._callbacks = MayaCallbackRegistry(
            self, on_maya_exiting=self.dispose
        )
        self._tracking: list[int] = []
        self._timer = qt.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.refresh)

        # 長い属性名はプルダウン側で読めるようにし、番号欄の幅を確保する
        self.combo_box = SearchableComboBox(self)
        combo = self.combo_box
        combo.setAccessibleName("接続元の属性")
        combo.setSizeAdjustPolicy(
            qt.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        height = maya_standard_control_height(combo)
        combo.setFixedHeight(height)
        self.setFocusProxy(combo)
        self.index_spin_box: qt.QSpinBox = _IndexSpinBox(self)
        spin = self.index_spin_box
        spin.setAccessibleName("論理インデックス")
        spin.setToolTip("論理インデックス")
        spin.setRange(0, _MAX_INDEX)
        spin.setKeyboardTracking(False)
        spin.setFocusPolicy(qt.Qt.FocusPolicy.StrongFocus)
        apply_standard_control_style(spin, height=height)
        layout = qt.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(combo, 1)
        layout.addWidget(spin)
        combo.activated.connect(self._activate)
        spin.valueChanged.connect(self._change_index)
        self.set_destination(destination)
        register_reload_owner(self)

    @property
    def candidates(self) -> tuple[SourceCandidate, ...]:
        """未指定用の空欄を除いた、現在の接続候補を表示順で返す。"""
        return self._candidates

    @property
    def attribute_name(self) -> str:
        """番号を含まない確定済みの属性名。未指定時は空文字列。"""
        return self._name

    @property
    def logical_index(self) -> int | None:
        """配列の論理番号。通常属性や未指定時は `None`。"""
        return self._index if self._name else None

    @property
    def unavailable_path(self) -> str:
        """新規指定の対象外として保護した既存接続の相対パス。通常時は空文字列。"""
        return self._unavailable

    @property
    def attribute_path(self) -> str:
        """論理番号を含む相対属性名。未指定時は空文字列。"""
        index = self.logical_index
        return self._name if index is None else f"{self._name}[{index}]"

    @property
    def destination(self) -> om.MPlug | None:
        """実体が有効な接続先だけを返す。"""
        return _live_plug(self._target, self._target_attr)

    @property
    def source(self) -> om.MPlug | None:
        """選択した接続元。未指定、消失、対応外の既存接続では `None`。"""
        if not self._name or self.destination is None:
            return None
        plug = _live_plug(self._node, self._selected)
        if plug is not None and self._index is not None:
            return cast(om.MPlug, plug.elementByLogicalIndex(self._index))
        return plug

    def set_destination(self, value: str | om.MPlug | None) -> None:
        """候補の基準となる接続先を設定し、現在の配線を反映する。

        Args:
            value: 配列以外の入力プラグか `node.attribute`。解除時は `None`。

        Raises:
            ValueError: 接続先が一意に特定できない、または配列を含む場合。
        """
        plug = _destination(value) if value is not None else None
        self._target = (
            om.MObjectHandle(plug.node()) if plug is not None else None
        )
        self._target_attr = (
            om.MObjectHandle(plug.attribute()) if plug is not None else None
        )
        self._reset()

    def set_node(self, value: str | om.MObject | None) -> None:
        """接続元ノードを指定し、既存接続または互換性のある同名属性を表示する。

        Args:
            value: ノード名または実体。空欄、`None`、一意に解決できない名前なら
                指定を解除する。`NodePicker.node` もそのまま渡せる。
        """
        if isinstance(value, str):
            try:
                value = resolve_node(value.strip()) if value.strip() else None
            except ValueError:
                value = None
        if value is not None and (
            not om.MObjectHandle(value).isValid()
            or not value.hasFn(om.MFn.kDependencyNode)
        ):
            value = None
        self._node = om.MObjectHandle(value) if value is not None else None
        self._reset()

    def set_attribute(self, name: str | None, *, index: int = 0) -> None:
        """候補名と論理番号を同期する。`committed` は通知しない。

        Args:
            name: `candidates` にある属性名。空欄か `None` で解除する。
            index: 配列の論理番号。通常属性では 0 のみ指定できる。

        Raises:
            ValueError: 既存接続を保護中、または名前や番号が不正な場合。
        """
        if self._timer.isActive():
            self.refresh()
        if self._unavailable:
            raise ValueError("既存の接続は新規指定の対象外です")
        choice = next(
            (item for item in self._candidates if item.name == name), None
        )
        if name and choice is None:
            raise ValueError(f"候補にない属性です。{name}")
        if (
            type(index) is not int
            or not 0 <= index <= _MAX_INDEX
            or (index and (choice is None or not choice.is_array))
        ):
            raise ValueError(
                "配列には0以上の有効な論理インデックスを指定してください"
            )
        self._select(choice, index)

    def _reset(self) -> None:
        """指定先を変えたときだけ監視を付け替え、既存の指定を引き継ぐ。"""
        if self._callbacks.is_disposed:
            return
        self._timer.stop()
        self._callbacks.remove_many(self._tracking)
        self._tracking.clear()
        source = _object(self._node)
        target = _object(self._target)
        if source is not None and target is not None:
            self._watch(source, target)
        self._update_choices(reset=True)

    def _watch(self, source: om.MObject, target: om.MObject) -> None:
        """値の評価を伴わない構成変更と単位・生存の変化を監視する。"""

        def watch(callback_id: int) -> None:
            """次の指定時にまとめて解除できるようにする。"""
            self._tracking.append(self._callbacks.register(callback_id))

        for node in ((source,) if source == target else (source, target)):
            watch(
                om.MNodeMessage.addNodePreRemovalCallback(node, self._schedule)
            )
            watch(
                om.MNodeMessage.addAttributeChangedCallback(
                    node, self._structure
                )
            )
        for event in (
            "Undo",
            "Redo",
            "linearUnitChanged",
            "angularUnitChanged",
        ):
            watch(om.MEventMessage.addEventCallback(event, self._schedule))
        for scene in (om.MSceneMessage.kAfterNew, om.MSceneMessage.kAfterOpen):
            watch(om.MSceneMessage.addCallback(scene, self._schedule))

    def _structure(self, message: int, *_args: object) -> None:
        """通常の値変更で全属性を列挙し直さない。"""
        if message & _STRUCTURE:
            self._schedule()

    def _schedule(self, *_args: object) -> None:
        """同一操作内の通知をまとめ、シーンの変更が完了してから読む。"""
        if not self._timer.isActive():
            self._timer.start(0)

    def refresh(self) -> None:
        """選択した属性の実体を保ったまま候補を再照会する。"""
        if not self._callbacks.is_disposed:
            self._timer.stop()
            self._update_choices(reset=False)

    def _update_choices(self, *, reset: bool) -> None:
        """明示指定の変更と外部の属性変更を区別し、候補と選択を同期する。"""
        node = _object(self._node)
        dst = self.destination
        choices = (
            source_candidates(node, dst)
            if node is not None and dst is not None
            else ()
        )
        combo = self.combo_box
        if reset or choices != self._candidates:
            combo.hidePopup()
            self._candidates = choices
            with qt.QtCore.QSignalBlocker(combo):
                combo.clear()
                combo.addItem("")
                for choice in choices:
                    combo.addItem(choice.name)

        # 表示だけの同期では、削除後に作られた同名属性へ乗り換えない
        name, index = self._name, self._index or 0
        unavailable = ""
        if (
            node is not None
            and dst is not None
            and (reset or self._unavailable)
        ):
            existing = dst.source()
            if not existing.isNull and existing.node() == node:
                name = candidate_name(existing)
                index = existing.logicalIndex() if existing.isElement else 0
                if not 0 <= index <= _MAX_INDEX or not any(
                    item.name == name for item in choices
                ):
                    unavailable = existing.partialName(
                        includeNonMandatoryIndices=True,
                        includeInstancedIndices=True,
                        useAlias=False,
                        useFullAttributePath=True,
                        useLongNames=True,
                    )
                    name = ""
            elif om.MFnAttribute(dst.attribute()).name in (
                "deformRotateOrder",
                "rotateOrder",
            ):
                name = "rotateOrder"
        elif not reset:
            selected = _live_plug(self._node, self._selected)
            name = candidate_name(selected) if selected is not None else ""
        choice = next((item for item in choices if item.name == name), None)
        self._select(
            choice,
            index,
            reset=reset,
            unavailable=unavailable,
            remember=not reset and choice is None,
        )

    def _select(
        self,
        choice: SourceCandidate | None,
        index: int,
        *,
        reset: bool = False,
        unavailable: str = "",
        remember: bool = False,
    ) -> None:
        """通常の候補と既存配線専用の表示を区別し、番号欄を連動する。"""
        previous = (self.attribute_path, self._unavailable)
        node = _object(self._node)
        attr = None
        if node is not None and choice is not None:
            plug = find_attribute_plug(om.MFnDependencyNode(node), choice.name)
            attr = om.MObjectHandle(plug.attribute())
        # 削除された実体のハンドルと番号は Undo に備えて保持する
        if not remember:
            self._selected = attr
            self._index = (
                index if choice is not None and choice.is_array else None
            )
        self._name = choice.name if choice is not None else ""
        self._unavailable = unavailable
        combo = self.combo_box
        spin = self.index_spin_box
        row = self._candidates.index(choice) + 1 if choice is not None else 0
        with qt.QtCore.QSignalBlocker(combo), qt.QtCore.QSignalBlocker(spin):
            combo.setPlaceholderText(self._unavailable)
            combo.setCurrentIndex(-1 if self._unavailable else row)
            combo.setToolTip(
                f"既存の接続は新規指定の対象外です。{unavailable}"
                if unavailable
                else self.attribute_path
            )
            combo.setEnabled(bool(self._candidates) and not self._unavailable)
            spin.setValue(self.logical_index or 0)
            spin.setVisible(self.logical_index is not None)
        if reset or previous != (self.attribute_path, self._unavailable):
            self.changed.emit()

    def _activate(self, row: int) -> None:
        """再選択では論理番号を維持し、別の配列を選んだときは0から始める。"""
        if self._timer.isActive():
            self.refresh()
            return
        choice = self._candidates[row - 1] if row else None
        keep = choice is not None and choice.name == self._name
        self._select(choice, (self._index or 0) if keep else 0)
        self.committed.emit()

    def _change_index(self, index: int) -> None:
        """入力途中の桁では通知せず、番号の確定時に1回通知する。"""
        if self._timer.isActive():
            self.refresh()
            return
        if self.logical_index is not None and index != self._index:
            self._index = index
            self.combo_box.setToolTip(self.attribute_path)
            self.changed.emit()
            self.committed.emit()

    def dispose(self) -> None:
        """待機中の再照会と Maya の監視をすべて解除する。"""
        if not qt.isValid(self) or self._callbacks.is_disposed:
            return
        self._timer.stop()
        self._callbacks.dispose()
        self.combo_box.hidePopup()
        self.setEnabled(False)
