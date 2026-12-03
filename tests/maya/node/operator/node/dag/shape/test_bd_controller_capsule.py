"""Capsuleの横径由来の半球、専用基準空間、付属形状の契約を検証する。"""

from __future__ import annotations

import math

import pytest

import bd_util as bdu

from test_bd_controller_attachment_contract import _controller, _union_bounds
from test_bd_controller_base_space import _set_base_space
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

MAIN_LIMITS = (
    (-0.5, 0.5),
    (-2, 2),
    (1, 4),
    (3, 1),
    (0.2, 0.7),
    (0.2, 0.2),
    (1e-8, 2e-8),
    (-0.8, 0.15),
)
TRANSVERSE_CASES = (
    ((-1, 1), (-1, 1)),
    ((-0.2, 0.8), (-0.1, 0.4)),
    ((0, 0), (-1, 1)),
    ((1, -1), (0.8, -0.2)),
    ((0, 0), (0, 0)),
)


def _limits(main, swapped, *, shifted=False):
    limits = [(-0.5, 0.5)] * 3
    if shifted:
        limits = [(-1.3, 0.7), (1, 2), (-2, -0.5)]
    limits[int(swapped)] = main
    return tuple(limits)


def _cap_radius(limits, swapped):
    return (
        sum(
            abs(plus - minus)
            for axis, (minus, plus) in enumerate(limits)
            if axis != int(swapped)
        )
        / 4
    )


def _capsule_bounds(limits, swapped):
    result = [min(pair) for pair in limits] + [max(pair) for pair in limits]
    radius = _cap_radius(limits, swapped)
    result[int(swapped)] -= radius
    result[int(swapped) + 3] += radius
    return tuple(result)


def _smooth_support_bounds(maya_om, limits, swapped, angles, main_scale=1):
    matrix = maya_om.MEulerRotation(
        *(math.radians(angle) for angle in angles)
    ).asMatrix()
    center = maya_om.MPoint(*(sum(pair) / 2 for pair in limits)) * matrix
    axes = [
        maya_om.MVector(*(int(axis == component) for component in range(3)))
        * matrix
        for axis in range(3)
    ]
    main = int(swapped)
    length = abs(limits[main][1] - limits[main][0])
    cylinder_half = length / 2 * abs(main_scale)
    radii = [abs(plus - minus) / 2 for minus, plus in limits]
    radii[main] = _cap_radius(limits, swapped) * abs(main_scale)
    support = tuple(
        cylinder_half * abs(axes[main][world_axis])
        + math.sqrt(
            sum(
                (radii[axis] * axes[axis][world_axis]) ** 2
                for axis in range(3)
            )
        )
        for world_axis in range(3)
    )
    return tuple(center[axis] - support[axis] for axis in range(3)) + tuple(
        center[axis] + support[axis] for axis in range(3)
    )


def _endpoint_scaled_support_bounds(
    maya_om, limits, swapped, angles, minus_scales, plus_scales
):
    matrix = maya_om.MEulerRotation(
        *(math.radians(angle) for angle in angles)
    ).asMatrix()
    main = int(swapped)
    transverse = (1 - main, 2)
    axes = [
        maya_om.MVector(*(int(axis == component) for component in range(3)))
        * matrix
        for axis in range(3)
    ]
    center = [sum(pair) / 2 for pair in limits]
    direction = 1 if limits[main][1] >= limits[main][0] else -1

    def support(world_axis, sign):
        values = []
        for endpoint, outward, scales in (
            (limits[main][0], -direction, minus_scales),
            (limits[main][1], direction, plus_scales),
        ):
            radii = [
                abs(limits[axis][1] - limits[axis][0]) / 2 * abs(scale)
                for axis, scale in zip(transverse, scales)
            ]
            axial = sum(radii) / 2
            point = maya_om.MPoint(*center)
            point[main] = endpoint
            point = point * matrix
            along = sign * axes[main][world_axis] * outward * axial
            across = sum(
                (radius * axes[axis][world_axis]) ** 2
                for axis, radius in zip(transverse, radii)
            )
            values.append(
                sign * point[world_axis]
                + math.sqrt(across + max(along, 0) ** 2)
            )
        return max(values)

    return tuple(-support(axis, -1) for axis in range(3)) + tuple(
        support(axis, 1) for axis in range(3)
    )


