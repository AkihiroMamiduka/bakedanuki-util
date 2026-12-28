from dataclasses import dataclass
from typing import Literal, assert_type

from maya.api import OpenMaya as om
from PySide6 import QtGui, QtWidgets

from bd_util import Nodes
from bd_util.maya.attr.connection import SourceCandidate, source_candidates
from bd_util.maya.node.operator.attr.define.std.at.scalar.numeric.bool import (
    BoolPlugOperator,
)
from bd_util._sample.maya.ui.bool_sample.bool_views import (
    BoolViewsWidget,
    BoolViewsWindow,
    BoolViewsWindowManager,
    VisibilityData,
)
from bd_util.maya.ui import (
    AttributePicker,
    MayaAttributeBinding,
    MayaAttributeEdit,
    MayaAttributeRow,
    MayaScalarValue,
    get_existing_directory_near as get_maya_existing_directory_near,
    get_open_file_names_near as get_maya_open_file_names_near,
    get_save_file_name_near as get_maya_save_file_name_near,
    DockOptions,
    DockRestoreSpec,
    MayaCallbackRegistry,
    MayaBoolBinding,
    MayaBoolPlugsBinding,
    MayaBoolPlugStore,
    MayaBoolPlugView,
    MayaDockableWindow,
    MayaDockableWindowController,
    MayaFloatPlugsBinding,
    MayaUiStateTracker,
    MayaWindowController,
    NodePicker,
    create_ui_state_manager,
    create_unfocused_wheel_settings,
    get_main_window,
    maya_standard_control_height,
    reset_and_show_ui_layout,
    reset_ui_layout,
    resolve_bool_plug,
)
from bd_util.ui import (
    ArithmeticOperator,
    AttributeNameLabel,
    AttributeRowSelection,
    FieldSelectionDrag,
    FieldSelectionTarget,
    FieldTextSelection,
    MultiplierDrag,
    ValueDrag,
    ValueDragField,
    ValueDragMode,
    use_row_context_menu,
    CollapsibleGroup,
    SectionGroup,
    GroupBox,
    SearchableComboBox,
    SegmentedButtonGroup,
    HorizontalSeparator,
    VerticalSeparator,
    StatusIndicator,
    PathLineEdit,
    add_menu_section,
    add_path_actions,
    BoolBinding,
    BoolCheckBox,
    BoolComboBox,
    BoolPushButton,
    BoolRadioButtonGroup,
    BoolStatusLabel,
    BoolValue,
    BoolValueStore,
    BoolViewModel,
    DialogAnchorTracker,
    FloatSliderSpinBox,
    FloatSpinBox,
    FloatStepProfile,
    FloatStepSetting,
    FloatUnitKind,
    FloatViewModel,
    IntSpinBox,
    IntViewModel,
    PythonBoolAttributeStore,
    SettingsPath,
    STANDARD_ATTRIBUTE_EDITOR_WIDTH,
    STANDARD_CONTROL_HEIGHT,
    SetBoolCommand,
    UiStateManager,
    UnfocusedWheelSettings,
    UnfocusedWheelMenu,
    WindowController,
    apply_standard_control_style,
    calculate_arithmetic,
    parse_arithmetic,
    confirm_items_near,
    ensure_window_on_screen,
    exec_dialog_near,
    place_dialog_near,
    get_existing_directory_near,
    get_open_file_names_near,
    get_save_file_name_near,
    standard_control_height,
    warning_near,
    qt,
)


class SampleWindow(QtWidgets.QDialog):
    pass


def check_arithmetic_request(spin: FloatSpinBox | IntSpinBox) -> None:
    """整数・小数欄から四則演算を同じ型の関数で受け取れることを確認する。"""

    def request(operator: ArithmeticOperator, operand: int | float) -> None:
        """演算子の候補と小数の倍率を受け取る数値型を確認する。"""
        assert_type(operator, Literal["+=", "-=", "*=", "/="])
        assert_type(operand, int | float)

    assert_type(
        FloatSpinBox(FloatViewModel(), arithmetic_enabled=True), FloatSpinBox
    )
    assert_type(
        IntSpinBox(IntViewModel(), arithmetic_enabled=True), IntSpinBox
    )
    assert_type(spin.isArithmeticEnabled(), bool)
    assert_type(spin.setArithmeticEnabled(True), None)
    assert_type(spin.setArithmeticRequestHandler(request), None)
    assert_type(spin.setArithmeticRequestHandler(None), None)
    assert_type(calculate_arithmetic(13, "*=", 1.5), int)
    assert_type(calculate_arithmetic(2.0, "/=", 2), float)
    assert_type(
        parse_arithmetic("*=1.5", integer=True),
        tuple[ArithmeticOperator, int | float] | None,
    )


