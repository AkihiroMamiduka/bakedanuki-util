# coding: utf-8
"""未フォーカス時のホイール編集を共通設定とツール別の指定から決める。"""

from __future__ import annotations

from pathlib import Path
from weakref import WeakValueDictionary

from . import qt
from ._bool_preference import read_bool, write_bool
from .settings_path import SettingsPath

__all__ = ["UnfocusedWheelSettings"]


class _Preference(qt.QObject):
    """同じINIの同じキーを使う画面で、保存値と変更通知を共有する。"""

    changed = qt.Signal()

    def __init__(self, file: Path, key: str, default: bool | None) -> None:
        """未保存や不正な値の場合は指定された初期値を使用する。"""
        super().__init__()
        self._file = file
        self._key = key
        self.value = read_bool(file, key, default)

    def set_value(self, value: bool | None) -> bool:
        """保存に成功した変更だけを通知し、継承時はキーを削除する。"""
        if value is self.value:
            return False

        write_bool(self._file, self._key, value, "ホイール編集設定")
        self.value = value
        self.changed.emit()
        return True


# 最後の利用者がなくなれば設定も解放し、次回はINIから読み直す
_preferences: WeakValueDictionary[tuple[Path, str], _Preference] = (
    WeakValueDictionary()
)


def _preference(file: Path, key: str, default: bool | None) -> _Preference:
    """Mayaの設定先やテストごとの一時ディレクトリを分けて共有する。"""
    file = file.absolute()
    identity = (file, key)
    preference = _preferences.get(identity)
    if preference is None:
        preference = _Preference(file, key, default)
        _preferences[identity] = preference
    return preference


class UnfocusedWheelSettings(qt.QObject):
    """未フォーカス時のホイール編集の設定を画面単位で参照・変更する。

    `changed` は共通値か個別指定の変更時に引数なしで通知する。
    個別指定で実効値が変わらないときも、共通設定のチェックを更新できる。
    """

    changed = qt.Signal()

    def __init__(
        self,
        common_file: Path,
        tool_file: Path,
        settings_path: SettingsPath,
        parent: qt.QObject | None = None,
    ) -> None:
        """共通設定とツール個別設定を復元し、両方の変更を受け取る。

        Args:
            common_file: パッケージ共通のINIのパス。
            tool_file: ツールのINIのパス。
            settings_path: ツールの個人設定を保存するパス。
            parent: 通知の寿命を結び付ける画面。
        """
        super().__init__(parent)
        self._common = _preference(
            common_file, "preferences/unfocused_wheel_enabled", False
        )
        self._tool = _preference(
            tool_file,
            f"{settings_path.group_path}/unfocused_wheel_override",
            None,
        )
        # 画面の破棄時にQtがこの画面への接続だけを解除する
        self._common.changed.connect(self.changed)
        self._tool.changed.connect(self.changed)

    @property
    def common_enabled(self) -> bool:
        """パッケージ共通の設定を返す。初期値はOFF。"""
        return self._common.value is True

    @property
    def override(self) -> bool | None:
        """ツールの個別指定を返す。共通設定を使う場合は`None`。"""
        return self._tool.value

    @property
    def enabled(self) -> bool:
        """入力欄に適用する実効値を返す。"""
        override = self.override
        return self.common_enabled if override is None else override

    def set_common_enabled(self, enabled: bool) -> bool:
        """共通設定を保存し、変更した場合は`True`を返す。

        Raises:
            TypeError: `enabled`が真偽値でない場合。
            RuntimeError: 設定を保存できなかった場合。
        """
        if type(enabled) is not bool:
            raise TypeError("enabledにはboolを指定してください")
        return self._common.set_value(enabled)

    def set_override(self, enabled: bool | None) -> bool:
        """個別指定を保存し、変更した場合は`True`を返す。

        Args:
            enabled: ツールで固定する値。共通設定に戻す場合は`None`。

        Raises:
            TypeError: `enabled`が真偽値または`None`でない場合。
            RuntimeError: 設定を保存できなかった場合。
        """
        if enabled is not None and type(enabled) is not bool:
            raise TypeError("enabledにはboolまたはNoneを指定してください")
        return self._tool.set_value(enabled)
