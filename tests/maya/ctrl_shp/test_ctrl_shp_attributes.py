# coding: utf-8
"""本体とフォーカス範囲の属性グループ・設定項目を配布ノードと照合する。"""

from collections import defaultdict
from dataclasses import FrozenInstanceError, replace

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp.attributes import _attribute
from bd_util.maya.ctrl_shp.deformation import COMPONENTS, INPUTS

pytestmark = pytest.mark.maya


def test_definitions_are_shared_without_loading_plugins(monkeypatch):
    """定義はプラグインを要求せず、呼び出し側から変更できない。"""

    def reject_load(*args, **kwargs):
        """定義の取得に伴うプラグインのロードを検出する。"""
        pytest.fail("属性定義の照会で loadPlugin が呼び出されました")

    monkeypatch.setattr(cmds, "loadPlugin", reject_load)
    groups = ctrl_shp.attribute_groups("Cube")
    assert groups is ctrl_shp.attribute_groups("Cube")
    assert isinstance(groups, tuple)
    style = ctrl_shp.attribute_definition("Cube", "drawStyle")
    assert style.enum_items == ((0, "Line"), (1, "Fill"))
    with pytest.raises(FrozenInstanceError):
        setattr(style, "default_value", 1)
    with pytest.raises(FrozenInstanceError):
        setattr(groups[0], "name", "Other")

    # 変形入力は接続として扱い、設定値の定義にはタイプだけを加える
    for shape_type in (*ctrl_shp.shape_names(), "FocusBoundingBox"):
        ordinary = ctrl_shp.attribute_groups(shape_type)
        deformed = ctrl_shp.attribute_groups(shape_type, deformable=True)
        shared = (g for g in deformed if g.category != "deform")
        assert all(a is b for a, b in zip(shared, ordinary, strict=True))
        if shape_type.startswith("Color"):
            assert deformed is ordinary
            with pytest.raises(ValueError):
                ctrl_shp.attribute_definition(
                    shape_type, "deformType", deformable=True
                )
        else:
            assert ctrl_shp.attribute_definition(
                shape_type, "deformType", deformable=True
            ).enum_items == (
                (0, "Matrix"),
                (1, "Scale"),
                (2, "Quat"),
                (3, "Rotate"),
            )
        with pytest.raises(ValueError):
            ctrl_shp.attribute_definition(shape_type, "deformType")
        for name in ("deformMatrix", "deformScaleX", "deformRotateOrder"):
            with pytest.raises(ValueError):
                ctrl_shp.attribute_definition(
                    shape_type, name, deformable=True
                )
    for name in (
        "axisSwap",
        "drawStyle",
        "overrideEnabled",
        "overrideDisplayType",
        "size",
    ):
        with pytest.raises(ValueError):
            ctrl_shp.attribute_definition("FocusBoundingBox", name)
    with pytest.raises(ValueError):
        ctrl_shp.attribute_definition("Cube", "showShape")

    # 不明な形状や対象外の属性を Cube の定義で補わない
    for name in ("Gallery", "DeformableCube", "bdCtrlShp_Cube", "cube"):
        with pytest.raises(ValueError):
            ctrl_shp.attribute_groups(name)
        with pytest.raises(ValueError):
            ctrl_shp.attribute_definition(name, "size")
    for name, missing in (
        ("Gear", "partType"),
        ("Line", "geoScaleX"),
        ("ColorSphere", "axisRotate1"),
        ("ArcRadial", "fin"),
        ("Circle", "offset2P"),
    ):
        with pytest.raises(ValueError):
            ctrl_shp.attribute_definition(name, missing)
    assert (
        ctrl_shp.attribute_definition("ArcAxial", "arcAngle").group_name
        == "Arc"
    )
    assert ctrl_shp.attribute_groups("Cube") is groups