def check_attribute_row(binding: MayaAttributeBinding) -> None:
    """共通の属性行から表示部品と入力要求の型を辿れることを確認する。"""
    edits: list[MayaAttributeEdit] = []
    row = MayaAttributeRow("Axis", binding, edit_handler=edits.append)
    assert_type(row.binding, MayaAttributeBinding)
    assert_type(
        MayaAttributeRow.focus_adjacent([row], forward=True), qt.QWidget | None
    )
    assert_type(row.name_label, AttributeNameLabel)
    assert_type(row.name_label.text(), str)
    assert_type(row.can_reuse_binding(binding), bool)
    assert_type(row.try_set_binding(binding), bool)
    assert_type(row.set_binding(binding), None)
    assert_type(row.discard_pending_input(), None)
    assert_type(row.set_edit_handler(None), None)
    assert_type(row.set_wheel_editing_without_focus(True), None)
    assert_type(use_row_context_menu(row.editor), None)
    if isinstance(binding, MayaBoolPlugsBinding):
        mode = MayaAttributeRow("Mode", binding, bool_labels=("Index", "RGB"))
        if isinstance(mode.editor, BoolComboBox):
            assert_type(mode.editor.wheel_requires_focus(), bool)
    if isinstance(binding, MayaFloatPlugsBinding):
        color = MayaAttributeRow("R", binding, slider_range=(0.0, 1.0))
        if isinstance(color.editor, FloatSliderSpinBox):
            assert_type(color.editor.slider.floatRange(), tuple[float, float])
    selection = AttributeRowSelection(row)
    assert_type(selection.set_rows({"axis1": row.name_label}), None)
    assert_type(
        selection.set_rows(
            {"size": row.name_label},
            fields={"size": (qt.QDoubleSpinBox(row), qt.QSpinBox(row))},
            field_names=lambda name, column: (name,),
        ),
        None,
    )
    assert_type(selection.selected_names(), tuple[str, ...])
    assert_type(selection.refresh_field_selection(), None)
    assert_type(selection.select_for_menu("axis1"), None)
    assert_type(selection.clear(), None)
    field_drag = FieldSelectionDrag(row, threshold=6, horizontal_ratio=1.5)
    inputs: dict[tuple[str, str], FieldSelectionTarget] = {
        ("size", "value"): qt.QDoubleSpinBox(row),
        ("size", "step"): qt.QSpinBox(row),
        ("name", "value"): qt.QLineEdit(row),
    }
    assert_type(field_drag.set_fields(inputs), None)
    assert_type(field_drag.is_active, bool)
    assert_type(field_drag.cancel(), None)
    text_selection = FieldTextSelection(row)
    value = inputs["size", "value"]
    assert_type(text_selection.begin(value), None)
    assert_type(text_selection.source, FieldSelectionTarget | None)
    assert_type(text_selection.set_targets(inputs.values()), None)
    assert_type(text_selection.transfer(value, qt.QLineEdit(row)), None)
    assert_type(text_selection.clear(), None)
    drag = MultiplierDrag(row, pixels_per_doubling=120)
    if isinstance(row.editor, FloatSliderSpinBox):
        assert_type(
            drag.set_rows({"size": (row.name_label, row.editor.spin_box)}),
            None,
        )
    assert_type(drag.is_active, bool)
    if drag.is_active:
        assert_type(drag.set_factor_range(minimum=0.5, maximum=2.0), None)
    assert_type(drag.cancel(), None)
    value_drag = ValueDrag(row, threshold=6, horizontal_ratio=1.5)
    fields: dict[str, tuple[qt.QWidget, ValueDragField]] = {
        "number": (row.name_label, qt.QSpinBox(row)),
        "enabled": (qt.QLabel(row), qt.QCheckBox(row)),
        "style": (qt.QLabel(row), qt.QComboBox(row)),
    }
    assert_type(value_drag.set_rows(fields), None)
    assert_type(value_drag.mode, ValueDragMode | None)
    assert_type(value_drag.is_active, bool)
    if value_drag.mode == "step":
        other = MayaAttributeRow("Other", binding)
        assert_type(row.begin_step_ladder(value_drag), bool)
        assert_type(row.begin_step_ladder(value_drag, other), bool)
    if value_drag.mode == "multiply":
        assert_type(value_drag.set_factor_range(maximum=3.0), None)
        assert_type(row.begin_multiplier_ladder(value_drag), bool)
    assert_type(value_drag.cancel(), None)
    for edit in edits:
        assert_type(edit.value, MayaScalarValue)
        assert_type(edit.display_value, MayaScalarValue)
        assert_type(edit.relative, bool)


