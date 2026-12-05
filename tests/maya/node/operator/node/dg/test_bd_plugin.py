# coding: utf-8
from __future__ import annotations

import os
from itertools import product
from pathlib import Path

import pytest

import bd_util as bdu

pytestmark = pytest.mark.maya

_REGISTERED_NODE_ID_START = 0x00142680
_REGISTERED_NODE_ID_END = 0x0014277F
_FOCUS_BOX_TYPE = "bdCtrlShpL_FocusBoundingBox"
_FIXED_CUBE_TYPE = "bdCtrlShpL_Cube"
_DEFORMABLE_CUBE_TYPE = "bdCtrlShpL_DeformableCube"
_FIXED_FILLED_CUBE_TYPE = "bdCtrlShpF_Cube"
_DEFORMABLE_FILLED_CUBE_TYPE = "bdCtrlShpF_DeformableCube"
_DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE = "bdCtrlShpF_DeformableSimpleCube"
_CUBE_BOUNDS = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)
_FILLED_CUBE_PAIRS = (
    (_FIXED_FILLED_CUBE_TYPE, _FIXED_CUBE_TYPE),
    (_DEFORMABLE_FILLED_CUBE_TYPE, _DEFORMABLE_CUBE_TYPE),
)


def _load_bd_util_nodes(maya_cmds) -> str:
    default_path = (
        Path(__file__).resolve().parents[6]
        / "bakedanuki"
        / "bakedanuki-util"
        / "plug-ins"
        / "maya2025"
        / "bdUtilNodes.mll"
    )
    plugin_path = Path(
        os.environ.get("BD_UTIL_NODES_PLUGIN_PATH", default_path)
    )
    if not plugin_path.is_file():
        pytest.skip(
            "bdUtilNodes.mll is not built. "
            "Run scripts/build-native-maya2025.cmd first."
        )

    maya_cmds.loadPlugin(str(plugin_path), quiet=True)
    return plugin_path.stem


def _local_bounds(maya_om, node):
    selection = maya_om.MSelectionList()
    selection.add(node)
    box = maya_om.MFnDagNode(selection.getDagPath(0)).boundingBox
    return (*tuple(box.min)[:3], *tuple(box.max)[:3])


def _framed_x(maya_cmds, maya_om):
    maya_cmds.viewFit("frontShape", animate=False, noChildren=True)
    x, _, _ = maya_cmds.xform(
        "front", query=True, worldSpace=True, translation=True
    )
    return maya_om.MDistance.uiToInternal(x)


def test_plugin_metadata_matches_runtime(maya_cmds):
    plugin_name = _load_bd_util_nodes(maya_cmds)

    assert (
        maya_cmds.pluginInfo(plugin_name, query=True, version=True)
        == bdu.__version__
    )
    assert maya_cmds.pluginInfo(
        plugin_name, query=True, apiVersion=True
    ) == str(maya_cmds.about(apiVersion=True))


def test_node_type_ids_are_unique_and_in_registered_block(maya_cmds, maya_om):
    plugin_name = _load_bd_util_nodes(maya_cmds)
    node_types = maya_cmds.pluginInfo(plugin_name, query=True, dependNode=True)

    assert len(node_types) == 167
    assert {
        "bdShpL_FocusBoundingCrossLine3Axis",
        "bdShpL_FocusBoundingCrossLine",
        "bdShpL_FocusBoundingSquare",
        "bdShpL_Cube",
        "bdShpL_DeformableCube",
        "bdCtrlShpL_CustomCube",
        "bdCtrlShpL_DeformableCustomCube",
        "bdCtrlShpL_SimpleCube",
        "bdCtrlShpL_DeformableSimpleCube",
    }.isdisjoint(node_types)

    type_ids = [
        maya_om.MNodeClass(node_type).typeId.id() for node_type in node_types
    ]
    assert len(type_ids) == len(set(type_ids))
    assert 0x00142722 not in type_ids
    assert all(
        _REGISTERED_NODE_ID_START <= type_id <= _REGISTERED_NODE_ID_END
        for type_id in type_ids
    )


@pytest.mark.parametrize(
    ("kind", "section", "type_id"),
    (
        ("Cube", "geometry", 0x0014272A),
        ("DeformableCube", "subscene", 0x0014272B),
    ),
)
def test_unified_cube_switch_and_scene_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path, kind, section, type_id
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node_type = f"bdCtrlShp_{kind}"
    line_type, fill_type = f"bdCtrlShpL_{kind}", f"bdCtrlShpF_{kind}"
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    parent, shape = bd_nodes.create.with_transform.create(
        node_type, name="unified_ctrl"
    )
    mod.do_it_dag()
    node = shape.full_path
    line = c.createNode(line_type)
    fill = c.createNode(fill_type)

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert f"drawdb/{section}/{node_type}" in c.getClassification(node_type)
    assert type(shape) is bdu.node_types.resolve(node_type)
    assert bd_nodes.existing(node).m_obj == shape.m_obj
    assert set(c.listAttr(node)) == {*c.listAttr(line), "drawStyle"}
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert c.attributeQuery("dst", node=node, longName=True) == "drawStyle"
    assert c.getAttr(f"{node}.drawStyle") == 0
    assert c.getAttr(f"{node}.drawStyle", channelBox=True)
    assert not c.getAttr(f"{node}.drawStyle", keyable=True)
    assert not c.attributeQuery("drawStyle", node=node, connectable=True)

    assert _local_bounds(maya_om, node) == _CUBE_BOUNDS
    for target in (node, line, fill):
        c.setAttr(f"{target}.geoOffsetX", 2.0)
        c.setAttr(f"{target}.scale1P2", 1.5)
        c.setAttr(f"{target}.fin", True)
        if section == "subscene":
            c.setAttr(
                f"{target}.deformMatrix",
                1,
                0,
                0,
                0,
                0,
                2,
                0,
                0,
                0,
                0,
                1,
                0,
                0,
                3,
                0,
                1,
                type="matrix",
            )

    def check_bounds(reference):
        assert _local_bounds(maya_om, node) == pytest.approx(
            _local_bounds(maya_om, reference)
        )

    check_bounds(line)
    undo_enabled = c.undoInfo(query=True, state=True)
    c.undoInfo(stateWithoutFlush=True)
    try:
        c.setAttr(f"{node}.drawStyle", 1)
        check_bounds(fill)
        c.undo()
        assert c.getAttr(f"{node}.drawStyle") == 0
        check_bounds(line)
        c.redo()
        assert c.getAttr(f"{node}.drawStyle") == 1
        check_bounds(fill)
    finally:
        c.undoInfo(stateWithoutFlush=undo_enabled)

    duplicate = c.duplicate(parent.full_path)[0]
    duplicate_shape = c.listRelatives(duplicate, shapes=True, fullPath=True)[0]
    assert c.getAttr(f"{duplicate_shape}.drawStyle") == 1
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        _local_bounds(maya_om, fill)
    )

    scene = (tmp_path / "unified_cube.ma").as_posix()
    c.file(rename=scene)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(scene, open=True, force=True)
    assert c.nodeType(node) == node_type
    assert c.getAttr(f"{node}.drawStyle") == 1
    check_bounds(fill)
    c.setAttr(f"{node}.drawStyle", 0)
    check_bounds(line)