@pytest.mark.parametrize("main", MAIN_LIMITS)
@pytest.mark.parametrize("swapped", (False, True))
@pytest.mark.parametrize("filled", (False, True))
def test_capsule_endpoints_are_cap_centers_and_transverse_limits_are_preserved(
    maya_cmds, maya_om, new_scene, main, swapped, filled
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsuleEndpoints",
        "Capsule",
        axisSwap=swapped,
        fill=filled,
    )
    limits = _limits(main, swapped, shifted=True)
    _set_base_space(maya_cmds, shape, limits)
    assert _bounds(maya_om, shape) == pytest.approx(
        _capsule_bounds(limits, swapped), abs=1e-9
    )


@pytest.mark.parametrize(
    "main", ((-2, 2), (4, 1), (-0.5, 0.5), (0.2, 0.6), (0.2, 0.2))
)
@pytest.mark.parametrize("swapped", (False, True))
@pytest.mark.parametrize("angles", ((17, -29, 37), (0, 0, 45), (63, 21, -32)))
def test_capsule_rotated_support_keeps_mean_cap_radius_and_only_stretches_the_cylinder(
    maya_cmds, maya_om, new_scene, main, swapped, angles
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsuleSupport",
        "Capsule",
        axisSwap=swapped,
        fill=True,
    )
    limits = list(_limits(main, swapped))
    limits[1 - int(swapped)] = (-0.7, 0.7)
    limits[2] = (-0.35, 0.35)
    _set_base_space(maya_cmds, shape, limits)
    maya_cmds.setAttr(f"{shape}.shapeRotate", *angles)
    expected = _smooth_support_bounds(maya_om, limits, swapped, angles)
    # 滑らかな形状の支持関数と比較し、離散メッシュの弦による僅かな内側の誤差を許す。
    assert _bounds(maya_om, shape) == pytest.approx(expected, abs=0.006)


@pytest.mark.parametrize("main", ((-2, 2), (0.2, 0.6), (3, 1)))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_face_scales_apply_after_caps_and_cylinder_are_constructed(
    maya_cmds, maya_om, new_scene, main, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsulePostCage",
        "Capsule",
        axisSwap=swapped,
        fill=True,
    )
    limits = _limits(main, swapped)
    _set_base_space(maya_cmds, shape, limits)
    normal, component = ("1", "2") if swapped else ("2", "1")
    for side in ("N", "P"):
        maya_cmds.setAttr(
            f"{shape}.faceScale{normal}{side}{component}",
            1.6,
        )
    angles = (17, -29, 37)
    maya_cmds.setAttr(f"{shape}.shapeRotate", *angles)
    expected = _smooth_support_bounds(
        maya_om, limits, swapped, angles, main_scale=1.6
    )
    assert _bounds(maya_om, shape) == pytest.approx(expected, abs=0.008)


@pytest.mark.parametrize("transverse", TRANSVERSE_CASES)
@pytest.mark.parametrize("main", ((-1, 2), (0.2, 0.2)))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_transverse_spans_define_cap_radius_and_zero_core_ellipsoid(
    maya_cmds, maya_om, new_scene, transverse, main, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds, "capsuleMeanRadius", "Capsule", axisSwap=swapped
    )
    limits = list(_limits(main, swapped))
    limits[1 - int(swapped)], limits[2] = transverse
    _set_base_space(maya_cmds, shape, limits)
    for filled in (False, True):
        maya_cmds.setAttr(f"{shape}.fill", filled)
        assert _bounds(maya_om, shape) == pytest.approx(
            _capsule_bounds(limits, swapped), abs=1e-9
        )
    angles = (17, -29, 37)
    maya_cmds.setAttr(f"{shape}.shapeRotate", *angles)
    expected = _smooth_support_bounds(maya_om, limits, swapped, angles)
    assert _bounds(maya_om, shape) == pytest.approx(expected, abs=0.008)