assert_type(exec_dialog_near(SampleWindow(), qt.QPoint(100, 100)), int)
assert_type(
    exec_dialog_near(SampleWindow(), qt.QPoint(), track_child_messages=False),
    int,
)
assert_type(PathLineEdit("C:/work").isReadOnly(), bool)
assert_type(GroupBox(), GroupBox)
assert_type(GroupBox(qt.QWidget()), GroupBox)
assert_type(GroupBox("フィルター", qt.QWidget()).title(), str)
assert_type(HorizontalSeparator(), HorizontalSeparator)
assert_type(HorizontalSeparator(qt.QWidget()), HorizontalSeparator)
assert_type(VerticalSeparator(), VerticalSeparator)
assert_type(VerticalSeparator(qt.QWidget()), VerticalSeparator)
group = CollapsibleGroup(
    "Axis", qt.QWidget(), expanded=False, header_height=24
)
assert_type(group.content_widget, QtWidgets.QWidget)
assert_type(group.toggle_action, QtGui.QAction)
assert_type(group.is_expanded(), bool)
assert_type(group.set_expanded(True), None)
assert_type(group.expand_all(), None)
assert_type(group.collapse_all(), None)
assert_type(group.create_context_menu(), QtWidgets.QMenu)
assert_type(SectionGroup("Color"), SectionGroup)
section = SectionGroup("Display", group.content_widget, header_height=24)
assert_type(section.content_widget, QtWidgets.QWidget)
assert_type(section.create_context_menu(), QtWidgets.QMenu)
assert_type(add_menu_section(qt.QMenu(), "操作"), QtWidgets.QWidgetAction)
assert_type(
    confirm_items_near(
        None,
        "確認",
        "実行しますか？",
        ("A", "B"),
        qt.QPoint(),
        label="対象（2件）",
        warning="元に戻せません。",
    ),
    bool,
)
assert_type(add_path_actions(qt.QMenu(), "C:/work", qt.QPoint()), None)
assert_type(
    SampleWindow().setMinimumWidth(STANDARD_ATTRIBUTE_EDITOR_WIDTH), None
)
facade_combo = qt.QComboBox(parent=None)
assert_type(facade_combo, qt.QComboBox)
indicator = StatusIndicator(facade_combo, color="#00A496", diameter=8)
assert_type(indicator.color, str)
assert_type(indicator.diameter, int)
assert_type(indicator.set_color("#D65C5C"), None)
assert_type(indicator.set_diameter(10), None)
segments = SegmentedButtonGroup(
    ("A", "B", "C"), facade_combo, columns=2, button_height=18
)
assert_type(segments.activated, qt.QtCore.SignalInstance)
assert_type(segments.current_index(), int)
assert_type(segments.set_current_index(1), None)
assert_type(segments.button(1), qt.QToolButton)
search_combo = SearchableComboBox(parent=None)
assert_type(search_combo.search_edit, qt.QLineEdit)
assert_type(search_combo.results_view, qt.QListView)
assert_type(search_combo.currentIndex(), int)
assert_type(search_combo.currentText(), str)
assert_type(search_combo.showPopup(), None)
assert_type(search_combo.hidePopup(), None)
assert_type(facade_combo.maxVisibleItems(), int)
assert_type(facade_combo.setMaxVisibleItems(12), None)
assert_type(standard_control_height(facade_combo), int)
assert_type(maya_standard_control_height(facade_combo), int)
assert_type(
    apply_standard_control_style(facade_combo, height=STANDARD_CONTROL_HEIGHT),
    None,
)
original_combo: QtWidgets.QComboBox = facade_combo
with place_dialog_near(SampleWindow(), qt.QPoint(100, 100)) as placement:
    assert_type(placement, None)