@pytest.mark.parametrize(
    ("node_type", "type_id", "draw_section", "reference_type"),
    (
        (_FIXED_FILLED_CUBE_TYPE, 0x00142726, "geometry", _FIXED_CUBE_TYPE),
        (
            _DEFORMABLE_FILLED_CUBE_TYPE,
            0x00142727,
            "subscene",
            _DEFORMABLE_CUBE_TYPE,
        ),
        ("bdCtrlShpF_SimpleCube", 0x00142728, "geometry", "locator"),
        (
            _DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE,
            0x00142729,
            "subscene",
            "locator",
        ),
    ),
)
def test_filled_cube_shape_contract(
    maya_cmds,
    maya_om,
    new_scene,
    node_type,
    type_id,
    draw_section,
    reference_type,
):
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = bd_nodes.create.with_transform.create(
        node_type, name="fill_ctrl"
    )
    mod.do_it_dag()

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert f"drawdb/{draw_section}/{node_type}" in maya_cmds.getClassification(
        node_type
    )
    assert type(shape) is bdu.node_types.resolve(node_type)
    assert bd_nodes.existing(shape.full_path).m_obj == shape.m_obj
    reference = maya_cmds.createNode(reference_type)
    expected_attributes = set(maya_cmds.listAttr(reference))
    actual_attributes = set(maya_cmds.listAttr(shape.full_path))
    if reference_type == "locator":
        if node_type == _DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE:
            expected_attributes.add("deformMatrix")
    else:
        expected_attributes.remove("drawWidth")
        expected_attributes = {
            attr for attr in expected_attributes if not attr.startswith("_")
        }
        actual_attributes = {
            attr for attr in actual_attributes if not attr.startswith("_")
        }
    assert actual_attributes == expected_attributes
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    maya_cmds.setAttr(f"{transform.full_path}.translateX", 3.0)
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    half = maya_om.MDistance.internalToUI(0.5)
    assert maya_cmds.exactWorldBoundingBox(shape.full_path) == pytest.approx(
        (3.0 - half, -half, -half, 3.0 + half, half, half)
    )
    mod.undo_it()
    assert not maya_cmds.objExists("|fill_ctrl")
    mod.redo_it()
    assert maya_cmds.objExists(shape.full_path)


