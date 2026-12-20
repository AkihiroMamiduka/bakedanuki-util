# coding: utf-8
"""共通の属性行での入力、委譲、表示の再接続を実際のMaya属性で検証する。"""

from collections.abc import Iterator

import pytest
from maya import cmds

from bd_util.maya.ui import (
    MayaAttributeEdit,
    MayaAttributeRow,
    MayaBoolPlugsBinding,
    MayaEnumPlugsBinding,
    MayaFloatPlugsBinding,
    MayaIntPlugsBinding,
    MayaStringPlugsBinding,
    maya_standard_control_height,
    resolve_bool_plug,
    resolve_enum_plug,
    resolve_float_plug,
    resolve_int_plug,
    resolve_string_plug,
)
from bd_util.ui import (
    BoolCheckBox,
    BoolComboBox,
    EnumComboBox,
    FloatSliderSpinBox,
    FloatValueStepSpinBox,
    IntSliderSpinBox,
    IntValueStepSpinBox,
    StringLineEdit,
    qt,
)


@pytest.fixture
def scene(
    qt_application: qt.QApplication, maya_standalone: None
) -> Iterator[tuple[qt.QWidget, str]]:
    """各行とBindingを同じ親に預け、テスト終了時に監視と表示単位を戻す。"""
    cmds.file(newFile=True, force=True)
    unit = cmds.currentUnit(query=True, linear=True)
    owner = qt.QWidget()
    try:
        yield owner, cmds.createNode("joint")
    finally:
        owner.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
        cmds.currentUnit(linear=unit)


def test_row_layout_and_scalar_requests(scene: tuple[qt.QWidget, str]) -> None:
    """異なる種類の入力を同じ列に揃え、明示操作だけを実値で渡す。"""
    owner, node = scene
    cmds.addAttr(
        node, longName="mode", attributeType="enum", enumName="Off=0:On=5"
    )
    visibility = MayaBoolPlugsBinding(
        [resolve_bool_plug(node, "visibility")], parent=owner
    )
    mode = MayaEnumPlugsBinding(
        [resolve_enum_plug(node, "mode")], parent=owner
    )
    label = MayaStringPlugsBinding(
        [resolve_string_plug(node, "otherType")], parent=owner
    )
    cmds.flushUndo()
    edits: list[MayaAttributeEdit] = []
    layout = qt.QVBoxLayout(owner)
    rows = [
        MayaAttributeRow(name, binding, owner, edit_handler=edits.append)
        for name, binding in (
            ("Visible", visibility),
            ("Mode", mode),
            ("Long label" * 20, label),
        )
    ]
    for row in rows:
        layout.addWidget(row)
    owner.show()
    qt.QApplication.processEvents()
    assert len({row.editor.x() for row in rows}) == 1
    for row in rows:
        assert row.name_label.alignment() & qt.Qt.AlignmentFlag.AlignRight
        assert row.input_indicator.width() == 6
        assert row.editor.height() == maya_standard_control_height(row)
    check, combo, line = (row.editor for row in rows)
    assert isinstance(check, BoolCheckBox)
    assert isinstance(combo, EnumComboBox)
    assert isinstance(line, StringLineEdit)
    assert combo.wheel_requires_focus()
    rows[1].set_wheel_editing_without_focus(True)
    assert not combo.wheel_requires_focus()
    assert not edits

    # enumは表示のインデックスと異なる属性値を持つ
    check.click()
    combo.setCurrentIndex(1)
    line.setText("arm")
    line.textEdited.emit("arm")
    line.editingFinished.emit()
    assert [edit.value for edit in edits] == [False, 5, "arm"]
    assert all(edit.kind == "value" and not edit.relative for edit in edits)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_bool_labels_and_byte_index(scene: tuple[qt.QWidget, str]) -> None:
    """色指定の方式をboolのまま委譲し、番号はbyte属性の上下限で表示する。"""
    owner, node = scene
    first, second = [
        MayaBoolPlugsBinding(
            [resolve_bool_plug(target, "drawOverride.overrideRGBColors")],
            parent=owner,
        )
        for target in (node, cmds.createNode("transform"))
    ]
    assert second.set_value(True)
    edits: list[MayaAttributeEdit] = []
    cmds.flushUndo()
    row = MayaAttributeRow(
        "Color Mode",
        first,
        owner,
        bool_labels=("インデックスカラー", "RGBカラー"),
        edit_handler=edits.append,
    )
    combo = row.editor
    assert isinstance(combo, BoolComboBox)
    assert combo.currentText() == "インデックスカラー"
    assert combo.wheel_requires_focus()
    row.set_wheel_editing_without_focus(True)
    row.set_binding(second)
    assert combo.currentText() == "RGBカラー" and not edits
    assert not combo.wheel_requires_focus()
    combo.setCurrentIndex(0)
    assert len(edits) == 1 and edits[0].value is False
    assert combo.currentText() == "RGBカラー" and second.value is True
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    index = MayaIntPlugsBinding(
        [resolve_int_plug(node, "drawOverride.overrideColor")], parent=owner
    )
    editor = MayaAttributeRow("Index", index, owner).editor
    assert isinstance(editor, IntSliderSpinBox)
    assert (editor.slider.minimum(), editor.slider.maximum()) == (0, 31)
    editor.spin_box.setValue(31)
    assert cmds.getAttr(f"{node}.overrideColor") == 31