@pytest.mark.parametrize("length", (0, 1e-8, -1e-8, 0.02))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_tiny_core_keeps_endpoint_weights_and_converges_to_the_matching_zero_core(
    maya_cmds, maya_om, new_scene, length, swapped
):
    _load_bd_util_nodes(maya_cmds)
    options = dict(axisSwap=swapped, fill=True)
    actual = _controller(maya_cmds, "tinyCapsuleCage", "Capsule", **options)
    zero_core = _controller(maya_cmds, "zeroCapsuleCage", "Capsule", **options)
    _set_base_space(
        maya_cmds, actual, _limits((-length / 2, length / 2), swapped)
    )
    _set_base_space(maya_cmds, zero_core, _limits((0, 0), swapped))
    normal, component = ("2", "1") if swapped else ("1", "2")
    maya_cmds.setAttr(f"{actual}.faceScale{normal}P{component}", 2)
    reference_side = "N" if length < 0 else "P"
    maya_cmds.setAttr(
        f"{zero_core}.faceScale{normal}{reference_side}{component}",
        2,
    )
    box = _bounds(maya_om, actual)
    assert all(math.isfinite(value) and abs(value) <= 1.02 for value in box)
    # 反転側では端別半径と面倍率も交換したL0を使い、同じ完成表面への連続性を確認する。
    zero_box = _bounds(maya_om, zero_core)
    assert box == pytest.approx(zero_box, abs=1e-8 + 2 * abs(length))


@pytest.mark.parametrize("swapped", (False, True))
@pytest.mark.parametrize("main", ((-0.2, 2), (1, -1), (0.2, 0.2)))
@pytest.mark.parametrize(
    "minus_scales,plus_scales",
    (
        ((1, 1), (1, 1)),
        ((2, 0.5), (1, 1)),
        ((1, 1), (0.4, 1.6)),
        ((-2, -0.5), (-0.4, -1.6)),
        ((0, 0), (1, 1)),
        ((1, 1), (0, 0)),
    ),
)
def test_capsule_main_face_scales_define_only_their_own_axial_cap_radius(
    maya_cmds, maya_om, new_scene, swapped, main, minus_scales, plus_scales
):
    _load_bd_util_nodes(maya_cmds)
    axis = int(swapped)
    shape = _controller(
        maya_cmds,
        "separateCapsuleCaps",
        "Capsule",
        axisSwap=swapped,
        fill=True,
    )
    limits = list(_limits(main, swapped))
    limits[1 - axis] = (-0.7, 0.7)
    limits[2] = (-0.3, 0.3)
    _set_base_space(maya_cmds, shape, limits)
    for side, scales in (("N", minus_scales), ("P", plus_scales)):
        for component, scale in zip((1 - axis, 2), scales):
            maya_cmds.setAttr(
                f"{shape}.faceScale{axis + 1}{side}{component + 1}",
                scale,
            )
    rear_radius = (0.7 * abs(minus_scales[0]) + 0.3 * abs(minus_scales[1])) / 2
    front_radius = (0.7 * abs(plus_scales[0]) + 0.3 * abs(plus_scales[1])) / 2
    minus, plus = main
    sign = 1 if plus >= minus else -1
    ends = (minus - sign * rear_radius, plus + sign * front_radius)
    box = _bounds(maya_om, shape)
    assert all(math.isfinite(value) for value in box)
    assert (box[axis], box[axis + 3]) == pytest.approx(
        (min(ends), max(ends)), abs=1e-9
    )


