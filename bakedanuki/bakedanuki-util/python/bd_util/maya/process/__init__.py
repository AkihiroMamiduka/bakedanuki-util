# coding: utf-8
"""実行中のシーンを維持したまま、別プロセスの Maya で Python を実行する。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
import inspect
import json
from pathlib import Path
import sys
from typing import overload

if sys.version_info >= (3, 11):
    from typing import Unpack

from ._job import MayaJob, MayaResult
from ._launch import Launch, MayaOptions
from ._worker import check_json, JsonValue

__all__ = [
    "JsonValue",
    "MayaJob",
    "MayaOptions",
    "MayaResult",
    "run_maya",
    "run_maya_script",
    "run_maya_function",
    "start_maya",
    "start_maya_script",
    "start_maya_function",
]


def _file(path: str | Path) -> str:
    """子の作業フォルダーに依存しないファイル名を返す。"""
    absolute = Path(path).resolve()
    if not absolute.is_file():
        raise FileNotFoundError(absolute)
    return str(absolute)


def _start(request: dict[str, object], options: MayaOptions) -> MayaJob:
    """起動前に値を検証し、呼び出し元で引数が変わっても影響しないようにする。"""
    scene = options.get("scene_path")
    request["scene"] = _file(scene) if scene is not None else None
    request["visible"] = options.get("visible", False)
    request["isolated"] = options.get("isolated", True)
    check_json(request)
    payload = json.dumps(request, allow_nan=False)
    return MayaJob(Launch.prepare(**options), payload)


def _is_text(value: object) -> bool:
    """型注釈を使わないスクリプトからの呼び出しでも文字列だけを許可する。"""
    return isinstance(value, str)


def start_maya(command: str, **options: Unpack[MayaOptions]) -> MayaJob:
    """別の Maya で Python コードを非同期実行する。

    Args:
        command: 実行する Python コード。複数行も指定可能。
        **options: `MayaOptions` の起動条件。既定は個人設定を分離したバッチ実行。

    Returns:
        完了を待たずに状態確認や中止ができるジョブ。
    """
    if not _is_text(command):
        raise TypeError("command には Python コードを指定してください。")
    return _start({"kind": "code", "target": command}, options)


def run_maya(command: str, **options: Unpack[MayaOptions]) -> MayaResult:
    """別の Maya で Python コードを実行し、終了を待つ。

    Args:
        command: 実行する Python コード。複数行も指定可能。
        **options: `MayaOptions` の起動条件。既定は個人設定を分離したバッチ実行。
    """
    return start_maya(command, **options).wait()


def start_maya_script(
    script_path: str | Path, *args: str, **options: Unpack[MayaOptions]
) -> MayaJob:
    """Python ファイル全体を別の Maya で非同期実行する。

    Args:
        script_path: `__main__` として実行するファイル。
        *args: `sys.argv[1:]` に順番に渡す文字列。
        **options: `MayaOptions` の起動条件。既定は個人設定を分離したバッチ実行。
    """
    if not all(map(_is_text, args)):
        raise TypeError("スクリプトの引数には文字列を指定してください。")
    return _start(
        {"kind": "script", "target": _file(script_path), "args": list(args)},
        options,
    )


def run_maya_script(
    script_path: str | Path, *args: str, **options: Unpack[MayaOptions]
) -> MayaResult:
    """Python ファイル全体を別の Maya で実行し、終了を待つ。

    Args:
        script_path: `__main__` として実行するファイル。
        *args: `sys.argv[1:]` に順番に渡す文字列。
        **options: `MayaOptions` の起動条件。既定は個人設定を分離したバッチ実行。
    """
    return start_maya_script(script_path, *args, **options).wait()


def _function(
    target: str | Path | Callable[..., object],
    args: tuple[JsonValue, ...],
    kwargs: Mapping[str, JsonValue] | None,
    options: MayaOptions,
) -> MayaJob:
    """ファイル内の関数または子から import する関数を選ぶ。"""
    if isinstance(target, (str, Path)):
        source = _file(target)
        if (
            not args
            or not isinstance(args[0], str)
            or not args[0].isidentifier()
        ):
            raise ValueError("ファイルの次に関数名を指定してください。")
        kind, name, args = "file", args[0], args[1:]
    else:
        if not inspect.isfunction(target) or inspect.iscoroutinefunction(
            target
        ):
            raise TypeError("モジュール直下の同期関数を指定してください。")
        source = target.__module__
        name = target.__qualname__
        if (
            not source
            or source == "__main__"
            or not name.isidentifier()
            or getattr(sys.modules.get(source), name, None) is not target
        ):
            raise ValueError(
                "import できるモジュール直下の関数を指定してください。"
            )
        kind = "module"
    return _start(
        {
            "kind": kind,
            "target": source,
            "name": name,
            "args": list(args),
            "kwargs": {} if kwargs is None else dict(kwargs),
        },
        options,
    )


@overload
def start_maya_function(
    target: str | Path,
    name: str,
    /,
    *args: JsonValue,
    kwargs: Mapping[str, JsonValue] | None = None,
    **options: Unpack[MayaOptions],
) -> MayaJob: ...


@overload
def start_maya_function(
    target: Callable[..., object],
    /,
    *args: JsonValue,
    kwargs: Mapping[str, JsonValue] | None = None,
    **options: Unpack[MayaOptions],
) -> MayaJob: ...


def start_maya_function(
    target: str | Path | Callable[..., object],
    /,
    *args: JsonValue,
    kwargs: Mapping[str, JsonValue] | None = None,
    **options: Unpack[MayaOptions],
) -> MayaJob:
    """別の Maya で関数を非同期実行する。

    Args:
        target: Python ファイル、または import できるモジュール直下の関数。
        *args: ファイル指定では先頭に関数名を置く。関数の引数は JSON 値に限る。
        kwargs: 関数に渡すキーワード引数。省略すると空の辞書。
        **options: `MayaOptions` の起動条件。既定は個人設定を分離したバッチ実行。

    Raises:
        TypeError: 実行対象や引数が未対応の型の場合。
        ValueError: 関数名・JSON の値・起動条件が不正な場合。
    """
    return _function(target, args, kwargs, options)


@overload
def run_maya_function(
    target: str | Path,
    name: str,
    /,
    *args: JsonValue,
    kwargs: Mapping[str, JsonValue] | None = None,
    **options: Unpack[MayaOptions],
) -> MayaResult: ...


@overload
def run_maya_function(
    target: Callable[..., object],
    /,
    *args: JsonValue,
    kwargs: Mapping[str, JsonValue] | None = None,
    **options: Unpack[MayaOptions],
) -> MayaResult: ...


def run_maya_function(
    target: str | Path | Callable[..., object],
    /,
    *args: JsonValue,
    kwargs: Mapping[str, JsonValue] | None = None,
    **options: Unpack[MayaOptions],
) -> MayaResult:
    """別の Maya で関数を実行し、戻り値を含む結果を待つ。

    Args:
        target: Python ファイル、または import できるモジュール直下の関数。
        *args: ファイル指定では先頭に関数名を置く。関数の引数は JSON 値に限る。
        kwargs: 関数に渡すキーワード引数。省略すると空の辞書。
        **options: `MayaOptions` の起動条件。既定は個人設定を分離したバッチ実行。

    Raises:
        TypeError: 実行対象や引数が未対応の型の場合。
        ValueError: 関数名・JSON の値・起動条件が不正な場合。
    """
    return _function(target, args, kwargs, options).wait()
