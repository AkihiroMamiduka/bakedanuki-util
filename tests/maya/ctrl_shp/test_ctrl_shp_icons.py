# coding: utf-8
"""本体のアイコン定数と配布画像の対応を確認する。"""

from pathlib import Path
from typing import Final, get_type_hints

import pytest

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya

_PACKAGE = Path(ctrl_shp.__file__).resolve().parent


def test_icon_constants_match_both_node_types(maya_cmds, monkeypatch):
    """プラグインや画像を読み込まずに両版の絶対パスを取得できる。"""

    def reject_load(*args, **kwargs):
        """パスの参照に伴うプラグインのロードを検出する。"""
        pytest.fail("アイコンの照会で loadPlugin が呼び出されました")

    original_open = Path.open

    def reject_image_open(path, *args, **kwargs):
        """パスの取得時に配布画像を開いた場合は失敗させる。"""
        if path.suffix.lower() == ".png":
            pytest.fail(f"アイコンの照会で画像を開きました: {path}")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(maya_cmds, "loadPlugin", reject_load)
    monkeypatch.setattr(Path, "open", reject_image_open)
    keys = set(ctrl_shp.names.__all__) - {"ShapeName"}
    assert {getattr(ctrl_shp.names, key) for key in keys} == set(
        ctrl_shp.shape_names()
    )
    assert "icons" in ctrl_shp.__all__
    assert len(ctrl_shp.icons.__all__) == len(keys) == 32
    assert set(ctrl_shp.icons.__all__) == keys
    annotations = get_type_hints(ctrl_shp.icons)
    for key in keys:
        name = getattr(ctrl_shp.names, key)
        path = getattr(ctrl_shp.icons, key)
        assert annotations[key] == Final[Path]
        assert path.is_absolute()
        assert path == _PACKAGE / "shapes" / key.lower() / "icon.png"
        definition = ctrl_shp.shape_definition(name)
        assert definition.icon_path == path
        for deformable in (False, True):
            node_type = definition.node_type_for(deformable=deformable)
            resolved = ctrl_shp.definition_for_node_type(node_type)
            assert resolved is not None and resolved.icon_path == path


def test_only_registered_main_shapes_have_icons():
    """フォーカスや未登録の定義に対して画像パスを組み立てない。"""
    unknown = ctrl_shp.ShapeDefinition("Other", "normal", "deformable")
    for definition in (ctrl_shp.FOCUS_DEFINITION, unknown):
        with pytest.raises(ValueError):
            _ = definition.icon_path


def test_distributed_icons_are_distinct_transparent_squares():
    """全形状に同寸で透明な余白のある固有の PNG が1枚ずつある。"""
    from bd_util.ui import qt

    # 旧配置の残存や大文字・小文字の違いも検出する
    assert {
        path.relative_to(_PACKAGE).as_posix()
        for path in _PACKAGE.rglob("*.png")
    } == {f"shapes/{key.lower()}/icon.png" for key in ctrl_shp.icons.__all__}

    images = {}
    for name in ctrl_shp.shape_names():
        path = ctrl_shp.shape_definition(name).icon_path
        data = path.read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n"), name
        image = qt.QImage.fromData(data)
        assert not image.isNull() and image.hasAlphaChannel(), name
        assert image.width() == image.height() == 64, name

        # 圧縮方法やメタデータの異なる同じ絵も検出する
        rgba = image.convertToFormat(qt.QImage.Format.Format_RGBA8888)
        pixels = bytes(rgba.constBits())
        alpha = pixels[3::4]
        assert max(alpha) == 255, name
        assert not any(alpha[:64] + alpha[-64:]), name
        assert not any(alpha[::64] + alpha[63::64]), name
        assert pixels not in images, (name, images.get(pixels))
        images[pixels] = name
