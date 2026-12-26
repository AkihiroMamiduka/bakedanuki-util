# AI Agent Guide

このファイルは、`bakedanuki-util` で作業する AI エージェント向けの作業仕様書です。

新しいチャットや別エージェントが作業を始めるときは、まずこのファイルを読んでください。

## Project Context

`bakedanuki-util` は、Autodesk Maya 用の Python ユーティリティパッケージです。

今後制作予定のリグシステムパッケージ `bakedanuki-rig` で使うために開発されています。その中でも、リグ専用ではなく他の Maya ツール開発にも使える汎用部分を `util` として切り出しています。

現状は v1.0.0 未満の開発中 API です。将来の設計と使いやすさを優先し、互換性維持よりも
改善を選んで、必要な破壊的変更を積極的に行います。安定した API 互換性の提供は
v1.0.0 以降を対象とします。

破壊的変更は原則として `0.x.0` の minor release で行い、`0.x.y` の patch release では
意図的に行いません。ネイティブノードの `typeName`、attribute 構成・名前・default 値、
計算仕様も v1.0.0 未満の変更対象ですが、一度公開した `MTypeId` は変更・再利用しません。
旧仕様と新仕様を共存させる場合は、新しい node type と未使用の `MTypeId` を追加します。

`bdCtrlShp_Gallery` は、形状や表示設定の組み合わせを閲覧する個人開発中のノードです。
この開発段階では既存シーンとの互換性を考慮せず、設計と使いやすさを
優先して名称・enum 番号・属性・形状仕様を変更します。互換スクリプト、旧 enum へ
戻すための手順、移行用ドキュメントは作成せず、説明とサンプルを現行仕様へ揃えます。
一度公開した `MTypeId` の変更・再利用を禁止する方針は維持します。

主な関心領域は次の通りです。

- Maya の DG / DAG ノード操作
- `NodeOperator`
- `AttributeField` / `AttrOperator` / `PlugOperator`
- `ModifierManager`
- `Nodes`
- `NodeCreator` / `ExistingNode`（`Nodes` の内部実装）
- extra attribute / `AddAttr`
- Maya API / `maya.api.OpenMaya`
- pytest による Maya 実行環境での検証

## Repository Layout

主な構成です。

- `bakedanuki/bakedanuki-util/python/bd_util`
  - パッケージ本体です。
- `bakedanuki/bakedanuki-util/python/bd_util/maya`
  - Maya 関連の実装です。
- `bakedanuki/bakedanuki-util/python/bd_util/maya/node`
  - ノード、modifier、NodeOperator 関連の中心です。
- `bakedanuki/bakedanuki-util/python/bd_util/_dev`
  - 開発用コードです。ノード生成スクリプトなどがあります。
- `bakedanuki/bakedanuki-util/python/bd_util/_test`
  - 古い手動テスト、ベンチ、Maya 上で直接実行する検証コードが残っています。
- `bakedanuki/modules`
  - Maya Module の `.mod` ファイルを配置します。
- `bakedanuki/installer.py`
  - Maya のビューポートへドラッグ&ドロップして、現在の Maya バージョン用 `Maya.env` に `bakedanuki/modules` を登録する導入補助です。
- `bakedanuki/uninstaller.py`
  - ビューポートへのドラッグ&ドロップで、実行元の `bakedanuki/modules` パスだけを現在の Maya の `Maya.env` から解除します。
- `bakedanuki/launchers/maya2025.bat` / `bakedanuki/launchers/maya2026.bat` / `bakedanuki/launchers/maya2027.bat`
  - 試用向けに `bakedanuki/modules` を `MAYA_MODULE_PATH` へ追加して対応バージョンの Maya を起動します。
