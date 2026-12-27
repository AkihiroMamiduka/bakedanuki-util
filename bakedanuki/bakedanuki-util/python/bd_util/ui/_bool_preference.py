# coding: utf-8
"""UI個人設定の真偽値をINIから読み書きする。"""

from pathlib import Path

from . import qt


def _open(file: Path) -> qt.QtCore.QSettings:
    """前回の保存エラーを引き継がないよう、操作ごとにINIを開く。"""
    return qt.QtCore.QSettings(str(file), qt.QtCore.QSettings.Format.IniFormat)


def read_bool(file: Path, key: str, default: bool | None) -> bool | None:
    """未保存や不正な値の場合は指定された初期値を使用する。"""
    raw = _open(file).value(key, "", str)
    return raw == "1" if raw in ("0", "1") else default


def write_bool(file: Path, key: str, value: bool | None, label: str) -> None:
    """真偽値を保存し、継承を示す `None` のときはキーを削除する。"""
    settings = _open(file)
    previous = settings.value(key)
    if value is None:
        settings.remove(key)
    else:
        settings.setValue(key, "1" if value else "0")
    settings.sync()
    if settings.status() != qt.QtCore.QSettings.Status.NoError:
        # 同じファイルを使う別のQSettingsにも未保存の変更を残さない
        if previous is None:
            settings.remove(key)
        else:
            settings.setValue(key, previous)
        raise RuntimeError(f"{label}を保存できません: {file}")