@pytest.mark.parametrize("swapped", (False, True))
@pytest.mark.parametrize("main", ((-1, 2), (2, -1), (0.2, 0.2)))
@pytest.mark.parametrize(
    "minus_scales,plus_scales",
    (
        ((2, 0.5), (1, 1)),
        ((1, 1), (0.4, 1.6)),
        ((-1.6, -0.6), (0.8, -1.4)),
        ((0, 0), (1, 1)),
        ((1.3, 0.7), (1.3, 0.7)),
    ),
)
def test_capsule_caps_keep_constant_endpoint_scales_in_rotated_bounds(
    maya_cmds, maya_om, new_scene, swapped, main, minus_scales, plus_scales
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsuleEndpointWeights",
        "Capsule",
        axisSwap=swapped,
        fill=True,
    )
    axis = int(swapped)
    limits = list(_limits(main, swapped))
    limits[1 - axis], limits[2] = (-0.4, 1), (-0.5, 0.1)
    _set_base_space(maya_cmds, shape, limits)
    for side, scales in (("N", minus_scales), ("P", plus_scales)):
        for component, scale in zip((1 - axis, 2), scales):
            maya_cmds.setAttr(
                f"{shape}.faceScale{axis + 1}{side}{component + 1}",
                scale,
            )
    angles = (17, -29, 37)
    maya_cmds.setAttr(f"{shape}.shapeRotate", *angles)
    expected = _endpoint_scaled_support_bounds(
        maya_om, limits, swapped, angles, minus_scales, plus_scales
    )
    assert _bounds(maya_om, shape) == pytest.approx(expected, abs=0.008)


@pytest.mark.parametrize("wide", (False, True))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_coincident_junctions_preserve_template_and_wide_bounds(
    maya_cmds, maya_om, new_scene, wide, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "coincidentCapsuleJunctions",
        "Capsule",
        axisSwap=swapped,
        wide=wide,
        wideWidth=0.08,
    )
    limits = list(_limits((0.2, 0.2), swapped))
    limits[1 - int(swapped)] = (-0.7, 0.7)
    limits[2] = (-0.35, 0.35)
    _set_base_space(maya_cmds, shape, limits)
    for filled in (False, True):
        maya_cmds.setAttr(f"{shape}.fill", filled)
        maya_cmds.setAttr(f"{shape}.templateLine", False)
        maya_cmds.setAttr(f"{shape}.templateFill", False)
        baseline = _bounds(maya_om, shape)
        assert all(math.isfinite(value) for value in baseline)
        maya_cmds.setAttr(f"{shape}.templateLine", True)
        maya_cmds.setAttr(f"{shape}.templateFill", True)
        for rate in (0, 0.35, 1):
            maya_cmds.setAttr(f"{shape}.templateLineRate", rate)
            for invert in (False, True):
                maya_cmds.setAttr(f"{shape}.templateLineInvert", invert)
                assert _bounds(maya_om, shape) == pytest.approx(
                    baseline, abs=1e-9
                )


@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_zero_transverse_radius_keeps_its_axis_with_wide_enabled(
    maya_cmds, maya_om, new_scene, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "collapsedWideCapsule",
        "Capsule",
        axisSwap=swapped,
        wide=True,
        wideWidth=0.2,
    )
    limits = [(0, 0)] * 3
    limits[int(swapped)] = (-1, 2)
    _set_base_space(maya_cmds, shape, limits)
    for filled in (False, True):
        maya_cmds.setAttr(f"{shape}.fill", filled)
        assert _bounds(maya_om, shape) == pytest.approx(
            _capsule_bounds(limits, swapped), abs=1e-9
        )


@pytest.mark.parametrize(
    "placement,primary,other",
    (
        (0, 1.7, 0.6),
        (2, 0, 0),
        (1, 1.7, 0.6),
        (1, 0, 0.6),
        (1, 1.7, 0),
        (1, -1.2, -0.8),
    ),
)
@pytest.mark.parametrize("swapped", (False, True))
@pytest.mark.parametrize("main", ((-1, 2), (2, -1)))
def test_capsule_parts_use_only_the_two_tips_and_keep_at_ends_size_rules(
    maya_cmds, maya_om, new_scene, placement, primary, other, swapped, main
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsuleTipParts",
        "Capsule",
        axisSwap=swapped,
        part=True,
        partShape=6,
        partType=placement,
        partOffset=2,
        partWidthScale=20,
        partHeightScale=30,
        partPrimarySize=primary,
        partOtherSize=other,
    )
    limits = _limits(main, swapped)
    _set_base_space(maya_cmds, shape, limits)
    axis = int(swapped)
    direction = 1 if main[1] >= main[0] else -1
    radius = _cap_radius(limits, swapped)
    boxes = [_capsule_bounds(limits, swapped)]
    sites = (
        (main[1] + direction * radius, direction, primary),
        (main[0] - direction * radius, -direction, other),
    )
    if placement != 1:
        sites = ((main[1] + direction * radius, direction, 1),)
    for endpoint, sign, scale in sites:
        if scale == 0:
            continue
        center = [0, 0, 0]
        center[axis] = endpoint + sign * 2
        half = [1.5 * abs(scale), 1.5 * abs(scale), abs(scale)]
        half[axis] = 0.05 * abs(scale)
        boxes.append(
            tuple(center[i] - half[i] for i in range(3))
            + tuple(center[i] + half[i] for i in range(3))
        )
    assert _bounds(maya_om, shape) == pytest.approx(
        _union_bounds(boxes), abs=1e-9
    )


