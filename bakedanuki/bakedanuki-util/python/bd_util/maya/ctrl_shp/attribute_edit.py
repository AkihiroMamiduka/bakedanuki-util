# coding: utf-8
"""本体とフォーカスを分けて解決し、通常版・変形版の共通属性の変更を検証する。"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from math import isfinite
from struct import pack, unpack
from typing import Literal, TypeAlias, cast

from maya.api import OpenMaya as om

from ...py.arithmetic import calculate_arithmetic
from ..attr.query import get_attribute_type_name_from_attr
from ..node.nodes import Nodes
from ._edit_plug import queue_value, read_value
from .attributes import (
    AttributeDefinition,
    AttributeValue,
    attribute_definition,
    attribute_groups,
)
from .definition import FOCUS_DEFINITION
from .inspection import (
    ControllerInput,
    controller_shapes,
    unique_controller_paths,
)
from .operation import ShapeRole
from .settings import in_range, validate_setting_value

__all__ = [
    "AttributeTarget",
    "AttributeEditResult",
    "attribute_editability",
    "can_negate_values",
]

EditOperation: TypeAlias = Literal[
    "set", "add", "multiply", "divide", "negate"
]

# Maya コマンドには変更が必要な親と属性だけを、変更前後の値とともに渡す
Edits: TypeAlias = dict[str, dict[str, tuple[AttributeValue, AttributeValue]]]


@dataclass(frozen=True, slots=True)
class AttributeTarget:
    """親と末端属性の組、および編集できない場合の理由。

    Attributes:
        controller_name: ネームスペース付きの親の短名。
        controller_path: 確認時の親の DAG フルパス。
        name: 末端属性のロングネーム。
        reason: 編集できない理由。編集可能な場合は `None`。
    """

    controller_name: str
    controller_path: str
    name: str
    reason: str | None

    @property
    def editable(self) -> bool:
        """シェイプと属性の両方が編集条件を満たすかを返す。"""
        return self.reason is None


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


def edit_shape_type(role: ShapeRole) -> str:
    """同名の属性でも指定した役割の定義だけを使い、未知の役割を拒否する。"""
    if role == "main":
        return "Cube"
    if role == "focus":
        return FOCUS_DEFINITION.name
    raise ValueError(f"未定義の役割です: {role!r}")


def default_values(
    names: Iterable[str], groups: Iterable[str], role: ShapeRole
) -> dict[str, AttributeValue]:
    """個別の指定に、各グループの属性を表示順に追加して初期値を返す。"""
    shape_type = edit_shape_type(role)
    values = {
        name: attribute_definition(shape_type, name).default_value
        for name in unique_names(names)
    }
    by_name = {g.name: g for g in attribute_groups(shape_type)}
    for name in unique_names(groups):
        if name not in by_name:
            raise ValueError(
                f"{shape_type} に未定義の属性グループです: {name}"
            )
        for attr in by_name[name].attributes:
            values[attr.name] = attr.default_value
    return values


def _resolve_cube(
    parent: om.MFnDagNode,
) -> tuple[om.MFnDagNode | None, str | None]:
    """編集に必要な本体だけを解決し、プラグ取得にも同じ関数セットを使う。"""
    shapes = controller_shapes(parent, include_focus=False)
    main = next(shapes, None)
    if main is None:
        return None, "本体がありません。"
    if next(shapes, None) is not None:
        return None, "本体が複数あります。"
    node, node_type, definition = main
    if definition.name != "Cube":
        return None, f"{node_type} の属性編集は未対応です。"
    return _editable_shape(parent, node, "本体")


def _resolve_focus(
    parent: om.MFnDagNode,
) -> tuple[om.MFnDagNode | None, str | None]:
    """子の順序に依存せず、フォーカスだけを一意に解決する。"""
    focus = None
    for node, _, definition in controller_shapes(parent, include_focus=True):
        if definition.role != "focus":
            continue
        if focus is not None:
            return None, "フォーカスが複数あります。"
        focus = node
    if focus is None:
        return None, "フォーカスがありません。"
    return _editable_shape(parent, focus, "フォーカス")


def _editable_shape(
    parent: om.MFnDagNode, node: om.MObject, label: str
) -> tuple[om.MFnDagNode | None, str | None]:
    """照会と実行で同じ編集制限を適用する。"""
    shape = om.MFnDagNode(node)
    if parent.isFromReferencedFile or shape.isFromReferencedFile:
        return None, f"リファレンスされた親または{label}です。"
    if shape.isLocked:
        return None, f"{label}がロックされています。"
    if shape.isInstanced(True):
        return None, f"複数の DAG パスを持つ{label}です。"
    return shape, None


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
            attr = attribute_definition(shape_type, name)
            current = read_value(plug, attr.attr_type)
            if current == stored_value(attr, current, value):
                continue
        return {}, f"連動属性 {name} を設定できません。{reason}"
    return plugs, None


def iter_targets(
    controllers: tuple[ControllerInput, ...],
    names: tuple[str, ...],
    role: ShapeRole,
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> Iterator[tuple[AttributeTarget, om.MPlug | None]]:
    """親ごとに指定した役割を調べ、編集できる属性の検証済みプラグを返す。"""
    shape_type = edit_shape_type(role)
    resolve = _resolve_cube if role == "main" else _resolve_focus
    if not names:
        return
    keys = names
    if linked_values:
        for name, value in linked_values.items():
            if name in names:
                raise ValueError(f"編集対象と連動属性が重複しています: {name}")
            validate_setting_value(
                attribute_definition(shape_type, name), value
            )
        keys = (*names, *linked_values)
    attrs = tuple(attribute_definition(shape_type, n) for n in keys)
    errors_by_type: dict[str, dict[str, str | None]] = {}
    for path, _ in unique_controller_paths(controllers):
        parent = om.MFnDagNode(path)
        controller_name = parent.absoluteName().removeprefix(":")
        controller_path = path.fullPathName()
        shape, error = resolve(parent)
        if shape is None:
            for name in names:
                yield AttributeTarget(
                    controller_name, controller_path, name, error
                ), None
            continue

        # 同名の共通属性でも、実際の定義との照合は版ごとに一度行う
        node_type = shape.typeName
        if node_type not in errors_by_type:
            node_class = om.MNodeClass(node_type)
            errors_by_type[node_type] = {
                a.name: _definition_error(node_class.attribute(a.name), a)
                for a in attrs
            }
        errors = errors_by_type[node_type]

        # 主属性と連動属性で同じシェイプの照会結果を使う
        linked = None
        if linked_values:
            linked, error = _linked_plugs(
                shape, shape_type, errors, linked_values
            )
        editable = False
        for name in names:
            plug = None
            reason = error or errors[name]
            if reason is None:
                plug = shape.findPlug(name, False)
                reason = plug_error(plug)
                if reason is None:
                    editable = True
            target = AttributeTarget(
                controller_name, controller_path, name, reason
            )
            yield target, plug if reason is None else None

        # 主属性が全て編集不可なら、連動属性だけを変更しない
        if editable and linked:
            for name, plug in linked.items():
                yield AttributeTarget(
                    controller_name, controller_path, name, None
                ), plug


def attribute_editability(
    *controllers: ControllerInput,
    names: Iterable[str],
    role: ShapeRole = "main",
) -> tuple[AttributeTarget, ...]:
    """親と属性の指定順で編集可否を調べる。選択や変更履歴は変更しない。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        names: 末端属性のロングネーム、またはその列。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス。

    Returns:
        親の実体と属性名の重複を除いた結果。該当するシェイプがなくても除外理由を返す。

    Raises:
        ValueError: 親を一意に解決できない、または属性が定義外の場合。
        TypeError: 親が transform 系以外の場合。
    """
    return tuple(
        t for t, _ in iter_targets(controllers, unique_names(names), role)
    )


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
    shape_type = edit_shape_type(role)
    for target, plug in iter_targets(controllers, unique_names(names), role):
        if plug is None:
            continue
        attr = attribute_definition(shape_type, target.name)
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
    role: ShapeRole,
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> tuple[AttributeEditResult, Edits]:
    """全対象を検証し、シーンを変更せずに実際に異なる値だけをまとめる。"""
    changed: list[AttributeTarget] = []
    unchanged: list[AttributeTarget] = []
    skipped: list[AttributeTarget] = []
    edits: Edits = {}
    shape_type = edit_shape_type(role)
    for target, plug in iter_targets(
        controllers, tuple(values), role, linked_values
    ):
        if plug is None:
            skipped.append(target)
            continue
        name = target.name
        attr = attribute_definition(shape_type, name)
        current = read_value(plug, attr.attr_type)
        try:
            if linked_values and name in linked_values:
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
            edits.setdefault(target.controller_path, {})[name] = current, value
    result = AttributeEditResult(
        tuple(changed), tuple(unchanged), tuple(skipped)
    )
    return result, edits


def apply_edits(
    bd_nodes: Nodes, edits: Edits, *, role: ShapeRole = "main"
) -> None:
    """コマンド実行時も対象と変更前の値を再確認し、一括で変更を確定する。"""
    queued = False
    shape_type = edit_shape_type(role)
    resolve = _resolve_cube if role == "main" else _resolve_focus
    modifier = bd_nodes.modifier_manager.dg_mod
    for path, _ in unique_controller_paths(tuple(edits)):
        controller_path = path.fullPathName()
        shape, error = resolve(om.MFnDagNode(path))
        if shape is None:
            raise ValueError(f"{controller_path}  {error}")
        for name, (before, after) in edits[controller_path].items():
            attr = attribute_definition(shape_type, name)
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