- `tests`
  - pytest 化されたテストです。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator`
  - NodeOperator 周辺の設計メモです。
- `README.md`
  - 開発リポジトリとしての入口です。
- `bakedanuki/README.md`
  - Maya Module 配布フォルダとしての入口です。
- `bakedanuki/bakedanuki-util/README.md`
  - `bakedanuki-util` パッケージ本体の説明です。

## ネイティブノードの開発前に読む資料

- Maya C++ ノードの追加・変更・不具合調査を始める前に、
  [ネイティブノード開発ガイドの「最初に読む資料」](native/maya/docs/README.md#最初に読む資料) を確認してください。
- シェイプの描画・作成・削除・置換に関わるときは、実装前に
  [Viewport 2.0 描画ノードの開発指針](native/maya/docs/viewport2-guidelines.md) を読み、
  [描画ノードの回帰チェック](native/maya/docs/testing-debugging.md#描画ノードの回帰チェック) を検証計画に含めてください。
  特に、最初の描画より前にシェイプが削除される経路を確認します。

## Development Environment

前提環境です。

- OS: Windows
- Maya: Maya 2025 以降
- Python: Maya 2025 bundled Python 3.11.4 以降
- Shell: PowerShell
- Main checkout: `D:\develop\bakedanuki_dev\bakedanuki-util`

Maya 専用パッケージとして扱ってください。通常の Python だけで完結する前提にしないでください。

PowerShell で UTF-8 の Markdown を読むと文字化けして見えることがあります。文字化けに見えた場合は、まず UTF-8 指定で確認してください。

```powershell
Get-Content -Raw -Encoding UTF8 README.md
```

## Python Path And pytest

このリポジトリには package build 用の `setup.py` はありません。
`pyproject.toml` は Black の共通設定として使用します。

テストは `mayapy` で実行してください。通常の Python では Maya API が import できません。

pytestは`requirements-test.txt`に固定し、repository直下の`.test`へ
target installします。初回だけ次を実行してください。

```powershell
.\scripts\setup-test.cmd
```

既存環境を明示的に作り直す場合です。

```powershell
.\scripts\setup-test.cmd -ForceRecreate
```

Maya 2025でfull pytestまたは特定テストだけを実行する例です。

```powershell
.\scripts\test-pytest-maya2025.cmd
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\attr\test_extra_attr.py
```

`swig/python detected a memory leak ...` のような表示がテスト終了後に出ることがあります。pytest の終了コードが成功であれば、通常は非失敗ログとして扱ってください。

## Formatting

Pythonコードは`requirements-format.txt`に固定したBlackを使います。
Maya実行環境とは分離した`.venv-format`を使用します。
`format.cmd`は環境がない場合や、作成元の Python が削除されて
起動できない場合を検出します。環境がない場合は自動作成します。
既存環境の起動失敗は、制限環境によるアクセス拒否と破損を区別できないため、
勝手に削除せず`-ForceRecreate`による明示的な再作成を案内します。
事前に明示的に作成する場合は次を実行してください。

```powershell
.\scripts\setup-format.cmd
```

既存環境を明示的に作り直す場合です。

```powershell
.\scripts\setup-format.cmd -ForceRecreate
```

一括整形と整形確認です。

```powershell
.\scripts\format.cmd
.\scripts\format.cmd -Check
.\scripts\format.cmd -Check -Diff
```

対象は`bakedanuki`と`tests`以下、および`scripts/test_ui_maya.py`です。
外部由来のMaya API stubを置く`typings`は対象外です。
開発中に変更ファイルだけを確認する場合は`-TargetPath`でファイルまたはディレクトリを
指定できます。最終の`verify.cmd`は従来どおり全対象を確認します。

```powershell
.\scripts\format.cmd -Check -TargetPath tests\ui\test_float3_label.py
```

ノード生成器はBlackを直接importしません。
DG / DAG / node_attrを再生成した場合は、再生成後に`format.cmd`を実行してから
差分確認とテストを行ってください。

## Verification Policy

作業完了前の最終検証は、個別commandを組み立てず、必ず統一入口を使用してください。

```powershell
.\scripts\verify.cmd
```

通常の`verify.cmd`はBlack、3 versionのPyright contract、Maya 2025 full pytest、
3 versionのUI互換性test、`git diff --check`を順に実行し、途中の失敗で停止します。

`bdCtrlShp_Gallery` 専用テストは、通常の開発で必須とする検証範囲から外します。
本書のfull pytest、native test、UI互換性testは、既定ではこの専用群を
`deselect`した範囲を指します。`-IncludeNative`と`-Release`でも専用群は自動追加しません。
専用群を含める場合は各検証scriptへ`-IncludeControllerShape`、pytestを直接呼ぶ場合は
`--include-controller-shape`を明示します。専用テストファイルを明示指定した場合は、
そのファイルを追加flagなしで実行できます。

`bdCtrlShp_Gallery` 自体を変更する場合は、変更対象に対応する専用テストを明示して
確認してください。`bdUtilNodes` に含むコントローラー用 Cube 2種の契約は通常の検証対象です。
固定Cube研究の代替 DLL / Module ロードの契約テストは別の検証範囲で、
`verify.cmd -IncludeCubeResearch`によって追加します。

native plug-in、build script、配布binary、対応Maya versionを変更した場合です。

```powershell
.\scripts\verify.cmd -IncludeNative
```

リリース前は、3 versionのnative build/testに加えて、各versionのstaged plug-inを
必須にしたfull pytestを実行します。

```powershell
.\scripts\verify.cmd -Release
```

targeted pytestや個別scriptは開発中の切り分けに使用できますが、最終確認の
`verify.cmd`を省略しないでください。必要なMaya、pytest、toolchain、staged plug-inが
ない場合はskipせず明確に失敗させます。
開発中は対象を絞って確認し、編集・整形・差分確認を終えてから最終の`verify.cmd`を
実行します。通常の`verify.cmd`にはMaya 2025 full pytestと3 versionのUI互換性testが
含まれるため、切り分けが必要な場合を除き、同じ全件テストを直前に重複実行しません。
UIの対象限定実行には次の入口を使用します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_float3_label.py
.\scripts\test-ui-maya2025.cmd -Target maya -TestPath tests\maya\ui\test_settings.py
```

