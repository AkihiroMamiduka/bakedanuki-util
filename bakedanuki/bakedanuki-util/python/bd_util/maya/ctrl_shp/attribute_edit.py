# coding: utf-8
"""本体、フォーカス、親 joint を分けて解決し、各属性の変更を検証する。"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from math import isfinite
from struct import pack, unpack
from typing import Literal, NamedTuple, TypeAlias, cast

from maya.api import OpenMaya as om

from ...py.arithmetic import calculate_arithmetic
from ..attr.query import get_attribute_type_name_from_attr
from ..node.nodes import Nodes
from ._edit_plug import queue_value, read_value
from .attributes import (
    AttributeDefinition,
    AttributeValue,
    attribute_groups,
    joint_attribute_group,
    static_definitions,
)
from .definition import FOCUS_DEFINITION
from .inspection import (
    ControllerInput,
    ShapeSummary,
    controller_shapes,
    unique_controller_paths,
)
from .operation import EDITABLE_MAINS, ShapeRole
from .settings import in_range, validate_setting_value

__all__ = [
    "AttributeRole",
    "AttributeTarget",
    "AttributeEditResult",
    "FocusFrameState",
    "attribute_editability",
    "focus_frame_states",
    "can_negate_values",
    "get_controller_values",
]

AttributeRole: TypeAlias = Literal[ShapeRole, "joint"]
_TARGET_LABELS = {"main": "本体", "focus": "フォーカス", "joint": "ジョイント"}
EditOperation: TypeAlias = Literal[
    "set", "add", "multiply", "divide", "negate", "reset"
]

# 事前確認後に別の型へ差し替わった本体を変更しないよう、親ごとに型名も渡す
Edits: TypeAlias = dict[
    str, tuple[str, dict[str, tuple[AttributeValue, AttributeValue]]]
]


@dataclass(frozen=True, slots=True)
class AttributeTarget:
    """親と末端属性の組、および編集できない場合の理由。

    Attributes:
        controller_name: ネームスペース付きの親の短名。
        controller_path: 確認時の親の DAG フルパス。
        name: 末端属性のロングネーム。
        reason: 編集できない理由。編集可能な場合は `None`。
        applies: 対象外の親や、対象に指定の末端属性や列挙項目がなければ `False`。
    """

    controller_name: str
    controller_path: str
    name: str
    reason: str | None
    applies: bool = True

    @property
    def editable(self) -> bool:
        """シェイプと属性の両方が編集条件を満たすかを返す。"""
        return self.reason is None


class FocusFrameState(NamedTuple):
    """調整枠の表示と、同じ `showShape` プラグの編集可否。

    Attributes:
        show_shape: 編集できない枠も含めた現在の表示設定。
        target: 対象の親と属性、編集できない場合の理由。
    """

    show_shape: bool
    target: AttributeTarget


@dataclass(frozen=True, slots=True)
class AttributeEditResult:
    """指定順を保って一括編集の結果を分類する。

    Attributes:
        changed: 変更した項目。
        unchanged: 編集可能だが指定値と同じだった項目。
        skipped: 編集できなかった項目。各 `reason` で理由を確認できる。
    """

    changed: tuple[AttributeTarget, ...]
    unchanged: tuple[AttributeTarget, ...]
    skipped: tuple[AttributeTarget, ...]


def unique_names(items: Iterable[str]) -> tuple[str, ...]:
    """単独の文字列を一項目として扱い、重複を最初の指定順にまとめる。"""
    if isinstance(items, str):
        return (items,)
    return tuple(dict.fromkeys(items))


def _edit_definitions(key: str) -> Mapping[str, AttributeDefinition]:
    """親の属性はシェイプの保存や置換に含めず、属性編集でだけ解決する。"""
    if key == "joint":
        return {a.name: a for a in joint_attribute_group().attributes}
    return static_definitions(key)


def _selections(
    names: tuple[str, ...],
    role: AttributeRole,
    *,
    groups: tuple[str, ...] = (),
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> dict[str, dict[str, AttributeDefinition | None]]:
    """指定を検証し、区画を指定した場合だけ先に全形状の属性を展開する。"""
    types: tuple[str, ...]
    if role == "main":
        types = EDITABLE_MAINS
    elif role == "focus":
        types = (FOCUS_DEFINITION.name,)
    elif role == "joint":
        types = ("joint",)
    else:
        raise ValueError(f"未定義の役割です: {role!r}")

    # 全形状で未知の指定だけを入力ミスとし、固有属性は非該当の親にも結果を返す
    for name in (*names, *(linked_values or ())):
        if not any(name in _edit_definitions(key) for key in types):
            if name == "deformType" and role != "joint":
                raise ValueError(
                    "deformType は capture_settings() で取得してください"
                )
            raise ValueError(f"{role} 設定の対象外の属性です: {name}")
    if linked_values:
        for name, value in linked_values.items():
            if name in names:
                raise ValueError(f"編集対象と連動属性が重複しています: {name}")
            for key in types:
                attrs = _edit_definitions(key)
                if name in attrs:
                    validate_setting_value(attrs[name], value)

    # グループ指定は形状ごとの属性順で展開し、重複は最初の位置に残す
    selected: dict[str, dict[str, AttributeDefinition | None]] = {}
    if not groups:
        return selected
    missing = set(groups)
    for key in types:
        attrs = _edit_definitions(key)
        selected[key] = {name: attrs.get(name) for name in names}
        layout = (
            (joint_attribute_group(),)
            if key == "joint"
            else attribute_groups(key)
        )
        by_name = {g.name: g for g in layout}
        for name in groups:
            group = by_name.get(name)
            if group is not None:
                missing.discard(name)
                for attr in group.attributes:
                    selected[key][attr.name] = attrs[attr.name]
    if missing:
        invalid = next(name for name in groups if name in missing)
        raise ValueError(f"{role} に未定義の属性グループです: {invalid}")
    return selected


def _fields(
    selected: dict[str, dict[str, AttributeDefinition | None]],
    key: str,
    names: tuple[str, ...],
) -> dict[str, AttributeDefinition | None]:
    """同じ照会の中で実際に現れた形状の分だけ、定義順または指定順に展開する。"""
    if key not in selected:
        attrs = _edit_definitions(key)
        selected[key] = {name: attrs.get(name) for name in names or attrs}
    return selected[key]


def _resolve_target(
    parent: om.MFnDagNode, role: AttributeRole
) -> tuple[om.MFnDagNode | None, str, str | None]:
    """役割に対応するノード、属性定義のキーと未対応の理由を返す。"""
    if role == "joint":
        if parent.typeName != "joint":
            return None, "", "親が joint ではありません。"
        return parent, "joint", None

    focus = role == "focus"
    label = "フォーカス" if focus else "本体"
    found = None
    for child in controller_shapes(parent, include_focus=focus):
        if child[2].role != role:
            continue
        if found is not None:
            return None, "", f"{label}が複数あります。"
        found = child
    if found is None:
        return None, "", f"{label}がありません。"
    node, node_type, definition = found
    if not focus and definition.name not in EDITABLE_MAINS:
        return None, "", f"{node_type} の属性編集は未対応です。"
    return om.MFnDagNode(node), definition.name, None


def _target_error(
    parent: om.MFnDagNode, node: om.MFnDagNode, role: AttributeRole
) -> str | None:
    """読み取り可能なノードについて書き込みの制限だけを調べる。"""
    label = _TARGET_LABELS[role]
    if parent.isFromReferencedFile or (
        node is not parent and node.isFromReferencedFile
    ):
        if role == "joint":
            return "リファレンスされたジョイントです。"
        return f"リファレンスされた親または{label}です。"
    if node.isLocked:
        return f"{label}がロックされています。"
    if node.isInstanced(True):
        return f"複数の DAG パスを持つ{label}です。"
    return None


def get_controller_values(
    *controllers: ControllerInput,
    names: Iterable[str] = (),
    role: AttributeRole = "main",
) -> dict[str, dict[str, AttributeValue]]:
    """親ごとに、一括編集に対応する静的な属性の値を取得する。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は最初の指定にまとめる。
        names: 末端名またはその列。省略時は各形状の全静的属性を取得する。
        role: `"main"` は本体、`"focus"` はフォーカス、
            `"joint"` は親 joint の `drawStyle` のみ。

    Returns:
        親のフルパスごとの値。対象の形状にない属性を省き、対象なし・複数・
        未対応の親は空の辞書を返す。ロックや入力接続のある値も取得する。

    Raises:
        ValueError: 親が不明、役割が不正、または指定した役割に未定義の属性の場合。
        TypeError: 親が transform 系以外の場合。
    """
    keys = unique_names(names)
    selected = _selections(keys, role)
    result: dict[str, dict[str, AttributeValue]] = {}
    for path, _ in unique_controller_paths(controllers):
        shape, key, _ = _resolve_target(om.MFnDagNode(path), role)
        values: dict[str, AttributeValue] = {}
        if shape is not None:
            for name, attr in _fields(selected, key, keys).items():
                if attr is not None:
                    values[name] = read_value(
                        shape.findPlug(name, False), attr.attr_type
                    )
        result[path.fullPathName()] = values
    return result


def _definition_error(
    obj: om.MObject, attr: AttributeDefinition
) -> str | None:
    """配布プラグインの実際の型、単位、列挙番号と項目名を照合する。"""
    if obj.isNull() or om.MFnAttribute(obj).name != attr.name:
        return "属性がありません。"
    if (
        get_attribute_type_name_from_attr(obj) != attr.attr_type
        or (
            attr.unit == "deg"
            and obj.apiType() != om.MFn.kDoubleAngleAttribute
        )
        or (
            attr.unit == "cm"
            and obj.apiType() != om.MFn.kDoubleLinearAttribute
        )
    ):
        return "属性の型または単位が一致しません。"
    if attr.enum_items:
        field = om.MFnEnumAttribute(obj)
        try:
            matches = (
                field.getMin() == attr.enum_items[0][0]
                and field.getMax() == attr.enum_items[-1][0]
                and all(field.fieldName(i) == s for i, s in attr.enum_items)
            )
        except RuntimeError:
            # 最小・最大番号が同じでも、その間の項目が欠けた版は互換性がない
            matches = False
        if not matches:
            return "enum の定義が一致しません。"
    return None


def plug_error(plug: om.MPlug) -> str | None:
    """子の入力だけでなく、複合親全体に対する入力やロックも確認する。"""
    while True:
        if plug.isLocked:
            return "属性がロックされています。"
        if plug.isDestination:
            return "入力接続があります。"
        if not plug.isChild:
            return None
        plug = plug.parent()


def _linked_plugs(
    shape: om.MFnDagNode,
    shape_type: str,
    errors: Mapping[str, str | None],
    values: Mapping[str, AttributeValue],
) -> tuple[dict[str, om.MPlug], str | None]:
    """指定値に揃えられない連動属性があれば、このシェイプの編集を見送る。"""
    plugs: dict[str, om.MPlug] = {}
    for name, value in values.items():
        reason = errors[name]
        if reason is None:
            plug = shape.findPlug(name, False)
            reason = plug_error(plug)
            if reason is None:
                plugs[name] = plug
                continue
            # ロックや入力接続があっても、既に指定値なら書き込む必要がない
            attr = _edit_definitions(shape_type)[name]
            current = read_value(plug, attr.attr_type)
            if current == stored_value(attr, current, value):
                continue
        return {}, f"連動属性 {name} を設定できません。{reason}"
    return plugs, None


@dataclass(frozen=True, slots=True)
class _EditablePlug:
    """形状ごとの末端定義と、確認済みの実際のプラグを組にする。"""

    attr: AttributeDefinition
    plug: om.MPlug
    node_type: str


def iter_targets(
    controllers: tuple[ControllerInput, ...],
    names: tuple[str, ...],
    role: AttributeRole,
    linked_values: Mapping[str, AttributeValue] | None = None,
    *,
    groups: tuple[str, ...] = (),
    set_values: Mapping[str, AttributeValue] | None = None,
) -> Iterator[tuple[AttributeTarget, _EditablePlug | None]]:
    """親ごとに指定した役割を調べ、編集できる属性の検証済みプラグを返す。"""
    selected = _selections(
        names, role, groups=groups, linked_values=linked_values
    )
    if not names and not groups:
        return
    # 形状自体がない場合にだけ、選んだグループ全体の末端名で理由を示す
    requested = (
        tuple(dict.fromkeys(n for fields in selected.values() for n in fields))
        if groups
        else names
    )
    errors_by_type: dict[str, dict[str, str | None]] = {}
    missing_items: dict[str, str] = {}
    supported_items: set[str] = set()
    for path, _ in unique_controller_paths(controllers):
        parent = om.MFnDagNode(path)
        controller_name = parent.absoluteName().removeprefix(":")
        controller_path = path.fullPathName()
        shape, key, error = _resolve_target(parent, role)
        if shape is None:
            for name in requested:
                yield AttributeTarget(
                    controller_name,
                    controller_path,
                    name,
                    error,
                    applies=role != "joint",
                ), None
            continue

        # ノードの型ごとに宣言された属性だけを実際の定義と一度照合する
        fields = _fields(selected, key, names)
        node_type = shape.typeName
        if node_type not in errors_by_type:
            node_class = om.MNodeClass(node_type)
            attrs = _edit_definitions(key)
            errors_by_type[node_type] = {
                name: (
                    _definition_error(node_class.attribute(name), attrs[name])
                    if name in attrs
                    else f"{key} にこの属性はありません。"
                )
                for name in (*fields, *(linked_values or ()))
            }
        errors = errors_by_type[node_type]

        # 主属性と連動属性で同じシェイプの照会結果を使う
        linked = None
        error = _target_error(parent, shape, role)
        if error is None and linked_values:
            linked, error = _linked_plugs(shape, key, errors, linked_values)
        editable = False
        for name, attr in fields.items():
            resolved = None
            reason = errors[name] or error
            # 代表の項目が一部の形状にしかない場合は、ロックの有無と分けて扱う
            if attr and attr.enum_items and set_values is not None:
                value = set_values[name]
                if type(value) is int and all(
                    value != i for i, _ in attr.enum_items
                ):
                    missing_items.setdefault(name, controller_path)
                    yield AttributeTarget(
                        controller_name,
                        controller_path,
                        name,
                        f"{key} の {name} に項目 {value} はありません。",
                        applies=False,
                    ), None
                    continue
                supported_items.add(name)
            if reason is None and attr is not None:
                plug = shape.findPlug(name, False)
                reason = plug_error(plug)
                if reason is None:
                    editable = True
                    resolved = _EditablePlug(attr, plug, node_type)
            yield AttributeTarget(
                controller_name,
                controller_path,
                name,
                reason,
                applies=attr is not None,
            ), resolved

        # 主属性が全て編集不可なら、連動属性だけを変更しない
        if editable and linked:
            for name, plug in linked.items():
                yield AttributeTarget(
                    controller_name, controller_path, name, None
                ), _EditablePlug(_edit_definitions(key)[name], plug, node_type)

    # 該当する形状が一つもない指定は、書き込みを始める前に拒否する
    if set_values is not None:
        for name, path in missing_items.items():
            if name not in supported_items:
                raise ValueError(
                    f"{path} の {name} を変更できません。"
                    f"属性の値が範囲外です: {name} = {set_values[name]}"
                )


def attribute_editability(
    *controllers: ControllerInput,
    names: Iterable[str],
    role: AttributeRole = "main",
) -> tuple[AttributeTarget, ...]:
    """親と属性の指定順で編集可否を調べる。選択や変更履歴は変更しない。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        names: 末端属性のロングネーム、またはその列。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス、
            `"joint"` は親 joint の `drawStyle` のみ。

    Returns:
        親の実体と属性名の重複を除いた結果。該当するシェイプがなくても除外理由を返す。

    Raises:
        ValueError: 親を一意に解決できない、または属性が定義外の場合。
        TypeError: 親が transform 系以外の場合。
    """
    return tuple(
        t for t, _ in iter_targets(controllers, unique_names(names), role)
    )


def focus_frame_states(
    *summaries: ShapeSummary,
) -> tuple[FocusFrameState, ...]:
    """照会済みの親と枠を使い、調整枠の表示設定と編集可否を一緒に調べる。

    同じ表示更新内でのみ使用する。親の再解決と子の走査を省き、参照状態、
    ロック、入力接続と値は呼び出すたびに実体から取得する。

    Args:
        *summaries: 各親にフォーカスが1つある `ShapeQuery.summaries` の要素。

    Returns:
        指定順の結果。重複もそのまま残し、指定がなければ空のタプルを返す。

    Raises:
        ValueError: フォーカスが一意でない、または表示属性の定義が異なる場合。
    """
    attr = static_definitions(FOCUS_DEFINITION.name)["showShape"]
    attributes: dict[str, om.MObject] = {}
    frames: list[FocusFrameState] = []
    for state in summaries:
        boxes = state.focus_bounding_boxes
        if len(boxes) != 1:
            raise ValueError(
                f"{state.controller_path} のフォーカスを1つに特定できません。"
            )
        shape = om.MFnDagNode(boxes[0])
        node_type = shape.typeName

        # 通常版と変形版で異なる実属性を、それぞれ一度だけ定義と照合する
        if node_type not in attributes:
            obj = om.MNodeClass(node_type).attribute(attr.name)
            if error := _definition_error(obj, attr):
                raise ValueError(f"{node_type}.{attr.name}  {error}")
            attributes[node_type] = obj

        # ロック中も混在表示には実際の値を含める
        plug = shape.findPlug(attributes[node_type], False)
        reason = _target_error(om.MFnDagNode(state.controller), shape, "focus")
        target = AttributeTarget(
            state.controller_name,
            state.controller_path,
            attr.name,
            reason or plug_error(plug),
        )
        frames.append(FocusFrameState(plug.asBool(), target))
    return tuple(frames)


def can_negate_values(
    *controllers: ControllerInput,
    names: Iterable[str],
    role: ShapeRole = "main",
) -> bool:
    """正負の反転で値を変更できる項目が1つでもあるかを返す。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        names: 末端属性のロングネーム、またはその列。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス。

    Returns:
        編集可能で、反転結果が範囲内に収まる 0 以外の数値があれば `True`。
        bool と enum は数値として扱わない。選択や変更履歴は変更しない。

    Raises:
        ValueError: 親を一意に解決できない、または属性が定義外の場合。
        TypeError: 親が transform 系以外の場合。
    """
    # メニューの表示時は、最初に変更可能な値が見つかった時点で照会を終える
    for _, resolved in iter_targets(controllers, unique_names(names), role):
        if resolved is None:
            continue
        attr, plug = resolved.attr, resolved.plug
        if attr.enum_items or attr.attr_type == "bool":
            continue
        value = read_value(plug, attr.attr_type)
        if value != 0 and isfinite(value) and in_range(attr, -value):
            return True
    return False


def _relative_value(
    attr: AttributeDefinition, current: AttributeValue, delta: AttributeValue
) -> AttributeValue:
    """端点へ向かう加減算で蓄積した格納誤差を浮動小数の精度内で補正する。"""
    result = current + delta
    limit = attr.min_value if delta < 0 else attr.max_value
    if limit is None or not isinstance(result, float):
        return result

    # 範囲内の値と、端点からさらに外へ進む入力は補正しない
    epsilon = 2.0**-23 if attr.attr_type == "float" else 2.0**-52
    excess = limit - result if delta < 0 else result - limit
    if abs(current - limit) > epsilon and 0 < excess <= epsilon:
        return float(limit)
    return result


def _calculate_value(
    attr: AttributeDefinition,
    current: AttributeValue,
    value: AttributeValue,
    operation: EditOperation,
) -> AttributeValue:
    """各シェイプの実値から編集後の値を求め、整数属性の積と商を四捨五入する。"""
    if operation != "set" and (attr.enum_items or attr.attr_type == "bool"):
        raise TypeError(f"演算できない属性です: {attr.name}")
    if operation in ("multiply", "divide", "negate"):
        if type(value) not in (int, float):
            raise TypeError(f"倍率と除数は数値で指定してください: {attr.name}")
        # 逆数の丸めで 3 ÷ 6 などの中間値がずれないよう、除数をそのまま渡す
        return calculate_arithmetic(
            current, "/=" if operation == "divide" else "*=", value
        )

    # 絶対値と加算量は属性と同じ型で受け取る
    if type(value) is int and isinstance(attr.default_value, float):
        value = float(value)
    if type(value) is not type(attr.default_value):
        raise TypeError(f"属性の値の型が一致しません: {attr.name}")
    if operation == "add":
        return _relative_value(attr, current, value)
    return value


def stored_value(
    attr: AttributeDefinition, current: AttributeValue, value: AttributeValue
) -> AttributeValue:
    """変更後の値を検証し、Maya の格納精度で同じなら元の値を返す。"""
    validate_setting_value(attr, value)

    # 同じ値を再指定したときは、単精度やラジアンへの変換差を変更と数えない
    if attr.attr_type == "float":
        value = cast(float, unpack("f", pack("f", value))[0])
        if not isfinite(value):
            raise ValueError(f"float の範囲外です: {attr.name}")
    elif attr.unit == "deg":
        radians = om.MAngle(value, om.MAngle.kDegrees).asRadians()
        if om.MAngle(radians, om.MAngle.kRadians).asDegrees() == current:
            return current
    return value


def prepare_edits(
    controllers: tuple[ControllerInput, ...],
    values: Mapping[str, AttributeValue],
    operation: EditOperation,
    role: AttributeRole,
    linked_values: Mapping[str, AttributeValue] | None = None,
    *,
    reset_names: tuple[str, ...] = (),
    groups: tuple[str, ...] = (),
) -> tuple[AttributeEditResult, Edits]:
    """全対象を検証し、シーンを変更せずに実際に異なる値だけをまとめる。"""
    changed: list[AttributeTarget] = []
    unchanged: list[AttributeTarget] = []
    skipped: list[AttributeTarget] = []
    edits: Edits = {}
    names = reset_names if operation == "reset" else tuple(values)
    for target, resolved in iter_targets(
        controllers,
        names,
        role,
        linked_values,
        groups=groups,
        set_values=values if operation == "set" else None,
    ):
        if resolved is None:
            skipped.append(target)
            continue
        name = target.name
        attr, plug = resolved.attr, resolved.plug
        current = read_value(plug, attr.attr_type)
        try:
            if operation == "reset":
                value = attr.default_value
            elif linked_values and name in linked_values:
                value = linked_values[name]
            else:
                value = _calculate_value(
                    attr, current, values[name], operation
                )
            # 通常の乗算と違い、正負反転は反転できる属性だけに適用する
            if operation == "negate" and not in_range(attr, value):
                skipped.append(
                    replace(target, reason="正負反転後の値が範囲外です。")
                )
                continue
            value = stored_value(attr, current, value)
        except (ValueError, OverflowError) as error:
            raise ValueError(
                f"{target.controller_path} の {name} を変更できません。{error}"
            ) from error
        if value == current:
            unchanged.append(target)
        else:
            changed.append(target)
            _, changes = edits.setdefault(
                target.controller_path, (resolved.node_type, {})
            )
            changes[name] = current, value
    result = AttributeEditResult(
        tuple(changed), tuple(unchanged), tuple(skipped)
    )
    return result, edits


def apply_edits(
    bd_nodes: Nodes, edits: Edits, *, role: AttributeRole = "main"
) -> None:
    """コマンド実行時も対象と変更前の値を再確認し、一括で変更を確定する。"""
    queued = False
    modifier = bd_nodes.modifier_manager.dg_mod
    for path, _ in unique_controller_paths(tuple(edits)):
        controller_path = path.fullPathName()
        parent = om.MFnDagNode(path)
        shape, shape_type, error = _resolve_target(parent, role)
        if shape is None:
            raise ValueError(f"{controller_path}  {error}")
        expected_type, changes = edits[controller_path]
        if shape.typeName != expected_type or _target_error(
            parent, shape, role
        ):
            raise ValueError(
                f"{controller_path} の編集対象の状態が変わりました。"
            )
        attrs = _edit_definitions(shape_type)
        for name, (before, after) in changes.items():
            attr = attrs.get(name)
            if attr is None:
                raise ValueError(
                    f"{shape_type} 設定の対象外の属性です: {name}"
                )
            plug = shape.findPlug(name, False)
            if plug_error(plug) or before != read_value(plug, attr.attr_type):
                raise ValueError(
                    f"{controller_path} の {name} の状態が変わりました。"
                )
            value = stored_value(attr, before, after)
            if value != before:
                queue_value(modifier, plug, attr.attr_type, value)
                queued = True

    # 予約を終えてから一度だけ実行し、空の履歴を作らない
    if queued:
        bd_nodes.modifier_manager.do_it_dg()
