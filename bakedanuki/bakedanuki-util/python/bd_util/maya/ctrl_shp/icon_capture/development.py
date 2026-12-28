# coding: utf-8
"""読み込み中の開発パッケージに限定した撮影設定の保存と再撮影の準備。"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

from .... import __file__ as _package_file
from ....py import json_file
from ...node._maya_version import SUPPORTED_MAYA_VERSIONS, maya_major_version
from .. import names
from ..definition import shape_definition
from ..names import ShapeName
from .settings import IconCaptureSettings, icon_capture_settings
from .source import relative_rotation

__all__ = ["development_root", "publish_command", "save_settings"]

_MODULE = Path("bakedanuki/bakedanuki-util")
_PACKAGE = _MODULE / "python/bd_util"
_GENERATOR = Path("scripts/generate_ctrl_shp_icons.py")


def _package_directory() -> Path:
    """環境変数や別の開発コピーを探さず、読み込み中のパッケージを使う。"""
    return Path(_package_file).resolve(strict=True).parent


def _check_file(path: Path, expected: Path | None = None) -> None:
    """別の開発コピーや他の形状に向いたリンクも更新対象から外す。"""
    if not path.is_file() or path.resolve(strict=True) != (expected or path):
        raise ValueError(f"開発用ファイルの配置を確認できません。{path}")


def _target(shape_type: ShapeName) -> tuple[Path, Path, IconCaptureSettings]:
    """生成コマンドと同じ配置を確認し、既存の設定と更新先を返す。"""
    definition = shape_definition(shape_type)
    package = _package_directory()
    if not package.match(str(_PACKAGE)):
        raise ValueError(f"開発用パッケージの配置が異なります。{package}")
    root = package.parents[len(_PACKAGE.parts) - 1]
    _check_file(root / _GENERATOR)

    # 形状名の定数とフォルダー名の対応を使い、同一パッケージ内の取り違えも防ぐ
    icon = definition.icon_path
    folder = icon.parent.name
    if getattr(names, folder.upper(), None) != shape_type:
        raise ValueError(f"{shape_type} の形状ディレクトリが異なります。")
    directory = package / "maya/ctrl_shp/shapes" / folder
    _check_file(icon, directory / "icon.png")
    target = directory / "icon_capture_settings.json"
    _check_file(definition.icon_capture_settings_path, target)
    return root, target, icon_capture_settings(shape_type)


def development_root(shape_type: ShapeName) -> Path:
    """指定した形状の撮影ファイルを更新できる開発ルートを確認する。

    Args:
        shape_type: 通常版・変形版で共通の本体の形状名。

    Returns:
        読み込み中の `bd_util` と生成スクリプトが属する開発ルートの実パス。

    Raises:
        ValueError: 配置や既存の撮影設定が正しくない場合。
        OSError: ファイルを確認できない場合。
    """
    return _target(shape_type)[0]


def publish_command(shape_type: ShapeName) -> tuple[str, ...]:
    """実行中の Maya と同じ年版で1形状を再撮影するコマンドを組み立てる。

    起動のたびに開発環境を確認できるよう、呼び出しごとに配置を調べます。
    この関数ではプロセスを起動せず、設定や画像も書き換えません。

    Args:
        shape_type: 保存済みの撮影設定でアイコンを更新する本体の形状名。

    Returns:
        実行ファイルの絶対パスと、シェルを介さずに渡す引数の並び。

    Raises:
        ValueError: 開発環境、撮影設定、年版、実行ファイルの配置が不正な場合。
        OSError: ファイルを確認できない場合。
    """
    root = development_root(shape_type)
    year = maya_major_version()
    if year not in SUPPORTED_MAYA_VERSIONS:
        raise ValueError(f"Maya {year} でのアイコン撮影には対応していません。")
    _check_file(root / _MODULE / f"plug-ins/maya{year}/bdUtilNodes.mll")

    # PATH 上の別年版や操作中の Maya の Python 設定に依存しない
    mayapy = Path(sys.executable).with_name("mayapy.exe")
    if not mayapy.is_absolute() or not mayapy.is_file():
        raise ValueError(f"Maya {year} の mayapy を確認できません。{mayapy}")
    return (
        str(mayapy),
        "-I",
        "-S",
        "-X",
        "utf8",
        str(root / _GENERATOR),
        "--maya",
        str(year),
        "--publish",
        shape_type,
    )


def save_settings(
    shape_type: ShapeName, settings: IconCaptureSettings
) -> Path:
    """開発環境で指定した本体の撮影設定だけを保存する。

    既存の設定と同じ場合は書き込みません。PNG、シーン、Undo履歴は変更しません。

    Args:
        shape_type: 更新する本体の形状名。保存先のパスは指定できません。
        settings: `shape_type` と一致する撮影条件。

    Returns:
        対象の `icon_capture_settings.json` の絶対パス。

    Raises:
        ValueError: 配置、形状の対応関係、撮影設定が正しくない場合。
        OSError: ファイルの確認または書き込みに失敗した場合。
    """
    if shape_type != settings.shape_type:
        raise ValueError("保存する撮影設定と対象の形状名が一致しません。")

    # 画面での判定後に配置が変わった場合も、保存直前の実パスを使って検証する
    _, target, previous = _target(shape_type)
    # 読み戻した角度の丸め誤差や真上からの構図の別表現で差分を作らない
    if relative_rotation(settings).isEquivalent(
        relative_rotation(previous), 1e-12
    ):
        # ドリーだけでも変化する線幅の割合を含め、構図以外は新しい値を使う
        settings = replace(
            settings,
            azimuth=previous.azimuth,
            elevation=previous.elevation,
            roll=previous.roll,
        )
        if settings == previous:
            return target
    return json_file.write(target, settings.to_dict(), create_parents=False)