assert_type(
    get_maya_existing_directory_near(
        None, "出力先", "", qt.QPoint(), initial_size=qt.QSize(1200, 650)
    ),
    str,
)
assert_type(DialogAnchorTracker(SampleWindow()).position(), qt.QPoint)
assert_type(
    get_maya_open_file_names_near(
        None,
        "追加",
        "",
        "JSON (*.json)",
        qt.QPoint(),
        initial_size=qt.QSize(1200, 650),
    ),
    tuple[list[str], str],
)
assert_type(
    get_maya_save_file_name_near(
        None,
        "保存",
        "",
        "JSON (*.json)",
        qt.QPoint(),
        "json",
        initial_size=qt.QSize(1200, 650),
    ),
    tuple[str, str],
)
assert_type(
    DialogAnchorTracker(SampleWindow()).position(SampleWindow()), qt.QPoint
)
assert_type(
    warning_near(None, "確認", "未保存です", qt.QPoint(100, 100)),
    qt.QMessageBox.StandardButton,
)
assert_type(
    get_existing_directory_near(None, "出力先", "", qt.QPoint()),
    str,
)
assert_type(
    get_open_file_names_near(None, "読込", "", "JSON (*.json)", qt.QPoint()),
    tuple[list[str], str],
)
assert_type(
    get_save_file_name_near(None, "保存", "", "JSON (*.json)", qt.QPoint()),
    tuple[str, str],
)


@dataclass
class SampleBoolData:
    visible: bool = True


class SampleDockableWindow(MayaDockableWindow):
    pass


class FacadeWidget(qt.QWidget):
    changed = qt.Signal()


window_controller = WindowController(SampleWindow)
assert_type(window_controller.window, SampleWindow | None)
assert_type(window_controller.show(), SampleWindow)
assert_type(window_controller.retain, bool)
assert_type(ensure_window_on_screen(SampleWindow()), bool)

maya_window_controller = MayaWindowController(SampleWindow)
assert_type(maya_window_controller.window, SampleWindow | None)
assert_type(maya_window_controller.show(), SampleWindow)
assert_type(maya_window_controller.settings_path, SettingsPath | None)
assert_type(maya_window_controller.retain, bool)

persistent_maya_window_controller = MayaWindowController(
    SampleWindow,
    settings_path="sample_tool/windows/main",
)
assert_type(persistent_maya_window_controller.show(), SampleWindow)
assert_type(
    persistent_maya_window_controller.settings_path,
    SettingsPath | None,
)

settings_path = SettingsPath("sample_tool/windows/main")
assert_type(settings_path.tool_name, str)
assert_type(settings_path.group_path, str)
assert_type(get_main_window(), QtWidgets.QWidget | None)

dockable_controller = MayaDockableWindowController(
    SampleDockableWindow,
    control_id="sampleDockableWindow",
    restore=DockRestoreSpec("sample_tool.ui"),
    dock_options=DockOptions(),
)
assert_type(dockable_controller.window, SampleDockableWindow | None)
assert_type(dockable_controller.show(), SampleDockableWindow)
assert_type(dockable_controller.restore(), SampleDockableWindow)
assert_type(dockable_controller.ensure_on_screen(), bool)
assert_type(dockable_controller.control_id, str)
assert_type(dockable_controller.workspace_control_name, str)
assert_type(dockable_controller.dock_options.retain, bool)

wheel_settings = create_unfocused_wheel_settings(
    "sample_tool/preferences/main", parent=QtWidgets.QWidget()
)
assert_type(wheel_settings, UnfocusedWheelSettings)
assert_type(wheel_settings.common_enabled, bool)
assert_type(wheel_settings.override, bool | None)
assert_type(wheel_settings.enabled, bool)
assert_type(wheel_settings.set_common_enabled(True), bool)
assert_type(wheel_settings.set_override(False), bool)
assert_type(wheel_settings.set_override(None), bool)
wheel_menu = UnfocusedWheelMenu(QtWidgets.QMenu(), wheel_settings)
assert_type(wheel_menu.settings, UnfocusedWheelSettings)
assert_type(wheel_menu.common_action, QtGui.QAction)
assert_type(wheel_menu.override_menu, QtWidgets.QMenu)
assert_type(wheel_menu.override_actions, dict[bool | None, QtGui.QAction])
assert_type(wheel_menu.dispose(), None)

