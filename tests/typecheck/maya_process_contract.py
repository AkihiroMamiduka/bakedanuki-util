"""別プロセスの4種類の実行方法で引数の補完と結果型を確認する。"""

from json import loads
from pathlib import Path
from typing import assert_type

from bd_util.maya import process

options: process.MayaOptions = {
    "maya_path": Path("maya.exe"),
    "batch": False,
    "visible": True,
    "env": {"EXAMPLE": "1"},
    "isolated": True,
    "project_path": None,
    "scene_path": "cut.ma",
    "log_path": "output.log",
    "timeout": 120,
    "exit_timeout": 15,
}
script = Path("example.py")
assert_type(process.run_maya("pass", **options), process.MayaResult)
assert_type(process.start_maya("pass", batch=False), process.MayaJob)
assert_type(process.run_maya_script(script, "--end", "2"), process.MayaResult)
assert_type(process.start_maya_script(script, "--flag"), process.MayaJob)
assert_type(
    process.run_maya_function(
        script, "export", 1, 2, kwargs={"batch": True}, timeout=1.0
    ),
    process.MayaResult,
)
assert_type(process.run_maya_function(loads, "[0]"), process.MayaResult)
assert_type(
    process.start_maya_function("abc.py", "read", {"key": [3, 4.0]}),
    process.MayaJob,
)
job = process.start_maya_function(loads, "null", **options)
assert_type(job, process.MayaJob)
assert_type(job.is_running(), bool)
assert_type(job.cancel(), bool)
result = job.wait()
assert_type(result, process.MayaResult)
assert_type(result.return_value, process.JsonValue)
assert_type(result.success, bool)
assert_type(result.error_message, str | None)
assert_type(result.traceback, str | None)
assert_type(result.stdout, str)
assert_type(result.stderr, str)
assert_type(result.log_path, Path)
assert_type(result.elapsed_seconds, float)
assert_type(result.exit_code, int | None)
assert_type(result.timed_out, bool)
assert_type(result.exit_timed_out, bool)
assert_type(result.cancelled, bool)
