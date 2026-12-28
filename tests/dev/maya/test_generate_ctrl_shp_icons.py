# coding: utf-8
"""撮影したアイコンを形状ごとの配布先に反映する処理を確認する。"""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts/generate_ctrl_shp_icons.py"


def _prepare(tmp_path: Path) -> tuple[ModuleType, Path, dict[str, str]]:
    """実際の配布先や Maya に触れず、生成結果と配布先を用意する。"""
    spec = spec_from_file_location("generate_ctrl_shp_icons", _SCRIPT)
    assert spec is not None and spec.loader is not None
    generator = module_from_spec(spec)
    spec.loader.exec_module(generator)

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
        icon.with_name("__init__.py").write_bytes(b"definition")
        icon.with_name("icon_capture_settings.json").write_bytes(b"{}")
        icon.write_bytes(b"old")
        (output / f"{name}.png").write_bytes(name.encode())
    return generator, output, paths


@pytest.fixture
def launcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """実行先と配布先を一時領域に限定し、Maya の別プロセスだけを置き換える。"""
    generator, output, paths = _prepare(tmp_path)
    generator.ROOT = tmp_path
    package = generator.PACKAGE = tmp_path / "開発 コピー"
    plugin = package / "plug-ins/maya2027/bdUtilNodes.mll"
    plugin.parent.mkdir(parents=True)
    plugin.touch()
    module = package / "python/bd_util/maya/process/__init__.py"
    module.parent.mkdir(parents=True)
    module.touch()
    result = SimpleNamespace(
        success=True,
        exit_timed_out=False,
        timed_out=False,
        traceback="",
        error_message="",
        return_value={
            "shapes": ["Cube"],
            "icon_paths": {"Cube": paths["Cube"]},
        },
    )
    run = Mock(return_value=result)
    # Qt の読み込み後は Shiboken も import したモジュールの名前を参照する
    fake_process = ModuleType("process")
    fake_process.__file__ = str(module)
    fake_process.run_maya_function = run
    monkeypatch.setitem(sys.modules, "process", fake_process)
    monkeypatch.setattr(
        sys, "argv", [str(_SCRIPT), "--maya", "2027", "--publish", "Cube"]
    )
    monkeypatch.setattr(sys, "executable", str(tmp_path / "mayapy.exe"))

    def stage(*, prefix: str, dir: Path) -> str:
        """テスト用の画像を置いた出力先を利用する。"""
        assert prefix == "2027-"
        assert dir == tmp_path / "build/ctrl_shp_icons"
        return str(output)

    generator.tempfile = SimpleNamespace(
        mkdtemp=stage, TemporaryDirectory=generator.tempfile.TemporaryDirectory
    )
    return generator, output, paths, run


@pytest.mark.parametrize("standalone", [True, False])
def test_launch_maya(
    launcher, monkeypatch: pytest.MonkeyPatch, standalone: bool, capsys
) -> None:
    """通常の Python と UI で起動先を選び、終了待ちだけの超過なら配布する。"""
    generator, output, paths, run = launcher
    maya = None
    if standalone:
        monkeypatch.setattr(sys, "executable", "python.exe")
        maya = Path("C:/Program Files/Autodesk/Maya2027/bin/maya.exe")
    run.return_value.exit_timed_out = standalone
    before = list(sys.path)
    generator._launch()
    assert before == sys.path
    run.assert_called_once_with(
        _SCRIPT,
        "_generate",
        str(output),
        "2027",
        maya_path=maya,
        batch=False,
        visible=False,
        isolated=True,
        timeout=240,
        log_path=output / "process.log",
        env={
            "PYTHONPATH": str(generator.PACKAGE / "python"),
            "MAYA_MODULE_PATH": str(generator.ROOT / "bakedanuki/modules"),
        },
    )
    assert ("終了待ち" in capsys.readouterr().err) is standalone
    assert json.loads((output / "shapes.json").read_text("utf-8")) == ["Cube"]
    result = json.loads((output / "result.json").read_text("utf-8"))
    assert result == run.return_value.return_value
    for name, path in paths.items():
        expected = b"Cube" if name == "Cube" else b"old"
        assert (generator.SHAPES_DIR / path).read_bytes() == expected


