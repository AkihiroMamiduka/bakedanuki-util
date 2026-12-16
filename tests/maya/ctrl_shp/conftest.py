# coding: utf-8
"""コントローラーシェイプを作成するテストだけで配布プラグインを使う。"""

import os
from pathlib import Path

import pytest


@pytest.fixture
def bd_util_nodes(new_scene, maya_cmds) -> str:
    """実行中の Maya に対応する配布プラグインを読み込み、登録名を返す。"""
    version = str(maya_cmds.about(version=True)).split(".", 1)[0]
    default_path = (
        Path(__file__).resolve().parents[3]
        / "bakedanuki"
        / "bakedanuki-util"
        / "plug-ins"
        / f"maya{version}"
        / "bdUtilNodes.mll"
    )
    path = Path(os.environ.get("BD_UTIL_NODES_PLUGIN_PATH", default_path))
    if not path.is_file():
        pytest.skip(f"配布プラグインが見つかりません: {path}")
    maya_cmds.loadPlugin(str(path), quiet=True)
    return path.stem