def test_cube_groups_follow_channel_box_and_settings(bd_util_nodes):
    """区切りごとの所属と順序を調べ、描画オーバーライドの保持範囲も確認する。"""
    shape = cmds.createNode("bdCtrlShp_Cube")
    cube = bdu.Nodes().existing.bdCtrlShp_Cube(shape)
    groups = ctrl_shp.attribute_groups("Cube")
    assert [(g.category, g.name, len(g.attributes)) for g in groups] == [
        ("shape", "Axis", 3),
        ("shape", "Offset", 6),
        ("shape", "Scale", 12),
        ("shape", "Fin", 4),
        ("shape", "Part", 10),
        ("shape", "Wide", 2),
        ("shape", "GuideLine", 1),
        ("shape", "OffsetLine", 1),
        ("shape", "Transform", 20),
        ("draw", "Template", 7),
        ("draw", "Draw", 4),
        ("color", "DrawOverride", 8),
    ]

    # 継承属性と複合親を除き、区切りの名前順に並べ替えず表示順に分ける
    locator = om.MNodeClass("locator")
    fn = om.MFnDependencyNode(cube.m_obj)
    expected: list[list[str]] = [[]]
    for name in cmds.listAttr(shape, channelBox=True):
        if locator.hasAttribute(name):
            continue
        if not name.strip("_"):
            expected.append([])
        elif not fn.findPlug(name, False).isCompound:
            expected[-1].append(name)
    assert [[a.name for a in g.attributes] for g in groups[:-1]] == expected

    # 親や区切りを重複して数えず、復元時と同じ末端属性を一度ずつ扱う
    names = [a.name for g in groups for a in g.attributes]
    settings = ctrl_shp.capture_main_settings(cube)
    assert len(names) == len(set(names)) == 78
    overrides = [a.name for a in groups[-1].attributes]
    ordered = overrides + names[: -len(overrides)]
    assert [n for n, _ in settings.values] == ordered
    assert tuple(ctrl_shp.get_values(cube).items()) == settings.values


def _scalar(value):
    """Maya の表示単位によらず、距離は cm、角度は度に換算する。"""
    if isinstance(value, om.MDistance):
        return value.asCentimeters()
    if isinstance(value, om.MAngle):
        return value.asDegrees()
    return value


@pytest.mark.parametrize("deformable", (False, True))
@pytest.mark.parametrize("shape_type", ("Cube", "FocusBoundingBox"))
def test_attribute_definitions_match_plugin(
    bd_util_nodes, shape_type, deformable
):
    """全項目の型・単位・既定値・数値範囲・列挙項目を実ノードで確認する。"""
    node_type = f"bdCtrlShp_{'Deformable' if deformable else ''}{shape_type}"
    shape = cmds.createNode(node_type)
    node_class = om.MNodeClass(node_type)
    groups = ctrl_shp.attribute_groups(shape_type, deformable=deformable)

    # フォーカスの表示設定と変形タイプを、実際の登録位置で照合する
    if shape_type == "FocusBoundingBox":
        expected = [
            ("focus", "Display", 1),
            ("focus", "Axis", 2),
            ("focus", "Offset", 6),
        ]
        if deformable:
            expected.insert(1, ("deform", "Deform", 1))
        assert [
            (g.category, g.name, len(g.attributes)) for g in groups
        ] == expected
    locator = om.MNodeClass("locator")
    operator = bdu.Nodes().existing(shape)
    fn = om.MFnDependencyNode(operator.m_obj)
    channel_names = [
        name
        for name in cmds.listAttr(shape, channelBox=True)
        if name.strip("_")
        and not locator.hasAttribute(name)
        and not fn.findPlug(name, False).isCompound
    ]
    assert [
        attr.name
        for group in groups
        if group.category != "color"
        for attr in group.attributes
    ] == channel_names
    names = [a.name for g in groups for a in g.attributes]
    assert len(names) == len(set(names))
    assert len(names) == (78 if shape_type == "Cube" else 9) + int(deformable)
    assert set(ctrl_shp.get_values(operator)) == set(names)
    if deformable:
        cmds.setAttr(f"{shape}.deformType", 3)
        assert ctrl_shp.get_values(operator, "deformType") == {"deformType": 3}

    for group in groups:
        for attr in group.attributes:
            name = attr.name
            assert (
                ctrl_shp.attribute_definition(
                    shape_type, name, deformable=deformable
                )
                is attr
            )
            assert attr.group_name == group.name
            _assert_leaf(shape, node_class, attr)


