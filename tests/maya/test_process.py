# coding: utf-8
"""別プロセスの引数・環境・監視と子側の処理を、普段のテストで検証する。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

from bd_util.maya import process
from bd_util.maya.process import _worker


@pytest.fixture
def child(tmp_path, monkeypatch):
    """起動先と一時領域を確認できるよう、実行ファイルだけを差し替える。"""
    worker = Mock(returncode=0)
    worker.poll.return_value = 0
    worker.wait.return_value = 0
    worker.payload = {"value": None}
    worker.diagnostics = ""

    def spawn(command, *, cwd, env, startupinfo, stdin, stdout, stderr):
        """呼び出し条件と、子が動作している間だけ存在する内容を保存する。"""
        assert cwd != Path(env["BD_MAYA_JOB"])
        (cwd / "result.json").write_text("別の出力", encoding="utf-8")
        cwd = Path(env["BD_MAYA_JOB"])
        worker.command = command
        worker.env = env
        worker.folder = cwd
        worker.info = startupinfo
        worker.request = json.loads((cwd / "request.json").read_text("utf-8"))
        worker.startup = (cwd / "startup.mel").read_text("ascii")
        if worker.payload is not None:
            (cwd / "result.json").write_text(
                json.dumps(worker.payload), encoding="utf-8"
            )
        stdout.write(b"out")
        stderr.write(b"err")
        (cwd / "maya.log").write_text(worker.diagnostics, encoding="utf-8")
        return worker

    monkeypatch.setattr(subprocess, "Popen", spawn)
    for name in ("maya.exe", "mayabatch.exe", "mayapy.exe"):
        (tmp_path / name).touch()
    monkeypatch.setattr(sys, "executable", str(tmp_path / "mayapy.exe"))
    return worker


@pytest.mark.parametrize("mode", ["code", "script", "file", "module"])
def test_request(child, tmp_path, mode):
    """同じ起動経路に4種類の対象が渡り、シェルや MEL に内容を展開しない。"""
    text = '日本語 "a b" \n); $a'
    script = tmp_path / "名前 test.py"
    script.touch()
    log = tmp_path / "log"
    options = {"log_path": log}
    value = {"text": [text, None, True, 1.2]}
    if mode == "code":
        job = process.start_maya(text, **options)
    elif mode == "script":
        job = process.start_maya_script(script, "--name", text, **options)
    elif mode == "file":
        job = process.start_maya_function(
            script, "sample", value, kwargs={"batch": False}, **options
        )
    else:
        job = process.start_maya_function(json.loads, text, **options)
    result = job.wait()
    assert result.success and result.return_value is None
    assert job.wait() is result and not job.is_running() and not job.cancel()
    assert child.command[0] == str(tmp_path / "mayabatch.exe")
    assert child.request["kind"] == mode
    assert text not in child.startup and text not in str(child.command)
    if mode == "code":
        assert child.request["target"] == text
    elif mode == "script":
        assert child.request["args"] == ["--name", text]
    elif mode == "file":
        assert child.request["name"] == "sample"
        assert child.request["args"] == [value]
        assert child.request["kwargs"] == {"batch": False}
    else:
        assert child.request["name"] == "loads"
        assert child.request["target"] == "json"
        assert child.request["args"] == [text]
    assert result.log_path == log and "out" in log.read_text("utf-8")
    assert result.stdout == "out" and result.stderr == "err"
    assert not child.folder.exists()


@pytest.mark.parametrize("isolated", [True, False])
@pytest.mark.parametrize("visible", [True, False])
def test_options(child, tmp_path, monkeypatch, isolated, visible):
    """プロジェクトを指定しても、親の個人設定や環境は変わらない。"""
    monkeypatch.setenv("MAYA_APP_DIR", str(tmp_path))
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    scene = tmp_path / "シーン.ma"
    scene.touch()
    before = dict(os.environ)
    assert process.run_maya(
        "pass",
        batch=False,
        visible=visible,
        isolated=isolated,
        project_path=tmp_path,
        scene_path=scene,
        env={"BD_TEST": "child"},
        log_path=tmp_path / "log",
    ).success
    assert child.command[0] == str(tmp_path / "maya.exe")
    assert (child.info is None) == visible
    assert child.request["visible"] == visible
    assert child.request["isolated"] == isolated
    assert child.request["scene"] == str(scene)
    assert child.env["MAYA_PROJECT"] == str(tmp_path)
    assert ("-noAutoloadPlugins" in child.command) == isolated
    assert child.env["MAYA_APP_DIR"] == str(
        child.folder / "prefs" if isolated else tmp_path
    )
    assert child.env["BD_TEST"] == "child"
    assert "QT_QPA_PLATFORM" not in child.env
    assert before == dict(os.environ)


@pytest.mark.parametrize(
    "case", ["exception", "exit_timeout", "crash", "missing", "invalid_exit"]
)
def test_result(child, tmp_path, case):
    """保存された処理結果と Maya 自体の終了状態を区別する。"""
    child.payload = {"value": [1, "結果"]}
    if case == "exception":
        child.payload = {"error": "ValueError", "traceback": "detail"}
    elif case == "exit_timeout":
        child.poll.side_effect = [None, 1]
        child.wait.side_effect = [subprocess.TimeoutExpired("test", 1), 1]
        child.returncode = 1
    elif case == "crash":
        child.diagnostics = "* CRASHED in test"
    elif case == "missing":
        child.payload = None
    else:
        child.returncode = 2
    result = process.run_maya("pass", log_path=tmp_path / "log")
    assert not result.timed_out
    assert result.exit_timed_out == (case == "exit_timeout")
    if case == "exit_timeout":
        assert result.success and result.return_value == [1, "結果"]
        child.terminate.assert_called_once()
    else:
        assert not result.success and result.error_message
        assert result.return_value is None
        if case == "exception":
            assert result.traceback == "detail"


@pytest.mark.parametrize("cancel", [True, False])
def test_stop(child, tmp_path, cancel):
    """終了を待っていない呼び出しでも時間超過とキャンセルを監視する。"""
    child.payload = None
    child.poll.return_value = None

    def terminate():
        """終了確認以降の再停止を検出する。"""
        child.poll.return_value = 1
        child.returncode = 1

    child.terminate.side_effect = terminate
    job = process.start_maya(
        "pass", timeout=20 if cancel else 0.01, log_path=tmp_path / "log"
    )
    if cancel:
        assert job.cancel() and not job.cancel()
    result = job.wait()
    assert not result.success and not job.is_running()
    assert result.cancelled == cancel and result.timed_out != cancel
    assert not result.exit_timed_out
    child.terminate.assert_called_once()


def test_bad_input(tmp_path):
    """解決できない関数、曖昧な引数とログの上書きを起動前に拒否する。"""

    def local():
        """子から import できない関数。"""

    for target in (local, lambda: None, "".strip, object()):
        with pytest.raises((TypeError, ValueError)):
            process.run_maya_function(target)
    script = tmp_path / "file.py"
    script.touch()
    with pytest.raises(ValueError):
        process.start_maya_function(script)
    with pytest.raises(TypeError):
        process.start_maya_script(script, 1)
    with pytest.raises(TypeError):
        process.run_maya(None)
    for options in (
        {"visible": True},
        {"timeout": 0},
        {"exit_timeout": float("inf")},
    ):
        with pytest.raises(ValueError):
            process.start_maya("pass", **options)
    with pytest.raises(FileExistsError):
        process.run_maya("pass", log_path=script)
    for options in ({"scene_paths": "oops"}, {"batch": "False"}):
        with pytest.raises(TypeError):
            process.start_maya("pass", **options)
    cycle = []
    cycle.append(cycle)
    for value in (object(), {"a": (1, 2)}, {1: "x"}, [float("nan")], cycle):
        with pytest.raises((TypeError, ValueError)):
            process.start_maya_function(json.loads, value)


@pytest.mark.parametrize("raises", [False, True])
def test_worker(tmp_path, monkeypatch, raises):
    """ファイル内の関数だけを呼び、処理結果と標準出力をUTF-8で渡す。"""
    monkeypatch.setattr(sys, "argv", [])
    monkeypatch.setattr(sys, "path", sys.path.copy())
    script = tmp_path / "sample.py"
    script.write_text(
        "def test_fn(arg, *, value):\n    print(arg)\n"
        "    if value:\n        raise RuntimeError('失敗')\n"
        "    return [arg, None]\n"
        "if __name__ == '__main__': raise AssertionError()\n",
        encoding="utf-8",
    )
    request = {
        "scene": None,
        "kind": "file",
        "name": "test_fn",
        "target": str(script),
        "args": ["引数"],
        "kwargs": {"value": raises},
    }
    (tmp_path / "request.json").write_text(
        json.dumps(request), encoding="utf-8"
    )
    _worker._run(tmp_path)
    payload = json.loads((tmp_path / "result.json").read_text("utf-8"))
    assert (tmp_path / "print.txt").read_text("utf-8").strip() == "引数"
    if raises:
        assert "失敗" in payload["error"] and "test_fn" in payload["traceback"]
    else:
        assert payload == {"value": ["引数", None]}
