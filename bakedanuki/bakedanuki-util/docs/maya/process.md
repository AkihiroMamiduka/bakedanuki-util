# Mayaの別プロセス実行

**工程6-17の設計案（未実装）**　操作中のシーンを開いたまま、別の Maya に Python の処理を
任せ、結果を受け取れるようにします。以下の例は `bd_util.maya.process` の利用イメージです。
実行方法と対応範囲は合意済みです。公開名、型注釈、例外と結果の扱いの詳細は実装時に確定します。

## 実行方法の選択

同期実行は完了まで待って結果を返します。非同期実行はプロセスを操作するオブジェクトを返し、
呼び出し元で処理を続けられます。どの形式でも起動、監視、終了処理を共用します。

| 実行対象 | 同期実行 | 非同期実行 | 選択の目安 |
| --- | --- | --- | --- |
| Python コード | `run_maya` | `start_maya` | 短い処理を文字列で渡す |
| Python ファイル全体 | `run_maya_script` | `start_maya_script` | `sys.argv` や `argparse` を使うスクリプトを再利用する |
| ファイル内の指定関数 | `run_maya_function` | `start_maya_function` | ファイルのパスと関数名を指定する |
| 関数オブジェクト | `run_maya_function` | `start_maya_function` | import できる関数を IDE の補完で選ぶ |

### コードやファイルを実行する

```python
from bd_util.maya.process import run_maya, run_maya_script

result = run_maya("from maya import cmds\nprint(cmds.ls(type='camera'))")
result = run_maya_script(
    r"D:\scripts\export_animation.py",
    "--start", "101", "--end", "200",
    scene_path=r"D:\scenes\cut001.ma",
)
```

コードは `command` に渡します。ファイル全体は `__name__` を `"__main__"` として実行し、
`sys.argv[0]` にスクリプトのパス、
`sys.argv[1:]` に後続の文字列を渡します。引数をスクリプトのグローバル変数に注入しません。

### 関数を実行して戻り値を受け取る

第一引数がファイルパスなら次の引数が関数名です。関数オブジェクトを渡した場合は、
直後から対象関数の位置引数として扱います。いずれも `*args` で複数の値を渡せます。
対象関数のキーワード引数は `kwargs` にまとめ、`batch` などの起動用引数と区別します。

```python
from bd_util.maya.process import run_maya_function, start_maya_function
from my_package.animation import get_joints

result = run_maya_function(
    r"D:\scripts\animation_tools.py",
    "export_animation",
    101,
    200,
    kwargs={"output_path": r"D:\export\cut001.fbx"},
    scene_path=r"D:\scenes\cut001.ma",
)

job = start_maya_function(get_joints, scene_path=r"D:\scenes\character.ma")
# 起動元で別の作業を進め、結果が必要になった時点で待つ
result = job.wait()
if result.success:
    print(result.return_value)
```

- ファイル内の関数を指定しても、読み込み時にトップレベルのコードが実行されます。
  直接実行時に限る処理は `if __name__ == "__main__":` の中に置きます。
- 関数オブジェクトから `__module__` と `__qualname__` を取得し、子の Maya でモジュールを
  import して関数を解決します。初期対応はモジュール直下の関数に限定します。ラムダ式、
  ローカル関数、インスタンスメソッド、Script Editor だけで定義した関数は対象外です。
- 関数の引数と戻り値は JSON で受け渡します。`None`、`bool`、`int`、有限の `float`、
  `str` と、それらを入れ子にした `list`・文字列キーの `dict` を扱います。
  `MObject` や Qt ウィジェットは渡せません。シーン上の要素はノード名などで指定します。

## 共通の起動オプション

| 引数 | 既定値 | 動作 |
| --- | --- | --- |
| `maya_path` | `None` | 操作中の Maya と同じインストール先の `maya.exe` を使う。別の実行ファイルを明示できる |
| `batch` | `True` | バッチモードで起動する。モデルパネルを使う場合は `False` を指定する |
| `visible` | `False` | GUI モードでのウィンドウ表示を制御する。デバッグ時は `batch=False, visible=True` を指定する |
| `scene_path` | `None` | 指定したシーンを Python の処理前に開く |
| `project_path` | `None` | 使用する Maya プロジェクトを指定する |
| `env` | `None` | 子プロセス用の環境変数を追加・上書きする |
| `isolated` | `True` | 起動元の個人設定と作業領域を分ける |
| `timeout` | `None` | 処理の制限時間を秒で指定する。省略時は制限しない |

個人設定を分離する場合も、実行先に必要な Python モジュールやプラグインを読み込めるようにします。
呼び出し元の環境変数や `Maya.env` は書き換えません。

## 結果の取得と終了処理

非同期実行では `is_running()` で実行中か確認し、`wait()` で同期実行と同じ形式の結果を
受け取ります。`cancel()` やタイムアウトの対象は、その呼び出しで起動したプロセスに限ります。
共通処理は Qt に依存させず、ツール側で完了通知や画面の更新を行います。

| 結果から確認する内容 | 属性案 |
| --- | --- |
| 処理の成否と関数の戻り値 | `success`、`return_value` |
| 例外発生時の原因と発生箇所 | `error_message`、`traceback` |
| 標準出力、標準エラー、ログの保存先 | `stdout`、`stderr`、`log_path` |
| 経過秒数、時間超過、終了コード | `elapsed_seconds`、`timed_out`、`exit_code` |

処理結果の受け取りと Maya 本体の終了確認を分けます。結果を保存した後に終了待ちが
長引いた場合も、処理の失敗と区別できるようにします。IDE から実行状態や結果の型を
辿れるようにし、ファイル指定と関数オブジェクト指定の両方を型検査の対象にします。

## アイコン撮影への導入

現在は [アイコン生成コマンド](ctrl_shp.md#開発環境の確認とファイル更新) を tools が
`QProcess` で非同期実行し、`mayapy.exe` で動く `generate_ctrl_shp_icons.py` が年版から
標準のインストール先を組み立てて撮影用 Maya を起動します。工程6-17-6で、この起動と監視を
共通化します。操作中の Maya と同じインストール先を使い、`isolated=True`、`batch=False`、
`visible=False` で専用ビューを使える状態にします。

対象形状の検証、撮影条件の適用、画像加工と配布ファイルの更新はアイコン生成処理が担います。
起動元の画面への通知と表示の更新は引き続き tools が担当します。

## 開発工程と検証の観点

| 工程 | 確認すること |
| --- | --- |
| 6-17-1 | 既存の起動処理を調査し、4種類の指定方法と同期・非同期の公開 API を整理する |
| 6-17-2 | 実行ファイルの自動解決と明示指定、環境の分離、プロジェクト・シーンの指定を確認する |
| 6-17-3 | バッチでコード、ファイル、両形式の関数を実行し、文字列引数、JSON の往復、例外や未対応の型を確認する |
| 6-17-4 | GUI の表示・非表示の両方で、描画の準備が整ってから処理できることを確認する |
| 6-17-5 | 非同期完了、起動失敗、キャンセル、処理中の時間超過、結果保存後の終了待ちを区別する |
| 6-17-6 | アイコン生成に導入し、対象形状の画像、失敗時のファイル保持、表示の更新を照合する |
| 6-17-7 | Maya 2025・2026・2027 で実行結果、型補完、ログと後始末、操作中の Maya への影響を総合確認する |

1回の起動で複数のシーンを処理したい場合は、渡すコードや関数内で順番にシーンを開きます。
複数シーンの進捗管理、並列実行、再開などを専用 API で扱う案は保留します。