def _assert_leaf(shape, node_class, attr):
    """設定定義を Maya に登録された末端の型・単位・範囲・既定値と照合する。"""
    units = {"doubleLinear": "cm", "doubleAngle": "deg"}
    name = attr.name
    assert cmds.objExists(f"{shape}.{attr.attr_path}"), name
    kind = cmds.attributeQuery(name, node=shape, attributeType=True)
    assert attr.attr_type == kind, name
    assert attr.unit == units.get(kind), name

    # bool と enum の暗黙の上下限は数値編集の範囲に含めない
    obj = node_class.attribute(name)
    items = ()
    if kind == "enum":
        field = om.MFnEnumAttribute(obj)
        items = tuple(
            (i, field.fieldName(i))
            for i in range(field.getMin(), field.getMax() + 1)
        )
    elif kind in units:
        field = om.MFnUnitAttribute(obj)
    else:
        field = om.MFnNumericAttribute(obj)
    assert attr.enum_items == items, name
    default = _scalar(field.default)
    assert type(attr.default_value) is type(default), name
    assert attr.default_value == pytest.approx(default), name
    if kind in ("bool", "enum"):
        assert attr.min_value is None and attr.max_value is None, name
        return
    low = _scalar(field.getMin()) if field.hasMin() else None
    high = _scalar(field.getMax()) if field.hasMax() else None
    assert attr.min_value == low, name
    assert attr.max_value == high, name


def _inventory(definition, inputs):
    """実ノードを区切り順に読み、設定値と接続専用の入力を分けて照合する。"""
    deformable = bool(inputs)
    node_type = definition.node_type_for(deformable=deformable)
    shape = cmds.createNode(node_type, skipSelect=True)
    node = bdu.Nodes().existing(shape)
    fn = om.MFnDependencyNode(node.m_obj)
    cls = om.MNodeClass(node_type)
    locator = om.MNodeClass("locator")
    custom = {
        om.MFnAttribute(cls.attribute(i)).name
        for i in range(cls.attributeCount)
    }
    custom = {name for name in custom if not locator.hasAttribute(name)}
    channels = [
        n for n in cmds.listAttr(shape, channelBox=True) if n in custom
    ]
    assert custom - set(channels) == set(inputs), node_type

    # 区切り・複合親を値の数に含めず、継承した描画オーバーライドは別の区画にする
    overrides = [
        "overrideEnabled",
        "overrideRGBColors",
        "overrideColor",
        "overrideColorR",
        "overrideColorG",
        "overrideColorB",
        "overrideColorA",
        "overrideDisplayType",
    ]
    groups = [[]]
    for name in channels:
        if not name.strip("_"):
            groups.append([])
        elif not fn.findPlug(name, False).isCompound:
            groups[-1].append(name)
    assert all(groups), node_type
    groups.append(overrides)

    # 区画の並びと逆引き、静的な値の取得範囲を実ノードと照合する
    public = ctrl_shp.attribute_groups(definition.name, deformable=deformable)
    assert [
        [a.name for a in g.attributes] for g in public
    ] == groups, node_type
    # Corner はカラー系のうち角を描く形状だけにある独立した区画
    names = [g.name for g in public]
    if definition.name == "ColorCornerCube":
        start = names.index("Scale")
        assert names[start : start + 3] == ["Scale", "Corner", "Fin"]
        assert public[start + 1].category == "shape"
        assert groups[start + 1] == ["cornerWidth"]
    else:
        assert "Corner" not in names, node_type
        assert "cornerWidth" not in channels, node_type

    fields = {}
    for group in public:
        for attr in group.attributes:
            assert attr.group_name == group.name
            assert attr.name not in fields
            assert (
                ctrl_shp.attribute_definition(
                    definition.name, attr.name, deformable=deformable
                )
                is attr
            )
            fields[attr.name] = attr
    values = ctrl_shp.get_values(node)
    assert set(values) == set(fields)
    display = fields["overrideDisplayType"]
    assert display.default_value == values[display.name] == 0
    assert display.enum_items == (
        (0, "Normal"),
        (1, "Template"),
        (2, "Reference"),
    )

    # 通常版と共有した末端も、変形版の生成済み定義と一致することを確認する
    connectable = {
        "drawOnTop",
        "transparency",
        "drawWidth",
        *overrides,
        *inputs,
    }
    for name in [*channels, *overrides, *inputs]:
        if not name.strip("_"):
            continue
        plug = fn.findPlug(name, False)
        assert om.MFnAttribute(plug.attribute()).connectable == (
            name in connectable
        ), (node_type, name)
        if plug.isCompound or name == "deformMatrix":
            operator = type(node).get_attr_operator(name)
            assert operator.type == cmds.attributeQuery(
                name, node=shape, attributeType=True
            )
        else:
            group = "" if name in inputs else fields[name].group_name
            operator = _attribute(type(node), group, name)
            assert operator is not None, (node_type, name)
            _assert_leaf(shape, cls, operator)
            if name not in inputs:
                assert fields[name] == operator, (node_type, name)
        assert operator.attr_path == plug.partialName(
            useFullAttributePath=True, useLongNames=True
        ), (node_type, name)
    return tuple(tuple(g) for g in groups), fields