@pytest.mark.parametrize("spans", ((2, 2), (2, 0.5), (0, 2), (-2, 0.5)))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_part_tips_follow_the_mean_transverse_radius(
    maya_cmds, maya_om, new_scene, spans, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsuleMeanRadiusParts",
        "Capsule",
        axisSwap=swapped,
        part=True,
        partShape=6,
        partType=1,
        partOffset=2,
        partPrimarySize=1.7,
        partOtherSize=0.6,
    )
    limits = list(_limits((-1, 2), swapped))
    limits[1 - int(swapped)] = (-spans[0] / 2, spans[0] / 2)
    limits[2] = (-spans[1] / 2, spans[1] / 2)
    _set_base_space(maya_cmds, shape, limits)
    radius = _cap_radius(limits, swapped)
    expected = list(_capsule_bounds(limits, swapped))
    axis = int(swapped)
    expected[axis] = -1 - radius - 2 - 0.03
    expected[axis + 3] = 2 + radius + 2 + 0.085
    for other_axis in range(3):
        if other_axis != axis:
            expected[other_axis] = min(expected[other_axis], -0.085)
            expected[other_axis + 3] = max(expected[other_axis + 3], 0.085)
    assert _bounds(maya_om, shape) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("part", range(11))
@pytest.mark.parametrize("wide", (False, True))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_generates_all_part_profiles_and_restores_the_wide_body(
    maya_cmds, maya_om, new_scene, part, wide, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsulePartKinds",
        "Capsule",
        axisSwap=swapped,
        wide=wide,
        wideWidth=0.08,
        partShape=part,
        partType=1,
        partOffset=2.5,
        partSize=1.3,
        partLengthScale=1.7,
        partWidthScale=1.8,
        partHeightScale=0.7,
    )
    _set_base_space(maya_cmds, shape, _limits((-1, 2), swapped))
    for filled in (False, True):
        maya_cmds.setAttr(f"{shape}.fill", filled)
        maya_cmds.setAttr(f"{shape}.part", False)
        body = _bounds(maya_om, shape)
        maya_cmds.setAttr(f"{shape}.part", True)
        decorated = _bounds(maya_om, shape)
        assert decorated != pytest.approx(body)
        assert all(math.isfinite(value) for value in decorated)
        for attribute in (
            "guideLine",
            "guideLineTemplate",
            "partTemplate",
            "templateLine",
            "templateFill",
        ):
            maya_cmds.setAttr(f"{shape}.{attribute}", True)
            assert _bounds(maya_om, shape) == pytest.approx(
                decorated, abs=1e-9
            )
        for attribute in (
            "guideLine",
            "guideLineTemplate",
            "partTemplate",
            "templateLine",
            "templateFill",
        ):
            maya_cmds.setAttr(f"{shape}.{attribute}", False)
        maya_cmds.setAttr(f"{shape}.part", False)
        assert _bounds(maya_om, shape) == pytest.approx(body, abs=1e-9)