ui_state_manager = create_ui_state_manager("sample_tool/windows/main")
assert_type(ui_state_manager, UiStateManager)
assert_type(ui_state_manager.settings_path, SettingsPath)
assert_type(ui_state_manager.registered_keys, tuple[str, ...])
assert_type(
    ui_state_manager.register_splitter(
        "main_splitter",
        QtWidgets.QSplitter(),
    ),
    None,
)
assert_type(
    ui_state_manager.register_tab_widget(
        "main_tabs",
        QtWidgets.QTabWidget(),
    ),
    None,
)
assert_type(
    ui_state_manager.register_combo_box(
        "input_space",
        QtWidgets.QComboBox(),
    ),
    None,
)
assert_type(
    ui_state_manager.register_combo_box("facade_space", facade_combo),
    None,
)
checkable_action = qt.QAction("Option")
checkable_action.setCheckable(True)
assert_type(
    ui_state_manager.register_checkable_action(
        "option",
        checkable_action,
    ),
    None,
)
step_profile = FloatStepProfile()
step_setting = FloatStepSetting("translate.translateX", "distance", 0.1)
assert_type(step_setting.key, str)
assert_type(step_setting.unit_kind, FloatUnitKind)
assert_type(step_setting.single_step, float)
assert_type(step_profile.entries, tuple[FloatStepSetting, ...])
assert_type(
    step_profile.single_step("translate.translateX", "distance"),
    float | None,
)
assert_type(
    step_profile.set_single_step("translate.translateX", "distance", 0.1),
    bool,
)
assert_type(step_profile.replace_entries((step_setting,)), bool)
assert_type(step_profile.remove("translate.translateX", "distance"), bool)
assert_type(step_profile.clear(), bool)
assert_type(
    ui_state_manager.register_float_step_profile(
        "attribute_steps", step_profile
    ),
    None,
)
assert_type(ui_state_manager.save(), bool)
assert_type(ui_state_manager.save_cached(), bool)
assert_type(ui_state_manager.restore(), frozenset[str])
assert_type(ui_state_manager.clear(), bool)

ui_state_tracker = MayaUiStateTracker(
    ui_state_manager,
    SampleDockableWindow(),
)
assert_type(ui_state_tracker.manager, UiStateManager)
assert_type(ui_state_tracker.restore(), None)
assert_type(ui_state_tracker.save(), bool)
assert_type(ui_state_tracker.dispose(), None)

callback_owner = SampleWindow()
node_picker = NodePicker(
    callback_owner,
    allow_pick_next=True,
    node_types=("transform", "joint"),
    node_resolver=lambda node: node,
)
assert_type(node_picker.button, QtWidgets.QPushButton)
assert_type(node_picker.line_edit, QtWidgets.QLineEdit)
assert_type(node_picker.node_name, str)
assert_type(node_picker.node, om.MObject | None)
assert_type(node_picker.error, str)
assert_type(node_picker.is_picking, bool)
assert_type(node_picker.set_node(node_picker.node), None)
assert_type(node_picker.set_node("rig:driver"), None)
assert_type(node_picker.set_missing("rig:driver", "接続元なし"), None)
assert_type(node_picker.start_pick(), None)
assert_type(node_picker.cancel_pick(), None)
attribute_picker = AttributePicker(
    callback_owner, destination="target.offsetParentMatrix"
)
assert_type(attribute_picker.combo_box, SearchableComboBox)
assert_type(attribute_picker.index_spin_box, QtWidgets.QSpinBox)
assert_type(attribute_picker.candidates, tuple[SourceCandidate, ...])
assert_type(attribute_picker.destination, om.MPlug | None)
assert_type(attribute_picker.source, om.MPlug | None)
assert_type(attribute_picker.attribute_name, str)
assert_type(attribute_picker.logical_index, int | None)
assert_type(attribute_picker.attribute_path, str)
assert_type(attribute_picker.unavailable_path, str)
assert_type(attribute_picker.set_node(node_picker.node), None)
assert_type(attribute_picker.set_attribute("worldMatrix", index=2), None)
assert_type(
    attribute_picker.set_destination(attribute_picker.destination), None
)
if node_picker.node is not None and attribute_picker.destination is not None:
    assert_type(
        source_candidates(node_picker.node, attribute_picker.destination),
        tuple[SourceCandidate, ...],
    )