変更内容に応じた開発中の確認範囲です。

- README や docs のみ
  - `git diff --check -- <changed-files>` で十分なことが多いです。
- 小さな局所変更
  - 関連する targeted pytest を実行してください。
- `AttributeField`, `PlugOperator`, `AttrOperator`, `ModifierManager`, enum base など共有基盤の変更
  - 開発中は targeted pytest を実行し、最終の`verify.cmd`に含まれるfull pytestで広い影響を確認してください。切り分けが必要なら早めにfull pytestも実行します。
- DG ノード生成、node attr 解決、共通 import に関わる変更
  - 最終の`verify.cmd`に含まれるfull pytestに加えて、必要に応じてDGモジュールのimport sweepを検討してください。
- Pythonコードを変更した場合
  - 開発中は原則として`.\scripts\format.cmd -Check -TargetPath <changed-path>`で整形状態を確認してください。最終の`verify.cmd`では全対象を確認します。
- Qt facade、Window lifecycle、Maya UI adapterを変更した場合
  - 開発中は関連するUIテストを対象指定で実行し、最終の`verify.cmd`でMaya 2025 / 2026 / 2027それぞれのUI互換性テストを実行してください。
- ネイティブplug-in、build script、配布バイナリ、対応Maya versionを変更した場合
  - 最終確認に`-IncludeNative`を指定してください。
- `bdCtrlShp_Gallery` の仕様・描画を変更した場合
  - 関連する専用テストを明示して実行してください。専用群をまとめて含む最終確認は`-IncludeNative -IncludeControllerShape`を指定します。

CRLF warning はこの環境で出ることがあります。`git diff --check` が終了コード 0 なら、基本的には非ブロッキングとして扱ってください。

## Communication Policy

ユーザーとのやり取りは日本語を基本にしてください。

望ましい進め方です。

- まず現状を確認してから編集する。
- ユーザーが「調査のみ」「コード変更禁止」と言った場合は、絶対に編集しない。
- コード変更が許可されている場合は、提案だけで止まらず実装と検証まで進める。
- 作業中は短い進捗を挟む。
- 不明点が作業を止めるほどでなければ、妥当な仮定で進める。
- ユーザーは並行して開発していることがあるため、作業前に `git status --short` を確認する。
- 作業ツリーに自分が触っていない変更があっても、勝手に戻さない。
- 最終報告では、変更内容、検証結果、未実行の確認を簡潔に伝える。

ユーザーは実装の意図や API 設計の理解も大切にしています。必要に応じて、短く理由を添えてください。

## Git And Editing Policy