def test_explicit_float_slider_range(scene: tuple[qt.QWidget, str]) -> None:
    """Sliderだけに0～1を指定し、範囲外の実値を表示したまま再接続する。"""
    owner, node = scene
    bindings: list[MayaFloatPlugsBinding] = []
    for name, value in (("overrideColorR", 1.5), ("overrideColorG", -0.25)):
        path = f"drawOverride.overrideColorRGB.{name}"
        binding = MayaFloatPlugsBinding(
            [resolve_float_plug(node, path)], parent=owner
        )
        assert binding.set_value(value)
        bindings.append(binding)
    first, second = bindings
    cmds.flushUndo()
    row = MayaAttributeRow("R", first, owner, slider_range=(0.0, 1.0))
    editor = row.editor
    assert isinstance(editor, FloatSliderSpinBox)
    assert editor.spin_box.value() == first.value == 1.5
    assert editor.slider.value() == editor.slider.maximum()
    row.set_binding(second)
    assert editor.spin_box.value() == second.value == -0.25
    assert editor.slider.value() == editor.slider.minimum()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 値欄の範囲を狭めず、Sliderは指定した範囲内の値だけを送る
    editor.spin_box.setValue(2.0)
    assert second.value == 2.0
    editor.slider.setValue(editor.slider.maximum() // 2)
    assert second.value == 0.5 and first.value == 1.5


def test_slider_limits_and_options(scene: tuple[qt.QWidget, str]) -> None:
    """片側の制限とSliderの共通範囲を使い、無効な表示指定を拒否する。"""
    owner, node = scene
    cmds.addAttr(node, longName="level", attributeType="double", minValue=0)
    binding = MayaFloatPlugsBinding(
        [resolve_float_plug(node, "level")], parent=owner
    )
    editor = MayaAttributeRow(
        "Level", binding, owner, slider_range=(-1.0, 1.0)
    ).editor
    assert isinstance(editor, FloatSliderSpinBox)
    assert editor.slider.effectiveFloatRange() == (0.0, 1.0)
    assert editor.spin_box.minimum() == 0 and editor.spin_box.maximum() > 1
    with pytest.raises(ValueError):
        MayaAttributeRow("Level", binding, owner, slider_range=(2.0, 1.0))
    with pytest.raises(TypeError):
        MayaAttributeRow("Level", binding, owner, bool_labels=("A", "B"))
    visible = MayaBoolPlugsBinding(
        [resolve_bool_plug(node, "visibility")], parent=owner
    )
    with pytest.raises(TypeError):
        MayaAttributeRow("Visible", visible, owner, slider_range=(0.0, 1.0))


def test_delegated_distance_input(scene: tuple[qt.QWidget, str]) -> None:
    """直接入力とStep差分をmとcmで通知し、Step設定を値入力に含めない。"""
    owner, node = scene
    cmds.currentUnit(linear="m")
    binding = MayaFloatPlugsBinding(
        [resolve_float_plug(node, "translateX")], parent=owner
    )
    edits: list[MayaAttributeEdit] = []
    row = MayaAttributeRow(
        "X", binding, owner, single_step=1.0, edit_handler=edits.append
    )
    editor = row.editor
    assert isinstance(editor, FloatValueStepSpinBox)
    assert editor.spin_box.wheel_requires_focus()
    assert editor.step_spin_box.wheel_requires_focus()
    row.set_wheel_editing_without_focus(True)
    assert not editor.spin_box.wheel_requires_focus()
    assert not editor.step_spin_box.wheel_requires_focus()

    steps: list[float] = []
    row.step_changed.connect(steps.append)
    cmds.flushUndo()
    editor.setSingleStep(0.1)
    editor.spin_box.setValue(1.5)
    editor.spin_box.stepBy(-2)
    assert steps == [0.1]
    direct, delta = edits
    assert direct.kind == "value" and not direct.relative
    assert (direct.display_value, direct.value) == (1.5, 150.0)
    assert delta.kind == "step" and delta.relative
    assert (delta.display_value, delta.value) == (-0.2, -20.0)
    assert binding.value == editor.spin_box.value() == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_default_step_and_value(scene: tuple[qt.QWidget, str]) -> None:
    """委譲がなければStepは各現在値から増減し、直接入力は同じ値に揃える。"""
    owner, node = scene
    names = ("first", "second")
    for name, value in zip(names, (1, 5)):
        cmds.addAttr(
            node, longName=name, attributeType="long", defaultValue=value
        )
    binding = MayaIntPlugsBinding(
        [resolve_int_plug(node, name) for name in names], parent=owner
    )
    row = MayaAttributeRow("Count", binding, owner, single_step=2)
    editor = row.editor
    assert isinstance(editor, IntValueStepSpinBox)
    cmds.flushUndo()
    editor.spin_box.stepBy(1)
    assert [cmds.getAttr(f"{node}.{name}") for name in names] == [3, 7]
    cmds.undo()
    qt.QApplication.processEvents()
    assert [cmds.getAttr(f"{node}.{name}") for name in names] == [1, 5]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    editor.spin_box.setValue(10)
    assert [cmds.getAttr(f"{node}.{name}") for name in names] == [10, 10]


@pytest.mark.parametrize("integer", [False, True])
def test_discard_numeric_input(
    scene: tuple[qt.QWidget, str],
    monkeypatch: pytest.MonkeyPatch,
    integer: bool,
) -> None:
    """接続を保ったまま、値・演算・Stepの下書きだけを破棄する。"""
    owner, node = scene
    cmds.addAttr(
        node,
        longName="amount",
        attributeType="long" if integer else "double",
        defaultValue=4,
    )
    binding = (
        MayaIntPlugsBinding([resolve_int_plug(node, "amount")], parent=owner)
        if integer
        else MayaFloatPlugsBinding(
            [resolve_float_plug(node, "amount")], parent=owner
        )
    )
    edits: list[MayaAttributeEdit] = []
    row = MayaAttributeRow("Amount", binding, owner, edit_handler=edits.append)
    editor = row.editor
    assert isinstance(editor, (IntValueStepSpinBox, FloatValueStepSpinBox))
    editor.setSingleStep(2)
    spin, step = editor.spin_box, editor.step_spin_box
    spin.setArithmeticEnabled(True)
    original = spin.text(), step.text()

    def reject_rebind(*_args: object) -> None:
        """同じ入力元への付け替えも検出する。"""
        pytest.fail("下書きの破棄で入力元が再接続されました")

    monkeypatch.setattr(type(editor), "set_source", reject_rebind)
    monkeypatch.setattr(type(spin), "set_source", reject_rebind)
    cmds.flushUndo()
    for draft in ("99", "*=3"):
        spin.lineEdit().setText(draft)
        spin.lineEdit().setModified(True)
        step.lineEdit().setText("77")
        step.lineEdit().setModified(True)
        row.discard_pending_input()
        assert (spin.text(), step.text()) == original
        spin.interpretText()
        step.interpretText()
        assert editor.singleStep() == 2
        assert not edits and cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 表示は更新に追従し、次の操作を元の委譲先へ一度だけ渡す
    assert row.binding is binding
    assert binding.set_value(6)
    assert spin.value() == 6
    spin.stepBy(1)
    (request,) = edits
    assert request.kind == "step" and request.value == 2
    assert binding.value == 6


def test_discard_string_input(scene: tuple[qt.QWidget, str]) -> None:
    """文字列の下書きがフォーカス移動で後から送信されない。"""
    owner, node = scene
    binding = MayaStringPlugsBinding(
        [resolve_string_plug(node, "otherType")], parent=owner
    )
    edits: list[MayaAttributeEdit] = []
    row = MayaAttributeRow("Label", binding, owner, edit_handler=edits.append)
    line = row.editor
    assert isinstance(line, StringLineEdit)
    cmds.flushUndo()
    line.setText("arm")
    line.textEdited.emit("arm")
    row.discard_pending_input()
    assert line.text() == binding.value
    line.editingFinished.emit()
    assert not edits and cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_discard_slider_input(scene: tuple[qt.QWidget, str]) -> None:
    """確定済みの値を残し、操作中のスライダーと値欄の下書きを終了する。"""
    owner, node = scene
    binding = MayaIntPlugsBinding(
        [resolve_int_plug(node, "drawOverride.overrideColor")], parent=owner
    )
    row = MayaAttributeRow("Index", binding, owner)
    editor = row.editor
    assert isinstance(editor, IntSliderSpinBox)
    cmds.flushUndo()
    editor.slider.setSliderDown(True)
    assert binding.view_model.is_editing
    editor.slider.setValue(5)
    editor.spin_box.lineEdit().setText("8")
    row.discard_pending_input()
    assert not binding.view_model.is_editing
    assert not editor.slider.isSliderDown()
    editor.spin_box.interpretText()
    assert binding.value == editor.spin_box.value() == 5
    cmds.undo()
    qt.QApplication.processEvents()
    assert editor.slider.value() == editor.spin_box.value() == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("boolean", [False, True])
def test_discard_combo_popup(
    scene: tuple[qt.QWidget, str], boolean: bool
) -> None:
    """候補を開いたまま編集対象を切り替えても、値を変えずに閉じる。"""
    owner, node = scene
    binding = (
        MayaBoolPlugsBinding(
            [resolve_bool_plug(node, "visibility")], parent=owner
        )
        if boolean
        else MayaEnumPlugsBinding(
            [resolve_enum_plug(node, "rotateOrder")], parent=owner
        )
    )
    row = MayaAttributeRow(
        "Mode", binding, owner, bool_labels=("Off", "On") if boolean else None
    )
    combo = row.editor
    assert isinstance(combo, (EnumComboBox, BoolComboBox))
    owner.show()
    cmds.flushUndo()
    index = combo.currentIndex()
    combo.showPopup()
    qt.QApplication.processEvents()
    assert combo.view().isVisible()
    row.discard_pending_input()
    assert not combo.view().isVisible()
    assert combo.currentIndex() == index
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_rebind_after_dispose(scene: tuple[qt.QWidget, str]) -> None:
    """派生行を再利用し、旧Bindingの終了後もStepと新しい書込先を保つ。"""

    class ToolRow(MayaAttributeRow):
        """ツール固有の属性行として共通部品を継承する。"""

    owner, node = scene
    first, second, angle = [
        MayaFloatPlugsBinding([resolve_float_plug(node, name)], parent=owner)
        for name in ("translateX", "translateY", "rotateX")
    ]
    row = ToolRow("Distance", first, owner)
    editor = row.editor
    assert isinstance(editor, FloatValueStepSpinBox)
    editor.setSingleStep(0.5)
    cmds.flushUndo()
    first.dispose()
    first.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert not row.can_reuse_binding(angle)
    row.set_binding(second)
    assert not row.can_reuse_binding(first)
    assert not row.try_set_binding(first)
    assert row.binding is second
    assert editor.singleStep() == 0.5
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    editor.spin_box.stepBy(2)
    assert cmds.getAttr(f"{node}.translateX") == 0
    assert cmds.getAttr(f"{node}.translateY") == pytest.approx(1.0)


def test_rebind_and_slider_requests(scene: tuple[qt.QWidget, str]) -> None:
    """同範囲の属性へ付け替え、旧属性の通知や異なる範囲の混入を防ぐ。"""
    owner, node = scene
    bindings: list[MayaFloatPlugsBinding] = []
    for name, maximum in (("first", 1), ("second", 1), ("wide", 2)):
        cmds.addAttr(
            node,
            longName=name,
            attributeType="double",
            minValue=0,
            maxValue=maximum,
        )
        bindings.append(
            MayaFloatPlugsBinding(
                [resolve_float_plug(node, name)],
                track_input_state=True,
                parent=owner,
            )
        )
    first, second, wide = bindings
    edits: list[MayaAttributeEdit] = []
    row = MayaAttributeRow("Weight", first, owner, edit_handler=edits.append)
    editor = row.editor
    assert isinstance(editor, FloatSliderSpinBox)
    cmds.setAttr(f"{node}.first", lock=True)
    first.refresh()
    assert row.input_indicator.input_state == "locked"
    assert row.can_reuse_binding(second)
    assert row.try_set_binding(second)
    assert row.editor is editor and editor.slider.isEnabled()
    assert row.input_indicator.input_state != "locked"
    assert not row.can_reuse_binding(wide)
    assert not row.try_set_binding(wide)
    assert row.binding is second and row.editor is editor
    with pytest.raises(ValueError):
        row.set_binding(wide)

    # 旧Bindingを生かしたまま値を変えても、新しい入力欄には届かない
    cmds.setAttr(f"{node}.first", lock=False)
    first.refresh()
    assert first.set_value(0.25)
    qt.QApplication.processEvents()
    assert editor.spin_box.value() == 0 and not edits
    cmds.flushUndo()
    editor.slider.setValue(editor.slider.maximum())
    (request,) = edits
    assert request.kind == "slider" and not request.relative
    assert request.value == 1 and second.value == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_rebind_during_slider_finish(scene: tuple[qt.QWidget, str]) -> None:
    """Sliderの終了通知で選び直した場合も、値欄と増減の対象を一致させる。"""
    owner, node = scene
    bindings: list[MayaFloatPlugsBinding] = []
    for name in ("before", "middle", "latest"):
        cmds.addAttr(
            node,
            longName=name,
            attributeType="double",
            minValue=0,
            maxValue=10,
        )
        bindings.append(
            MayaFloatPlugsBinding(
                [resolve_float_plug(node, name)], parent=owner
            )
        )
    before, middle, latest = bindings
    row = MayaAttributeRow("Weight", before, owner)
    editor = row.editor
    assert isinstance(editor, FloatSliderSpinBox)

    def choose_latest() -> None:
        """終了通知から最後の入力先へ変更する。"""
        row.set_binding(latest)

    cmds.flushUndo()
    editor.slider.sliderPressed.emit()
    editor.slider.editFinished.connect(choose_latest)
    row.set_binding(middle)
    assert row.binding is latest
    assert editor.spin_box.view_model is latest.view_model
    assert editor.slider.view_model is latest.view_model
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    editor.spin_box.stepUp()
    assert before.value == middle.value == 0
    assert latest.value == editor.spin_box.singleStep()
