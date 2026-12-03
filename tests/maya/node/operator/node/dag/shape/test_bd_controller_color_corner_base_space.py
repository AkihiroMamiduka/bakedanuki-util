# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_attachment_contract import _controller
from test_bd_controller_base_space import _set_base_space
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

CORNER_LIMITS = (
    ((1.0, 5.0), (-3.0, 3.0), (4.0, 5.0)),
    ((1.0, 1.05), (-2.0, 2.0), (4.0, 4.12)),
    ((-0.05, 0.05), (1.0, 1.15), (2.0, 2.2)),
    ((-0.1, 0.1), (-0.1, 0.1), (-0.1, 0.1)),
    ((3.0, 1.0), (2.0, -2.0), (7.0, 4.0)),
    ((1.0, 1.0), (-2.0, 2.0), (4.0, 5.0)),
    ((1.0, 1.0), (2.0, 2.0), (4.0, 5.0)),
    ((1.0, 1.0), (2.0, 2.0), (3.0, 3.0)),
    ((-5e-13, 5e-13), (-1.0, 1.0), (-0.05, 0.05)),
)


@pytest.mark.parametrize("limits", CORNER_LIMITS)
@pytest.mark.parametrize("wide", (False, True))
@pytest.mark.parametrize("filled", (False, True))
def test_color_corner_markers_and_wide_stay_inside_small_or_degenerate_body(
    maya_cmds, maya_om, new_scene, limits, wide, filled
):
    _load_bd_util_nodes(maya_cmds)
    shape = _controller(
        maya_cmds,
        "clippedCorner",
        "ColorCornerCube",
        fill=filled,
        wide=wide,
        wideWidth=0.3,
    )
    _set_base_space(maya_cmds, shape, limits)
    expected = tuple(min(pair) for pair in limits) + tuple(
        max(pair) for pair in limits
    )
    actual = _bounds(maya_om, shape)
    assert all(math.isfinite(value) for value in actual)
    assert actual == pytest.approx(expected, abs=1e-9)

    # 本体のTemplate化でも、常時表示するCorner面は本体の端に残る。
    maya_cmds.setAttr(f"{shape}.templateLine", True)
    maya_cmds.setAttr(f"{shape}.templateLineRate", 0.37)
    maya_cmds.setAttr(f"{shape}.templateFill", True)
    assert _bounds(maya_om, shape) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("wide", (False, True))
@pytest.mark.parametrize("filled", (False, True))
def test_color_corner_common_transforms_and_animation_keep_the_cube_envelope(
    maya_cmds, maya_om, new_scene, wide, filled
):
    _load_bd_util_nodes(maya_cmds)
    shapes = [
        _controller(
            maya_cmds,
            name,
            preset,
            fill=filled,
            wide=wide,
            wideWidth=0.12,
            size=1.7,
            rootSize=0.8,
        )
        for name, preset in (
            ("transformedCorner", "ColorCornerCube"),
            ("transformedCube", "Cube"),
        )
    ]
    animation = maya_om.MTransformationMatrix()
    animation.setScale((1.1, 0.7, 1.3), maya_om.MSpace.kTransform)
    animation.setShear((0.2, -0.3, 0.15), maya_om.MSpace.kTransform)
    animation.setTranslation(
        maya_om.MVector(2, -3, 4), maya_om.MSpace.kTransform
    )
    for index, shape in enumerate(shapes):
        _set_base_space(maya_cmds, shape, ((3, 1), (-0.05, 0.05), (7, 4)))
        sign = -1 if index == 0 else 1
        maya_cmds.setAttr(f"{shape}.shapeScale", sign * 1.2, 0.7, sign * 1.5)
        maya_cmds.setAttr(f"{shape}.axisScale", sign * 0.8, 1.3, 0.6)
        maya_cmds.setAttr(f"{shape}.axisTranslate", 0.3, -0.2, 0.4)
        maya_cmds.setAttr(f"{shape}.shapeTranslate", -0.7, 0.9, -0.5)
        maya_cmds.setAttr(
            f"{shape}.transformMatrix",
            *list(animation.asMatrix()),
            type="matrix",
        )
    assert _bounds(maya_om, shapes[0]) == pytest.approx(
        _bounds(maya_om, shapes[1]), abs=1e-9
    )


@pytest.mark.parametrize("wide", (False, True))
@pytest.mark.parametrize("fin_type", (0, 1))
def test_color_corner_keeps_fixed_xyz_body_and_fin_placement_after_clipping(
    maya_cmds, maya_om, new_scene, wide, fin_type
):
    _load_bd_util_nodes(maya_cmds)
    options = dict(
        fill=True,
        wide=wide,
        wideWidth=0.12,
        fin=True,
        finType=fin_type,
        finHeight=0.84,
        finWidthScale=0.96,
    )
    corner = _controller(maya_cmds, "cornerFin", "ColorCornerCube", **options)
    reference = _controller(maya_cmds, "cubeFin", "ColorCube", **options)
    for shape in (corner, reference):
        _set_base_space(maya_cmds, shape, ((1, 3), (2, 2.1), (4, 7)))
    for first, second in ((0, 2), (2, 0), (5, 1), (3, 4)):
        for shape in (corner, reference):
            maya_cmds.setAttr(f"{shape}.axis1", first)
            maya_cmds.setAttr(f"{shape}.axis2", second)
        maya_cmds.setAttr(f"{corner}.shapeRotate", 17, -29, 43)
        maya_cmds.setAttr(f"{corner}.axisRotate", -31, 13, 23)
        assert _bounds(maya_om, corner) == pytest.approx(
            _bounds(maya_om, reference), abs=1e-9
        )