@pytest.mark.parametrize("failure", ["timeout", "traceback", "mismatch"])
def test_launch_failure(launcher, failure: str) -> None:
    """撮影中の失敗や指定との不一致では配布先を変更しない。"""
    generator, output, paths, run = launcher
    result = run.return_value
    if failure == "mismatch":
        result.return_value = {"shapes": ["Circle"], "icon_paths": paths}
        with pytest.raises(RuntimeError, match="一致しません"):
            generator._launch()
    else:
        result.success = False
        result.timed_out = failure == "timeout"
        result.error_message = "処理時間を超過" if result.timed_out else "失敗"
        result.traceback = "" if result.timed_out else "失敗の発生箇所"
        with pytest.raises(TimeoutError if result.timed_out else RuntimeError):
            generator._launch()
        assert not (output / "result.json").exists()
        reason = (output / "error.txt").read_text("utf-8")
        assert reason == (result.traceback or result.error_message)
    for path in paths.values():
        assert (generator.SHAPES_DIR / path).read_bytes() == b"old"


def test_publish_only_requested_icons(tmp_path: Path) -> None:
    """指定した画像だけを更新し、手書きの定義と撮影条件を保護する。"""
    generator, output, paths = _prepare(tmp_path)
    root = tmp_path / "shapes"

    # 後続の配布先が不正なら先頭の画像も更新しない
    requested = ["Cube", "ColorCornerCube"]
    invalid = {**paths, "ColorCornerCube": "color_corner_cube/__init__.py"}
    with pytest.raises(ValueError):
        generator._publish(output, requested, invalid)
    assert (root / paths["Cube"]).read_bytes() == b"old"

    generator._publish(output, requested, paths)
    for name, relative in paths.items():
        icon = root / relative
        expected = name.encode() if name in requested else b"old"
        assert icon.read_bytes() == expected
        assert icon.with_name("__init__.py").read_bytes() == b"definition"
        settings = icon.with_name("icon_capture_settings.json")
        assert settings.read_bytes() == b"{}"


def test_publish_requires_shape_package(tmp_path: Path) -> None:
    """後続の配布先に形状定義がなければ、先頭の画像も更新しない。"""
    generator, output, paths = _prepare(tmp_path)
    root = tmp_path / "shapes"
    (root / paths["ColorCornerCube"]).with_name("__init__.py").unlink()
    with pytest.raises(ValueError, match="ColorCornerCube"):
        generator._publish(output, list(paths), paths)
    for relative in paths.values():
        assert (root / relative).read_bytes() == b"old"


@pytest.mark.parametrize("missing", ["preview.png", "ColorCornerCube.png"])
def test_publish_requires_all_images(tmp_path: Path, missing: str) -> None:
    """一覧または個別画像が欠けていたら配布先を変更しない。"""
    generator, output, paths = _prepare(tmp_path)
    (output / missing).unlink()
    with pytest.raises(FileNotFoundError):
        generator._publish(output, list(paths), paths)
    for relative in paths.values():
        assert (tmp_path / "shapes" / relative).read_bytes() == b"old"


def test_publish_copy_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """後続画像のコピーで失敗しても先頭画像を配布しない。"""
    generator, output, paths = _prepare(tmp_path)
    original = shutil.copyfile

    def copy(source: Path, target: Path) -> Path:
        """生成結果の2枚目を転送している途中でエラーを起こす。"""
        if source == output / "ColorCornerCube.png":
            target.write_bytes(b"partial")
            raise OSError("copy failed")
        return original(source, target)

    monkeypatch.setattr(shutil, "copyfile", copy)
    with pytest.raises(OSError, match="copy failed"):
        generator._publish(output, list(paths), paths)
    for relative in paths.values():
        assert (tmp_path / "shapes" / relative).read_bytes() == b"old"


def test_publish_replace_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """入れ替え中に失敗したら既存画像と新規画像の両方を元に戻す。"""
    generator, output, paths = _prepare(tmp_path)
    root = tmp_path / "shapes"
    (root / paths["ColorCornerCube"]).unlink()
    original = Path.replace

    def replace(source: Path, target: Path) -> Path:
        """最後の1枚だけを使用中にする。"""
        if target == root / paths["Circle"]:
            raise PermissionError("locked")
        return original(source, target)

    monkeypatch.setattr(Path, "replace", replace)
    with pytest.raises(PermissionError, match="locked"):
        generator._publish(output, list(paths), paths)
    assert (root / paths["Cube"]).read_bytes() == b"old"
    assert not (root / paths["ColorCornerCube"]).exists()
    assert (root / paths["Circle"]).read_bytes() == b"old"
