# Testing

このプロジェクトでは、通常の検証を `pytest` に寄せます。

既存の `_test` 配下は、速度計測や手動確認用として残します。

## 推奨実行方法

最終検証は統一入口から実行します。

```powershell
.\scripts\verify.cmd
```

通常modeでは次を順に実行し、途中の失敗で停止します。

1. Black format check。
2. Maya 2025 / 2026 / 2027のPyright型contract。
3. Maya 2025のfull pytest。
4. Maya 2025 / 2026 / 2027のUI互換性test。
5. `git diff --check`。

native変更とリリース前の検証です。

```powershell
.\scripts\verify.cmd -IncludeNative
.\scripts\verify.cmd -Release
```

`-IncludeNative`は通常modeに3 versionのnative build/testを追加します。
`-Release`はその全項目に加えて、各versionのstaged plug-inを必須にしたfull pytestを
実行します。個別scriptは開発中の切り分け用で、最終確認では`verify.cmd`を使用します。

full pytest、native test、UI互換性testは、既定では`bdCtrlShp_Gallery`専用群を
`deselect`します。`-IncludeNative`や`-Release`もこの既定に従います。
専用群を含める場合は検証scriptへ`-IncludeControllerShape`を明示します。

```powershell
.\scripts\verify.cmd -IncludeNative -IncludeControllerShape
.\scripts\test-pytest-maya2025.cmd -IncludeControllerShape
```

pytestを直接呼ぶ場合のopt-inは`--include-controller-shape`です。
専用テストファイルを明示指定した場合は、そのファイルを追加flagなしで実行できます。
`bdCtrlShp_Gallery`を変更するときは、変更対象に応じて専用テストを選んで確認します。
この文書の過去の実行件数は当時の収集範囲による記録であり、現在の既定範囲とは異なる場合があります。

`bdUtilNodes` 内のコントローラー用 Cube 2種は通常の検証対象です。
研究用の代替 DLL と Module ロードの契約を `-IncludeCubeResearch` で追加します。
手順は[固定Cube研究](../../../../../native/maya/experiments/fixed_cube/README.md)を参照してください。

検証を特定versionへ限定する場合は、同じ入口へ`-MayaVersion`を指定します。

```powershell
.\scripts\verify.cmd -MayaVersion 2025
.\scripts\verify.cmd -IncludeNative -MayaVersion 2025
```

この指定ではPyright、full pytest、UI互換性testを指定versionだけで実行し、
`-IncludeNative`も指定した場合はnative build/testも同じversionへ限定します。
Blackと`git diff --check`の対象は変わりません。未指定時は従来どおりの検証範囲です。
単一versionの成功は全versionの検証完了を意味しません。リリース前は全対応versionを
確認するため、`-Release`と`-MayaVersion`の併用はエラーになります。

pytestは`requirements-test.txt`に固定し、repository直下の`.test`へtarget installします。
`verify.cmd`は環境がない場合に自動作成します。手動で作成・再作成する場合です。

```powershell
.\scripts\setup-test.cmd
.\scripts\setup-test.cmd -ForceRecreate
```

Maya 2025を基準にfull pytestまたはtargeted pytestだけを切り分ける場合です。

```powershell
.\scripts\test-pytest-maya2025.cmd
.\scripts\test-pytest-maya2025.cmd tests/maya/node/operator/attr/test_extra_attr.py
```

開発中は関連するtargeted pytestと変更ファイルのBlack確認を先に行います。
UIテストも`-Target`と`-TestPath`で対象を絞れます。編集と差分確認を終えてから
`verify.cmd`を実行すると、そこに含まれるfull pytestと3 versionのUIテストを
重複して走らせずに済みます。広い影響の切り分けが必要なときは、開発中にもfull pytestを
実行してください。

```powershell
.\scripts\format.cmd -Check -TargetPath tests\ui\test_float3_label.py
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_float3_label.py -Keyword copy
```

## Black format

BlackはMaya実行環境とは分離した`.venv-format`へインストールします。
初回セットアップでは`requirements-format.txt`に固定したバージョンを使用します。

```powershell
.\scripts\setup-format.cmd
```

`bakedanuki`と`tests`以下のPythonコードを一括整形します。

```powershell
.\scripts\format.cmd
```

ファイルを変更せずに整形状態だけ確認する場合は`-Check`を指定します。
実際の差分も確認する場合は`-Diff`を追加します。

```powershell
.\scripts\format.cmd -Check
.\scripts\format.cmd -Check -Diff
```

開発中は`-TargetPath`で変更したファイルまたはディレクトリだけを確認できます。
引数なしの一括整形・整形確認と、最終の`verify.cmd`の対象は変わりません。

設定はリポジトリ直下の`pyproject.toml`に置き、Python 3.11を対象にします。
VS CodeのBlack Formatterも`.venv-format`と同じ設定を使用します。
外部由来のMaya API stubを置く`typings`は一括整形の対象外です。

Generatorは生成コードを直接Blackへ依存させません。
ノードを再生成した場合は、生成処理の後に`format.cmd`を実行してから
差分確認とテストを行ってください。

## Pyright 型・補完 contract

`tests/typecheck/node_operator_contract.py`、
`tests/typecheck/node_operator_maya_version_contract.py`、
`tests/typecheck/public_node_types_contract.py` は、公開 API を利用したときに
Pyright が解決する型を `typing.assert_type()` で固定します。

現在は次の経路を検証します。

- `bd_nodes.create` / `bd_nodes.existing` の具体的な node 戻り値型。
- `typing_maya_version="2025" / "2026" / "2027"` と
  `"2025+" / "2026+" / "2027+"` ごとの `bd_nodes.create` / `bd_nodes.existing` /
  `bd_nodes.create.with_transform` の候補と versioned attribute schema。省略時は
  同梱の初期設定 `Maya2025Plus` と共通型を検証します。
- `typing_profiles` の全6プロファイルと、明示的な `None` の既定設定への解決。
- `AttributeField` の class access と instance access。
- compound child と alias の具体的な plug 型。
- enum plug と enum 定数。
- `multi[index]` / `multi[next]` の具体的な plug 型。
- `get()` の値型。
- `get()` / `set()` / `set_direct()` / `round()` が対応するplug型だけに存在すること。
- scalar plugの`keyframe.set_key()` / `set_keys()` / `insert_key()`、tangent変更・削除、
  変更methodの`None`戻り値とqueryの型。`set_keys()`の`(frame, value)` iterable入力と
  tangent引数、`get_keys()`の`list[tuple[float, float]]`戻り値の型。
- `get_key_data()` / `get_curve_data()`の範囲指定、`include_boundaries`、戻り値型。
  KeyDataの直接編集、JSON変換、`set_key_data()` / `set_curve_data()`、weighted操作の型と、
  廃止した`set_key_data(weighted=...)`引数の拒否。
- 単体`KeyframeManager`の`modifier_manager`引数と、廃止した`keyframe.set_direct()` /
  `keyframe.insert_direct()`および旧名`keyframe.set()` / `keyframe.insert()`の非公開。
- `bdu.node_types`から取得するNodeOperator classと、DAG traversalの
  `filter_type`に応じた具体的なtuple要素型。
- `bdu.node_types` のクラス名を list の要素型に使った場合の補完と、
  単一版・`+` 範囲 module の schema 型・利用可能なクラス名。
- `ancestors(until=...)` / `descendant_chain(until=...)`の、引数省略時と
  境界指定時で異なるoptional戻り値型。
- 存在しない属性や不正な引数が型エラーになること。

型エラーになるべき行は、対象の diagnostic rule を
`# pyright: ignore[...]` で指定しています。
`pyrightconfig.json` の `reportUnnecessaryTypeIgnoreComment` を有効にしているため、
誤用が型エラーにならなくなった場合も contract failure になります。

Maya API stub はリポジトリの `typings/maya` に同梱しています。
`pyrightconfig.json` の `stubPath` を通して Pyright / Pylance から参照されるため、
開発環境ごとに `maya-stubs` をインストールする必要はありません。

Pyright CLIはMaya環境へ常設せず、repository直下の`.typecheck`へ
target installします。初回だけ次を実行してください。

```powershell
.\scripts\setup-typecheck.cmd
```

通常開発ではMaya 2025を基準に実行します。

```powershell
.\scripts\typecheck-maya2025.cmd
```

Maya同梱のPySide6 stub差分も含めて対応versionを一括確認する場合は、
次を実行します。

```powershell
.\scripts\typecheck-maya-all.cmd
```

versionごとのscriptとして`typecheck-maya2025.cmd`、
`typecheck-maya2026.cmd`、`typecheck-maya2027.cmd`も使用できます。
各scriptは対象versionの`mayapy.exe`をPyrightの`--pythonpath`へ指定します。
期待する結果はそれぞれ `0 errors, 0 warnings, 0 informations` です。

型チェック環境が起動できない場合は、明示的に作り直します。

```powershell
.\scripts\setup-typecheck.cmd -ForceRecreate
```

このcontractは静的解析用で、Maya sceneを作成するruntime testではありません。
`typing_maya_version` は実行時には破棄され、実行Mayaの選択、version不一致検査、
node availabilityの変更には使われません。
runtime挙動は各versionの`.\scripts\test-pytest-maya2025.cmd`、
`.\scripts\test-pytest-maya2026.cmd`、`.\scripts\test-pytest-maya2027.cmd`で検証します。

`tests/dev/maya/node/operator/node/test_typing_config.py` は、配布の Python ディレクトリを
一時ディレクトリへ複製し、パッケージ標準値と外部の `stubPath` からの上書きを
実際の Pyright で検証します。元の同梱設定は編集しません。
全6プロファイルの上書き、明示引数の優先、`None`、node availability、attribute schema、
`existing` / `create.with_transform`、プロジェクト用テンプレートを確認します。
テンプレートは `pyrightconfig.json` の `stubPath` に指定された
`config/bakedanuki/typings` の配置で検証します。
この pytest も `.typecheck` の Pyright を使用するため、未導入の場合は
`setup-typecheck.cmd` で用意してください。最終の `verify.cmd` は先に型チェック環境を
検証してから full pytest を実行します。

### 実装ファイルの診断確認

`pyrightconfig.json` の既定の `include` は `tests/typecheck` です。
これは通常実行を公開 API の型・補完 contract に限定するための設定で、
`bd_util` の全実装を自動的に総点検する設定ではありません。

実装ファイルや特定階層の Pylance 警告を調べる場合は、同じ設定と Maya interpreter を
使い、対象 path を明示します。例えば `_test` 全体を確認する場合は次の通りです。

```powershell
.\scripts\typecheck-maya2025.cmd bakedanuki/bakedanuki-util/python/bd_util/_test
```

Mayaの解析interpreterを指定せずに通常のPythonやNode.js版Pyrightを実行すると、
stubは見つかっていてもMayaの実module sourceを解決できず、
`reportMissingModuleSource`が出ることがあります。
コードの型不備と混同せず、最終判定は上記の `mayapy.exe` を指定した方法で行います。

診断を修正するときは次を基準にします。

- `Any` は動的 import や Maya command など避けられない境界へ限定する。
- Maya stub の可変長引数が実 API より狭い場合は、対象 callable だけを
  `Callable` へ cast し、実行時の呼び出し方は変えない。
- optional dependency は実行時 import とし、未導入時の既存 fallback を保つ。
- `_generated` 以下は生成元を修正して再生成する。
- diagnostic rule の global 無効化は、通常コードの書き間違いまで隠すため避ける。
- 接続と切断には `.connect()` / `.connect_from()` / `.disconnect()` /
  `.disconnect_from()` を使用する。

## 現在の pytest 対象

`tests` 以下では、公開 API、NodeOperator、matrix 操作、開発用 generator を
次のように分けて検証しています。

### 公開 node API と modifier

- `tests/maya/node/test_nodes.py`
  - `Nodes` の公開範囲、`bd_nodes.create` / `bd_nodes.existing` の共有状態を検証します。
- `tests/maya/node/test_maya_version.py`
  - 実行中Mayaからのmajor version判定、sparse overlayの検索順、version固有nodeの
    availability、変更されたattribute schemaが実行Mayaへ追従することを検証します。
  - `typing_maya_version`を指定しないruntime経路で、新旧nodeの作成可否も検証します。
- `tests/maya/node/test_existing_node.py`
  - 既存 DG / DAG / shape node の自動判定と型別アクセスを検証します。
  - 作成APIへ公開しない `ikHandle` / `ikEffector` も具体型へ解決し、同じ
    `ModifierManager` を共有することを検証します。
  - constraint 系14種をMaya上で作成し、全型が同じ `ModifierManager` を共有する
    concrete transform 型へ解決されることを検証します。
  - field / emitter 系11種もMaya上で作成し、全型の concrete transform 型と
    `ModifierManager` 共有を検証します。
  - dynamics / deformer 周辺5種もMaya上で作成し、全型の concrete transform 型と
    `ModifierManager` 共有を検証します。
  - HIK 系5種もMaya上で作成し、`HikFKJoint` / `HikHandle` が `Joint` /
    `IkHandle` の concrete base を維持することも検証します。
  - scene / utility 系6種もMaya上で作成し、`LookAt` が `AimConstraint` の
    concrete base を維持することも検証します。
  - VarGroup 系5種もMaya上で作成し、作成不能な抽象native基底
    `BaseGeometryVarGroup` を型階層として維持することも検証します。
  - `ufeProxyTransform` / `unknownTransform` もMaya上で作成し、具体型解決と
    runtime-defined `ufePath` の静的fieldを検証します。
  - `unknownDag` もMaya上で作成し、`UnknownDag` への具体型解決、自動作成される
    親`Transform`、同じ`ModifierManager`の共有を検証します。
- `tests/maya/node/creator/test_node_creator.py`
  - node 作成、nodeType 解決、補完用 node 名を検証します。
  - concrete transform class が存在しても、allowlistにないtypeは
    `bd_nodes.create` へ公開しないことを検証します。
  - `unknownDag` の具体classを解決できても、汎用DAG作成APIには公開しないことを
    検証します。
- `tests/maya/node/creator/test_shape_with_transform.py`
  - transform と shape の一括作成、命名、親子関係、undo / redo を検証します。
- `tests/maya/node/creator/test_namespace_creation.py`
  - 未作成 namespace での作成・移動、相対名の予約時解決、DG / DAG の実行順、
    連続した改名と移動、予約前の入力検証、Undo / Redo を検証します。
- `tests/maya/node/creator/test_nodes_default_namespace.py`
  - `Nodes` の既定 namespace、個別指定と名前の優先順位、設定変更、
    `with_transform` と `animLayer`、無名作成の拒否を検証します。
- `tests/maya/node/creator/test_nodes_move_to_namespace.py`
  - 複数ノードの namespace 移動、混在入力、作成待ちノード、
    入力の事前検証、衝突時の Maya 命名、Undo / Redo を検証します。
- `tests/maya/node/modifier/test_modifier_manager.py`
  - DG / DAG modifierと`MAnimCurveChange`の実行順・undo / redoを検証します。
  - animation callbackが初回だけ実行されること、同じ実行境界の部分変更の復元、
    それ以前に成功した履歴の維持、pending操作の破棄を検証します。

### Attribute と Plug

- `tests/maya/attr/test_query.py`
  - Maya attribute 情報の取得と fallback を検証します。
- `tests/maya/node/operator/attr/test_extra_attr.py`
  - extra attribute の追加、型解決、値設定を検証します。
- `tests/maya/node/operator/attr/test_channel_state.py`
  - scalar / scalar compoundのChannel Box 3状態、全plug型のlock / unlock、
    queued / directの反映時期、undo / redo、compound child展開、multi element制約、
    呼び出し順、作成予約中nodeへの適用を検証します。
- `tests/maya/node/operator/attr/test_plug_capabilities.py`
  - 値操作、Channel Box公開状態操作、lock操作が、対応する具象plug型だけの
    runtime APIとして現れることを検証します。
- `tests/maya/node/operator/attr/test_keyframe.py`
  - `keyframe.set_key()`の実行、animCurve作成、query、単体MPlugからの使用、
    Maya標準のtangent挙動と予約方式の挿入・削除・tangent操作を検証します。
  - 対象がない場合の挿入エラーと編集・削除のno-op、カーブ全体の削除、
    `None`戻り値を検証します。
- `tests/maya/node/operator/attr/test_keyframe_undo.py`
  - 予約、既存キー更新、undo / redo、作成・改名待ちのplug、queryの再探索、
    角度・距離・時間の単位変換と予約後の単位変更を検証します。
  - 挿入・tangent変更・キー削除のundo / redo、共有カーブ削除の拒否、同じ予約列の
    設定から編集への順序、不正な引数やキーを設定できない場合のエラー、
    部分変更の復元も検証します。
  - キー削除後の空カーブ保持と、manager必須の変更操作を検証します。
- `tests/maya/node/operator/attr/test_keyframe_set_backend.py`
  - 初回カーブ作成のcmds経路と後続キーのAPI経路、予約した再接続・カーブ削除後の
    経路の再判定、unitConversionのある接続へのcmds委譲を検証します。
  - API / cmdsの途中失敗で同じ実行境界の変更を戻し、Undo / Redoでは初回の
    callbackを再実行しないことを検証します。
- `tests/maya/node/operator/attr/test_keyframe_set_equivalence.py`
  - numeric / unit / bool / enum属性で、公開`set_key()`と`cmds.setKeyframe()`の結果を比較します。
    weighted tangent、単位変更、breakdown、tangent lock、カーブのinfinity設定を含め、
    追加・上書きとUndo / Redo後の状態を検証します。
- `tests/maya/node/operator/attr/test_keyframe_set_keys.py`
  - `set_keys()`と`set_key()`の順次呼び出しを、未整列・重複時刻を含む入力で比較します。
    `(frame, value)`のpair列の捕捉、呼び出し入口の単位、空入力、不正な入力やgeneratorの失敗で
    バッチの一部を予約しないことを検証します。
- `tests/maya/node/operator/attr/test_keyframe_set_keys_backend.py`
  - バッチ内のカーブ取得・経路判定の再利用、新規作成後のAPIへの切り替え、bool・
    unitConversion・共有カーブ・layerでのcmds委譲を検証します。
  - API編集・再判定・後続cmdsの途中失敗で先行する変更を戻し、Undo / Redoでは
    初回のcallbackを再実行しないことを検証します。
- `tests/maya/node/operator/attr/test_scalar_sampling.py`
  - scalarの`sample_values()`の入力順・重複、型別の公開単位、UI単位変更、
    generatorの捕捉、不正入力、空入力、multi要素を検証します。
  - constraint・計算ノード・unitConversion・layer合成後の評価値と、
    constraint削除後の再キー設定からUndo / Redoまでを検証します。
  - 現在時刻・Undo履歴・保留中modifierを変更しないことと、ネストした評価時刻からの
    呼び出しや途中例外でも、元の評価コンテキストへ復帰することを検証します。
- `tests/maya/node/operator/attr/test_scalar_sampling_layers.py`
  - native / 本パッケージによる加算・Override layerの作成と初回キー設定直後に、TL / TA / TUの
    最初の1点・複数時刻・重複・範囲外のサンプルが正しい合成値になることを検証します。
  - キー再設定とUndo / Redo、weight・muteの変更、未接続の計算出力、driven curve越しの
    上流依存関係、lock・referenceされた対象の読み取りを確認します。
  - 正常時・例外時の外側の評価コンテキスト、現在時刻・選択・modified flag・Undo / Redo・
    保留中modifierとカーブデータの保持を検証します。無関係なノードへのdirty通知がないこと、
    空入力・不正入力でキャッシュを無効化しないことも対象です。
- `tests/maya/node/operator/attr/test_keyframe_data.py`
  - KeyData / AnimCurveDataのJSON往復、接線type・XY・lock・breakdown、weightedと
    infinity、単位・FPS変更後の復元を検証します。
  - 新規・既存・空カーブ、部分上書き、保留中の処理順、反復Undo / Redo、
    復元途中の失敗と既存履歴の保持を検証します。
  - キー間と範囲外の評価値、未対応接続・lockの拒否、layer付き属性のベース取得・復元、入力検証も対象です。
  - 変更可能なKeyDataの予約時再検証・コピー、予約後の編集、weighted間の適用と
    Maya標準変換の比較、未対応schemaの拒否、weighted取得・変更のUndo / Redoを検証します。
  - `tests/maya/mpx_cmd/test_command.py`では、カーブ復元・部分キー編集・weighted変更を
    1 commandとして実行し、MayaのUndo / Redoと失敗時rollbackも確認します。
    未接続・直接接続・pairBlend越しの復元と、layer上のベースカーブ自動作成も対象です。
- `tests/maya/node/operator/attr/test_keyframe_restore_creation.py`
  - ベース・明示ベース・加算・Override layerの未作成カーブへ、TA / TL / TUの詳細データを復元します。
    全置換・部分適用・空カーブでの作成、内部の仮キー除去、空キー列のno-opを検証します。
  - weightedの形状・単位、weightが0・mute時の生値復元、既存の手動キーを残す部分適用、
    同じbatchでのlayer作成・add_nodes / add_plugs・改名・復元を確認します。
  - ノード・接続・別軸・別layer・選択・現在時刻・履歴・保留中queryの保持、反復Undo / Redo、
    復元途中・後続失敗のrollback、実行時のlockと未登録属性の拒否を検証します。
  - constraint・driven key・空入力のpairBlend・blendWeightedを自動で組み替えないことを、
    layerなし・無関係なlayer・layer入力側の構成で確認します。
- `tests/maya/node/operator/attr/test_keyframe_clip.py`
  - 境界補完の既定値、既存キーだけの取得、片側範囲・同一境界・空カーブ・単一キーを検証します。
  - weighted / nonweighted、接線各種、単位・FPS、constant / linearの範囲外、
    cycle系の範囲外の拒否、JSON復元後の区間内評価値と反復Undo / Redoを検証します。
  - 元カーブ・scene node・選択・現在時刻・Undo / Redo・保留中処理・modified flagの保持と、
    成功・例外時の作業用カーブの解放を検証します。
- `tests/maya/node/operator/attr/test_keyframe_get_keys.py`
  - 実在キーの昇順取得、範囲の両端包含・片側指定・非キー端点、カーブ無し・空カーブ・
    カーブの有無によらない不正範囲の拒否を検証します。
  - TA / TL / TU / TTの公開単位、bool / enumもfloatのpairで返すこと、UI単位変更、
    `set_keys()`との往復と、予約を実行しないsnapshot取得を検証します。
  - カーブ型から単位を換算することと、constraintのdriverのキーを取得しないことを検証します。
- `tests/maya/node/operator/attr/test_keyframe_target.py`
  - query・挿入・削除・weighted操作で共通のチャンネル選択ルールを検証します。
    unitConversion・pairBlend・時間入力接続・無関係なlayerを許可し、driven keyやconstraintの
    driverを対象から除外します。共有出力、quaternion補間を拒否し、layer付き属性はベースを選びます。
  - queryと編集のlock / reference制約の違い、実行時の再接続、set→query→editの対象一致、
    Undo / Redoと同じbatchの先行変更のrollbackを検証します。
  - キー配列のelement・value・tangent、sparseな追加配列とcompoundの子属性について、
    予約後のlockを検出し、解除後には復元できることを直接接続・layer付き属性で確認します。
- `tests/maya/node/operator/attr/test_keyframe_channel.py`
  - Mayaがconstraint用に作るpairBlendでtranslate / rotateの全6軸を検証します。
    別軸・constraint driver・blend weightを変えず、取得・編集・削除・詳細復元を行います。
  - currentDriverとMayaのquery / setKeyframeの対象一致、blendWeightedのsparse入力index順、
    driven keyを通り越さないこと、単位変換係数のカーブを編集しないことを確認します。
  - 空カーブの取得・復元、入れ子のblend、保留中の接続変更、予約後の対象変更、
    Undo / Redoと失敗時rollback、対象のない復元で既存接続を保つことを検証します。
  - queryがscene、選択、現在時刻、Undo / Redo、modifier、modified flagを変更しないことと、
    未対応utilityで軸を推測せずエラーにすることを確認します。
- `tests/maya/node/operator/node/dg/test_anim_layer.py`
  - ベースと加算・Override layerの作成、rootの改名・名前衝突、複数layerでのroot共有、選択の保持を検証します。
  - 作成・weight設定・add_plugs / add_nodes・キー設定を1回のdo_it_dgで実行し、Undo / Redoを2往復します。
    作成待ちqueryは実行しないこと、TL / TA / TUの生カーブ値がnative操作と一致することを確認します。
  - PlugOperator / MPlug / 名前、NodeOperator / MObject / 名前、compound・sparse配列・非keyable、
    ノード自身のkeyable属性・dynamic属性と非対象の子孫・shape、byte / char等の除外を検証します。
  - 予約後の入力列変更、改名、ノード・属性の削除と同名再作成、同名DAG、作成待ちDGとdynamic属性、
    lock / reference、既存登録と重複、native失敗・黙示的な登録見送り・後続失敗でのrollbackを確認します。
  - `tests/maya/mpx_cmd/test_command.py`ではlayer作成・登録・キー設定のコマンド単位のUndo / Redoと、
    実行後失敗によるrollbackを検証します。評価時刻はMAnimControlで変え、検証自体でcmds.currentTimeの
    Undo履歴を追加しないようにします。型補完は共通・3 versionのnode_operator contractが対象です。
- `tests/maya/node/operator/node/dg/test_anim_layer_remove.py`
  - `remove_plugs()`の入力形式、compound・既存配列要素、重複・未登録のno-op、
    ベース・別layerのカーブ保持と対象layerのカーブ削除、Undo / Redoを確認します。
  - 同一batchでの登録・解除、改名と同一性、lock・reference・削除済み対象の事前拒否、
    Maya側の失敗・解除見送り・後続失敗時のrollbackを確認します。
- `tests/maya/node/operator/node/dg/test_anim_layer_remove_nodes.py`
  - NodeOperator / MObject / 名前、非keyableな明示登録とkeyable変更後の所属、複数node、
    同名DAG・子ノード除外、sparse配列、重複・未所属のno-op、先行予約の登録と作成待ちDGを検証します。
  - 全件のlock / reference検査、削除後の同名再作成、別layerとベースの保持、
    Undo / Redo、native失敗・解除見送り・後続失敗時のrollbackを確認します。
  - `tests/maya/mpx_cmd/test_command.py`の専用commandで両解除APIのMaya標準Undo / Redoと
    command失敗時のrollbackを確認します。
- `tests/maya/node/operator/attr/test_keyframe_anim_layer.py`
  - `anim_layer()`が元のmanagerを変更せず、plugとModifierManagerを共有することを検証します。
    BaseAnimation、加算・上書きlayer、登録済み属性、未作成・空カーブの対象解決を確認します。
  - layerを明示したMayaのキー設定と、生カーブの取得・挿入・接線・削除・weighted・詳細復元を
    検証します。別layer・別軸のカーブを保持し、合成値と生カーブ値を区別します。
  - layer名の入力検証、改名後の同一性、同名再作成、登録解除、lock / referenceの再検査と、
    保留中modifierをqueryで実行しないこと、変更のUndo / Redo・失敗時rollbackを確認します。
  - カーブ未作成時の詳細復元と所属の保持、find_anim_curvesの候補がlayer指定で絞り込まれないことを
    確認します。同名DAG・alias・sparse配列要素の区別と、pairBlendを併用した軸の選択も対象です。
    返却型と操作methodの補完は`node_operator_contract.py`で検証します。
  - `tests/maya/mpx_cmd/test_command.py`ではカーブ未作成のlayerへ直接、詳細復元・
    weighted変更・挿入・削除を1 commandで実行し、MayaのUndo / Redoと失敗時rollbackを確認します。
- `tests/maya/node/operator/attr/test_keyframe_default_layer.py`
  - layer未指定のキー設定・取得・挿入・接線変更・削除・詳細データ・weighted操作が
    ベース（root）layerを対象とすることを検証します。別layer・別軸・weightを保持します。
  - 選択layer・preferredと3種類のkeying modeからの独立、rootの改名、予約後のlayer作成と選択変更、
    layerなし・未所属属性、未作成・空のベースカーブ、lockの検査を確認します。
    無関係なlayerがあるsceneで、未所属のbool / enum / time属性へのキー設定も検証します。
  - カーブ未作成時の詳細復元とqueryの保留、Undo / Redo・途中失敗時rollback、
    queryの副作用がないこと、sample_valuesの合成値の保持を確認します。
- `tests/maya/node/operator/attr/test_curve_keyframe.py`
  - TA / TL / TUノードの明示指定、作成待ちqueryの拒否、改名・再接続・削除時のnode同一性、
    公開単位と予約時の時間単位、共有出力・時間入力・message接続を検証します。
  - 詳細データ・境界補完・JSON復元の共通処理、入力コピー、元カーブとmodified flagの保持、
    lock / referenceの再検査、全接続の削除前検査、反復Undo / Redoと失敗時rollbackを確認します。
  - layer内の生カーブ値と合成値を区別し、所属layerのlockを尊重します。
  - `tests/maya/mpx_cmd/test_command.py`は明示カーブの復元・weighted・キー編集を
    MayaのUndo / Redoと例外時rollbackで検証します。補完は`node_operator_contract.py`が対象です。
- `tests/maya/node/operator/attr/test_keyframe_discovery.py`
  - 全8型の具体wrapper、型filter、名前順、共有候補の重複排除と、driven key / time driverを
    通り越さない探索を検証します。layerのbase・加算・weight、mute / lock、constraint、
    world-space依存、別軸入力とmessage接続の扱いも確認します。
  - 未接続出力の依存入力補完、sparse array indexの区別と要素数の保持、scene / 時刻 /
    選択 / Undo / modifierへの副作用がないこと、改名・再接続後の明示編集を検証します。
    型filterと返却型、`.keyframe`の補完は`node_operator_contract.py`で検証します。
- `tests/maya/node/operator/attr/test_data_matrix.py`
  - typed matrix plugと`TransformMatrix`の連携、常に具体型を返す`get()`、
    未設定時の`ValueError`、分解値のcompound専用値型、flat 16要素 / 4行4列の
    sequenceによるdirect設定を検証します。
- `tests/maya/node/operator/attr/test_matrix_attr.py`
  - matrix plugの`TransformMatrix`取得と、`TransformMatrix` / `MMatrix` /
    `MTransformationMatrix` / matrix sequenceによるqueued値設定を検証します。
- `tests/maya/value/test_scalar_compound.py`
  - compound 専用値型の immutable sequence、component access、型ごとの
    equalityを検証します。
  - 浮動小数点numeric値型の同型加減算、scalar乗除算、符号反転、元の値の不変性、
    exactな戻り値型と、cross-type・要素積・unit / 整数値型の非対応境界を検証します。

### NodeOperator

- `tests/maya/node/operator/node/dg/test_plus_minus_average.py`
  - scalar / multi plug、alias、接続、enum 操作を検証します。
- `tests/maya/node/operator/node/dg/test_wt_add_matrix.py`
  - compound multi plug と次の空き logical index への接続を検証します。
- `tests/maya/node/operator/node/dag/test_parent.py`
  - DAG の親子操作、undo / redo、循環する親子関係の防止を検証します。
- `tests/maya/node/operator/node/dag/test_traversal.py`
  - `children()`の直接の子、child index順、Transform / Shape / `UnknownDag`の
    具体型解決、`ModifierManager`共有、未実行modifier、instancingを検証します。
  - `children()` / `descendants()`のShape除外、class-based type filter、
    派生classを含む判定と完全一致判定、filterを理由に探索範囲を狭めないことを
    検証します。
  - `ancestors()`の直接親からrootへの順序、world除外、具体型解決、未実行modifier、
    cacheなし、instanced nodeで保持pathを基準にすること、type filterを検証します。
  - `descendants()`のdepth-first pre-order、Transform / Shape / `UnknownDag`の
    具体型解決、未実行modifier、cacheなし、instanced subtreeのpath別再訪を検証します。
  - `descendant_chain()`が各階層で同じchild indexだけを選び、別indexへfallbackせず、
    TransformとShapeを区別しないことを検証します。
  - `ancestors()` / `descendant_chain()`の`until`境界がinclusiveであること、
    `MObject` identityによる比較、境界未発見時の`None`、未実行modifierを境界として
    認識しないことを検証します。
- `tests/maya/node/operator/node/dag/test_matrix.py`
  - DAG 間の relative / local matrix 計算を検証します。
- `tests/maya/node/operator/node/dag/transform/test_rotation.py`
  - Transform / Jointの回転集約と姿勢維持した回転値設定、全rotateOrderでの
    local matrix維持、undo / redo、lock・入力接続・keyframeの拒否を検証します。
- `tests/maya/node/operator/node/dag/transform/test_matching.py`
  - Transform / JointのDAG原点とworld姿勢のマッチ、world / local / objectの
    軸指定、offsetParentMatrix、全rotateOrder、undo / redo、lock・入力接続、
    shape source、instanced DAGの拒否、非ゼロrotatePivotでdst自身の位置を補償しない
    ことに加え、直接の子のworld姿勢・位置補償、Joint子の`rotate` /
    `jointOrient`選択、既定の非補償、no-op、非可逆な実効親行列の拒否、
    変更予約前の原子的な検証を検証します。
- `tests/maya/node/operator/node/dag/transform/test_aim.py`
  - Transform / Jointの属性別エイム姿勢設定について、Transform系operator／名前／座標の
    ターゲット、world / local座標、任意のエイム／アップ軸、アップ省略時の最短回転、
    rotate pivot、offsetParentMatrix、全rotateOrder、undo / redo、lock、
    instanced DAG、子補償を検証します。
  - 直接子エイムについて、Shapeを除外したTransform系子index、全直接子のworld姿勢・
    位置補償、親空間アップ方向、既定のエンド親合わせ、エンドのエラー選択、Joint子の
    既定`jointOrient`補償、入力エラー時の原子性を検証します。
- `tests/maya/node/operator/node/dag/transform/test_axis_remap.py`
  - 処理前の正軸から処理後の符号付き軸への対応方向、2軸から決定する右手系、属性別の
    `rotate` / `rotateAxis` / `jointOrient`設定、全rotateOrder、offsetParentMatrix、
    undo / redo、lock、no-op、子のworld姿勢・位置補償を検証します。
  - 3種類の処理前軸pair、処理後軸の全順列、全符号を組み合わせた72通りと、指定数、
    重複軸、未対応文字列、子補償optionの入力エラーを検証します。
- `tests/maya/node/operator/node/dag/transform/test_transform_round.py`
  - Transform / Jointの階層補償付き`translate` / `rotateAxis` / `rotate` /
    `jointOrient`丸め、
    補償ON / OFF、姿勢のみ／位置を含む補償、Joint子の`rotate` / `jointOrient`
    選択、全rotateOrder、pivot、offsetParentMatrix、非一様scale / shear、
    undo / redo、lock・入力接続、instanced DAG、`inheritsTransform=False`を
    検証します。
- `tests/maya/node/operator/node/dag/transform/test_transform_set.py`
  - Transform / Jointの`translate` / `rotateAxis` / `rotate` / `jointOrient`設定、
    sequence / 3 scalar入力、local / world空間、全rotateOrder、offsetParentMatrix、
    非一様scale / shear、既定の非補償、world姿勢のみ／位置を含む補償、Joint子の
    補償属性選択、ジンバルロック条件でのquaternion等価性、undo / redo、instanced DAGと
    非可逆な実効親行列の拒否、変更予約前の原子的な検証を検証します。
- `tests/maya/node/operator/node/dag/shape/test_create.py`
  - 親 Transform 必須の shape 作成、明示的な公開対象、同一 modifier での
    一括作成、undo / redo を検証します。
- `tests/maya/node/operator/node/dag/shape/test_generated.py`
  - concrete shape 81種の public / generated module 対応と import を検証します。
- `tests/maya/node/operator/node/test_process_speed.py`
  - Maya バージョンに応じた PyMEL 比較ベンチマークの実行可否を検証します。

### TransformMatrix

- `tests/maya/transform/matrix/test_transform_matrix.py`
  - matrixの入力、flat 16要素 / 4行4列のsequenceと形状検証、snapshot、
    keyword-only componentの既定値・部分指定・入力検証、回転順序名とMaya indexによる
    全Euler回転順序 / quaternionでの`composeMatrix` nodeとの等価性、compound専用値型に
    よる分解、`MMatrix`を含む左右の乗算、逆行列を検証します。

### Quat

- `tests/maya/value/test_quat.py`
  - identity / component / sequence / `MQuaternion` constructorとsnapshot、
    回転順序名とMaya indexによる全Euler回転順序、axis-angle、2-vector、matrixとの
    相互変換、raw lengthと状態照会、
    `MQuaternion`と一致する左右の積・逆元・共役・正規化・符号反転・slerp、
    raw equalityと`q` / `-q`の等価性、zero Quaternionの境界挙動を検証します。
- `tests/maya/value/test_scalar_compound.py`
  - `Quat`が`Double4`の派生型ではないことと、numeric値型のcomponent-wise演算が
    `Quat`へ波及せず、Quaternion積だけを維持することを検証します。

### 開発用 generator

- `tests/dev/maya/node/operator/node/test_generate.py`
  - AttributeField と内部 `_generated` package の生成 NodeOperator、公開 wrapper の生成・保護、安全でない nodeType の除外を検証します。
  - transform / shape のattribute queryが調査用node instanceを作らず、
    登録済みnode typeから静的に取得されることを検証します。
  - concrete transform のnative基底が生成済みの場合、そのclassを継承して
    基底attributeを重複生成しないことを検証します。
- `tests/dev/maya/node/operator/node/test_generate_existing_node_stub.py`
  - `bd_nodes.create` / `bd_nodes.existing` / `bd_nodes.create.with_transform` の型情報と、
    raw作成を公開するtransform系メソッドのstub生成結果を検証します。
- `tests/dev/maya/node/operator/node/test_version_schema.py`
  - 固定plugin profile、version別inventory、生成対象数、availability registryとの同期、
    Maya 2025のbaseline追加node、Maya 2026 / 2027の物理overlay全体を検証します。

version schemaとoverlayだけを切り分ける場合は、次を実行します。

```powershell
.\scripts\test-pytest-maya2025.cmd `
    tests\dev\maya\node\operator\node\test_version_schema.py
```

### 個別のコントローラーシェイプの照会

[`bd_util.maya.ctrl_shp`](../ctrl_shp.md) の工程3-1-1は、Maya 2025 / 2026 / 2027で
次の対象を検証しました。プラグインを必須にして実行する場合の例です。

```powershell
.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests\maya\ctrl_shp tests\maya\node\test_inspection.py
```

- `tests/maya/ctrl_shp` で配布プラグインの型一覧と形状定義を照合し、全形状の通常版と
  変形版を実際に作成して判定します。補助シェイプだけの親や複数候補、管理対象外の子、
  同名の親とインスタンス、相対名モードでの所属リグ、改名・削除・Undo後の再照会も対象です。
- 選択、Undo 履歴、未実行の操作を維持し、照会のためにプラグインをロードしないことを確認します。
  `tests/maya/node/test_inspection.py` は単一ノードの名前解決を共有する既存機能の回帰確認です。
- `tests/typecheck/ctrl_shp_contract.py` は役割別の取得結果、型を絞った後の
  `geoScaleX` と `showShape` などの補完を検証します。

### 通常版 Cube の一括作成

工程3-2の `tests/maya/ctrl_shp/test_ctrl_shp_edit.py` では、作成時だけプラグインが
ロードされること、相対名モードと入れ子の名前空間、親直下の名前の衝突、指定の重複、
既存の本体・補助・管理対象外の子と選択の維持を確認します。実際に参照した親、ロック、
複数経路の親、未対応の変更が混在した場合は編集を止め、対象と理由を確認します。
一括 Undo／Redo に加え、ロード失敗と DAG 操作直後の例外でも元の操作履歴を保つことを検証します。
`tests/typecheck/ctrl_shp_contract.py` で `ShapePreview` と各変更項目の型を検証します。

### 通常版 Cube の削除と再作成

工程3-3では Maya 2025 / 2026 / 2027 の `tests/maya/ctrl_shp` で各86件が通過しました。

- `test_ctrl_shp_edit.py` で唯一のシェイプを削除しても親が残ること、他の子と親の選択順、
  名前の衝突、既存の本体の維持、一括 Undo／Redo を確認します。参照、ロック、共有、接続、
  未対応の構成を含む削除の中止と、削除や設定の復元直後の例外による全件の巻き戻しも検証します。
  相対名モードで現在の名前空間を切り替えて再作成しても、入れ子の親の名前、階層、実体が
  維持されることを確認します。
- `test_cube_settings.py` で実ノードの属性と保持対象を照合し、表示単位を変えた後の値の復元、
  型・範囲・重複・短名の検証を行います。
- `tests/typecheck/ctrl_shp_contract.py` で `MainSettings` の取得と再作成時の指定を検証します。

### 通常版 Cube の属性編集の検証計画

[第4段階の属性編集](../ctrl_shp.md#第4段階-属性編集)のうち、工程4-1-1では
Maya 2025 / 2026 / 2027 で `tests/maya/ctrl_shp` の各91件が通過しました。

- `test_ctrl_shp_attributes.py` で Channel Box の区切りと表示順、表示設定を含む全78項目の型、
  初期値、数値範囲、enum 項目を実ノードと照合します。複合属性の子だけの指定、重複、
  ロック中の値、削除済みの本体、Undo／Redo 後の再照会、選択と履歴の維持も確認します。
- `test_cube_settings.py` で距離・角度の表示単位を変えても取得値と復元値が一致すること、
  `tests/typecheck/ctrl_shp_contract.py` でグループ、属性情報、現在値の型を検証します。

工程4-1-2では Maya 2025 / 2026 / 2027 で `tests/maya/ctrl_shp` の各124件が通過しました。

- `test_attribute_edit.py` で複数の親と属性の絶対値・相対値・初期化、一括 Undo／Redo、
  名前空間をまたぐ全78項目の変更、複合親と子のロック・接続、参照や未対応の本体の除外、
  FocusBoundingBox の維持、表示単位、削除・再作成後の復元を確認します。
- `test_attribute_edit_validation.py` で不正な値と一部だけの範囲超過、反復加減算の端点、
  型・単位・enum の非互換、同値と空の操作、準備時の外部変更、DG 実行中の失敗と
  直前の履歴保持を検証します。
- `tests/typecheck/ctrl_shp_contract.py` で編集可否・除外理由・各操作の結果の型を確認します。

工程4-2-1では `tests/ui/test_collapsible_group.py` で見出しの開閉、入力値や非表示状態の維持、
右クリックメニュー、一括操作の範囲、展開状態の保存・復元を検証します。
`tests/typecheck/ui_contract.py` で内容領域、開閉操作、メニューの戻り値の型を確認します。

工程4-2-2では `tests/ui/test_maya_attribute_row.py` で数値、整数、bool、enum、string の表示、
公開単位と表示単位での入力、Step変更と値の増減、Undo、再接続と旧Bindingの終了を検証します。
`tests/typecheck/ui_contract.py` で入力要求と行の公開型を確認します。
`bdChannelBox` の既存テストでは状態帯、複数属性編集、再利用時の通知と選択の切り替えを確認します。

[工程4-7-1・4-7-3の値操作 API](../ctrl_shp.md#工程4-7-四則演算入力と倍率編集)は
`tests/typecheck/ctrl_shp_contract.py` と `tests/maya/ctrl_shp` で検証します。

- 改名後の公開 API の型と戻り値、各本体の現在値を基準にした乗算、一括 Undo／Redo を確認します。
- 0倍、負の倍率、1倍での履歴維持、整数の丸め、ロック・入力接続の除外を検証します。
  反転結果が範囲を外れる場合、−1倍は全体中止、`negate_values` は該当項目だけ除外とします。
- `divide_values()` で整数の 3 を 6 で割ると 1 になること、編集可能な属性のゼロ除算では
  `ZeroDivisionError` が発生して全件の値と履歴を維持することを確認します。
  `can_negate_values()` は 0、範囲外、bool、enum、ロックなどを除き、値を変更できる対象の有無を調べます。

工程4-7-2の[共通 SpinBox](../../ui/README.md#四則演算入力と倍率編集)は
`tests/typecheck/ui_contract.py` と `tests/ui/test_spin_box_arithmetic.py` で検証します。
`tests/py/test_arithmetic.py` では `calculate_arithmetic()` の戻り値の型、整数の丸め、
不正な入力とゼロ除算の例外を確認します。

- **4-7-2**　初期 OFF と `arithmetic_enabled=True` の違い、標準処理と独自処理の切り替え、
  表示単位の加減算、丸め前の実値を使った乗除算、整数の四捨五入、範囲外の扱いを確認します。
  `-2` と `-=2` の区別、貼り付け、Enter・フォーカス移動での一度だけの通知も検証します。
  Esc、不完全な入力、ゼロ除算、入力元の付け替えでは演算を通知しません。
- **4-7-3**　tools 側の `bdCtrlShpEditor` で未選択行の単独編集、単位の異なる行の乗除算、
  `*=-1` と「正負を反転する」の範囲外の扱い、一括 Undo／Redo を確認します。
- **4-7-4**　[`MultiplierDrag`](../../ui/README.md#中ボタンドラッグによる倍率編集) の
  `tests/ui/test_multiplier_drag.py` で属性名・値欄からの開始、正の倍率と表示、Shift による微調整、
  共通範囲での制限、開始位置への復帰、確定・取消、Step 欄・Slider との共存を確認します。
- **4-7-5**　tools 側の `bdCtrlShpEditor` で、開始時の各実値からの再計算、全対象に共通の
  倍率の上下限、Esc での復元、1操作1回の Undo／Redo を確認します。
- **4-7-6**　[`ValueDrag`](../../ui/README.md#valuedragによる属性名のドラッグ編集) の
  方向判定と移動量を `tests/ui/test_value_drag.py` で検証します。以下の距離は論理pxです。
  マウス・ペンタブでの操作感は各ツールへの導入時に実機で確認します。
  - 左ボタンで6 px未満はクリック、横6 px・縦4 pxは編集、横6 px・縦5 pxは範囲選択です。
    判定後に方向を変えても操作は固定され、押下時のCtrl・Shiftは選択を優先します。
  - 判定までの移動を含め、数値・Enumは左右10 pxで1段、編集開始後のShift中は100 pxで1段です。
    中ボタンは左右150 pxで0.5倍・2倍、Shift中は1,500 pxです。Shiftの切り替えだけでは値を変えません。
  - BoolはShift中も−10 pxでOFF、＋10 pxでON、±9 pxで各開始値に戻ります。
    段数・ON／OFF・代表項目名・倍率の表示が実際の操作に対応し、確定と取消が重複しないことを確認します。
- **4-7-7**　[`ValueDragEdit`](../ctrl_shp.md#段数移動と真偽値のプレビュー) の
  `tests/maya/ctrl_shp/test_value_drag_edit.py` で属性ごとの刻み幅と上下限、混在した Bool の復元、
  飛び番や定義の異なる Enum の移動、外部変更の保護、確定・取消と Undo／Redo を確認します。
  `bdCtrlShpEditor` では、選択済み行と未選択行、Step 欄のない数値行、属性名からだけ始まる
  ドラッグ編集と、値欄の文字選択・ホイール・Slider 操作の共存を検証します。
- **4-7-8**　`tests/maya/ui/test_plugs_value_edits.py` で [`MayaArithmeticEdit`](../../ui/plugs_binding.md#異なる属性群を一操作で編集する)
  の各実値からの計算、整数の丸め、範囲超過・0除算時の全件中止を検証します。
  `test_connected_plugs_binding.py` で Auto Key の ON／OFF、時間カーブ、Animation Layer、
  SDK の編集経路と Undo／Redo を確認します。
- **4-7-9**　[`MayaPlugsDragEdit`](../../ui/plugs_binding.md#属性名のドラッグ編集と正負反転) の段数・倍率・真偽値・列挙の
  仮反映と取消、正負反転の個別除外、確定時の Undo／Redo を確認します。
  `bdChannelBox` のアニメーション属性でも四則演算入力と同じ編集経路を検証します。

#### 工程4-8の総合確認

共通 UI と利用側を組み合わせるテストは `bakedanuki-tools` で実行します。
Maya 2025／2026／2027 の各 mayapy で次の2件を確認しました。

- `test_stage4_edit_recreate_and_resume` では、2つの通常版 Cube を倍率編集し、
  描画とカラーの一括入力、代表と非代表への外部変更を続けます。`None` 経由の再作成、
  削除と再作成それぞれの Undo／Redo で、本体ごとの値と表示が一致することを検証します。
  作り直した本体への演算入力と外部変更も対象です。
- `test_editor_and_channel_box_lifecycle` では、同名・同単位の属性に異なる Step を設定し、
  tools と util を reload した後も値が独立していることを検証します。
  旧 Binding の破棄、片方のツールを閉じた後の外部変更、両方を閉じた後の
  transform と Cube のコールバック数を照合します。

本体の応答性は tools の `scripts/measure_stage4_maya.py` で測ります。
`MayaAttributeRow` の導入直前（util `52d3622d`）と直後（`98719e2b`）、
ドラッグ操作の導入後（`ada9135c`）で、`bdChannelBox` の初回表示、同じ型の1件・100件・
1,000件の選択切り替え、連続入力、外部変更の反映を比較します。両リポジトリの組み合わせ、
`bdCtrlShpEditor` の測定条件と結果は tools の `docs/testing.md`「工程4-8の応答性の比較」にまとめました。
3バージョンとも値と表示の照合、ツールの破棄まで完了しました。結果保存後の Maya 本体の
終了待ちはタイムアウトしました。空の Maya 2025 でも再現し、原因は未特定です。

#### 工程4-9の検証計画

[属性編集の高速化](../ctrl_shp.md#工程4-9-属性編集の高速化)では、各変更の前後で
同じシーン・選択順・操作を使います。Maya 本体での目標時間と standalone での予備計測は
`bakedanuki-tools` の `docs/testing.md`「工程4-9の検証計画」に分けて記録します。

| 工程 | 共通処理で確認すること |
| --- | --- |
| 4-9-1～3 | 代表が同じ場合と変わる場合の Binding 生成数、行の再接続数、監視数、所要時間を比較する。未確定入力の取消、確定 Step と入力先の維持、旧対象から遅れて届く通知を確認する。 |
| 4-9-5 | 単一・混在・本体なしで形状と各候補の可否・理由を照合する。表示後にロックや同名再作成があっても、古い状態で変更しないことを確認する。 |
| 4-9-6 | 数値入力とドラッグの開始・移動・確定を別々に測る。ロック・入力接続の除外、範囲外や途中失敗時の復旧、取消、1操作の Undo／Redo を検証する。 |
| 4-9-7～8 | 再表示時の値・単位・編集可否、選択変更や終了・reload 後の監視解除を確認する。共通部品を変更した場合は `bdChannelBox` の入力・選択切り替えと外部変更への追従も比較する。 |

UI を開かない Python API でも、個別の照会・事前確認・編集が最新のシーンに対して働くことを確認します。
繰り返し測っても効果が小さく、接続や状態管理が複雑になる案は見送ります。

##### 工程4-9-1の計測と比較

計測と比較は `bakedanuki-tools` のリポジトリ直下で行います。次は Maya 2025 の例です。
2026・2027 でもバージョンを指定して実行できます。

```powershell
.\.venv-format\Scripts\python.exe scripts\measure_stage4_maya.py 2025 --standalone
.\.venv-format\Scripts\python.exe scripts\compare_stage4.py BEFORE AFTER --parts
```

`BEFORE` と `AFTER` には変更前後の `result.json` を指定します。Maya のバージョン、
実行環境などの計測条件を揃え、ほかの負荷の高い検証と時間を分けます。

- standalone では tools が計測中だけ util の処理も計時します。`--parts` で時間と回数を
  確認します。呼び出し元の時間には内側の処理も含まれるため、各項目の時間は重複します。
- 登録数を10件と1,001件に変え、1件の選択切り替えを比較します。代表を固定した選択変更と
  別の Cube への切り替えを区別します。1,001件登録時は1件・100件・1,000件の選択と入力、
  外部変更の反映を確認し、属性名の左・中ボタンドラッグは開始・移動・確定に分けます。
- Maya 本体では `--standalone` を外し、処理ごとの計時を加えずに操作全体を測ります。
  本体の結果は本体同士で比較します。条件と実測値の詳細は tools の `docs/testing.md` を参照してください。

##### 工程4-9-2の同一 Binding での入力取り消し

`tests/ui/test_maya_attribute_row.py` では数値欄で `set_source()` の呼び直しを検出し、
通常入力・演算・Stepの下書きを破棄しても、書き込みやUndo履歴が増えず、同じ Binding の
通知と委譲先が有効であることを確認します。文字列のフォーカス移動、Bool・Enumの候補を
閉じる操作、Sliderの連続編集の終了とUndoも対象です。tools 側の `same_2` では
`MayaAttributeRow.set_binding` と `PlugsStore._register_callbacks` がいずれも0回であること、
`select_1` では別の代表の監視を開始することを確認します。

##### 工程4-9-3の代表変更

- `tests/ui/test_maya_attribute_row.py` で `try_set_binding()` の戻り値と書き込み先を確認します。
  範囲の異なる行と終了済みの入力元では旧接続が残り、`set_binding()` は従来どおり例外を送出します。
- `tests/ui/test_numeric_view_source.py` で同値・異値の切り替え、未確定入力の取り消し、
  旧入力元の遅延通知、Viewの破棄を確認します。連続編集の終了時に再入する場合も対象です。
- `tests/maya/ui/test_connected_plugs_binding.py` で初回接続時のタイマー生成、切断・再接続・
  破棄を確認します。監視しない一括処理では生成されないことも `test_bulk_plugs.py` で確認します。
- tools の `select_1` では、59行の `can_reuse_binding` が118回から59回に減り、
  新しい Binding の生成・監視登録は各59回のままかを確認します。従来の `set_binding` と
  今回の `try_set_binding` はそれぞれ適合判定を含みます。`same_2` ではどちらも0回です。

##### 工程4-9-5の形状照会

- `tests/maya/ctrl_shp/test_ctrl_shp_edit.py` で、[`ShapeQuery`](../ctrl_shp.md#形状表示と複数候補の事前確認) の
  対象なし、異なる指定方法で重複する親、インスタンスの最初のパスを確認します。
  本体あり・なしの親2件で作成・削除・未対応の3候補を調べても `inspection._inspect` は計2回です。
  変更内容と理由は単独の `preview_shape()` と照合します。
- 表示後に本体をロックし、別の親を同名で作り直して未対応の本体を付けた場合も、
  `set_shape()` が両方の問題を検出して全件の削除を中止し、Undo 履歴を増やさないことを確認します。
- tools の `select_1000` では、形状欄と候補判定を合わせて `inspection._inspect` が
  2,000回から1,000回に減ることを確認します。選択と編集は別々に計測します。

##### 工程4-9-6の一括編集とドラッグ

- `tests/maya/ctrl_shp/test_attribute_edit_validation.py` で、事前確認後に別の本体が
  追加された場合、実行時の再確認で一括編集を中止し、他の親にも変更が残らないことを確認します。
- `test_value_drag_edit.py` で、ドラッグ中の親の変更や祖先のインスタンス化、RGB の親属性の
  ロック・入力接続を検出し、復元できる値だけを戻すことを確認します。共有された本体は
  一括編集からも除外します。既存の属性型・単位、外部変更、取消、Undo／Redo のテストも実行します。
- tools の計測では汎用の `inspection._inspect` と編集用の `attribute_edit._resolve_cube` を
  分けて集計します。1,000件すべてを変更する `input_1000` では後者が事前確認と実行時に
  各1,000回です。ドラッグは開始・移動・確定の順に1,000回・0回・1,000回です。
  移動中は保持した本体とプラグで状態を検証します。

##### 工程4-9-7の非表示行と再表示

tools の `scripts/measure_stage4_maya.py` に `--visibility` を付け、全展開、Axis と Offset
だけの展開、描画方式 Line／Fill の選択変更と、Transform の再展開、Fill から Line への変更を
別々に測ります。`--standalone` 併用時は `ShapeAttributes._bind_row` の回数も比較できます。

tools の `tests/maya/test_bd_ctrl_shp_editor.py` で、閉じた行の Binding が破棄され、
開いたままの行の監視が維持されること、再展開で新しい代表の値・単位・ロック状態と
保存した Step を取得することを確認します。旧 Binding を破棄した属性行も
[`try_set_binding()`](../../ui/README.md#行の再利用) で再利用できます。
開閉や表示条件の判断は tools が行い、共通部品の接続・破棄の仕様は維持します。

##### 工程4-9-7の追加検証

[追加計画](../ctrl_shp.md#工程4-9-7の追加計画)の各段階で、tools 側から次の操作を確認します。
接続を作った回数と、操作後に監視を続けている属性数は分けて記録します。

- **4-9-7-1**　Fin・Part・Wide の OFF 時に詳細行を隠します。この工程では `partType` の監視が
  残っていたため、通常版 Cube の形状を全展開して3つとも OFF にすると表示46行、監視47行でした。
  tools のテストで各本体の値の保持、再表示時の外部変更の反映、未表示の属性を含む
  グループ初期化と Undo／Redo を確認します。util の属性定義と Binding の仕様は変わりません。
- **4-9-7-2**　Part が閉じているか OFF のときは `partType` の監視も外します。
  形状を全展開して3つとも OFF の場合は46行、Axis と Offset のみでは9行を表示・監視します。
  Draw と Template は開閉の全4通りを試します。Draw だけを閉じた状態では `drawStyle` の
  外部変更に Template の `rateTmp` と `invertTmp` が追従し、両方を閉じると監視は0件になります。
  Draw Override を閉じるとカラータブの監視は0件です。再展開では現在の代表の方式に合わせ、
  インデックスなら3行、RGB なら6行を接続します。ツリーの色見本の監視は別に継続します。
- **4-9-7-3**　tools の計測で `--tabs keep` と `--tabs release` を別々に実行します。
  同じ選択で形状 → カラー → 描画 → 形状と往復し、初回表示と再訪を分けます。
  `--standalone` 併用時は `PlugsStore.refresh` と `ShapeAttributes._bind_row` を使い、
  非表示中の再読込とタブ復帰時の接続を数えます。解除案は非表示中の属性変更による再読込を
  省けますが、毎回の往復で全展開時76行、形状を Axis と Offset に絞っても26行を再接続します。
  3版とも往復の中央値は維持案の方が短く、共通の Binding や通知処理は変更していません。
  tools のテストでは両案で復帰後の代表・単位・ロック・入力接続・値・Step を照合します。
  採用した維持案ではタブ往復と reload の前後でノードのコールバック数を比較し、
  旧世代の Binding が破棄され、終了後の監視数が起動前に戻ることを確認します。

##### 工程4-9-8の総合比較

[工程4-9-1](#工程4-9-1の計測と比較)の基準（tools `f0caaf1`、util `01a349ac`）と、
工程4-9-7-3までを反映した版（tools `89052a8`、util `feb4d938`）を比較しました。
通常版 Cube の初期値で形状タブを全展開し、1,001件を登録しました。
全グループを開いていても、Fin・Part・Wide が OFF のときに詳細行を隠す効果が含まれます。

**standalone の処理内訳**　各7回の中央値（ms）を改善前 → 改善後の順に示します。
接続時間は `ShapeAttributes._bind_row` の累計で、1件選択に含まれます。

| Maya | 別の Cube を1件選択 | そのうち行の接続 | 代表を固定した2件選択 | 1,000件に入力 |
| --- | ---: | ---: | ---: | ---: |
| 2025 | 77.5 → 36.1 | 57.8 → 29.8 | 48.5 → 4.6 | 104.8 → 40.9 |
| 2026 | 79.4 → 39.0 | 57.8 → 32.3 | 50.5 → 5.9 | 122.8 → 46.6 |
| 2027 | 69.1 → 38.4 | 43.2 → 30.3 | 28.2 → 4.9 | 100.8 → 47.3 |

- 代表の変更時は接続が59行から46行に減り、代表固定時は59行の再接続がなくなりました。
  代表固定時も46行で `discard_pending_input()` を呼び、未確定の入力があれば破棄します。
  `bdChannelBox` の1,000件選択時は
  改善前後とも `set_binding()` が10回、`PlugsStore._register_callbacks()` が10回です。
- 1,000件選択時の `inspection._inspect()` は2,000回から1,000回に減りました。
  一括入力では `attribute_edit._resolve_cube()` で本体を絞り、事前確認とコマンド実行時に
  各1,000件を検査します。ドラッグ中の移動では開始時の本体とプラグを使い、確定時に再検証します。

**操作結果の照合**　両ツールで選択順、代表の表示、入力後の全件の値と外部変更への追従を確認します。
エディターの左・中ドラッグは仮反映中の Undo 履歴と確定後の1回の Undo／Redo も確認します。
tools の `test_bd_ctrl_shp_editor_lifecycle.py` では、両ツールが同じ属性に設定した別々の Step、
reload 時の旧 Binding の破棄、片方を閉じた後の通知、両方を閉じた後の監視数を照合します。

**Maya 本体との違い**　Maya 2025 の `bdChannelBox` で1,000件を選択する時間は、
standalone で43.8 → 43.8ms、本体で70.2 → 88.7msでした。両版を再計測した場合も、
実行順を入れ替えて `bdChannelBox` だけを測った場合も本体では時間が延びました。
共通の属性行の接続回数だけでは説明できず、原因は未特定です。
目標判定、再計測の条件と終了状態は tools の `docs/testing.md`「工程4-9-8の総合比較」に記録しました。

#### 工程4-10の検証計画

[工程4-9-8の総合比較](#工程4-9-8の総合比較)を出発点に、tools 側で計測条件を揃えます。
Maya 本体での応答時間と standalone での処理内訳を分け、個別の試行と中央値、最小・最大を残します。
処理別の時間には内側の呼び出しも含まれるため、重複する区間は合算しません。

**4-10-1～2　bdChannelBox**　Maya 2025 本体で、ツールを開かない場合と
工程4-9の改善前・改善後の `bdChannelBox` をそれぞれ開いた場合の3条件を比較します。
1,000件の選択操作、選択通知と同期、属性情報の取得、Binding の更新、Qt イベント処理と再描画を
切り分けます。必要に応じて工程4-9の途中の版を調べ、差が生じた変更を絞ります。
共通部品を変更する場合は、両ツールの少数選択・大量選択、入力と外部変更への影響も確認します。

**4-10-3～4　属性行**　通常版 Cube の代表を替え、ノードの解決と有効性確認、属性定義と現在値、
ロック・入力接続の取得、Qt のシグナルの接続・解除、Maya のコールバックの登録・解除、
表示への反映と再描画を分けて調べます。代表固定時とも比較し、旧対象の通知や未確定入力が
新しい編集先へ届かず、確定済み Step と各属性の編集可否が正しく保たれることを確認します。

**4-10-5～6　シェイプ照会**　1件から別の1件または1,000件への変更、1,000件からの
1件追加・解除、1,000件中999件を維持する入れ替えと全件の入れ替えを試します。
重複のない2組には2,000件以上を用意し、同じ登録数で比較します。照会時間と回数に加え、
再利用に必要な監視の負荷も測ります。追加・削除・置換・同名再作成・改名、ロックや入力接続の
変更、Undo／Redo 後も、形状、候補の可否と理由、実行対象が最新のシーンに一致するか確認します。

**4-10-7　[ドラッグ開始](#工程4-10-7のドラッグ開始時の遅延)**　1件選択時を中心に左・中ボタンを別々に繰り返し、
開始、移動、確定を分けて記録します。遅い試行では編集開始時の検証や値の取得、Maya の遅延処理、
Qt イベント処理と計測自体の影響を調べ、別プロセスでも再現するか確認します。
取消時の復元、仮反映中の履歴、確定後の1回の Undo／Redo を照合します。

**[4-10-8　総合確認](#工程4-10-8の総合確認)**　Maya 2025／2026／2027 で両ツールの選択・編集・外部変更を比較します。
Step の独立性、終了・reload 時の監視解除、UI を開かない Python API の再検証も確認します。
各案の採用・見送りの理由を[共通処理の方針](../ctrl_shp.md#工程4-10-属性編集の追加調査と高速化)に沿って記録します。

#### 工程4-10-1の選択変更調査

Maya 2025 本体で tools の `measure_stage4_maya.py` に `--channel-selection` を指定し、
1,001件の transform から1,000件を選ぶ操作だけを比較しました。ツール未起動の中央値は12.0msです。
`bdChannelBox` を開くと、工程4-9の改善前から実行した組は70.1 → 60.2ms、
実行順を逆にした組は68.7 → 64.2msでした。いずれも先頭2回を除いた15回の中央値です。

別に `--selection-detail` で選択命令と、その後の Qt イベント処理を分けました。
共通の `MayaAttributeRow.set_binding()` と `PlugsStore._register_callbacks()` は両版とも各10回です。
改善前の180.3msの試行では、イベント処理中の Python の第2世代 GC に91.6msかかりました。
この一例から、[工程4-9-8](#工程4-9-8の総合比較)の中央値の差を GC や共通部品の変更に帰属することはできません。

`bdChannelBox` は各対象の UUID、ハンドル、DAG パスを得るため、同じ名前から実体を繰り返し解決します。
次に改善する場合は、選択順・インスタンス・同名再作成の判別を保ち、1回の同期内で解決を共有する効果を調べます。
操作順ごとの結果と終了状態は tools の `docs/testing.md`「工程4-10-1の選択変更調査」に記録しています。

#### 工程4-10-2の選択同期

[`inspect_node_selection()`](inspection.md) は名前、ハンドル、経路を選択順のタプルにまとめます。
`tests/maya/node/test_inspection.py` で DAG と非DAG の混在、コンポーネント・プラグの除外、
同じ実体の複数経路、上限、改名と旧名の再利用、シーン・選択・Undo 履歴が変わらないことを確認します。
`tests/typecheck/maya_node_inspection_contract.py` では戻り値と各フィールドの型を固定しています。

Maya 2025 本体の1,000件選択では、bdChannelBox が同期ごとに名前から実体や経路を
解決し直していた3,001回の呼び出しを省きました。詳細計測15回の同期時間の中央値は
36.0 → 24.4ms、属性行の接続と監視登録は変更前後とも各10回です。
イベント処理中の Python の GC は、ノード単位で情報を包む試作では計46回、
採用した方式では変更前と同じ計30回でした。GC の設定は変更していません。

名前だけを使う bdCtrlShpEditor は `selected_node_names()` を継続利用します。
両ツールで1件・100件・1,000件の選択、入力、外部変更を確認しました。
比較条件、試作の結果と計測プロセスの終了状態は tools の `docs/testing.md`「工程4-10-2の選択同期」に記録しています。

#### 工程4-10-3の属性行の接続

tools の `measure_stage4_maya.py 2025 --editor-binding detail` で通常版 Cube を1,001件登録し、
形状タブを全展開、Fin・Part・Wide を OFF にして、表示中の46行を調べました。
1件の入れ替えと、2件選択で先頭だけ、または末尾の代表だけを替える操作を各15回記録します。
計測中だけ tools 側から関数を差し替え、util の配布コードには計測処理を追加しません。

Maya 2025 本体で末尾だけを替えた場合、既存の46行を再利用します。1操作あたりの処理は次のとおりです。

- `_ScalarPlugNodes.resolve` は46回。ノードの操作オブジェクトは共有しますが、各属性の解決時に
  改名や同名再作成に備えて名前と実体、DAG 経路を照合します。
- `PlugsStore._register_callbacks` は46回。属性変更、dirty、削除前の3種類が各行にあり、
  共有済みの単位変更と Undo／Redo の4本を合わせて142本です。さらに終了監視が47本あり、
  旧対象の解除は計189本です。`register` は Maya が返した ID の登録時間だけを測ります。
- `ViewSourceConnections.connect` は332回、`clear` は84回。後者は入力部品ごとに複数の
  接続を一括で外す回数です。行の状態表示や Store 内部のシグナルはこの本数に含みません。
- 先頭だけを替えると、上記の再解決、登録・解除は0回です。確定前の入力の破棄と
  新しい選択に応じた編集可否の更新は維持されます。

計測時間と試行ごとのばらつきは tools の `docs/testing.md`「工程4-10-3の属性行の接続」に記録しています。

#### 工程4-10-4の属性行の再接続

同じ46行の代表を替え、入力欄の再接続、ノード監視、名前検索を個別に試した後、
組み合わせた結果を工程4-10-3の版と比較しました。以下は1操作あたりの回数です。

| 処理 | 改善前 | 改善後 |
| --- | ---: | ---: |
| 入力欄の `ViewSourceConnections.connect` | 332 | 218 |
| 入力欄単位の一括解除 `clear` | 84 | 46 |
| `MayaCallbackRegistry.register` で管理する監視 | 142 | 7 |
| 終了監視を含むコールバックの解除 | 189 | 54 |
| 同一フルパスの名前検索 | 46 | 1 |

件数は全行を同時に接続したときの値です。既存の行を残して一部を再展開した場合は、
追加した行だけが新しい生成範囲の監視を共有します。表示する46属性の型・値・状態の照合は継続します。
監視の共有は[明示指定](../../ui/plugs_binding.md#同時に作るbindingの共通イベント監視)とし、
bdChannelBox は従来どおり固定イベントだけを共有します。

- `tests/maya/ui/test_shared_plugs_events.py` で親のロック、接続元の変更、削除とUndo、
  同時購読、登録失敗時の解除、配信中の購読解除を確認します。
- `tests/maya/ui/test_shared_scalar_plug_nodes.py` で同名再作成、改名、親の変更、
  インスタンスの削除と属性の再定義を検証します。
- `tests/ui/test_numeric_view_source.py` で遅延通知、再接続中の再入、値変更と単位変更の
  区別、Stepの保持と入力元の終了を確認します。

時間の比較と再現手順は tools の `docs/testing.md`「工程4-10-4の属性行の再接続」に記録しています。

#### 工程4-10-5の大量選択とシェイプ照会

tools `6db4639`、util `24b4abd0` の配布コードを使い、Maya 2025 本体と standalone で
通常版 Cube を2,000件登録しました。tools の `measure_stage4_maya.py` に `--editor-query normal`
または `--editor-query detail` を指定し、選択の追加・解除・入れ替えを含む9条件を各15回測りました。

選択後の件数を N とすると、`ShapeQuery` の生成は各操作1回、`inspection._controller_path` と
`inspection._inspect` はそれぞれ N 回です。形状欄では現在の Cube を除き、None への変更を
同じ `ShapeQuery` で1回確認します。`operation._delete_error` は N 回で、親直下の再調査はありません。
1,000件中999件を維持しても、選択の重複がなくても、この回数は変わりません。

以下は1,000件中999件と代表を維持して1件だけ入れ替えた場合の詳細計測です。
各欄は1操作あたりの累計時間の中央値（ms）です。内側の呼び出しも計時に含みます。

| 処理 | Maya本体① | Maya本体② | standalone | 回数 |
| --- | ---: | ---: | ---: | ---: |
| 親直下の調査と本体の取得 `inspection._inspect` | 26.57 | 27.32 | 24.91 | 1,000 |
| `Nodes.__init__` | 2.88 | 2.90 | 2.76 | 1,000 |
| `_ExistingNodeAccessor.__call__` | 16.46 | 16.75 | 15.20 | 1,000 |
| 削除の制約確認 `operation._delete_error` | 7.34 | 7.51 | 5.84 | 1,000 |

代表が変わる場合、`Nodes` の生成と既存ノードの取得が属性行の接続用に各1回増えます。
工程4-10-6では[形状照会の方針](../ctrl_shp.md#工程4-10-属性編集の追加調査と高速化)に沿い、
表示に必要な情報を取得するコストと、実行時の再検証を区別します。
Maya本体の4プロセスは照合・保存後に終了待ちが60秒を超え、standaloneの2件は正常終了しました。
全条件と終了状態は tools の `docs/testing.md`「工程4-10-5の大量選択とシェイプ照会」に記録しています。

#### 工程4-10-6のシェイプ照会の高速化

Maya 2025 本体で通常版 Cube を2,000件登録し、1,000件のうち999件と代表を維持して
1件を入れ替えました。改善前は tools `ec49f39`、util `1d2d0da4` です。
[前工程の9条件](#工程4-10-5の大量選択とシェイプ照会)の詳細計測で、
先頭2回を除いた15回の中央値を比較しました。時間は各操作中の累計で、内側の処理を含みます。

| 処理 | 改善前（ms） | 改善後（ms） | 回数の変化 |
| --- | ---: | ---: | ---: |
| 親直下の調査と本体の取得 | 28.07 | 6.17 | 1,000 → 1,000 |
| `Nodes` の生成 | 3.05 | 0 | 1,000 → 0 |
| 既存ノードから操作オブジェクトの取得 | 16.67 | 0 | 1,000 → 0 |
| 削除の制約確認 | 7.87 | 5.08 | 1,000 → 1,000 |

[`ShapeQuery.summaries`](../ctrl_shp.md#形状表示と複数候補の事前確認) で実体と型を共有し、
削除候補では確認中の `MFnDagNode.isInstanced(True)` で親経由のインスタンスも判定します。
代表変更時に必要な属性行の接続用の操作オブジェクト1件は引き続き生成します。

- `tests/maya/ctrl_shp/test_ctrl_shp_inspection.py` は本体の候補順と補助シェイプ、
  明示パス、間接インスタンス、最初の親指定による変更履歴の継承と独立性を検証します。
- `tests/maya/ctrl_shp/test_ctrl_shp_edit.py` は候補の可否と理由、親の重複排除、
  `states` の遅延生成、実行前の再検証、作成・削除と Undo／Redo を検証します。
- `tests/typecheck/ctrl_shp_contract.py` は `ShapeSummary` と `ShapeNode` の各項目、
  `ShapeQuery.summaries` と `states` の戻り値の型を確認します。

選択中の親の構成を保持する試作では、1件入れ替えで約1.4ms短縮し、全件入れ替えで約0.6ms増えました。
親子の変更通知だけではロックや接続の変化を検出できず、今回の再利用は1回の更新内に限ります。
比較条件と実測結果は tools の `docs/testing.md`「工程4-10-6のシェイプ照会の高速化」に記録しています。

#### 工程4-10-7のドラッグ開始時の遅延

Maya 2025 本体で tools `51a91fb`、util `8907185e` を使用しました。通常版 Cube を
1,001件登録し、1件を選択して `offset1P` を左・中の順で各15回操作しました。
tools の `measure_stage4_maya.py 2025 --editor-drag detail` で、最長の試行と
同じ回の内訳を調べました。単位はmsで、入力処理の内側に編集開始や小窓の表示を含みます。

| 試行 | 開始全体 | 入力処理 | うち編集開始 | うち小窓の表示 | 入力後のイベント処理 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 左・1組目の2回目 | 1,025.171 | 5.049 | 1.696 | 3.032 | 1,020.121 |
| 中・1組目の2回目 | 315.180 | 4.385 | 1.709 | 2.439 | 310.795 |
| 左・2組目の2回目 | 1,040.974 | 4.592 | 1.538 | 2.765 | 1,036.381 |
| 中・2組目の2回目 | 314.307 | 5.406 | 1.810 | 3.284 | 308.901 |

2組計60回で `ValueEdit.__init__` は最大0.310ms、`_value_edit.read_value` は最大0.031msでした。
小窓の `show()` を検証プロセスで省いても1秒を超える遅延が生じました。
一方、事前に Maya の遅延コマンドと Qt イベントを処理した2組の詳細計測では、開始は最大38.113msでした。
事前処理には合計で各5秒以上かかり、ほかの処理や履歴も進むため、ツールや共通部品には組み込みません。

対象と開始値の取得、移動時の外部変更の検出、確定前の再検証を維持します。
tools の `tests/maya/test_editor_drag_profile.py` で対象解決と値の取得回数、取消時の復元、
計測終了時の監視解除を検証します。通常計測と詳細計測、待機条件、終了状態は
tools の `docs/testing.md`「工程4-10-7のドラッグ開始時の遅延」に記録しています。

#### 工程4-10-8の総合確認

工程4-10の開始時（tools `760a7b3`、util `a43f1eb9`）と工程4-10-7完了時
（tools `a4f43c9`、util `ba2174cd`）を同じ計測スクリプトで比較しました。
以下は `measure_stage4_maya.py` の `--standalone` で得た改善前 → 改善後の時間です。
各版とも準備2回を除く7回の中央値で、単位は ms です。選択全体には Qt のイベント処理を含みます。

| Maya | 1件の46行接続 | 1,000件の形状照会 | 同・親直下の調査 | Editor の1,000件選択 | ChannelBox の1,000件選択 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2025 | 34.2 → 28.9 | 34.6 → 13.1 | 28.1 → 6.4 | 124.1 → 103.8 | 56.2 → 37.4 |
| 2026 | 31.6 → 28.1 | 39.4 → 16.5 | 32.2 → 7.2 | 129.0 → 108.6 | 53.1 → 37.1 |
| 2027 | 30.0 → 27.6 | 33.9 → 15.8 | 26.4 → 8.8 | 135.3 → 109.2 | 48.9 → 34.2 |

`bdCtrlShpEditor` は通常版 Cube を1,001件登録し、形状タブの全区画を展開しました。
1件選択で代表が替わると `ShapeAttributes._bind_row` を46回呼びます。
2件の末尾を保って先頭だけを替えると再接続は0回で、46行の未確定入力を破棄します。
`bdChannelBox` は1,000件選択時も基準の transform の10行を接続しました。

形状照会は `ControllerQuery.shape_states` → `shape_summaries` です。
`inspection._inspect` はこの内訳で、前後とも親ごとに1回、削除候補の判定を含めて計1,000回です。
照会と内訳の時間は合算できません。短縮したのは主に親直下の調査です。
選択をまたいで結果を持ち越さず、同じ更新内で実体と型を共有する方針を維持します。

編集用の `attribute_edit._resolve_cube` は1,000件の一括入力で2,000回、
左・中ドラッグの開始、移動、確定でそれぞれ1,000回、0回、1,000回でした。
全版の全試行で改善前後の回数は一致しました。編集対象と確定時の再検証を維持しています。

Maya本体の追加計測では、通常版 Cube 2,000件の登録後に選択元と選択先を固定して
各15回の中央値を比較しました。1,000件すべてを別の1,000件に替える操作は
2025 が194.0 → 134.2 ms、2026 が158.5 → 143.8 ms、2027 が165.8 → 143.0 ms です。
選択元が異なる1,001件登録の標準計測では、2025 の1,000件選択が3組中2組で延びました。
共通処理の短縮だけでは Maya 本体の操作全体の改善を保証できません。

2027 の標準計測では改善前後とも新規シーンの HumanIK の処理がドラッグ中に履歴へ入りました。
tools の計測専用オプション `--scene-idle` でシーン作成後の待ち時間を分け、
両組で開始・移動時の空の履歴、確定時の Undo／Redo を確認しました。
通常起動の共通処理に待機を加えていません。全操作の比較と終了状態は
tools の `docs/testing.md`「工程4-10-8の総合確認」に記載しています。

tools の回帰テストで、UI を使わず削除の事前確認後に別の親へロック済み本体を追加し、
一括削除が何も変更せずに止まること、解除後の削除を1回の Undo で戻せることを確認しました。
2つのツールの Step は個別に復元され、reload と終了時の監視数も照合しました。
両ツールの Maya テストは3版で各1,267件が通りました。

util は `.\scripts\verify.cmd` の標準検証が通りました。Black と3版の Pyright、
Maya 2025 の pytest（9,696件成功、1,381件スキップ、12,296件選択外）、
3版の UI 互換性検証（各版で1,490件と1,138件成功）、Git の空白検査を含みます。
採用した計測のうち standalone 6件は正常終了し、Maya 本体37件は結果保存後の
終了待ちが60秒を超えたため専用プロセスを停止しました。

#### 工程4-11の検証計画

[ラダーの仕様](../../ui/README.md#工程4-11-ドラッグ中のラダー)に沿い、
計算、Qtの操作、Mayaでの属性編集を分けて確認します。

| 工程 | 検証内容 |
| --- | --- |
| 4-11-1（確認済み） | Floatの係数、Intの下限と往復、角度の重複・範囲外への挿入、上下限での停止を確認。段・Shiftを替えた位置で結果を保持し、区間ごとの加算と乗算を照合 |
| 4-11-2（確認済み） | 1の位の整列、微小値の表示、選択段、カーソルへの横追従、画面端で全段に到達できることを確認 |
| 4-11-3（確認済み） | 方向判定と選択優先、境界付近の手ブレ、Shiftの押下・解放、取消と再開、現在値と変化量の情報窓を確認。Step欄なし・Bool・Enumの既存操作も検証 |
| 4-11-4（確認済み） | [Cubeの仮反映](../ctrl_shp.md#工程4-11-ラダーによる仮反映)で各本体の開始値、異なるStep、単位換算、上下限、外部変更時の中止と復元を照合 |
| 4-11-5（確認済み） | 乗算の整数の丸め、制約のある共通倍率と途中の感度変更を照合 |
| 4-11-6（確認済み） | [複数属性の編集](../../ui/plugs_binding.md#工程4-11-ラダーからの入力)で、接続・ロック・Auto Key・レイヤーを含む対象の選別と確定・取消を確認 |
| 4-11-7（確認済み） | [画面をまたぐ操作と段の保持](#工程4-11-7の総合確認)を検証。両ツールの操作区間ごとの性能比較と終了時の解放も確認 |

[工程4-10-8](#工程4-10-8の総合確認)と同じ条件で開始・移動・確定を分けて比較します。
上下移動だけの試行も設け、属性への書き込みが0回であることを確認します。
移動中の本体再取得は0回を維持し、開始・確定時の対象検証と外部変更の検出も確認します。

##### 工程4-11-1の計算テスト

`tests/py/test_value_ladder.py` で候補、段の切り替え、横移動の計算を検証します。
`tests/typecheck/value_ladder_contract.py` では候補と加算結果が整数・小数の型を保つことを確認します。
パッケージの読み込みにはMayaのPython環境を使います。通常のテストに加え、次の手順で
`tests/conftest.py` のstandalone初期化を省き、Qtのアプリケーションを作らずに実行できます。

```powershell
& 'C:\Program Files\Autodesk\Maya2025\bin\mayapy.exe' -B -c '
import sys
sys.path[:0] = [".test", "bakedanuki/bakedanuki-util/python"]
import pytest
sys.exit(pytest.main(["--noconftest", "-p", "no:cacheprovider", "tests/py/test_value_ladder.py"]))
'
```

Maya 2025で両方の実行方法とも18件が通過しました。上下12 pxで段が切り替わり、
9 pxまで戻ると開始段を再選択します。Step 1と0.06の2行で右へ30 px、下へ1段、
右へ10 pxと動かしたときの累積増減量は、それぞれ `+3.1` と `+0.186` です。

##### 工程4-11-2の表示テスト

`tests/ui/test_ladder_text.py` で候補と結果の表記、`tests/ui/test_value_ladder_widget.py` で
共通UIの配置、描画、再利用と破棄を確認します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -Keyword ladder
.\scripts\test-ui-maya2026.cmd -Target qt -Keyword ladder
.\scripts\test-ui-maya2027.cmd -Target qt -Keyword ladder
```

各バージョンのQtで13件が通過しました。描画画像から1の位の整列を確認し、
右上・右下から始めて角度10段をすべて選択しました。高さ200論理pxの仮想領域、大きなフォント、
段の高さの変更でも表示と選択が一致します。Maya 2025のQtではSegoe UIを読み込み、
表示倍率100%、125%、150%、200%でも同じ13件を確認しました。
いずれもオフスクリーンでの検証です。

##### 工程4-11-3の入力テスト

`tests/ui/test_value_drag.py` で、名前欄の押下から解放までのQtイベントを送ります。
ラダーの表示・計算との連携、従来の操作量ラベル、`MultiplierDrag` も含めた確認手順です。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -Keyword "value_drag or multiplier_drag or ladder"
.\scripts\test-ui-maya2026.cmd -Target qt -Keyword "value_drag or multiplier_drag or ladder"
.\scripts\test-ui-maya2027.cmd -Target qt -Keyword "value_drag or multiplier_drag or ladder"
```

各バージョンのQtで75件が通過しました。横6 pxでの判定、段の変更時に値を通知しないこと、
複数行の累積増減量、共通倍率の上下限、解放位置の反映、Escや行の入れ替えでの取消を確認しました。
[操作サンプル](../../ui/README.md#valuedragでラダーを使う)では小数・整数・角度で
加算の確定、倍率編集の取消、Stepの維持を確認しました。整数の上限まで残り5のときに
25を加えた場合、段を切り替えても現在値は上限、増減量は `+5` のままです。
倍率編集では整数の丸めを反映し、角度の単位は現在値と増減量だけに付きます。

情報窓の上下・左右追従、候補一覧の横追従、左右端での配置と手ブレ、幅の維持と
再開時の初期化、単独表示と親の破棄を検証しました。Maya 2025のオフスクリーンQtでは
表示倍率100%、125%、150%、200%でラダー関連の35件が通過しました。
ペンタブでの操作感は両ツールへの導入後に確認します。

##### 工程4-11-4の加算ラダー

Maya 2025／2026／2027で属性行20件と通常版Cubeのドラッグ編集16件が通過しました。
各バージョンのスクリプトで同じテストを実行します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_maya_attribute_row.py
.\scripts\test-pytest-maya2025.cmd tests\maya\ctrl_shp\test_value_drag_edit.py
```

`MayaAttributeRow.begin_step_ladder()` では整数と小数の候補、度とラジアンの切り替え、
Sliderの刻みの維持、異なる型や単位の拒否を確認します。`ValueDragEdit.preview_deltas()` は
各本体の開始値から計算し、属性ごとの上下限、0への復帰、変更の一括確定と取消、
外部からの上書きがあった場合の中断を検証します。

##### 工程4-11-5の乗算ラダー

`tests/ui/test_maya_attribute_row.py` で角度と整数のStep欄から同じ乗算ラダーを有効にし、
小数・整数のSlider行では従来の感度を維持することを確認します。`tests/ui/test_value_drag.py` では
小数3桁の欄で −1 mm を×100段で左に300 px動かし、情報窓に `-0.0001 mm` と表示されることを確認します。

Maya 2025／2026／2027で `tests/maya/ctrl_shp/test_value_scale_edit.py` の各11件が通過しました。
感度を×2、×10、×100と切り替え、線幅と透明度で共通倍率を制限しても、色番号を開始値から
毎回計算し、取消後に履歴が残らないことを確認しました。

##### 工程4-11-6の複数属性への加算・乗算

Maya 2025／2026／2027で `tests/maya/ui/test_plugs_drag_edit.py` の各26件が通過しました。
表示単位がm・ラジアンでもcm・度で入力できること、整数の上下限、ロック対象の除外、
不正な増減量を渡したときに直前の仮反映が保たれることを確認しました。通常キー、
アニメーションレイヤー、ドリブンキーについてもAuto KeyのON／OFFそれぞれで、
加算・乗算の仮反映、取消、開始値への復帰、確定後のUndo／Redoを検証しました。

##### 工程4-11-7の総合確認

`tests/ui/test_value_ladder_widget.py` の `test_cross_screen_holds_selected_step` は
上端の高さが異なる2画面を水平に往復します。角度Step 20度と乗算のそれぞれで、
開始段と1段上を確認します。修正前は4条件とも失敗し、水平移動だけで最上段を選びました。
`ValueLadder` が段の配置を補正したときに選択を保つよう変更し、移動先で半段未満の揺れを
無視し、その後は実際の表示位置で全段に届くことを確認しました。

Maya 2025／2026／2027のQtで、通常のマウスとペンを指定した `QMouseEvent` を合成しました。
作業領域は1,920×1,080、負の座標を含む1,280×720、高さを制限した480×200です。
各領域の四隅、各辺の中央、中心から角度10段と乗算3段を往復し、各版108操作、延べ1,404か所で
選択段と小窓の位置を照合しました。上下移動だけの値変更通知は0回です。標準の段高24論理pxで
上下12 pxの切り替え後、10～14 pxの揺れを100回繰り返しても段を維持し、9 pxで戻りました。
工程4-11-7時点では段高・初回切り替え距離・遊びを24／12／3 pxとしました。
工程4-12-7で72／36／6 pxに変更し、工程4-12-8の方向ロック導入時に24／12／3 pxに戻しました。
物理ペンタブの筆圧、ドライバーの入力変換、実機での操作感はこの検証に含みません。

同じ3版で、tools側の `tests/maya/test_ladder_activity.py` から各ツールで2件を操作し、
加算・乗算ともに候補の生成は開始時の1回だけ、段変更だけの属性書き込み、移動中の対象の
再解決、現在値表示のための追加照会はすべて0回でした。確定前の対象検証も維持しています。
`tests/maya/test_bd_ctrl_shp_editor_lifecycle.py` では、ツールごとのStepの独立性と
小窓の再利用、終了時とreload時の仮編集の取消・破棄を確認しました。

toolsの `scripts/measure_stage4_maya.py --ladder before` と `--ladder after` を使い、
Maya本体で両ツールの属性名へ同じ軌跡を送信しました。1,000件選択時の段切り替えは
導入後1.54～2.02 ms、続く横移動は23.16～31.95 msでした。各版・各ツール・左／中ボタン
計12条件で、先頭2回を除く5回の中央値の範囲です。1件選択時の開始は全条件で
1.22～8.88 ms延びました。小窓の表示とイベント処理を含む値です。
Maya本体の6回は検証と結果保存の後に終了待ちが60秒を超え、専用プロセスを停止しました。

#### 工程4-12の検証計画

[属性編集UIの調整](roadmap.md#工程4-12-属性編集uiの調整)で確認する内容です。

| 工程 | 操作と確認点 |
| --- | --- |
| 4-12-1 | `tests/ui/test_compact_control.py` で[標準幅](../../ui/README.md#属性編集エリアの標準幅)の公開値340論理pxを、`tests/typecheck/ui_contract.py` でQtの幅指定に使えることを確認する。固定幅と最小幅の違いはtoolsの画面を拡縮して確認する |
| 4-12-2 | `tests/ui/test_collapsible_group.py` で明暗2種類の親背景を設定し、展開中・フォーカスを持つ折りたたみ直後・再展開後の見出しを画像で比較する。矢印、Space操作、一括開閉、設定復元も確認する |
| 4-12-3 | `tests/ui/test_unfocused_wheel_settings.py` で全6通りのINI復元、継承への復帰、変更通知、親の破棄と保存失敗後の再試行を確認する。`tests/maya/ui/test_settings.py` で両ツールの旧設定や配置リセットからの独立、Mayaの設定先ごとの分離を確認する |
| 4-12-4 | `tests/ui/test_unfocused_wheel_menu.py` で排他的な3択、共通チェックと実効値の通知、保存失敗時の復旧、終了後の切断を確認する。両ツールでの操作と遅れて生成した行はtools側で確認する |
| 4-12-5 | `tests/maya/ctrl_shp` の `-k linked_values` で同値の再入力、演算対象との分離、ロック・入力接続、複数本体の仮反映・取消・Undo／Redoを確認する。番号とRGBAの各欄、未編集成分と親の保持はtools側で照合する |
| 4-12-5-1 | `tests/ui/test_selection_highlighting.py` でパネルを模擬し、カメラと現在値の再取得、表示したビューの切替、非表示を含む一括指定、対象なし・一部失敗を検証する。Maya本体での単画面と4画面の切替はtools側で確認する |
| 4-12-6-1 | `tests/ui/test_numeric_tab_focus.py` でFloat・Intの複合入力とBool・Enum・Stringを往復し、補助欄のマウスフォーカス、単体部品のTab移動、Float3のZから次の欄への移動を確認する。`tests/ui/test_float3_range_slider_spin_box.py` ではXのStep入力をTabで確定し、Yの現在値へ進む。`tests/ui/test_maya_attribute_row.py` で非表示・無効な欄の除外、一覧の両端とStep欄で親に制御を戻す動作を検証する |
| 4-12-6-2 | `tests/ui/test_field_selection_drag.py` で数値・Step・Slider横・String・一時欄の文字部分にマウスイベントを送る。方向の固定、別の列での解放、値を変えずに開始欄へ続けて入力できること、再クリック、中断と登録解除を確認する。名前欄は `tests/ui/test_value_drag.py` で確認する |
| 4-12-6-3 | `tests/ui/test_attribute_row_selection.py` で表示行の範囲と下書き破棄の通知順、再登録による中断を確認する。`tests/ui/test_maya_attribute_row.py` でFloat・Intの同値のStep再入力、未編集時や破棄後には通知しないことを確認する |
| 4-12-7 | `tests/py/test_value_ladder.py` と `tests/ui/test_value_ladder_widget.py` で段の境界、赤線の描画位置、低い画面での全段選択、画面をまたいだ水平移動を確認する。`tests/ui/test_value_drag.py` で加算・乗算ともに押した横位置によらず名前欄の左に固定されることを確認する |
| 4-12-8 | `tests/ui/test_value_ladder_widget.py` で情報窓の追従、太字・通常文字の実幅による伸縮、画面端の補正、重なった位置の維持、通常段・選択段・情報窓の背景と文字・赤線の不透明度を確認する |
| 4-12-8 追加調整 | 段高24論理pxと11／12・10／9の境界を検証。`test_value_drag.py` で両軸のずれの破棄、200ms静止と半径3px、解除通知が遅れた場合の再判定、`test_value_ladder_widget.py` で情報窓の左右・上下の枠と通常表示への復帰を検証する |
| 4-12-9 | Maya 2025／2026／2027で共通部品を検証し、両ツールで実画面の配置と操作を確認する。工程4-11と同じ軌跡・対象数で再描画や追加照会による遅延を比較する |

マウス・ペンタブの実操作と合成イベントの結果は区別して記録します。
小窓の重なりや異なる表示倍率のモニター間移動は実画面で確認します。

工程4-12-4ではMaya 2025本体でドックを表示した直後にも項目を操作できることを確認しました。
`QMenu.addAction(文字列)` と `addMenu(文字列)` の戻り値は、standaloneで操作できても
本体で無効になる現象を確認したため、親を指定して作成した `QAction` と `QMenu` を追加しています。
両画面で個別指定を連続して変えた後、遅れて3項目全てのチェックが外れる場合も確認しました。
この場合は保存や通知を繰り返さずに、選択中の項目にチェックを戻します。
テストでは継承・OFF・ONのいずれに対してもチェックだけが外れる状況を再現します。

工程4-12-6-3では、Maya 2025本体で数値欄の内部の `QLineEdit` に届く押下を調べました。
登録時のPython参照が無効になってもイベント監視は残るため、`FieldSelectionDrag` は
親のSpinBoxを使って開始欄を特定します。両ツールで値欄とStep欄から縦に選択し、
再クリックせず値とStepを別々に入力できることをQtの合成イベントで確認しました。
bdChannelBoxの一時入力欄でも、選択前の下書きは追加対象に適用されませんでした。
結果の保存後に終了待ちが上限に達し、検証用Mayaだけを停止しました。

追加調整では `tests/ui/test_field_selection_drag.py` で一時入力欄への監視の引き継ぎ、
範囲の増減で残った欄を選び直さないこと、非表示・無効化・読み取り専用への変更・削除に
伴う解除を検証します。EnterとテンキーのEnterで続けて確定し、`committed` で指定した
次の対象が全選択になること、フォーカス移動では再選択しないことも確認します。
Maya 2025本体では両ツールの属性行にQtの操作を送り、
縦ドラッグ中・解放後・入力中・確定後の `selectedText()` を照合しました。
解放後、入力中、2回のEnter確定後の画面でも、同じ列の対象だけに選択色が付くことを確認しました。

工程4-12-7ではMaya 2025本体で、両ツールの名前欄の左右から加算と乗算を開始しました。
Qtの合成入力で、同じ操作ならラダーの位置が一致し、カーソルの高さに赤線が描画されること、
段を変えた後の値、Stepの維持とUndoを確認しました。bdChannelBoxでは画面左端の配置も確認しました。

工程4-12-8ではMaya 2025本体で両ツールにQtの合成入力を送りました。加算・乗算ともに、
情報窓がカーソルの14論理px下に追従し、2行の文字幅の大きい方に16論理pxを足した幅で
伸縮しました。重なった位置でWindowsのウィンドウ順を調べ、情報窓が手前にあることを確認しました。
小窓ごとに描画結果を取得し、背景のアルファ値が191、文字の内部と赤線が255になることを確認しました。
操作結果の保存後にMaya本体の終了待ちがタイムアウトし、起動スクリプトが検証用プロセスを停止しました。
表示と操作の確認は完了しましたが、検証用Mayaの正常終了は未確認です。

方向ロックの追加調整では、Maya 2025本体の両ツールへ加算と乗算の合成入力を送りました。
横ロック中に縦へ24論理pxずらしても赤線だけが動き、縦ロック中に横へ31論理pxずらしても
値と倍率を維持しました。初回に解除の観測が1回遅れたため、期限切れのタイマー通知より
新しい入力が先に届く場合も方向を再判定するようにしました。再確認では半径3論理pxの揺れを
含む計32回の解除を200.0～205.5msで観測しました。この時間はQtのイベント処理状況に依存します。
両ツールの破棄後に方向ロック・タイマー・両小窓が残っていないことも確認しました。
修正後の4試行では操作結果の保存後、検証用Mayaの終了待ちが3回タイムアウトし、
1回は `0xC0000409` で異常終了しました。終了時の原因は未特定です。

#### 工程4-12-9の総合確認

**画面端と方向ロック**　Maya 2025付属のQtで次の8件が通りました。

- `tests/ui/test_value_ladder_widget.py` の `test_ladder_mixed_scale_edges` で、
  左側に負の座標を持つ150%の画面、右側に100%の画面を想定し、各倍率の画像に描画します。
  左右の端を開始点として角度10段と乗算3段を確認します。水平往復で選択段は変わらず、
  情報窓が移動先の作業領域に収まります。別画面から全段をたどり、操作元の赤線と段の位置、
  情報窓の強調枠と背景のアルファ値も照合します。
- `tests/ui/test_value_drag.py` の `test_ladder_lock_and_resume` で、
  マウスとペンを指定したQtイベントを左・中ボタンの両方で合成します。
  方向固定中も情報窓はカーソルに追従し、静止して操作を再開したときに
  無視した軸の移動量が加算や倍率に混ざらないことを確認します。

**実画面での確認**　Maya 2025本体で両ツールを開き、共通幅340論理px、
グループの見出し、ホイール設定の即時反映、Tab移動、値欄・Step欄の範囲選択と連続確定、
カラーの連動とUndo／Redo、選択項目のハイライト切替を確認しました。
2画面間を水平に往復すると、ラダーと選択段は操作元に残り、情報窓だけが追従しました。
Maya本体で取得したQtの表示倍率は両方とも100%でした。

**表示倍率の違う2画面**　Maya 2025／2026付属のQt 6.5.3と2027付属のQt 6.8.3で、
mayapyの検証用プロセス内だけ `QT_SCREEN_SCALE_FACTORS=1;1.5` としてWindows版Qtを起動しました。
実際の2画面の倍率が1.0と1.5であることを確認し、各画面の名前欄から反対側の画面へ合成入力を
送ります。角度の加算（20）と乗算（×2）について、開始、移動先での初回と次の入力、戻った直後の
4時点を調べました。3版×2方向×2操作の全12経路で以下を確認しました。

- ラダーの位置・選択段・倍率は操作元のまま。横方向のロックは維持。
- 情報窓はカーソルの14論理px下で移動先の作業領域に収まり、最初の越境から
  `devicePixelRatioF()` と `grab()` した画像の倍率が移動先に一致。
- ボタン解放で両方の小窓が非表示になり、ドラッグが終了。

OSの表示設定は変更していません。物理マウス・ペンタブやドライバーを介した操作感は
今回の合成入力の検査には含みません。

**応答時間**　toolsの `measure_stage4_maya.py` で、工程4-11-7完了時と現行版の両方に
`--ladder after` を指定しました。上下の移動量は24論理pxです。初回は方向ロックのある版だけが
計測区間の外で静止していたため、両版で方向転換前の静止を各220msに揃えて再計測しました。
Maya 2025／2026／2027の本体は5回、standaloneは7回の中央値を比較しました。

- 1,000件選択で3版×2ツール×2操作を比較すると、本体の段変更は12条件中10条件で長く、
  差の中央値は+0.64msでした。段変更後の横移動の差は−8.45～+4.78msで、初回の大幅な差は
  再現しませんでした。2027本体ではこの横移動に両版とも時間がかかり、現行版でEditorは
  78.81～82.26ms、bdChannelBoxは133.93～134.98msでした。要因は特定できていません。
- standaloneでEditorの本体解決回数を全試行で照合しました。1・100・1,000件とも
  開始時と確定時には各対象を1回ずつ解決し、段変更と前後の横移動中は0回でした。
  両ツールの操作テストでも情報窓の追従に伴う追加照会や、横移動だけでのラダー本体の
  再描画要求はありませんでした。

**終了時の確認**　初回・再計測ともstandaloneは3版の比較前後ですべて正常終了しました。
本体は各6回とも実値と履歴の検査、結果の保存後に終了待ちが60秒を超え、専用プロセスを
停止しました。両パッケージとbdプラグインを読み込まない専用のMaya 2025でも、
`MSceneMessage.kMayaExiting` 通知後に終了待ちの上限に達しました。別途、操作確認用の
Maya 2025で結果保存後に `0xC0000409` で終了した試行もあり、原因は未特定です。

**自動テスト**　`scripts/verify.cmd` の標準検証は成功しました。Blackと3版のPyright、
Maya 2025のpytest（9,756件成功、1,499件スキップ、12,296件対象外）に加え、
Maya 2025／2026／2027の各版でQtテスト1,625件とMaya UIテスト1,150件が通りました。

### 第5段階 変形とフォーカス範囲の検証計画

[第5段階の仕様](../ctrl_shp.md#第5段階-変形とフォーカス範囲)の検証項目です。
各工程の確認方法と結果を記載します。3版の再検証結果とテスト対応表は
[工程5-15 総合確認](#工程5-15-総合確認)を参照してください。

**新しい補助シェイプ（5-0）**

- `test_bd_plugin.py` の `focus`・`deformable_box` で通常版と変形版の登録、属性、
  変形入力、一括・成分別接続、複製、保存と再読込、Undo／Redo を検証します。
  符号付き軸、負の Offset、平面、負・ゼロ倍率、回転、平行移動を含め、
  8頂点から計算した境界と照合し、親の変換が二重にかからないことを確認します。
  `test_ctrl_shp_inspection.py` で変形版を補助として扱い、本体だけの削除を防ぐことも確認します。
- Maya 本体で Cube と同じ親の先頭に Focus を置き、`showShape` が OFF のときに親を選択して
  `viewFit`（Fキー相当）を実行しました。独立した入力を Z 軸で28度回転・X 方向に移動した後も
  3版とも枠の中心と画面中心の差は1px以内でした。ON では8頂点と12辺の中点に線があり、
  再度 OFF にした画像は元と一致しました。親の移動と枠の回転を組み合わせ、
  通常再生・評価キャッシュ充填・復元で 2、9、17 フレームの画像は各時刻の静止画と一致しました。
- さらに親を固定し、外部の入力だけを変更しました。Matrix、Scale、Quat、Rotate、Matrix
  の順に切り替え、負の倍率や回転順序の変更も含めて、各版のローカル境界と画面上の
  8頂点・12辺の中点が変形後の計算位置に一致しました。

**再生時間の比較**　各版の専用プロファイルで通常版 Cube と Focus を1,000組配置し、
親を回転させました。`showShape` は OFF、ビューポートは956×676です。
変形版の接続ありでは、共通のアニメーション付き `matrix` を各 `deformMatrix` に接続しました。
25フレームの再生開始から停止までを24区間で割り、最初の1回を除いた3回の中央値を示します。
単位は ms／区間、各欄は Cached Playback OFF ／評価キャッシュ復元（syncOnly）です。

| Maya | 通常版 | 変形版・未接続 | 変形版・行列接続 |
| --- | ---: | ---: | ---: |
| 2025 | 3.67／3.82 | 3.59／3.75 | 11.56／4.92 |
| 2026 | 3.53／3.64 | 3.81／3.87 | 12.76／4.65 |
| 2027 | 4.08／4.01 | 3.97／3.87 | 13.01／5.03 |

非表示時は変形入力の更新だけでは描画データを作り直しません。比較用の初期実装では
同じ行列接続、キャッシュ OFF の条件で Maya 2025 が24.61、2026 が25.67、2027 が23.39でした。
これらはシーン全体の再生時間で、各ノード単体の評価コストではありません。
固定範囲には通常版を使い、変形が必要な場合だけ変形版を接続します。

**本体とフォーカス範囲の設定取得（5-1）**

`.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests/maya/ctrl_shp -q` を
2025／2026／2027 の各版で実行し、各208件が通りました。

- `test_ctrl_shp_definition.py` と `test_ctrl_shp_attributes.py` で、役割の判別、両版の型名、
  属性グループの順序と実ノードの初期値を確認します。
- `test_controller_settings.py` で、両版の全4通り、同名属性、片方の不在、重複、名前空間、
  接続元の異なる変形入力と、選択・値・接続・Undo 履歴の維持を確認します。
  作成時は保存した版を採用し、`deformable` の明示指定を優先することも確認します。
- `test_deformation_settings.py` で、未使用タイプの入力、一括・成分別・混在の区別、
  直接の変換ノード、配列の論理インデックス、接続元の改名・削除と同名での再作成を確認します。

**追加属性の保護と全接続の事前切断（5-2）**

`.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests/maya/ctrl_shp -q` を
2025／2026／2027 で実行し、各238件が通りました。

- `test_shape_user_attributes.py` で、4型ともクラスの属性数と未編集のノードの属性数が
  一致し、ロック・非表示・複合・配列の追加属性を検出できることを確認します。
  同じ型の別ノードに結果を流用せず、追加・削除や Undo／Redo 後に判定し直します。
- `test_shape_connections.py` で、親と成分の同時接続、対象間の配線、単位変換、
  同名ノード、ロック、切断後の残存、接続元の差し替えを検証します。
- `test_safe_deletion.py` で、全4通りの組み合わせ、片方だけの保護、フォーカス単独削除、
  全件除外、警告と再確認、直接つながる保護対象、共有・重複・ロックを検証します。
  最初の DAG 削除予約前に全対象が存在し未接続であること、アニメーションカーブや
  変換ノードが残ること、切断後・一部削除後の失敗時の復旧と直前の履歴を確認します。

**通常版と変形版の置換と復元（5-3）**

`.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests/maya/ctrl_shp -q` を
2025／2026／2027 で実行し、各289件が通りました。

- `test_shape_switch.py`、`test_shape_order.py`、`test_settings_transfer.py` で
  既存の両版と空の親の混在、役割別の切り替え、独自名、名前空間、全子の順序、
  追加属性の保護、現在値と退避値の優先順位を確認します。
- `test_shape_reconnect.py`、`test_shape_replacement.py` で、両端の同時置換、
  変換ノード、複合・成分の混在、配列番号、復元できない接続の警告、Undo／Redo を検証します。
  再接続直後の例外で新規作成、並べ替え、削除、切断を戻し、直前の履歴を保つことも確認します。
- `test_restore_deformation.py` で、通常版を経由したときの変形設定の復元、
  接続元の改名・消失、同名の別実体への誤接続防止と初期値を確認します。

**変形入力と接続方式の切り替え（5-4）**

`.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests/maya/ctrl_shp -q` を
2025／2026／2027 で実行し、各359件が通りました。

- `test_deform_source.py`、`test_deform_defaults.py`、`test_deform_convert.py` で
  単独配列、行列、数値と回転順序の型、ノードの既定値、単位変換、自動変換の可否を検証します。
- `test_deform_input_values.py` と `test_deform_inputs.py` で本体とフォーカスの独立性、
  他タイプの保持、手動切断と初期化、配線と候補の復元、改名・消失、複数親の一括操作、
  失敗時の巻き戻しと直前の履歴を確認します。
- `test_deform_input_modes.py` で自動変換、意図的に外した成分、既存の混在を検証します。
  親・子どちらを先に接続した場合も Scale の X・Y・Z を別々に対象とし、方式選択後の値、
  Undo 後の元の直接接続と評価値、Redo 後の値を確認します。

**変形版への復元後の一時保持（5-5）**

工程5-4と同じく `-RequirePlugin tests/maya/ctrl_shp -q` を指定し、
Maya 2025／2026／2027 で追加4件を含む各363件が通りました。

`test_deform_inputs.py` では本体とフォーカスを通常版に切り替えて接続元を削除し、
同名の別ノードを用意します。変形版に戻して `remember_restored()` を呼び、
未接続の候補と成分別の指定を保ち、警告も履歴も増えないことを確認します。
復元できた入力については、外部から切断しても古い候補が再表示されず、
直接操作していない候補と別方式の配線が残ることも確認します。
`test_remap_disconnected_source_across_undo` では切断後に接続元を置換し、
候補が新しいシェイプを参照すること、Undoで以前の実体へ戻り、Redo後に
もう一度新しいシェイプへ接続できることを確認します。

**変形可能状態の照会と共通属性の編集（5-6）**

`-RequirePlugin tests/maya/ctrl_shp -q` を指定し、Maya 2025／2026／2027 で
各366件が通りました。

- `test_shape_query_inspects_each_parent_once` は本体とフォーカスの両方向の切り替えで
  単独照会と結果が一致し、同じ親の直下を再走査しないことを確認します。
- `test_attribute_edit.py` では通常版・変形版で共通78属性の編集・初期化と Undo、
  両版の同時ドラッグ、変形入力の維持、変形専用項目の指定時に変更しないことを確認します。
- `test_mixed_definitions_checked_once_per_node_type` は変形版だけ定義が異なる場合を再現し、
  版ごとに1回だけ照合して該当する本体だけを除外することを確認します。

**フォーカスの作成・削除・先頭移動（5-11）**　Maya 2025／2026／2027 で
`tests/maya/ctrl_shp` の各386件が通りました。

- `test_focus.py` は対象なし、重複した指定、通常版・変形版の混在、親ごとの設定復元、
  既存の位置の維持と明示移動を検証します。先頭に transform、その後に管理外の
  シェイプがある場合も、移動対象以外の相対順を保ちます。2件目の移動を失敗させ、
  1件目も含めて巻き戻り、Undo 履歴が増えないことを確認します。
- `test_safe_deletion.py` で、変形入力以外の入出力だけを警告すること、
  削除の Undo ですべての接続が戻ること、一時情報の更新が Undo／Redo に連動することを確認します。

**フォーカスの属性編集（5-12）**　Maya 2025／2026／2027 で
`tests/maya/ctrl_shp` の各391件が通りました。

- `test_focus_edit.py` は通常版と変形版を混在させ、フォーカスが先頭と末尾の親に対し、
  9項目の一括設定、グループの初期化、加算・乗除算・正負反転、数値・列挙・真偽値の
  ドラッグ、取消と Undo／Redo を検証します。本体と同名の属性や変形設定、標準の可視性を維持します。
- フォーカスの欠落や重複、ノードと属性のロックを区別し、対象外の属性名、グループ名、
  未定義の役割の指定では履歴が増えないことを確認します。

**範囲取得と変形設定のコピー（5-13）**　Maya 2025／2026／2027 で
`tests/maya/ctrl_shp` の各405件と、ネイティブの範囲照会4件を確認しました。

- `tests/maya/node/operator/node/dag/shape/test_bd_shp_l_cube.py` の `base_bounds` では、
  Line／Fill、静的な形状調整、表示単位、別のネームスペース、曖昧なパスや対象外の拒否、
  接続・選択・履歴の維持を確認します。
- `test_focus_range.py` は逆変換できない倍率、負軸・重複軸、原点から離れた範囲で
  3方式の結果を Maya の境界と比較します。ロック時の6面保護、重複指定、Undo／Redo も検証します。
- `test_focus_copy.py` は各親の全タイプの入力、配列のインデックス、単位変換、
  接続方式と手動切断後の候補、複製後の独立性、履歴を確認します。
  方式の混在、ロック、複数の親を経由する循環があれば変更前に全件を中止します。

**本体とフォーカスの一時保持（5-14）**　Maya 2025／2026／2027 で
`tests/maya/ctrl_shp` の各411件を確認しました。

- `test_shape_restore.py` で両役の変形入力を複数の親にまたがって接続し、
  `None` で削除してから、親の順序を変えて一緒に再作成します。各操作を1回ずつ
  Undo／Redo し、配線、値、先頭のシェイプ、選択、既存の子の順序を照合します。
- 履歴を消去し、再接続の直前に `gc.collect()` で古い実体の解放を促します。
  同時に再作成する対象間の変形入力が戻り、同名で作り直した外部ノードには
  つながらず初期値が残ることを確認します。
- 追加属性のある親だけの除外、ロック時の事前中止、再接続後に例外を発生させた
  場合の巻き戻し、一時情報を更新する通知と Undo 履歴を検査します。

**ノードの指定（5-7）**　[`NodePicker`](../../ui/README.md#ノードの指定) は次のテストで確認します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_node_picker.py
```

- Enter とフォーカス移動で二重確定しないこと、Esc、空欄、型制限、現在の選択とドロップ、
  次の選択の待機・取消・非表示・破棄、待機中の確定と終了の通知順を調べます。
- 相対名前空間でも表示名を再入力でき、親の改名、同名ノードの増減、削除と Undo、
  シーンの新規作成に追従することを確認します。改名中の下書きと確定名を区別します。
- Maya 2025 / 2026 / 2027 本体でも Outliner からのドロップを試します。待機中に閉じて
  再表示し、改めて取得できることを確認します。待機中に `bd_util.reload_package()` を
  実行した場合は再作成した欄だけが次の選択を取得することを確認します。

工程5-7では3バージョンとも、検証用のOutlinerが生成した `QmayaDragData` の
`text/plain` に DAG パスが入り、同じデータを使った Qt のドラッグ開始・ドロップイベントで
指定が1回確定することを確認しました。自動操作では元の中ボタン押下処理が戻らなかったため、
実際にマウスを移動し、ボタンを離して操作を終えるところまでは確認していません。

**候補の検索と確定（5-8）**　[`SearchableComboBox`](../../ui/README.md#候補の検索と確定) は
通常の Qt 環境で次のように確認します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_searchable_combo_box.py
```

- 大文字・小文字を区別しない部分一致、角括弧を含む名前、入力と上下移動の間の確定値、
  クリックと Enter の通知回数、同名候補と元の行番号を確認します。
- Esc・Tab・再表示、候補なし、明示的な空欄、無効な行、モデルと表示列の差し替え、
  表示件数の上限を確認します。

**属性とインデックスの指定（5-9）**　接続候補の照合と
[`AttributePicker`](../../ui/README.md#属性とインデックスの指定) を個別に確認します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\ctrl_shp\test_source_candidates.py tests\maya\ctrl_shp\test_deform_source.py
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_attribute_picker.py
```

- 型・単位による優先度と定義順、成分数、非一意名、回転順序、複合配列と多段配列の除外を確認します。
- ノード欄との連動、検索・空欄の確定、論理番号の初期値と変更、既存配線の表示、属性の改名と
  削除、Undo を確認します。未使用番号の照会で要素を作らず、接続や履歴も変えないことを確認します。

**接続状態の表示（5-10）**　[`StatusIndicator`](../../ui/README.md#接続状態の表示) の
描画色、直径、ツールチップ、無効な指定を拒否した後の表示を確認します。
複数選択と外部からの配線変更に応じた色と説明の切り替えは利用側のテストで確認します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_status_indicator.py
```

#### 工程5-15 総合確認

各版の配布用 `bdUtilNodes.mll` を必須にして、`tests/maya/ctrl_shp` 全体を
Maya standalone で実行しました。Maya 2025／2026／2027 ともに **416件成功** し、
失敗・スキップはありません。ネイティブ専用テスト、共通 UI、Maya 本体の操作は別集計です。

```powershell
.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests/maya/ctrl_shp -q --tb=short
.\scripts\test-pytest-maya2026.cmd -RequirePlugin tests/maya/ctrl_shp -q --tb=short
.\scripts\test-pytest-maya2027.cmd -RequirePlugin tests/maya/ctrl_shp -q --tb=short
```

| 検証項目 | 主なテストファイル | 照合した内容 |
| --- | --- | --- |
| 本体とフォーカスの独立性 | `test_controller_settings.py`、`test_shape_switch.py` | 通常版・変形版の4通り、同名属性、事前確認と同型再指定での実体・選択・履歴の維持 |
| 追加属性の保護 | `test_safe_deletion.py`、`test_shape_switch.py`、`test_shape_restore.py` | 追加属性の接続有無、`None` での親単位の除外、残す本体に追加属性がある場合のフォーカス単独操作、全件除外時の履歴 |
| 置換と配線 | `test_shape_connections.py`、`test_shape_replacement.py`、`test_shape_reconnect.py` | 削除前の全切断、置換対象間の入出力、変換ノード、配列の論理番号、対象外の警告、復元失敗時の巻き戻し |
| 変形入力と接続方式 | `test_deform_input_modes.py`、`test_deform_inputs.py`、`test_restore_deformation.py` | 一括・成分別・混在、初回変換、意図した切断、改名追従、消失時の初期化と警告、同名ノードへの誤接続防止 |
| フォーカスの範囲と復元 | `test_focus.py`、`test_focus_range.py`、`test_focus_copy.py`、`test_shape_restore.py` | 先頭配置、3方式の範囲、入力のコピーと独立性、OFF と `None` からの再作成、両役をまたぐ変形入力 |

`test_stage5_integration.py` では、次の組み合わせを5件追加しました。

- **一部の親を保護した往復置換（2件）**　3つの親の変形入力と中央の親の追加属性に
  同じ出力を接続し、両端の親のシェイプ同士を `visibility` で接続します。
  本体・フォーカスそれぞれで通常版への置換と変形版への復元を行い、各操作と
  Undo／Redo ごとに中央の実体、共有配線、両端の接続、両役の設定を照合しました。
- **変形設定のコピー後に範囲を取得（3件）**　本体の変形前の X 範囲を −1～5、
  コピーする行列を X 倍率 −2、X 移動 7 としました。範囲を再取得した後の
  フォーカスのローカル境界は通常取得で −3～9、原点中心で 1～13、原点を中心に
  全体を含めると −3～17 となり、各範囲に変形を一度だけ適用した値と一致しました。

##### 調整枠の表示と再生時間

専用の Maya 本体で通常版 Cube を1,000個作り、それぞれの親の先頭にフォーカスを置きました。
通常版、変形版の未接続、変形版の行列接続の3条件で、`showShape` の OFF と ON を
別シーンで測りました。全条件で親グループを Y 軸で回転し、行列接続のときは全件で
共通のドライバーを使い、Z 軸で −12～12度回転させました。先頭のフォーカスのローカル幅は
1、13、25フレームで、接続時は 1.18606、1、1.18606、ほかはすべて1でした。
枠を表示しても非表示にしても同じ値です。

各セルは **キャッシュ OFF ／評価キャッシュ充填後** の1フレーム間隔あたりの時間（ms）です。
1～25フレームを再生して停止するまでの実時間を24で割り、初回を除く3回の中央値を取りました。
各試行のビューポート描画後の通知は24回です。評価キャッシュは `syncOnly` で充填し、
測定直前に2～25フレームの全範囲を確認しています。

| 先頭のフォーカス | 調整枠 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | --- | ---: | ---: | ---: |
| 通常版 | OFF | 3.18 / 3.30 | 3.56 / 3.85 | 3.44 / 4.18 |
| 通常版 | ON | 6.49 / 9.09 | 7.79 / 7.50 | 7.27 / 8.37 |
| 変形版・未接続 | OFF | 3.17 / 3.38 | 4.09 / 3.68 | 3.55 / 3.59 |
| 変形版・未接続 | ON | 6.77 / 8.72 | 8.50 / 8.97 | 7.08 / 8.34 |
| 変形版・行列接続 | OFF | 11.28 / 4.37 | 13.49 / 4.40 | 12.37 / 4.89 |
| 変形版・行列接続 | ON | 44.85 / 44.63 | 65.02 / 68.56 | 43.80 / 46.93 |

3版とも Maya 内のアクティブなビューポートは956×676、並列評価、MSAA・線の AA・
HUD・プロファイラーは OFF です。OS の前面ウィンドウにはできなかったため、
全試行で前面判定が false のまま変化しないことを確認しました。比較は今回の同条件内に限ります。
工程5-0の前面での値や、操作中のフレームレートと直接比較することはできません。
行列接続ありでは、全件の枠を表示すると評価キャッシュ充填後も再生に時間がかかります。
調整する対象だけ枠を表示し、作業後は OFF に戻すと負荷を抑えられます。

**未解決の事象**　Maya 2027 の予備計測で、通常版の枠1,000件を同じシーンで
一斉に OFF から ON にして時刻を変えた際、描画中にアクセス違反で専用プロセスが
異常終了しました。スタックに `OGSMayaCompoundNode::doRenderItemsHaveEffectInstances`
がありました。表示変更後に描画を挟んだ再試行では、再生後も評価キャッシュが空で
測定条件を満たしませんでした。原因と再現頻度は未確定です。表は初めから各表示状態で
作成したシーンの定常再生で、一括切り替え直後の安定性は引き続き調査対象です。

**再計測**　[計測スクリプト](../../../../../native/maya/experiments/fixed_cube/focus_playback.py)を
既存の専用ランチャーから起動します。通常は OS の前面も必要です。上記の条件には
`{"active_view_only":true}` を UTF-8 の JSON に保存し、次の例のように渡します。
バージョンとプラグインの年を合わせ、出力先は毎回空の新しい場所にします。

```powershell
.\native\maya\experiments\fixed_cube\launch.ps1 -MayaVersion 2027 `
    -PluginPath .\bakedanuki\bakedanuki-util\plug-ins\maya2027\bdUtilNodes.mll `
    -Mode geometry -OutputDirectory .\build\focus515\maya2027_run1 `
    -BenchmarkScript .\native\maya\experiments\fixed_cube\focus_playback.py `
    -RunMetadataPath .\build\focus515\view.json -Cases playback -Counts 1000 `
    -Frames 25 -Warmup 1 -Trials 3 -CachedPlaybackProbe -ForceSelfExit -TimeoutSeconds 260
```

#### 工程5-16 安定性の向上と高速化

[工程5-15の結果](#工程5-15-総合確認)を基準に、[開発順](roadmap.md#工程5-16-安定性の向上と高速化)に沿って
調査しました。[総合確認と改善前後の比較](#5-16-6-総合確認と改善前後の比較)に採用した改善と残る課題をまとめました。

##### 5-16-1 一括表示直後の異常終了

**元の手順**　工程5-15の[予備計測](#調整枠の表示と再生時間)では、通常版 Cube と
通常版フォーカスが各1,000件ある同じシーンを使いました。枠を隠して1～25フレームを
キャッシュ OFF で4回、評価キャッシュで4回再生し、キャッシュを無効にしました。
25フレーム目で全件の `showShape` を ON にし、1、13、25フレームへ順に移動する
`currentTime` の呼び出し中に異常終了しました。元のログでは3回のうちどの呼び出しかは不明です。

**再検証の方法**　作業中の Maya と設定を共有しない専用プロセスで実施します。
[一括表示の検証スクリプト](../../../../../native/maya/experiments/fixed_cube/focus_transition.py)は
[再生計測](../../../../../native/maya/experiments/fixed_cube/focus_playback.py)のシーン作成と
再生条件を使い、表示変更の前後を `transition.jsonl` に記録します。
既存の定常再生の計測では、表示状態ごとに初めから別のシーンを使います。

```powershell
$root = '.\native\maya\experiments\fixed_cube'
.\native\maya\experiments\fixed_cube\launch.ps1 -MayaVersion 2027 `
    -PluginPath .\bakedanuki\bakedanuki-util\plug-ins\maya2027\bdUtilNodes.mll `
    -Mode geometry -OutputDirectory .\build\focus516\cases_2027_run1 `
    -BenchmarkScript "$root\focus_transition.py" `
    -RunMetadataPath "$root\focus_transition_cases.json" -Cases playback -Counts 1000 `
    -Frames 25 -Warmup 1 -Trials 3 -CachedPlaybackProbe -ForceSelfExit -TimeoutSeconds 240
```

バージョンとプラグインの年を合わせ、実行ごとに新しい出力先を使います。
[条件一覧](../../../../../native/maya/experiments/fixed_cube/focus_transition_cases.json)の
`transitions` の各項目でシーンを作り直します。同じ起動内の複数条件は履歴の影響を受け得ます。
特定の条件だけを独立して再試行する場合は、該当する項目だけを残した別の JSON を渡します。

| 項目 | 既定の動作と比較条件 |
| --- | --- |
| `count` | 条件ごとの親の数。ランチャーの `-Counts` よりこちらを優先 |
| `shape` | `normal` は通常版フォーカス、`deformable` は未接続の変形版、`driven` は行列接続した変形版。対照の `cube`、`sphere`、`locator` は本体と同じ親の先頭シェイプ、`group` は本体だけの親グループの `visibility` を切り替える |
| `history` | `release` は元の再生履歴。`off` は全再生で無効、`keep` は評価キャッシュを有効にしたまま表示、`fresh` は事前再生を省く |
| `action` | `scrub` は元の時刻変更、`unchanged` は非表示のまま移動、`show` は表示と描画だけ。`refresh` は表示直後の描画、`rewind` は表示前の1フレームへの移動を追加。`both` は両方とイベント処理、`play` は1フレームに戻して表示直後に再生 |
| `check_cache` | 有効な場合だけ切り替え後に追加で再生し、評価キャッシュの充填範囲と登録点数を調べる |

各条件の `case` は0始まりです。`setup` は準備開始、`setAttr` は表示変更直前、
`currentTime` と `refresh` は各呼び出し直前、`transition_done` は操作終了、
`done` は追加確認を含む完了を表します。`results.json` の途中結果だけで判断せず、
`maya.log`、`python_stacks.log`、`process_exit.json`、`launcher_exit.json` と照合します。
キャッシュが空でもその観測を記録して続行するため、完走と全範囲の充填は別に判定します。

**描画処理とログの照合**　[登録箇所](../../../../../native/maya/plugins/bdUtilNodes/src/plugin.cpp)では
工程5-16-1の時点ではフォーカスの通常版と変形版が同じ Geometry Override を使っていました。
[`showShape` の変更](../../../../../native/maya/plugins/bdUtilNodes/src/nodes/BdCtrlShpFocusBoundingBoxNode.cpp)は
描画の更新を要求し、評価キャッシュの監視対象にもなります。
[枠の描画処理](../../../../../native/maya/plugins/bdUtilNodes/src/nodes/BdCtrlShpFocusBoundingBoxGeometryOverride.cpp)は
非表示時に既存の線の描画項目を取り除き、初回表示時に項目を作り、シェーダーを設定して
統合を要求します。[通常版 Cube](../../../../../native/maya/plugins/bdUtilNodes/src/nodes/BdShpLCubeGeometryOverride.cpp)
にも並列更新と統合の指定があります。これだけでは実際の統合の有無や障害の原因は分かりません。

| 記録 | 異常終了したときの操作 | 描画スタックの先頭 |
| --- | --- | --- |
| 工程5-15、Maya 2027 | フォーカスの枠を一括表示した後の時刻変更 | `OGSMayaCompoundNode::doRenderItemsHaveEffectInstances` → `NeedsMaterialRealize` |
| 工程5-16-1、Maya 2027 | 6つ目のシーンで1,000件の親グループを再表示して最初に描画。枠は OFF、時刻変更の試行前 | `AttributeLODList::GetClosestCacheContainer` → `OGSMayaCompoundNode::cacheContainer` → `getRenderItemListIterator` |
| 過去の Fin 付き Cube 研究、Maya 2025 | フォーカスのない1,000件を親グループで一括表示して初回描画 | `OGSMayaCompoundNode::doRenderItemsHaveEffectInstances` → `NeedsMaterialRealize` |

2行目は `setup` 中のアクセス違反を記録した後、専用プロセスが終了せず、ランチャーが
起動時の実体を照合して240秒の制限で終了しました。表示前に時刻を戻す `rewind` は
まだ実行していません。3行目の研究版は現行の配布プラグインとは別の DLL です。
同じ関数名が現れても原因の同一性は未確定です。

**再試行の結果**　工程5-15で異常終了した `build/focus515/maya2027_d` と同じ
計測スクリプトと DLL をハッシュで照合し、Maya 2027 を毎回起動し直して2回試しました。
2回とも一括表示後の時刻変更3回とキャッシュ OFF の再生4回を通過しました。続く評価
キャッシュの充填確認で停止したため、計測全体は2回とも失敗です。元の記録と今回の
ビューポートはともに956×676、並列評価、Maya 内のアクティブビューを使用しました。
OS の前面判定は元の記録が false、今回が true で、この差の影響は未検証です。

次に操作ごとに記録を追加して比較しました。各行の出力先はローカルの
`build/focus516/` 配下です。完了数は `done` の件数で、元の異常終了は全試行で0件でした。

| 出力先 | 条件と試行数 | 結果 |
| --- | --- | --- |
| `original_27`、`original_27b` | 上記の元の計測を各1回 | 2回ともキャッシュの検査で停止 |
| `baseline_202{5,6,7}_a` | 各版で通常版1,000件。元の操作、非表示を維持、全再生でキャッシュ OFF、事前再生なし、評価キャッシュを維持の順に各1回 | 各版5/5完了 |
| `cases_202{5,6}_a` | 条件一覧を各版で1巡。先頭と末尾で通常版1,000件の元の操作を反復し、その他は各1回 | 各版15/15完了 |
| `cases_2027_a`、`resume_2027_a` | 同じ一覧の0～4を完了後、5の準備中に上表の別のアクセス違反が1回。新たな起動で非表示維持の対照1件と5～14を実行 | 2プロセスに分けて15条件を完了。対照も完了 |
| `ungroup_2027_a` | 専用環境の条件 JSON に `"normal_case": {"consolidate_world": false}` を追加し同じ一覧を1巡 | 15/15完了。全件で表示変更直前の `consolidateWorld` が OFF |

**評価キャッシュ**　Maya 2027 で追加再生を観測した4回の起動では、いずれも最初の
シーンで1回目の評価キャッシュ再生直後に1～25フレームが揃い、ビューの再有効化後に
登録点数が0、充填範囲が空になりました。通常版の表示後は3,002点、非表示を維持した
`resume_2027_a` の先頭では2,002点からの変化です。後続シーンでの同じ確認と
Maya 2025／2026 では範囲が保たれました。

後半3回の起動では、1フレームへの巻き戻し、再描画、最初のイベント処理、
パネルの有効化、`setFocus` 直後まで充填済みで、続く `processEvents()` 後に
空になりました。キャッシュは有効なままで、再生し直しても2フレーム目が欠けました。
処理待ちだったイベントの内容やアクセス違反との因果関係は不明です。調整枠の
表示変更も描画の統合も、このキャッシュ消失の必須条件ではありません。

**判断**　調整枠の ON と時刻変更がなくても大量の描画項目が現れる場面で障害が起きています。
共通の調査候補は Viewport 2.0 の描画項目の作成・更新です。元の異常終了を安定して
再現できず、フォーカス固有の不具合、Maya のバージョン依存、描画の統合の影響は
確定できません。統合の無効化や強制再描画を製品に加える根拠は得られませんでした。
[工程5-16-5](#5-16-5-調整枠を表示したときの再生負荷)では定常再生の計測と分けて一括表示を再確認しました。再発時には
シーン準備中か表示変更後かを記録し、初回と反復、OS の前面状態、描画スタックを照合します。

##### 5-16-2 直接接続の照会回数

[表示用の照会](../ctrl_shp.md#工程5-16-2-直接接続の共有)と、削除・置換を
実行する処理の配線取得を分けました。比較元は tools `26fd435`、util `128c5c9e`。
tools の `scripts/measure_stage4_maya.py` で `--standalone --stage5 connections` を
指定し、Maya 2025／2026／2027 で1・100・1,000件を選択しました。
本体とフォーカスがいずれも変形版で、各シェイプに外部の同じ行列を1本ずつ接続しています。

1,000件の選択変更1回で、シェイプの直接接続を列挙した延べ件数を示します。
旧版は保護判定用の対象数と、別に配線を列挙した変形設定の数を合計しました。
新版は `_direct_connections()` に渡したシェイプを数えました。
3版で同じ結果になり、1件・100件でも件数に比例しました。

| タブ | 旧版の保護判定 | 旧版の変形設定 | 旧版合計 | 新版合計 | 新版で表示する変形設定 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 形状 | 2,000 | 0 | 2,000 | 2,000 | 0 |
| 変形 | 3,000 | 1,000 | 4,000 | 2,000 | 1,000 |
| フォーカス・変形を展開 | 4,000 | 1,000 | 5,000 | 2,000 | 1,000 |
| フォーカス・変形を折りたたむ | 3,000 | 0 | 3,000 | 2,000 | 0 |

Maya 2025 の `tests/maya/ctrl_shp` で418件が合格しました。
`test_deform_input_states.py` では、通常の独立した照会と変更可否・変形設定が
一致すること、同じシェイプを二度走査しないことを確認します。両端が処理対象の配線、
接続先のロック、追加属性で保護した親、単位変換、配列要素、一括・成分別の混在、
切断済みの候補も対象です。選択から表示完了までの時間は tools の検証記録を参照してください。

##### 5-16-3 通常版 Cube の削除可否判定

フォーカス、追加属性、接続のない通常版 Cube を選択し、形状タブで `None` を選べるか
判定する時間を測りました。第4段階（tools `56500fa`、util `6bbb2f01`）、工程5-15
（`43540d2`、`ff9255ef`）、現行版（`14a466a`、`5e6b7d86`）を比較しています。
tools の `scripts/measure_stage4_maya.py` に `--standalone --stage5 cube-detail` を指定し、
1・100・1,000件の選択中は処理単位で測り、件数分の関数に計測処理を挟むことを避けました。
操作全体の反復条件、個別の試行とログの場所は tools の `docs/testing.md` に記載しています。

1,000件選択中の `ShapeQuery.__init__()` は各版で1回です。第4段階から現行版への
中央値の変化は Maya 2025／2026／2027 の順に 8.2→8.2、8.9→9.5、9.7→10.3ms でした。
同じく1回の `ShapeQuery.preview_shape(shape_type=None)` は 4.0→9.0、4.7→10.0、
4.9→10.4ms で、工程5-15でも既に 9.3、9.7、10.3ms かかっています。

次の表は同じシーンで Window を閉じた後、1,000件を対象に各処理を単独で測った結果です。
各列は初回を除く15回の中央値（ms）です。削除可否は毎回新しい `ShapeQuery` を作り、
構築時間を除いて計測しました。追加属性と接続の列は準備したノードを使って別々に呼び出した
参考値です。削除可否の列には両処理が含まれるため、3列を合計できません。

| Maya | 比較対象 | 削除可否 | 追加属性の保護 | 接続の確認 |
| --- | --- | ---: | ---: | ---: |
| 2025 | 第4段階 | 4.447 | 対象外 | 1.099 |
| 2025 | 工程5-15 | 7.910 | 1.745 | 1.895 |
| 2025 | 現行版 | 8.005 | 1.707 | 2.095 |
| 2026 | 第4段階 | 4.295 | 対象外 | 1.078 |
| 2026 | 工程5-15 | 9.040 | 1.877 | 2.079 |
| 2026 | 現行版 | 9.500 | 1.898 | 2.445 |
| 2027 | 第4段階 | 5.005 | 対象外 | 1.277 |
| 2027 | 工程5-15 | 10.017 | 1.939 | 2.437 |
| 2027 | 現行版 | 11.187 | 2.011 | 2.946 |

- 第4段階では `getConnections()` で接続の有無を調べ、接続があれば削除を中止しました。
- 工程5-15以降は各親で `_protection_reason()` を呼び、さらに保護対象と削除対象を区別して
  配線の両端を調べます。工程5-15の接続列は `shape_connections()`、現行版は対象の辞書を
  事前に用意し、新しい `ConnectionQuery` の `for_shapes()` を最後まで列挙した時間です。
- 現行版では追加属性の保護に約1.7～2.0ms、未接続の確認に約2.1～2.9msを要しました。
  接続の確認は第4段階にも存在します。親ごとの削除対象や保護範囲の組み立てなども含むため、
  約5msの差のすべてをどちらか一方に帰属させることはできません。

型に備わる属性数を事前確認内で共有する案と、未接続時の配線情報の組み立てを省く案は
[一括置換](#5-16-4-一括置換)と合わせて検証しました。

##### 5-16-4 一括置換

tools の `scripts/measure_stage4_maya.py` で工程5-16-3（tools `2e54d84`、
util `d4307848`）と[今回の変更](../ctrl_shp.md#工程5-16-4-一括置換の高速化)を比較しました。
各版の mayapy を独立して起動し、変形版の本体とフォーカスへ同じ `driver.matrix` を接続します。
フォーカスを先頭に残し、変形タブで本体だけを通常版、変形版の順に切り替えます。
tools の `docs/testing.md`「工程5-16-4 一括置換の高速化」に、1・100・1,000件の
操作全体の時間と再計測手順を記載しています。

以下は Maya 2025 の1,000件の内訳です。`--standalone --stage5 replace-detail` で測った
初回を除く3回の中央値（ms、変更前→変更後）です。切断は削除に、警告はコマンドに含まれます。
独立した試行で集計した操作全体の時間には、内訳計測の負荷は含まれません。

| 処理 | 通常版へ | 変形版へ |
| --- | ---: | ---: |
| コマンド内の事前確認 | 16.1→15.4 | 11.0→10.0 |
| 置換元の設定退避 | 497.5→220.9 | 413.9→206.2 |
| 切断・削除 | 66.8→61.5 | 36.3→34.2 |
| うち切断前の確認と切断 | 26.5→26.0 | 2.3→1.5 |
| 新しい実体の作成予約 | 33.7→32.0 | 35.9→34.3 |
| 設定値の復元予約 | 410.3→149.7 | 423.4→156.7 |
| 接続の復元・警告文の作成 | 215.7→9.8 | 15.0→15.5 |
| 警告出力 | 5.7→5.4 | 0.0→0.0 |
| コマンド本体 `apply_build` | 1478.2→708.3 | 1144.4→677.7 |
| tools のツリー更新 `TreeAppearance.flush` | 2583.4→61.8 | 2503.2→63.4 |

- 両方向とも、設定の退避と復元予約が短縮しました。属性定義の照合、値の型・範囲の検証を
  残し、型ごとの読み書きに一括編集と同じ処理を使います。
- 通常版に戻すときは、既知の変形入力の最上位属性がない場合に全属性の探索を省きました。
  警告出力は通常版で1,000回、変形版で0回です。警告の件数と内容は変えていません。
  変形版に戻すときは、本体の入力を全件復元します。どちらの方向も Undo と Redo の直後まで
  全親の本体の型、フォーカスの位置と配線、本体への接続を照合しました。

続いて、[通常版 Cube の削除可否判定](#5-16-3-通常版-cube-の削除可否判定)と同じ未接続の
1,000件で `--stage5 cube-detail` を使いました。前節の現行版→今回の変更、各15回の
中央値（ms）です。右端は tools の `build/stage49/standalone<年>-<識別子>/result.json` の
変更後の識別子です。

| Maya | 削除可否 | 追加属性の保護 | 接続の確認 | 識別子 |
| --- | ---: | ---: | ---: | --- |
| 2025 | 8.005→7.894 | 1.707→0.992 | 2.095→1.838 | `y3nqo4it` |
| 2026 | 9.500→8.059 | 1.898→1.014 | 2.445→2.002 | `gua65ms0` |
| 2027 | 11.187→8.262 | 2.011→0.783 | 2.946→2.210 | `s5zdkrrj` |

両案とも個別処理が3世代で短縮したため採用しました。削除可否全体では2025の差は約0.1msに
とどまります。実体ごとの追加属性とロック、削除直前の再確認は維持しています。
`tests/maya/ctrl_shp` で、同型の一部だけに追加属性がある場合、確認後に増えた配線、
単位の異なる設定の転送、同じ値の再予約、外部接続と失敗時の巻き戻しも確認します。

##### 5-16-5 調整枠を表示したときの再生負荷

[変形版フォーカスの調整枠](../ctrl_shp.md#工程5-16-5-変形版フォーカスの調整枠)を
通常版から分け、変形前の頂点・辺と変形行列を別々に更新しました。

**比較条件**　[工程5-15の再生計測](#調整枠の表示と再生時間)と同じく、通常版 Cube と
フォーカスを各1,000件、親の回転と接続時の行列の変形を25フレームで再生しました。
各欄は **キャッシュ OFF ／評価キャッシュ充填後** の順に、変更前（util `4b40af11`）→
変更後の時間を示します。1フレーム間隔あたりの実時間（ms）で、初回を除く3回の中央値です。
各試行の描画後の通知は24回で、充填後は2～25フレームの全範囲を確認しました。
ビューポートは956×676、Maya 内ではアクティブで OS の前面判定は全試行で false です。
両版とも同じ前面状態で3バージョンが揃った一巡分を比較しました。作業環境での記録は
`build/focus5165/` の変更前が `base_年`、変更後が `repeat_年` です。

| フォーカス | 枠 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | --- | ---: | ---: | ---: |
| 通常版 | OFF | 3.51 → 3.30 ／ 3.28 → 3.49 | 3.65 → 3.48 ／ 3.84 → 3.43 | 4.38 → 3.55 ／ 3.72 → 3.62 |
| 通常版 | ON | 7.24 → 7.87 ／ 7.60 → 8.19 | 6.99 → 6.47 ／ 7.67 → 7.65 | 7.10 → 7.02 ／ 7.89 → 7.96 |
| 変形版・未接続 | OFF | 3.37 → 3.91 ／ 3.38 → 4.62 | 3.35 → 4.08 ／ 3.40 → 5.06 | 3.60 → 4.44 ／ 4.00 → 5.07 |
| 変形版・未接続 | ON | 9.48 → 10.86 ／ 7.62 → 12.01 | 6.74 → 10.45 ／ 7.78 → 11.15 | 7.22 → 11.18 ／ 8.83 → 11.39 |
| 変形版・行列接続 | OFF | 11.58 → 5.04 ／ 4.23 → 5.52 | 13.35 → 5.19 ／ 4.66 → 6.01 | 12.02 → 5.41 ／ 4.82 → 6.67 |
| 変形版・行列接続 | ON | 45.52 → 12.53 ／ 50.59 → 12.59 | 46.98 → 12.75 ／ 45.96 → 13.77 | 46.19 → 13.94 ／ 45.21 → 13.79 |

行列接続で枠を表示したときの3回の最小～最大（ms）も示します。

| Maya | キャッシュ | 変更前 | 変更後 |
| --- | --- | ---: | ---: |
| 2025 | OFF | 42.95～47.07 | 12.51～13.34 |
| 2025 | 充填後 | 45.66～51.37 | 12.50～12.59 |
| 2026 | OFF | 44.08～49.44 | 12.73～13.12 |
| 2026 | 充填後 | 45.95～47.14 | 13.48～14.10 |
| 2027 | OFF | 43.39～46.65 | 12.95～14.14 |
| 2027 | 充填後 | 44.88～45.60 | 13.42～14.12 |

**結果**　行列接続・表示時に1フレーム間隔を約69～75%短縮しました。
従来は評価キャッシュ充填後も、枠を表示すると非表示時より約40～46ms長くかかりました。
変更後は、評価キャッシュ充填後の表示・非表示の差が約7.1～7.8msです。
境界の計算と線の本数を保ちながら、変形のたびに頂点と辺を再転送する処理を省きました。
この比較には VP2 の更新と描画を含みます。GPU 単体の時間は測っていません。

一方、未接続で枠を表示した場合も、変形版は各パスの親行列と表示状態を調べます。
未接続1,000件では表示時に約1.4～4.4ms、非表示時に約0.5～1.7ms増えました。
行列接続・非表示時はキャッシュ OFF で短縮し、充填後は約1.3～1.9ms増えました。
変形版は変形入力を接続して使う前提のため、未接続時の負荷増加を考慮した上で、
接続した枠を表示して再生する際の短縮効果を優先し、SubScene Override を採用しました。
変形を使わない場合は通常版を選び、調整を終えたら枠を隠すと負荷を抑えられます。

別の一巡で、変更後の OS 前面判定が true の場合も行列接続・表示時は13.11～15.63msでした。
同じ条件での比較表には含めていません。変更前の再試行は前面判定が false で、
Maya 2025 は66.19／68.06ms、2026 は43.23／46.99ms、2027 は途中で異常終了しました。
環境や実行ごとのばらつきがあるため、表の短縮率はこの計測条件での値です。

**試作と採否**　Maya 2025 の別プロセスで、辺のインデックスだけを維持する試作は
行列接続・表示時の `currentTime(1)` 中にアクセス違反で終了したため、採用していません。
バックアップ先のプラグインの読み込み待ちになった試行も比較から除外しました。
完走した試行では配布パスのバイナリを使い、起動時と終了時のハッシュを照合しています。

描画行列だけを更新する最初の試作では、行列接続・表示時の中央値は14.88／15.09ms、
未接続・表示時は14.45／14.45ms でした。既存の表示監視で DAG パスや表示設定を再利用する
試作ではそれぞれ13.67／12.84ms、11.46／10.78ms になり、後者の方式を採用しました。
この2試作はともに Maya 2025 の OS 前面判定が false の条件です。

**画像と境界**　[調整枠の検証スクリプト](../../../../../native/maya/experiments/fixed_cube/focus_preview.py)を
[再計測の起動例](#調整枠の表示と再生時間)で `-BenchmarkScript` に指定し、`-Counts 1` と
新しい `-OutputDirectory` を使います。3バージョンとも次の照合を通過しました。

- 本体から離した枠の8頂点と12辺の中点すべてで、非表示時の画像からの変化を投影先の
  前後3px以内で確認しました。Matrix → Scale → Quat → Rotate → Matrix の往復、
  負の倍率、回転順序の変更を含みます。ローカル境界は変形した8頂点の最小・最大と
  各軸で誤差 `1e-6` 未満でした。
- 枠を隠して親を選択し、F キー相当の `viewFit` を実行したときの中心のずれは最大1pxでした。
  再生計測でも1、13、25フレームの行列接続時の幅は表示・非表示とも1.18606、1、1.18606でした。
- 通常版と行列接続した変形版で2、9、17フレームの描画を個別に取得し、通常再生、充填中、
  充填後の各フレームの RGBA のハッシュが対応する参照画像と一致しました。
- 同じ変形版を2つの親に付け、片方の移動・非表示・再表示、寸法変更と復元、
  片方の削除と Undo を行いました。片方だけ表示したときは20点、両方のときは40点で確認し、
  復元時には元の画像とも一致しました。

**一括表示直後**　[一括表示の検証手順](#5-16-1-一括表示直後の異常終了)で
`count=1000`、`shape=driven`、`history=release`、`action=scrub` を1条件ずつ独立した
プロセスで試しました。変更後の3バージョンと、`shape=normal` にした Maya 2027 で各1回、
25フレーム目で一括表示し、直後に1、13、25フレームに移動して再描画できました。
`toggle_年` と `normal_2027` の `transition.jsonl` はすべて `done` まで進み、終了コードは0でした。

**追加の異常終了**　Maya 2027 で旧版の定常再生を再計測中、行列を接続して枠を表示した
シーンで `currentTime(1)` 中にアクセス違反が発生しました。OS の前面判定は false で、
描画スタックは `RenderItemListIterator::item` → `OGSMayaGeometryEvaluator::gatherGeometryRequirements` です。
Maya 2025 の辺だけを再利用した試作と、スタックの先頭と Python 側の呼び出し位置が共通です。
両方とも初めから枠を表示していたため、一括切り替えがなくてもこの障害は起きています。
[工程5-15の一括表示](#調整枠の表示と再生時間)とはスタックの先頭が異なり、同じ原因とは断定できません。
旧版の Maya 2027 のプロセスは終了しなかったため、260秒でランチャーが起動時の
プロセス情報を照合して終了しました。変更後は3バージョン各2回の定常再生試験で
同じ障害は起きていません。発生頻度が不明なため解決済みとはしていません。
作業環境の原記録は `build/focus5165/` 配下の `edges_2025`、`old_2027` の `maya.log`、
`python_stacks.log`、`process_exit.json` です。

##### 5-16-6 総合確認と改善前後の比較

[工程5-15と同じ手順](#工程5-15-総合確認)で配布用プラグインを必須にして再実行し、
Maya 2025／2026／2027 で `tests/maya/ctrl_shp` は各421件成功しました。tools 側の
Editor 関連は各402件成功です。外部からの変更、追加属性のある親だけの除外、入出力の復元、
手動切断と未使用の接続方式の保持、Undo／Redo を確認しました。さらに Editor で2件の
本体とフォーカスの再接続直後に意図的に失敗させ、変更の巻き戻し、親の選択と一時情報の
維持、同じ選択のまま再試行した結果と履歴を照合しました。

**照会・置換**　tools `43540d2` と util `ff9255ef` を基準に、tools `99376e3` に
列ヘッダーの修正を加えた版と util `5f66ff6e` を比較しました。各版の standalone で
初回を除く3回を2プロセスずつ実行し、反復6回の中央値で比較しました。
1・100・1,000件の各操作、試行ごとの記録先、Fキーの結果は tools の
`docs/testing.md`「工程5-16-6 総合確認と改善前後の比較」に記載しています。

- [直接接続の共有](#5-16-2-直接接続の照会回数)で、1,000件選択時に変形タブは
  4,000→2,000件、フォーカスタブは5,000→2,000件と、各シェイプ1回の列挙で済みました。
  各タブの選択時間を約48～52%、約42～44%短縮しました。削除・置換時には再確認します。
- [設定の退避・復元と保護判定の改善](#5-16-4-一括置換)に加え、tools で形状列の幅の
  再計算をまとめました。1,000件の一括置換は両方向とも約72～76%短縮しました。
  この計測時点では、通常版への置換時に退避した入力も警告していました。
  [工程5-17](#5-17-シェイプ置換時の警告)でこの警告の条件を変更しました。
- 通常版 Cube だけの1,000件選択は、Maya 2025 で71.0→71.5ms、2026 で77.7→73.3ms、
  2027 で82.1→88.9msでした。[追加属性と未接続の判定](#5-16-3-通常版-cube-の削除可否判定)
  の処理時間と、UI を含む選択全体の応答は別に評価します。全体の短縮は一貫していません。

**プラグインの比較条件**　工程5-15と工程5-16-5直前の配布用 `bdUtilNodes.mll` が
各年で同一であることを Git の blob ID で確認しました。旧版の再生値には
[工程5-16-5](#5-16-5-調整枠を表示したときの再生負荷)の `build/focus5165/base_年` を使い、
現行版の配布ファイルであらためて同じ試験を行いました。各版の先頭12桁を示します。

| Maya | 工程5-15 | 現行版 |
| --- | --- | --- |
| 2025 | `e8044a4782d0` | `4b2acf61c13f` |
| 2026 | `5a60f609da31` | `b3bf11b03f35` |
| 2027 | `166714a1ab5e` | `c12652034c21` |

**定常再生**　[再生計測の起動例](#調整枠の表示と再生時間)で通常版 Cube と
フォーカス各1,000件を25フレーム再生し、初回を除く3回の中央値を比較しました。
各欄は **キャッシュ OFF ／ 評価キャッシュ充填後** の順に、旧版 → 現行版の
1フレーム間隔の実時間（ms）を示します。両版ともアクティブなビューは956×676、
OS の前面判定は false で、各試行とも描画後の通知は24回でした。

| フォーカス | 枠 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | --- | ---: | ---: | ---: |
| 通常版 | OFF | 3.51 → 3.40 ／ 3.28 → 3.46 | 3.65 → 3.54 ／ 3.84 → 4.24 | 4.38 → 3.84 ／ 3.72 → 3.91 |
| 通常版 | ON | 7.24 → 6.96 ／ 7.60 → 7.52 | 6.99 → 7.12 ／ 7.67 → 7.64 | 7.10 → 7.09 ／ 7.89 → 7.98 |
| 変形版・未接続 | OFF | 3.37 → 3.96 ／ 3.38 → 4.57 | 3.35 → 4.36 ／ 3.40 → 5.08 | 3.60 → 4.61 ／ 4.00 → 5.59 |
| 変形版・未接続 | ON | 9.48 → 10.14 ／ 7.62 → 10.92 | 6.74 → 10.81 ／ 7.78 → 14.35 | 7.22 → 10.55 ／ 8.83 → 11.27 |
| 変形版・行列接続 | OFF | 11.58 → 5.14 ／ 4.23 → 6.48 | 13.35 → 5.42 ／ 4.66 → 7.14 | 12.02 → 5.59 ／ 4.82 → 6.66 |
| 変形版・行列接続 | ON | 45.52 → 13.27 ／ 50.59 → 12.73 | 46.98 → 15.46 ／ 45.96 → 12.99 | 46.19 → 13.52 ／ 45.21 → 14.09 |

行列接続・枠表示時の反復3回の最小～最大（ms）です。

| Maya | キャッシュ | 旧版 | 現行版 |
| --- | --- | ---: | ---: |
| 2025 | OFF | 42.95～47.07 | 12.67～13.30 |
| 2025 | 充填後 | 45.66～51.37 | 12.59～13.48 |
| 2026 | OFF | 44.08～49.44 | 13.23～16.22 |
| 2026 | 充填後 | 45.95～47.14 | 12.95～13.58 |
| 2027 | OFF | 43.39～46.65 | 13.51～14.31 |
| 2027 | 充填後 | 44.88～45.60 | 13.90～15.23 |

- 行列接続・枠表示時は約67～75%短縮しました。枠を変形させながら確認する使い方を
  優先して、頂点と辺を再利用し描画行列で追従する方式を維持します。
- 一方、未接続の変形版は枠の表示・非表示とも遅くなりました。行列接続時も枠を隠して
  評価キャッシュを充填した条件では約1.8～2.5ms増えました。変形入力を使わない場合は
  通常版を選びます。新規の通常版は Geometry Override、変形版は SubScene Override を
  基本とし、同じ用途で逆の結果が得られた場合に再検討します。

**一括表示直後と境界**　[工程5-16-5の手順](#5-16-5-調整枠を表示したときの再生負荷)で、
通常版と行列接続した変形版を各年1回ずつ、別プロセスで検証しました。
25フレーム目で1,000件を一括表示し、直後に1、13、25フレームに移動する全6試行が
`done` まで進みました。調整枠の8頂点と12辺の中点、変形方式の切り替え、インスタンスの
表示・削除・Undo、通常再生と評価キャッシュ充填中・充填後の画像も再確認しました。
枠を隠したときの `viewFit` の中心のずれは最大1pxでした。

作業環境では `build/focus5166/` 配下の `playback_年` に定常再生、`normal_年` と
`driven_年` に一括表示、`preview_年` に画像と境界の結果を残しました。
各ディレクトリの `results.json` と `launcher_exit.json`、一括表示では
`transition.jsonl` を照合しました。12プロセスは検証用の終了処理で終了コード0でした。
今回の試験で描画中のアクセス違反は発生しませんでした。
[過去の異常終了](#5-16-1-一括表示直後の異常終了)の原因と発生頻度は未確定です。
別途 tools で確認した F キーの試験は結果保存後の終了待ちで時間切れになっており、
描画中の異常終了の再現件数には含めません。

### 5-17 シェイプ置換時の警告

[退避済み入力の照合](../ctrl_shp.md#工程5-17-シェイプ置換時の警告条件の整理)を
`tests/maya/ctrl_shp/test_shape_replacement.py` で検証します。Maya の警告を収集し、
件数と接続の両端を確認します。

- `retained_inputs` を渡さない場合、通常版にない入力と出力の両方を警告します。
  `visibility` の配線は復元し、Undo で変形入力と出力も元に戻ります。
- 退避後に同名の別実体や別成分に接続し直した場合、古い退避情報で警告を消しません。
  同じ接続元から別の入力や別の本体への配線も区別します。
- 両端を同時に置換し、接続元の属性もなくなるときは、退避した入力でも警告します。

Maya 2025／2026／2027 の実プラグインを使い、`tests/maya/ctrl_shp` は各423件成功しました。

Maya 2025 の standalone では、通常版・変形版 Cube の `scale1P2` と `geoScaleX` に対し、
`attributeQuery` で `connectable=False`、`readable=True` を確認しました。
`connectAttr` で外部の `scaleX` からこれらの属性への入力は作れませんでしたが、
これらの属性から外部の `scaleX` への出力は `isConnected` が `True` になりました。
静的な値の保存だけでは、こうした出力接続を退避したとは判定しません。

### 第6段階 形状の拡充

[第6段階の仕様](../ctrl_shp.md#第6段階-形状の拡充)と[開発順](roadmap.md#第6段階-形状の拡充)に
沿った検証計画です。まず Cube と Circle の往復を確認し、順次、本体32形状の通常版・
変形版の計64型に広げます。Gallery とフォーカス2型は本体の候補から除きます。

#### 工程6-1 本体64型の属性照合

[全32形状の属性構成と互換性](../ctrl_shp_inventory.md)を
[`test_body_attribute_inventory`](../../../../../tests/maya/ctrl_shp/test_ctrl_shp_attributes.py)
で確認します。配布プラグインを必須にし、リポジトリ直下から各年の `mayapy` で実行します。

```powershell
.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests/maya/ctrl_shp -q --tb=short
.\scripts\test-pytest-maya2026.cmd -RequirePlugin tests/maya/ctrl_shp -q --tb=short
.\scripts\test-pytest-maya2027.cmd -RequirePlugin tests/maya/ctrl_shp -q --tb=short
```

1. `shape_names()` の各形状から両版を作成し、`MNodeClass` の登録属性から
   `locator` の継承属性を除きます。チャンネルボックス外に残る属性を接続入力と照合します。
2. 区切りと項目順を保ち、Compound の親を除いて DrawOverride の8項目（工程6-1時点では7項目）を加えます。
   プラグの完全な属性パス、接続可否と型を確認し、数値・列挙の末端については単位、既定値、
   範囲と項目名も各型の NodeOperator から得た定義と照合します。
3. 通常版と変形版の共通部分を照合し、形状別の区画構成と同名の末端にある違いを検出します。
   軸カラーの4型に `deformType` はなく、変形版の入力は Scale に限られます。

工程6-1では Maya 2025・2026・2027 で各424件が成功しました。別途、3世代で取得した
各64型の属性情報を比較して一致を確認しました。ここでの作成は `cmds.createNode` による
調査用です。Editor からの置換・編集や Undo の検証は後続工程に含めます。

#### 工程6-2 形状名と設定の照会

[全形状の定義と設定の照会](../ctrl_shp.md#工程6-2-全形状の定義と設定の照会)を
工程6-1と同じコマンドで確認し、Maya 2025・2026・2027 で各500件が成功しました。

- `test_ctrl_shp_definition.py` で形状名の定数、`ShapeName` と登録済みのノード型・型 ID 順を照合します。
  `tests/typecheck/ctrl_shp_contract.py` で個別の定数のリテラル型、形状名、設定情報の型を検証します。
- `test_ctrl_shp_attributes.py` で全型の公開定義の区画・末端順と `get_values()` を検証し、
  両版の共通部分と `deformType` の有無を照合します。プラグインのロードを禁止した照会も行います。
- `test_controller_settings.py` で全64型の形状名、値、接続、コマンド引数の往復と同じ型への
  静的な値の復元を確認します。軸カラーに存在しない変形方式や接続、無効な列挙項目も検証します。
  `test_settings_transfer.py` で別形状の設定による切断・削除や部分的な適用を防ぎます。

#### 工程6-3 Cube と Circle の置換

工程6-1と同じコマンドで [Cube と Circle の形状間の置換](../ctrl_shp.md#工程6-3-cube-と-circle-の形状間の置換)を確認します。

- `test_circle_replacement.py` で本体なし・通常版・変形版を含む親に対し、作成・同型の再利用・
  双方向の置換・削除を照合します。`set_shape()` で `deformable` を省略すると親ごとの版を保ち、
  `set_deformable()` では形状を保つことを確認します。
- 置換前後の名前、親属性が異なる `scale1P3`、カラー、変形入力の接続とフォーカスの位置を
  照合します。追加属性による親単位の除外、事前確認と実行の一致、Undo／Redo も確認します。
- `test_shape_replacement.py` で置換対象同士の配線と外部ノードへの接続を復元し、
  再接続の直後に失敗させた場合に元の実体、子順、配線と既存の Undo 履歴を保てるか確認します。

Maya 2025・2026・2027 の standalone で `tests/maya/ctrl_shp` は各511件成功しました。
追加確認では名前空間付きの joint に対し、通常版・変形版ごとに Cube と Circle の両方を
開始形状として往復しました。設定項目を全て既定値から変更し、表示単位を cm・度から
m・ラジアンに変更して置換しても共通66項目は一致しました。開始形状の `main_settings` を
渡して戻した後と、2回の Undo・Redo 後も、固有の項目を含めて取得値が一致しました。

#### 工程6-4 異なる形状間の設定の引き継ぎと一時保持

Maya 2025・2026・2027 の standalone で `tests/maya/ctrl_shp` は各517件成功しました。

- `test_main_value_memory.py` で Cube と Circle の固有値を往復し、保護対象・同型・新規作成の
  記録を増やさず、接続の復元に失敗しても元の記録と本体を保つことを確認します。
- `MainSettings` の設定値を使い、円弧固有の `AtApex`、ほかの形状で自動補完した項目、
  編集した共通項目を区別します。Part のない Gear を挟む例も確認します。
  円弧や Gear のシーン上での相互置換は工程6-10の対象です。
- `test_deform_input_states.py` で Cube と Circle の混在照会、成分別で手動切断した候補、
  通常版や削除を経由した再接続と Undo を確認します。

追加確認では、Maya 2025・2026・2027 で全32形状の静的な設定を既定値から変更しました。
各形状から同じ形状を含む32形状へ `MainValueMemory.transfer_values()` で変換し、
作成先に不足する値を既定値で補ってから再び元の形状へ変換しました。
全1,024通りで元の値と一致しました。シーン上で置換したのは Cube と Circle の両版です。

#### 工程6-5 異なる形状の属性照会・一括編集

Maya 2025・2026・2027 の standalone で `tests/maya/ctrl_shp` は各527件成功しました。

- `test_attribute_edit.py` で通常版・変形版それぞれの Cube の78項目と Circle の68項目を
  全て変更し、区画ごとの初期化と Undo／Redo、別の名前空間の同名ノードを確認します。
- `test_mixed_attribute_edit.py` で混在する親ごとに照会結果、編集可否、四則演算、
  正負反転、カラーの連動、ドラッグの対象を照合します。片方の形状にしかない属性と同名の
  追加属性には書き込まず、親属性のロックはその配下だけに反映します。
- `Offset` の初期化は形状ごとに末端まで展開します。同名属性の既定値が形状によって
  異なる場合も定義を差し替えて確認します。操作の準備後に本体の型が変わった場合は、
  コマンドが全件の書き込みを中止することを確認します。

#### 工程6-6 全形状の変形前の範囲取得

`tests/maya/ctrl_shp/test_all_shape_bounds.py` を `scripts/test-native-maya.ps1` に追加しました。
`verify.cmd -IncludeNative` で各 Maya の配布用プラグインをビルドし、
[全形状の範囲取得](../ctrl_shp.md#工程6-6-全形状の変形前の範囲取得)を確認します。
工程6-6の配布用プラグインで `tests/maya/ctrl_shp` を実行し、Maya 2025・2026・2027 の
standalone で各560件成功しました。

- 通常版の `MFnDagNode.boundingBox` を基準に、同じ静的な調整を行った通常版・変形版から
  `base_bounds()` で取得した最小 XYZ・最大 XYZ を照合します。既定値、Line、Fill、
  非表示での再編集、m 表示での cm 値を確認します。軸カラー4形状には負の Scale を含む配線、
  残り28形状には逆行列を作れない Matrix を接続し、選択・配線・変形結果と履歴を確認します。
- 全64型に対応するフォーカスを1つずつ用意し、`fit_focus()` で各親の枠を一括更新します。
  変形前の範囲と各枠の実際の境界が一致し、Undo／Redo が各1回で済むことを確認します。
- `test_focus_range.py` と `test_stage5_integration.py` では、符号付きの軸、保護対象、
  本体の変形設定をコピーした枠に対する3方式の範囲取得と変形の二重適用の防止を確認します。

追加確認では Maya 2025・2026・2027 の standalone で、非表示の本体64型と通常版の枠を
含むシーンを Maya ASCII と Maya Binary の両形式で保存して開き直しました。距離を m、
角度をラジアンに切り替え、保存前の通常版の境界を基準に全件を比較しました。
枠の軸を −Z・−X にした状態で `shape`・`center`・`contain` の3方式とも一致し、
ドライバーの選択と変形版32型の接続が維持されました。

#### 工程6-7 形状候補の一括判定

`tests/maya/ctrl_shp/test_shape_candidates.py` で[一括判定](../ctrl_shp.md#工程6-7-形状候補の一括判定)を
各候補の `preview_shape()` と照合します。親ごとの操作と理由、保護する本体と枠、
同型の親との配線、未対応型や複数本体の扱いを確認します。3本体と1枠の追加属性は
計4回、単一の外部接続先のロックは1回だけ照会します。表示後にロックした場合は
実行を中止し、接続が残ることを確認します。
Maya 2025の標準検証と、Maya 2026・2027での `tests/maya/ctrl_shp` 各566件が成功しました。

Maya 2025 standalone で、同じ候補を個別に判定する方法と一括判定を比較しました。
各試行で `ShapeQuery` を作り直し、生成後から結果を得るまでを計測しました。
個別判定は選択中と同じ候補を省略し、混在時は全候補を確認します。一括判定は常に
`None`・`Cube`・`Circle` の3候補を返します。順序を交互に入れ替え、各方式で最初の
2回を除く12回の中央値を示します。単位はmsで、親直下の調査、UI更新、実際の置換を除きます。

| 1,000件の構成 | 個別 | 一括 | 短縮率 |
| --- | ---: | ---: | ---: |
| 通常版 Cube | 13.07 | 7.28 | 44.3% |
| 通常版 Cube・Circle 各500件 | 14.40 | 7.89 | 45.2% |
| 変形版 Cube・Circle 各500件、全て Matrix 接続と通常版の枠あり | 20.25 | 14.90 | 26.4% |
| 全て本体なし | 3.21 | 2.68 | 16.3% |

#### 工程6-9 Cube・CircleでのUI総合確認

Maya 2025・2026・2027 の standalone で `tests/maya/ctrl_shp` の各566件が成功しました。
Editor との照合は `bakedanuki-tools` の `tests/maya` に置き、util からは tools に依存しません。

- Cube・Circle の通常版と変形版を同時に選び、代表を入れ替えて共通属性と固有属性を編集します。
  `Offset` の初期化では、代表に表示されない属性もそれぞれの本体の既定値に戻り、
  `rootSize` は維持されます。別の名前空間で同じ親に対して実行した Python API の結果と照合します。
- 別の親の本体を接続元にした変形版フォーカスを含め、形状の置換、`None` による削除、
  再作成と Undo／Redo の各段階で、接続方向とフォーカスの先頭配置を確認します。
- `_build.reconnect_shapes` の実行直後に失敗させ、復元前のシーンと Undo 履歴が維持されることを確認します。
  追加属性を持つ親を除外した置換でも同じ選択で再試行でき、Undo／Redo 後に共通属性を再編集できます。

Maya 本体での操作結果と終了状況は `bakedanuki-tools` の `docs/testing.md`「工程6-9」に記載しています。

#### 工程6-10 全32形状の操作

Maya 2025・2026・2027 の standalone で `tests/maya/ctrl_shp` を実行し、それぞれ673件が通過しました。

- `test_all_shape_replacement.py` では通常版・変形版の全64型を作成し、表示順で隣の形状への
  置換、削除、Undo／Redo を確認しました。Line、Gear、軸カラーを経由して円弧の値も復元します。
- `test_shape_candidates.py` では全64型を混在させ、削除を含む33候補を単独判定と照合しました。
  保護も接続先ロックもない場合は、候補ごとに同じ接続を再走査しません。
- `test_attribute_edit.py` では全64型で静的属性の変更、区画単位の初期化、Undo を検証しました。
  Arc 固有の `AtApex`、項目がない Cube、Part 自体がない Gear、ロックされた入力も区別します。
- `test_scale_only_inputs.py` と `test_shape_replacement.py` では軸カラー4形状の一括・成分別入力、
  他形状との混在、フォーカスへのコピー、退避した変形タイプと最新の Scale の復元を確認しました。

#### 工程6-10-1 変形版の置換と描画の照合

この調査から得た [描画処理の実装指針](../../../../../native/maya/docs/viewport2-guidelines.md) と
[回帰チェック](../../../../../native/maya/docs/testing-debugging.md#描画ノードの回帰チェック) はネイティブ開発ガイドにまとめています。

Maya 2025 で変形版の置換後、親を移動すると旧形状が原点に残るという報告を受け、
Maya 2025.3.3 本体の専用パネルで削除経路を比較しました。
形状の型・UUID とビューポートの表示を別々に検査しました。

**初回描画より前に削除した場合**

VP2、OpenGL 4.6、Parallel、Undo 有効で検証しました。専用シーンでプラグインを
ロードして親を用意し、ビューに表示してから、次の2行を同じ Python 呼び出しで実行します。
`parent` は既存の transform 名です。2行の間で再描画やイベント処理を挟みません。

```python
shape = cmds.createNode("bdCtrlShp_DeformableSphere", parent=parent, skipSelect=True)
cmds.delete(shape)
```

親に子シェイプがなくても、原点に Sphere の線が残りました。
`Cube → Sphere → Octahedron` の2回の置換を同じ描画間隔内で行い、最後の本体を
移動・削除しても、残る画像は変形版 Sphere を単独で表示した PNG と一致しました。

| 途中の Sphere の条件 | 最後の本体も削除した後の背景以外の画素数 |
| --- | ---: |
| 変形版、`cmds.delete` ／ `MDagModifier.deleteNode(obj, False)` ／ `ctrl_shp.set_shape` | 各 1,663 |
| 変形版、別名での作り直し、または前後だけ通常版 | 各 1,663 |
| 通常版、前後だけ変形版 | 0 |
| 変形版、削除前に初回描画を完了 | 0 |
| 変形版、削除前にシェイプの visibility を OFF | 0 |
| 変形版、最初から Undo 無効 | 0 |

配布用プラグインで、本体32形状とフォーカスの各型を1つずつ作成し、初回描画前に削除しました。
通常版は **0/33型**、変形版は **33/33型** で残像が発生しました。フォーカスは
`showShape=True` にしています。各試行で描画完了回数を確認し、残像が出た場合は検証用
プロセスで VP2 をリセットし、空の画像に戻ったことを確認してから次の型に進みました。

**診断用ビルドでの原因確認**

`SquareShape.cpp` の変形版 Sphere で、シェイプの作成時に有効だった `MObjectHandle` が、
最初の `requiresUpdate` の時点で `isValid() == False`、`isAlive() == True` になっていました。
`MFnDagNode::inModel()` は false ですが、`MDagPath::getAPathTo` が成功し、
`isValid()` が true で長さ 0 のパスを取得できました。現行処理は表示可能と判定して
`update` に進み、次回の照会で削除済みの Sphere の描画項目が1個になっていました。
これが親の移動に追従しない原点の線と一致します。

同じ診断用ビルドで無効なハンドルの初回要求を除外すると、上記3経路とも残像が
1,663画素から0画素になりました。これは Sphere を使った原因確認に限ります。
本実装時は既存の描画項目、Undo／Redo による復帰、再表示、通常フレームの負荷も検証します。
Undo の無効化や VP2 のリセットは製品の回避策に使いません。

**対照実験　置換前の Cube をすでに描画した場合**

- `ctrl_shp.set_shape` による Cube → Circle の置換を、通常版・変形版の全4通りで実行。
  変形版 Cube の削除のみ、削除後に描画を挟んで変形版 Circle を作成する場合も検証しました。
- Editor と util の置換処理を通さず、`cmds.delete` と `MDagModifier.deleteNode(obj, False)`
  で変形版 Cube を削除。親を残して変形版 Circle を同名で作成、別名で作成、
  削除後に描画を挟んで作成する3条件をそれぞれ比較しました。
- 描画更新後、単独で作成した置換先または空の親と比較し、背景以外の画素位置の余分・欠落は
  各条件とも 0 でした。旧本体の `MObjectHandle` は `isValid() == False`、
  `isAlive() == True` でした。Undo 履歴に残るオブジェクトの生存だけでは、
  シーン上の旧形状の残存や旧描画の原因と判断できません。

発生中のシーンを照会した時点では、選択中の親の子とシーン全体の `bdCtrlShp` はともに
`bdCtrlShp_DeformableCube` 1個でした。旧描画は `cmds.refresh(force=True)` を実行しても
残りました。Editor での画像比較は tools の `docs/testing.md`
工程6-10-1 に記録しました。

**検証記録**　tools のローカル `build/ctrl6101_host/` 以下に、単発の置換
`maya2025-2ej55myv`、連続置換 `maya2025-cxdmoxp5`、66型の比較 `maya2025-k7tgozyl`、
診断版の除外なし `maya2025-71f8cdkk` と除外あり `maya2025-b2yisrvw` を保存しました。
診断版は util の `build/ctrl6101_native/` に分離し、配布用のソースやバイナリは変更していません。
結果保存後60秒以内に終了しなかった検証プロセスはランチャーが停止しました。

#### 工程6-10-2 変形版の描画要求と削除後の表示

対象は配布先 `plug-ins/maya<年>/bdUtilNodes.mll` の変形版32形状と
`bdCtrlShp_DeformableFocusBoundingBox` です。
形状の初回描画前に削除された場合も、構築時から保持する `MObjectHandle` で
無効な対象を検出します。[実装と確認箇所](../../../../../native/maya/docs/viewport2-guidelines.md#工程6-10-2で採用した処理)
と[実画像の回帰チェック](../../../../../native/maya/docs/testing-debugging.md#変形版33型の削除と復元)を参照してください。

Maya 本体の専用シーンで VP2、OpenGL 4.6、Parallel、Undo 有効、グリッド・HUD・
選択ハイライト OFF とし、フォーカスは `showShape=True` にしました。シーンの
シェイプ数と、描画完了後に取得した背景との差分を別々に確認しました。

| Maya | 描画前の削除で残像が出た型数（通常版／変形版） | 表示後の削除 → Undo → Redo が一致した変形版 |
| --- | --- | --- |
| 2025.3.3 | 0/33 ／ 0/33 | 33/33 |
| 2026.3.3 | 0/33 ／ 0/33 | 33/33 |
| 2027.2 | 0/33 ／ 0/33 | 33/33 |

Maya 2025 の変更前は同じ条件で変形版33型すべてに残像がありました。
修正後は3バージョンとも、対照用の変形版 Sphere を表示すると1,663画素になり、
削除後は背景と一致しました。描画後の削除では Undo で UUID と画像の両方が戻り、
Redo で再び空の親の画像と一致しました。

Maya 2025 で5系統の代表として Cube、Sphere、CrossLine、ColorCube、
FocusBoundingBox を使用しました。親の非表示後は0画素、再表示後は元画像と一致しました。
親を移動して保存した `.ma` を開き直し、保存前と同じ画像、UUID、ワールド境界を確認しました。
同じ5型への連続置換後に `MGlobal.selectFromScreen` で矩形選択し、原点と最後の削除後に
何も選択されないことも確認しました。移動先では本体4型が親を選択し、フォーカス枠は選択されません。
`cmds.delete`、`MDagModifier.deleteNode(obj, False)`、`ctrl_shp.set_shape`、
同名・別名での置換、通常版との切り替えなど18条件で、最後の形状を削除した後の
背景との差分はすべて0画素でした。

**別途確認した制約**　初回描画前に削除した変形版を Undo で戻す場合は、上記の
「表示後の削除」と区別します。Maya 2025 で、変形版 Cube・Sphere を作成直後に
削除して一度描画し、Undo すると、ノードが戻っても描画されない場合がありました。
変更前の診断記録 `maya2025-71f8cdkk` でも、Sphere の Undo 後はノードが存在し、
背景との差は0画素でした。通常版 Cube と表示済みの変形版 Cube は最初の Undo で表示されます。

`ctrl_shp.set_shape` で Octahedron を表示後、描画を挟まず Cube → Sphere と
変更した場合も、中間の Cube に Undo すると同じ表示抜けが起きました。強制再描画や
`setGeometryDrawDirty` で変化せず、Redo して再度 Undo すると Cube が表示されました。
これを検出する `early_undo` は独立した確認項目です。自動的な再削除、履歴の操作、
VP2 のリセットは製品には加えていません。
Editor のホイールで描画前の Sphere に Undo した場合も、修正前の Maya 2025 と
修正後の Maya 2025・2026・2027 で同じ現象がありました。
tools の `docs/testing.md` 工程6-10-2 に置換の間に描画を挟む対照実験も記録しています。

**検証記録**　tools の `build/ctrl6101_host/` に、全66型の削除を Maya 2025・2026・
2027 の順に `maya2025-7g1975g2`、`maya2026-dyve2acz`、`maya2027-sbtvy_et`、
変形版33型の削除・表示後の復元を `maya2025-87jadm2o`、`maya2026-984mxlyf`、
`maya2027-wf55qu_g` に保存しました。5系統の保存・再読込は `maya2025-wzgjc_kx`、
矩形選択は `maya2025-t3gvkl8f`、18条件は `maya2025-a9ym7_9t`、
初回 Undo の比較は `maya2025-_0cct9k_` です。
全66型の Maya 2025・2026 と初回 Undo の比較は終了コード 0、ほかは結果保存後60秒以内に
終了せず、ランチャーが専用プロセスを停止しました。

**通常描画の負荷**　Maya 2025.3.3、VP2、OpenGL 4.6、GTX 1660 SUPER、1,957 × 1,066、
Parallel、Cached Playback 無効、Undo 有効。上記5系統の変形版を各200個、計1,000個
並べました。接続時は ColorCube の `deformScale` にドライバーの Scale、それ以外は
`deformMatrix` に Matrix を接続しています。修正前 → 修正後 → 修正後 → 修正前の順に
別プロセスで測定し、未接続時と接続時それぞれで、4回の基準画像が一致しました。

| 条件 | 修正前1 | 修正後1 | 修正後2 | 修正前2 |
| --- | ---: | ---: | ---: | ---: |
| 初回表示（未接続） | 561.69 | 429.65 | 420.84 | 462.51 |
| 未接続・再描画 | 4.02 | 3.80 | 3.98 | 3.95 |
| 未接続・親の移動 | 10.19 | 9.12 | 9.94 | 10.49 |
| 未接続・再生 | 9.01 | 9.13 | 7.94 | 7.90 |
| 接続・再描画 | 3.70 | 4.89 | 3.62 | 3.82 |
| 接続・親の移動 | 9.47 | 9.30 | 9.37 | 9.72 |
| 接続・再生 | 12.43 | 11.71 | 11.23 | 13.28 |

単位は ms。初回表示は1回、それ以外は予備試行を除き30回の描画を5組測定した
1描画あたりの中央値です。親の移動は平行移動と再描画、再生は親の回転と
ドライバーの回転・Scale のアニメーションです。接続時の再描画は1組目で遅くなりましたが、
順序を逆にした2組目では再現しませんでした。変形入力を接続した再生と親の移動で
継続的な負荷増加は観測していません。試行による変動があるため高速化の判定には使いません。

tools の `build/ctrl6102_perf/` に、表の列順で `maya2025-e9h9dj7r`、`maya2025-yodf_m9f`、
`maya2025-s9cisze6`、`maya2025-s4cco47t` を保存しました。旧版は util の
`build/ctrl6102/base_2025/bdUtilNodes.mll`、修正版は配布先を使用し、起動ごとに読み込み先と
SHA-256 を記録しました。4回とも測定結果の保存後60秒以内に終了せず、ランチャーが専用プロセスを
停止しました。測定範囲に終了処理は含みません。

**自動検証**　`scripts/verify.cmd -IncludeNative` が成功しました。Black、3バージョンの
Pyright とビルド、各版の native（各1,565件成功・7件 skip）と UI（各1,150件成功）、
Maya 2025 の full pytest（10,267件成功・1,536件 skip）、`git diff --check` を含みます。
変更対象外の Gallery 専用テストは既定の除外範囲です。

#### 工程6-10-3 初回描画前に削除した変形版の Undo

**調査範囲**　工程6-10-2の残像修正を含む配布用 `bdUtilNodes.mll` で、削除後の
初回 Undo に限って表示が抜ける条件を調べました。製品の描画処理と履歴は変更していません。
Maya 2025.3.3、2026.3.3、2027.2 の本体で、VP2、OpenGL 4.6、Parallel、
Undo 有効、選択ハイライト・グリッド・HUD は OFF です。

**再現手順**　[削除と復元の検査](../../../../../native/maya/docs/testing-debugging.md#変形版33型の削除と復元)の
`early_undo` と同様に、空の親に変形版 Sphere を作成し、同じ呼び出しで削除します。
削除後の描画が完了してから削除だけを Undo し、再度描画を待ちます。
各操作の前後で `MUiMessage.add3dViewPostRenderMsgCallback` の累計、子の数と型、
UUID、背景と異なる画素数を調べます。最初の Undo でシェイプが戻った後に
Redo → Undo を行い、同一ノードの画像を比較します。

| 条件 | 初回 Undo 後の画素数（3バージョン共通） |
| --- | ---: |
| 作成 → 描画 → 削除 → 描画 → Undo | 1,663 |
| 作成 → 削除 → 描画 → Undo | 0 |
| 上記の削除・復元を `MDagModifier.deleteNode(obj, False)` と `undoIt()` で実行 | 0 |
| 作成 → 削除 → Undo まで描画を挟まない | 1,663 |
| 削除前に非表示で描画し、Undo 後に表示を戻す | 1,663 |
| 削除前に非表示にするだけで、Undo 後に表示を戻す | 0 |
| 削除前に現ビューを同期更新（`M3dView.refresh(False, False)` または `cmds.refresh(currentView=True)`） | 1,663 |
| 削除前に `scheduleRefresh()` または `setGeometryDrawDirty` で次の更新を予約 | 0 |
| 削除後に現ビューを強制更新してから Undo | 0 |
| 更新停止中に強制更新を要求し、描画が入らずに削除 | 0 |

画像が空でも、最初の Undo で元の UUID と有効なハンドルが復帰しました。
初回の削除より前に **有効な対象として VP2 の更新を通ったか** が、今回の
切り分けで有効でした。非表示で描画項目が0個でも、更新を通れば再表示できました。

**Maya 2025 の診断用ビルド**　変形版 Sphere の各 `MPxSubSceneOverride` に通番を付け、
構築・破棄、`requiresUpdate` と `update`、DG への追加と除去、描画完了を記録しました。
同一ノードについて、次の順序を確認しました。

| 時点 | 描画済みの Sphere | 初回描画前に削除した Sphere |
| --- | --- | --- |
| 削除後の描画 | 元の描画インスタンスを破棄 | 元のインスタンスに無効な対象の初回要求が届き、破棄されずに残る |
| 初回 Undo | DG への再追加と新しいインスタンスの生成 | DG への再追加とパスの復帰。新しいインスタンスの生成なし |
| Undo 後の描画 | 新しいインスタンスで表示 | 対象が有効に戻った後に古いインスタンスを破棄。新しい更新要求なし |
| Redo → もう一度 Undo | 再生成して表示 | 再生成して表示 |

無効な対象でも `update` を呼んで空のコンテナを明示的にクリアする対照でも、
最初の Undo では表示が戻りませんでした。さらに `bdUtilNodes` をロードせず、
独立した `MPxLocatorNode` と `MPxSubSceneOverride` で交差する2本の線だけを描くと、
同じ生成・破棄順序と、初回 0 画素 → 2度目 480 画素を確認しました。
したがって Editor、独自の置換コマンド、形状のキャッシュがなくても再現します。
この調査から Maya 内部の管理方法や全ての SubScene Override への影響までは断定できません。

診断版では、表示が抜けた後に `MRenderer::disableChangeManagementUntilNextRefresh()` と
再描画を行うと生成し直されました。[Autodesk の MRenderer リファレンス](https://help.autodesk.com/cloudhelp/2025/ENU/MAYA-API-REF/cpp_ref/class_m_h_w_render_1_1_m_renderer.html)
にあるとおり、VP2 が保持するジオメトリ、テクスチャ、シェーダーなど全体が再構築されるため、
シェイプ単体の通常操作には採用しません。

**Editor での対照**　3バージョンとも、連続置換の途中で Sphere を削除する直前に
現ビューを同期更新すると、最初の Undo で表示が戻りました。Maya 2027 の全32形状の
比較では、連続操作の終点にも描画を待つ必要があるケースを確認しました。
また、変形版を周囲に1,000個置いた Maya 2025 では、同期更新1回に約15 ms かかりました。
ツールや汎用 API で常に同期更新する方針は採用していません。検証条件と結果は
tools の `docs/testing.md` 工程6-10-3 を参照してください。

**検証記録**　tools の `build/ctrl6103_host/` 以下に、配布版3バージョンを年順に
`maya2025-6iysfude`、`maya2026-57bvnfhp`、`maya2027-7e4n2c20`、
診断版を `maya2025-1thgaj1l`、独立ノードを `maya2025-9rqg62_e` として保存しました。
いずれも結果保存後60秒以内に終了せず、ランチャーが検証用プロセスを停止しました。
診断用バイナリは util の `build/ctrl6103_native/` と `build/ctrl6103_mini/` に分離しました。

#### 工程6-10-4 未描画の変形版と削除直後の復元

[変形版の描画と履歴](../ctrl_shp.md#工程6-10-4-変形版の描画と履歴)は
`ctrl_shp` の Maya コマンドで扱います。ネイティブノードや Maya 標準の削除は変更していません。
初回操作では保護対象を除いた本体・フォーカスの実体を調べ、Undo／Redo では履歴に残した
変形版の実体を使用します。ビューの描画が完了した後は、同じ名前の履歴を再生しても
先ほどの操作を理由に同期しません。

**削除直後に戻す場合**　Maya 2025.3.3 本体で、描画前に削除する側だけを同期する
試作では、すでに表示済みの変形版 Square でも削除直後に Undo すると画像が空になりました。
親の表示、削除前の描画、削除から Undo の間の描画、復元後に親を表示する時期を変えた
7条件のうち、削除から Undo の間に描画を挟んだ2条件だけで復帰しました。
削除をまだ反映していない同じ履歴を戻す直前も同期対象に加えると、全7条件で720画素に戻りました。

- `driver.matrix` を接続し、回転した Sphere へ即時 Undo、連続 Redo／Undo 後ともに
  接続と表示が復帰しました（1,628画素）。非表示の親で削除と Undo を行い、再表示、
  親の移動、最後の本体の削除を経て背景との差が0画素になることを確認しました。
- 調整枠の非表示中にフォーカスを OFF にして直後に Undo し、`showShape` を有効にすると
  枠が表示されました。32個の親をまとめた置換・削除ではそれぞれ1回だけ同期しました。
- 4分割表示でも現ビューの同期は1回でした。通常の描画完了と util の再読み込みで
  監視の残数は0になり、再読み込み後も連続置換と Undo で復帰しました。
  `refresh(suspend=True)` 中の連続置換で描画回数は増えず、最後の本体だけが待機し、
  再開後の描画で監視を終了しました。

**性能**　Maya 2025.3.3、VP2、OpenGL 4.6、Parallel、1,957 × 1,067 のビューで、
工程6-10-3と同じ20回の `ctrl_shp.set_shape` を実行しました。対照は同じコードで
検証時だけ対話環境の判定を無効にし、監視・同期を行わない場合です。
表は各4試行の API 呼び出し時間の合計の中央値で、呼び出し間の描画待ちは含みません。

| 周囲の変形版 | 置換の間隔 | 対照 | 対策あり | 追加の同期回数 |
| --- | --- | ---: | ---: | ---: |
| 0個 | 毎回描画を待つ | 109.35 ms | 78.84 ms | 0 |
| 0個 | 連続 | 38.32 ms | 98.64 ms | 19 |
| 1,000個 | 毎回描画を待つ | 54.71 ms | 55.31 ms | 0 |
| 1,000個 | 連続 | 39.45 ms | 359.58 ms | 19 |

描画済みの場合は追加の同期がないことを重視し、試行間の時間差を高速化の効果とは扱いません。
連続時は未描画の中間形状が19個あり、全てを1回ずつ Undo できるよう各置換前に同期しました。
1,000個の条件で同期1回の試行別中央値は14.76～16.19 ms でした。

**記録**　tools の `build/ctrl6103_host/` 内で、削除直後の対照は `maya2025-g40c_6y9`、
対応後は `maya2025-7nwrlu_z`、性能は `maya2025-orj2mxvl` です。3回とも結果保存後60秒以内に
終了せず、ランチャーが検証用プロセスを停止しました。Editor の全32形状を使った実機検証は
tools の `docs/testing.md` 工程6-10-4 を参照してください。

**自動検証**　`tests/maya/ctrl_shp/test_pending_draw.py` ではビューの通知と同期を差し替え、
実際の作成・置換・削除と履歴、再入防止、ビュー消失時の復旧を調べます。
Maya 2025・2026・2027 で各10件が成功しました。`verify.cmd` は Black、3版の Pyright、
Maya 2025 の通常 pytest（10,277件成功、1,536件 skip）、各版の UI（Qt 1,662件、
Maya 1,150件）、差分検査が成功しました。

#### 工程6-11 アイコンの生成と配布

[撮影手順](../ctrl_shp.md#アイコンの自動生成と配布)に従い、専用設定の Maya 本体で
通常版を1つずつ作成します。正投影の VP2 で空の背景、初期の線幅、撮影用の線幅、
削除後の背景を取得します。画面端での見切れや空の画像を除外し、削除後の RGB と
作成前の RGB の一致を確認します。変形版とフォーカスは撮影対象外です。

| Maya 本体 | 撮影した形状 | 結果 |
| --- | --- | --- |
| 2025.3.3 | 通常版32形状 | 全件撮影し、64px と32px の一覧を確認。64px の透過 PNG を配布 |
| 2025.3.3 | Cube、ColorCornerCube、CrossArcAxial、Gear | 個別再生成した4枚が全件生成時のファイルと一致 |
| 2026.3.3・2027.2 | Sphere、ColorCube、CrossArcAxial、Gear | 各4枚が Maya 2025 で撮影した配布画像と一致 |

上記の比較は同じ PC での結果です。異なる解像度や GPU では線の端が変わる可能性があります。
`build/ctrl_shp_icons/` の記録は表の順に `2025-q4vrhs9o`、`2025-brfrgbur`、
`2026-du9yu09d`、`2027-wxggzvq5` です。各回とも結果保存後30秒以内に Maya が終了せず、
ランチャーが起動した撮影用プロセスだけを停止しました。撮影失敗時や異常終了を検出した場合は
配布先にコピーしません。別途、角度の候補を比較した試行 `2025-xor1o9en` では
アクセス違反の記録があり、原因は未特定です。この試行の画像は配布していません。

`tests/maya/ctrl_shp/test_ctrl_shp_icons.py` は3版で各3件成功しました。
`names` と `icons` の定数、両版の `ShapeDefinition.icon_path`、プラグインのロードの有無、
画像の過不足、64px の寸法、透明な外周、描画内容の重複を検査します。
`tests/typecheck/ctrl_shp_contract.py` は定数と形状定義の両方から `Path` まで辿れることを検査します。
さらに3版それぞれの新しい `mayapy` で、`maya.standalone` と `QApplication` を
初期化する前に全32件のパスを取得しました。その後に Qt を offscreen で起動し、
`QIcon(str(path)).pixmap(32, 32)` で32枚すべての寸法・透過と描画内容の違いを確認しました。
`verify.cmd` では Black、3版の Pyright、Maya 2025 の通常 pytest（10,280件成功、1,536件 skip）、
各版の UI（Qt 1,662件、Maya 1,150件）、差分検査が成功しました。

#### 工程6-12 形状一覧と形状タイプの連動

Editor の ComboBox と折りたためる一覧は、`editable_shape_names()` の順で32形状を
表示し、同じ事前確認の結果を使用します。通常版と変形版でアイコンを共有し、
本体なしと混在時はどのアイコンも選択しません。詳細は tools の `docs/testing.md`
「工程6-12 形状一覧と形状タイプの連動」を参照してください。

#### 工程6-13 全形状の総合確認と性能比較

**検証方法**　対応する年の配布用プラグインを指定し、以下の年を替えて
`tests/maya/ctrl_shp` を実行します。通常版32型と変形版32型が対象です。
フォーカスの2型は本体とは別に検証します。

```powershell
.\scripts\test-pytest-maya2025.cmd -RequirePlugin tests\maya\ctrl_shp -q --tb=short
```

Maya 2025・2026・2027 で各686件と、`scripts/verify.cmd` が成功しました。
Editor では64型を同時選択し、
親ごとに異なる設定、フォーカスへの変形入力のコピー、ColorCube を経由した Gear への
一括置換、Undo／Redo 後の再編集を検証しました。

**照会の共有**　1,000件の親すべてに変形版の本体と枠を付け、それぞれに
`driver.matrix` を接続しました。形状・変形・フォーカスの各タブで直接接続の列挙は
2,000件です。さらに tools の `test_bd_ctrl_shp_editor_shape_query_counts.py` では、
通常版 Cube と変形版 Circle に枠を付け、Cube の入力をロックしています。
この2件の選択から一覧の開閉と検索までに、親の照会は2回、追加属性と直接接続の確認は
各4回でした。配線の両端の照合は `None`、Cube、Circle、他の30形状の計4回です。
既存の本体を残す親が異なる候補は区別し、同じ親を置換する候補間では結果を共有します。

**Cube の比較**　[工程5-16-6](#5-16-6-総合確認と改善前後の比較)完了時の
tools `6504f05`・util `d1efb8da` と、tools `f48fde3`・util `c85417db` を
同じランチャーで再計測しました。Qt の offscreen による standalone の時間です。
1,000件を対象とし、各2プロセスの初回を除いた反復6回の中央値を ms で示します。
左が比較元、右が現行版です。

| 操作 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 通常版・形状 | 68.3 → 76.1 | 88.8 → 82.7 | 85.9 → 94.5 |
| 変形版・形状 | 88.0 → 90.0 | 92.8 → 93.8 | 101.5 → 108.4 |
| 変形版・変形 | 84.7 → 89.7 | 92.2 → 104.4 | 95.8 → 107.6 |
| 変形版・フォーカス | 126.6 → 133.7 | 131.5 → 149.5 | 131.5 → 146.6 |
| フォーカス内の変形を閉じる | 87.4 → 92.0 | 93.6 → 116.5 | 95.1 → 109.7 |
| 本体を通常版へ | 1094.7 → 1128.8 | 1196.1 → 1280.5 | 1162.5 → 1228.8 |
| 本体を変形版へ | 1171.0 → 1266.3 | 1292.3 → 1363.2 | 1210.9 → 1313.2 |

通常版へ戻す時間は約3～7%、変形版への置換は約5～9%長くなりました。
反復の範囲はどの年も重なっています。直接接続の列挙件数は第5段階と同じです。
今回の集計では、設定を引き継ぐ処理と画面の更新にかかる時間の内訳は分かりません。

**全形状の連続置換**　通常版と変形版の親を1件ずつ一緒に選択し、両方の版を保って
32形状を巡回しました。変形版には Scale と Matrix を接続し、軸カラーを経由して
Matrix が戻ることと、フォーカスが先頭に残り接続を維持することを照合しました。
アイコンと ComboBox の順序を入れ替えた2プロセスで、最初に使った入力欄の初回巡回は
1操作の中央値が65.3～95.1 ms、両入力欄の反復は42.1～49.3 msでした。

**Maya 本体での追加確認**　3版とも変形版の連続置換後、各形状の Undo／Redo で
VP2 の画像と UUID が一致しました。Maya 2025 本体では、登録した親2件だけを置換する場合も
シーン内に登録外の通常版 Cube を999件追加すると、1操作の中央値が約60 msから
約430 msに増えました。[追加調査](#工程6-13の追加調査)で、アウトライナの表示条件による差を確認しました。
検証用プロセスは結果保存後に終了待ちの制限時間を超え、ランチャーが停止しました。
1・100・1,000件の比較、初回と反復のばらつき、再現手順は tools の `docs/testing.md`
「工程6-13 全形状の総合確認と性能比較」にあります。

#### 工程6-13の追加調査

**アウトライナの影響**　Maya 2025.3.3 本体で `bdUtilNodes` をロードする前に
標準の locator を2件作り直すだけでも、ルートに空の親が999件ある場合に約300 msかかりました。
非表示中の置換は約6 ms、再表示後の置換は約307 msでした。
どちらも表示の切り替え自体にかかる時間は含みません。
操作直後のイベント処理に時間がかかっており、変形版の同期描画を外す理由にはなりません。
tools の `scripts/measure_stage4_maya.py 2025 --stage6 outliner` では、専用環境で
アウトライナを表示したまま `showUfeItems` を切り替えられます。
表示条件と DAG 階層による差は [Maya の性能計測とアウトライナ](../performance.md)、
再表示を含む比較は[置換ごとの復元](../performance.md#工程6-13-1-置換ごとに表示を戻す場合)と
[一括処理と連続操作](../performance.md#工程6-13-2-一括処理と連続操作)を参照してください。
設定の切り替えは計測用に限り、[汎用 API の追加を見送りました](../performance.md#工程6-13-3-汎用-api-の採否)。

**初期値と同じ設定の書き込み**　tools `6d28001` と util `cad11619` の組み合わせで、
新しく作成した Cube に `_build.apply_build` から設定を転送する場面を調べました。
公開の [設定予約](../../../python/bd_util/maya/ctrl_shp/settings.py)は
同一 modifier 内の先行予約を上書きするため、現在値と同じでも予約します。
その仕様を維持し、専用の standalone プロセスでのみ、Cube 同士の版変更で
最後の書き込み予約を行う前に `AttributeDefinition.default_value` と
厳密に一致した項目を省く処理を試しました。設定の優先順位、型検査と値の検証は維持しました。

1,000件すべてで変形版の本体とフォーカスに `driver.matrix` を接続し、半数は既定値、
残り半数は `rootSize`、`offset1P`、`overrideEnabled`、`overrideColor` を変更しました。
本体の設定予約は、通常版が77,000件から2,000件、変形版が78,000件から2,000件になりました。
各操作と Undo／Redo の後で全親の値、本体の型、枠の順序、配線、選択を照合しました。

| Maya | 通常版へ | 変形版へ | 計測記録 |
| --- | ---: | ---: | --- |
| 2025 | 1,189 → 1,009 | 1,277 → 974 | `standalone2025-y461gzle` |
| 2026 | 1,278 → 1,081 | 1,435 → 1,153 | `standalone2026-gd2q4giq` |
| 2027 | 1,369 → 1,160 | 1,366 → 1,202 | `standalone2027-gl_0fxpw` |

表は1回の一括置換に要した ms です。準備時に現行と試験の各1往復で予約数を記録した後、
現行 → 試験 → 試験 → 現行の順で往復し、各方向・各方式2回の中央値を示しました。
記録は tools の `build/ctrl614_batch/defaults/<計測記録>/result.json` にあります。
同じプロセスで両方式を比較しました。2026 の初回（`standalone2026-i_td54xc`）は
Maya 本体の計測と重なり、通常版1,672 → 1,265、変形版1,534 → 1,358でした。
表には他の Maya 計測を終えてから再試行した結果を載せています。
この結果は改善候補の選定に使います。全形状への効果は未確認です。

**実装前に確認すること**　定義上の初期値と、新規作成直後の実値が同じとは限りません。
作成時のコールバックや既定値変更、同じ modifier 内の先行予約がある場合に、元の値を
正しく復元できる条件を限定する必要があります。初期値の異なる形状間、列挙項目、
単位、保存・再読込も確認します。判定に必要な照会を加えた状態で再計測します。
この予備調査では製品の `queue_shape_settings` とネイティブノードを変更していません。

### 工程6-14-1 Cube の版切り替え

[設定復元の順序](../ctrl_shp.md#本体の設定を復元する順序)に沿って、実値の照会を含む
実装を検証しました。工程6-14-2で `tests/maya/ctrl_shp/test_replacement_defaults.py`
に改名したテストでは、`settings.queue_value` の引数と復元後の値を両方確認します。

- 初期状態と変更済みの Cube をまとめて往復し、現在値が初期値なら古い退避値で
  上書きしません。表示を mm とラジアンに変え、距離、角度、列挙値、色、
  `rootSize` の微小な差、退避した `deformType` と Undo／Redo を確認します。
- 新しい本体に対して、子順復元時に `rootSize` を直接変更し、`axis1` の変更を
  同じ履歴に予約します。両方向でこの2属性を書き戻し、Redo 後も初期値に戻ります。
- 当時は Circle との相互置換、Circle 同士の版変更、本体・フォーカスの再作成と
  フォーカスの版変更で同値の書き込みを維持しました。公開 API の先行予約は引き続き
  `test_settings_transfer.py` で確認します。

tools `216dfa9` の Editor で util `750684cb` と今回の実装を同じ mayapy 内で切り替えました。
上の予備調査と同じ1,000件、同じ4属性を半数だけ変更した条件です。全版で通常版への
書き込みは77,000件から2,000件、変形版へは78,000件から2,000件に減りました。
表はチェックボックス操作からイベント処理までの中央値（ms）です。

| Maya | 通常版へ | 変形版へ | 計測記録 |
| --- | ---: | ---: | --- |
| 2025 | 1,168.96 → 1,048.06 | 1,263.86 → 1,144.08 | `standalone2025-mpt18ld8` |
| 2026 | 1,362.06 → 1,160.09 | 1,465.75 → 1,296.76 | `standalone2026-y4wigtls` |
| 2027 | 1,160.33 → 1,026.37 | 1,300.13 → 1,093.26 | `standalone2027-0dfyeyx8` |

準備時に各方式1往復で予約数を記録し、旧版 A、変更後 B を `ABBABAAB` の順で
各4往復しました。各操作と Undo／Redo 後の照合は計測外です。
結果は tools のローカル記録 `build/ctrl6141/results/<計測記録>/result.json` にあります。
この比較ではアウトライナの設定を変更していません。

### 工程6-14-2 全32形状の設定復元

[本体の設定を復元する順序](../ctrl_shp.md#本体の設定を復元する順序)はそのままに、
作成先が本体であり、先行操作の反映後に専用の modifier を使う場合に対象を広げました。
公開 API とフォーカスでは同値の設定も予約します。

- `tests/maya/ctrl_shp/test_replacement_defaults.py` では全32形状の版変更と
  `None` 経由の再作成を両方向で実行します。初期状態の本体の設定予約は各回0件です。
  `Line` から `ArcAxial` への置換で直接変更と未確定の変更を上書きし、
  `ArcRadial` から `Cube` を経由して戻すときは `arcAngle` と `partType` だけを予約します。
- 現行の同名属性は形状間で既定値と単位が共通です。置換先の `rootSize` の定義だけを
  差し替えるテストで、実値と復元値が一致しても定義が異なる場合に予約することを確認します。
  実ノードと生成定義の照合は `test_ctrl_shp_attributes.py`、形状ごとの配線と
  フォーカスの保持は `test_all_shape_replacement.py` で検査します。

tools `119ad0b` の Editor に全形状を8件ずつ登録し、Cube の版変更に限定した
util `d89f26c5` と比較しました。各形状4件は初期値、4件は `rootSize`、`overrideEnabled`、
`overrideColor` を変更しました。表は3版で共通の本体の設定予約数と、各版の
standalone での操作から通知反映までの中央値（ms、変更前 → 変更後）です。

| 操作 | 予約数 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: | ---: |
| 通常版へ | 16,932 → 384 | 261.65 → 236.94 | 306.79 → 284.19 | 285.94 → 250.87 |
| 変形版へ | 17,148 → 384 | 289.36 → 267.32 | 347.15 → 313.73 | 305.06 → 282.81 |
| 変形版のまま Gear へ | 12,920 → 404 | 284.59 → 265.94 | 321.49 → 296.95 | 293.00 → 285.96 |

Gear では既存の8件を維持し、248件を置換しました。編集済み124件の3属性に、
Scale 専用の4形状32件で引き継いだ `deformType` を加えた404件です。
各方式の準備時に予約数と履歴を調べ、時間は計数を外して各方式4回ずつ測りました。
配線、選択順、設定値の照合は計測外です。記録は tools のローカルフォルダー
`build/ctrl6142/results/standalone<年>-*/result.json` にあります。

### 工程6-14-3 形状候補と版変更の事前確認

[`ShapeQuery` の共有条件](../ctrl_shp.md#形状候補と版変更で共有する判定)を
`tests/maya/ctrl_shp/test_shape_candidates.py` で検証します。

- 通常版 Cube と変形版 Circle にそれぞれ逆の版の枠を用意し、変形版同士を接続します。
  形状候補を一括照会してから枠の削除と本体・枠の両方向の版変更を調べても、
  追加属性と子のロックの確認は各4回、親のロックの確認は2回です。
- 全32形状の両版、空の親、複数の本体、枠だけの親、追加属性、接続先のロックなどで、
  一括照会後の各操作と個別の事前確認を照合します。変更不要・除外・中止理由も比較します。
  事前確認後に枠をロックした場合は、枠の削除を実行時にも拒否します。

tools `0ed615a` の Editor で、変形版 Cube と変形版の枠の両方に `driver.matrix` を
接続し、1,001件から1,000件を選ぶ範囲を1件ずつずらしました。形状候補の一括判定に加え、
表示中のタブが要求した `preview_deformable()` と `preview_focus()` を含む
事前確認の合計時間です。各版の standalone で変更前（util `af1a9a17`）と変更後を
交互に適用し、各36回の中央値を比較しました（ms、変更前 → 変更後）。

| 表示中のタブ | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 変形 | 30.85 → 21.48 | 34.37 → 23.77 | 34.55 → 25.17 |
| フォーカス | 38.44 → 23.04 | 43.96 → 26.24 | 45.94 → 27.25 |
| フォーカス内の変形を閉じた状態 | 28.21 → 21.82 | 31.52 → 24.00 | 32.10 → 24.50 |

非表示の形状欄も毎回更新します。短縮したのは後続の判定で、本体の版変更は
9.43～10.99 ms から0.99～1.24 ms、全親に枠があるときの枠だけの削除判定は
6.86～7.95 ms から0.08～0.10 ms になりました。測定条件と選択全体の時間は
tools の `docs/testing.md`「工程6-14-3 形状欄と表示タブの事前確認」に記録しています。

### 工程6-14-4 調整枠の表示と編集可否

[`focus_frame_states()`](../ctrl_shp.md#調整枠の表示設定と編集可否) は
`tests/maya/ctrl_shp/test_focus_edit.py` で検証します。親の解決と子の列挙を数え、
どちらも追加で呼ばれないこと、通常版と変形版の実属性の検査が各1回で済むことを
確認します。指定順と重複、枠の欠落や重複、属性ロックとノードロック、解除後の再照会、
表示後に再ロックした場合の書き込み時の除外、選択と Undo 履歴の維持も対象です。

両版の `showShape` は `setConnectable(false)` で宣言されています。Maya 2025 では
`cmds.connectAttr` と `MDGModifier.connect` の両方で入力接続が拒否されました。
テストでは同じ枠の `visibility` に入力を接続し、`showShape` を編集できることを
確認します。さらに、その入力プラグから得た除外理由を `plug_error()` の戻り値として
模擬し、実際に検査したプラグが `showShape` であることと、値と理由の両方を確認します。

Editor で1,000件の選択と代表を変更した際の `FocusTab._sync_frame()` の時間です。
同じ standalone プロセスで従来の `attribute_editability()` と値の個別取得を使う処理と
新しい処理を交互に適用し、順番を逆にした測定と合わせて各48回の中央値を求めました
（ms、変更前 → 変更後）。表示同期内の親の解決と子の列挙は各1,000回から0回になりました。

| フォーカス内の変形グループ | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 展開 | 17.461 → 4.730 | 19.325 → 5.356 | 20.122 → 5.748 |
| 折りたたみ | 17.190 → 4.614 | 19.591 → 5.704 | 20.093 → 5.962 |

選択全体の時間と測定条件は tools の `docs/testing.md`「工程6-14-4 フォーカスの調整枠の表示更新」
にあります。編集を実行する場合は従来の対象解決と再確認を行います。

### 工程6-14-5 一括置換の前後の照会

[`ShapeSummary` と変形設定の共有](../ctrl_shp.md#一括置換の前後で照会を分ける)は
`tests/maya/ctrl_shp/test_deform_input_states.py` の
`test_replacement_uses_separate_shape_summaries` で確認します。

1. 変形版 Cube と通常版の枠を用意し、本体の Scale の X、Y に接続します。
   事前確認から変形入力の退避まで、親直下の走査と直接接続の取得を各1回に保ちます。
2. 同名の変形版 Circle に置換し、X は別の接続に変更、Y は切断します。
   Undo 履歴に残る旧本体の照会結果を渡すと、再照会を促す例外になることを確認します。
3. 置換後の親の照会結果を渡し、親のパス解決も子の列挙も増えず、実際の変形入力を
   対象の本体だけで1回読むことを確認します。X は現在の配線を優先し、Y だけに退避した
   接続元を残します。照合は Undo 履歴を増やしません。

Maya 2025／2026／2027 の standalone で、Editor から変形版 Cube 1,000件を通常版にして
変形版に戻しました。表は `Editor.set_deformable()` 内で、親を解決した回数とその子を
列挙した回数です。両者は同じ回数でした。旧実体を削除する処理の直前と直後を境にして
計数し、クリック後の UI の再同期は別に計測しました。

| 方向 | 置換前（従来 → 今回） | 置換後（従来 → 今回） |
| --- | ---: | ---: |
| 変形版 → 通常版 | 4,000 → 3,000 | 1,000 → 1,000 |
| 通常版 → 変形版 | 4,000 → 3,000 | 2,000 → 1,000 |

置換前は Editor の事前確認、公開 API の検査、コマンドでの実行直前の検査を残しました。
置換後の新しい実体の取得は両方向で必要です。この往復では `make_shape_state()` の呼び出しが
通常版への切り替えで計2,000回、変形版への切り替えで計3,000回から、それぞれ0回になりました。
実際の設定の復元、切断前の配線の退避、削除、再接続、Undo／Redo は従来どおり実行します。
比較条件と処理時間は tools の `docs/testing.md`「工程6-14-5 一括置換の前後の照会」を参照してください。

### 工程6-14-6 総合確認と改善前後の性能比較

工程6-13-3直後（util `750684cb`、tools `216dfa9`）と工程6-14-5直後
（util `68a08d6c`、tools `aa33e16`）の組み合わせを比較しました。
年ごとに同一の `bdUtilNodes.mll` を使い、毎回別のプロセスと初期設定で実行しました。
Maya 2025／2026／2027 で `tests/maya/ctrl_shp` 各731件と
tools の `-k "bd_ctrl_shp_editor"` 各472件が通過しました。

**復元結果の照合**　変形版 Cube と変形版フォーカスに同じ Matrix を接続し、
本体1,000件のうち500件のサイズ、距離と色を変更しました。本体を通常版にしてから変形版に
戻し、静的設定、先頭の枠の実体と配線、変形入力を照合しました。Undo で元の本体、
Redo で置換後の本体に戻ることは、同じ名前のまま UUID で判別しました。
別に全32形状各8件から Gear への置換で、既存の Gear 8件を維持し、残り248件の
設定と Scale または Matrix の接続、Undo 後の元の設定と接続も確認しました。

**standalone**　以下は Editor からの操作と通知処理を含む反復中央値です
（ms、改善前 → 改善後）。個別 API の実行時間には換算できません。
置換は初回を除く4回、選択は1,001件中の1,000件を交互に選び、最初の往復を除く6回です。

| 操作 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 本体1,000件を通常版に変更 | 1,254.36 → 932.66 | 1,326.00 → 1,079.45 | 1,273.22 → 957.85 |
| 本体1,000件を変形版に変更 | 1,385.74 → 1,108.64 | 1,441.92 → 1,158.90 | 1,355.00 → 1,117.60 |
| 全32形状を Gear に統一 | 335.67 → 258.84 | 383.17 → 267.47 | 325.07 → 251.94 |
| 変形タブで1,000件を選択 | 98.78 → 84.80 | 151.96 → 122.73 | 104.24 → 97.87 |
| フォーカスタブで1,000件を選択 | 165.62 → 128.85 | 183.18 → 129.69 | 168.12 → 140.30 |

**Maya 本体**　同じ年のA・Bでアウトライナと UFE 項目を表示し、最上位6件、
ビュー1,957×1,066に揃えました。下表は操作開始から遅延イベントの反映までの
中央値です。版の切り替えは初回を除く3回、選択は方向ごとの初回を除く6回です。

| 操作 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 本体200件を通常版に変更 | 679.24 → 573.06 | 414.23 → 319.69 | 456.98 → 337.37 |
| 本体200件を変形版に変更 | 631.34 → 552.31 | 399.11 → 321.38 | 413.30 → 304.38 |
| フォーカスタブで1,000件を選択 | 249.17 → 205.14 | 250.44 → 215.41 | 291.87 → 228.98 |

現行版で通常版と変形版の画像照合各年48件、変形版32形状のホイール操作、
Undo／Redo 各31回と初回描画前の削除を戻す操作を確認しました。
総合計測の6プロセスは結果の保存後、30秒以内に終了しませんでした。
検証プロセスを停止し、クラッシュ記録がないことを確認しました。
ホイール8操作に絞って起動順を反転した追試では、2025と2027は両版とも終了コード0、
2026は両版とも結果保存後に終了待ちが発生しました。原因は未特定です。

**採否**　全32形状への初期値の書き込み削減、表示更新内の照会の共有、
置換前と置換後に分けた照会の共有を採用します。操作時の保護判定、削除直前の配線確認、
作成後の実体の取得を残し、アウトライナの設定は変更しません。
少数選択やほかのタブでは一律の短縮は確認できませんでした。
区間別の時間、起動順を反転した再計測と終了状況は tools の
`docs/testing.md`「工程6-14-6 総合確認と改善前後の性能比較」に記録しています。

### 工程6-15の検証計画

[形状選択と表示・操作性の改善](../ctrl_shp.md#工程6-15-形状選択と表示操作性の改善)の実装時に、
以下を確認します。選択と配置の操作は tools の `docs/testing.md`「工程6-15の検証計画」と
合わせて検証します。

| 工程 | util で確認すること |
| --- | --- |
| 6-15-1 | Editor での選択解除に伴い属性行の監視が外れ、再選択時に新しい対象から値を取得する |
| 6-15-2 | [形状カテゴリ](../ctrl_shp.md#表示順とカテゴリの共通定義)の連結順と、型 ID 順を分けて検証する。`test_ctrl_shp_definition.py` で8カテゴリの所属と順序、全32形状の重複・欠落、両版の逆引きと型 ID 順を確認。`test_shape_candidates.py` で先頭の削除を含む一括判定と各形状の個別判定を照合する |
| 6-15-3 | スクロール位置や一覧の開閉にかかわらず、本体のない親にも有効な形状候補が返る |
| 6-15-4 | `tests/ui/test_segmented_button_group.py` で1行、4列×2行、最終行に空きがある場合の排他選択と位置・幅・高さを確認する。再クリックとコードからの同期で通知の有無を区別し、Tab移動と親への右クリックの受け渡しも確認する。公開メソッドとシグナルの型は `tests/typecheck/ui_contract.py` で検査する |
| 6-15-5 | 共通のハイライトメニューでアクティブビューと全ビューを区別し、アクティブビューの変更後にチェック状態を読み直す |
| [6-15-6](#工程6-15-6-表示タイプの管理) | 本体64型で表示タイプの3つの列挙項目、初期値、照会・編集・初期化を照合する。色、RGBモード、表示タイプを個別に変更し、上書きの無効化、異なる形状や版への置換、削除と再作成、Undo／Redo、保存・再読込後の値と選択可否を調べる |
| 6-15-7 | 全32形状のアイコンが取得でき、通常版と変形版が同じ画像を参照する。ツリーの識別マークが配布画像に入らないことを確認する |
| [6-15-8](#工程6-15-8-corner-区画の独立) | ColorCornerCube の両版で区切りを含む登録順、属性定義と Channel Box の順序を照合する。既存の幅が維持され、ほかの形状に Corner が現れないことを確認する |
| [6-15-9](#工程6-15-9-colorcornercube-の角の両面表示) | [角の塗りの検証](../../../../../native/maya/docs/testing-debugging.md#colorcornercube-の検証計画工程6-15-86-15-9)に従い、正面・背面、Part、負のスケール、幅0、Line と Fill の往復、Undo／Redo を両版で確認する |
| [6-15-10](#工程6-15-10-総合確認と性能比較) | Maya 2025／2026／2027 で[描画ノードの回帰チェック](../../../../../native/maya/docs/testing-debugging.md#描画ノードの回帰チェック)を実施する。[工程6-14-6](#工程6-14-6-総合確認と改善前後の性能比較)の条件で選択と置換を再計測し、描画は変形入力の有無を分けて比較する |

#### 工程6-15-6 表示タイプの管理

Maya 2025／2026／2027 の `tests/maya/ctrl_shp` で各733件が成功しました。

- `test_ctrl_shp_attributes.py` で通常版・変形版の64型について `DrawOverride` の8項目と
  `overrideDisplayType` の型、既定値、列挙項目を照合しました。[形状ごとの集計](../ctrl_shp_inventory.md)も更新しました。
- `test_attribute_edit.py` と `test_cube_settings.py` で、初期化、上書きの無効化、版変更、
  再作成、Maya ASCII の保存・再読込で色と表示タイプの値を照合しました。
- `test_all_shape_replacement.py` で通常版を Template、変形版を Reference に設定し、
  異なる形状への置換と削除を行って、Undo／Redo でも表示タイプ、色、変形入力、フォーカスを確認しました。
- Maya 本体では Cube と DeformableCube の両方で、Normal だけがビューポートから選択でき、
  Template と Reference はツリーから親を選択して Normal に戻せました。

#### 工程6-15-8 Corner 区画の独立

[ColorCornerCube の幅](../ctrl_shp.md#colorcornercube-の-corner-区画)について、次のテストで
ノードの登録順、区画と初期化の対象、保存後の値を照合します。

- `tests/maya/node/operator/node/dag/shape/test_bd_ctrl_shp_color_corner_cube.py` で
  両版の型 ID、幅の仕様、区切りの位置とロック・保存・接続の可否を調べます。
  [ネイティブ側の確認手順](../../../../../native/maya/docs/testing-debugging.md#colorcornercube-の検証計画工程6-15-86-15-9)も参照してください。
- `tests/maya/ctrl_shp/test_ctrl_shp_attributes.py` の `test_body_attribute_inventory` で
  全形状の両版を照合します。ColorCornerCube だけに `Scale` → `Corner` → `Fin` の区画があり、
  `Corner` の末端は `cornerWidth` だけです。
- `tests/maya/ctrl_shp/test_attribute_edit.py` の `test_corner_width_reset_after_reload` で
  通常版と変形版に異なる幅を設定し、Maya ASCII に保存して開き直します。`Axis` の初期化で幅を保ち、
  `Corner` の初期化で幅だけが既定値に戻り、1回の Undo で各本体の元の幅を復元できることを確認します。

**旧版シーンの読込**　Maya 2025.3.3／2026.3.3／2027.2 ごとに変更前のプラグインで
通常版の幅を 0.375 cm、変形版を 0.0625 cm にし、Maya ASCII と Maya Binary に保存しました。
各版の新しいプラグインで計6シーンを開き、両版の幅、`scale3N2`、`fin` と変形版の
`driver.scale` から `deformScale` への接続を確認しました。登録順はどちらの形式でも
`scale3N2` → `___` → `cornerWidth` → `____` → `fin` です。
上記の3ファイルのテストは各バージョンで104件が成功しました。

**統合検証**　`scripts\verify.cmd -IncludeNative` が成功しました。
Maya 2025／2026／2027 の型検査、ネイティブビルドとテスト、UI 互換性テスト、
Maya 2025 の全体テスト（10,330件成功、1,543件スキップ）を含みます。

#### 工程6-15-9 ColorCornerCube の角の両面表示

通常版と変形版で [角の色面](../ctrl_shp.md#colorcornercube-の角の両面表示) を同じ条件で撮影し、
変更前後の画像を比較します。`Line` では角の裏側が見えることに加え、表側の軸色と形、
`Part` による切り取り、幅0での非表示も確認します。`Fill` では従来の片面描画を確認します。
[ネイティブ側の確認手順](../../../../../native/maya/docs/testing-debugging.md#colorcornercube-の検証計画工程6-15-86-15-9)も参照してください。

**実画面での比較**　Maya 2025.3.3／2026.3.3／2027.2、GTX 1660 SUPER、OpenGL 4.6、
並列評価、Undo 有効、選択解除、選択ハイライトなしで確認しました。各バージョンで
`f20a8006` の `bdUtilNodes.mll` と変更後の配布用ファイルを別々のプロセスで読み込み、
ロード先を照合しました。通常版と `driver.scale` を `deformScale` に接続した変形版で、
比較用の ColorCube を含む21条件を Line → Fill → Line の順で撮影しました。
各バージョンで変更前と変更後の63枚ずつを照合しました。

| 確認対象 | 変更前後の比較 |
| --- | --- |
| Line の角 | 既定の表側は画像が一致。裏側からも赤・緑・青の3面が見えるようになった |
| Fill の角 | 全条件で画像が一致。手前半分をニアクリップ面で除いたときも角の裏は見えない |
| Part | 幅 0.34 cm で +X に Cube を配置し、Part Size を 6 に設定。裏の赤い面は重なる分だけ減り、緑と青の画素数は変化なし |
| 幅0・境界・ほかの形状 | 幅0と対照の ColorCube は画像が一致。全条件でローカル境界が一致 |

**半透明時の重なり**　`transparency = 0.45` でも、裏側の各面の代表色は表側と一致しました。
通常版で Line → Fill → Line と往復すると、3バージョンとも 1957 × 1066 のうち197画素で
色に差が出ました。いずれも手前の線と新たに見える裏側の色面が重なる箇所です。
半透明の合成順の影響と考えられます。面の範囲や不透明時の画像に往復による差はなく、
変形版では半透明でも往復前後の画像が一致しました。

**各軸の反転**　[color_corner_probe.py](../../../../../native/maya/experiments/fixed_cube/color_corner_probe.py)
で、通常版は親、変形版は変形入力のスケールを1軸ずつ反転しました。
3バージョンとも、反転前後の XYZ 各面で Line は表裏の色が一致し、Fill は表側だけに色が付きました。
Maya 2025 の旧版では、最初の X 面で裏側の Line が背景色になることも検出しました。

**削除と再表示**　両版とも、親の移動、非表示からの復帰、同名・別名での再作成、
Draw Style の Undo／Redo、Maya ASCII への保存と再読込で、期待する画像と一致しました。
未接続の変形版33型を初回描画前に削除し、すべてで背景との差が0画素でした。
通常版・変形版の ColorCornerCube は `ctrl_shp.set_shape()` による初回描画前の削除後、
Undo で同一 UUID と描画が戻り、Redo で空の親の画像に戻りました。
描画を挟まず Cube → Circle → ColorCornerCube と置換した結果も復元時と一致しました。

**更新時間の参考値**　Maya 2025.3.3 で Channel Box を閉じ、Line の100個を10列に配置しました。
通常版と未接続の変形版は共通の親、接続時は入力元の Y スケールを変更し、
強制再描画までの経過時間を記録しました。連続更新は最初の10回を除いた40回の中央値です。
初回はノード作成後の最初の再描画だけを測りました。1組目は新版 → 旧版、
2組目は旧版 → 新版の順で、すべて Maya を起動し直して測定しました。
表は各組とも比較のため旧版を左に記載します。

| 対象 | 初回1組目（ms） | 初回2組目（ms） | 連続更新1組目（ms） | 連続更新2組目（ms） |
| --- | ---: | ---: | ---: | ---: |
| 通常版 | 34.86 → 27.99 | 30.95 → 26.96 | 2.63 → 2.47 | 2.66 → 2.09 |
| 変形版・未接続 | 30.06 → 39.00 | 30.30 → 27.87 | 2.07 → 1.49 | 1.97 → 1.45 |
| 変形版・接続あり | 30.30 → 26.89 | 28.34 → 26.11 | 2.78 → 1.74 | 2.51 → 1.74 |

未接続の変形版で1組目に見られた初回の遅れは、2組目には再現しませんでした。
連続更新ではどちらの順でも遅れを確認できませんでした。新版は時間の計測前に
保存と再読込の検査まで行っており、描画の準備状況が異なるため、高速化の根拠には使いません。

**統合検証**　`scripts\verify.cmd -IncludeNative` が成功しました。3バージョンの型検査、
ネイティブビルドとテスト、UI 互換性テスト、Maya 2025 の全体テストを含みます。
画像比較の専用プロセスは結果の保存後、終了要求から30秒で終了しなかったため、
ランチャーが停止しました。クラッシュログは検出されませんでした。

#### 工程6-15-10 総合確認と性能比較

工程6-14-6完了時（A、util `40947b90`・tools `2fee9c2`）と工程6-15-9完了時
（B、util `6ebecdd0`・tools `f5ea92a`）の配布物を同じ環境で測り直しました。
Maya 2025.3.3／2026.3.3／2027.2 の年と版に合わせて `bdUtilNodes.mll` を切り替え、
プロセスと初期設定を分けました。基本の実行順は2025・2027がAから、2026がBからです。
以下は **A → B** の順で、時間の単位は ms です。

**回帰テスト**　各年で `tests/maya/ctrl_shp` と
`tests/maya/node/operator/node/dag/shape/test_bd_ctrl_shp_color_corner_cube.py` の
計745件、tools の `-k bd_ctrl_shp_editor` の487件が通過しました。

**standalone の置換**　変形版の本体と枠に `driver.matrix` を接続し、
1,000件のうち500件でサイズ、距離、色を変更しました。版を往復して全静的設定と接続、
先頭の枠の UUID を照合し、初回は Undo／Redo 後の本体の UUID も確認しました。
別に変形版32形状各8件を同じ順で用意し、Gear の8件を残して248件を変更しました。
軸カラーから引き継いだ Scale 入力、他の形状の Matrix 入力、サイズと色、
Undo 後の全静的設定と実体が一致しました。初回を除いて1件は6回、大量操作は4回の中央値です。

| Editorでの置換と履歴 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 通常版へ・1件 | 12.06 → 8.55 | 12.24 → 9.11 | 13.49 → 8.08 |
| 変形版へ・1件 | 17.75 → 13.83 | 18.22 → 15.24 | 19.37 → 12.37 |
| 通常版へ・1,000件 | 940.65 → 880.61 | 985.07 → 1001.96 | 917.39 → 939.32 |
| 変形版へ・1,000件 | 1020.70 → 1053.60 | 1092.38 → 1124.77 | 1033.03 → 1060.43 |
| Gearへ・256件 | 260.54 → 229.28 | 269.44 → 251.67 | 261.61 → 258.56 |
| Gearへの変更をUndo・256件 | 90.46 → 68.03 | 89.35 → 82.64 | 85.57 → 82.18 |

1件の切り替えは3版とも短縮し、1,000件を変形版に戻す時間は初回の比較で約27～33ms延びました。
測定には Editor の表示更新も含まれます。`overrideDisplayType` も読み取りと復元時の
照合対象になりましたが、この1属性の影響は分離していません。
1,000件に絞ってAとBの起動順を反転すると、変形版に戻す時間は2025で1,037.50 → 1,020.60、
2026で1,095.74 → 1,079.95、2027で1,130.79 → 1,119.34msとなり、最初の差は再現しませんでした。
一方、2025で表示タブを開いて1,000件を選択すると両方の計測で約13ms延びました。
これはstandaloneでの結果で、原因は特定していません。

**Maya本体**　アウトライナとUFE項目を表示し、最上位は標準カメラ4件、`rig` と `driver` に固定しました。
変形版の本体と枠にMatrixを接続した1,001件を登録し、操作開始から通知と表示更新が落ち着くまでを測りました。
選択は方向ごとの初回を除く6回、版の変更と履歴は初回を除く3回の中央値です。

| 操作と表示更新の合計 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| 形状・1,000件選択 | 178.69 → 176.18 | 177.82 → 179.83 | 186.70 → 186.47 |
| 変形・1,000件選択 | 183.58 → 169.83 | 177.20 → 176.26 | 183.56 → 187.32 |
| フォーカス・1,000件選択 | 194.67 → 190.79 | 209.65 → 210.01 | 213.41 → 214.62 |
| 通常版へ・200件 | 507.56 → 505.23 | 284.65 → 273.48 | 284.15 → 281.00 |
| 変形版へ・200件 | 523.66 → 519.14 | 285.46 → 277.77 | 311.90 → 274.60 |
| Undo・200件 | 602.73 → 506.11 | 203.29 → 180.74 | 197.23 → 187.53 |
| Redo・200件 | 410.56 → 370.28 | 149.02 → 141.39 | 152.09 → 143.32 |

1,000件の選択はタブと年によって増減し、200件の版の切り替えと履歴操作は3版とも短くなりました。
連続置換と表示の復元について、各年で基準画像9枚との照合48件を通過しました。
変形版32形状をホイールで一巡し、Undo／Redo 各31回で本体の UUID と基準画像が一致しました。
操作経路ごとの内訳は tools の `docs/testing.md`「工程6-15-10 総合確認と性能比較」に記録しました。

**ColorCornerCube の描画**　GeForce GTX 1660 SUPER、OpenGL 4.6、Viewport 2.0、
Parallel、Undo 有効、1,757×1,066の同じビューで通常版と変形版を比較しました。
各条件で100個を10×10に配置し、初回は作成後の `refresh(force=True)` のみ、
連続更新は Scale Y の変更から再描画が終わるまでを測りました。
通常版と変形版の未接続時は共通の親を、接続時は100個の `deformScale` につないだ
1つの接続元を動かしました。画像の取得と照合、削除は計測外です。

Line と Fill の各3条件を同じ順で3周し、各周の初回表示を分けました。
連続更新は50回から先頭10回を除いた40回の中央値を使い、初回も連続更新も3周の中央値を示します。
各試行で初回と更新を合わせて51回以上の描画完了を確認しました。

| 作成後の初回描画 | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| Line・通常版 | 34.13 → 26.23 | 17.03 → 11.73 | 11.18 → 11.97 |
| Line・変形版（未接続） | 27.32 → 28.63 | 11.75 → 10.89 | 10.67 → 13.87 |
| Line・変形版（接続あり） | 26.48 → 27.02 | 11.23 → 10.65 | 9.88 → 10.06 |
| Fill・通常版 | 26.10 → 27.13 | 15.35 → 10.16 | 10.88 → 11.17 |
| Fill・変形版（未接続） | 26.63 → 26.11 | 11.59 → 10.53 | 9.84 → 10.02 |
| Fill・変形版（接続あり） | 27.42 → 26.30 | 11.38 → 11.67 | 10.17 → 10.58 |

| 連続更新・1回あたり | Maya 2025 | Maya 2026 | Maya 2027 |
| --- | ---: | ---: | ---: |
| Line・通常版 | 1.29 → 1.37 | 1.60 → 1.44 | 1.49 → 1.56 |
| Line・変形版（未接続） | 1.48 → 1.52 | 1.65 → 1.59 | 1.58 → 2.64 |
| Line・変形版（接続あり） | 1.77 → 1.74 | 1.89 → 1.92 | 1.92 → 1.91 |
| Fill・通常版 | 1.44 → 1.45 | 1.54 → 1.40 | 1.68 → 1.99 |
| Fill・変形版（未接続） | 1.51 → 1.52 | 1.62 → 1.57 | 1.71 → 1.72 |
| Fill・変形版（接続あり） | 1.76 → 1.78 | 1.92 → 1.80 | 1.88 → 1.98 |

主な利用条件である接続済みの変形版では、Line の連続更新の差は各年とも0.03ms以内でした。
2027の未接続の変形版ではLineが1.58 → 2.64msとなりました。
Bの各周の中央値は2.64、2.86、1.72msで、同じ条件内でも変動しました。

**Maya 2027の追試**　B → Aの順に新しいプロセスを起動し、同じ6条件を7周ずつ測りました。
ビュー、評価、GPU、各条件の開始・終了画像はそれぞれ最初の計測と一致しました。

| 2027の連続更新 | 通常版 | 変形版（未接続） | 変形版（接続あり） |
| --- | ---: | ---: | ---: |
| Line | 1.69 → 1.64 | 1.81 → 2.39 | 2.08 → 2.08 |
| Fill | 1.74 → 1.71 | 1.94 → 1.90 | 2.11 → 2.12 |

未接続の変形版のLineでは、起動順を逆にしてもBが長くなりました。
各周の中央値はAが1.64～2.13ms、Bが1.71～3.02msに分布し、原因は未特定です。
接続時の連続更新は安定しているため、Lineの両面描画を維持します。
追加調査では、未接続で親を動かす場合の描画更新と、ほかの条件でも一時的に時間が延びた周を切り分けます。

**画像の照合**　各条件の開始時と50回目の更新後で、同じ版の3周の画像が一致しました。
AとBを比較すると、Line は裏面の表示が変わり、Fill は両時点とも全画素が一致しました。
通常版の親のScaleと変形版の `deformScale` を1軸ずつ正負に変え、
X・Y・Zの各色を正面と、手前の面を除いた背面から読みました。
Line → Fill → Line と変更すると、背面の色はBのLineでだけ正面と一致しました。
幅0で角の色が消えることも確認しました。

各年のBで通常版と変形版を表示後に削除し、同名・別名での再作成、親の移動、非表示と再表示、
履歴、保存と再読込を画像で照合しました。初回描画前に削除した変形版32形状と
変形版フォーカスの33型すべてで、空の親の基準画像との差は0画素でした。
ColorCornerCube の両版で、描画前の削除を Undo すると同じ UUID と表示に戻り、
Redo で消えました。描画を挟まないCube → Circle → ColorCornerCubeの結果も復元画像と一致しました。
[工程6-15-9](#工程6-15-9-colorcornercube-の角の両面表示)の半透明の交差部分は、今回の不透明な画像比較の対象外です。

**検証プロセスの終了**　standaloneの比較と追試はすべて終了コード0でした。
Maya本体での検査は、旧版と現行版とも結果保存後の終了待ちが30秒を超え、
ランチャーが専用プロセスを停止しました。検査中のクラッシュ記録はありませんが、
通常終了できなかった原因は未特定です。tools側の `build/ctrl61510/` にある
`draw-<版>/<年>-*/result.json` の `draw` に各試行を、`redraw-<版>/` に2027の追試を記録しました。

### 工程6-16の検証計画

[撮影環境](../ctrl_shp.md#工程6-16-アイコン撮影環境の整備)の実装時は、
一時コピーで同じノード、撮影方向、描画条件の見本を比較します。配布用のJSON・PNGは変更しません。

| 工程 | 確認すること |
| --- | --- |
| [6-16-1](#工程6-16-1-形状別ディレクトリへの移行の検証) | 形状定義・配布PNG・撮影条件を移し、全32形状の公開API、撮影結果と性能を移行前後で確認する |
| [6-16-2](#工程6-16-2-埋め込みビューの検証) | Maya 本体でカメラ、表示対象、背景、グリッド、HUD、選択ハイライト、画像取得を確認した。通常ビューの一括操作が影響せず、再表示・破棄・リロードで専用パネルと表示対象リストが残らないことを確認した |
| [6-16-3-1](#工程6-16-3-1-開発メニューの検証) | 開発用アクションの有無、修飾キーと右クリック、表示順、Mayaの年版ごとの設定を確認した。操作した画面に即時反映し、他の画面の表示は次回起動まで維持する |
| 6-16-3-2 | Maya 2025・2026・2027本体でメニューとスクリプトから同じ bdCtrlShpIconEditor を開いた。通常起動では専用パネルを作らず、撮影画面の起動・再表示・リロード時は1つ、終了後は0に戻る。標準カメラの数と選択は変わらない。検証用Mayaの終了待ちを含む結果はtoolsの `docs/testing.md` に記録した |
| [6-16-3-3](../ctrl_shp.md#撮影対象の本体を指定する) | `tests/maya/ctrl_shp/test_icon_capture_source.py` で全32形状の両版、親と本体の指定、子順・深さ、フォーカスとGalleryの除外、単位と配線を検証した。通常のシェイプ照会は直下だけを対象とする |
| [6-16-4](#工程6-16-4-撮影方向と完成見本の検証) | 本体を基準としたカメラの向きと撮影中の表示対象の隔離を確認した。同じパネルと撮影設定で配布用の処理と比較し、各年版で全32形状の画像が一致した |
| [6-16-5-1](#工程6-16-5-1-撮影情報の適用) | 全32形状の通常版・変形版で撮影設定を復元した。距離と角度の表示単位を変更し、本体とカメラをまとめてUndo／Redoできることを確認した |
| [6-16-5-2](#工程6-16-5-2-開発環境の確認と撮影設定の保存) | 指定した形状のJSONだけを更新し、再取得で調整結果を再現した。配置の不一致や保存失敗時は元のファイルを保つ |
| [6-16-5-3](#工程6-16-5-3-生成コマンドによる非同期の再撮影) | 実行するコマンドに操作中の年版、`--publish`、対象1形状が指定される。再撮影だけなら保存済み、保存と更新なら保存後の JSON を使う。保存失敗時は起動せず、撮影失敗時は保存済み JSON と元の PNG を維持して再試行できる |
| 6-16-5-4 | 同じ画像パスで対象の通常版・変形版の表示が更新される。比較欄と一覧・カテゴリ・ツリーを照合し、他の形状のキャッシュは再利用する |
| 6-16-5-5 | toolsで撮影画面の開閉状態と見本の更新を確認した。既存の配布画像は変更していない |
| 6-16-5-6 | [仕切り線](../../ui/README.md#仕切り線の共通化)の向き、標準フレームとの外観・寸法の一致、親に合わせた表示切り替えを `test_separator.py`、メニュー見出しを `test_path_actions.py`、2クラスの型補完を `ui_contract.py` で検証する |
| [6-16-5-7](#工程6-16-5-7-draw-styleの検証) | 全32形状の通常版・変形版からDraw Styleを取得し、Fillの保存と適用、Lineへの復元、Undo／Redo、線幅測定の省略を確認した |
| [6-16-5-8](#工程6-16-5-8-draw-widthの検証) | ColorCubeの57pxと全32形状で、線幅に依存しない投影寸法と3種類の出力解像度での換算誤差を確認した |
| [6-16-5-9](#工程6-16-5-9-線幅の指定保存撮影) | 寸法の投影、元の線幅の復元、割合の保存と撮影、無効値の拒否を確認した |
| [6-16-5-10](#工程6-16-5-10-描画設定の総合確認) | 全32形状で撮影設定と見本を比較し、作成直後の変形版が撮影用パネルに残る場合を確認した |
| [6-16-5-10-1](#工程6-16-5-10-1-変形版の初回描画と見本の生成) | 初回描画前の変形版が写り込まないこと、調整パネルの復元と連続撮影時の負荷を確認した |

**[開発環境の確認](../ctrl_shp.md#開発環境の確認とファイル更新)**　検証用に配置を分け、
メニューの表示設定と独立して次の組み合わせを試します。

| 読み込み中の util と生成先 | 期待する結果 |
| --- | --- |
| 同じ開発ルート内にスクリプト、パッケージと対象の JSON・PNG がある | 3つの更新操作を利用できる |
| 配布版を読み込み、別の場所に開発版がある | どちらのファイルも変わらず、配布版で比較や設定の共有ができる |
| 生成スクリプトがない、または実パスを解決すると別のパッケージや対象外のディレクトリを指す | 更新を無効にし、生成コマンドを起動しない |

Maya 2025／2026／2027 で、撮影に使った年版とビュー寸法を `result.json` で確認します。
[工程6-16-1-7](#工程6-16-1-7-全32形状の互換性と性能の再確認)で見つかった寸法差を考慮し、
同じ撮影条件の画像を画素単位で比較するときは描画領域の幅と高さも揃えます。

#### 工程6-16-5-7 Draw Styleの検証

Maya 2025・2026・2027で `tests/maya/ctrl_shp/test_icon_capture*.py` と
`tests/dev/maya/test_generate_ctrl_shp_icons.py` の各159件を確認しました。

- 全32形状の通常版・変形版で `drawStyle` が初期値のLineなら省略され、Fillで整数の1が記録されます。
  範囲外の整数、真偽値、実数、文字列は受け付けません。FillからLineに戻して保存すると、
  改行コードを除いて元のJSONと一致します。
- ColorCubeの `wide=True`、`wideWidth=0.32` とFillを通常版・変形版へ適用します。
  省略時のLineへの復元とロック時の中止も検査し、本体の線幅、変形入力と接続を維持します。
- ColorCornerCubeの実ノードで撮影時のスタイルと線幅を調べます。背景・本撮影・削除後の確認の
  3回に加え、Lineのときだけ線幅の測定用に1回撮影します。両方で削除後の残像を検出します。

Maya 2025.3.3の検証専用ビュー（1957×1066px）では、全32形状のLineが変更前の
`d8b6772a` とPNGのバイト単位で一致しました。各設定に `"drawStyle": 1` を追加したFillでも
32形状すべてで撮影と削除後の背景確認が完了しました。Line、CrossLineなど面を持たない形状では
細い線のままです。配布済みPNGとは撮影時のビュー寸法が一致するとは限らないため、変更の有無は
同じ寸法で撮り直した変更前の出力と比較しています。

ColorCubeはMaya 2025〜2027の各本体でも `bdCtrlShpIconEditor` から検証用コピーに保存・再撮影し、
通常版・変形版の見本と別プロセスの生成結果を確認しました。配布先の全32形状の撮影設定と
画像は変更していません。検証結果の保存後、終了待ちが30秒を超えたため検証用のMayaだけを停止しました。

#### 工程6-16-5-8 Draw Widthの検証

**結果**　[調整側と撮影側で同じ境界を投影する方法](../ctrl_shp.md#工程6-16-5-8-draw-widthの換算方法)を
採用します。線幅を変えても基準寸法は変わらず、調整中の本体を一時的に細線にする必要もありません。
この工程では検証用プロセス内で換算を試しました。製品の撮影処理、配布JSONとPNGは変更していません。

**条件と手順**

1. Maya 2025.3.3、2026.3.3、2027.2を1年版ずつ専用の個人設定で起動しました。
   各年版の検証用コピーの `plug-ins/maya<年版>/bdUtilNodes.mll` と実際の読み込み先を照合しました。
   GeForce GTX 1660 SUPER、VP2 OpenGL 4.6、Parallel評価、Undo有効、入力接続なしです。
   選択ハイライト、グリッド、HUDを消し、背景との比較に同じパネルを使いました。
2. 通常版ColorCubeを原点・初期形状・Lineで表示します。`persp` の方位角32度、仰角24度、
   ロール0度、距離4cm、焦点距離35mm、描画領域478×261pxを基準にしました。以下の式で
   `drawWidth` を1から57へ変える前後の長辺を比較します。検証時だけ1pxと57pxの画像も撮り、
   背景と異なる画素の外接矩形を別々に測りました。
3. 各形状の既存の撮影方向・静的属性で同じ計測を繰り返します。見本用パネル2寸法と
   `modelPanel4` の計3寸法で、同じ割合を通常版の一時ノードへ換算して撮影します。
   生成処理と同じ正投影短辺2.6cm、背景透過、切り抜き、余白、64pxへの縮小を使います。
   形状ごとに削除後の背景も照合します。

調整側の計算を再現する例です。`path` は本体の `MDagPath`、`view` は調整用の `M3dView` です。
カメラの手前に有効な形状がある場合の計算だけを示します。

```python
from itertools import product

from maya import cmds
from maya.api import OpenMaya as om

bounds = cmds.bdCtrlShpBaseBounds(path.fullPathName())
corners = product(*zip(bounds[:3], bounds[3:]))
view.updateViewingParameters()
matrix = (
    path.inclusiveMatrix() * view.modelViewMatrix() * view.projectionMatrix()
)
points = [om.MPoint(*corner) * matrix for corner in corners]
x = [p.x / p.w * view.portWidth() / 2 for p in points]
y = [p.y / p.w * view.portHeight() / 2 for p in points]
length = max(max(x) - min(x), max(y) - min(y))
ratio = cmds.getAttr(path.fullPathName() + ".drawWidth") / length
```

**基準の比較**　ColorCubeと未接続の変形版ColorCubeの投影長辺は、1px・57pxとも173.217pxでした。
実画像の長辺は173pxから256pxに増えました。太線の外寸を分母にすると割合は0.22266、
投影長辺なら0.32907です。外寸を使うとこの例で換算後の線幅が約32%細くなります。

| 正投影の描画領域 | ColorCubeの投影長辺 | 57pxからの換算 | 64px見本の不透明度の平均絶対差 | Line形状の換算値 → 実測 |
| --- | ---: | ---: | ---: | ---: |
| 478×261px | 147.97px | 48.69px | 比較元 | 49.25 → 49px |
| 718×517px | 293.10px | 96.45px | 2.51% | 97.56 → 97px |
| 1957×1066px | 604.35px | 198.87px | 0.53% | 201.15 → 202px |

不透明度は64×64画素の差の絶対値を平均し、255で割った値です。線が交差しないLine形状は
同形状の調整側の長辺116.18pxと幅57pxを使い、端点を避けて中央の短辺を実測しました。
いずれも換算値との差は1px未満です。3年版で表の結果は共通でした。

**全32形状での誤差**　各年版で32形状×3寸法の換算と撮影が完了しました。
正投影の長辺をカメラ回転と短辺から求めた結果と、実際のビュー行列から求めた結果の
相対差はすべて `1e-12` 未満でした。別の目安として、両ビューで撮った1pxの画像の長辺から
算出した換算値と比較します。各方法で撮影側の長辺を調整側の長辺で割り、
`abs(投影長辺による倍率 / 1px画像による倍率 - 1)` を相対差とします。

- 1957×1066pxへの換算で相対差の中央値は1.12%、ColorCubeは0.26%、最大はDiamondArrowAxialの
  8.19%でした。3寸法全体の最大は718×517pxで同形状の8.55%です。境界の角に実際の頂点がない
  形状、透視と正投影の違い、1px画像の整数丸めの影響を含みます。
- 64px画像の不透明度で478×261pxと1957×1066pxを比較すると、32形状の平均絶対差の中央値は
  0.50%、最大はCrossArcAxialの1.24%でした。比較した2枚はどちらも正投影です。
- 調整側で57pxの線が画面端に達したCube、SquareArrowSpatial、ColorCornerCubeでも
  投影寸法は取得できました。撮影側では全32形状が既定の範囲に収まりました。

**下限と見切れ**　1pxのColorCubeを小さい見本へ換算すると0.854pxになり、
ノードの下限である1pxで描画しました。極端な割合0.82を別途試すと3寸法とも画像の端が欠けました。
一時カメラの正投影幅を1.5倍にして線幅も再計算すると全て収まりました。これは追加の試行です。
元の形状やオフセット自体が範囲外の場合もあるため、無条件の自動縮小は採用せず、
見切れを検出した画像の保存は引き続き止めます。

検証結果の保存後、3年版とも終了待ちが30秒を超え、専用プロセスだけを停止しました。
撮影、削除後の照合、パネルの破棄までエラーはなく、Mayaの正常終了は未確認です。

#### 工程6-16-5-9 線幅の指定・保存・撮影

Maya 2025・2026・2027の各年版で、[線幅の取得と換算](../ctrl_shp.md#工程6-16-5-9-線幅の指定保存撮影)を
含む撮影・生成コマンド・本体の境界取得の関連テストが各229件通りました。

- `test_icon_capture_source.py` ではカメラの実際のワールド行列とテスト用の射影行列を使い、
  変形入力のある本体でも親の非一様スケールを含む変形前の境界を測ります。長辺256.5pxを
  整数に丸めず、線幅57px、ドリー、縦長への変更を検査しました。自動調整とFillではビューを
  照会しません。空の描画領域、カメラ面をまたぐ境界、投影長辺ゼロでは取得を中止します。
- `test_icon_capture_settings.py`、`test_icon_capture_save.py`、`test_icon_capture_apply.py`
  で既存のJSONと新形式を読み書きし、角度表記を保ったまま割合だけを更新できました。
  線幅の省略時は割合があれば1pxに戻り、割合がなければシーンの値を保ちます。
  不正な数値、Fillへの割合指定、線幅だけの指定、変更先のロック、Undo／Redoも確認しました。
- `test_icon_capture.py` では一時カメラから見た境界の寸法で換算値を検算しました。
  1pxの下限と、カラーバッファの読み取りが自動調整で4回、割合指定とFillで3回になること、
  残像を検出した場合にも選択・カメラ・履歴が元に戻ることを確認しました。
- 各年版のMaya本体で、ColorCubeのLine、方位角32度・仰角24度・ロール0度、距離4cm、
  焦点距離35mm、478×261pxの調整用ビューから57pxと割合0.3290669284519905を取得しました。
  検証用コピーに保存し、同じ年版の別プロセスで1957×1067pxから生成したPNGは3年版で一致しました。
  元の32形状のJSONとPNGは変更していません。結果保存とパネル破棄後は3年版とも終了待ちが
  30秒を超え、検証用Mayaだけを停止しました。正常終了は未確認です。

#### 工程6-16-5-10 描画設定の総合確認

[撮影設定](../ctrl_shp.md#工程6-16-5-9-線幅の指定保存撮影)の読み戻し、見本の描画、
別プロセスの生成画像を分けて検証しました。撮影・生成・境界取得に関するテストは
Maya 2025・2026・2027で各229件通りました。標準の `verify.cmd` も通りました。

**全32形状の比較手順**

1. 検証用の空シーンに、原点の親と本体を1組ずつ作成します。通常版と変形版の両方で
   `drawStyle=1`、`rootSize=1.25` に変更してから、既存の撮影設定を `apply_settings()` で適用します。
   相対回転と形状属性を読み戻し、JSONの往復も照合します。
2. 自動調整と、Lineで `drawWidth=4` としてパネルを指定した場合の2通りで
   `capture_preview()` を実行します。最初は元の本体を表示し、作成後にアイドル処理を挟みません。
   同じ撮影設定のまま検証用に作成した元の本体だけを非表示にし、もう一度撮影します。
   これは背景に描画が残るかを切り分ける操作です。製品からシーンの可視性は変更しません。
3. 16・32・64pxの画像を同じ寸法同士で比較します。元の本体を非表示にした状態で
   通常版と変形版を比較し、各版について元の本体の表示・非表示で違いが出るかも記録します。
   配布元のJSONとPNGの内容・更新日時、カメラ、選択、DAG、Undoの有効状態と背景も確認します。

**結果**　Maya 2025.3.3・2026.3.3・2027.2の各年版で、通常版・変形版の64本体すべてに
既存設定を適用できました。元の本体を非表示にした対照では、両版の画像が線幅の方式ごとに
96組（32形状 × 3サイズ）ずつ一致しました。撮影後は元の背景に戻り、DAG、選択、Undoの
有効状態、64ファイルの内容と更新日時を維持しました。

元の本体を表示したときと非表示にしたときの比較です。3年版で形状別の結果が一致しました。
画像差が出た形状は、いずれも3サイズすべてに差がありました。

| 表示した本体 | 線幅 | 一致した形状 | 画像差あり | 見本を生成できず |
| --- | --- | ---: | ---: | ---: |
| 通常版 | 自動調整 | 32 | 0 | 0 |
| 通常版 | ビューポートに合わせる | 32 | 0 | 0 |
| 変形版 | 自動調整 | 3 | 25 | 4 |
| 変形版 | ビューポートに合わせる | 5 | 26 | 1 |

生成できなかったのは、自動調整ではLine、CrossLine、Square、ColorSphere、
「ビューポートに合わせる」ではColorSphereです。これらは元の本体と撮影用シェイプが
同じ位置にある条件での記録です。実際の操作での発生率を示すものではありません。

**生成画像**　各年版の別プロセスでColorCubeを方位角32度、仰角24度、ロール0度に設定し、
1957×1067pxから撮影しました。Fill（Wide有効、Wide Width 0.32）とLine（幅57px、
保存時の割合32.91%と再保存後の49.67%）の3条件で、条件ごとに生成PNGが3年版で一致しました。
配布元には書き込んでいません。各検証用の親プロセスは結果保存とパネル破棄の後、
終了待ちが30秒を超えたため停止しました。正常終了は未確認です。

**元の本体の描画が残る場合**

Maya 2025.3.3で原点に変形版のLineを作り、直後に `capture_preview()` を呼ぶと、
「描画されていません。」と表示される場合があります。撮影用シェイプを作る直前の背景には
単色背景と異なる画素が448個あり、検証用の元の本体を非表示にすると0画素になりました。
ColorCubeでも同じ手順で4,113画素から0画素になりました。通常版では元の本体が表示中でも
0画素でした。

`_image.check_background()` は撮影用シェイプの削除後に背景が撮影前と同じ状態に戻ったかを
確認します。前後に同じ描画がある場合はこの検査を通るため、元の本体がない場合との照合も必要です。
一度差が出た後の600ms待機だけでは解消しませんでした。

**初回描画の順序を変える検証**

Line、Cube、ColorCubeの変形版を条件ごとに新しく作り、最初の撮影までの手順を変えました。

- 親を選択してNodePickerの取得ボタンから直接指定すると、撮影前の背景に本体の描画は
  残りませんでした。先に `capture_preview()` を呼んで差が出た場合は、待機後に
  NodePickerから指定しても描画が残りました。
- 撮影用の表示リストのロックや `pluginShapes=False` では解消しませんでした。
  最初の撮影前にアイドル処理を500ms挟むか、元のビューで1回描画すると、3形状とも
  元の本体を削除した後の見本と一致しました。

検証用の処理では、`capture_preview()` を呼ぶ直前に対象パネルの `M3dView` で
`view.refresh(False, True)` を実行しました。撮影用カメラに切り替える前に、
元のカメラと表示リストのまま描画するのがポイントです。既存の撮影中の再描画だけでは
同じ結果を得られませんでした。VP2内部の原因は未確定です。

3年版とも各年版の通常版・変形版それぞれ192組すべてで、元の本体の表示・非表示による
画像差と見本の生成エラーがなくなりました。この方法を次の工程で採用しました。

#### 工程6-16-5-10-1 変形版の初回描画と見本の生成

**再描画を入れる位置**　`capture_preview()` が使う調整用パネルで、寸法を確認した直後に
`view.refresh(False, True)` を1回実行します。Maya 2025.3.3で直前の比較手順を繰り返すと、
事前描画なしでは同じ形状で差が出ました。第2引数をFalseとTrueにした場合はいずれも
全32形状で一致しました。必要な描画を撮影に先立って確実に要求するためTrueを採用しました。

`test_icon_capture.py` は、再描画時に元のカメラ・表示リスト・選択・DAG・Undo・変更状態が
維持されていることを検査します。撮影領域が不足すると再描画せず、再描画の失敗時は
一時ノードを作りません。別プロセスで使う `session()` では事前描画を省きます。
Maya 2025・2026・2027で撮影・生成・境界取得の関連テストが各231件通りました。標準の `verify.cmd` も通りました。

**実機での照合**　工程6-16-5-10と同じ比較に加え、自動調整と「ビューポートに合わせる」を
別々の新しい本体で試します。各方式で一度も描画を挟まずに最初の見本を撮り、
検証用本体だけを隠した場合と16・32・64pxの画素を照合します。撮影に失敗した件数も
別に数え、失敗した形状が比較から抜けないようにします。

Maya 2025.3.3・2026.3.3・2027.2で、各方式を同じ本体で続けて使う場合と、
各方式のために新しい本体を作る場合を確認しました。どちらも各年版で
32形状 × 通常版・変形版 × 2方式 × 3サイズの384組すべてが一致し、生成失敗は0件でした。
各方式で元の本体を非表示にした通常版と変形版同士でも、全96組が一致しました。

- ColorCubeで初回の見本をFillにしても、元の本体の表示による画像差はありませんでした。
  事前に用意したRedo履歴を使用でき、Redo後にUndoで元の値に戻りました。
  撮影前後でカメラ、選択、表示設定、DAG、Undoの状態とシーンの変更状態を照合しました。
- 専用の表示リストで親を指定してから変形版Cubeを作る場合も、元のリストと対象を維持し、
  本体を削除した後に同じ撮影設定で作った見本と一致しました。

**連続撮影の時間**　同じMayaプロセス内で、変更前（`3c557836`）と変更後の
`capture_preview()` を交互に実行しました。VP2、Parallel評価、Undo有効、478×261pxの
調整ビューで、ColorCubeの自動調整、幅4pxからの割合指定、Fillを順に撮影しました。
接続時は `transform.scale` を `deformScale` に接続し、Xを1.18にしました。
最初の2周を除いた10周、各版30回の中央値です。差は丸める前の値から求めました。

| Maya | 本体 | 変更前（ms） | 変更後（ms） | 増加（ms） |
| --- | --- | ---: | ---: | ---: |
| 2025.3.3 | 通常版 | 22.53 | 24.07 | 1.54 |
| 2025.3.3 | 変形版・未接続 | 25.59 | 27.53 | 1.94 |
| 2025.3.3 | 変形版・スケール接続 | 24.01 | 25.70 | 1.69 |
| 2026.3.3 | 通常版 | 20.63 | 21.41 | 0.78 |
| 2026.3.3 | 変形版・未接続 | 22.69 | 23.83 | 1.14 |
| 2026.3.3 | 変形版・スケール接続 | 22.43 | 23.83 | 1.39 |
| 2027.2 | 通常版 | 22.00 | 23.86 | 1.85 |
| 2027.2 | 変形版・未接続 | 20.99 | 23.46 | 2.47 |
| 2027.2 | 変形版・スケール接続 | 21.13 | 23.31 | 2.18 |

描画完了通知を計測とは別に記録しました。撮影用カメラでの描画回数は自動調整で4回、
割合指定とFillで3回のままです。増えたのは、いずれも切り替え前の調整ビューの1回でした。
比較した見本は変更前後で一致しました。初回描画済みの本体を使った測定であり、
操作後のタイマー待ちや大規模シーンでの再描画時間は含みません。

3年版とも、検証用に複製した環境で実行し、配布元の撮影設定32件と画像32件に
変更がないことを確認しました。ツールを閉じた後、結果保存から30秒以内にMayaが
終了しなかったため、検証用プロセスだけを停止しました。Mayaの正常終了は未確認です。

#### 工程6-16-1 形状別ディレクトリへの移行の検証

[配置と責務](../ctrl_shp.md#工程6-16-1-既存アイコン生成処理の整理と撮影条件の共通化)に沿って、移行前に32形状の名前、
型ID順、表示順、通常版・変形版の型と制限、配布PNG、`_setup()` の戻り値を控えます。
以下は各工程で実施する検証です。配布中の画像を維持する検査と、生成処理を比較する検査を分けます。

**6-16-1-1　定義と登録**

- テスト時だけ `shapes/` の形状ディレクトリを列挙し、明示的な登録と双方向に照合します。
  定義ファイルの欠落（この時点では `__init__.py` と `definition.py`）、形状名・ノード型の重複、登録漏れ、
  `names` の定数・`__all__`・`ShapeName` との不一致を検出します。
- `test_ctrl_shp_definition.py` で `get_args(ShapeName)` と `shape_names()` の型ID順、
  8カテゴリの表示順、カテゴリの重複と不足を別々に確認します。通常版・変形版の64型から
  同じ形状の定義を逆引きでき、軸カラー4形状だけがScale専用であることを確認します。
- `tests/typecheck/ctrl_shp_contract.py` で `names.CUBE` の `Literal["Cube"]` を維持します。
  新規プロセスでのimportと再読み込みで循環参照や古い定義の取り残しがないことも確認します。

**確認結果**　Maya 2025／2026／2027で `test_ctrl_shp_definition.py` と
`test_ctrl_shp_icons.py` が各22件通過しました。`test_shape_package_reload` は
別の mayapy で個別定義から読み込み、`bd_util.reload_package()` 後に各形状の
`DEFINITION` が更新され、名前・両版の型から同じ新しい定義を引けることを確認します。
Maya 2025で移行前後を比較し、32形状の名前と順序、ノード型、変形制限、8カテゴリの
表示順、各PNGのファイル名とSHA-256、生成スクリプトの `_setup()` の戻り値が一致しました。

**6-16-1-2　画像とパス**

- `test_ctrl_shp_icons.py` の配布先を形状別に更新します。旧 `icons/<形状名>.png` と
  新 `shapes/<形状>/icon.png` は移動前後のバイト列が一致し、透過と64×64pxを保ちます。
  32枚の過不足、`names` と `icons` の定数名、`Final[Path]` の注釈と `__all__` を照合します。
- `bdUtilNodes` のロードや画像の読み込みなしに、両版の定義と `icons` から同じ絶対パスを
  取得できること、フォーカスと未知の定義では `icon_path` が `ValueError` になることを確認します。
  生成スクリプトの配布先、配布手順と更新案内も移動に合わせます。
  この段階では従来の `_setup()` で生成できることを確認し、JSONの導入は次の工程で行います。

**確認結果**　Maya 2025／2026／2027で定義・配布画像のテストが各22件通過しました。
Git上の旧配置と移動後のPNGを照合し、32枚すべてのバイト列が一致しました。
Maya 2025.3.3 で `python .\scripts\generate_ctrl_shp_icons.py --maya 2025` を実行し、
従来の撮影条件で再生成した32枚もすべて配布画像と一致しました。
試し撮り先は `build/ctrl_shp_icons/2025-k9x72n1l/`、ビューは1957×1067pxです。
撮影結果と一覧の保存後、終了待ちが30秒を超えたため既存の監視処理が撮影専用Mayaを停止しました。

撮影結果の `icon_paths` を使い、隔離した配布先で3形状だけの更新、全32形状の更新、
不正な出力先の検出時に更新を開始しないことを確認しました。
`tests/dev/maya/test_generate_ctrl_shp_icons.py` でも指定外の画像と形状定義を保護する
挙動を一時ディレクトリで検査します。定義ファイルは工程6-16-1-6で `__init__.py` に変わりました。

**6-16-1-3　撮影設定**

- 全形状の `icon_capture_settings.json` を読み、旧 `_setup()` の方位角・仰角・形状属性と
  照合します。既存のロールは0度です。円弧4形状の `wide` と `wideWidth`（0.23cm）、
  ColorCornerCube の `cornerWidth`（0.28cm）などの差分も確認します。
- 要求した形状だけを読み、クリップボードと同じ形式への変換・復元で値と単位が一致することを
  確認します。設定ファイルの欠落、形状名の不一致、存在しない属性、不正なJSONを検出します。
  画面での操作はtoolsの `docs/testing.md` に記録しています。

**確認結果**　Maya 2025／2026／2027 で `test_icon_capture_settings.py`、
`test_ctrl_shp_definition.py`、`test_ctrl_shp_icons.py`、`test_generate_ctrl_shp_icons.py` が各46件通過しました。
全32形状の方位角・仰角・属性が移行前に取得した `_setup()` の結果と一致し、
全ファイルが `to_json()` の出力と末尾の改行を除いて一致しました。ファイル変更後の再取得、
初期値の除外、属性の型・範囲、重複キー、未定義の属性や別形状の混入も検査しています。

Maya 2025.3.3 の専用カメラを ZXY 順に設定し、全32形状のロールを0度、45度、−120度に
変えた計96通りで、カメラのローカル Z 軸と視点の方向が一致し、X 軸が指定した角度だけ回転する
ことをワールド行列で確認しました。従来と同じ1957×1067pxのビューで
`python .\scripts\generate_ctrl_shp_icons.py --maya 2025` を実行し、
`build/ctrl_shp_icons/2025-llmyqa9a/` に試し撮りしました。前工程の `2025-k9x72n1l/` と
個別の32枚・`preview.png` がバイト単位で一致し、個別画像は配布PNGとも一致しました。
保存後の終了待ちが30秒を超え、前工程と同様に監視処理が撮影専用Mayaを停止しました。

**6-16-1-4　撮影・加工と配布**

- 既存の生成スクリプトとプレビュー用の共通処理で、通常版の撮影方向、正投影、背景との差分、
  線幅と余白、透過、縮小結果を照合します。撮影順は編集可能な形状を表示順で先に並べ、
  未対応の形状は型ID順で末尾に加えます。削除後に背景に戻らない場合は生成を中止します。
- 配布先を隔離して通常のPythonからの起動も試します。試し撮りや途中失敗では配布先を変更せず、
  `--publish` 時は対象全件と一覧の生成に成功してから該当する `icon.png` だけを更新します。
  対象外のPNG、撮影用JSONと手書きの定義が変わらないことを確認します。

**確認結果**　Maya 2025／2026／2027 の standalone で前工程の4ファイルと
[撮影・復元](../../../../../tests/maya/ctrl_shp/test_icon_capture.py)、
[画像加工](../../../../../tests/maya/ctrl_shp/test_icon_capture_image.py)の各年60件が通過しました。
実ノードと模擬ビューを組み合わせ、通常版の差分、カメラの単位、線幅の再設定と、残像を
検出したときの復元を確認しました。配布時は一覧・個別画像の欠落、コピー失敗と差し替え途中の
失敗を検査し、新規ファイルも含めて配布前の状態に戻ることを確認しています。

Maya 2025.3.3 の本体で以下を確認しました。

- `python .\scripts\generate_ctrl_shp_icons.py --maya 2025` を通常のPythonで実行しました。
  `build/ctrl_shp_icons/2025-q7eulp_d/` と前工程の `2025-llmyqa9a/` はともに1957×1067pxです。
  順序、配布先、個別32枚と `preview.png` が一致し、32枚は配布中のPNGともバイト単位で一致しました。
- 一時配布先に対して `--publish ColorCornerCube Cube Cube ArcRadial` を指定しました。
  `2025-jlvpc5jc/` の撮影順は Cube、ArcRadial、ColorCornerCube です。各画像は全件撮影時と一致し、
  一時配布先の130ファイル中、該当する3枚だけが更新されました。失敗した試行では変更はありません。
- 同じパネルで ArcRadial の見本を16・32・64pxで作成しました。方位角18度、仰角57度、ロール28度、
  `arcAngle` 112度、`wideWidth` 0.23cmの条件では、m表示でカメラの近接面の初期値0.1mが
  原点に重なりました。クリップ面をcm基準で明示した後、cm・度とm・ラジアンの64px画像の
  差は0画素でした。大きすぎるCubeで撮影に失敗した場合も、一時ノード、カメラ、パネル設定、
  選択、単位、Undoの有効状態を確認しました。撮影前の操作をUndo／Redoできることも確認しました。

結果保存後は前工程と同様、終了待ちの30秒を超えたため監視処理が撮影専用Mayaを停止しました。
通常起動中のMayaと実際の配布先は変更していません。

**6-16-1-5　全形状の比較**

移行前の `61e841fc` と共通化後の `bdb19194` を別の作業用フォルダーへ展開しました。
各年の `bdUtilNodes.mll` が新旧と配布先で同一であることを確認しました。
`python .\scripts\generate_ctrl_shp_icons.py --maya <年>` で `--publish` を付けずに生成し、
`result.json` で撮影順、デバイス、ビューの寸法を照合してからPNGの全バイトを比較しました。

| Maya | 移行前の出力先 | 共通化後の出力先 | 新旧の差分 | 配布画像との差分 |
| --- | --- | --- | --- | --- |
| 2025.3.3 | `2025-yizjyajf` | `2025-uiwi37dh` | 0枚、一覧も一致 | 0枚 |
| 2026.3.3 | `2026-24oj982l` | `2026-nhx5lpye` | 0枚、一覧も一致 | 0枚 |
| 2027.2 | `2027-nvjq9xdq` | `2027-wzz_n4if` | 0枚、一覧も一致 | 0枚 |

各出力先は各版の `build/ctrl_shp_icons/` 以下です。GeForce GTX 1660 SUPER、OpenGL 4.6、
1957×1067pxのビューで、32枚はすべて64×64pxのRGBAでした。移行前の `icons/` と
各形状の `icon.png` も一致しました。配布画像の撮り直しは開発対象から外しました。

**初期化前の互換性**　共通化後は3バージョンとも、`mayapy` で `maya.standalone.initialize()` より
先に形状定義を読み込むと、撮影モジュールが `cmds.setAttr` を取得する箇所で失敗しました。
`setAttr` と `modelEditor` の取得を撮影時に移しました。`test_shape_package_reload` では
新規プロセスでCubeの定義から読み込み、撮影順と設定を取得し、画像加工モジュールを
読み込まないことを確認してから初期化と再読み込みを行います。関連テストは各年60件通過しました。

**修正後の実機確認**　各年で移行前と修正後にMaya本体でEditorを開き、1,000行を
確認して閉じた後、空のシーンで同じ生成処理を実行しました。両版ともビューが1957×1066pxで、
32枚と一覧が一致しました。一方、上表の1957×1067pxの画像と比較すると、移行前でも
32枚と一覧すべてのバイト列が異なります。最終画像が同じ64pxでも、元のビュー寸法と
実行手順を揃えて比較してください。上表の6試行とEditorを開いた6試行では、結果保存後の
終了待ちが30秒を超え、監視処理が検証専用のMayaを停止しました。正常終了までは未確認です。

**初回読み込みの内訳**　修正後の `ctrl_shp` と移行前を、年ごとに新規 `mayapy` で交互に計測しました。
`bd_util.ui.qt` の読み込み後、standaloneの初期化前に `from bd_util.maya import ctrl_shp` を
実行した4回の中央値です。単位はmsで、左が移行前、右が修正後です。`.pyc` ありの試行だけ
専用の `sys.pycache_prefix` を使い、事前に `ctrl_shp` 以下をコンパイルしました。
それぞれの列で新旧を比較します。

| Maya | ソースから読み込み | `.pyc` あり | `shapes` 以下の自己時間の合計（ソース／`.pyc`） |
| --- | ---: | ---: | ---: |
| 2025 | 202.135 → 234.103 | 159.209 → 195.679 | 36.680／29.817 |
| 2026 | 201.389 → 246.308 | 172.581 → 221.460 | 39.443／23.829 |
| 2027 | 211.502 → 232.630 | 150.264 → 176.746 | 29.873／27.672 |

`ctrl_shp` 以下で初回に読み込むモジュールは30個から99個に増えました。追加分は
`shapes` 以下66個と `icon_capture` 以下3個です。右端は別試行の `-X importtime` で、
子の時間を重複して足さないよう各モジュールの自己時間だけを集計しました。
同じ条件で `icon_capture` 以下はソースで4.6〜5.1ms、`.pyc` ありで1.9〜2.5msでした。
初回の負荷をさらに調べる場合は形状定義の読み込みを優先します。
定義の同一性、型補完、明示的な登録と再読み込みの仕様は維持しました。

**Editorの再利用**　[工程6-15-10](#工程6-15-10-総合確認と性能比較)と同様に、
一覧とツリーを分けて計測しました。1,000行中、通常版と変形版の64種類を作った後の936行は
すべて既存のアイコンを再利用しました。通常の表示や置換では形状ディレクトリの探索も撮影用JSONの
読み込みもなく、設定取得APIを1回呼んだときだけ対象の1ファイルを読みました。
各年の初回表示と再利用の時間はtools側の `docs/testing.md` の工程6-16-1-5に記録しています。

`bdUtilCommands` が登録済みのままutilを再読み込みしてから置換すると、移行の前後とも
旧クラスの参照が残って失敗する場合があります。専用シーンでコマンドも再登録すると
置換とUndo／Redoが通りました。[開発中のplug-in再読み込み](../mpx_command.md#開発中のplug-in再読み込み)
の注意点を参照してください。撮影処理から登録やUndo履歴を変更する対応は行っていません。

##### 形状定義の読み込み方法の比較

工程6-16-1-5完了時のutil `fe812ebb`、tools `df09d0f` を基準に、`ctrl_shp` の
作業用コピーで2案を比較しました。`shapes` 自身を除き、配下で読み込むモジュールは
基準版が65個、形状別の `__init__.py` に定義を置くA案が33個、開発時に定義を
1ファイルへ自動集約するB案が2個でした。いずれも共通の `_shape_definition.py` を含みます。

各年の新規 `mayapy -B` でstandalone、Qt、同一のプラグインを初期化し、
`from bd_util.maya import ctrl_shp` を計測しました。3案の順序を入れ替え、各案7回から
最初の1回を除いた6回の中央値です。単位はmsです。

| Maya | 基準版 | A案 | B案 |
| --- | ---: | ---: | ---: |
| 2025 | 179.32 | 162.94 | 144.94 |
| 2026 | 209.41 | 191.25 | 168.38 |
| 2027 | 137.00 | 131.58 | 110.96 |

別途、`.pyc` を用意し、同じプロセスで `bd_util.reload_package()` を実行してから
共通の依存を読み込んだ場合も、`ctrl_shp` の読み込みはA案で約4〜8ms短縮しました。
再読み込み全体の所要時間は含みません。Editorの初回表示まで含めた結果は
toolsの `docs/testing.md` の工程6-16-1-7に記録しています。

試作のA案には旧パスから再公開する `definition.py` が残っていました。Maya 2025で両案の
型契約と再読み込みを確認しました。[採用したA案](../ctrl_shp.md#工程6-16-1-6-形状別の定義の統合)では
旧ファイルを廃止したため、試作の計測結果と区別します。

`maya.api.OpenMayaUI` をビュー操作まで遅らせる案も試しました。Maya 2025の
standalone初期化前には `ctrl_shp` の読み込みが222.21msから138.27msに減りましたが、
直後のビュー用APIの読み込みを含めると222.21msと222.23msでした。初期化済みの
3バージョンとMaya 2025本体ではこのAPIが既に読み込まれていたため、今回は変更しません。

##### 工程6-16-1-6 形状別の定義の統合

- `test_ctrl_shp_definition.py` で個別パッケージを直接読み込みます。全32形状の
  `__init__.py`、`icon.png`、`icon_capture_settings.json` が揃い、旧 `definition.py` が
  残らないことを確認します。ディレクトリの列挙はテスト時に限ります。別プロセスで
  Mayaの初期化前にCubeから読み込み、`sys.modules` に現れる `shapes` 配下のモジュールが
  各形状と `_shape_definition` だけであること、再読み込み後に定義を引き直せることも検査します。
- `tests/typecheck/ctrl_shp_contract.py` も個別パッケージから取得する形に変更し、
  `Name`、`NAME`、`DEFINITION`、共通の `ShapeName`、定数と画像パスの型を照合します。
  `tests/dev/maya/test_generate_ctrl_shp_icons.py` では、配布時に保護する定義ファイルを
  `__init__.py` に変更し、画像更新が定義や撮影設定を上書きしないことを検査します。
  配布先の1つでも `__init__.py` が欠けていれば、先頭の画像も更新しません。

**確認結果**　Maya 2025／2026／2027で関連テストが各61件通過しました。各バージョンで
初期化前の `mayapy` から `from bd_util.maya import ctrl_shp` を実行し、工程6-16-1-5の構成と
統合後の `sys.modules` を比較しました。`shapes` 自身を除く配下は65個から33個になり、
個別の `definition` は32個から0個になりました。所要時間の比較は次の工程6-16-1-7に記録します。

全32形状の旧 `definition.py` と新 `__init__.py` の内容は一致しました。工程6-16-1-5で
撮影したMaya 2025の画像を隔離した配布先に再配布し、更新後の画像・定義・撮影条件の
計96ファイルが配布内容と一致することも確認しました。

##### 工程6-16-1-7 全32形状の互換性と性能の再確認

**初期化前と再読み込み後の検証**　`tests/maya/ctrl_shp/test_ctrl_shp_definition.py` の
`test_shape_package_reload` を2経路に拡張しました。個別のCubeから先に読み込む場合と、
公開APIの `ctrl_shp` から先に読み込む場合を、それぞれ別の `mayapy -B` で実行します。

- standalone初期化前に全32形状の撮影条件を取得し、形状名を照合してJSONを記録します。
- 初期化して `bd_util.reload_package()` を実行した後に、各形状の `DEFINITION`、
  形状名・通常版と変形版の型からの逆引きが同じ新しいインスタンスを返すことを確認します。
- 再読み込み後も撮影条件のJSONが一致し、設定の取得だけでは画像加工モジュールが
  読み込まれないことを確認します。

**比較対象**　基準版 `fe812ebb` と完全統合後の `cebc713a` で、各形状の配布PNGと
`icon_capture_settings.json` 各32ファイルはバイト単位で一致しました。
初回読み込みは[試作と同じ条件](#形状定義の読み込み方法の比較)で測定しました。
コンパイル済みの `.pyc` を使う場合は別に測定しました。

**確認結果**　Maya 2025／2026／2027で定義、候補、撮影条件、画像加工、配布処理の
関連テストが各70件通過しました。全32形状・64型の逆引き、型ID順、8カテゴリの表示順、
軸カラー4形状だけのScale専用設定を確認しました。全32形状について個別の `NAME` と
`names` の定数が対応する `Literal`、個別定義と公開APIの戻り値が `ShapeDefinition`、
`icons` の定数が `Path` になることも、作業用の型テストで3バージョンとも確認しました。

**生成結果**　各年に `python -B scripts/generate_ctrl_shp_icons.py --maya <年>` を配布指定なしで
実行しました。工程6-16-1-5の修正後に単独撮影した同年の結果と、Mayaの版、描画デバイス、
プラグインの内容、1957×1067pxのビュー寸法、形状順と画像の相対パスを揃えて比較しました。
各年とも32枚と一覧は基準版とバイト単位で一致し、個別の32枚は配布画像とも一致しました。
各年とも結果保存後に30秒以内に通常終了しなかったため、既存の監視処理で撮影専用の
Mayaだけを停止しました。配布先は更新していません。

**読み込み時間**　単位はms、各欄は基準版 → 統合版の中央値です。初回は各年7組を2回、
年の順と先に読み込む版を反転して実行し、各回の最初の1組を除いた12組を集計しました。
`.pyc` 使用時は別の `mayapy` で両版の `ctrl_shp` を事前にコンパイルし、
各試行で `bd_util.reload_package()` と共通の依存の読み込みを済ませました。
交互に順を入れ替えて7組を実行し、最初の1組を除いた6組の
`from bd_util.maya import ctrl_shp` だけを測りました。パッケージ全体の再読み込み時間は含みません。

| Maya | 初回（新規プロセス） | `.pyc` 使用時（同一プロセス） |
| --- | ---: | ---: |
| 2025 | 183.46 → 167.01 | 56.63 → 48.86 |
| 2026 | 211.37 → 199.95 | 66.44 → 59.83 |
| 2027 | 144.61 → 132.16 | 65.56 → 62.07 |

初回は約11〜16ms、`.pyc` 使用時は約3〜8ms短縮しました。`shapes` 配下の
読み込みモジュールは65個から33個になりました。別プロセスの監査フックで
`shapes` とその配下に対するPythonのimport処理によるディレクトリ列挙が33回から1回に
減ったことも確認しました。Editor自身の形状探索と撮影用JSONの読み込みは新旧とも0回です。
初回表示と最初の変形版作成の比較はtoolsの `docs/testing.md` の工程6-16-1-7に記録しています。

#### 工程6-16-2 埋め込みビューの検証

[ModelEditorWidget](../../ui/README.md#工程6-16-2-modeleditorwidget) の自動テストは
`tests/ui/test_model_editor.py`、`tests/ui/test_selection_highlighting.py`、
`tests/typecheck/model_editor_contract.py` にあります。standaloneでは実際のDAGで
名前を解決し、対話環境が必要なパネル操作と画素取得を置き換えて検証します。

Maya 2025.3.3、2026.3.3、2027.2 本体では、専用の環境と新規シーンで次を確認しました。

1. 原点の左右にCubeとSphereを作り、Sphereを選択したまま全体、片方ずつ、両方、制限解除の
   順に撮影します。無効な名前を混ぜた指定では直前の対象を保ちます。取得画像は実描画領域と同じ
   556×465pxで、上下の向きと背景を確認しました。非表示中の撮影は失敗します。
2. `persp` から `front`、`perspShape` と切り替え、専用ビューだけでグリッド、HUD、
   選択ハイライトを変更します。通常ビューのハイライトをまとめてOFFにしても専用ビューはONを
   維持しました。Mayaの背景、選択、UIとメニューの作成先を確認し、直前にUndoした移動を
   Redoできました。起動直後のプラグイン登録が履歴に入る場合は、登録が落ち着いてから試します。
3. テスト用の2物体を削除して表示制限のないパネルを `ctrl_shp.icon_capture.session()` に渡し、
   Cubeの透過画像を64×64pxで取得しました。撮影後のカメラと表示条件は元に戻りました。
4. 再表示で同じパネルを使い、二重の `dispose()`、親の破棄、utilのリロード、リロード後の
   2ビュー同時表示と破棄を確認しました。終了時は当初の4パネルだけが残り、専用の
   `selectionConnection` とハイライト除外登録も解放されました。

2026では両方を指定した画像と制限前の画像に一度だけSphereの輪郭付近で9画素の差が出ました。
再実行時は16画素までの差を許容し、実測差は0画素でした。3年版とも機能確認の結果保存後に
検証用プロセスが30秒以内に終了せず、検証用に起動したプロセスだけを停止しました。
クラッシュログは検出されていません。Maya自体の正常終了は確認できていません。

#### 工程6-16-3-1 開発メニューの検証

[ToolMenuBar](../../ui/README.md#工程6-16-3-1-開発メニューの共通化) の動作は
`tests/ui/test_tool_menu_bar.py`、公開型は `tests/typecheck/tool_menu_bar_contract.py`
で確認します。修飾キー3種の全組み合わせ、Meta追加時、キーボードからのメニュー要求、
親へのイベント伝播、表示切り替えの繰り返し、保存先の分離、保存失敗時の警告と再試行を検証します。
共通INIの真偽値の読み書きはホイール編集設定と共有し、画面間の通知はホイール編集だけで行います。

Maya 2025.3.3、2026.3.3、2027.2 本体で、それぞれ検証専用の設定先に切り替え、
「設定」「ヘルプ」と通常の右クリック項目があるテスト用ウィンドウで確認しました。

1. 初期値はOFFです。通常の右クリックと修飾キーが足りない操作では通常の項目だけが出ます。
   開発用アクションを登録したバーのCtrl＋Alt＋Shift＋右クリックでだけ、末尾に
   「開発メニューを表示」が現れました。
2. チェックを入れた画面では「設定」「開発」「ヘルプ」の順になり、起動済みの別画面は
   非表示を保ちました。新しく開いた画面ではチェックが復元され、開発用の項目から登録した
   処理を1回実行できました。登録が0件の画面では表示設定がONでも両方の項目が出ません。
3. 新しい画面でチェックを外すと、その後に開いた画面はOFFで、元の画面はONを維持しました。
   `_common/ui.ini` 内の既存のホイール編集設定も保たれました。
4. チェック項目にマウスの押下・解放イベントを送る場合と、何も選ばず閉じる場合を試しました。
   各年版とも、先に一時メニュー9個の解放を確認し、続いて6画面とメニューバーの破棄を確認しました。

検査結果の保存後、検証用Mayaが30秒以内に終了しなかったため、専用プロセスだけを停止しました。
3年版ともクラッシュログは検出されていません。Maya自体の正常終了は未確認です。

#### 工程6-16-3-3 撮影対象とパネル終了時の確認

Maya 2025・2026・2027で撮影対象、撮影設定、既存の照会に関する各101件が通過しました。
`tests/ui/test_node_picker.py` では候補の変換前に監視を解除しないことと、
拒否時の通知・改名への追従を確認します。`tests/ui/test_model_editor.py` では
初回のバー更新より先に閉じても標準の終了処理が定義済みになることを確認します。

Maya 2025本体で、無名の親レイアウトを使うとパネル解放後も
`cleanupModelPanelBar` が `||` で構文エラーになることを再現しました。
実機ではウィンドウとレイアウトの命名、`MCommandMessage` のエラー出力、
パネル・表示対象リストの消失とバーの更新登録の解除を併せて確認します。
具体的な操作はtools側の `docs/testing.md` に記録しています。

#### 工程6-16-4 撮影方向と完成見本の検証

Maya 2025・2026・2027の各年版で `tests/maya/ctrl_shp/test_icon_capture_source.py` と
`test_icon_capture.py` の計55件が通過しました。確認時には次の点に注意します。

- 本体とカメラの共通の親を回転し、両方に異なる非一様スケールを設定します。
  `MTransformationMatrix.asRotateMatrix()` では拡縮も残ったため、回転をクォータニオンで
  取り出してから相対行列を求めます。スケールを0にしても行列上では約1e-12が残ったため、
  特異性の判定だけに頼らず、いずれかの軸の絶対値が1e-11以下なら取得を中止します。
- 真上・真下では個別の角度の一致を要求せず、ZXYで再構成した回転行列を照合します。
  インスタンスの異なる経路、複数のカメラを持つ親、無効な指定も確認します。
- Maya本体で `ModelEditorWidget.set_objects()` による絞り込み中に別リストを接続すると、
  元のリストが破棄されました。専用リストは維持し、撮影後に同じリストの対象が元に戻ることと、
  絞り込みを解除した後も撮影できることを確認します。
- 表示リストや描画結果を代替し、成功時・失敗時のパネル、選択、DAG、Undoと
  シーンの変更状態の復帰を確認します。Maya本体での全32形状の画素比較と
  検証用プロセスの終了待ちについてはtoolsの `docs/testing.md` に記録しています。

#### 工程6-16-5-1 撮影情報の適用

Maya 2025・2026・2027の各年版で `tests/maya/ctrl_shp/` の `test_icon_capture_apply.py`、
`test_icon_capture_source.py`、`test_icon_capture_settings.py` の計102件が通過しました。

- 全32形状の通常版と変形版に同じ配布設定を適用します。読み戻した方向はZXYの回転行列で比較し、
  初期値と異なる属性だけが残ることを確認します。
- 回転した親と拡縮したjoint、変形入力を接続した本体、先頭のフォーカスと回転順の異なるカメラを
  使い、m・rad表示で適用します。距離はcm、角度は度で再現され、注視点は本体の原点に一致します。
  選択、色、描画と変形入力の接続は維持されます。
- 本体とカメラを一緒にUndo／Redoし、同じ条件の再適用で履歴が増えないことを確認します。
  異なる形状、変更する属性のロック、カメラの入力接続では双方を変更せずに中止します。

#### 工程6-16-5-2 開発環境の確認と撮影設定の保存

Maya 2025・2026・2027で、`tests/maya/ctrl_shp/` の `test_icon_capture_save.py` と
撮影条件の取得・適用・JSON検証の計116件がそれぞれ通過しました。

- 一時領域にCubeとCircleのJSON・PNGを置き、Cubeの保存後に変更されたファイルを照合します。
  同じ内容を保存してもファイルを置き換えません。方位角などを再取得したときの丸め誤差で
  構図の差分が生じないことも確認します。
- 作業ディレクトリが開発版でも、読み込んだパッケージが配布版なら更新できません。
  判定後にファイルを除いた場合や、別形状への誘導、実パスの不一致、壊れたJSONも拒否します。
  `os.replace()` の失敗を再現し、元のJSON・PNGが残り、一時ファイルが残らないことを確認します。
- 工程6-16-1-3で移行時の角度と属性の一致を確認済みです。以降は正規の編集で角度が変わるため、
  全32形状の配置、形状名、読み込みと共有用JSONの往復で撮影条件が一致することを検証します。

#### 工程6-16-5-3 生成コマンドによる非同期の再撮影

Maya 2025・2026・2027で、次の2ファイルの計26件が各年版で通過しました。

- `tests/maya/ctrl_shp/test_icon_capture_save.py` で開発環境を照合し、実行ファイルと
  生成スクリプトの絶対パス、年版、公開対象が1形状に限られることを確認します。
  未対応年版やプラグイン、実行ファイルの欠落も検証します。
- `tests/dev/maya/test_generate_ctrl_shp_icons.py` で対象だけの配置と、途中で失敗した
  場合の復元を確認します。実際に撮影して更新する確認には tools 側で用意した
  一時コピーを使い、作業リポジトリのJSON・PNGは変更しません。

### 工程6-17 Mayaの別プロセス実行

[共通API](../process.md#開発工程と検証の観点)を、Maya 2025・2026・2027で確認します。
`tests/maya/test_process.py` では実行ファイルだけを差し替え、通常のテスト中に
別の Maya を起動しません。実際の Maya の起動は以下のコマンドで個別に検証します。
複数年版を同時に起動するとメモリが不足することがあるため、1つずつ実行します。

```powershell
$mayapy = "C:/Program Files/Autodesk/Maya2025/bin/mayapy.exe"
& $mayapy -B -X utf8 scripts/test_maya_process.py
& $mayapy -B -X utf8 scripts/test_maya_process.py --gui
```

1行目の年版を変更して各年版を確認します。`--gui` では、表示ありの検証時に
一時的に Maya が開きます。合否とログの保存先はコンソールで確認できます。

- 既定のインストール先と明示した実行ファイル、プロジェクトとシーン、環境変数、設定の
  分離を確認します。親プロセスの環境、ユーザーの設定ファイルと作業中のシーンを保ちます。
- Pythonコード、ファイル、指定関数、関数オブジェクトで同期・非同期の結果を照合します。
  空白や日本語を含む引数、`sys.argv`、起動オプションと同名の関数引数、入れ子のJSON、
  戻り値が `None` の成功例、型補完、未対応の値と実行先で解決できない関数も対象にします。
- バッチ、表示するGUI、非表示のGUIを分け、必要な初期化後に実行できることを確認します。
  アイコン生成では対象形状の限定、別のインストール先への取り違え防止、画像の再現性を検証します。
- 起動失敗、例外とトレースバック、処理の時間超過、キャンセル、正常終了、結果保存後の終了待ちを
  区別します。ログと後始末を照合し、他のMayaプロセスへ影響しないことを確認します。

#### 工程6-17の検証結果

Maya 2025・2026・2027 の各年版で、専用の mayapy からバッチ処理を確認しました。
別プロセスで作ったシーンを次の処理で開き、指定したプロジェクト、引数の順序と日本語、
JSON の戻り値、標準出力・標準エラーを照合しました。例外、関数名の誤り、戻り値の型の誤り、
起動失敗、キャンセル、制限時間の超過を区別し、親の環境変数と保存したシーンが変わらないことを
確認しました。結果保存後に終了待ちだけが超過する場合と異常終了は、テスト用のプロセスで
再現しています。

3年版の GUI で、表示あり・なしの各1回、処理開始時と立方体追加後の表示状態、画像の更新、
正常終了を確認しました。別途、撮影ツールから作業コピーの `ColorCornerCube` を撮影し、
変更前と撮影条件が一致し、PNGがバイト単位で一致することを各年版で確認しました。
いずれも終了コードは0で、終了待ちの時間超過はありませんでした。

GUI を使う処理を変更するときは、次の点を個別に確認します。

- Windows の起動オプションだけでは Maya が初期化後にウィンドウを再表示することがあります。
  Maya 側でウィンドウを非表示にするとモデルパネルの更新も止まり、画像が空になりました。
  そこで専用の GUI スレッドに属する画面だけを Windows 側で隠し、表示状態を
  `IsWindowVisible`、描画更新を立方体追加前後のカラー画像で照合します。
- 個人設定を分けた新規の Maya で、終了時に起動スクリプトのチェックサム保存を求める
  ダイアログが出ると、処理済みでも終了待ちが続きます。分離した GUI だけで起動スクリプトを
  無効にし、終了前に子のシーンの変更フラグを解除します。出力を残すには、処理内で保存します。
- Maya 2025 の同一環境では、通常優先度や最低優先度の `evalDeferred` で処理を開始すると、
  従来の撮影時に 1957×1067 だったビューが 1957×1066 になり、同じ設定でも PNG が変わりました。
  時間を置いても戻らないため、`evaluateNext=True` で最初のアイドル時に実行します。
  画面寸法は環境依存です。特定の寸法を固定せず、同じ年版・表示環境で変更前後を比較します。

### 工程6-18から6-21の検証計画

以下は Maya 2025・2026・2027 での検証計画です。描画を変更する場合は
[描画ノードの回帰チェック](../../../../../native/maya/docs/testing-debugging.md#描画ノードの回帰チェック)
に沿って初回描画前の削除、連続置換、復元を確認します。
[速度比較](../../../../../native/maya/docs/testing-debugging.md#追加機能の速度比較)では
初回表示とドラッグ・再生を分け、変形版は入力の接続時・未接続時それぞれで変更前後を比べます。

#### 工程6-18 表示と編集条件

- 工程6-18-1 は `tests/maya/ctrl_shp/test_ctrl_shp_definition.py` で「その他」に Gear が属し、
  全32形状の所属と表示順が変わらないことを、`tests/ui/test_segmented_button_group.py` で
  新しい表示名でもボタンの配置と選択が保たれることを確認します。軸カラー4形状の Scale 固定表示と
  チェック欄の下の仕切り線は Editor 側で確認します。
- 工程6-18-2 は `tests/ui/test_section_group.py` と `tests/ui/test_collapsible_group.py` で
  [固定見出し](../../ui/README.md#固定見出しのグループ) と開閉用の見出しの高さ・配色、
  同じ親にあるグループの一括開閉、親を閉じて開いたときの入力保持を確認します。
  見出しのメニューは追加した操作だけを表示し、空の場合も閉じた後もメニューが残らないこと、
  入力欄の右クリックが独立していることを確認します。公開 API の型は `tests/typecheck/ui_contract.py` で検査します。
- 工程6-18-3 は Editor 側で、Draw Override の全8項目、Color の非表示分を含む6項目、
  Display の1項目をそれぞれ初期化し、範囲外の値の維持と Undo／Redo を確認します。
  親を閉じると両区画の監視も止まり、再展開で代表のカラーモードに合う行だけが接続されます。
- 工程6-18-4 は `tests/maya/ctrl_shp/test_joint_edit.py` で親 joint の列挙定義、
  本体の有無と同名属性の保護、transform 混在時の対象、ロック・入力接続・インスタンスの除外、
  初期化、ドラッグの仮反映・取消・確定、Undo／Redo を検証します。
  `tests/typecheck/ctrl_shp_contract.py` で公開 API の型を確認します。
- 工程6-18-5 は `tests/maya/ctrl_shp/test_line_conditions.py` で全32形状の通常版と変形版について、
  実ノードと設定値の辞書による判定、補助線を含む静的境界、Undo 履歴を照合します。
  `tests/typecheck/ctrl_shp_contract.py` で両方の入力形式を検査します。
  Editor 側では Color が表示タイプ Normal のときだけ入力できることを確認します。
- Guide Line は Line、CrossLine、CrossLine3Axis、ColorCrossLine3Axis の4形状だけに
  「Wide が ON かつ有効幅が正」の条件を適用し、幅 0 と正の幅で判定を確かめます。
- Offset Line は `geoOffset` と `axisOffset` の計6成分がすべて 0 でも、
  描画と同じ基準中心を親のローカル原点と比較します。非対称な Offset で中心がずれる例と、
  複数の移動が相殺して原点に戻る例で判定と描画の一致を確認します。
- 編集できない間も各値を保持し、複数選択時の監視範囲と応答時間を変更前後で比較します。
- 工程6-18-6 では `tests/maya/ctrl_shp/test_focus_range.py` と同じ3方式を Editor から実行します。
  本体の変形前の X 範囲が −1～5 のとき、`shape` で −1～5、`center` で −3～3、
  `contain` で −5～5 になることを確認します。方式の選択や個人設定の復元だけでは範囲を変更せず、
  「取得」の実行後は複数の親の変更を1回で Undo できます。

#### 工程6-18-7 総合確認

Maya 2025・2026・2027 の各年版で、`tests/maya/ctrl_shp` の945件が通過しました。
standalone で `QApplication` を作成できずスキップした17件は、Qt 専用の
`test-ui-maya2025.cmd -Target qt -Keyword "test_segmented_button_group or test_collapsible_group or test_section_group"`
を年版ごとに実行して確認しました。

- Editor では、`geoOffset` の一括設定時に親プラグの通知も拾い、監視対象の子と照合します。
  また、複数の親が本体を共有している場合でも、代表 joint の `drawStyle` を読み書きします。
- Wide と Guide Line の同時ドラッグでは仮反映中の通知順が一定でないため、操作元を途中で
  無効にすると取消が書き込みに割り込むことがあります。両方を OFF にする操作では
  確定または取消の後に無効状態を反映します。外部から編集対象の一部が無効になったときは
  ドラッグ全体を取り消します。共通の属性編集 API の変更はありません。
- 通常版 Line を1,001件登録し、選択を1件から1,000件に増やして比較しました。
  工程開始前と比べて代表変更直後の補助線の監視は本体に1件、表示タブの Joint の監視は
  親に3件増えました。代表以外の監視数は変わらず、ツールを破棄すると全件が起動前の件数に
  戻りました。操作別の計測条件と時間は tools の `docs/testing.md` に記録しています。

**初回の遅延の調査**　Maya 2025 本体で Line と Cube だけを使い、初めて Display Type を
Template に替える操作を `cProfile` で調べました。工程開始前（`9a20d5ff`）と今回（`1f65f21c`）の
両方で `attribute_edit._selections()` が連動する `overrideEnabled` を全32形状について検証し、
未使用の30形状まで `attributes._shape_class()` で解決していました。通常の繰り返しでは
`_layout()` のキャッシュが効くため、初回の所要時間を分けて比較します。

#### 工程6-18-8 初回読み込みの比較

**事前調査**　[開発工程](roadmap.md#工程6-18-8-属性編集時の初回読み込みの高速化)の決定に使った
試作の記録です。製品への反映と総合確認は未実施です。工程6-18-7時点の util
（`1f65f21c`、`1ad0c124` と同じ Python 実装）と、別ディレクトリで試した
[共通処理](../ctrl_shp.md#工程6-18-8-属性編集時の初回読み込みの高速化)を比較しました。

Maya 2025 standalone で各条件を別プロセスに分け、Editor の API 呼び出しが戻るまでの
初回1回を測りました。表の回数はその間の `attributes._shape_class()` の呼び出しです。
色は共通定義だけを使う試作、後の2行は属性名の検証とグループの遅延展開も含む試作です。

| 操作 | 現行版（ms） | 試作版（ms） | 型の解決回数（現行版 → 試作版） |
| --- | ---: | ---: | ---: |
| インデックス色を17に変更 | 346.602 | 1.967 | 31 → 1 |
| RGB の R を0.25に変更 | 402.111 | 11.424 | 31 → 1 |
| Corner Width を0.23に変更 | 327.107 | 1.722 | 27 → 1 |
| 既定値の Axis をグループ単位で初期化 | 422.146 | 0.932 | 31 → 1 |

通常版 Line と変形版 Cube を選択し、Corner Width の場合だけ後者を変形版 ColorCornerCube に
替えました。試作で残った1回は対象の Line です。Maya 本体で両形状を読み込み済みの状態から
Display Type を変更した比較（30回 → 0回）は tools の `docs/testing.md` に記録しています。

**試作での互換性確認**　全32形状の通常版・変形版で、Draw Override の8属性の定義と順序が
基底の `Shape` と一致し、通常版の編集対象となる末端名の和集合は既存の候補81件と一致しました。
Maya 2025 で64個の本体に対して Display Type と上書きを同時に変更し、ロックと入力接続が
ある2個を除き、62個で計124属性が変わりました。現行版と両試作で、変更・変更不要・除外の
内訳、グループ初期化の結果、本体がない親を含む順序と理由が一致し、Undo／Redo も確認しました。

**実装後の確認項目**

- 形状を追加したときも、共通8属性の型・範囲・既定値・列挙項目と、属性名・グループ名の
  候補一覧が実際の定義と一致することを全形状で確認します。計測前に全型を読み込まないよう、
  この照合は計測後か別プロセスで行います。
- 対象なし、未知の名前、主属性と連動属性の重複、真偽値への整数指定、範囲外の値、
  一部形状だけにある `partType` の列挙項目で、例外の種類と判定順を照合します。
- 複数形状、属性名とグループの重複指定、対象を特定できない親、親 joint、フォーカスを含め、
  結果の順序と既定値を照合します。連動先がロック中・接続中でも既に指定値なら主属性を編集でき、
  変更が必要な場合はその本体を除外することも確認します。
- Maya 2025・2026・2027 で初回と繰り返しの応答を分け、対象外の型を解決していないか確認します。
  本体を特定できず初期化の対象名を全形状から集める場合は別に記録します。

#### 工程6-19 Offset の位置合わせ

本体とフォーカスの通常版・変形版で、指定した `transform`・`joint` のワールド原点を
対象の基準空間へ逆変換し、変更後の Offset の基準平面がその点を通ることを確認します。
正側（P）は該当軸の座標、負側（N）は符号を反転した値で照合します。Circle の単独の
`offset2` や Capsule の半球の中心も対象にし、軸の向き、親の非一様スケール、
静的変換、変形入力を変えて試します。
逆変換できない場合やロック・入力接続のある属性は保護し、単独・複数のどちらでも
変更分を1回の Undo／Redo で戻せることを確認します。

#### 工程6-20 透明度の比較

`.transparency` の廃止は未決定です。第一候補の `.overrideColorA` が有効になる条件を
Maya 標準の `nurbsCurve`・`nurbsSurface` で調べます。Cube の通常版・変形版で現行方式と
表示・機能・性能を比較します。上書きの ON／OFF、インデックス色と RGB、親の上書き、
選択、Template／Reference、Line／Fill を切り替え、完全透明からの再表示や入力接続、
再生中の更新も確認します。性能は大量表示時の不透明・半透明を同条件で比較します。
問題があれば対策を検証し、解決が難しければ現行方式を維持します。
採用した場合は軸カラーを含む全32形状の両版で再検証します。既存シーンの移行は対象外です。

#### 工程6-21 設定のコピーと貼り付け

- [汎用メニュー](../../ui/README.md#工程6-18から6-21の共通部品の計画)は、指定範囲の
  チェックを連続で変更でき、通常のコマンド実行時は閉じることを確認します。
- Editor が OS のクリップボードで受け渡す、形式識別子と版を含む JSON を UI なしで
  読み書きし、不正なデータや未対応の版ではシーンが変わらないことを確認します。
- API で指定した範囲に限り、属性の型と本体・フォーカスの役割を照合し、enum は項目名で
  対応付けます。貼り付け先にない項目は飛ばし、ロック・既存入力・追加属性を保護します。
  複数対象への貼り付けも1回の Undo／Redo で復元できることを確認します。
- 変形入力の接続は既定で対象外とし、貼り付け先の配線を維持します。含める場合は、
  コピー元と同じネームスペースの接続元だけを貼り付け先のネームスペースに読み替えます。
  ルートと入れ子も試し、外部の接続元は維持します。
  候補が複数ある場合や解決できない場合は警告して該当接続を飛ばし、コピー元のノードを
  代わりに接続しないこと、循環を作る接続を防ぐことを確認します。

### DAG traversal変更時の検証

DAG traversalは共通の`DAG`基底実装と、公開APIのoverloadを同時に変更する可能性が
あります。変更時は少なくとも次を確認します。

```powershell
.\scripts\test-pytest-maya2025.cmd `
    tests\maya\node\operator\node\dag\test_traversal.py
```

- Maya上の列挙順、具体型解決、`ModifierManager`共有、instancing、実行済みscene状態は
  `test_traversal.py`で固定します。
- filter追加・変更では、filter対象外nodeを探索経路として残すかを明示的に検証します。
- `until`などで戻り値がoptionalになる場合は、境界発見と結果filteringを分離し、
  空tupleと`None`の意味を混同しないtestを追加します。
- 引数や戻り値型を変更した場合は`tests/typecheck/node_operator_contract.py`も更新し、
  `.\scripts\typecheck-maya2025.cmd`を実行します。
- `DAG`基底の共有実装を変更した場合は、targeted pytestとPyrightに加えてfull pytestを
  実行します。

`.\scripts\test-pytest-maya2025.cmd`では、上記のMaya実行テストと開発用generator
テストをまとめて実行します。最終確認は`.\scripts\verify.cmd`から実行します。

## MtoA 由来の warning

`tests/maya/attr/test_query.py` では、`aiAreaLight` の attribute 情報を検証するため
`mtoa` plugin を読み込みます。

Maya 2025 付属の MtoA は、読み込み時に正規表現文字列の
`invalid escape sequence` と、Python の旧 import API である
`find_module()` / `find_loader()` / `load_module()` の
`DeprecationWarning` を出力します。

これらは `bd_util` ではなく MtoA 内部から発生するため、MtoA を読み込む
`test_get_attribute_infos_handles_attrs_without_open_maya_plug` だけに
`pytest.mark.filterwarnings` を指定して抑制します。

`pytest.ini` で `DeprecationWarning` 全体を無効化すると、`bd_util` 自身の
非推奨 API を見落とす可能性があるため、外部 package 由来と確認できた warning
だけを test 単位で抑制します。

Maya / MtoA の更新により警告が解消された場合は、この filter の削除を検討します。

## pytest 化の方針

pytest 側では、ログ出力ではなく assert で仕様を固定します。

特に次のような挙動は pytest に向いています。

- `Nodes` が公開 node API の入口になり、内部 accessor が同じ `ModifierManager` を共有する。
- `bd_nodes.existing` の自動判定と型別アクセスが、実際の Maya nodeType を正しく解決する。
- `NodeCreator` と生成 stub が、公開する node 名と具体的な戻り値型を維持する。
- alias が同じ `PlugOperator` instance を返す。
- child plug access が正しい plug 名を指す。
- `set()` / `set_direct()` / `get()` の結果が一致する。
- 値操作methodが対応するplug型だけに存在し、未対応型と共通基底には存在しない。
- `round()`がPythonと同じ偶数丸め、正負の`ndigits`、unit型の公開単位、
  compound専用値型、ModifierManagerのundo / redoを維持する。
- typed dataのdefault値が現在値だけでなく`MFnTypedAttribute.default`にも保持され、
  空文字列などのfalseyな値も失われない。
- wrong count などの error が期待通り発生する。
- DAG の親子操作が undo / redo に対応し、循環する親子関係を作らない。
- `TransformMatrix`とmatrix plugが同じ行列値を扱い、分解値の具体型と単位が
  対応するplugの`get()`と一致する。
- `ModifierManager` の undo / redo が期待通り動作する。
- `lookup_attr_cls()` が新しい型を解決できる。
- generator の生成結果と `.pyi` stub が実装と一致する。

### MPxCommand fixtureの登録寿命

`tests/maya/mpx_cmd`の正式`bdUtilCommands`はsession fixtureで登録寿命を共有します。
round・姿勢維持・子補償の各moduleでは既存の`flushUndo()`を行い、解除はsession末へまとめます。
`test_command.py`の5種類の検証用pluginはmoduleのlazy loaderで初回要求時だけ読み込み、
module末にUndo履歴を解放して、要求と逆順に解除します。
各testで使用していた`new_scene`、各fixtureの`flushUndo()`、parametrizeと全assertは維持します。
sampleの遅延読込・解除、move・scale・clipの既存fixture、登録・再読込自体の検証は統合しません。

この整理は、Maya 2027で全assert成功後に観測したプロセス終了異常の切り分けです。
短い128件に加え、この構成でのMaya 2027統一検証も終了コード0で完了しました。
fullは19,080件成功・2,366件skipで、native・UI・差分確認まで正常終了を確認しています。
終了異常の原因を完全に特定したものではありません。

## _test の扱い

`bakedanuki/bakedanuki-util/python/bd_util/_test` は速度計測や手元確認用です。

一般的な仕様固定は pytest に移し、ベンチマークや Maya console からの確認は `_test` に残します。

代表例:

```python
import bd_util._test.maya.node.operator.node.process_speed as ps

ps.main()
ps.main(accurate=True, repeat_count=3)
```

`accurate=True` の場合は median / min / max を出すため、通常計測より時間がかかります。

PyMEL の比較ベンチマークは、現在の Maya バージョン用キャッシュが PyMEL に含まれる場合のみ実行します。未対応の Maya バージョンでは PyMEL の計測だけをスキップし、その他の比較は継続します。

## KeyframeManagerの引き継ぎ時点の検証

2026-09-14、`dc4fa1ee`（レイヤー対応後の性能測定と高速化）までの実装で、
次を確認済みです。利用者によるMaya上での動作確認とcommit / pushも完了しています。
この記録は過去の検証結果で、新しい実装変更の最終検証を代替するものではありません。

| 確認内容 | 結果 |
| --- | --- |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各1,542件成功 |
| `scripts/verify.cmd` | 成功。Black、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 3,912件成功、130件skip |
| `_keyframe_target.py`・`benchmark_keyframe_data.py`を明示した型チェック | 3 versionともerror / warningなし |
| 詳細データbenchmarkの最終smoke | 3 versionでTA / TL / TU、weighted / nonweighted、直接接続・ベース・加算・Overrideの取得・復元・JSONを確認 |

関連pytestの実行範囲です。Maya 2026 / 2027も同じ引数を対応versionのscriptへ渡します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\attr tests\maya\mpx_cmd tests\maya\node\operator\node\dg\test_anim_layer.py -q --tb=short
```

## 範囲内キーの接線変更の検証

`set_tangents()`は、既存`set_tangent()`の単一時刻と同じ対象選択・編集履歴を使用し、
次の契約を検証します。

- 両端包含、片側省略、全キー、負時刻・subframe、範囲端にキーがない場合もキーを挿入しないこと。
- `tangent_type`によるin / out共通指定、個別側の上書き、片側だけの変更、
  全指定省略・カーブなし・該当キーなしのno-op。単数版の接線引数がkeyword専用であること。
- 値・時刻・breakdown・tangent / weight lock・weighted・infinityと範囲外キーを維持すること。
  type変更による接線XYの再計算と、lockしたキーの片側変更はMaya標準動作に従うこと。
- 予約時のUI時間単位、同一batchで先行予約したキー、予約後の再接続・改名を初回実行時に解決すること。
- 既定ベース・明示layer・明示TA / TL / TUカーブ、通常の上流チャンネル、lock / referenceの拒否。
- 反復Undo / Redo、MPxCommandのMaya標準履歴、同一batchの途中失敗時rollback。
- 逆転範囲・非有限時刻・未対応tangent typeを予約時に拒否し、部分予約を残さないこと。
- 属性・layer・明示カーブの3入口から引数と`None`の戻り値をIDE補完で追えること。

開発中の局所確認には、`test_keyframe.py` / `test_keyframe_undo.py` /
`test_keyframe_target.py` / `test_curve_keyframe.py`とMPxCommand testを使用します。

2026-09-20、範囲接線変更追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各3,377件成功、プロセス正常終了 |
| 変更実装と型・補完contractの明示Pyright | Maya 2025でエラー・警告0件 |
| 3 versionの型・補完contract | Maya 2025 / 2026 / 2027ですべてエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,473ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 6,765件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

範囲接線変更の利用者によるMaya画面上での確認とcommit / pushも完了し、
`3509264f`へ反映されています。

## node・複数nodeの接線変更の検証

`test_node_keyframe_tangent.py`では、`node.keyframes.set_tangents()`と
`bd_nodes.keyframes.set_tangents([...])`の次の契約を検証します。

- keyable属性の自動収集、明示属性、既存カーブ・既存キーだけの変更と静的属性のno-op。
- 通常の接線指定を連続属性だけへ適用し、離散属性は既定で維持すること。
  `discrete_tangent_type`を明示するとin / out両側を同じtypeへ変更すること。
- 複数nodeでは属性が存在するnodeだけへ適用し、全nodeにない名前、重複・空node列を拒否すること。
- root / 明示layer、lock / reference / 未所属・未対応接続の検査、全対象のUndo / Redo・rollback。
- 両端包含、片側省略、全キー、負時刻・subframe、予約時のUI時間単位と作成待ちnode / layer。
- `NodeKeyframeManager` / `NodesKeyframeManager`の公開引数と戻り値をIDE補完で追えること。

## キー単位のtangent / weight lock変更の検証

`test_keyframe_lock.py`と`test_node_keyframe_lock.py`では、属性・明示カーブ・node・複数nodeの
`set_tangent_lock()` / `set_tangent_locks()`について次の契約を検証します。

- 単一キー、両端包含、片側省略、全キー、負時刻・subframeと、境界キーを追加しないこと。
- `tangents_locked` / `weights_locked`の個別指定、`None`による維持、両方省略・カーブなし・
  該当キーなしのno-opと、bool以外・逆転範囲・非有限時刻の予約時拒否。
- 接線type・接線XY、値・時刻・breakdown・weighted・infinityと範囲外キーを維持すること。
  nonweightedカーブでもweight lockを保存し、weighted設定を変更しないこと。
- 既定ベース・明示layer・明示TA / TL / TUカーブ、通常の上流チャンネルと作成待ち明示カーブ。
- node・複数nodeのkeyable / channelBox・明示属性、連続・離散属性、既存カーブだけの変更、
  missing・重複・空node列、lock / reference / layer所属と全対象の事前検証。
- 反復Undo / Redo、MPxCommandのMaya標準履歴、同一batchの途中失敗時rollback。
- 属性・layer・明示カーブ・node・複数nodeの公開引数と`None`の戻り値をIDE補完で追えること。

Maya 2025の実挙動確認では、`MFnAnimCurve.setTangentsLocked()` /
`setWeightsLocked()`が接線type・XYやweightedを変更しないこと、nonweightedでもweight lockが
保存されることを確認しています。また、これらのsetterへ渡した`MAnimCurveChange`だけでは
Undo時にlockが戻らないことを確認したため、実装はanimCurveの`keyTanLocked` /
`keyWeightLocked`配列plugを`MDGModifier`で編集します。

開発中の局所確認には次を使用します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\attr\test_keyframe_lock.py tests\maya\node\operator\node\test_node_keyframe_lock.py tests\maya\mpx_cmd\test_command.py -q --tb=short
```

## node・複数nodeのweighted変更の検証

`test_node_keyframe_weighted.py`では、`node.keyframes.set_weighted()`と
`bd_nodes.keyframes.set_weighted([...])`について次の契約を検証します。

- TA / TL / TUの既存カーブ、連続・離散属性、0キーカーブと同値設定を扱い、静的属性へ
  カーブを作成しないこと。同じbatchで先に作成したカーブは実行時に認識すること。
- keyable / channelBox・明示属性、複数nodeの属性名のunion、unitConversionを含む上流探索、
  rootと明示layerを`set_tangents()`と同じ規則で選択すること。
- missing・空／重複node列、bool以外のoption、plug・curve・node・layerのlock / reference、
  layer未所属・共有カーブを拒否し、全対象を変更前に検証すること。
- Maya標準のweighted変換、接線type等の保持、反復Undo / Redoで失われたweightまで復元すること。
  後続処理の失敗時に同じbatch全体をrollbackすること。
- `NodeKeyframeManager` / `NodesKeyframeManager`の引数と`None`戻り値をIDE補完で追えること。

Maya 2025の実挙動確認では、`MFnAnimCurve.setIsWeighted()`がキー時刻・値、全接線type、
tangent / weight lock、breakdown、pre / post infinityを維持することを確認しています。
nonweightedからweightedへの変換は密な評価値を維持し、weightedからnonweightedへの変換は
接線方向を保ってweightを正規化するため、任意weightの形状は変わり得ます。Falseへ変更後に
Trueへ戻しても元のweightは復元されません。`MAnimCurveChange`のUndoは元のweightと形状を
正確に復元します。`weightedTangents` plugの`MDGModifier`編集では復元できないため使用しません。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\node\test_node_keyframe_weighted.py tests\maya\node\operator\attr\test_keyframe_data.py -q --tb=short
```

## node・複数nodeのEuler filterの検証

`test_node_keyframe_euler.py`では、`node.keyframes.euler_filter()`と
`bd_nodes.keyframes.euler_filter([...])`について次の契約を検証します。

- 6種類の`rotateOrder`で、各キーの姿勢を維持しながら直前のfilter済みキーに近いEuler角へ
  変換すること。範囲内の先頭キーをanchorとして維持すること。
- 両端包含範囲、範囲外キー、3軸で異なる範囲外index、境界キーを作成しないこと、
  カーブなし・範囲内キーなしのno-op。
- 3軸カーブの欠落、範囲内キー時刻の不一致、接続された`rotateOrder`、lockされたカーブ、
  非Transform nodeを編集前に拒否すること。
- ベースと明示layerを分離し、同じbatchで先に作成した3軸カーブを実行時に認識すること。
- キー時刻・tangent type、weighted、breakdown、tangent / weight lock、infinityを維持すること。
- 複数nodeの全対象事前検証、反復Undo / Redo、後続失敗時のrollback。
- `NodeKeyframeManager` / `NodesKeyframeManager`の範囲引数と`None`戻り値をIDE補完で追えること。

開発中の局所確認には次を使用します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\node\test_node_keyframe_euler.py -q --tb=short
```

## node・複数nodeのキー削減の検証

`test_node_keyframe_reduce.py`では、`node.keyframes.reduce_keys()`と
`bd_nodes.keyframes.reduce_keys([...])`について次の契約を検証します。

- keyable / channelBox・明示属性、TA / TL / TU、両端包含範囲、境界を追加しないこと、
  カーブなし・対象キー不足のno-op。
- breakdownの既定保持、plug単位と同じ削減コア、反復Undo / Redo。
- unitConversionを含む上流探索、rootと明示layerの分離、複数nodeの属性名のunion。
- 同じbatchで先に予約したnodeベイク結果を実行時に認識して削減すること。
- lockされた後半カーブと、後半カーブの削減計画失敗で前半カーブを変更しないこと。
  後続処理の失敗では適用済みの全カーブをrollbackすること。
- tolerance・範囲・bool option、空／重複node列の検証と、公開引数・`None`戻り値の型補完。

削減アルゴリズム、接線・weighted・infinity、公開単位、step系、誤差上界の詳細は
`test_keyframe_reduce.py`で引き続き共通検証します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\attr\test_keyframe_reduce.py tests\maya\node\operator\node\test_node_keyframe_reduce.py -q --tb=short
```

## node・複数nodeのキー削除の検証

`test_node_keyframe_delete.py`では、`node.keyframes.delete_keys()`と
`bd_nodes.keyframes.delete_keys([...])`について次の契約を検証します。

- keyable / channelBox・明示属性、両端包含・片側省略・単一時刻・全キー・負時刻・subframeと、
  予約時のUI時間単位の捕捉。
- 境界やカーブを作成せず、対象キーなしはno-op、全キー削除後も空カーブを残すこと。
- NodeOperator / MObject / node名の混在、複数nodeの属性名のunion、空・重複node列の拒否。
- unitConversionを含む上流探索、rootと明示layerの分離。
- 同じbatchで先に予約したnodeベイク・AnimationClip復元結果を実行時に認識して削除すること。
- lockされた後半カーブと、後半カーブの削除計画失敗で前半カーブを変更しないこと。
  後続処理の失敗では適用済みの全カーブをrollbackすること。
- 反復Undo / Redoと、`NodeKeyframeManager` / `NodesKeyframeManager`の引数・`None`戻り値を
  IDE補完で追えること。

plug・明示カーブ単位の既存削除経路も共通コアへ揃えたため、チャンネル選択、layer、
lock / reference、空カーブの回帰は既存テストと合わせて確認します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\node\test_node_keyframe_delete.py -q --tb=short
```

2026-09-24、追加時の自動検証と利用者確認は次のとおりです。
この記録は新しい変更の検証を代替しません。

| 確認内容 | 結果 |
| --- | --- |
| node / nodesキー削除の専用pytest | 13件成功 |
| キー削除関連の回帰pytest | 874件成功 |
| `scripts/verify.cmd` | 成功 |
| Black | 4,488ファイル確認、変更不要 |
| Maya 2025 / 2026 / 2027 Pyright contract | 各versionともerror・warningなし |
| Maya 2025 full pytest | 7,010件成功、632件skip |
| Maya 2025 / 2026 / 2027 Qt / UI互換性テスト | 各version 726件成功 |
| Maya 2025 / 2026 / 2027 Maya UIテスト | 各version 244件成功 |
| `git diff --check` | 成功 |
| 利用者確認 | Maya上の動作確認と`c529be15`へのpush完了 |

通常の`verify.cmd`の範囲どおり、Maya 2026 / 2027のfull pytestは実行していません。

## 小数フレームキーの整数化の検証

`test_keyframe_snap_subframe.py`、`test_keyframe_snap_error.py`、
`test_node_keyframe_snap_subframe.py`、`test_anim_layer_member_keyframes.py`では、
`snap_subframe_keys()`の次の契約を確認します。

- TA / TL / TUの元カーブを移動先の整数時刻で評価し、その値を挿入してから元の小数キーを
  削除すること。予約中はsceneを変更せず、反復Undo / Redoで元の詳細状態へ戻ること。
- 両端包含・片側省略・範囲外のキー、正負の0.5フレーム、整数キーと対象なしのno-op。
  予約時のUI時間単位を実行時の変更から独立して保持すること。
- breakdownの既定保持と、明示した場合のbreakdown flagの引継ぎ。
  既存キーとの衝突・複数キーの同時刻着地を自動統合せず中止すること。
- 既定では形状変化を許容し、`max_deviation`指定時だけ上限超過を全件中止すること。
  十分大きい上限では成功すること。`stepNext`でも移動先の採取値と離散接線を維持すること。
- node / nodesの属性選択、NodeOperator / MObject / node名の混在、属性名のunion、
  channelBox・離散属性・上流探索・rootと明示layerの分離・共有カーブの重複排除。
- 同じmanagerへ先に予約したベイクで作成されるカーブの実行時解決、後半対象のlock・
  衝突・誤差上限による一括停止、適用途中と後続処理失敗時のrollback。
- 不正な範囲・bool・誤差指定と、plug・明示カーブ・node・nodesの`None`戻り値の型補完。
- `max_deviation`の曲線全域の誤差上界、外挿・cycleの保守的判定、
  非root layerの直接所属のみを対象にした処理とrootの拒否。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\operator\attr\test_keyframe_snap_subframe.py tests\maya\node\operator\attr\test_keyframe_snap_error.py tests\maya\node\operator\node\test_node_keyframe_snap_subframe.py tests\maya\node\operator\node\dg\test_anim_layer_member_keyframes.py -q --tb=short
```

## Keyframe関連の開発完了時点の検証

2026-09-29、`snap_subframe_keys()`までの実装（`e72b9fae`）について、
利用者によるMaya上の動作確認とpushが完了しています。
実装時の`QT_QPA_PLATFORM=offscreen`での`verify.cmd`は成功し、
Black、3 versionのPyright contract、Maya 2025 full pytest、
Maya 2025 / 2026 / 2027のUI互換性テスト、`git diff --check`を通過しました。
Maya 2025 full pytestは7,406件成功・763件skipです。
この履歴は新しい変更の最終検証を代替しません。

## plug入力ベイクの検証

`test_keyframe_bake.py`では、`KeyframeManager.bake()`の次の契約を検証します。

- 呼び出し時の再生範囲、明示範囲、終了端を含むsample間隔、負時刻・subframe、静的入力。
  予約後のFPS変更では物理時刻を維持し、値は初回実行時のsceneから取得すること。
- TA / TL / TU、連続値の既定auto / auto、bool・enum・整数系の既定step / step、
  連続用の共通・個別接線指定と離散用`discrete_tangent_type`、constant infinity、nonweightedへの全置換。
  連続・離散の全生成キーでtangent lockが有効、weight lockが無効であり、同じbatchの
  `set_tangent_locks(tangents_locked=False)`で明示的にBreak Tangentsへ変更できること。
  既存カーブの範囲外キー・設定を削除し、直接の非共有カーブは再利用すること。
- constraint・expression等の上流nodeを残して対象入力だけを切断すること。
  親compound接続の非対象子、共有カーブの別出力先、ベース以外のlayerを維持すること。
- layer未指定ではrootの生入力、`anim_layer()`では指定layerの生入力をベイクし、
  既存layerの合成効果を二重に加えないこと。
- target plug / node、接続元node、layerのlockとreference、不正引数、TT、非有限サンプルの拒否。
  10,000,001点の上限、対象なしではなく静的カーブを作ること。
- query時に予約を実行しないこと、同じbatchの先行変更、反復Undo / Redo、
  接続変更後・後続処理・適用後検査の失敗時rollback、現在時刻と選択の維持。

専用MPxCommand fixtureはMaya標準Undo / Redoとcommand失敗時の接続・カーブ復元を検証します。
型・補完contractは属性経由の引数・戻り値と、明示カーブへ`bake()`を公開しないことを確認します。
各時刻を順に進めるsimulationやcacheの検証は初期版に含めません。

```powershell
.\scripts\test-pytest-maya2025.cmd tests/maya/node/operator/attr/test_keyframe_bake.py
.\scripts\test-pytest-maya2025.cmd tests/maya/mpx_cmd/test_command.py -k bake
```

## node入力ベイクの検証

`test_node_keyframe_bake.py`では、`node.keyframes.bake()`の次の契約を検証します。

- keyable属性の自動収集、channelBox属性の任意追加、非keyable明示属性、compound展開、重複排除。
- `include_static=True`の既定動作による静的カーブ作成と、`False`による生入力の
  アニメーション判定。明示属性にも同じ静的値規則を適用し、対象0件をエラーにすること。
- 自動収集での未対応・lock属性と指定layer未所属属性の除外、明示時のmissing・未対応・
  lock・未所属の拒否。node / layer / 接続元のlock・reference検査。
- 全属性のsamplingが最初の接続変更より前に完了すること。同じ親compound接続を複数leafが
  共有しても1回だけ切断し、対象外の兄弟を維持すること。
- 既存nodeと同じDG modifierで作成待ちのDG node、ベース・指定layer、Undo / Redo、
  複数対象の途中失敗時rollback、適用後の全サンプル値検査。
- 開始・終了・sample間隔、bool option、属性列・接線の入力検証と、IDE補完で追える
  `NodeKeyframeManager`の引数・戻り値型。

専用MPxCommand fixtureのベイク経路も`node.keyframes.bake(attributes=["tx"])`を使用し、
Maya標準Undo / Redoとcommand失敗時rollbackを検証します。plug単位の既存テストは同じ
複数対象内部処理を1対象で通し、従来の接続分割・layer・静的入力の契約を回帰確認します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests/maya/node/operator/node/test_node_keyframe_bake.py
.\scripts\test-pytest-maya2026.cmd tests/maya/node/operator/node/test_node_keyframe_bake.py
.\scripts\test-pytest-maya2027.cmd tests/maya/node/operator/node/test_node_keyframe_bake.py
.\scripts\test-pytest-maya2025.cmd tests/maya/mpx_cmd/test_command.py -k bake
```

`test_nodes_keyframe_bake.py`では、`bd_nodes.keyframes.bake([...])`の次の契約を検証します。

- NodeOperator / MObject / node名の複数指定、重複nodeと空の入力列の拒否。
- 明示属性名を存在するnodeだけへ適用し、全nodeで見つからない名前、既存の未対応・lock属性を
  操作全体のエラーにすること。自動収集では対象0件のnodeをスキップすること。
- 上流・下流nodeを逆順で指定しても、全nodeのsamplingを接続変更より前に完了すること。
- 共通layer、作成待ちnode / layer、1回のUndo / Redo、後半nodeの検査失敗時の全体rollback。
- 共通・個別・離散用の接線指定、`フレーム数 × 対象leaf数`による総サンプル数上限と、
  `NodesKeyframeManager`の型・補完契約。

```powershell
.\scripts\test-pytest-maya2025.cmd tests/maya/node/operator/node/test_nodes_keyframe_bake.py
.\scripts\test-pytest-maya2026.cmd tests/maya/node/operator/node/test_nodes_keyframe_bake.py
.\scripts\test-pytest-maya2027.cmd tests/maya/node/operator/node/test_nodes_keyframe_bake.py
```

2026-09-20の複数node版実装時点で、plug版31件・node版21件・複数node版21件・
MPxCommand 2件を合わせた関連75件がMaya 2025 / 2026 / 2027ですべて成功しています。
`_keyframes.py` / `_keyframe_bake.py`の明示Pyrightと型・補完contractは3 versionで
error / warningなしです。`QT_QPA_PLATFORM=offscreen`で実行した`verify.cmd`も成功し、
Maya 2025 full pytestは6,722件成功・632件skip、UI互換性は各versionで
Qt/UI 726件・Maya UI 244件成功しました。Blackは4,473ファイル、差分検査も成功しています。

## キーフレーム移動の検証

2026-09-15に`move_frame()` / `move_frames()`と専用の`test_keyframe_move.py`を追加しました。
以下は移動実装の検証範囲であり、上の引き継ぎ時点の成功件数には含まれません。

- 単一・範囲・全体の相対移動と開始/終了基準の絶対移動、正負の移動、subframe、範囲端、
  FPS変更、対象なし・移動量0、不正入力、移動先の対象外キーの置換。
- `insert_missing`の既定False、明示境界だけの補完、同時刻境界の重複排除、
  実在キーのない区間、infinity領域での値取得、挿入から移動までの履歴。
- 複数キーが互いの元時刻へ移る場合と、移動対象外のキーをまたぐ場合。
  処理順による一時的な重複と、最終結果の重複を区別し、元キーが余分に残らないこと。
- 値・接線type / XY / lock・breakdown・weighted・infinityについて仕様で定めた保持や再計算、
  移動対象外のキーと隣接区間の評価。TA / TL / TU / TT、weightedの有無、auto・fixed・step系を含める。
- 直接接続・対応済みの上流チャンネル・ベース・加算・Override・明示カーブ指定の対象一致。
  非対象のlayer・軸・weightと接続を保持し、予約後の対象変更、lock / referenceを検査すること。
- 同一batchの先行キー設定からの移動、保留中query、反復Undo / Redo、
  移動途中・後続処理の失敗時rollback、MPxCommandからの履歴と型・IDE補完。

`test_keyframe_target.py`と`test_curve_keyframe.py`の共通編集パラメーターにも移動を登録し、
上流チャンネル・指定layer・既定ベース・明示カーブのlock / reference等を検査します。
`tests/maya/mpx_cmd/test_command.py`はMaya標準Undo / Redoとcommand失敗時の復元、
`tests/typecheck/node_operator_contract.py`は3入口の引数・戻り値・排他指定を検査します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests/maya/node/operator/attr tests/maya/mpx_cmd tests/maya/node/operator/node/dg/test_anim_layer.py -q --tb=short
```

Maya 2026 / 2027でも同じ範囲を実行し、最終検証は`scripts/verify.cmd`を使用します。

2026-09-15、移動実装追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| 移動専用pytest | Maya 2025で261件成功。下記の関連・全体テストにも含む |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2026 / 2027で各1,861件成功、プロセス正常終了。Maya 2025は下記のfull pytestで同じ範囲を確認 |
| `scripts/verify.cmd` | 成功。Black、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 4,413件成功、632件skip。Qt/UIの対象は専用ランナーでも別途実行 |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

通常実行は既存のクリップボードテスト1件で停止したため、
`QT_QPA_PLATFORM=offscreen`をプロセス環境に設定して`verify.cmd`全体を再実行し、成功しました。
テストの除外やUI実装の変更はしていません。
その後、移動APIは利用者によるMaya画面上での動作確認とpushまで完了しました（`218751db`）。

## キーフレーム移動の補間の検証

`test_keyframe_move_interpolation.py`では、`move_frames()`の補間による移動量の重み付けを検証します。

- 移動前の時刻によるlinear / smoothstep、相対移動と元範囲を基準にした開始・終了合わせ、
  片側補間・片側省略・幅0の元範囲、負の時刻・subframe、実在キーのない元範囲。
- 影響度0の端点を含む対象キー同士の衝突・順序逆転の拒否、対象外キーへの上書きと追い越し。
  欠けた補間端点を仮キーとしては扱わず、明示挿入したときだけ固定点として検査すること。
- TA / TL / TU / TT、weightedの有無、fixed・auto・linear・step系、値・接線・lock・breakdown・
  infinityの保持。短いweighted接線とnonweightedの生XY、再挿入で再現できないTT接線のrollback。
- 最大4境界の挿入とinfinityの事前評価、影響度0のキーを移動・再挿入しないこと。
  移動量0では挿入しないこと、キーだけへの重み付けで自動サンプリングをしないこと。
- 対象なし・空カーブ・不正引数、予約時のFPS捕捉、no-opでもmanager・write検査を通すこと。
  保留中作成・先行編集とqueryの非実行、再接続・改名、反復Undo / Redo。
- 境界挿入後・時刻変更後・削除後・再挿入後の失敗で同一batch全体をrollbackすること。

共通の`test_keyframe_target.py` / `test_curve_keyframe.py`でも`move_frames()`へ補間を指定し、
チャンネル・既定ベース・指定layer・明示カーブ・lock / referenceを検証します。
MPxCommand fixtureには補間移動と境界挿入の組み合わせを追加し、Maya標準Undo / Redoと
command失敗時rollbackを検証します。型contractは3種類の配置方法と補間引数を検査します。
影響度計算とキー復元を共有するため、通常移動・時間拡縮・値編集も回帰テストに含めます。

関連pytestの範囲と最終検証方法は通常移動・時間拡縮と同じです。
その後、補間移動も利用者によるMaya画面上の動作確認・pushまで完了しました（`9a63af85`）。

2026-09-18、補間移動追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| 補間移動の専用pytest | 182件。下記の関連・全体テストにも含む |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2026 / 2027で各3,021件成功、プロセス正常終了。Maya 2025は下記のfull pytestで同じ範囲を確認 |
| 変更実装5ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,457ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 5,995件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

Maya 2027では、移動の検証用MPxCommandをパラメーターごとに登録・解除する構成で、
全テスト成功後のプロセス終了時に異常終了（`-1073740940`）が再現しました。
push済みコミットと一時フォルダーで比較し、現在の実装と従来のテストでは正常終了することを確認しました。
検証用commandへ補間の切り替えを追加し、module内では登録を共有する構成に整理しています。
シーン初期化は各テストで維持し、同じ57件のMPxCommandテストと3,021件の関連テストで
正常終了を確認しました。テストの除外や終了コードの無視はしていません。

## node・複数nodeのキーフレーム移動の検証

`test_node_keyframe_move.py`では、`node.keyframes.move_frames()`と
`bd_nodes.keyframes.move_frames([...])`について次の契約を検証します。

- 片側省略の`to_start` / `to_end`が全対象の主区間キーを共通基準にし、
  チャンネル間の時刻差を維持すること。明示境界、属性名のunion、
  NodeOperator / MObject / node名の混在も含めること。
- 既存カーブだけへの明示境界補完、補完した主区間境界の絶対基準、
  補間区間だけのキーと基準候補なし、移動量0、カーブなしの扱い。
- keyable / channelBox、離散属性、unitConversionの上流探索、rootと明示layer、
  変換後に分岐して同じカーブへ到達する対象の重複排除。
- 同じmanagerで先に予約したベイク・AnimationClip復元結果の実行時解決、
  予約時UI時間単位捕捉と保留中queryの非実行。
- 後半カーブのlock・計画失敗・順序逆転で前半を変更しないこと。
  適用途中と後続処理の失敗で全カーブをrollbackし、反復Undo / Redoができること。
- `test_command.py`でMaya標準Undo / Redoとcommand失敗時rollback、
  `node_operator_contract.py`で公開引数・排他指定・`None`戻り値の型補完。

plug・明示カーブ単位の移動、境界挿入、接線・weighted・breakdown等の詳細保持は
`test_keyframe_move.py` / `test_keyframe_move_interpolation.py`を回帰テストに含めます。
最終確認には`scripts/verify.cmd`を使用します。

## node・複数nodeのキーフレーム時間拡縮の検証

`test_node_keyframe_scale.py`では、`node.keyframes.scale_frames()`と
`bd_nodes.keyframes.scale_frames([...])`について次の契約を検証します。

- 省略した元境界を全カーブの主区間から共通に求めること。倍率・長さ・両端合わせ・
  片側配置・共通ピボット、明示境界、0幅の扱いと反復Undo / Redo。
- 属性名のunionとNodeOperator / MObject / node名、両端包含範囲、境界補完、
  `replace_range` / `merge`、補間区間だけのカーブと基準候補なし、恒等変換。
- keyable / channelBox、離散属性、unitConversionの上流探索、rootと明示layer、
  分岐して共有するカーブの重複排除。
- 先に予約したベイク・AnimationClip復元結果の実行時解決、予約時UI時間単位捕捉、
  保留中queryの非実行とカーブなし・空カーブのno-op。
- 後半カーブのlock・対象キー同士の衝突で前半を変更しないこと。適用途中と
  後続処理の失敗で全カーブをrollbackすること。
- `test_command.py`でMaya標準Undo / Redoとcommand失敗時rollback、
  `node_operator_contract.py`で全配置形式・排他指定・`None`戻り値の型補完。

値・接線・weighted・lock・breakdown・infinity等の詳細保持は、plug版の
`test_keyframe_scale.py` / `test_keyframe_scale_interpolation.py` /
`test_keyframe_scale_pivot.py`を回帰テストに含めます。最終確認には
`scripts/verify.cmd`を使用します。

## キーフレーム時間拡縮の検証

`test_keyframe_scale.py`では、`scale_frames()`の時間拡縮と配置先の置換を検証します。

- 倍率・長さ・両端合わせ、相対配置・開始/終了合わせ、明示境界と実在キーの違い、
  片側省略・全体・単一キー、負の時刻・subframe、元区間と配置先の重なり。
- 既定の`replace_range`と`merge`、欠けた境界も含めた配置先区間の置換、対象外fixedキーの保持。
- TA / TL / TU / TT、weighted / nonweighted、14種類の接線、値・lock・breakdown・infinity、
  密なサンプルでの形状照合と`fast` / `slow`のMaya標準拡縮との照合。
- 短いweighted接線が下限補正されないこと、TTで再現できない接線のrollback。
  境界挿入前の値評価、区間外のinfinity補完、挿入を伴う反復Undo / Redo。
- カーブなし・空カーブ・対象なし・恒等変換、0幅区間・不正引数・時刻の表現限界と精度限界、
  予約後のFPS / 表示単位変更、no-opでもmanager・write検査を通すこと。
- 保留中node作成と先行キー編集、queryの非実行、再接続・改名、bool・enum等の属性。
  挿入後・削除後・再挿入後の失敗時に、同じbatchの先行変更もrollbackすること。

`test_keyframe_target.py` / `test_curve_keyframe.py`の共通編集一覧にも拡縮を登録しています。
通常チャンネル・既定ベース・明示layer・明示カーブの対象選択、上流接続、lock / reference、
非対象layerのキー・weight保持を、既存の共通テストで検証します。
専用MPxCommand fixtureはMaya標準Undo / Redoとcommand失敗時rollback、型contractは
属性・layer・明示カーブの3入口、戻り値、排他引数、modeと境界補完の補完を検証します。

2026-09-17、下記の関連pytestはMaya 2025 / 2026 / 2027それぞれ2,360件成功しました。
変更した実装3ファイルと型contractを明示したMaya 2025のPyright検証も、エラー・警告0件でした。
その後、長さ指定の丸めで恒等変換が不要な境界挿入をしないように補強し、
時間拡縮の専用pytestは3 versionで各322件成功しました。
補強後の最終`verify.cmd`も`QT_QPA_PLATFORM=offscreen`で成功しました。
Blackは4,452ファイル、3 versionの型・補完contractはすべて成功、Maya 2025 full pytestは
5,336件成功・632件skip、Qt/UIは各versionで726件、Maya UIは各versionで244件成功しました。
`git diff --check`も成功しています。
その後、利用者によるMaya画面上での`scale_frames()`の動作確認とpushまで完了しました（`66dee785`）。

```powershell
.\scripts\test-pytest-maya2025.cmd tests/maya/node/operator/attr tests/maya/mpx_cmd tests/maya/node/operator/node/dg/test_anim_layer.py -q --tb=short
.\scripts\test-pytest-maya2026.cmd tests/maya/node/operator/attr tests/maya/mpx_cmd tests/maya/node/operator/node/dg/test_anim_layer.py -q --tb=short
.\scripts\test-pytest-maya2027.cmd tests/maya/node/operator/attr tests/maya/mpx_cmd tests/maya/node/operator/node/dg/test_anim_layer.py -q --tb=short
.\scripts\verify.cmd
```

## キーフレーム時間拡縮の補間の検証

`test_keyframe_scale_interpolation.py`は、`scale_frames()`の時刻と接線Xへの影響度を検証します。

- 元時刻によるlinear / smoothstepと既定値、倍率・長さ・両端合わせと各配置方法。
  主区間だけを基準にすること、片側省略・キーのない主区間・幅0・負の時刻・subframe。
- 主区間の配置先だけの部分置き換え、merge、置換範囲外の補間キーの衝突上書き。
  動かない端点が置換範囲内でも保持されること、主ピボットの接線だけの拡縮。
- 対象キーの衝突・順序逆転の拒否、欠けた補間端点を仮キーとせず、明示挿入時のみ検査すること。
- TA / TL / TU / TT、weightedの有無、fixed・auto・linear・step系、実効倍率による接線X、
  値・種類・lock・breakdown・infinityの保持と反復Undo / Redo。
  復元できないTTのweighted接線は同じbatch全体をrollbackすること。
- 最大4境界の事前評価・挿入・重複除去、恒等変換や影響度0だけの場合は変更しないこと。
  no-opでもmanagerとwrite検査を通すこと、対象なし・空カーブ・不正引数。
- 予約時のFPS捕捉、保留中の作成・先行編集・queryの非実行。
  挿入後・捕捉後・削除後・復元後の失敗で先行編集も含めてrollbackすること。

`test_keyframe_target.py` / `test_curve_keyframe.py`も補間拡縮を指定し、ベース・指定layer・
明示カーブとlock / referenceを検証します。MPxCommandは補間拡縮と境界挿入を追加し、
Maya標準Undo / Redo・command失敗時rollbackを確認します。登録は移動のfixtureと同じく
module内で共有し、シーンは各caseで初期化します。型contractは3入口と全配置形式の補間引数を検査します。
その後、補間拡縮も利用者によるMaya画面上の動作確認・pushまで完了しました（`fbf9c033`）。

2026-09-18、補間拡縮追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| 補間拡縮の専用pytest | 150件。下記の関連・全体テストにも含む |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各3,173件成功、プロセス正常終了 |
| 変更実装2ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,458ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 6,147件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

## キーフレーム時間拡縮のピボット指定の検証

`test_keyframe_scale_pivot.py`では、`scale_frames()`の`pivot`を検証します。

- 中央・開始・終了・区間外のピボット、明示Noneと従来動作、正の倍率・長さ、拡縮後の相対移動。
  片側省略・全体・単一キー、負の時刻・subframe、ピボットにキーがなくても挿入しないこと。
- 変換後の主区間による部分置き換えとmerge、補間キーの配置先が置換範囲外にある場合の衝突上書き。
  linear / smoothstepでピボット変換と相対移動を重み付けすること、接線Xの実効倍率。
- TA / TL / TU / TT、weightedの有無、拡縮後の形状・値・種類・lock・breakdown・infinity、反復Undo / Redo。
- 予約時のピボット・長さ・相対移動の時間単位捕捉。遠いピボットの恒等変換や、
  長さから算出した倍率の丸めで不要な編集をしないこと。小さい倍率で表現可能な移動先を維持すること。
- 不正なピボット、配置先境界との併用を予約時に拒否すること。表現範囲外や対象キー同士の
  衝突・順序逆転、途中の失敗で同一batchの先行編集・境界挿入もrollbackすること。
- 保留中の作成・先行移動・queryの非実行、no-opでもmanagerとwrite検査を通すこと。

共通の対象選択テストもピボットを指定し、ベース・指定layer・明示カーブとlock / referenceを確認します。
MPxCommandのfixtureでは倍率・長さ・補間・境界挿入とピボットを組み合わせ、Maya標準の履歴と
command失敗時rollbackを確認します。型contractは3入口のピボット指定と排他引数を検査します。
その後、利用者によるMaya画面上でのピボット指定の動作確認・pushまで完了しました（`f0def8ab`）。

2026-09-18、ピボット指定追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| ピボット指定の専用pytest | 112件。下記の関連・全体テストにも含む |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各3,285件成功、プロセス正常終了 |
| 変更実装2ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,459ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 6,259件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

## キーフレーム編集APIの名称整理の検証

時間方向は`move_frame()` / `move_frames()` / `scale_frames()`に改名し、
時間・値の編集引数を`offset` / `to` / `to_start` / `to_end` / `scale` / `duration` / `pivot`へ整理しました。
旧メソッド名・旧keyword引数のaliasは提供しません。変更対応表は[旧APIからの移行](attributes.md#旧apiからの移行)を参照してください。

既存の移動・時間拡縮・値編集・共通resolver・MPxCommandのテストと手動サンプルを新名へ更新しています。
型・補完contractも属性・指定layer・明示カーブの3入口で新名と排他引数を検査します。
`AnimationClip.restore()`の引数と検証は維持しています。
本書の過去の実装・検証記録もAPI名は現在の名前で表記しますが、過去の成功件数は当時の実績です。
その後、名称整理も利用者によるMaya画面上の動作確認・pushまで完了しました（`b90965c0`）。

2026-09-18、名称整理後に改めて実行した検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各3,285件成功、プロセス正常終了 |
| 変更実装3ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,459ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 6,259件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

## キーフレーム値編集の検証

`test_keyframe_value.py`では、`set_value(s)` / `add_value(s)` / `scale_value(s)`の
値編集と既存キーへの補間ウェイトを検証します。

- 単一・両端包含範囲・片側省略・全体、負の時刻・subframe、0・負の倍率とピボット。
- linear / smoothstepと既定値、片側補間、補間端点の影響度0、疎なキーで自動samplingや
  イーズ再現用接線調整を行わないこと、最大4境界だけの挿入とinfinityの事前評価。
- TA / TL / TU / TT、weighted / nonweighted、fixed・auto・linear・step・stepnext、
  接線・lock・breakdown・infinity保持、全体拡縮後の密なサンプル照合。
  短いweighted接線の保持、nonweighted接線の正規化、対象外キーを正規化しないこと。
- 生値の設定・加算・拡縮を加算 / Override layerとベースで照合し、合成値の逆算をしないこと。
  bool・enum・整数属性でもカーブの数値を丸めず扱うこと。
- カーブなし・空カーブ・対象なし・恒等演算、同値setと任意境界挿入、不正引数・overflow・TT時間値の表現限界。
- 保留中node作成・先行編集、queryの非実行、再接続・改名、予約後のFPS / 表示単位変更。
- 反復Undo / Redo、境界挿入後・値更新後・削除後・復元後の失敗時rollback。

6メソッドを`test_keyframe_target.py` / `test_curve_keyframe.py`の共通編集一覧にも登録し、
属性・明示layer・既定ベース・明示カーブの対象選択、上流探索、lock / referenceを検証します。
専用MPxCommand fixtureはMaya標準のUndo / Redoとcommand失敗時rollbackを確認します。
型・補完contractは3入口、6メソッド、戻り値、値・補間・境界挿入の引数を検査します。

関連pytestは時間拡縮と同じattr・MPxCommand・AnimLayerの範囲をMaya 2025 / 2026 / 2027で
実行し、最後に`QT_QPA_PLATFORM=offscreen`を設定した`scripts/verify.cmd`で検証します。

2026-09-17、値編集追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| 値編集の専用pytest | 305件。下記の関連・全体テストに含み、3 versionで成功 |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2026 / 2027で各2,837件成功。Maya 2025は補強前の2,786件成功に加え、補強後のfull pytestで確認 |
| 変更実装3ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | 成功。Black 4,455ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 5,811件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

その後、値編集も利用者によるMaya画面上での動作確認とpushまで完了しました（`ba5fc139`）。

## キー削減の検証

`test_keyframe_reduce.py`では、手動接線を維持する`reduce_keys()`を検証します。

- TA / TL / TU、weighted / nonweighted、相対的なキー密度・負の時刻・subframe、
  部分範囲・全体・実在境界の保持、予約後のFPS / 表示単位変更。
- fixed接線・lock・breakdown・weighted / infinity設定の保持、step / stepnextの切り替わり。
  auto・spline等の再計算後も、初回実行時の元カーブとの誤差内にあること。
- Bezier区間の値とMayaネイティブ評価の照合、同値キー間の膨らみ、
  累積削減誤差の高密度サンプル検証、範囲外形状・linear infinityの外挿傾き。
- 誤差を判定できないweighted区間の保護、カーブなし・空カーブ・対象なし・不正引数。
- 作業用カーブやmodified flagを残さないこと、予約後の再接続・改名、
  既定ベース・明示layer・共有出力の明示カーブ、先行キー設定からの削減。
- 作業用カーブでの失敗・適用後検査の失敗・後続処理の失敗時rollbackと反復Undo / Redo。

共通の`test_keyframe_target.py` / `test_curve_keyframe.py`にも削減を登録し、
派生するチャンネル・layer・lock / reference等のテストを実行します。
専用MPxCommand fixtureでMaya標準Undo / Redoとcommand失敗時の復元を確認し、
型・補完contractは3つの入口の引数と戻り値を検査します。

関連pytestは移動実装時と同じattr・MPxCommand・AnimLayerの範囲を3バージョンで実行し、
最終確認には`scripts/verify.cmd`を使用します。キー削減の利用者による手動確認は未実施です。

2026-09-15、キー削減追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| attr・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各1,993件成功、プロセス正常終了 |
| Bezier分割の計算改善後の削減専用pytest・MPxCommand | 3 versionで各137件成功。削減専用は102件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black、3 versionの型・補完contract、full pytest、UI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 4,545件成功、632件skip。Qt/UI対象は専用ランナーでも別途実行 |
| 上記のUI互換性 | 3 versionで各Qt/UI 726件・Maya UI 244件成功 |

## AnimationClipの検証

仕様は[AnimationClip](animation_clip.md)を参照してください。

### JSONファイルの保存・読込

- `tests/py/test_json_file.py`: UTF-8・日本語・BOM、JSON各型とtuple、PathLike・相対パス、
  親フォルダの既定作成と無効化、整形・上書き禁止・保存確定時の競合、
  不正値・非有限数・循環・文字コード・JSON構文・ファイル不在・親がファイルの場合の拒否。
  書き込み・close・確定の失敗時に既存ファイルを保護し、一時ファイルを除去すること。
- `tests/maya/node/test_animation_clip_file.py`: flatten / preserveとTA / TL / TUの往復、
  詳細データ・layer設定の保持、schema 2・BOM・オプション、編集済みKeyDataの保存前再検証、
  元clipとscene状態・Undo履歴・保留中modifierの維持、元scene削除後の読込と復元・Undo / Redo。
- `tests/typecheck/json_file_contract.py`: `bdu.json_file`と直接import、PathLike引数・保存オプション、
  `Path` / `object` / `AnimationClip`の戻り値型と不正な引数型の拒否。

2026-09-19、JSONファイルAPI追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| 汎用JSON・AnimationClip関連pytest | Maya 2025 / 2026 / 2027で各790件成功、プロセス正常終了。今回追加したテストは73件 |
| JSONモジュール・AnimationClip実装と新しい型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,467ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 6,647件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

ファイルAPIの利用者によるMaya画面上での確認は未実施です。

### 復元に使用する範囲

`test_animation_clip_range.py`では、`restore(start_frame=..., end_frame=...)`の次の契約を検証します。

- flatten / preserve、3種類の復元mode、両端包含・片側省略・1時刻・全保存区間、未指定時の既存経路。
- 境界補完後のTA / TL / TUの密な形状比較、全対応接線・weighted / nonweighted、stepの切り替わり、
  接線のfixed化・lock解除・breakdown保持。空node・空チャンネル・node順も維持。
- 切り出し後の区間を基準とする相対移動・絶対配置・倍率・長さ・両端合わせ、保存FPSと復元FPSの区別、
  予約後のFPS変更、負時刻・subframe・任意の保存時間単位、削減済みデータとJSON往復。
- root / layer設定の切り出し・拡縮・比較・再利用と、明示設定上書きによる範囲外キーの削除。
- チャンネル固有のキー範囲外のconstant / linear補完、周期infinityの範囲外拒否。
- 予約前の入力検証、元clipとscene状態・Undo履歴の保持、作業nodeの破棄、後続チャンネル失敗時の非予約。
  保留中node作成、予約後のデータ独立、反復Undo / Redo、後続失敗時rollback。

専用MPxCommandも範囲指定あり・なしでMaya標準Undo / Redoと失敗時rollbackを検証します。
型・補完contractでは範囲引数と既存の時刻・拡縮指定を組み合わせ、戻り値が`None`であることを確認します。

2026-09-18、範囲復元追加後の検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| attr・AnimationClip・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各4,018件成功、プロセス正常終了 |
| 変更実装4ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,463ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のMaya 2025 full pytest | 6,574件成功、632件skip |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

その後、範囲復元も利用者によるMaya画面上での確認・pushまで完了しました（`9c405008`）。

Maya 2027の初回関連テストは4,018件の判定成功後、終了コード`-1073740940`となりました。
範囲・削減・詳細切り出し・専用MPxCommandに絞った480件では正常終了しました。
過去の移動テストの終了時異常と同じ登録の反復を避けるため、clip用MPxCommandもmodule内で登録を共有し、
scene初期化は各テストで維持する構成に整理しました。その後、同じ4,018件で正常終了を確認しました。
テストの除外や終了コードの無視はしていません。

### 保存データのキー削減

`test_animation_clip_reduce.py`は、`AnimationClip.reduce_keys()`の次の契約を検証します。

- flatten / preserve、TA / TL / TU、全体・両端包含・片側指定・対象なし、境界を挿入しないこと。
- 実カーブの削減との比較、weighted / nonweighted、fixed / auto / linear等の形状とメタデータ保持。
  キー間の膨らみ、短いweighted接線、breakdown保護とstepの切り替わり。
- 許容誤差の公開値単位、保存時FPS・任意のseconds_per_frame、負時刻・subframe、sceneのFPS変更。
- 元clipとの独立、schema 2 JSON往復、空node・空カーブ・node順、rootとlayerの設定維持・既存layer再利用。
- 元nodeを削除した後の処理、sceneのnode・modified flag・現在時刻・選択・Undo / Redo履歴と保留中編集の維持。
  復元・削減・再取得の失敗や後続チャンネルの失敗で部分変更を残さないこと。
- 削減済みclipの復元予約、Undo / Redo・後続失敗時rollback・予約後の独立コピー。
  保存カーブの誤差と、復元先の加算layerによる最終合成値の誤差を区別すること。

2026-09-18、クリップ削減追加後に実行した検証結果です。

| 確認内容 | 結果 |
| --- | --- |
| attr・AnimationClip・MPxCommand・AnimLayerの関連pytest | Maya 2025 / 2026 / 2027で各3,805件成功、プロセス正常終了 |
| 変更実装4ファイルと型contractの明示Pyright | Maya 2025でエラー・警告0件 |
| `scripts/verify.cmd` | `QT_QPA_PLATFORM=offscreen`で成功。Black 4,461ファイル、3 versionの型・補完contract、Maya 2025 full pytest、3 versionのUI互換性、差分確認を含む |
| 上記のUI互換性 | Maya 2025 / 2026 / 2027で各Qt/UI 726件・Maya UI 244件成功 |

その後、クリップ削減も利用者によるMaya画面上での確認・pushまで完了しました（`8a722b40`）。

### 逆再生clip

`tests/maya/node/test_animation_clip_reverse.py`は、`AnimationClip.reversed()`の次の契約を検証します。

- 保存範囲の共通秒軸による時刻の鏡映、負時刻・subframe、単一キー・空カーブ、
  元clipと変更可能な`KeyData`の独立、schema 2のファイル往復、二重反転。
- TA / TL / TU、weighted / nonweighted、fixed / linear / auto接線について、
  反転前後の密なカーブ評価値が鏡映時刻で一致すること。
- step / stepnextを区間単位で相互変換し、キー時刻・直前・直後・区間内の値を維持すること。
  incoming側だけにある非標準のstep系をoutへ移して区間をstep化しないこと。
- 全infinity種別の交換と範囲外評価、値・breakdown・weighted・tangent / weight lock、
  接線type・XY、clipとlayerのメタデータ保持。
- layer / root設定curveにもchannelと同じ秒軸を使い、保存範囲外キーと異なる
  `seconds_per_frame`を反転すること。
- 呼出時の再検証、Maya時刻精度、scene・現在時刻・選択・modified flag・保留中modifierの維持。
  反転clipの復元、反復Undo / Redo、後続処理失敗時のrollback。
- 型・補完contractでは`clip.reversed()`が`bdu.AnimationClip`を返し、連続呼出しできること。

2026-09-22の開発中確認では、逆再生専用pytest 34件と、既存の移動・拡縮・範囲・
ファイルAPIを含む関連pytest 581件がMaya 2025で成功しました。
変更実装と型contractを明示したPyrightもエラー・警告0件です。

### 保存clipの時間変換の検証

`tests/maya/node/test_animation_clip_retime.py`は、`AnimationClip.retimed()`の次の契約を検証します。

- 保存範囲を共通基準にした倍率・長さ・移動・片端配置・両端合わせ、負時刻・subframe、
  複数nodeとTA / TL / TU・離散属性、空カーブ・空clip・1時刻clip。
- layer / root設定カーブの保存範囲外キーと異なる時間単位、接線Xとその他の詳細情報、
  `seconds_per_frame` / `sample_by` / `clipped` / schema 2の保持。
- UI時間単位から独立した保存フレームでの指定、元clipとの独立性、JSON往復、
  不正引数とMaya時刻精度での衝突拒否。
- 変換後の`restore()`とUndo / Redo・後続処理失敗時のrollback。
  `tests/typecheck/node_operator_contract.py`では戻り値と連続呼出しの補完を検証します。

### 保存clipの範囲切り出しの検証

`tests/maya/node/test_animation_clip_trim.py`は、`AnimationClip.trimmed()`の次の契約を検証します。

- flatten / preserveで両端・片側・全範囲・1時刻を指定した保存範囲、境界キー、
  `clipped`、`seconds_per_frame`、`sample_by`、schema 2、JSON往復、変更可能なキーの独立性。
  両端省略時は追加の境界処理をせず、元データと等しい独立コピーを返すこと。
- 保存した部分clipの復元が直接の範囲指定復元と同じカーブになり、元node削除後も使えること。
  TA / TLのweightedカーブ、breakdown、infinity、密な評価形状、TUのstep、空node・空カーブ。
- layer / rootの設定カーブと構造・順序の切り出し、復元、Undo / Redo、
  後続処理失敗時のrollback。負・非有限・型不正・逆転・精度限界の範囲と、
  周期infinityのキー範囲外補完の拒否時に元clipとsceneが変わらないこと。
- UI時間単位から独立した保存フレームでの指定、保留中modifierの非実行、
  `trimmed().retimed().reversed()`の連続利用。`reversed()`は浮動小数点誤差によって
  境界キーを保存範囲外へ出さないこと。型・補完contractでは戻り値と連続呼出しを検証します。

### AnimationClipのnode部分抽出

`tests/maya/node/test_animation_clip_extract.py`は、`AnimationClip.extract(nodes=...)`と
capture時の保存node名について、次の契約を検証します。

- scene全体で一意な階層下DAGはnamespace込みのshort name、同名DAGはfull pathで保存すること。
  short name保存後の親変更、同名DAGのfull pathによるcaptureと既定restoreを含む。
- 新しいshort保存と従来のfull path入りschema 2を、clip内で一意なshort nameから抽出できること。
  short nameの複数一致、不明名、空・重複指定、裸の文字列、namespace省略を拒否すること。
- 保存名、liveな`NodeOperator` / `MObject`を混在し、DAGは現在のfull path完全一致、続いて
  short nameで保存nodeを選べること。capture後の同名DAG追加・削除にも対応すること。
  objectはclip内identityではなく、呼出時の確定済みnode名をselectorにし、
  予約中のrenameを実行せず変更前の現在名を使うこと。
- 明示名付きのpending `NodeOperator`は予約名で選べ、保留中modifierを実行しないこと。
  相対予約名は名前を要求した時点のcurrent namespace、先頭`:`付き予約名はrootから解決し、
  後からcurrent namespaceを変更してもselectorが変わらないこと。
  名前なしpending `NodeOperator`、raw pending `MObject`、削除済み・node以外の`MObject`を拒否すること。
- `nodes`の指定順、全channel、空node、保存範囲・時間単位・schema等のメタデータを維持すること。
  元scene削除後にも処理でき、元clipと変更可能な`KeyData`を共有しないこと。
- preserve clipでは使用layerと全祖先、root設定、設定curve、相対順を維持し、
  除外nodeだけが使用するlayerを除外すること。抽出clipの復元とUndoも確認すること。
- 呼出時に除外対象を含む元clip全体を再検証し、JSON往復、`reversed()`との連続利用、
  公開戻り値と`NodeOperator | MObject | str`入力の型・補完contractを維持すること。

2026-09-23の開発中確認では、node抽出専用pytest 7件と、既存の保存・範囲・削減・逆再生・
時間変換・ファイルAPIを含むAnimationClip関連pytest 780件がMaya 2025で成功しました。
変更実装と型contractを明示したPyrightもエラー・警告0件です。

### 保存・復元の既存テスト

- `tests/maya/node/test_animation_clip.py`: 合成保存・layer保持、keyable / channelBox / 明示属性、
  static・compound・sparse array・enum・単位、JSON、範囲とFPS、名前空間とnode順対応、
  全置換・部分置換・merge、接線・lock・breakdown・weighted・infinity、layer階層・順序・
  設定競合・root設定、保留中操作と同一性、合成結果の検査、失敗時の全体rollbackを検証します。
  `capture(layers=...)`ではlayer名とliveなanimLayer `NodeOperator` / `MObject`の混在、
  node type・生存状態・pending objectの拒否、入力型contractも確認します。
- `tests/maya/mpx_cmd/test_animation_clip_command.py`と同階層`fixtures`の専用plug-in:
  時刻移動・時間拡縮の有無それぞれで、`cmds.undo()` / `cmds.redo()`によるlayer作成・キー復元の履歴と、
  command失敗時rollbackを検証します。
- `tests/maya/node/test_animation_clip_static.py`: `include_static`の既定除外・明示取得、
  明示属性・compoundへの適用、定数キー・空カーブ、constraint / expression / time / driven key、
  layer再現に必要な定数値とweight・親のweight、回転3軸の依存、layer限定、空nodeの順番維持、
  保留中編集の非実行とscene状態、復元先の対象外キーの維持を検証します。
- `tests/maya/node/test_animation_clip_time.py`: 相対移動・開始/終了合わせと3種類の復元mode、
  全node共通の区間基準、負の時刻・subframe・1時刻clip・移動量0、FPS変更前後の予約・実行、
  データの非変更・複数予約、不正引数の予約前拒否、接線等の詳細情報の保持、
  layerとrootの設定カーブの移動・比較・上書き、weighted接線の丸めとnonweighted接線の正規化、
  移動先layerの合成値解決、保留中node作成・後続失敗のrollback、Undo / Redoを検証します。
- `tests/maya/node/test_animation_clip_scale.py`: 倍率・長さ・両端指定、配置との組み合わせ、
  全node共通の基準、保存区間の境界、TA / TL / TUの各接線・weighted・lock・breakdown・infinity、
  `fast` / `slow`のMaya標準再計算、レイヤー設定の比較・再利用・区間外キー、
  置換mode・衝突、FPS変更前後の予約、データの非変更・複数予約、1時刻clip・不正引数・精度限界、
  移動先layerの合成値解決、保留中node作成・後続失敗・Undo / Redoを検証します。
- `tests/maya/node/operator/attr/test_keyframe_discovery.py`: 上流探索に加え、
  未接続outputの内部依存を含むアニメーション判定も検証します。
- `tests/maya/node/modifier/test_modifier_manager.py`: `queue_dg_batch()`の準備一回、
  初回・後続失敗、Undo / Redoを検証します。
- `tests/typecheck/node_operator_contract.py`: `bdu.AnimationClip`の入口、データ型とJSON・抽出・復元の
  戻り値型、抽出node iterable、modeのLiteral補完、`include_static`のbool型、
  復元時刻・拡縮引数の型と組み合わせを検証します。

2026-09-16時点で、次の関連範囲はMaya 2025 / 2026 / 2027それぞれ2,083件成功しました。
新機能のclip・専用MPxCommandは61件です。検証実績はこの時点の変更に対するもので、
以後の変更を自動的に保証するものではありません。

同日の最終`verify.cmd`も成功しました（`QT_QPA_PLATFORM=offscreen`）。
Blackは4,445ファイル、3 versionのPyright contractはすべて成功、Maya 2025 full pytestは
4,610件成功・632件skip、Qt/UIは各versionで726件、Maya UIは各versionで244件成功しました。
`git diff --check`も成功しています。

同日の`include_static`追加後は、次の関連範囲がMaya 2025 / 2026 / 2027それぞれ
2,117件成功しました。静的属性の専用テスト33件と、上流判定のテスト1件を追加しています。
変更した実装ファイルを明示したPyright検証も、エラー・警告0件でした。
追加後の最終`verify.cmd`も成功しました（`QT_QPA_PLATFORM=offscreen`）。
Blackは4,446ファイル、3 versionの型・補完contractはすべて成功、Maya 2025 full pytestは
4,644件成功・632件skip、Qt/UIは各versionで726件、Maya UIは各versionで244件成功しました。

2026-09-17の復元時刻指定追加後は、次の関連範囲がMaya 2025 / 2026 / 2027それぞれ
2,183件成功しました。復元時刻の専用テスト62件と、MPxCommandの時刻移動4件を追加しています。
変更した実装3ファイルを明示したMaya 2025のPyright検証も、エラー・警告0件でした。
最終`verify.cmd`も成功しました（`QT_QPA_PLATFORM=offscreen`）。Blackは4,448ファイル、
3 versionの型・補完contractはすべて成功、Maya 2025 full pytestは4,710件成功・632件skip、
Qt/UIは各versionで726件、Maya UIは各versionで244件成功しました。

同日の時間拡縮追加後は、次の関連範囲がMaya 2025 / 2026 / 2027それぞれ2,457件成功しました。
時間拡縮の専用テスト266件と、MPxCommandの時間拡縮8件を追加しています。
変更した実装3ファイルを明示したMaya 2025のPyright検証も、エラー・警告0件でした。
最終`verify.cmd`も成功しました（`QT_QPA_PLATFORM=offscreen`）。Blackは4,449ファイル、
3 versionの型・補完contract、Maya 2025 full pytestが成功しました。
Qt/UIは各versionで726件、Maya UIは各versionで244件成功しています。

```powershell
.\scripts\test-pytest-maya2025.cmd tests/maya/node/test_animation_clip.py tests/maya/node/test_animation_clip_static.py tests/maya/node/test_animation_clip_time.py tests/maya/node/test_animation_clip_scale.py tests/maya/node/operator/attr tests/maya/node/operator/node/dg/test_anim_layer.py tests/maya/node/modifier tests/maya/mpx_cmd
.\scripts\test-pytest-maya2026.cmd tests/maya/node/test_animation_clip.py tests/maya/node/test_animation_clip_static.py tests/maya/node/test_animation_clip_time.py tests/maya/node/test_animation_clip_scale.py tests/maya/node/operator/attr tests/maya/node/operator/node/dg/test_anim_layer.py tests/maya/node/modifier tests/maya/mpx_cmd
.\scripts\test-pytest-maya2027.cmd tests/maya/node/test_animation_clip.py tests/maya/node/test_animation_clip_static.py tests/maya/node/test_animation_clip_time.py tests/maya/node/test_animation_clip_scale.py tests/maya/node/operator/attr tests/maya/node/operator/node/dg/test_anim_layer.py tests/maya/node/modifier tests/maya/mpx_cmd
.\scripts\verify.cmd
```

## AttrSnapshotの検証

仕様は[属性値スナップショット](attr_snapshot.md)を参照してください。
`tests/maya/node/test_attr_snapshot.py`は、次の契約をMaya実行環境で検証します。

- keyable / Channel Box専用 / 非表示 / 明示属性の取得条件、対応するscalar型・単位、
  sparse arrayの既存要素、schema 1のJSON往復と不正データの拒否。
- 入力接続のある属性のスキップと`strict=True`の事前拒否、既存キーのroot / 指定layerへの
  設定、指定layerに未所属のキー属性と入力接続のない属性の扱い、Undo / Redo。
  予約後にUI時間単位を変更しても、`frame`明示・`None`の両方でキーの実時刻を
  維持すること。
- 復元先カーブのnode / Plug lockと参照状態、別layerのlockと無関係な追加属性のlockを
  区別し、適用可能な属性を残すこと。`strict=True`では書込み前に失敗すること。
- `extract(nodes=...)`の指定順、保存名・DAG名・namespace・liveなnode参照の解決、
  曖昧名・重複・空指定の拒否、作成待ちnodeを選んでも予約操作を実行しないこと。
  抽出結果のJSON往復、`restore(targets=...)`の位置対応とUndoも確認します。

`tests/typecheck/node_operator_contract.py`では、`extract()`のnode selector入力と
`bdu.AttrSnapshot`の戻り値型・連続利用を検証します。
開発中は次の対象テストを使い、コード変更の最終確認は`AGENTS.md`に従って
`.\scripts\verify.cmd`を実行します。

```powershell
.\scripts\test-pytest-maya2025.cmd tests\maya\node\test_attr_snapshot.py
```

## ベンチマークの見方

NodeOperator は生の `maya.api.OpenMaya` より速くなることは基本的にありません。

ただし、現行の設計では次の最適化により、OpenMaya に近い速度を目指します。

- `fn_node` lazy cache
- plug cache
- indexed plug cache
- child index direct access
- `connect_next_index()` の next index cache
- descriptor access 時の cache key 改善

速度比較では 1 回ごとの揺れが大きいため、判断が難しい場合は accurate mode の median を見ます。

## KeyframeManagerのキー設定の実装比較

`python/bd_util/_dev/maya/benchmark_keyframe_set.py`は、旧cmds実装の公開`set()`の反復、
現行実装の`set_key()`の反復、`set_keys()`の一括設定を、同じ現行`ModifierManager`上で
比較します。repository rootから、独立したmayapyプロセスで実行してください。
各計測でsceneを破棄するため、
作業中のMayaからは実行しません。

```powershell
& "C:\Program Files\Autodesk\Maya2025\bin\mayapy.exe" -B `
    .\bakedanuki\bakedanuki-util\python\bd_util\_dev\maya\benchmark_keyframe_set.py
```

既定ではcommit `1172c8db4eb6503d5eed42c208774192d69d2592`の`keyframe.py`を
`git show`で読み込みます。新規カーブ、既存1キーがあるカーブ、全キーの上書きの
3条件を、各10 / 100 / 1,000キーで比較します。対象はtransformの`tx`、単位は
cm / degree / film、tangentはlinearでweightを使用しません。ウォームアップ後の
5回の中央値をJSONで出力し、予約・実行・その合計・Undo・Redoの時間を分けて記録します。
出力の`backend`は、`cmds_baseline`が旧cmds実装、`current`が`set_key()`の反復、
`batch`が`set_keys()`の一括設定です。

scene準備と状態assertは測定区間に含めず、各計測でUndo / Redoを2往復して復元を
確認します。`--keys 10 100`、`--repeats 3`、`--baseline <revision>`で条件を変更できます。
Maya 2026 / 2027では実行するmayapyのversionを変更してください。

2026-09-10に同一Windows環境で測定した、transform.translateXへの1000キー設定の
単発呼び出しの比較結果です。一括APIの追加前の測定で、`set_keys()`は含みません。
単位はmsで「旧cmds実装 → 当時のAPI併用実装」を示します。各versionは別プロセスで
順に実行し、他のMayaテスト・ベンチとは並行実行していません。

| Maya | 条件 | 予約＋実行 | Undo | Redo |
| --- | --- | --- | --- | --- |
| 2025 | 新規カーブ | 36.62 → 20.93 | 86.32 → 2.44 | 82.75 → 2.30 |
| 2025 | 既存カーブ | 37.48 → 21.15 | 87.95 → 2.40 | 84.08 → 2.30 |
| 2025 | 全キー上書き | 37.35 → 21.97 | 172.89 → 2.47 | 168.81 → 2.52 |
| 2026 | 新規カーブ | 39.09 → 23.34 | 81.30 → 2.58 | 77.88 → 2.45 |
| 2026 | 既存カーブ | 47.53 → 25.52 | 90.95 → 2.63 | 83.98 → 2.52 |
| 2026 | 全キー上書き | 38.61 → 24.27 | 159.31 → 2.60 | 156.24 → 2.71 |
| 2027 | 新規カーブ | 36.60 → 23.49 | 79.92 → 2.68 | 75.82 → 2.53 |
| 2027 | 既存カーブ | 35.67 → 22.93 | 78.50 → 2.42 | 75.16 → 2.33 |
| 2027 | 全キー上書き | 35.59 → 23.52 | 157.97 → 2.40 | 151.21 → 2.52 |

この単純な接続の測定では、予約＋実行が約1.5〜1.9倍高速でした。
新規カーブも最初の1キーはcmdsへ委譲し、後続をAPIで処理しています。
レイヤーなどcmdsへ委譲する構成の速度向上を示す結果ではありません。
予約処理そのものは、実行時の経路選択と変更キャッシュの準備によって増えます。
現在の`set_keys()`ではバッチ内でカーブ取得と変更キャッシュを共有します。
別の呼び出しをまたぐ永続キャッシュは導入していません。

同日に一括APIを追加した状態で、同じ条件・5回の中央値を再測定した結果です。
この表の`set_keys()`は、当時の`values`と`frames`を別々に渡す形式です。
現在の`(frame, value)` pair形式への変更前の測定であり、変更後の実測値ではありません。
各versionのプロセスを順に実行し、他のMayaテスト・ベンチとは並行実行していません。
以下は1,000キーの予約＋実行時間（ms）です。

| Maya | 条件 | 旧cmds実装 | `set_key()`の反復 | `set_keys()` |
| --- | --- | --- | --- | --- |
| 2025 | 新規カーブ | 36.44 | 24.25 | 5.23 |
| 2025 | 既存カーブ | 36.18 | 21.67 | 4.54 |
| 2025 | 全キー上書き | 36.40 | 21.94 | 4.84 |
| 2026 | 新規カーブ | 37.79 | 24.22 | 5.67 |
| 2026 | 既存カーブ | 37.19 | 24.61 | 6.05 |
| 2026 | 全キー上書き | 38.64 | 24.43 | 5.65 |
| 2027 | 新規カーブ | 35.75 | 24.52 | 6.05 |
| 2027 | 既存カーブ | 35.46 | 23.74 | 5.81 |
| 2027 | 全キー上書き | 35.64 | 24.39 | 5.73 |

このAPI経路を利用できる構成では、当時の`set_keys()`は`set_key()`の反復より約4.0〜4.8倍、
旧cmds実装より約5.9〜8.0倍高速でした。一括設定のUndoは約1.9〜2.2 ms、
Redoは約1.7〜2.0 msです。レイヤーなどcmdsへ委譲する構成では、同じ速度向上を
保証するものではありません。

2026-09-11に`set_keys()`を`(frame, value)`入力へ変更した後、Maya 2025で
`--keys 1000 --repeats 5`を再測定しました。他のMayaプロセスと並行実行せず、
上記と同じ条件で測定した予約＋実行時間（ms）です。

| 条件 | 旧cmds実装 | `set_key()`の反復 | pair形式の`set_keys()` |
| --- | --- | --- | --- |
| 新規カーブ | 36.79 | 21.83 | 4.89 |
| 既存カーブ | 35.44 | 21.50 | 4.71 |
| 全キー上書き | 35.91 | 21.49 | 5.02 |

pair形式でも`set_key()`の反復より約4.3〜4.6倍高速でした。
各試行でキーの状態とUndo / Redoの復元も確認しています。

### 詳細データAPIの性能測定

`python/bd_util/_dev/maya/benchmark_keyframe_data.py`は、詳細データを専用に測定します。
sceneを毎回破棄するため、作業中のMayaではなく、repository rootから独立したmayapyで
実行します。他のMayaテスト・benchmarkと並行実行せず、versionごとに順番に測定します。

```powershell
& "C:\Program Files\Autodesk\Maya2025\bin\mayapy.exe" -B `
    .\bakedanuki\bakedanuki-util\python\bd_util\_dev\maya\benchmark_keyframe_data.py `
    --output .\benchmark_results\keyframe_data\current.json
```

既定は100 / 1,000 / 10,000キー、TA / TL / TU、weighted / nonweighted、取得区間10キー、
warm-upを除く5回です。単位はcm / degree / film、global tangentはauto / nonweightedに
固定します。`--keys`、`--window`、`--curve-types`、`--repeats`で条件を変更できます。
`--targets direct base additive override`で、直接接続、layer付き属性の既定ベース、
明示した加算・Override layerを比較できます。省略時は`direct`です。
`--layer-members 500`のように、1 layerに登録する属性数も変更できます（既定1）。
測定対象は最後に登録し、それ以外はキーを持たないtransformのtranslateXです。
scene・layer・属性・既存キーの準備は測定時間に含めません。
`--operations get restore json`で測定群を選べます。準備・検証を除外し、次を個別に記録します。

- 取得: 両詳細APIの全体、既存キーだけ、既存キー上の境界補完、キー間の境界補完、
  constant / linearの範囲外補完。総キー数と返却区間を別々に変える。
- 復元: 全体置換と部分上書きについて、新規・既存を区別する。入力コピー・検証を含む
  予約、`do_it_dg()`、Undo、Redoを分離し、2往復の履歴復元を検査する。
  部分上書きでは入力キー数を固定したまま、移植先の総キー数の影響を測定できる。
- JSON: `to_dict()`、`json.dumps()`、`json.loads()`、`from_dict()`を分離する。
  ファイルI/Oとメモリ使用量は測定対象外。接線を保存しない`set_keys()`との単純な倍率比較はしない。

結果JSONはMaya version、commit、対象実装とbenchmark自身のSHA-256、
接続構成・所属属性数を含む条件、各試行のmsと中央値を含みます。
通常は作業ツリーを読み、`--source-revision 574239b1`を追加すると、checkoutを変更せずに
そのcommitのkeyframe / data / snapshot / target / command各moduleを依存順に読み込んで比較できます。
そのcommitにtarget / command moduleがない場合は読み込みません。過去のcommitで未対応の
layer構成は指定できません。ModifierManager等の共通基盤は
現行実装を使うため、keyframe周辺以外も変更されたcommit間の完全な環境比較ではありません。

2026-09-12のMaya 2025、TL、10,000キー、3回中央値で、`574239b1`と範囲取得改善後を
比較した結果です。単位はms、既存キー取得は10キー、キー間の境界補完は内部10キー＋境界2キーです。

| weighted | 取得条件 | 変更前 | 改善後 |
| --- | --- | --- | --- |
| False | `get_curve_data()`の既存キーのみ | 110.91 | 0.26 |
| True | 同上 | 101.40 | 0.27 |
| False | `get_curve_data()`のキー間境界補完 | 440.10 | 286.46 |
| True | 同上 | 395.35 | 260.04 |

同日、Maya 2026 / 2027でも1,000キー、同じ10キー区間、TA / TL / TUの全組合せで
3回中央値を比較しました。下表は3種類の型とweightedの有無による中央値の最小〜最大です。

| Maya | 既存キーのみ・変更前 → 改善後 | キー間境界補完・変更前 → 改善後 |
| --- | --- | --- |
| 2026 | 10.65〜13.65 → 0.22〜0.29 ms | 46.40〜57.33 → 31.73〜34.28 ms |
| 2027 | 10.33〜13.56 → 0.26〜0.30 ms | 46.64〜51.59 → 30.16〜33.96 ms |

補完なしの取得は指定indexのキーだけを詳細取得します。nonweightedの接線換算には、
範囲外も含めた隣接キーとの時間幅を維持します。境界補完後の再取得も返却範囲に限定しました。
境界補完の元snapshotと作業用カーブは引き続き全キーを扱うため、総キー数への依存は残ります。
この測定値は特定条件の比較で、全体取得や復元を同じ割合で高速化するものではありません。

layer所属確認は単一plugのlayeredPlug照会へ変更し、全属性名の列挙・解決を省略しました。
配列・compoundのlock検査はMPlug.isFreeToChangeで子孫が変更可能か確認し、
通常の未lockカーブでキーごとのMPlugをPythonへ取り出す処理を省略します。
変更不可の場合は従来の個別巡回でlocked plugを特定するため、接続による変更不可とlockを区別します。
いずれも永続キャッシュは使わず、所属・lockはqueryまたは初回実行時に再検査します。

2026-09-14、Maya 2025、TL / nonweighted、1,000キー、3回中央値で、
`9585aef1`と上記の改善後を比較した結果です。layer付き条件の所属属性数は500、
既存キー取得・部分復元は10キーです。復元は予約時間を除いた`do_it_dg()`の時間です。

| 対象 | 操作 | 変更前 | 改善後 |
| --- | --- | --- | --- |
| 加算layer | `get_curve_data()`の既存キーのみ | 7.11 ms | 0.32 ms |
| 加算layer | `get_curve_data()`のキー間境界補完 | 35.18 ms | 28.37 ms |
| 加算layer | `set_key_data()`のカーブ新規作成 | 33.38 ms | 1.20 ms |
| 加算layer | `set_key_data()`の既存キー上書き | 11.87 ms | 0.77 ms |
| 直接接続 | `set_key_data()`の既存キー上書き | 4.42 ms | 0.37 ms |

Maya 2026 / 2027では、加算layer・100所属属性・1,000キー・3回中央値で、
TA / TL / TUとweightedの有無を比較しました。6通りの最小〜最大は次のとおりです。

| Maya | 10キー取得・変更前 → 改善後 | 10キー上書き実行・変更前 → 改善後 |
| --- | --- | --- |
| 2026 | 1.34〜1.52 → 0.25〜0.29 ms | 6.06〜6.70 → 0.53〜0.66 ms |
| 2027 | 1.40〜2.61 → 0.27〜0.30 ms | 6.66〜7.02 → 0.53〜0.62 ms |

Maya 2025の500所属属性の条件を再測定する例です。改善前を測る場合は`--source-revision 9585aef1`を追加し、
出力先を分けます。結果は接続構成・キー数・所属属性数に依存し、全体取得や境界補完が
同じ割合で高速化するわけではありません。

```powershell
& "C:\Program Files\Autodesk\Maya2025\bin\mayapy.exe" -B `
    .\bakedanuki\bakedanuki-util\python\bd_util\_dev\maya\benchmark_keyframe_data.py `
    --keys 1000 --curve-types animCurveTL --repeats 3 `
    --targets direct base additive override --layer-members 500 --operations get restore `
    --output .\benchmark_results\keyframe_layers\current-maya2025.json
```

追加の改善候補は予約時の重複コピーと、作業用カーブの必要区間への縮小です。
形状・入力検証・独立コピーを保つことを条件に、測定結果から選びます。
回帰確認では区間内の評価値、元カーブの不変性、modified flag、Undo / Redo、例外時の
作業用node解放を維持します。実機検証の入口は`test_keyframe_data.py`と`test_keyframe_clip.py`です。

### 新規layerの先頭サンプルの回帰確認

修正前はMaya 2025 / 2026 / 2027の新規sceneで、以下の先頭値が0、次の値が12となりました。
明示context付きMPlug、現在のcontextを切り替えたMPlug、cmds.getAttr(time=...)でも再現し、
単なる二重読み取りや通常時刻の評価では解消しませんでした。カーブの出力は更新済みでも
下流のtimed contextの入力に古い値が残るケースを、上流出力からのdirty伝播で回避します。
シーン全体へのdgdirtyや現在時刻の往復は使用せず、対象の上流カーブ出力を1回の
`cmds.dgdirty(..., propagation=True)`へ渡し、値はOpenMayaで読み取ります。
修正後の結果は`[(3.0, 12.0), (5.0, 12.0)]`です。検証専用のsceneで実行してください。

```python
from maya import cmds
import bd_util as bdu

cmds.createNode("transform", name="sampling_ctrl")
layer = cmds.animLayer("SamplingLayer")
cmds.setAttr(layer + ".weight", 0.5)
cmds.animLayer(layer, edit=True, attribute="sampling_ctrl.translate")
cmds.setKeyframe("sampling_ctrl.ty", animLayer=layer, time=3, value=12)
ctrl = bdu.Nodes().existing.transform("sampling_ctrl")
print(ctrl.ty.sample_values(frames=[3, 5]))
```

## 競合パッケージとの同条件ベンチマーク

`competitor_benchmark` は次の API を同じ Maya、同じ処理件数、
各計測前の新規シーンという条件で比較します。

- `maya.cmds`
- `maya.api.OpenMaya`
- NodeOperator
- PyMEL
- cymel
- cmdx
- AL_omx

対象シナリオは、既存ノードのラップ、plug access、scalar get / set、
node 作成、直列接続、matrix graph 作成です。library import、scene 初期化、
事前準備、結果検証、scene 破棄は計測区間に含めません。
また、import による Maya plug-in 読み込みの影響を全対象で揃えるため、
利用可能な全 library を最初に import してから計測を開始します。

NodeOperator と OpenMaya は処理を modifier に積んで最後に実行できます。
一方、cmdx と AL_omx は node 作成を途中で即時反映するため、
完全な一括実行にはなりません。この差を隠さないため、CSV の
`execution_mode` に `immediate` / `batched` / `hybrid` を記録します。
比較結果は単一の総合順位ではなく、scenario と execution mode ごとに
解釈してください。

### 競合パッケージの配置

pip で配布されている比較対象は `requirements-benchmark.txt` で
計測時のバージョンを固定します。

```powershell
$thirdParty = 'D:\thirdparty\python\site-packages'
& "C:\Program Files\Autodesk\Maya2025\bin\mayapy.exe" -m pip install `
    --upgrade `
    --target $thirdParty `
    -r requirements-benchmark.txt
```

cymel は PyPI package ではないため、source を同じ third-party
directory の下へ clone します。

```powershell
git clone --depth 1 --branch main `
    https://github.com/ryusas/cymel.git `
    D:\thirdparty\python\site-packages\_cymel_source
```

初回の比較基準は cymel `0.33.2026070600`
（commit `f46f395517d907b852fd7d1cede78b5268508a90`）です。
将来更新した場合は、CSV の `adapter_version` とあわせて比較してください。

### 実行方法

PyMEL が home directory に `pymel.log` を作らないよう、benchmark 同梱の
logging config を指定します。third-party packages と `bd_util` の両方を
`PYTHONPATH` に入れて mayapy から実行します。

```powershell
$thirdParty = 'D:\thirdparty\python\site-packages'
$cymelPython = Join-Path $thirdParty '_cymel_source\python'
$packagePython = Resolve-Path .\bakedanuki\bakedanuki-util\python
$env:PYTHONPATH = "$cymelPython;$thirdParty;$packagePython"
$env:PYMEL_CONF = Resolve-Path `
    .\bakedanuki\bakedanuki-util\python\bd_util\_test\maya\node\operator\node\competitor_benchmark\pymel.conf

& "C:\Program Files\Autodesk\Maya2025\bin\mayapy.exe" -m `
    bd_util._test.maya.node.operator.node.competitor_benchmark `
    --count 1000 `
    --repeat-count 5
```

手早い疎通確認では `--count 10 --repeat-count 1` を使用できます。
`--adapter NodeOperator` や `--scenario matrix_graph` は複数回指定でき、
対象を絞り込めます。

計測値は既定で repository root の
`benchmark_results/competitor/*.csv` へ保存します。
`benchmark_results/` は `.gitignore` で除外しているため、
比較結果そのものは Git 管理されません。CSV には各 repeat の生データを保存し、
console には scenario ごとの median / min / max を表示します。

## version別生成snapshotの受け入れ確認

新しい対応versionの登録箇所と追加順序は
[Maya Version Support](maya_versions.md)を参照してください。

NodeOperator の生成snapshotはMaya 2025を基準とし、Maya 2026 / 2027の
schema差分をsparse overlayとして保持します。実行時importは実Maya version、
Pyright contractは`typing_maya_version`だけを参照し、両者を独立に検証します。

各versionのsparse overlayは、対応する実Maya環境の`mayapy`で固定plugin profileを
ロードして生成します。生成成功だけでruntime test、Pyright、全体検証まで成功したとは
扱いません。snapshotの受け入れ確認には次の入口を使用します。

```powershell
.\scripts\test-pytest-maya2025.cmd
.\scripts\test-pytest-maya2026.cmd
.\scripts\test-pytest-maya2027.cmd
.\scripts\typecheck-maya-all.cmd
.\scripts\verify.cmd
```

リリース前に3 versionすべてのfull pytestとstaged native plug-inまで確認する場合は、
`.\scripts\verify.cmd -Release`を使用します。snapshotの合否は、この文書の記述ではなく
最新のcommand結果で判断します。

docs変更のみの局所確認には`git diff --check -- <changed-files>`を使用できます。