@pytest.mark.parametrize(
    "node_type", (_FIXED_FILLED_CUBE_TYPE, _DEFORMABLE_FILLED_CUBE_TYPE)
)
@pytest.mark.parametrize(
    ("name", "short", "kind", "default", "edited"),
    (
        ("drawOnTop", "dot", "bool", False, True),
        ("transparency", "tp", "float", 0.0, 1.0),
    ),
)
def test_filled_cube_animatable_draw_input(
    maya_cmds,
    maya_om,
    new_scene,
    tmp_path,
    node_type,
    name,
    short,
    kind,
    default,
    edited,
):
    """表示入力の接続、キー設定、シーン復元と境界を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(node_type)
    plug = f"{shape}.{name}"
    assert maya_cmds.attributeQuery(name, node=shape, shortName=True) == short
    assert maya_cmds.getAttr(plug, type=True) == kind
    assert maya_cmds.getAttr(plug) == default
    assert maya_cmds.getAttr(plug, channelBox=True)
    assert not maya_cmds.getAttr(plug, keyable=True)
    for flag in ("readable", "writable", "connectable", "storable"):
        assert maya_cmds.attributeQuery(short, node=shape, **{flag: True})
    if name == "transparency":
        value_range = maya_cmds.attributeQuery(short, node=shape, range=True)
        assert value_range == [0.0, 1.0]

    maya_cmds.setAttr(f"{shape}.fin", True)
    original_bounds = _local_bounds(maya_om, shape)
    maya_cmds.setAttr(f"{shape}.{short}", edited)
    assert maya_cmds.getAttr(plug) == edited
    assert _local_bounds(maya_om, shape) == original_bounds
    maya_cmds.undo()
    assert maya_cmds.getAttr(plug) == default

    for frame, value in ((1, default), (5, edited)):
        assert (
            maya_cmds.setKeyframe(
                shape, attribute=short, time=frame, value=value
            )
            == 1
        )
    driven = maya_cmds.createNode(node_type)
    driven_plug = f"{driven}.{short}"
    maya_cmds.connectAttr(plug, driven_plug)
    maya_cmds.file(rename=str(tmp_path / "filled_draw_input.ma"))
    path = maya_cmds.file(save=True, type="mayaAscii")
    maya_cmds.file(path, open=True, force=True)
    for frame, expected in ((5, edited), (1, default), (5, edited)):
        maya_cmds.currentTime(frame)
        assert maya_cmds.getAttr(plug) == expected
        assert maya_cmds.getAttr(driven_plug) == expected
        assert _local_bounds(maya_om, shape) == original_bounds


@pytest.mark.parametrize(("node_type", "reference_type"), _FILLED_CUBE_PAIRS)
def test_filled_cube_static_inputs_match_line_cube(
    maya_cmds, maya_om, new_scene, node_type, reference_type
):
    """対応する線版と静的属性の定義・変換後の境界を照合する。"""
    _load_bd_util_nodes(maya_cmds)
    filled = maya_cmds.createNode(node_type)
    reference = maya_cmds.createNode(reference_type)
    for attr in (
        "axis1",
        "axis2",
        "axisSwap",
        "offset1P",
        "scale1P2",
        "size",
        "rootSize",
        "axisOffset1",
        "geoScaleZ",
        "wideWidth",
        "partType",
        "partShape",
        "finType",
        "guideLine",
        "offsetLine",
    ):
        actual_plug = f"{filled}.{attr}"
        reference_plug = f"{reference}.{attr}"
        assert maya_cmds.attributeQuery(
            attr, node=filled, shortName=True
        ) == maya_cmds.attributeQuery(attr, node=reference, shortName=True)
        attr_type = maya_cmds.getAttr(actual_plug, type=True)
        assert attr_type == maya_cmds.getAttr(reference_plug, type=True)
        assert maya_cmds.getAttr(actual_plug) == maya_cmds.getAttr(
            reference_plug
        )
        assert not maya_cmds.getAttr(actual_plug, keyable=True)
        assert not maya_cmds.attributeQuery(
            attr, node=filled, connectable=True
        )
        assert maya_cmds.getAttr(actual_plug, channelBox=True)
        if attr_type == "enum":
            assert maya_cmds.attributeQuery(
                attr, node=filled, listEnum=True
            ) == maya_cmds.attributeQuery(attr, node=reference, listEnum=True)

    for shape in (filled, reference):
        for name, value in (
            ("axis1", 4),
            ("axis2", 1),
            ("axisSwap", True),
            ("offset1P", maya_om.MDistance.internalToUI(1.25)),
            ("offset2N", maya_om.MDistance.internalToUI(0.75)),
            ("scale1P2", -1.5),
            ("scale2N3", 0.25),
            ("size", -1.25),
            ("axisScale3", -1.5),
            ("axisRotate2", 19.0),
            ("geoRotateZ", -32.0),
            ("geoOffsetY", maya_om.MDistance.internalToUI(1.5)),
            ("rootSize", 0.7),
        ):
            maya_cmds.setAttr(f"{shape}.{name}", value)
        if node_type == _DEFORMABLE_FILLED_CUBE_TYPE:
            matrix = maya_om.MMatrix(
                (
                    (-2.0, 0.5, 0.25, 0.0),
                    (1.5, 3.0, -0.5, 0.0),
                    (0.25, -0.5, 0.75, 0.0),
                    (4.0, -5.0, 6.0, 1.0),
                )
            )
            maya_cmds.setAttr(f"{shape}.dm", *list(matrix), type="matrix")
    reference_bounds = _local_bounds(maya_om, reference)
    assert reference_bounds != _CUBE_BOUNDS
    assert _local_bounds(maya_om, filled) == pytest.approx(reference_bounds)


@pytest.mark.parametrize(
    "node_type", (_FIXED_FILLED_CUBE_TYPE, _DEFORMABLE_FILLED_CUBE_TYPE)
)
def test_filled_cube_extra_geometry_survives_undo_duplicate_and_save(
    maya_cmds, maya_om, new_scene, tmp_path, node_type
):
    """幅0の枠、縮退した Fin と補助線を含む境界とシーン復元を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    parent = maya_cmds.createNode("transform", name="fillCtrl")
    shape = maya_cmds.createNode(node_type, parent=parent, name="fillShape")
    deformed = node_type == _DEFORMABLE_FILLED_CUBE_TYPE
    if deformed:
        matrix = maya_om.MMatrix(
            ((-2, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (4, 0, 0, 1))
        )
        maya_cmds.setAttr(f"{shape}.dm", *list(matrix), type="matrix")
    initial_bounds = (
        (3.0, -0.5, -0.5, 5.0, 0.5, 0.5) if deformed else _CUBE_BOUNDS
    )
    edited_bounds = (
        (-1.0, -0.5, -0.5, 4.0, 1.25, 0.5)
        if deformed
        else (0.0, -0.5, -0.5, 2.5, 1.25, 0.5)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(initial_bounds)
    original_undo = maya_cmds.undoInfo(query=True, state=True)
    maya_cmds.undoInfo(stateWithoutFlush=True)
    try:
        maya_cmds.undoInfo(openChunk=True)
        try:
            for name, value in (
                ("geoOffsetX", maya_om.MDistance.internalToUI(2.0)),
                ("guideLine", True),
                ("offsetLine", True),
                ("wide", True),
                ("wideWidth", 0.0),
                ("fin", True),
                ("finScaleW", 0.0),
                ("finOffsetH", maya_om.MDistance.internalToUI(0.75)),
            ):
                maya_cmds.setAttr(f"{shape}.{name}", value)
        finally:
            maya_cmds.undoInfo(closeChunk=True)
        assert _local_bounds(maya_om, shape) == pytest.approx(edited_bounds)
        maya_cmds.undo()
        assert _local_bounds(maya_om, shape) == pytest.approx(initial_bounds)
        maya_cmds.redo()
        assert _local_bounds(maya_om, shape) == pytest.approx(edited_bounds)
    finally:
        maya_cmds.undoInfo(stateWithoutFlush=original_undo)

    maya_cmds.setAttr(f"{shape}.part", True)
    maya_cmds.setAttr(f"{shape}.partShape", 6)
    maya_cmds.setAttr(
        f"{shape}.partOffset", maya_om.MDistance.internalToUI(0.75)
    )
    attached_bounds = _local_bounds(maya_om, shape)
    if deformed:
        assert attached_bounds[0] < edited_bounds[0]
    else:
        assert attached_bounds[3] > edited_bounds[3]

    (duplicate,) = maya_cmds.duplicate(parent, name="duplicateFillCtrl")
    (duplicate_shape,) = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        attached_bounds
    )
    maya_cmds.setAttr(f"{duplicate_shape}.partSize", 0.0)
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        edited_bounds
    )

    path = tmp_path / "filled_cube_extra.ma"
    maya_cmds.file(rename=str(path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(str(path), open=True, force=True)
    assert _local_bounds(maya_om, f"|{parent}|{shape}") == pytest.approx(
        attached_bounds
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        edited_bounds
    )


@pytest.mark.parametrize(
    "node_type",
    (_DEFORMABLE_FILLED_CUBE_TYPE, _DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE),
    ids=("filled", "simple"),
)
def test_deformable_filled_cube_matrix_input_and_undo_redo(
    maya_cmds, maya_om, new_scene, node_type
):
    """行列の型と既定値、親変換より先に形状に適用されることを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    parent, shape = getattr(bd_nodes.create.with_transform, node_type)(
        name="fillCtrl", shape_name="fillCubeShape"
    )
    mod.do_it_dag()
    attribute = maya_om.MNodeClass(node_type).attribute("deformMatrix")
    matrix_attribute = maya_om.MFnTypedAttribute(attribute)
    assert matrix_attribute.attrType() == maya_om.MFnData.kMatrix
    assert matrix_attribute.shortName == "dm"
    assert matrix_attribute.storable
    assert matrix_attribute.connectable
    assert matrix_attribute.writable
    plug = f"{shape.full_path}.dm"
    assert maya_cmds.getAttr(plug) == list(maya_om.MMatrix())
    assert not maya_cmds.getAttr(plug, keyable=True)
    assert not maya_cmds.getAttr(plug, channelBox=True)

    maya_cmds.setAttr(f"{parent.full_path}.translateX", 3.0)
    maya_cmds.setAttr(f"{parent.full_path}.scaleX", 2.0)
    transform = maya_om.MTransformationMatrix()
    transform.setTranslation(
        maya_om.MVector(2.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    edit_mod = bdu.ModifierManager()
    edit_nodes = bdu.Nodes(modifier_manager=edit_mod)
    edit_shape = getattr(edit_nodes.existing, node_type)(shape.full_path)
    edit_shape.deformMatrix.set(transform.asMatrix())
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    edit_mod.do_it_dg()
    expected = (1.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    assert _local_bounds(maya_om, shape.full_path) == pytest.approx(expected)
    unit = maya_om.MDistance.internalToUI(1.0)
    assert maya_cmds.exactWorldBoundingBox(shape.full_path) == pytest.approx(
        (
            3.0 + 3.0 * unit,
            -0.5 * unit,
            -0.5 * unit,
            3.0 + 5.0 * unit,
            0.5 * unit,
            0.5 * unit,
        )
    )
    edit_mod.undo_it()
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    edit_mod.redo_it()
    assert _local_bounds(maya_om, shape.full_path) == pytest.approx(expected)


@pytest.mark.parametrize(
    "node_type",
    (_DEFORMABLE_FILLED_CUBE_TYPE, _DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE),
    ids=("filled", "simple"),
)
def test_deformable_filled_cube_affine_bounds_duplicate_and_save(
    maya_cmds, maya_om, new_scene, tmp_path, node_type
):
    """負スケールとシアーを含む形状の境界を、複製と再読込でも維持する。"""
    _load_bd_util_nodes(maya_cmds)
    parent = maya_cmds.createNode("transform", name="fillCtrl")
    shape = maya_cmds.createNode(
        node_type, parent=parent, name="fillCubeShape"
    )
    matrix = maya_om.MMatrix(
        (
            (-2.0, 0.5, 0.25, 0.0),
            (1.5, 3.0, -0.5, 0.0),
            (0.25, -0.5, 0.75, 0.0),
            (4.0, -5.0, 6.0, 1.0),
        )
    )
    maya_cmds.setAttr(f"{shape}.dm", *list(matrix), type="matrix")
    points = [
        maya_om.MPoint(*point) * matrix
        for point in product((-0.5, 0.5), repeat=3)
    ]
    expected = tuple(
        extreme(point[axis] for point in points)
        for extreme in (min, max)
        for axis in range(3)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    (duplicate,) = maya_cmds.duplicate(parent, name="duplicateFillCtrl")
    (duplicate_shape,) = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)

    path = tmp_path / "deformable_filled_cube.ma"
    maya_cmds.file(rename=str(path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(str(path), open=True, force=True)
    assert _local_bounds(maya_om, f"|{parent}|{shape}") == pytest.approx(
        expected
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)


def test_deformable_filled_cube_types_have_independent_matrix_attributes(
    maya_cmds, maya_om, new_scene
):
    """通常型と比較用の型を同一シーンで独立して変形できることを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    filled = maya_cmds.createNode(_DEFORMABLE_FILLED_CUBE_TYPE)
    simple = maya_cmds.createNode(_DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE)
    filled_class = maya_om.MNodeClass(_DEFORMABLE_FILLED_CUBE_TYPE)
    simple_class = maya_om.MNodeClass(_DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE)
    assert filled_class.attribute("deformMatrix") != simple_class.attribute(
        "deformMatrix"
    )

    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(
        maya_om.MVector(2.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    maya_cmds.setAttr(f"{filled}.dm", *list(matrix.asMatrix()), type="matrix")
    expected_filled = (1.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    assert _local_bounds(maya_om, filled) == pytest.approx(expected_filled)
    assert _local_bounds(maya_om, simple) == _CUBE_BOUNDS

    matrix.setTranslation(
        maya_om.MVector(-3.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    maya_cmds.setAttr(f"{simple}.dm", *list(matrix.asMatrix()), type="matrix")
    assert _local_bounds(maya_om, simple) == pytest.approx(
        (-3.5, -0.5, -0.5, -2.5, 0.5, 0.5)
    )
    assert _local_bounds(maya_om, filled) == pytest.approx(expected_filled)


def test_fixed_cube_public_creator_and_existing_support_undo_redo(
    maya_cmds, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = bd_nodes.create.with_transform.bdCtrlShpL_Cube(
        name="cube_ctrl", shape_name="cubeShape"
    )

    assert isinstance(shape, bdu.node_types.BdCtrlShpLCube)
    assert shape.modifier_manager is mod
    mod.do_it_dag()

    assert transform.full_path == "|cube_ctrl"
    assert shape.full_path == "|cube_ctrl|cubeShape"
    assert maya_cmds.nodeType(shape.full_path) == "bdCtrlShpL_Cube"
    assert bdu.node_types.resolve("bdCtrlShpL_Cube") is type(shape)
    existing = bd_nodes.existing.bdCtrlShpL_Cube(shape.full_path)
    assert isinstance(existing, bdu.node_types.BdCtrlShpLCube)
    assert existing.m_obj == shape.m_obj
    assert existing.visibility.get() is True

    mod.undo_it()
    assert not maya_cmds.objExists("cube_ctrl")
    mod.redo_it()
    assert shape.full_path == "|cube_ctrl|cubeShape"
    assert maya_cmds.objExists(shape.full_path)


def test_deformable_cube_public_type_and_matrix_input(
    maya_cmds, maya_om, new_scene
):
    """配布ノードの型、作成・取得 API、行列入力の既定値を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShpL_DeformableCube(
            name="control", shape_name="deformableCubeShape"
        )
    )
    fixed = bd_nodes.create.bdCtrlShpL_Cube(
        parent=transform, name="fixedCubeShape"
    )
    mod.do_it_dag()

    assert maya_om.MNodeClass(_DEFORMABLE_CUBE_TYPE).typeId.id() == 0x00142723
    assert maya_cmds.getClassification(_DEFORMABLE_CUBE_TYPE) == [
        f"drawdb/subscene/{_DEFORMABLE_CUBE_TYPE}"
    ]
    assert type(shape) is bdu.node_types.BdCtrlShpLDeformableCube
    assert bdu.node_types.resolve(_DEFORMABLE_CUBE_TYPE) is type(shape)
    assert (
        bd_nodes.existing.bdCtrlShpL_DeformableCube(shape.full_path).m_obj
        == shape.m_obj
    )
    assert set(maya_cmds.listAttr(shape.full_path)) - set(
        maya_cmds.listAttr(fixed.full_path)
    ) == {"deformMatrix"}
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    assert (
        maya_cmds.attributeQuery(
            "deformMatrix", node=shape.full_path, shortName=True
        )
        == "dm"
    )
    plug = f"{shape.full_path}.dm"
    assert maya_cmds.getAttr(plug, type=True) == "matrix"
    assert maya_cmds.getAttr(plug) == list(maya_om.MMatrix())
    assert not maya_cmds.getAttr(plug, keyable=True)
    assert not maya_cmds.getAttr(plug, channelBox=True)
    for flag in ("storable", "connectable", "writable"):
        assert maya_cmds.attributeQuery(
            "deformMatrix", node=shape.full_path, **{flag: True}
        )
    assert not maya_cmds.attributeQuery(
        "offset1P", node=shape.full_path, connectable=True
    )
    assert shape.guideLine.get() is False
    assert shape.gl.get() is False
    assert (
        maya_cmds.attributeQuery(
            "guideLine", node=shape.full_path, shortName=True
        )
        == "gl"
    )
    guide_plug = f"{shape.full_path}.guideLine"
    assert maya_cmds.getAttr(guide_plug, type=True) == "bool"
    assert not maya_cmds.getAttr(guide_plug, keyable=True)
    assert maya_cmds.getAttr(guide_plug, channelBox=True)
    assert not maya_cmds.attributeQuery(
        "guideLine", node=shape.full_path, connectable=True
    )
    assert maya_cmds.attributeQuery(
        "guideLine", node=shape.full_path, storable=True
    )
    assert not maya_cmds.attributeQuery(
        "guideLineTemplate", node=shape.full_path, exists=True
    )

    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(
        maya_om.MVector(2.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    edit_mod = bdu.ModifierManager()
    edit_nodes = bdu.Nodes(modifier_manager=edit_mod)
    edit_shape = edit_nodes.existing.bdCtrlShpL_DeformableCube(shape.full_path)
    edit_shape.deformMatrix.set(matrix.asMatrix())
    edit_shape.gl.set(True)
    assert shape.guideLine.get() is False
    edit_mod.do_it_dg()
    assert shape.guideLine.get() is True
    assert _local_bounds(maya_om, shape.full_path) == (
        1.5,
        -0.5,
        -0.5,
        2.5,
        0.5,
        0.5,
    )
    edit_mod.undo_it()
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    assert shape.guideLine.get() is False
    edit_mod.redo_it()
    assert shape.guideLine.get() is True
    assert _local_bounds(maya_om, shape.full_path)[0] == pytest.approx(1.5)


@pytest.mark.parametrize(
    "node_type",
    (
        _DEFORMABLE_CUBE_TYPE,
        _FIXED_FILLED_CUBE_TYPE,
        _DEFORMABLE_FILLED_CUBE_TYPE,
    ),
)
def test_cube_guide_rejects_inputs_and_keys(
    maya_cmds, maya_om, new_scene, node_type
):
    """ガイドは直接編集に限定し、modifier からも入力接続を拒否する。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(node_type)
    source = maya_cmds.createNode("network")
    maya_cmds.addAttr(source, longName="enabled", attributeType="bool")
    source_plug = f"{source}.enabled"
    guide_plug = f"{shape}.guideLine"
    with pytest.raises(RuntimeError):
        maya_cmds.connectAttr(source_plug, guide_plug)
    selected = maya_om.MSelectionList()
    selected.add(source_plug)
    selected.add(guide_plug)
    modifier = maya_om.MDGModifier()
    with pytest.raises(RuntimeError):
        modifier.connect(selected.getPlug(0), selected.getPlug(1))
        modifier.doIt()
    assert not maya_cmds.connectionInfo(guide_plug, isDestination=True)
    assert maya_cmds.setKeyframe(shape, attribute="guideLine", time=1) == 0
    assert maya_cmds.keyframe(guide_plug, query=True, keyframeCount=True) == 0
    maya_cmds.connectAttr(guide_plug, source_plug)
    maya_cmds.setAttr(f"{shape}.gl", True)
    assert maya_cmds.getAttr(source_plug) is True


@pytest.mark.parametrize("deformed", [False, True])
@pytest.mark.parametrize(
    "limits",
    [
        ((-0.5, 0.5),) * 3,
        ((1, 3), (-2, 4), (5, 7)),
        ((3, 1), (4, -2), (7, 5)),
        ((2, 2), (-1, 3), (4, 7)),
        ((2, 2), (-1, -1), (4, 7)),
        ((2, 2), (-1, -1), (4, 4)),
    ],
    ids=["default", "asymmetric", "reversed", "plane", "line", "point"],
)
def test_deformable_cube_guide_toggle_preserves_bounds(
    maya_cmds, maya_om, new_scene, deformed, limits
):
    """非対称・反転・縮退とアフィン変形でもガイドは境界を広げない。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(_DEFORMABLE_CUBE_TYPE)
    maya_cmds.setAttr(f"{shape}.axis1", 4)
    maya_cmds.setAttr(f"{shape}.axis2", 1)
    for axis, (minus, plus) in zip(("1", "2", "3"), limits):
        maya_cmds.setAttr(
            f"{shape}.offset{axis}N",
            maya_om.MDistance.internalToUI(-minus),
        )
        maya_cmds.setAttr(
            f"{shape}.offset{axis}P",
            maya_om.MDistance.internalToUI(plus),
        )
    matrix = maya_om.MMatrix()
    if deformed:
        matrix = maya_om.MMatrix(
            (
                (-2.0, 0.5, 0.25, 0.0),
                (1.5, 3.0, -0.5, 0.0),
                (0.25, -0.5, 0.75, 0.0),
                (4.0, -5.0, 6.0, 1.0),
            )
        )
        maya_cmds.setAttr(f"{shape}.dm", *list(matrix), type="matrix")
    points = [
        maya_om.MPoint(-second, -third, first) * matrix
        for first, second, third in product(*limits)
    ]
    expected = tuple(
        extreme(point[axis] for point in points)
        for extreme in (min, max)
        for axis in range(3)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    for enabled in (True, False, True, False):
        maya_cmds.setAttr(f"{shape}.gl", enabled)
        assert maya_cmds.getAttr(f"{shape}.guideLine") is enabled
        assert _local_bounds(maya_om, shape) == pytest.approx(expected)


def test_deformable_cube_affine_bounds_duplicate_and_save(
    maya_cmds, maya_om, new_scene, tmp_path
):
    """軸・寸法の後に行列を適用し、複製と保存でも同じ境界を復元する。"""
    _load_bd_util_nodes(maya_cmds)
    parent = maya_cmds.createNode("joint", name="deformCtrl")
    shape = maya_cmds.createNode(
        _DEFORMABLE_CUBE_TYPE, parent=parent, name="deformShape"
    )
    maya_cmds.setAttr(f"{parent}.jointOrient", 23, 17, 11)
    parent_matrix = maya_cmds.getAttr(f"{parent}.worldMatrix[0]")
    maya_cmds.setAttr(f"{shape}.axis1", 4)
    maya_cmds.setAttr(f"{shape}.axis2", 1)
    maya_cmds.setAttr(
        f"{shape}.offset1P",
        maya_om.MDistance.internalToUI(1.25),
    )
    matrix = maya_om.MMatrix(
        (
            (-2.0, 0.5, 0.25, 0.0),
            (1.5, 3.0, -0.5, 0.0),
            (0.25, -0.5, 0.75, 0.0),
            (4.0, -5.0, 6.0, 1.0),
        )
    )
    maya_cmds.setAttr(f"{shape}.dm", *list(matrix), type="matrix")
    maya_cmds.setAttr(f"{shape}.guideLine", True)
    points = [
        maya_om.MPoint(*point) * matrix
        for point in product((-0.5, 0.5), (-0.5, 0.5), (-0.5, 1.25))
    ]
    expected = tuple(
        extreme(point[axis] for point in points)
        for extreme in (min, max)
        for axis in range(3)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    assert maya_cmds.getAttr(f"{parent}.worldMatrix[0]") == parent_matrix

    (duplicate,) = maya_cmds.duplicate(parent, name="duplicateCtrl")
    (duplicate_shape,) = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)
    assert maya_cmds.getAttr(f"{duplicate_shape}.guideLine") is True
    maya_cmds.setAttr(f"{duplicate_shape}.gl", False)
    assert maya_cmds.getAttr(f"|{parent}|{shape}.guideLine") is True
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)

    path = tmp_path / "deformable_cube.ma"
    maya_cmds.file(rename=str(path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(str(path), open=True, force=True)
    assert _local_bounds(maya_om, f"|{parent}|{shape}") == pytest.approx(
        expected
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)
    assert maya_cmds.getAttr(f"|{parent}|{shape}.guideLine") is True
    assert maya_cmds.getAttr(f"{duplicate_shape}.guideLine") is False


@pytest.mark.parametrize(
    "node_type",
    (
        _DEFORMABLE_CUBE_TYPE,
        _DEFORMABLE_FILLED_CUBE_TYPE,
        _DEFORMABLE_SIMPLE_FILLED_CUBE_TYPE,
    ),
    ids=("line", "filled", "simple"),
)
def test_deformable_cube_connected_matrix_follows_time_and_disconnects(
    maya_cmds, maya_om, new_scene, node_type
):
    """接続中は現在値を読み、切断後は保持値を使って形状を更新する。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(node_type)
    driver = maya_cmds.createNode("transform")
    maya_cmds.setKeyframe(driver, attribute="scaleX", time=1, value=1)
    maya_cmds.setKeyframe(driver, attribute="scaleX", time=12, value=5)
    source, destination = f"{driver}.matrix", f"{shape}.deformMatrix"
    maya_cmds.connectAttr(source, destination)
    guide_settings = (
        (False, True, False) if node_type == _DEFORMABLE_CUBE_TYPE else (None,)
    )
    for frame, half_width in ((1, 0.5), (12, 2.5), (1, 0.5), (12, 2.5)):
        maya_cmds.currentTime(frame)
        for enabled in guide_settings:
            if enabled is not None:
                maya_cmds.setAttr(f"{shape}.guideLine", enabled)
            assert _local_bounds(maya_om, shape) == pytest.approx(
                (-half_width, -0.5, -0.5, half_width, 0.5, 0.5)
            )
    maya_cmds.disconnectAttr(source, destination)
    maya_cmds.currentTime(1)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-2.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    )
    maya_cmds.setAttr(destination, *list(maya_om.MMatrix()), type="matrix")
    assert _local_bounds(maya_om, shape) == _CUBE_BOUNDS


def test_focus_shape_public_type_and_static_attributes(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShpL_FocusBoundingBox(
            name="control", shape_name="focusShape"
        )
    )
    bd_nodes.create.bdCtrlShpL_Cube(parent=transform, name="cubeShape")
    mod.do_it_dag()

    assert maya_om.MNodeClass(_FOCUS_BOX_TYPE).typeId.id() == 0x00142721
    assert type(shape) is bdu.node_types.BdCtrlShpLFocusBoundingBox
    assert bdu.node_types.resolve(_FOCUS_BOX_TYPE) is type(shape)
    existing = bd_nodes.existing.bdCtrlShpL_FocusBoundingBox(shape.full_path)
    assert existing.m_obj == shape.m_obj
    assert existing.visibility.get() is True
    assert existing.showShape.get() is False
    for name in ("transformMatrix", "tm"):
        assert not maya_cmds.attributeQuery(
            name, node=shape.full_path, exists=True
        )
        assert not hasattr(type(existing), name)

    attrs: list[tuple[str, str, str, bool | int | float]] = [
        ("showShape", "ss", "bool", False),
        ("axis1", "a1", "enum", 0),
        ("axis2", "a2", "enum", 2),
    ]
    half_unit = maya_om.MDistance.internalToUI(0.5)
    attrs.extend(
        (
            f"offset{axis}{side}",
            f"o{axis}{side.lower()}",
            "doubleLinear",
            half_unit,
        )
        for axis in ("1", "2", "3")
        for side in ("P", "N")
    )
    locator = maya_cmds.createNode("locator")
    custom_names = {name for name, *_ in attrs}
    assert (
        set(maya_cmds.listAttr(shape.full_path))
        - set(maya_cmds.listAttr(locator))
        == custom_names
    )
    assert [
        name
        for name in maya_cmds.listAttr(shape.full_path, channelBox=True)
        if name in custom_names
    ] == [name for name, *_ in attrs]
    node_fn = maya_om.MFnDependencyNode(shape.m_obj)
    for name, short, kind, default in attrs:
        plug = f"{shape.full_path}.{name}"
        assert (
            maya_cmds.attributeQuery(
                name, node=shape.full_path, shortName=True
            )
            == short
        )
        assert maya_cmds.getAttr(plug, type=True) == kind
        if kind == "enum":
            enum = maya_om.MFnEnumAttribute(node_fn.attribute(name))
            assert [enum.fieldName(value) for value in range(6)] == [
                "+X",
                "-X",
                "+Y",
                "-Y",
                "+Z",
                "-Z",
            ]
        assert maya_cmds.getAttr(
            f"{shape.full_path}.{short}"
        ) == pytest.approx(default)
        assert not maya_cmds.getAttr(plug, keyable=True)
        assert maya_cmds.getAttr(plug, channelBox=True)
        assert not maya_cmds.attributeQuery(
            name, node=shape.full_path, connectable=True
        )
        assert maya_cmds.attributeQuery(
            name, node=shape.full_path, storable=True
        )


def test_focus_shape_static_bounds_survive_scene_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    (focus,) = maya_cmds.ls(focus, long=True)
    expected = (-0.5, -0.5, -2.25, 0.5, 0.5, 0.5)
    maya_cmds.setAttr(f"{focus}.a1", 5)
    maya_cmds.setAttr(f"{focus}.o1p", maya_om.MDistance.internalToUI(2.25))
    maya_cmds.setAttr(f"{focus}.showShape", True)
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)

    scene_path = tmp_path / "focus_static.ma"
    maya_cmds.file(rename=str(scene_path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(new=True, force=True)
    maya_cmds.file(str(scene_path), open=True, force=True)
    assert maya_cmds.getAttr(f"{focus}.showShape")
    assert maya_cmds.getAttr(f"{focus}.axis1") == 5
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)


def test_focus_shape_frames_follow_keyed_parent_at_current_time(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    to_ui = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{focus}.offset1N", to_ui(-1.25))
    maya_cmds.setAttr(f"{focus}.offset1P", to_ui(2.25))
    original = _local_bounds(maya_om, focus)
    maya_cmds.createNode("bdCtrlShpL_Cube", parent=ctrl)
    frames_and_offsets = ((1, 3.0), (10, 13.0))
    for frame, offset in frames_and_offsets:
        maya_cmds.setKeyframe(
            ctrl,
            attribute="translateX",
            time=frame,
            value=to_ui(offset),
        )
    maya_cmds.select(ctrl)

    for visible in (False, True):
        maya_cmds.setAttr(f"{focus}.showShape", visible)
        for frame, offset in (*frames_and_offsets, *frames_and_offsets):
            maya_cmds.currentTime(frame)
            assert _framed_x(maya_cmds, maya_om) == pytest.approx(
                offset + 1.75
            )
            assert _local_bounds(maya_om, focus) == pytest.approx(original)


def test_focus_shape_hidden_edits_update_framing_through_undo_redo(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    maya_cmds.createNode("bdCtrlShpL_Cube", parent=ctrl)
    maya_cmds.select(ctrl)
    assert maya_cmds.getAttr(f"{focus}.showShape") is False

    def assert_bounds_and_framing(bounds, center_x):
        assert _local_bounds(maya_om, focus) == pytest.approx(bounds)
        recording = maya_cmds.undoInfo(query=True, state=True)
        maya_cmds.undoInfo(stateWithoutFlush=False)
        try:
            assert _framed_x(maya_cmds, maya_om) == pytest.approx(center_x)
        finally:
            maya_cmds.undoInfo(stateWithoutFlush=recording)

    assert_bounds_and_framing(_CUBE_BOUNDS, 0.0)
    maya_cmds.setAttr(
        f"{focus}.offset1P",
        maya_om.MDistance.internalToUI(3.5),
    )
    adjusted = (-0.5, -0.5, -0.5, 3.5, 0.5, 0.5)
    assert_bounds_and_framing(adjusted, 1.5)
    maya_cmds.undo()
    assert_bounds_and_framing(_CUBE_BOUNDS, 0.0)
    maya_cmds.redo()
    assert_bounds_and_framing(adjusted, 1.5)

    maya_cmds.setAttr(f"{focus}.axis1", 1)
    flipped = (-3.5, -0.5, -0.5, 0.5, 0.5, 0.5)
    assert_bounds_and_framing(flipped, -1.5)
    maya_cmds.undo()
    assert_bounds_and_framing(adjusted, 1.5)
    maya_cmds.redo()
    assert_bounds_and_framing(flipped, -1.5)


@pytest.mark.parametrize(
    ("first", "second", "flat", "expected"),
    [
        pytest.param(
            0,
            2,
            (7.0, 0.0, -1.25, 9.0, 0.0, 2.75),
            (7.0, 2.0, -1.25, 9.0, 5.0, 2.75),
            id="xy",
        ),
        pytest.param(
            3,
            2,
            (-2.75, -9.0, 0.0, 1.25, -7.0, 0.0),
            (-2.75, -9.0, 2.0, 1.25, -7.0, 5.0),
            id="minus-y-same-axis",
        ),
    ],
)
def test_focus_shape_bounds_stay_independent_of_preview_and_sibling(
    maya_cmds, maya_om, new_scene, first, second, flat, expected
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    body = maya_cmds.createNode("bdCtrlShpL_Cube", parent=ctrl)

    assert _local_bounds(maya_om, focus) == pytest.approx(_CUBE_BOUNDS)
    to_ui = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{focus}.axis1", first)
    maya_cmds.setAttr(f"{focus}.axis2", second)
    distances = {
        "offset1P": 7.0,
        "offset1N": -9.0,
        "offset2P": 0.0,
        "offset2N": 0.0,
        "offset3P": 2.75,
        "offset3N": 1.25,
    }
    for attr, value in distances.items():
        maya_cmds.setAttr(f"{focus}.{attr}", to_ui(value))
    assert _local_bounds(maya_om, focus) == pytest.approx(flat)

    distances["offset2N"] = -2.0
    distances["offset2P"] = 5.0
    for attr in ("offset2N", "offset2P"):
        maya_cmds.setAttr(f"{focus}.{attr}", to_ui(distances[attr]))
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)
    maya_cmds.setAttr(f"{focus}.showShape", True)
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)
    assert _local_bounds(maya_om, body) == pytest.approx(_CUBE_BOUNDS)

    maya_cmds.setAttr(f"{body}.axis1", first)
    maya_cmds.setAttr(f"{body}.axis2", second)
    for attr, value in distances.items():
        maya_cmds.setAttr(f"{body}.{attr}", to_ui(value))
    assert _local_bounds(maya_om, body) == pytest.approx(expected)

    (duplicate,) = maya_cmds.duplicate(ctrl, name="copy")
    duplicated_focus, _ = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert _local_bounds(maya_om, duplicated_focus) == pytest.approx(expected)
    assert maya_cmds.getAttr(f"{duplicated_focus}.showShape")


def test_focus_shape_rejects_incoming_connections_and_keys(
    maya_cmds, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE)
    source = maya_cmds.createNode("network")
    for attribute, kind in (
        ("showShape", "bool"),
        ("offset1N", "doubleLinear"),
    ):
        maya_cmds.addAttr(source, longName=attribute, attributeType=kind)
        destination = f"{focus}.{attribute}"
        with pytest.raises(RuntimeError):
            maya_cmds.connectAttr(f"{source}.{attribute}", destination)
        assert not maya_cmds.connectionInfo(destination, isDestination=True)
        assert maya_cmds.setKeyframe(focus, attribute=attribute, time=1) == 0
        assert (
            maya_cmds.keyframe(destination, query=True, keyframeCount=True)
            == 0
        )


def test_fixed_shape_channel_box_and_focus_override_defaults(
    maya_cmds, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    cube = maya_cmds.createNode("bdCtrlShpL_Cube")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE)
    locator = maya_cmds.createNode("locator")

    for attribute in ("localPosition", "localScale"):
        for axis in "XYZ":
            name = f"{attribute}{axis}"
            for shape in (cube, focus):
                plug = f"{shape}.{name}"
                assert not maya_cmds.getAttr(plug, channelBox=True)
                assert not maya_cmds.getAttr(plug, keyable=True)
            assert maya_cmds.getAttr(f"{locator}.{name}", channelBox=True)

    focus_override = f"{focus}.overrideEnabled"
    assert maya_cmds.getAttr(focus_override, lock=True)
    with pytest.raises(RuntimeError):
        maya_cmds.setAttr(focus_override, True)
    assert not maya_cmds.getAttr(focus_override)

    for shape in (cube, locator):
        assert not maya_cmds.getAttr(f"{shape}.overrideEnabled", lock=True)


def test_focus_shape_frames_first_visible_sibling(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    body = maya_cmds.createNode("bdCtrlShpL_Cube", parent=ctrl)
    to_ui = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{ctrl}.translateX", to_ui(3.0))
    maya_cmds.setAttr(f"{focus}.offset1N", to_ui(-9.5))
    maya_cmds.setAttr(f"{focus}.offset1P", to_ui(10.5))
    maya_cmds.select(ctrl)

    assert _framed_x(maya_cmds, maya_om) == pytest.approx(13.0)
    maya_cmds.reorder(body, front=True)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(3.0)
    maya_cmds.reorder(focus, front=True)
    maya_cmds.setAttr(f"{focus}.visibility", False)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(3.0)
    maya_cmds.setAttr(f"{focus}.visibility", True)
    maya_cmds.setAttr(f"{focus}.showShape", True)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(13.0)

    maya_cmds.setAttr(f"{focus}.showShape", False)
    maya_cmds.setAttr(f"{focus}.overrideVisibility", False)
    maya_cmds.setAttr(f"{focus}.overrideEnabled", lock=False)
    maya_cmds.setAttr(f"{focus}.overrideEnabled", True)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(13.0)


@pytest.mark.parametrize(
    ("extension", "file_type"),
    (("ma", "mayaAscii"), ("mb", "mayaBinary")),
)
def test_registered_nodes_round_trip(
    maya_cmds,
    maya_om,
    new_scene,
    tmp_path,
    extension,
    file_type,
):
    plugin_name = _load_bd_util_nodes(maya_cmds)
    node_types = maya_cmds.pluginInfo(plugin_name, query=True, dependNode=True)
    expected_nodes = {}
    for index, node_type in enumerate(node_types):
        node_name = maya_cmds.createNode(
            node_type, name=f"bd_round_trip_{index:03d}"
        )
        expected_nodes[node_name] = (
            node_type,
            maya_om.MNodeClass(node_type).typeId.id(),
        )

    scene_path = tmp_path / f"bd_util_nodes.{extension}"
    maya_cmds.file(rename=str(scene_path))
    maya_cmds.file(save=True, type=file_type, force=True)
    maya_cmds.file(new=True, force=True)
    maya_cmds.file(str(scene_path), open=True, force=True)

    for node_name, (node_type, type_id) in expected_nodes.items():
        assert maya_cmds.nodeType(node_name) == node_type

        selection = maya_om.MSelectionList()
        selection.add(node_name)
        node_fn = maya_om.MFnDependencyNode(selection.getDependNode(0))
        assert node_fn.typeId.id() == type_id
