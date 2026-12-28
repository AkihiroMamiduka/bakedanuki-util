# coding: utf-8
"""別の Maya の処理結果とプロセス終了を分けて監視する。"""

from __future__ import annotations

import atexit
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import traceback
from typing import cast

from ._launch import Launch
from ._worker import JsonValue


@dataclass(frozen=True)
class MayaResult:
    """子の処理と終了待ちを含む1回の実行結果。

    Attributes:
        success: 結果を正常に受け取った場合は True。終了待ちだけの超過を許容する。
        return_value: 関数の戻り値。コード・ファイル実行や失敗時は None。
        error_message: 失敗理由。成功時は None。
        traceback: Python 例外の詳細。例外がない場合は None。
        stdout: 子の標準出力と実行した Python の出力。
        stderr: 子の標準エラーと実行した Python のエラー出力。
        log_path: 実行後も残す UTF-8 のログ。
        elapsed_seconds: 起動から終了待ちまでの秒数。
        exit_code: プロセスの終了コード。起動できなかった場合は None。
        timed_out: 結果の保存前に処理時間を超えた場合は True。
        exit_timed_out: 結果の保存後に終了待ち時間を超えた場合は True。
        cancelled: 中止要求で停止した場合は True。
    """

    success: bool
    return_value: JsonValue
    error_message: str | None
    traceback: str | None
    stdout: str
    stderr: str
    log_path: Path
    elapsed_seconds: float
    exit_code: int | None
    timed_out: bool = False
    exit_timed_out: bool = False
    cancelled: bool = False


def _text(file: Path) -> str:
    """Maya 本体の出力には Windows のローカル文字コードも許容する。"""
    if not file.is_file():
        return ""
    raw = file.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("mbcs", errors="replace")


def _stop(process: subprocess.Popen[bytes]) -> None:
    """この呼び出しが起動したプロセスだけを停止し、終了コードを回収する。"""
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=30)


class MayaJob:
    """非同期実行の操作窓口。監視には Maya のイベント処理を必要としない。"""

    def __init__(self, launch: Launch, request: str) -> None:
        """各 start 関数で準備した条件から監視を開始する。"""
        self._launch = launch
        self._started = time.monotonic()
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._accepting = True
        self._result: MayaResult | None = None
        self._thread = threading.Thread(
            target=self._run, args=(request,), name="bdMayaJob", daemon=True
        )
        atexit.register(self._shutdown)
        self._thread.start()

    def is_running(self) -> bool:
        """終了待ちやログの保存を含め、未完了のときに True を返す。"""
        return self._thread.is_alive()

    def cancel(self) -> bool:
        """初めて中止を受け付けたら True を返す。完了を待つには wait を使う。"""
        with self._lock:
            if not self._accepting or self._cancel.is_set():
                return False
            self._cancel.set()
            return True

    def wait(self) -> MayaResult:
        """終了と後始末を待つ。複数回呼び出しても同じ結果を返す。"""
        self._thread.join()
        assert self._result is not None
        return self._result

    def _shutdown(self) -> None:
        """Python の終了時に、監視が失われる前に子を回収する。"""
        self.cancel()
        self._thread.join()

    def _monitor(
        self, process: subprocess.Popen[bytes], result: Path
    ) -> tuple[bool, bool]:
        """結果が保存された時点で処理の計時を終え、別の上限で終了を待つ。"""
        timeout = self._launch.timeout
        while True:
            finished = result.is_file() or process.poll() is not None
            expired = (
                timeout is not None
                and time.monotonic() - self._started >= timeout
            )
            with self._lock:
                if finished or expired or self._cancel.is_set():
                    self._accepting = False
                    break
            self._cancel.wait(0.05)
        if self._cancel.is_set() or not finished:
            _stop(process)
            return not self._cancel.is_set(), False
        try:
            process.wait(timeout=self._launch.exit_timeout)
        except subprocess.TimeoutExpired:
            _stop(process)
            return False, True
        return False, False

    def _execute(self, directory: Path, request: str) -> MayaResult:
        """出力先をファイルに分け、長い標準出力でも終了待ちを止めない。"""
        (directory / "request.json").write_text(request, encoding="utf-8")
        result = directory / "result.json"
        with (
            (directory / "stdout").open("wb") as out,
            (directory / "stderr").open("wb") as err,
        ):
            process = self._launch.start(directory, out, err)
            try:
                timed_out, exit_timed_out = self._monitor(process, result)
            finally:
                if process.poll() is None:
                    _stop(process)

        stdout = _text(directory / "stdout")
        stderr = _text(directory / "stderr")
        maya_log = _text(directory / "maya.log")
        cancelled = self._cancel.is_set()
        message = trace = None
        value = None
        if cancelled:
            message = "Maya の処理を中止しました。"
        elif timed_out:
            message = "Maya の処理が制限時間を超えました。"
        elif not result.is_file():
            message = "結果が保存される前に Maya が終了しました。"
        else:
            data = json.loads(result.read_text(encoding="utf-8"))
            message = data.get("error")
            trace = data.get("traceback")
            if not message:
                value = cast(JsonValue, data["value"])
        if not message and (
            (process.returncode and not exit_timed_out)
            or any(
                "* CRASHED in " in part for part in (stdout, stderr, maya_log)
            )
        ):
            message = (
                f"Maya が異常終了しました。終了コード {process.returncode}"
            )
        # 実行対象の print に含まれる文字列は Maya のクラッシュ判定に使わない
        stdout += _text(directory / "print.txt")
        stderr += _text(directory / "error.txt")
        log = self._launch.log
        log.write_text(
            f"[stdout]\n{stdout}\n[stderr]\n{stderr}\n[Maya]\n{maya_log}\n"
            f"[exit] {process.returncode} exit_timed_out={exit_timed_out}\n"
            f"{message or ''}\n{trace or ''}",
            encoding="utf-8",
            errors="replace",
        )
        return MayaResult(
            message is None,
            value if message is None else None,
            message,
            trace,
            stdout,
            stderr,
            log,
            time.monotonic() - self._started,
            process.returncode,
            timed_out,
            exit_timed_out,
            cancelled,
        )

    def _run(self, request: str) -> None:
        """終了時にはログを残し、引数・結果と個人設定の一時領域を片付ける。"""
        try:
            with tempfile.TemporaryDirectory(prefix="bd-maya-") as work:
                self._result = self._execute(Path(work), request)
        except Exception as exc:
            trace = traceback.format_exc()
            self._result = MayaResult(
                False,
                None,
                str(exc),
                trace,
                "",
                "",
                self._launch.log,
                time.monotonic() - self._started,
                None,
                cancelled=self._cancel.is_set(),
            )
            with self._launch.log.open(
                "a", encoding="utf-8", errors="replace"
            ) as file:
                file.write(trace)
        finally:
            with self._lock:
                self._accepting = False
            atexit.unregister(self._shutdown)