def test_body_attribute_inventory(bd_util_nodes):
    """32形状の両版で区画の分かれ方と同名属性の互換性の例外を検出する。"""
    layouts = defaultdict(set)
    definitions = defaultdict(set)
    keys = []
    for name in ctrl_shp.shape_names():
        shape = ctrl_shp.shape_definition(name)
        groups, fields = _inventory(shape, ())
        layouts[groups].add(name)
        keys.append(set(fields))
        for key, attr in fields.items():
            definitions[key].add(attr)

        # 円弧だけの項目と、立体と平面で親が変わる Scale を識別する
        if "partType" in fields:
            items = ((0, "AtEnd"), (1, "AtEnds"))
            if "arcAngle" in fields:
                items += ((2, "AtApex"),)
            assert fields["partType"].enum_items == items, name
        for key in ("scale1P3", "scale1N3", "scale3P1", "scale3N1"):
            if key in fields:
                path = f"{key[:-1]}.{key}" if "scale1P2" in fields else key
                assert fields[key].attr_path == path, name

        # 軸カラー4形状は Scale 専用で、変形タイプの区画を持たない
        scale_only = name.startswith("Color")
        inputs = (
            ("deformScale", *COMPONENTS["deformScale"])
            if scale_only
            else INPUTS
        )
        other, deformed = _inventory(shape, inputs)
        if not scale_only:
            assert other[0] == ("deformType",), name
            assert deformed.pop("deformType") == ctrl_shp.attribute_definition(
                "Cube", "deformType", deformable=True
            )
            other = other[1:]
        assert other == groups, name
        assert deformed == fields, name

    # 同じ項目数でも構成が異なるため、区切り位置と末端名の順序で分類する
    assert len(keys) == 32
    assert len(definitions) == 81
    assert len(set.intersection(*keys)) == 31
    assert {
        (sum(map(len, layout)), frozenset(names))
        for layout, names in layouts.items()
    } == {
        (count, frozenset(members.split()))
        for count, members in (
            (
                78,
                "Cube Sphere Octahedron Cylinder Capsule SquareArrowAxial "
                "DiamondArrowAxial CircleArrowAxial ArrowSpatial "
                "SquareArrowSpatial DiamondArrowSpatial CircleArrowSpatial",
            ),
            (
                68,
                "Square Circle Diamond Triangle ArrowPlanar "
                "SquareArrowPlanar DiamondArrowPlanar CircleArrowPlanar",
            ),
            (55, "Line"),
            (64, "CrossLine"),
            (65, "CrossLine3Axis"),
            (72, "ColorCube"),
            (73, "ColorCornerCube"),
            (60, "ColorCrossLine3Axis ColorSphere"),
            (60, "ArcRadial ArcAxial CrossArcRadial CrossArcAxial"),
            (55, "Gear"),
        )
    }

    # パスと列挙項目以外は、同じ末端名で全ての定義が一致する
    paths = set()
    enums = set()
    for key, variants in definitions.items():
        if len({a.attr_path for a in variants}) > 1:
            paths.add(key)
        if len({a.enum_items for a in variants}) > 1:
            enums.add(key)
        assert (
            len({replace(a, attr_path="", enum_items=()) for a in variants})
            == 1
        ), key
    assert paths == {"scale1P3", "scale1N3", "scale3P1", "scale3N1"}
    assert enums == {"partType"}


