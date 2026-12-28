# coding: utf-8
"""対象年版の mayapy から明示的に実行し、バッチと GUI の別プロセスを検証する。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bd_util.maya.process import MayaResult

_PYTHON = (
    Path(__file__).resolve().parents[1] / "bakedanuki/bakedanuki-util/python"
)
_LIMIT = 120
_SCENE = """
import os
import sys
from pathlib import Path
from maya import cmds

assert cmds.about(batch=True)
assert Path(sys.executable).parent.samefile(os.environ["BD_TEST_BIN"])
assert not Path(cmds.internalVar(userAppDir=True)).samefile(
    os.environ["BD_TEST_PREFS"]
)
cmds.createNode("transform", name="batchMarker")
cmds.file(rename=os.environ["BD_TEST_SCENE"])
cmds.file(save=True, type="mayaAscii")
print("batch-stdout")
print("batch-stderr", file=sys.stderr)
"""

_SCRIPT = '''
import os
import sys
from pathlib import Path
from maya import cmds


def read_scene(value, *, batch):
    """読み込まれたシーンの内容と引数を返す。"""
    return [cmds.ls("batchMarker"), value, batch]


def invalid_result():
    """JSON で表現できない値を返す。"""
    return object()


if __name__ == "__main__":
    assert Path(sys.argv[0]).samefile(__file__)
    assert sys.argv[1:] == ["--label", '日本語 "sample"', ""]
    assert Path(cmds.workspace(query=True, rootDirectory=True)).samefile(
        os.environ["BD_TEST_PROJECT"]
    )
    assert cmds.objExists("batchMarker")
    print("script-complete")
'''


def _check(label: str, result: MayaResult, *, success: bool = True) -> None:
    """処理の成否と失敗の理由を検査し、問題があればログの場所を残す。"""
    print(
        f"{label}: {result.elapsed_seconds:.2f}s {result.log_path}",
        flush=True,
    )
    assert result.success is success, result
    assert not result.timed_out and not result.cancelled, result
    assert not result.exit_timed_out, result
    assert result.log_path.is_file()
    if success:
        assert result.exit_code == 0, result
    else:
        assert result.error_message and result.traceback, result


def _exercise(root: Path) -> None:
    """4種類の呼び出しと、例外・時間超過・中止の判別を実機で試す。"""
    from bd_util.maya import process

    project = root / "test project"
    project.mkdir()
    (project / "workspace.mel").write_text("", encoding="utf-8")
    scene = project / "sample scene.ma"
    log = root / "batch test.log"
    script = root / "検証 script.py"
    script.write_text(_SCRIPT, encoding="utf-8")
    bin_dir = Path(sys.executable).parent
    before = dict(os.environ)

    # 実際に生成したシーンを、次のバッチで開いて利用する
    result = process.run_maya(
        _SCENE,
        timeout=_LIMIT,
        log_path=log,
        env={
            "BD_TEST_BIN": str(bin_dir),
            "BD_TEST_PREFS": os.environ["MAYA_APP_DIR"],
            "BD_TEST_SCENE": str(scene),
        },
    )
    _check("code", result)
    assert result.log_path.samefile(log)
    assert result.return_value is None and scene.is_file()
    assert "batch-stdout" in result.stdout and "batch-stderr" in result.stderr
    saved = scene.read_bytes()
    job = process.start_maya_script(
        script,
        "--label",
        '日本語 "sample"',
        "",
        maya_path=bin_dir / "maya.exe",
        project_path=project,
        scene_path=scene,
        env={"BD_TEST_PROJECT": str(project)},
        timeout=_LIMIT,
    )
    result = job.wait()
    _check("script", result)
    assert "script-complete" in result.stdout
    assert not job.is_running() and not job.cancel()

    # ファイルの関数と、子の Maya でも import できる関数オブジェクトを試す
    value: process.JsonValue = {"日本語": [1, 1.25, None, True, "空 白"]}
    result = process.run_maya_function(
        script,
        "read_scene",
        value,
        kwargs={"batch": False},
        scene_path=scene,
        timeout=_LIMIT,
    )
    _check("file function", result)
    assert result.return_value == [["batchMarker"], value, False]
    assert scene.read_bytes() == saved
    job = process.start_maya_function(
        json.loads, json.dumps(value, ensure_ascii=False), timeout=_LIMIT
    )
    result = job.wait()
    _check("function", result)
    assert result.return_value == value

    # 子の例外、関数の解決失敗と戻り値の変換失敗を区別する
    result = process.start_maya(
        'raise ValueError("処理の失敗")', timeout=_LIMIT
    ).wait()
    _check("exception", result, success=False)
    assert result.error_message and "処理の失敗" in result.error_message
    assert result.traceback and "ValueError" in result.traceback
    result = process.run_maya_function(
        script, "no_such_function", timeout=_LIMIT
    )
    _check("missing function", result, success=False)
    assert result.traceback and "no_such_function" in result.traceback
    result = process.run_maya_function(
        script, "invalid_result", timeout=_LIMIT
    )
    _check("invalid result", result, success=False)

    # 起動したジョブだけを中止し、時間超過との違いを確認する
    command = "import time\ntime.sleep(5)"
    job = process.start_maya(command, timeout=_LIMIT)
    assert job.is_running() and job.cancel()
    result = job.wait()
    assert result.cancelled and not result.success and not result.timed_out
    result = process.run_maya(command, timeout=0.5)
    assert result.timed_out and not result.success and not result.cancelled
    result = process.run_maya(
        command, maya_path=root / "maya.exe", timeout=_LIMIT
    )
    assert not result.success and result.exit_code is None
    assert result.error_message and not result.timed_out
    assert os.environ == before
    print("cancel, timeout, launch error, parent environment: OK", flush=True)


def _view_state() -> list[bool]:
    """専用のGUIで実画面の表示とモデルパネルの描画更新を別々に調べる。"""
    import ctypes
    from ctypes import wintypes

    from maya import cmds
    from maya.api import OpenMayaUI as omui

    from bd_util.maya._viewport_image import read_rgba
    from bd_util.ui import qt

    assert not cmds.about(batch=True)
    window = next(
        item
        for item in qt.QApplication.topLevelWidgets()
        if item.objectName() == "MayaWindow"
    )
    handle = wintypes.HWND(int(window.winId()))
    visible = bool(ctypes.windll.user32.IsWindowVisible(handle))
    view = omui.M3dView.getM3dViewFromModelPanel("modelPanel4")
    before = read_rgba(view)
    cmds.polyCube()
    after = read_rgba(view)
    return [
        visible,
        bool(ctypes.windll.user32.IsWindowVisible(handle)),
        before[:2] == after[:2] and before[2] != after[2],
    ]


def _check_gui() -> None:
    """表示・非表示の両方で、画像が更新され、終了待ちが完了することを確認する。"""
    from bd_util.maya import process

    for visible in (False, True):
        result = process.run_maya_function(
            Path(__file__),
            _view_state.__name__,
            batch=False,
            visible=visible,
            env={"PYTHONPATH": str(_PYTHON)},
            timeout=_LIMIT,
        )
        _check(f"GUI visible={visible}", result)
        assert result.return_value == [
            visible,
            visible,
            True,
        ], result.return_value


def _main() -> None:
    """親の mayapy も検証専用の環境で動かし、個人設定を使用しない。"""
    if Path(sys.executable).stem.lower() != "mayapy" or not __debug__:
        raise RuntimeError("最適化を指定せず mayapy から実行してください。")
    sys.path.insert(0, str(_PYTHON))
    with tempfile.TemporaryDirectory(prefix="bd-process-") as work:
        root = Path(work)
        for key in ("MAYA_APP_DIR", "MAYA_ENV_DIR", "MAYA_PROJECT"):
            (root / key).mkdir()
            os.environ[key] = str(root / key)
        os.environ["MAYA_SKIP_USERSETUP_PY"] = "1"
        if sys.argv[1:] == ["--gui"]:
            _check_gui()
        elif len(sys.argv) == 1:
            _exercise(root)
        else:
            raise ValueError("引数は省略するか --gui を指定してください。")


if __name__ == "__main__":
    _main()
