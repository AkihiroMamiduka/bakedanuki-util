[CmdletBinding()]
param(
    [ValidateSet("2025", "2026", "2027")]
    [string]$MayaVersion = "2025",
    [switch]$IncludeControllerShape
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$mayapy = "C:\Program Files\Autodesk\Maya$MayaVersion\bin\mayapy.exe"
$pytestTarget = Join-Path $repoRoot ".test"
$pythonPath = Join-Path (
    $repoRoot
) "bakedanuki\bakedanuki-util\python"
$pluginPath = Join-Path (
    $repoRoot
) "bakedanuki\bakedanuki-util\plug-ins\maya$MayaVersion\bdUtilNodes.mll"

if (-not (Test-Path -LiteralPath $mayapy)) {
    throw "Maya $MayaVersion mayapy was not found at $mayapy."
}
if (-not (Test-Path -LiteralPath $pluginPath)) {
    throw "Build the native plug-in first: $pluginPath"
}
if (-not (Test-Path -LiteralPath (Join-Path $pytestTarget "pytest"))) {
    throw (
        "pytest was not found at $pytestTarget. Install it with the " +
        "setup-test command documented in AGENTS.md."
    )
}

$env:PYTHONPATH = "$pytestTarget;$pythonPath"
$env:BD_UTIL_NODES_PLUGIN_PATH = $pluginPath

$controllerShapeArgument = if ($IncludeControllerShape) {
    "--include-controller-shape"
}
else {
    # 定型のfile列挙を、利用者による個別テストの明示指定として扱わない。
    "--exclude-controller-shape"
}

& $mayapy -m pytest `
    $controllerShapeArgument `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_plugin.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_shp_l_cube.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_ctrl_shp_l_simple_cube.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_shp_l_cube_fin.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_shp_l_cube_part.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_shp_l_cube_wide.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_shp_l_cube_adjustments.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_shp_l_cube_offset_line.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_shape.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_static_contract.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_arc_contract.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_attachment_contract.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_part_size_scale.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_part_extension.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_capsule.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_base_space.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_base_space_arc.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_base_space_degenerate.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_arrow_base_space.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_arrow_shapes.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_arrow_family.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_fin_axis.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_custom_bounds.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_color_corner_base_space.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_base_space_face_scale.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_cage_geometry.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_cage_straight_edges.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_cage_attachments.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_cage_wide.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_wide_base_space.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dag\shape\test_bd_controller_shape_options.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_delete_with_owner.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_double_linear.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_add.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_divide.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_multiply.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_subtract.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_add.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_divide.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_multiply.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_subtract.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_power.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_power.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_lerp.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_lerp.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_clamp.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_clamp.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_map_range.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_map_range.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_abs.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_abs.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_negate.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_negate.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_condition.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_condition_compose.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_double_angle.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_quat_multiply_multi.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_quat_bend_twist.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_bend_twist_falloff_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_multi_bend_twist_falloff_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_multi_orientation_falloff_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_multi_orientation_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_multi_position_falloff_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_multi_position_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_pose_blend.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_orientation_falloff_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_position_falloff_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_position_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_rbf_orientation_weight.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_average.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_weighted_average.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_min_max.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_min_max.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_weighted_sum.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_weighted_sum.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl3_value.py") `
    (Join-Path $repoRoot "tests\maya\node\operator\node\dg\test_bd_dbl_value.py") `
    (Join-Path $repoRoot "tests\dev\maya\node\operator\node\test_generate_existing_node_stub.py")
if ($LASTEXITCODE -ne 0) {
    throw "Native Maya tests failed with exit code $LASTEXITCODE."
}