- ユーザーの許可なく commit / push しないでください。
- `git reset --hard` や `git checkout -- <file>` のような破壊的操作は、明示依頼がない限り禁止です。
- 既存変更を自分の判断で巻き戻さないでください。
- 手作業のファイル編集は `apply_patch` を使ってください。
- 生成ファイルや大きな機械的更新は、内容と理由を明確にしたうえで行ってください。
- 既存のスタイルに合わせ、無関係な整形やリファクタは避けてください。

## Coding Policy

このリポジトリでは、既存設計に寄せてください。

重要な方針です。

- Maya 専用パッケージとして割り切る。
- OpenMaya の実挙動を優先する。
- 推測で Maya API の意味を決めない。怪しい場合は `mayapy` で確認する。
- `bd_util` パッケージ内部の module 間 import は、`from bd_util.maya...` のような
  package top 起点ではなく、import 元の module を基準にした相対 import を使う。
  利用者向けサンプルやテストから公開 API を import する場合は、この制約の対象外とする。
- `cmds` / PyMEL より、可能な範囲で `maya.api.OpenMaya` を中心に考える。
- ただし Maya 標準挙動や undo の都合で必要な場合は、既存方針に従う。
- 共有基盤を触る場合は、影響範囲を広く見る。
- `NodeOperator`, `AttributeField`, `PlugOperator` の責務分離を崩さない。
- 速度改善は歓迎だが、読みやすさと既存 API の便利さを壊さない。
- コメントは必要最小限にする。

## IDE Completion And Type Hints

このパッケージでは、IDE のコード補完と型注釈を重要な API 品質として扱います。

ここでいう IDE 補完は、VS Code / Pylance / Pyright などの Language Server が、`.` アクセス時に候補を表示できる状態を指します。公開 API や具体クラスでは、意図せず補完候補が出ない状態を作らないでください。

重要な方針です。

- 公開 API は、可能な限りドットアクセス補完が効く設計にする。
- `NodeOperator` / `PlugOperator` / `AttributeField` / `Nodes` など、ユーザーが直接触る面では戻り値型が追えるようにする。
- 動的生成や `__getattr__()` を使う場合でも、必要に応じて `.pyi` stub、明示メソッド、`Generic`、型引数などで補完を補助する。
- 具象クラスで補完が失われた場合は、単なる表示上の問題として放置しない。API の使い勝手の不具合として扱う。
- 抽象基底クラス、内部 helper、意図的に型が未確定な generic base では、補完が限定的でも許容する。ただし、それが意図的な設計かどうかを判断する。
- 既存の補完を壊すリファクタは避ける。必要な場合は、代替の型情報を同時に用意する。
- `NodeOperator` のクラス参照と型注釈は `bdu.node_types` に統一し、`Nodes.types` は再導入しない。
  version 固有の型は `bdu.node_types.maya2027.Joint`、対応済み version の下限を
  指定する型は `bdu.node_types.maya2026_plus.Joint` のように module を明示する。
  `typing_maya_version="2026+"` は対応済みの Maya 2026 以降で共通する
  `bd_nodes.create` / `bd_nodes.existing` / `bd_nodes.create.with_transform` の補完対象を選ぶ。
  実行時の Maya や、`bdu.node_types` の型注釈 module は切り替えない。
- `bd_util/node_types/*.pyi` は生成物です。公開ノード型を変更するときは生成器を修正して
  再生成し、`tests/typecheck/public_node_types_contract.py` と version 別 contract を確認する。

特に、`node.attr.child` や `bd_nodes.create.composeMatrix(...)` / `bd_nodes.existing.decomposeMatrix(...)` のような主要な利用経路では、ユーザーが IDE 上で候補を辿れることを重視してください。

## Static Type Checking Practices

型警告を修正するときは、警告を消すこと自体ではなく、実行時の責務と型の境界を
一致させてください。

- `Any` や `# pyright: ignore` を広範囲へ追加しない。動的 API が避けられない場合は、
  `cast()` を import、Maya command、third-party package などの境界へ限定する。
- Maya command stub が実際の可変長引数より狭い場合は、実行方法を変えず、
  `cmds.setAttr` など対象 callable だけを正しい `Callable` へ cast する。
- PyMEL、cymel、cmdx など任意依存は、必要なら `importlib.import_module()` で
  実行時に読み込み、`Any` の伝播を adapter 内へ閉じ込める。
- override の引数名・引数型は基底 class と揃える。class 単位で共有する定数には
  `ClassVar` を使用し、mutable な instance variable と区別する。
