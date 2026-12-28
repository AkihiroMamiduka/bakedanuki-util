# coding: utf-8
"""起動元と同じファイルを子の Maya で直接実行する。パッケージの登録は不要。"""

from __future__ import annotations

import contextlib
import importlib
import inspect
import json
import math
import os
from pathlib import Path
import runpy
import sys
import traceback
from typing import TypeAlias, cast

JsonValue: TypeAlias = (
    bool
    | None
    | int
    | float
    | str
    | list["JsonValue"]
    | dict[str, "JsonValue"]
)


def check_json(value: object, ancestors: set[int] | None = None) -> None:
    """暗黙の型変換、非有限数、循環参照を送信前に検出する。"""
    if value is None or isinstance(value, (str, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("JSON の数値は有限値に限ります。")
        return
    identity = id(value)
    if not isinstance(value, (dict, list)):
        raise TypeError(f"JSON で渡せない値です。{type(value).__name__}")
    if ancestors is None:
        ancestors = set()
    if identity in ancestors:
        raise ValueError("JSON に循環参照があります。")
    ancestors.add(identity)
    if isinstance(value, dict):
        for key, item in cast(dict[object, object], value).items():
            if not isinstance(key, str):
                raise TypeError(
                    "JSON の辞書のキーには文字列を指定してください。"
                )
            check_json(item, ancestors)
    else:
        for item in cast(list[object], value):
            check_json(item, ancestors)
    ancestors.remove(identity)


def _hide_windows() -> None:
    """子の GUI スレッドの画面だけを非表示にし、VP2 の描画領域は維持する。"""
    import ctypes
    from ctypes import wintypes

    # Maya の visible を切るとモデルパネルも停止し、撮影内容が空になる
    user = ctypes.windll.user32
    thread = ctypes.windll.kernel32.GetCurrentThreadId()
    callback_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
    )

    def hide(window: int, _: int) -> bool:
        """同じスレッドのトップレベルウィンドウだけを対象にする。"""
        handle = wintypes.HWND(window)
        if user.IsWindowVisible(handle):
            user.ShowWindow(handle, 0)
        return True

    user.EnumThreadWindows(thread, callback_type(hide), 0)


def _execute(request: dict[str, object]) -> object:
    """コード・ファイル・関数のいずれかを、必要なシーンを開いてから実行する。"""
    from maya import cmds

    # Windows の起動指定だけでは、初期化後にメイン画面が再表示される
    if not cmds.about(batch=True):
        if request["isolated"]:
            # 空の個人設定に起動スクリプトのチェックサムを登録しない
            cmds.optionVar(intValue=("SafeModeExecUserSetupScript", 0))
        if not request["visible"]:
            _hide_windows()
    if request["scene"]:
        cmds.file(str(request["scene"]), open=True, force=True)

    kind = request["kind"]
    target = str(request["target"])
    args = cast(list[object], request.get("args", []))
    if kind == "code":
        exec(
            compile(target, "<maya-command>", "exec"), {"__name__": "__main__"}
        )
        return None
    if kind == "module":
        function = getattr(
            importlib.import_module(target), str(request["name"])
        )
    else:
        # 通常のスクリプト起動と同じく、隣のファイルも import できるようにする
        sys.path.insert(0, str(Path(target).parent))
        sys.argv = [target]
        if kind == "script":
            sys.argv.extend(cast(list[str], args))
            runpy.run_path(target, run_name="__main__")
            return None
        function = runpy.run_path(target)[str(request["name"])]
    if not inspect.isfunction(function) or inspect.iscoroutinefunction(
        function
    ):
        raise TypeError(
            "指定した名前は同期実行可能な Python 関数ではありません。"
        )
    return function(*args, **cast(dict[str, object], request["kwargs"]))


def _run(directory: Path) -> None:
    """実行中の標準出力を保存し、書き込み済みの結果だけを親に公開する。"""
    request = json.loads(
        (directory / "request.json").read_text(encoding="utf-8")
    )
    with (
        (directory / "print.txt").open(
            "w", encoding="utf-8", buffering=1
        ) as out,
        (directory / "error.txt").open(
            "w", encoding="utf-8", buffering=1
        ) as err,
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        try:
            value = _execute(request)
            check_json(value)
            payload = json.dumps({"value": value}, allow_nan=False)
        except BaseException as exc:
            # argparse などが明示的に正常終了する場合も実行完了として扱う
            if isinstance(exc, SystemExit) and exc.code in (None, 0):
                payload = json.dumps({"value": None})
            else:
                payload = json.dumps(
                    {
                        "error": f"{type(exc).__name__}: {exc}",
                        "traceback": traceback.format_exc(),
                    }
                )

    temporary = directory / "result.tmp"
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(directory / "result.json")


def _main() -> None:
    """GUI は初期化後のアイドルで処理し、バッチは起動スクリプト内で完了する。"""
    from maya import cmds

    directory = Path(os.environ.pop("BD_MAYA_JOB"))
    os.environ.pop("BD_MAYA_WORKER")
    if cmds.about(batch=True):
        _run(directory)
        return

    def close() -> None:
        """実行後の子のシーンは保存せず、終了時の保存確認も出さない。"""
        cmds.file(modified=False)
        cmds.quit(force=True, abort=True)

    def ready() -> None:
        """結果を書き終えた後、起動した GUI のみを終了する。"""
        try:
            _run(directory)
        finally:
            # 子の設定やホットキーを保存せずに終了する
            cmds.evalDeferred(close, lowestPriority=True)

    # 最初のアイドルで実行し、後続のレイアウト更新による撮影領域の変化を避ける
    cmds.evalDeferred(ready, evaluateNext=True)


if __name__ == "__bd_maya_worker__":
    _main()