@pytest.mark.parametrize("fin_type", (0, 1))
@pytest.mark.parametrize("wide", (False, True))
@pytest.mark.parametrize("swapped", (False, True))
def test_capsule_fin_is_independent_and_zero_height_restores_the_body(
    maya_cmds, maya_om, new_scene, fin_type, wide, swapped
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "capsuleFin",
        "Capsule",
        axisSwap=swapped,
        wide=wide,
        fill=True,
        finType=fin_type,
        finHeight=1.3,
        finWidthScale=1.4,
    )
    _set_base_space(maya_cmds, shape, _limits((-1, 2), swapped))
    body = _bounds(maya_om, shape)
    maya_cmds.setAttr(f"{shape}.fin", True)
    decorated = _bounds(maya_om, shape)
    assert decorated != pytest.approx(body)
    assert all(math.isfinite(value) for value in decorated)
    for axis in range(3):
        assert decorated[axis] <= body[axis] + 1e-9
        assert decorated[axis + 3] >= body[axis + 3] - 1e-9
    for attribute in (
        "guideLine",
        "guideLineTemplate",
        "finTemplate",
    ):
        maya_cmds.setAttr(f"{shape}.{attribute}", True)
        assert _bounds(maya_om, shape) == pytest.approx(decorated, abs=1e-9)
    maya_cmds.setAttr(f"{shape}.finHeight", 0)
    assert _bounds(maya_om, shape) == pytest.approx(body, abs=1e-9)


def test_capsule_mean_cap_radius_respects_scene_distance_units(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    previous = maya_cmds.currentUnit(query=True, linear=True)
    try:
        maya_cmds.currentUnit(linear="mm")
        shape = _controller(
            maya_cmds, "millimeterCapsule", "Capsule", fill=True
        )
        maya_cmds.setAttr(f"{shape}.faceOffset1N", -10)
        maya_cmds.setAttr(f"{shape}.faceOffset1P", 50)
        maya_cmds.setAttr(f"{shape}.shapeRotateZ", 45)
        expected = _smooth_support_bounds(
            maya_om, ((1, 5), (-0.5, 0.5), (-0.5, 0.5)), False, (0, 0, 45)
        )
        assert _bounds(maya_om, shape) == pytest.approx(expected, abs=0.006)
    finally:
        maya_cmds.currentUnit(linear=previous)


def test_capsule_public_enum_direct_edits_history_and_reload_update_the_body(
    maya_cmds, maya_om, new_scene, tmp_path
):
    _load_bd_util_nodes(maya_cmds)
    name = _controller(maya_cmds, "animatedCapsule", "Capsule")
    mod = bdu.ModifierManager()
    node = bdu.Nodes(modifier_manager=mod).existing(name)
    assert node.shape.CAPSULE == 20
    node.shape.set(node.shape.CAPSULE)
    node.faceOffset1P.set(4)
    mod.do_it_dg()
    assert _bounds(maya_om, name) == pytest.approx(
        (-1, -0.5, -0.5, 4.5, 0.5, 0.5), abs=1e-9
    )
    mod.undo_it()
    assert _bounds(maya_om, name) == pytest.approx(
        (-1, -0.5, -0.5, 1, 0.5, 0.5), abs=1e-9
    )
    mod.redo_it()
    values = ((1, 4), (5, 0.3), (10, -1))
    expected = []
    for frame, end in values:
        maya_cmds.setAttr(f"{name}.faceOffset1P", end)
        box = (
            min(-0.5, end) - 0.5,
            -0.5,
            -0.5,
            max(-0.5, end) + 0.5,
            0.5,
            0.5,
        )
        assert _bounds(maya_om, name) == pytest.approx(box, abs=1e-9)
        expected.append(box)
    scene = tmp_path / "capsule.ma"
    maya_cmds.file(rename=str(scene))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(new=True, force=True)
    maya_cmds.file(str(scene), open=True, force=True)
    assert maya_cmds.getAttr(f"{name}.faceOffset1P") == values[-1][1]
    assert _bounds(maya_om, name) == pytest.approx(expected[-1], abs=1e-9)
    for (_, end), box in zip(values, expected):
        maya_cmds.setAttr(f"{name}.faceOffset1P", end)
        assert _bounds(maya_om, name) == pytest.approx(box, abs=1e-9)
