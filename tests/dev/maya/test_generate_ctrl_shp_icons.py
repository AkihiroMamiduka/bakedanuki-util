# coding: utf-8
"""撮影したアイコンを形状ごとの配布先に反映する処理を確認する。"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts/generate_ctrl_shp_icons.py"


def test_publish_only_requested_icons(tmp_path: Path) -> None:
    """全件の確認後、指定した画像だけを更新し、手書きの定義を保護する。"""
    spec = spec_from_file_location("generate_ctrl_shp_icons", _SCRIPT)
    assert spec is not None and spec.loader is not None
    generator = module_from_spec(spec)
    spec.loader.exec_module(generator)

    # 実際の配布先や Maya に触れず、生成結果と配布先を別々に用意する
    output = tmp_path / "output"
    output.mkdir()
    (output / "preview.png").write_bytes(b"preview")
    root = tmp_path / "shapes"
    generator.SHAPES_DIR = root
    paths = {
        "Cube": "cube/icon.png",
        "ColorCornerCube": "color_corner_cube/icon.png",
        "Circle": "circle/icon.png",
    }
    for name, relative in paths.items():
        icon = root / relative
        icon.parent.mkdir(parents=True)
        icon.with_name("definition.py").write_bytes(b"definition")
        icon.write_bytes(b"old")
        (output / f"{name}.png").write_bytes(name.encode())

    # 後続の配布先が不正なら先頭の画像も更新しない
    requested = ["Cube", "ColorCornerCube"]
    invalid = {**paths, "ColorCornerCube": "color_corner_cube/definition.py"}
    with pytest.raises(ValueError):
        generator._publish(output, requested, invalid)
    assert (root / paths["Cube"]).read_bytes() == b"old"

    generator._publish(output, requested, paths)
    for name, relative in paths.items():
        icon = root / relative
        expected = name.encode() if name in requested else b"old"
        assert icon.read_bytes() == expected
        assert icon.with_name("definition.py").read_bytes() == b"definition"