assert_type(attribute_picker.refresh(), None)
assert_type(attribute_picker.dispose(), None)
assert_type(node_picker.dispose(), None)
callback_registry = MayaCallbackRegistry(callback_owner)
assert_type(callback_registry.remove_many((1, 2)), int)
assert_type(callback_registry.callback_ids, tuple[int, ...])
assert_type(callback_registry.is_disposed, bool)
assert_type(callback_registry.register(42), int)
assert_type(callback_registry.remove(42), bool)
assert_type(callback_registry.dispose(), None)

dockable_ui_state_tracker = MayaUiStateTracker.for_dockable(
    ui_state_manager,
    SampleDockableWindow(),
)
assert_type(dockable_ui_state_tracker, MayaUiStateTracker)
normal_ui_state_tracker = MayaUiStateTracker.for_window(
    ui_state_manager,
    SampleWindow(),
)
assert_type(normal_ui_state_tracker, MayaUiStateTracker)
assert_type(
    reset_ui_layout(
        dockable_controller,
        "sample_tool/windows/main",
    ),
    bool,
)
assert_type(
    reset_ui_layout(
        maya_window_controller,
        "sample_tool/windows/main",
        clear_widget_state=False,
    ),
    bool,
)
assert_type(
    reset_and_show_ui_layout(
        dockable_controller,
        "sample_tool/windows/main",
    ),
    SampleDockableWindow,
)
assert_type(
    reset_and_show_ui_layout(
        maya_window_controller,
        "sample_tool/windows/main",
    ),
    SampleWindow,
)

facade_widget = FacadeWidget()
assert_type(facade_widget, FacadeWidget)
assert_type(qt.QLabel(), QtWidgets.QLabel)
assert_type(qt.QAction(), QtGui.QAction)

bool_view_model = BoolViewModel(False)
assert_type(bool_view_model.value, BoolValue)
assert_type(bool_view_model.value.value, bool)
assert_type(bool_view_model.set_value_command, SetBoolCommand)
assert_type(bool_view_model.set_value_command.can_execute, bool)
assert_type(bool_view_model.set_value_command.execute(True), bool)
assert_type(bool_view_model.store, BoolValueStore | None)
assert_type(bool_view_model.is_disposed, bool)

sample_bool_data = SampleBoolData()
python_bool_store = PythonBoolAttributeStore(sample_bool_data, "visible")
assert_type(
    python_bool_store,
    PythonBoolAttributeStore[SampleBoolData],
)
assert_type(python_bool_store.instance, SampleBoolData)
assert_type(python_bool_store.attribute_name, str)
assert_type(python_bool_store.is_available, bool)
assert_type(python_bool_store.is_writable, bool)
assert_type(python_bool_store.read(), bool)
assert_type(python_bool_store.write(False), bool)
assert_type(bool_view_model.attach_store(python_bool_store), None)

bool_binding = BoolBinding.from_attribute(sample_bool_data, "visible")
assert_type(
    bool_binding, BoolBinding[PythonBoolAttributeStore[SampleBoolData]]
)
assert_type(bool_binding.store, PythonBoolAttributeStore[SampleBoolData])
assert_type(bool_binding.store.instance, SampleBoolData)
assert_type(bool_binding.view_model, BoolViewModel)
assert_type(bool_binding.value, bool)
assert_type(bool_binding.is_disposed, bool)
assert_type(bool_binding.set_value(False), bool)
assert_type(bool_binding.refresh(), bool)
assert_type(
    BoolBinding(python_bool_store),
    BoolBinding[PythonBoolAttributeStore[SampleBoolData]],
)
assert_type(bool_binding.dispose(), None)

# sampleのFeature WidgetとWindow管理APIが具体型を維持することを確認する。
sample_visibility_data = VisibilityData()
bool_views_widget = BoolViewsWidget(
    sample_visibility_data,
    "visible_by_default",
)
assert_type(bool_views_widget, BoolViewsWidget)
assert_type(bool_views_widget.value, bool)
assert_type(bool_views_widget.maya_view, MayaBoolPlugView | None)
assert_type(bool_views_widget.set_value(False), bool)
assert_type(bool_views_widget.refresh_from_data(), bool)

bool_views_window = BoolViewsWindow(
    sample_visibility_data,
    "visible_by_default",
)
assert_type(bool_views_window, BoolViewsWindow)
assert_type(bool_views_window.bool_views_widget, BoolViewsWidget)

