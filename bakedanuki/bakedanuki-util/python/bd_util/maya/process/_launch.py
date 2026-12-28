# coding: utf-8
"""別の Maya に渡す起動条件を確定し、親の環境に触れずに起動する。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import BinaryIO, TypedDict

if sys.version_info >= (3, 11):
    from typing import Unpack


class MayaOptions(TypedDict, total=False):
    """実行時に個別に指定する共通のキーワード引数。

    Attributes:
        maya_path: 使用する maya.exe。省略時は実行中の Maya と同じ配置。
        batch: 既定の True で同じ場所の mayabatch.exe を使う。
        visible: GUI で処理中の画面を表示する場合に True。既定は False。
        scene_path: 処理前に開くシーン。省略時は新規シーン。
        project_path: 使用する既存のプロジェクト。分離時の既定は一時領域。
        env: 子にのみ追加する環境変数。分離用の設定は変更できない。
        isolated: 既定の True で個人設定と作業領域を分離する。
        timeout: 結果保存までの秒数。既定の None は制限なし。
        exit_timeout: 結果保存後に終了を待つ秒数。既定は30秒。
        log_path: 新規の出力ファイル。省略時は一時フォルダーに自動作成。
    """

    maya_path: str | Path | None
    batch: bool
    visible: bool
    scene_path: str | Path | None
    project_path: str | Path | None
    env: Mapping[str, str] | None
    isolated: bool
    timeout: float | None
    exit_timeout: float
    log_path: str | Path | None


def _executable(path: str | Path | None, batch: bool) -> Path:
    """PATH に頼らず、指定した年版の実行ファイルを直接使う。"""
    if path is None:
        executable = Path(sys.executable).with_name("maya.exe")
    else:
        executable = Path(path).resolve()
    if batch and executable.name.lower() == "maya.exe":
        # Windows ではランチャーを経由せず、停止対象になる本体を起動する
        if executable.is_file():
            return executable.with_name("mayabatch.exe")
    return executable


def _duration(value: float) -> float:
    """秒数を有限の正数に限定する。"""
    if not math.isfinite(value) or value <= 0 or isinstance(value, bool):
        raise ValueError("制限時間には有限の正の秒数を指定してください。")
    return value


def _log(path: str | Path | None) -> Path:
    """既存のログを上書きせず、作業領域の削除後も残す出力先を確保する。"""
    if path is None:
        with tempfile.NamedTemporaryFile(
            prefix="bd-maya-", suffix=".log", delete=False
        ) as stream:
            return Path(stream.name)
    target = Path(path).resolve()
    target.touch(exist_ok=False)
    return target


@dataclass(frozen=True)
class Launch:
    """非同期処理を始める前に取り込んだ起動条件。"""

    executable: Path
    batch: bool
    visible: bool
    isolated: bool
    project: Path | None
    env: dict[str, str]
    timeout: float | None
    exit_timeout: float
    log: Path

    @classmethod
    def prepare(cls, **options: Unpack[MayaOptions]) -> Launch:
        """起動元で相対パスを解決し、環境変数の写しを作る。"""
        unknown = options.keys() - MayaOptions.__annotations__.keys()
        if unknown:
            raise TypeError(f"未対応の起動オプションです。{sorted(unknown)}")
        for name in ("visible", "isolated", "batch"):
            if name in options and type(options.get(name)) is not bool:
                raise TypeError(f"{name} には真偽値を指定してください。")
        batch = options.get("batch", True)
        visible = options.get("visible", False)
        isolated = options.get("isolated", True)
        if visible and batch:
            raise ValueError("visible=True には batch=False が必要です。")
        executable = _executable(options.get("maya_path"), batch)
        project_path = options.get("project_path")
        project = (
            None if project_path is None else Path(project_path).resolve()
        )
        if project is not None and not project.is_dir():
            raise NotADirectoryError(project)
        timeout = options.get("timeout")
        if timeout is not None:
            _duration(timeout)
        exit_timeout = _duration(options.get("exit_timeout", 30.0))

        # 起動元の Maya や mayapy の Python、Qt を別年版へ持ち込まない
        env = os.environ.copy()
        for name in (
            "PYTHONHOME",
            "QT_QPA_PLATFORM",
            "QT_PLUGIN_PATH",
            "QT_QPA_PLATFORM_PLUGIN_PATH",
            "MAYA_LOCATION",
        ):
            env.pop(name, None)
        if isolated:
            env.pop("MAYA_SCRIPT_PATH", None)
        for key, value in (options.get("env") or {}).items():
            if not key or "=" in key or "\0" in key or "\0" in value:
                raise ValueError("環境変数の名前または値が不正です。")
            env[key.upper()] = value
        return cls(
            executable,
            batch,
            visible,
            isolated,
            project,
            env,
            timeout,
            exit_timeout,
            _log(options.get("log_path")),
        )

    def start(
        self, directory: Path, stdout: BinaryIO, stderr: BinaryIO
    ) -> subprocess.Popen[bytes]:
        """引数はシェルを介さず、実行内容は専用ファイルを介して渡す。"""
        env = self.env.copy()
        project = self.project
        command = [str(self.executable)]
        if self.isolated:
            command.append("-noAutoloadPlugins")
            for key, folder in (
                ("MAYA_APP_DIR", "prefs"),
                ("MAYA_ENV_DIR", "env"),
            ):
                (directory / folder).mkdir()
                env[key] = str(directory / folder)
            if project is None:
                project = directory / "project"
                project.mkdir()
            env.update(
                MAYA_SKIP_USERSETUP_PY="1",
                MAYA_DISABLE_ADP="1",
                PYTHONNOUSERSITE="1",
                PYTHONDONTWRITEBYTECODE="1",
            )
        if project is not None:
            env["MAYA_PROJECT"] = str(project)
            command.extend(("-proj", str(project)))

        # MEL やコマンドラインにユーザーのコード・パス・引数を展開しない
        env["BD_MAYA_JOB"] = str(directory)
        env["BD_MAYA_WORKER"] = str(
            Path(__file__).with_name("_worker.py").resolve()
        )
        startup = directory / "startup.mel"
        startup.write_text(
            """python("import os, runpy; runpy.run_path(os.environ['BD_MAYA_WORKER'], run_name='__bd_maya_worker__')");\n""",
            encoding="ascii",
        )
        if not self.batch:
            command.extend(("-log", str(directory / "maya.log")))
        command.extend(("-script", str(startup)))
        startup_info = None
        if not self.visible:
            startup_info = subprocess.STARTUPINFO()
            startup_info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup_info.wShowWindow = subprocess.SW_HIDE
        # 実行先が相対パスで作るファイルと通信用の result.json を分ける
        work = directory / "work"
        work.mkdir()
        return subprocess.Popen(
            command,
            cwd=work,
            env=env,
            startupinfo=startup_info,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
        )