- 実行されるべき抽象・未実装 method は `pass` で暗黙に `None` を返さず、
  `NotImplementedError` またはプロジェクト固有の例外を送出する。
- `_generated` 以下の型不備は生成ファイルの一括手修正で済ませず、可能な限り
  generator、template、または生成元の型解決を修正して再生成する。
- `pyrightconfig.json` の diagnostic を repository 全体で安易に無効化しない。
  個別抑制が必要な場合も対象 rule を明記し、抑制範囲を最小限にする。

通常の `.\scripts\typecheck-maya2025.cmd` は型・補完 contract を検証します。
実装ファイルや特定階層の警告を総点検するときは、対象 path を明示して実行します。
詳細なコマンドは `bakedanuki/bakedanuki-util/docs/maya/node_operator/testing.md` を
参照してください。

型チェック専用環境は初回に作成します。通常開発ではMaya 2025、対応version間の
PySide6 stub差分まで確認する場合は一括scriptを使用してください。

```powershell
.\scripts\setup-typecheck.cmd
.\scripts\typecheck-maya2025.cmd
.\scripts\typecheck-maya-all.cmd
```

## NodeOperator Usage Conventions

README や docs のサンプルでは、基本的に次の書き方を使ってください。

```python
import bd_util as bdu

mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)
```

`Nodes` の操作入口を保持するローカル変数と内部引数には `bd_nodes` を使います。
複数の入口を区別する場合は `bd_nodes_2026` など、用途を添えます。
ノード名の集合には `node_names`、NodeOperator の集合には `joints` など、
役割が分かる名前を使います。`Nodes` のクラス名、`MPxCommandBase.nodes`、
既存の公開 API の `nodes=` 引数は維持します。

```python
cmp_m = bd_nodes.create.composeMatrix(name="cmp_m")
mult_m = bd_nodes.create.multMatrix(name="mult_m")

cmp_m.outputMatrix.connect(mult_m.matrixIn[next])
mod.do_it_dg()
```

ノード作成、値設定、接続は `ModifierManager` に積まれます。可能なら最後に 1 回 `mod.do_it_dg()` / `mod.do_it_dag()` でまとめて実行する例にしてください。

接続は即時実行ではなく、`MDGModifier.connect()` に積む処理です。`ModifierManager` の履歴に入るため、その単位で undo / redo 対象になります。

接続元から操作する場合は `.connect()` / `.disconnect()` を使用します。
接続先から操作する場合は `.connect_from()` / `.disconnect_from()` を使用します。
接続・切断用の演算子 overload は提供しません。

```python
src.output.connect(dst.input)
dst.input.connect_from("src.output")
```

`bd_nodes.existing` はシーン上に既に存在するノードを包む入口です。

```python
node = bd_nodes.existing("existing_node")
```

`bd_nodes.existing` は内部で `ExistingNode` を利用します。
既存ノードを勝手に変更しないため、初期値では `auto_add_attr=False` です。

## Important Implementation Notes

- `ModifierManager` は `MDGModifier` / `MDagModifier` を管理します。
- `Nodes` は `NodeCreator` と既存ノードアクセサに同じ `ModifierManager` を渡します。
- `do_it_dg()` / `do_it_dag()` した modifier は履歴として閉じ、次の操作には新しい modifier を使う設計です。
- `undo_it()` は積まれた modifier を逆順に undo します。
- `redo_it()` は undo 済みの stack を順順に doIt します。
- `NodeCreator` は `bd_nodes.create` の内部実装です。`bd_util` のトップレベルには公開しません。
- `ExistingNode` は `bd_nodes.existing` の内部実装です。`bd_util` および `bd_util.maya.node` のトップレベルには公開しません。
- `node.multiAttr[next]` は Python builtin の `next` を sentinel として使い、次の空き logical index を取ります。
- docs では `bdu`, `bd_nodes`, `bd_nodes.create`, `bd_nodes.existing`, `matrixIn[next]`, 最後の 1 回の `mod.do_it_dg()` を優先してください。

## Documentation Policy

仕様を追加・変更した場合は、可能な範囲で docs も更新してください。

### Docstring とコード内コメント