bool_views_window_manager = BoolViewsWindowManager()
assert_type(bool_views_window_manager.window, BoolViewsWindow | None)
assert_type(
    bool_views_window_manager.show(
        sample_visibility_data,
        "visible_by_default",
    ),
    BoolViewsWindow,
)
assert_type(bool_views_window_manager.set_value(False), bool)
assert_type(bool_views_window_manager.refresh_from_data(), bool)
assert_type(bool_views_window_manager.dispose(), None)

bool_checkbox = BoolCheckBox(
    bool_view_model,
    "Visibility",
)
assert_type(bool_checkbox, BoolCheckBox)
assert_type(bool_checkbox.view_model, BoolViewModel)
assert_type(bool_checkbox.setValueRequestHandler(lambda value: True), None)

bool_combo_box = BoolComboBox(
    bool_view_model,
    false_text="Off",
    true_text="On",
)
assert_type(bool_combo_box, BoolComboBox)
assert_type(bool_combo_box.view_model, BoolViewModel)

bool_push_button = BoolPushButton(
    bool_view_model,
    false_text="Off",
    true_text="On",
)
assert_type(bool_push_button, BoolPushButton)
assert_type(bool_push_button.view_model, BoolViewModel)

bool_radio_button_group = BoolRadioButtonGroup(
    bool_view_model,
    false_text="Off",
    true_text="On",
)
assert_type(bool_radio_button_group, BoolRadioButtonGroup)
assert_type(bool_radio_button_group.view_model, BoolViewModel)
assert_type(bool_radio_button_group.false_button, QtWidgets.QRadioButton)
assert_type(bool_radio_button_group.true_button, QtWidgets.QRadioButton)

bool_status_label = BoolStatusLabel(
    bool_view_model,
    false_text="Status: Off",
    true_text="Status: On",
)
assert_type(bool_status_label, BoolStatusLabel)
assert_type(bool_status_label.view_model, BoolViewModel)

transform = Nodes().existing.transform("sampleTransform")
resolved_bool_plug = resolve_bool_plug("sampleTransform", "visibility")
assert_type(resolved_bool_plug, BoolPlugOperator)
maya_bool_binding = MayaBoolBinding.from_attribute(
    sample_bool_data,
    "visible",
    maya_plug=transform.visibility,
    parent=callback_owner,
)
assert_type(
    maya_bool_binding,
    MayaBoolBinding[PythonBoolAttributeStore[SampleBoolData]],
)
assert_type(maya_bool_binding.store.instance, SampleBoolData)
assert_type(maya_bool_binding.view_model, BoolViewModel)
assert_type(maya_bool_binding.maya_view, MayaBoolPlugView | None)
assert_type(maya_bool_binding.value, bool)
assert_type(maya_bool_binding.refresh(), bool)
assert_type(maya_bool_binding.set_value(False), bool)
assert_type(maya_bool_binding.dispose(), None)
maya_store_view_model = BoolViewModel()
maya_bool_store = MayaBoolPlugStore(
    maya_store_view_model,
    transform.visibility,
    SampleWindow(),
)
assert_type(maya_store_view_model.attach_store(maya_bool_store), None)
assert_type(maya_bool_store, MayaBoolPlugStore)
assert_type(maya_bool_store.view_model, BoolViewModel)
assert_type(maya_bool_store.is_available, bool)
assert_type(maya_bool_store.is_writable, bool)
assert_type(maya_bool_store.is_disposed, bool)
assert_type(maya_bool_store.read(), bool)
assert_type(maya_bool_store.write(False), bool)
assert_type(maya_bool_store.refresh(), bool)
assert_type(maya_bool_store.dispose(), None)

maya_bool_view = MayaBoolPlugView(
    bool_view_model,
    transform.visibility,
    SampleWindow(),
)
assert_type(maya_bool_view, MayaBoolPlugView)
assert_type(maya_bool_view.view_model, BoolViewModel)
assert_type(maya_bool_view.is_available, bool)
assert_type(maya_bool_view.is_writable, bool)
assert_type(maya_bool_view.is_synchronized, bool)
assert_type(maya_bool_view.last_sync_error, Exception | None)
assert_type(maya_bool_view.is_disposed, bool)
assert_type(maya_bool_view.sync_from_view_model(), bool)
assert_type(maya_bool_view.dispose(), None)