def test_get_values_read_selected_leaves_without_side_effects(
    bd_util_nodes,
):
    """複合属性の一部を指定順で読み、対象外のプラグや Maya の状態に触れない。"""
    parent = cmds.createNode("joint")
    shape = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
    cube = ctrl_shp.main_shape(parent)
    cmds.setAttr(shape + ".overrideColorR", 0.25)
    cmds.setAttr(shape + ".scale1P2", -1.5)
    cmds.setAttr(shape + ".drawStyle", 1)
    cmds.setAttr(shape + ".size", lock=True)
    cmds.select(parent, replace=True)
    cmds.flushUndo()

    values = ctrl_shp.get_values(
        cube, "scale1P2", "overrideColorR", "scale1P2", "drawStyle", "size"
    )
    assert tuple(values.items()) == (
        ("scale1P2", -1.5),
        ("overrideColorR", 0.25),
        ("drawStyle", 1),
        ("size", 1.0),
    )
    assert cube.get_cached_plug("geoOffsetX") is None
    assert cmds.getAttr(shape + ".size", lock=True)
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 返却した辞書や前回の照会値を次の呼び出しへ持ち越さない
    values["size"] = 2.0
    cmds.setAttr(shape + ".scale1P2", 3.0)
    assert ctrl_shp.get_values(cube, "size", "scale1P2") == {
        "size": 1.0,
        "scale1P2": 3.0,
    }
    cmds.undo()
    assert ctrl_shp.get_values(cube, "scale1P2") == {"scale1P2": -1.5}
    cmds.redo()
    assert ctrl_shp.get_values(cube, "scale1P2") == {"scale1P2": 3.0}


def test_get_values_reject_unknown_names_and_invalid_shapes(
    bd_util_nodes,
):
    """設定の範囲外や削除済みの本体を、同名の別ノードで補わない。"""
    shape = cmds.createNode("bdCtrlShp_Cube")
    cmds.addAttr(shape, longName="extra", attributeType="double")
    bd_nodes = bdu.Nodes()
    cube = bd_nodes.existing.bdCtrlShp_Cube(shape)
    for name in (
        "",
        "_",
        "geoScale",
        "visibility",
        "extra",
        "overrideColorRGB",
    ):
        with pytest.raises(ValueError):
            ctrl_shp.attribute_definition("Cube", name)
        with pytest.raises(ValueError):
            ctrl_shp.get_values(cube, "size", name)
    assert cube.get_cached_plug("size") is None

    other = cmds.createNode("locator")
    with pytest.raises(TypeError):
        ctrl_shp.get_values(bd_nodes.existing(other), "size")
    cmds.delete(shape)
    cmds.createNode("bdCtrlShp_Cube", name=shape)
    with pytest.raises(ValueError):
        ctrl_shp.get_values(cube, "size")