手書きの Python コードでは、公開 API の使い方を IDE 上で確認できるようにします。
docstring とコード内コメントは日本語で書き、docstring の節見出しには Google style の
`Args:`、`Returns:`、`Raises:` などを使います。
補足事項は `Notes:` などの独自節を増やさず、短い本文にまとめます。

- 公開クラス・関数・メソッド・プロパティには、まず短い一文で役割を示します。
  一文で十分な場合は節を増やしません。
- 継承を中心とする手書きの型別クラスは、扱う属性の種類と役割を一文で示し、
  基底クラスの説明を繰り返しません。
- 本文・各節の説明文・コメントで引数や API の識別子に言及するときは、コードと同じ綴りを
  バッククォートで囲んで記します。識別子を和訳せず、似た引数の違いや併用条件も
  対象の識別子を明記して説明します（例: `start_frame` と `to_start_frame`）。
- `Args:` の項目名は Google style の構文に合わせて `name:` のように記し、
  バッククォートで囲みません。説明文で参照するときは `name` と記します。
- `Args:` には引数の制約、単位、既定値や `None` の意味を記します。
  `Returns:` には戻り値の意味、特に `bool` や `None` の条件を記します。
  `Raises:` には利用者が対処すべき、確認済みの例外条件を記します。
  戻り値が `None` の場合、原則として `Returns:` は不要です。
- 型注釈にある型を docstring へ繰り返しません。ジェネレーターには必要に応じて
  `Yields:`、公開データ属性には `Attributes:`、特殊な呼び出し方には短い
  `Examples:` を使います。
- Maya の操作が実行される時点、Undo、既存ノードへの影響、UI signal の発火条件や
  破棄時の扱いなど、利用時の判断に必要な副作用を優先して説明します。
- コード内コメントは、処理のまとまりごとに意図、順序、制約を短く説明します。
  既存の一行コメントも含め、冗長または実装と異なる記述は統合・修正します。
- 内部実装では、名前とコードから分かりにくい振る舞いを中心に記述します。
  Maya API の意味や例外を推測で断定せず、必要なら `mayapy` で確認します。
- `_generated*`、`node_attr*` と生成由来の薄いノードクラスには、個別の日本語説明や
  コメントを追加しません。生成ファイルを手編集せず、手書きの拡張メソッドには
  通常どおり docstring を記述します。
- `.pyi` を通る公開 API は、実装側の説明が IDE の hover と補完に表示されるかを
  確認します。生成 `.pyi` は直接編集しません。
- 公開 API の引数、戻り値、副作用を変更したときは、同じ変更で docstring を見直します。

主なドキュメントです。

- `README.md`
  - 初見向けです。短い利用例とパッケージの位置づけを重視します。
- [Cube を基にしたコントローラーシェイプの開発](native/maya/experiments/fixed_cube/README.md#cube-extension-guide)
  - Cube 2種の設計の経緯、拡張時の判断、速度比較の条件です。
- [塗りつぶし Cube の描画比較](native/maya/experiments/filled_cube/README.md)
  - F 版2種で採用した描画方式、Wireframe の仕様、ドラッグ・再生・一斉再表示の検証手順です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/README.md`
  - NodeOperator 周辺の現行仕様の入口です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/attributes.md`
  - Attribute / Plug / AddAttr 周辺です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/modifier_manager.md`
  - ModifierManager の設計です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/maya_versions.md`
  - Maya version別runtime schema、IDE補完、次version追加手順です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/generator.md`
  - ノード生成器の設計です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/testing.md`
  - テスト方針です。
- `bakedanuki/bakedanuki-util/docs/maya/node_operator/roadmap.md`
  - 今後の予定です。
- `bakedanuki/bakedanuki-util/docs/ui/README.md`
  - Maya UI共通基盤の現行仕様、導入手順、互換性確認です。

README のコード例は、実際にユーザーが好んでいる短い書き方に寄せてください。

## When In Doubt

迷ったら、次の優先順位で判断してください。

1. ユーザーの直近の指示
2. この `AGENTS.md`
3. 既存コードの実装パターン
4. `bakedanuki/bakedanuki-util/docs/maya/node_operator` 以下の設計メモ
5. Maya / OpenMaya の実挙動

特に Maya API の挙動に関わる場合は、推測より `mayapy` での確認を優先してください。
