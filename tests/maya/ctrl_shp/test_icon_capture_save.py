# coding: utf-8
"""開発用の形状別ディレクトリに限定した撮影条件の保存と再撮影の準備。"""

import os
from pathlib import Path
import sys

import pytest

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import icon_capture
from bd_util.maya.ctrl_shp.icon_capture import development

pytestmark = pytest.mark.maya

_PACKAGE = Path("bakedanuki/bakedanuki-util/python/bd_util")
_SCRIPT = Path("scripts/generate_ctrl_shp_icons.py")
_SHAPES = Path("maya/ctrl_shp/shapes")
_CUBE = _PACKAGE / _SHAPES / "cube"
_JSON = "icon_capture_settings.json"


def _install(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """配布先に触れずに試せるよう一時領域に2形状を用意する。"""
    package = root / _PACKAGE
    for name in ("Cube", "Circle"):
        directory = package / _SHAPES / name.lower()
        directory.mkdir(parents=True)
        (directory / "icon.png").write_bytes(name.encode())
        settings = ctrl_shp.IconCaptureSettings(name, 32, 24)
        (directory / _JSON).write_text(settings.to_json(), encoding="utf-8")
    monkeypatch.setattr(development, "_package_directory", lambda: package)
    monkeypatch.setattr(
        ctrl_shp.ShapeDefinition, "icon_path", root / _CUBE / "icon.png"
    )


@pytest.fixture
def checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """パッケージの参照元と形状定義の両方を仮の開発版に切り替える。"""
    root = tmp_path / "dev"
    _install(root, monkeypatch)
    (root / _SCRIPT).parent.mkdir()
    (root / _SCRIPT).touch()
    return root


def _snapshot(root: Path) -> dict[Path, bytes]:
    """更新対象以外の変更や失敗時の作業ファイルの残存も検出する。"""
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def launcher(checkout: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """パスに空白を含む Maya の隣に仮の実行ファイルを置く。"""
    directory = checkout.parent / "Maya bin"
    directory.mkdir()
    monkeypatch.setattr(sys, "executable", str(directory / "maya.exe"))
    mayapy = directory / "mayapy.exe"
    mayapy.touch()
    return mayapy


def _install_plugin(checkout: Path, year: int) -> None:
    """指定した年版のプラグインだけを仮の開発パッケージに配置する。"""
    directory = (
        checkout / "bakedanuki/bakedanuki-util/plug-ins" / f"maya{year}"
    )
    directory.mkdir(parents=True)
    (directory / "bdUtilNodes.mll").touch()


@pytest.mark.parametrize("year", [2025, 2026, 2027])
def test_publish_command(
    checkout: Path, launcher: Path, monkeypatch: pytest.MonkeyPatch, year: int
) -> None:
    """実行中の年版と対象1形状を指定し、生成前にファイルを変更しない。"""
    monkeypatch.setattr(development, "maya_major_version", lambda: year)
    _install_plugin(checkout, year)
    original = _snapshot(checkout)
    assert icon_capture.publish_command("Cube") == (
        str(launcher),
        "-I",
        "-S",
        "-X",
        "utf8",
        str(checkout / _SCRIPT),
        "--maya",
        str(year),
        "--publish",
        "Cube",
    )
    assert _snapshot(checkout) == original
    # 以前の照合結果を流用せず、同じ開発コピーに属するかを再確認する
    (checkout / _SCRIPT).unlink()
    with pytest.raises(ValueError, match=_SCRIPT.name):
        icon_capture.publish_command("Cube")


@pytest.mark.usefixtures("launcher")
@pytest.mark.parametrize("year, installed", [(2024, 2024), (2027, 2026)])
def test_publish_rejects_wrong_version(
    checkout: Path,
    monkeypatch: pytest.MonkeyPatch,
    year: int,
    installed: int,
) -> None:
    """未対応の年版や別年版のプラグインを撮影に使わない。"""
    monkeypatch.setattr(development, "maya_major_version", lambda: year)
    _install_plugin(checkout, installed)
    with pytest.raises(ValueError, match=str(year)):
        icon_capture.publish_command("Cube")


def test_publish_requires_mayapy(
    checkout: Path, launcher: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """所定の実行ファイルがない場合は環境変数から代替を探さない。"""
    monkeypatch.setattr(development, "maya_major_version", lambda: 2025)
    _install_plugin(checkout, 2025)
    launcher.unlink()
    with pytest.raises(ValueError, match="mayapy"):
        icon_capture.publish_command("Cube")


def test_save_settings(checkout: Path) -> None:
    """指定形状のJSONだけを更新し、同じ値を配布用のAPIで再取得する。"""
    assert icon_capture.development_root("Cube") == checkout
    target = checkout / _CUBE / _JSON
    settings = ctrl_shp.IconCaptureSettings(
        "Cube", -23, 34, roll=12, attributes={"rootSize": 0.7, "fin": True}
    )
    expected = _snapshot(checkout)
    assert icon_capture.save_settings("Cube", settings) == target
    assert ctrl_shp.icon_capture_settings("Cube") == settings
    expected[target] = settings.to_json().encode()
    assert _snapshot(checkout) == expected


def test_save_unchanged_direction(checkout: Path) -> None:
    """既存設定を適用して角度に数値誤差が出ても変更した形状属性だけを保存する。"""
    settings = ctrl_shp.IconCaptureSettings(
        "Cube", 32.00000000000001, 24, 7e-15, {"rootSize": 0.8}
    )
    icon_capture.save_settings("Cube", settings)
    assert ctrl_shp.icon_capture_settings(
        "Cube"
    ) == ctrl_shp.IconCaptureSettings(
        "Cube", 32, 24, attributes={"rootSize": 0.8}
    )


def test_save_draw_style_only(checkout: Path) -> None:
    """構図を変えずに Fill へ切り替え、Line に戻すと元の JSON に戻る。"""
    target = checkout / _CUBE / _JSON
    original = target.read_text(encoding="utf-8")
    for style in (1, 0):
        settings = ctrl_shp.IconCaptureSettings(
            "Cube", 32, 24, attributes={"drawStyle": style}
        )
        icon_capture.save_settings("Cube", settings)
        assert ctrl_shp.icon_capture_settings("Cube") == settings
    assert target.read_text(encoding="utf-8") == original


def test_save_line_width_ratio_only(checkout: Path) -> None:
    """ドリーによる割合だけの変更を保存し、自動調整に戻すと元のJSONに戻る。"""
    target = checkout / _CUBE / _JSON
    original = target.read_text(encoding="utf-8")
    for ratio in (0.01, 0.02, None):
        settings = ctrl_shp.IconCaptureSettings(
            "Cube", 32.00000000000001, 24, 7e-15, line_width_ratio=ratio
        )
        icon_capture.save_settings("Cube", settings)
        saved = ctrl_shp.icon_capture_settings("Cube")
        assert saved == ctrl_shp.IconCaptureSettings(
            "Cube", 32, 24, line_width_ratio=ratio
        )
    assert target.read_text(encoding="utf-8") == original


def test_distribution_cannot_save(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """隣に開発用コピーがあっても配布版から書き込まない。"""
    _install(checkout.parent / "dist", monkeypatch)
    monkeypatch.chdir(checkout)
    original = _snapshot(checkout.parent)
    settings = ctrl_shp.icon_capture_settings("Cube")
    with pytest.raises((ValueError, OSError)):
        icon_capture.development_root("Cube")
    changed = ctrl_shp.IconCaptureSettings("Cube", 1, 2)
    with pytest.raises((ValueError, OSError)):
        icon_capture.save_settings("Cube", changed)
    assert ctrl_shp.icon_capture_settings("Cube") == settings
    assert _snapshot(checkout.parent) == original


@pytest.mark.parametrize(
    "reason", ["script", "png", "json", "broken", "wrong_shape", "wrong_dir"]
)
def test_recheck_before_save(
    checkout: Path, monkeypatch: pytest.MonkeyPatch, reason: str
) -> None:
    """画面で保存可能と判定した後でも、欠落や別形状への誘導を拒否する。"""
    assert icon_capture.development_root("Cube") == checkout
    shapes = checkout / _PACKAGE / _SHAPES
    target = shapes / "cube" / _JSON
    if reason == "script":
        (checkout / _SCRIPT).unlink()
    elif reason == "png":
        (target.parent / "icon.png").unlink()
    elif reason == "json":
        target.unlink()
    elif reason == "broken":
        target.write_text("{", encoding="utf-8")
    elif reason == "wrong_shape":
        target.write_bytes((shapes / "circle" / _JSON).read_bytes())
    else:
        # 内容がCubeでも別の形状ディレクトリへの更新は許可しない
        other = shapes / "circle"
        (other / _JSON).write_bytes(target.read_bytes())
        monkeypatch.setattr(
            ctrl_shp.ShapeDefinition, "icon_path", other / "icon.png"
        )
    original = _snapshot(checkout)
    settings = ctrl_shp.IconCaptureSettings("Cube", 17, 38)
    with pytest.raises((ValueError, OSError)):
        icon_capture.save_settings("Cube", settings)
    assert _snapshot(checkout) == original


@pytest.mark.parametrize(
    "relative", [_SCRIPT, _CUBE / "icon.png", _CUBE / _JSON]
)
def test_redirected_path(
    checkout: Path, monkeypatch: pytest.MonkeyPatch, relative: Path
) -> None:
    """スクリプトや更新先の実パスが別の開発コピーに向かう場合は拒否する。"""
    source = checkout / relative
    other = checkout.parent / "other" / relative
    other.parent.mkdir(parents=True)
    other.write_bytes(source.read_bytes())
    resolve = Path.resolve

    def redirect(path: Path, strict: bool = False) -> Path:
        """リンク作成権限に依存せず、1ファイルだけの参照先変更を再現する。"""
        return resolve(other if path == source else path, strict=strict)

    monkeypatch.setattr(Path, "resolve", redirect)
    original = _snapshot(checkout.parent)
    with pytest.raises((ValueError, OSError)):
        icon_capture.development_root("Cube")
    settings = ctrl_shp.IconCaptureSettings("Cube", 17, 38)
    with pytest.raises((ValueError, OSError)):
        icon_capture.save_settings("Cube", settings)
    assert _snapshot(checkout.parent) == original


def test_save_wrong_shape(checkout: Path) -> None:
    """入力した撮影条件で指定済みの保存先を変更できない。"""
    original = _snapshot(checkout)
    settings = ctrl_shp.IconCaptureSettings("Circle", 0, 90)
    with pytest.raises(ValueError):
        icon_capture.save_settings("Cube", settings)
    assert _snapshot(checkout) == original


def test_replace_failure(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """同じディレクトリ内での置換が失敗しても元のJSONだけが残る。"""
    original = _snapshot(checkout)
    target = checkout / _CUBE / _JSON

    def fail(source: Path, destination: Path) -> None:
        """更新直前まで既存のJSONが保持されることを確認する。"""
        assert destination == target
        assert source.parent == target.parent and source != target
        assert target.read_bytes() == original[target]
        raise PermissionError("replace failed")

    monkeypatch.setattr(os, "replace", fail)
    current = ctrl_shp.icon_capture_settings("Cube")
    assert icon_capture.save_settings("Cube", current) == target
    settings = ctrl_shp.IconCaptureSettings("Cube", 15, -36)
    with pytest.raises(OSError):
        icon_capture.save_settings("Cube", settings)
    assert _snapshot(checkout) == original
