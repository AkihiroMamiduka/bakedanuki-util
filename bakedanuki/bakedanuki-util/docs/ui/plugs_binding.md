# 複数のMaya属性を一つの入力で編集する

`MayaBoolPlugsBinding`、`MayaFloatPlugsBinding`、`MayaIntPlugsBinding`、`MayaEnumPlugsBinding`、
`MayaStringPlugsBinding`は、順序付きの属性群を既存の
`BoolComboBox`、`FloatSpinBox`、`IntSpinBox`、`FloatSliderSpinBox`、`EnumComboBox`、
`EnumRadioButtonGroup`、`StringLineEdit`などへ接続します。
先頭属性を代表として表示し、ユーザーの入力時だけ編集可能な対象へ同じ値を適用します。

```python
from bd_util.maya.ui import MayaFloatPlugsBinding, resolve_float_plug
from bd_util.ui import FloatSpinBox, qt

owner = qt.QWidget()
binding = MayaFloatPlugsBinding(
    [resolve_float_plug(name, "tx") for name in ("pCube1", "pCube2")],
    parent=owner,
)
editor = FloatSpinBox(binding, owner)
binding.set_value(10.0)  # 全対象のtranslateXを10cmへ設定する
```

属性の列挙、表示条件、選択順、同名属性の組み合わせは利用側が決めます。
Bindingは空の属性群、重複する実体、非対応型を拒否します。
floatの数値・距離・角度の単位種別は全対象で一致させてください。
異なるnodeや長名・短名から解決した属性も、同じ単位種別なら扱えます。

float・整数の書込み検証は、表示用のPresentationを作らずに現在のhard limitを取得します。
floatの公開単位での上下限、整数の型固有範囲との共通部分を検証し、範囲定義は保持しません。
現在のMaya単位への変換、float32の格納精度・overflow・underflow検証も毎回行います。
表示用の範囲・倍率・単位表記と、書込み前後の同期・Undo・失敗復旧は維持します。

Undo / Redo中の属性通知では途中値を読み直さず、復元後のQt event loopで最終値と
状態を一度だけ同期します。通常の外部属性変更は従来どおり即時同期します。
属性・nodeの削除履歴はUndo中も即座に記録し、古い対象を復活させません。
同期前に`dispose()`またはQt owner破棄が起きた場合は、予約した再読取りを行いません。
既存のAPI・scene・保存設定の移行は不要です。

監視するBindingの構築時は、内部Storeで一度評価した値・状態・表示情報を
ViewModelの初回同期へ渡します。このsnapshotは外部通知前に一回だけ消費し、
通常の`refresh()`、入力直前の検証、別のBindingの構築へは持ち越しません。
初回のDG評価中に対象が変更・削除された場合は再利用を取り消し、代表値だけでなく
全対象の状態と混在値も読み直します。Undo / Redo中、`monitor=False`、未知の派生Storeは
従来の初回読取りを使用します。汎用ValueStoreの動的getterの評価も省略しません。
Floatの表示情報通知後は、通知先からの変更に備えて値と入力可否を再確認します。
任意のFloat表示adapterがある場合も初回snapshotを使用しません。

## 同時に作るBindingの共通イベント監視

`bd_util.maya.ui.shared_plugs_events()`は、範囲内で生成する値Bindingの
固定Maya通知を共有するcontext managerです。監視するBindingをまとめて作るときに使います。

```python
from bd_util.maya.ui import (
    MayaFloatPlugsBinding,
    resolve_float_plug,
    shared_plugs_events,
)

with shared_plugs_events():
    bindings = [
        MayaFloatPlugsBinding(
            [resolve_float_plug("pCube1", attribute)],
            edit_connected=True,
            parent=owner,
        )
        for attribute in ("tx", "ty", "tz")
    ]

# 生成範囲を抜けた後も、各Bindingの外部同期は続く
bindings[0].set_value(10.0)

# 選択変更・Window終了・reload前に、古いBindingを終了する
for binding in bindings:
    binding.dispose()
```

対象は`PlugsStore`を使用する上記5種類の複数属性Bindingと、
`MayaIntPlugBinding`のうち`monitor=True`のものです。既定で共有する固定通知は次の7種類です。

| 通知 | 購読するBinding |
| --- | --- |
| `linearUnitChanged`、`angularUnitChanged`、`Undo`、`Redo` | 対象の全Binding |
| `autoKeyframeState`、`animLayerRefresh`、`animLayerRebuild` | `edit_connected=True`のBinding |

同じ生成範囲では、必要な通知を種類ごとに一度だけ登録します。
入れ子の生成範囲は独立し、内側を抜けると外側の共有へ戻ります。
`monitor=False`、`MayaChannelStateBinding`などの状態編集Binding、範囲外で作ったBindingの
監視は変更しません。動的な時刻変更・カーブ編集、RegistryごとのMaya終了通知は個別に受信します。

同じノードの属性を一行ずつ表示する場合、`share_node_callbacks=True` を指定すると
属性変更・dirty・削除前の3本も同じ生成範囲の同一ノードにつき一組にまとめます。

```python
with shared_plugs_events(share_node_callbacks=True):
    bindings = [
        MayaFloatPlugsBinding(
            [resolve_float_plug("pCube1", name)], parent=owner
        )
        for name in ("tx", "ty", "tz")
    ]
```

この指定の対象は、1属性を監視し、`edit_connected=False`、`monitor_lifetime=False` の
Bindingです。複数対象・接続編集・書込み中の削除監視を使う場合は個別のノード監視を維持します。
対象の属性とその祖先の変更を各行で照合し、削除されたノードをUndoで復元しても、
以前の購読と新しい購読を混ぜません。後で別の範囲で追加した行は別の監視を使います。

値・状態の読取り、入力検証、書込み、Undo・失敗復旧は引き続き各Bindingが担当します。
一つの購読の通知処理が失敗しても、残る購読へ配信してから例外を報告します。

範囲を抜けても既存の購読は続き、各Bindingの`dispose()`またはQt owner破棄で
そのBindingの購読を即座に外します。他のBindingの同期は継続し、最後の購読が終わった
通知を解除します。空の生成範囲も終了時に共有ownerを解放します。
書込み中の`dispose()`で復旧用の削除監視が残る場合も、共通イベントの購読は終了時に外します。
`shared_plugs_lifetime()`とは独立しており、必要なら両方の生成範囲を併用できます。

生成範囲の終了はBindingの終了を意味しません。module reload前には
[UI基盤の導入手順](README.md)に従い、古いWindow・controllerと全Bindingを
`dispose()`し、開いている生成範囲も終了してからreloadしてください。
新しいBindingは新しい生成範囲で構築します。
既存の呼出し、scene、保存設定の移行は不要です。共通通知を共有したい構築箇所だけを
`with shared_plugs_events():`で囲んでください。

## 値同期を省く一時入力と削除監視

操作専用のBindingには`monitor=False`を指定できます。外部変更の自動同期を省き、
値・lock・範囲・接続の確認とUndo・失敗復旧は維持します。
複数入力をまたいで保持する場合は`monitor_lifetime=True`も指定してください。
値通知は同期せず、nodeごとに属性削除とnode削除だけを監視します。
削除監視は表示用Registryから独立し、`monitor=True`との併用時も復旧まで保持します。
どちらもbool指定で、`monitor_lifetime`の既定値は`False`です。
単一整数入口`MayaIntPlugBinding`も同じ引数を受け付けます。

削除履歴はUndoで旧属性が保持されている場合も有効で、同名再作成された別実体へ
書込み・復旧しません。書込みを省く同値対象も終了時に確認し、途中失敗では今回の値を
逆順に復旧します。外部処理による削除自体は復旧対象外で、復旧不能時はエラーにします。
書込み中の`dispose()`は追加入力を即座に拒否し、復旧終了まで削除監視だけを保持します。
利用側は`finally`で`dispose()`を呼んでください。
属性追加・改名・候補の増減は自動で取り込まず、利用側で候補を解決し直します。

同じ操作で使用するBindingをまとめて生成するときは、`bd_util.maya.ui`の
`shared_plugs_lifetime()`を利用できます。この範囲内で生成した
`monitor_lifetime=True`のBindingは、同じnodeの削除通知だけを共有します。
範囲を抜けても既存の購読を維持し、各Bindingの`dispose()`と書込み・復旧の終了後に
自分の対象だけを解除します。最後の購読が去ったnodeのcallbackを解除し、
全Bindingの終了後には共有ownerも解放します。入れ子の生成範囲は独立します。
旧対象の削除履歴をUndoで戻さず、削除後の新Bindingは新しい監視世代として扱います。
値・表示同期・検証・Undo・失敗復旧の範囲は各Bindingのままです。

表示用の`input_state`が不要なら`track_input_state=False`のまま使えます。
`edit_connected=True`による接続の編集可否検証やAuto Keyの扱いは変わりません。

## 公開する状態と操作

| API | 内容 |
| --- | --- |
| `value` / `changed` / `view_model` | 代表の確定値と、既存Viewへの接続先 |
| `set_value(value)` | 編集可能な対象へ絶対値を適用し、変更があればboolで返す |
| `apply_representative_value()` | 代表の現在の未丸め実値を他の編集可能な対象へ揃える |
| `is_mixed` | 利用可能な対象の値が代表と異なるか |
| `target_count` / `writable_count` | 登録した対象数と、個別に書込み可能な対象数 |
| `target_states` | 対象順の`tuple[MayaPlugTargetState, ...]` |
| `state_changed` | 対象値、混在、編集可否、追跡時の入力接続状態の変更を引数なしで通知するsignal |
| `edit_failed` | 入力拒否や実行失敗の説明をstrで通知するsignal |
| `refresh()` / `dispose()` | 全対象の再同期とcallbackの明示終了 |

`MayaPlugTargetState`はimmutableな`name`、`is_available`、`is_writable`、
`reason`、`input_state`、`is_locked`、`edit_description`を持ちます。
`name`は同名DAGを区別する属性名です。`reason`は入力できない理由、
`edit_description`は接続属性への入力の意味を示す任意の説明です。
SDKの一時編集やAnimation Layerのキー設定先などをtooltipへ表示できます。
`input_state`は既定では`None`で、`track_input_state=True`を指定したBindingで
`unconnected`・`nonkeyable`・`keyed`・`animated`・`key_altered`・
`driven_key`・`expression`・`animation_layer`・`animation_clip`・`muted`・
`pair_blend`・`constraint`・`connected`の
いずれかになります。`is_locked`は自身かcompound祖先がロックされていれば`True`、
有効な属性でロックがなければ`False`、利用不能な属性では`None`です。
後続の削除・lock・入力接続はその属性だけを入力対象から除外します。
代表が書込み不可の場合は全体の入力を止めます。この場合も`writable_count`は
個別に書込み可能な対象数を示すため、0になるとは限りません。
既定ではアニメーション接続を含む入力接続は、キーを暗黙に変更せず読取り専用です。
bool・float・整数・enumの複数Bindingに`key_animated=True`を渡すと、通常の時間駆動
カーブへ直接接続した属性だけ、値の変更時にAuto KeyのON／OFFにかかわらず
現在時刻のキーを追加・更新できます。
通常属性は従来どおり直接書き込み、stringやその他の入力接続は対象外です。
既定値は`False`で、従来の読取り専用動作を維持します。

## Maya標準に合わせた接続属性への入力

bool・float・整数・enumの複数Bindingに`edit_connected=True`を渡すと、
対応する接続属性へMaya標準の値入力を行います。数値入力、上下操作、Slider、
複数行の一括操作で同じ規則を使います。既定は`False`で、既存利用側の編集可否は
変わりません。stringのBindingにはこの引数を設けません。

```python
binding = MayaFloatPlugsBinding(
    [resolve_float_plug(name, "tx") for name in ("pCube1", "pCube2")],
    edit_connected=True,
    track_input_state=True,
    parent=owner,
)
```

| 接続 | 入力結果 |
| --- | --- |
| 未接続 | 通常の値変更。Auto Key ONでも初めてのカーブは作らない |
| 通常の時間カーブ | Auto Key OFFでは一時値を変更し、ONでは現在時刻のキーを追加・更新する |
| SDK／Driven Key | 一時値を変更する。SDKのキーは更新せず、ドライバー変更や再評価で評価値へ戻る |
| Animation Layer | Mayaが選ぶ編集先へ値入力する。Auto Key ONでは対象レイヤーのキーを追加・更新する |
| constraint、その他の接続 | 入力不可。pairBlend、unitConversion、mute、Time Editor、expressionも対象外 |

整数も同じ経路を使い、公開値は`int`のまま型固有範囲とhard limitを検証します。
Maya標準ではbyte属性をLayerへ登録できず、整数Layerはshort・longが対象です。
既存小数キーと接線は保持し、新規キーを整数型だけの理由でstepへ固定しません。

自身またはcompound祖先のロック、reference、その他の既存の入力不可条件は維持します。
constraintがpairBlendなどを介して対象チャンネルを駆動する場合も入力できません。
SDKを含むLayer合成、複数属性で共有するカーブ、独自の時間入力や回転補間を持つ
カーブも対象外です。未対応の理由は`target_states[].reason`で確認できます。
Animation Layerの選択、ロック、ウェイトやミュートによって編集先と最終出力が変わるため、
入力値と合成後の値が一致するとは限りません。Layerの選択状態を強制変更しません。

対象と接続元の属性・キー・レイヤー変更、時刻移動、Auto Keyの切替に追従します。
`lockNode`によるnode自体のロックはMayaの属性通知が発生しないため、接続属性を扱う
Bindingでは500msごとにロックフラグだけを比較し、変化時だけ表示を再同期します。
この確認は属性値を再評価せず、SDKやAuto Key OFFの一時値を維持します。
監視対象のノードが初めて生じたときにタイマーを作成します。対象がなくなると停止し、
再接続時は同じタイマーを使います。監視callbackとタイマーは`dispose()`で解除・停止します。

`key_animated=True`は既存の「常に時間キーを編集する」APIとして維持します。
Maya標準のAuto Key連動へ移行する場合は、指定を`edit_connected=True`へ置き換えてください。
両方を`True`にすると`ValueError`です。`bdChannelBox`はこの新しい入力方針を使用します。
scene、設定、接続構成を変更する移行処理は不要です。

`bd_util.maya.ui.connected_plug_edit_reason(plug)`は、接続構成がこの値入力方針に
対応するかを確認し、未対応なら説明を、対応可能なら`None`を返します。
ロックやreferenceなども含む最終的な入力可否は`target_states[].is_writable`で確認します。

## 入力接続状態の追跡

5種類の複数Bindingに`track_input_state=True`を渡すと、対象ごとの入力接続状態を
`target_states[].input_state`へ公開します。これは`key_animated`や`edit_connected`と独立しており、
lock・reference・キー編集の可否にかかわらず分類します。値の正本は従来どおりMaya plugです。
単体の`MPlug`を調べる場合は`inspect_plug_input_state(plug, time=...)`も使用できます。

`keyed`は通常時間カーブが直接接続され、指定時刻と厳密に一致するキーがある状態、
`animated`は同じ接続でその時刻にキーがない状態です。サブフレームも区別します。
`key_altered`は現在時刻のplug値がカーブの評価値と異なる状態で、指定時刻が
現在時刻以外ならキー有無だけを判定します。`driven_key`はunitless入力の
アニメーションカーブ、`expression`はexpressionノードの直結です。
`animation_layer`はanimLayerに接続したanimBlendNode、`animation_clip`は
Time EditorのtimeEditorInterpolatorを直結元で判定します。
`muted`は直結するmuteノードのmuteが有効な状態です。解除後はその入力を分類し直します。
`pair_blend`と`constraint`は自身かcompound祖先へ直結する入力ノードの型で判定します。
それ以外の入力接続は`connected`、入力なしでkeyableが無効なら`nonkeyable`、
keyableが有効なら`unconnected`です。
判定に使う`MPlug.sourceWithConversion()`は`unitConversion`を飛ばさず、
変換ノード自身の出力を直結元として返します。そのため特殊なカーブやノードが
`unitConversion`の上流にあっても、現状は`connected`です。
任意の上流ノードを再帰探索しないことで、直接駆動と間接的な依存を混同しません。
変換ノード越しの専用状態が必要になった場合は、
[MPlugの仕様](https://help.autodesk.com/cloudhelp/2026/ENU/MAYA-API-REF/py_ref/class_open_maya_1_1_m_plug.html)を踏まえて透過範囲と通知対象を定め、
Mayaの実接続で検証してください。
ロックは入力接続状態と別に保持し、ロック中も接続の分類は変えません。

追跡中の時間カーブがある間だけ時刻変更とカーブ編集の通知を監視します。
キーの追加・削除で評価値が変わらなくても`state_changed`を通知でき、接続変更、
Undo／Redoでも再読取りします。`dispose()`で追加したcallbackも解除します。
読み取りと通知によってsceneやUndo履歴は変更しません。

`changed`は代表値の変更通知です。代表値を変えず後続だけが変わる入力では、
`state_changed`を用いて混在表示や件数を更新してください。
readonlyの後続に異なる値が残る場合、入力後も`is_mixed`はTrueです。
既存のComboBoxやSpinBoxは未変更の入力をCommandにしません。
表示と同じ値へ揃える操作は、明示的なボタンなどから
`apply_representative_value()`を呼び出してください。
`EnumRadioButtonGroup`は選択済みボタンのクリックもCommandへ渡すため、
現在選択中の項目をクリックして揃えることもできます。

## enum属性群

```python
from bd_util.maya.ui import MayaEnumPlugsBinding, resolve_enum_plug
from bd_util.ui import EnumComboBox, EnumLabel, EnumRadioButtonGroup

binding = MayaEnumPlugsBinding(
    [resolve_enum_plug(name, "rotateOrder") for name in ("pCube1", "pCube2")],
    parent=owner,
)
combo_box = EnumComboBox(binding, parent=widget)
radio_group = EnumRadioButtonGroup(binding, parent=widget)
label = EnumLabel(binding, parent=widget)
binding.set_value(5)  # 編集可能な全対象のrotateOrderをzyxへ設定する
```

`owner`はBindingを所有するQObject、`widget`はViewの親QWidgetです。
生成済みの`node.rotateOrder`など、型付きEnumPlugOperatorの列も指定できます。
scalar enumと配列配下ではないcompound子に対応し、配列・配列要素は対象外です。
標準属性と追加属性を同じAPIで扱います。

全対象で**整数値と項目名の対応**を一致させてください。項目の並び順は一致条件に含めず、
先頭属性の定義順で表示します。構築時の不一致は、ロックされた対象も含めて例外にします。
実行中に利用可能な対象の定義が不一致になった場合は、全体のCommandを無効化します。
不一致の対象は`target_states`の`is_writable=False`と`reason`で確認できます。
定義が再び揃えば入力を再開し、削除済み対象の定義は比較から除外します。
定義そのものや項目名を自動で変更しません。

`writable_count`はロック・接続・定義不一致を除いた対象数です。
代表のロックや定義不一致でグループ全体が停止している間も、0とは限りません。
グループの入力可否は`view_model.set_value_command.can_execute`を参照してください。
定義変更も`state_changed`で通知します。`definition`／`definition_changed`は代表の定義、
`is_mixed`は整数値の混在を示します。

負数・飛び番・未定義の現在値は、[単一enum基盤](enum_binding.md)と同じように保持します。
`set_value()`と`apply_representative_value()`で新たに書き込めるのは定義内の整数だけです。
未定義の代表値を揃える要求は、書込み前に例外にします。
入力直前にも定義を再確認し、先行する書込みのcallbackが後続の定義を変更した場合は
残りの入力を停止して値を復旧します。外部処理が変更した定義の書き戻しは行いません。

Maya属性群が正本なので、Python正本用の`MayaEnumPlugView`は追加接続できません。
同じBindingをQt View間で共有して使用してください。

## string属性群

`MayaStringPlugsBinding`は、同じ型の単一typed string属性をまとめます。
最初の実値を代表に表示し、空文字を有効値として扱います。代表と異なる対象は
`is_mixed`で示し、入力欄には代表の実文字列を表示します。混在の案内は別の
ラベルへ表示してください。

新しい入力は編集可能な対象へ一回のUndoで適用します。stringの書込みには
`setAttr(..., type="string")`を使い、NUL文字は全件の書込み前に拒否します。
代表値と同じ入力でも後続に差分があれば変更し、明示的な同値統一には
`apply_representative_value()`を使います。空文字への明示統一は`set_value("")`です。

既定の`StringLineEdit`は、編集中に後続対象だけが外部変更された場合も競合を示し、
フォーカス移動による書込みを保留します。`follow_source_during_edit=True`を指定すると、
基準・後続の値変更で未確定入力を破棄して基準値を表示します。Enterによる明示確定と
Escapeによる破棄は単一属性と共通です。jointの`.otherType`を題材にしたサンプルとAPIの詳細は
[string binding](string_binding.md#複数のmaya-string属性を一括編集する)を参照してください。

## 表示と入力の分離

構築、`refresh()`、単位変更、外部操作、Undo／Redo、混在状態の更新では
Maya属性へ書き戻しません。`changed`を別属性の書込みへ接続して同期させる構成は
不要です。選択変更で対象を変える場合は古いBindingを`dispose()`し、作り直します。
対応するViewは`set_source(new_binding)`で再利用できます。
旧通知・未確定入力・連続編集の取消と、保持するView設定は
[Viewの入力元の付け替え](README.md#viewの入力元の付け替え)を参照してください。

floatの公開単位は単一属性Bindingと同じで、距離はcm、角度はdegreeです。
表示の単位・hard min/maxは先頭属性の`FloatPresentation`を保ちます。
後続の範囲に合わせて表示をクランプせず、代表の実値をそのまま確認できます。

入力時は編集可能な全対象のhard min/max、有限値、float32の格納範囲を
**書込み前に**検証します。後続の範囲に違反する入力は`edit_failed`で説明し、
例外を送出します。silent clampや一部の対象だけへの範囲内適用は行いません。
Sliderに代表の範囲を使った場合もこの検証は同じです。
soft limitは入力制限に使いません。

## 異なる属性群を一操作で編集する

複数行の値をまとめて確定する場合は、`bd_util.maya.ui.apply_plugs_values()`へ
型付きの入力を並べます。一つの`MayaFloatPlugsBinding`では単位種別を揃えたまま、
Binding間では距離・角度・単位なしの数値、byte・short・long、bool、enum、stringを混在できます。

```python
from bd_util.maya.ui import (
    MayaArithmeticEdit,
    MayaEditSession,
    MayaFloatOffsetEdit,
    MayaFloatRoundEdit,
    MayaFloatValueEdit,
    apply_plugs_values,
)

# tx_bindingとrx_bindingは、それぞれの行が所有するMayaFloatPlugsBinding
display_value = 5.0
changed = apply_plugs_values(
    [
        MayaFloatValueEdit(
            tx_binding,
            tx_binding.view_model.presentation.from_display(display_value),
        ),
        MayaFloatValueEdit(
            rx_binding,
            rx_binding.view_model.presentation.from_display(display_value),
        ),
    ]
)

# 各行の値の差を保ち、公開単位で同じ増減量を加える
apply_plugs_values(
    [
        MayaFloatOffsetEdit(tx_binding, 1.0),
        MayaFloatOffsetEdit(rx_binding, 1.0),
    ]
)

# 各属性の実値を現在の表示単位で小数2桁へ個別に四捨五入する
apply_plugs_values(
    [MayaFloatRoundEdit(tx_binding, 2), MayaFloatRoundEdit(rx_binding, 2)]
)

# 各ノードの距離を2倍、角度を半分にする
apply_plugs_values(
    [
        MayaArithmeticEdit(tx_binding, "*=", 2),
        MayaArithmeticEdit(rx_binding, "/=", 2),
    ]
)
```

`MayaBoolValueEdit(binding, bool)`、`MayaFloatValueEdit(binding, float)`、
`MayaIntValueEdit(binding, int)`、`MayaIntOffsetEdit(binding, int)`、
`MayaFloatOffsetEdit(binding, float)`、`MayaFloatRoundEdit(binding, int)`、
`MayaArithmeticEdit(binding, operator, operand)`、
`MayaEnumValueEdit(binding, int)`、
`MayaStringValueEdit(binding, str)`を受け取り、
union型は`MayaPlugsValueEdit`です。
値は各Bindingの公開単位で指定します。画面の同じ数値を入力する場合は、上記のように
**各行の**`presentation.from_display()`を使用してください。距離がm、角度がradの
表示でも、それぞれ画面上で5になります。各行の未丸め代表値へ揃える場合は、
対応するEditへその行の`binding.value`を渡します。
整数のValueEditは全対象を同じ整数へ揃え、OffsetEditは各対象の現在値へ整数差分を加えます。
型固有の範囲と属性のhard limitを、書込み前に全対象で検証します。
`MayaFloatRoundEdit`は各plugの未丸め実値を現在の表示単位へ変換し、
小数`decimals`桁で十進の四捨五入を行ってから公開単位へ戻します。
0桁は整数へ丸め、端数がちょうど半分なら正負ともゼロから遠い方向へ進めます。
小数桁数は0～323を受け付け、負のゼロは0へ正規化します。

`MayaArithmeticEdit`は`MayaFloatPlugsBinding`・`MayaIntPlugsBinding`の各属性で
評価済みの実値を読み、`calculate_arithmetic`で個別に計算します。加減算（`+=`・`-=`）では
距離をcm、角度を度、整数の増減量を整数で渡します。乗除算（`*=`・`/=`）では
単位のない整数または小数を使い、整数属性の結果は最も近い整数に丸めます。
ちょうど中間は0から遠ざかる方向に丸めるため、5と−5に`*=0.5`を適用すると3と−3になります。
0除算、非有限値、格納範囲やhard limitの超過がある場合は全行を変更しません。
`edit_connected=True`では通常の値入力と同様、[時間カーブ・Animation Layer・SDKの入力規則](#maya標準に合わせた接続属性への入力)に従います。

利用側は選択行と入力可能な行を決め、明示入力だけをこのAPIへ渡します。
APIは全要求の型・範囲・enum定義・stringのNULを実書込み前に検証し、対象群をまたぐ差分を
一回のUndoで適用します。空入力・全て同値の入力はFalseを返し、Undoを追加しません。
同じBindingまたは同じplugを二度含む要求は、無変更の対象も含めて変更前に拒否します。
各行の後続readonly属性は既存仕様どおり除外します。代表が削除・lock・接続・
enum定義不一致などで編集不可の場合は、他行も含めて例外で停止します。

各書込み直前にも状態・範囲・単位・enum定義を確認し、途中失敗では先に成功した
別行も含めて今回の入力を復旧します。対象の外部lockやenum定義を自動で元に戻しません。
復旧にも失敗した場合は`ExceptionGroup`を送出し、各Bindingの`edit_failed`へ通知します。

`enum_validation`の既定は`"per_write"`で、各書込み前にそのenum属性群の全定義を
再確認します。多数対象の同期的な一括入力では、
`apply_plugs_values(edits, enum_validation="operation")`を明示できます。
この場合の定義検証は次の順です。

1. 開始時に全enum対象の整数値と項目名の対応を新しく取得し、比較元として固定する。
2. 各書込み直前に、その行の基準と書込み対象の定義を再取得して開始時と比較する。
3. 終了時に全行の全enum対象を再取得して開始時と比較する。
   lockなどでreadonlyの対象と、同値のため書き込まなかった対象も含める。

各段階内の対象値と定義の検証は、共通の書込み計画で一度だけ行います。
代表側の定義比較、対象の接続確認、対象値と定義の検証の順に進み、段階をまたぐ
検証結果は使い回しません。scalar値Pasteは一時Storeの代表と対象が同一のため、
独立した代表側のenum再検証を重ねず、接続確認後の共通処理で対象定義と値を確認します。
開始・終了時の全対象照合と、同値で未書込みの対象の検証も維持します。
定義と接続が同時に変わった場合は、接続変化やそれに伴う
状態変化を先に報告することがありますが、いずれも今回の値とキーの復旧を行います。

全対象が同じ新しい定義へ変わった場合も、開始時と違えば失敗にします。
各確認では実定義を新しく解析し、`enumName`文字列が同じでも値と項目名の割当変更を
確認します。`getAddAttrCmd()`の文字列署名やmin/maxだけで確認を省略しません。
後続・既適用・readonly・別行の定義変更は、既定方式より発見が遅れる場合があります。
終了確認も書込みと同じUndo／例外復旧処理内で行い、不一致なら今回の値とキーの復旧を
試みます。外部callbackの副作用や外部が変更した定義は復旧対象外です。
外部変更で復旧できない場合は成功扱いせず、復旧失敗も通知します。
この指定はそのAPI呼出しだけに適用し、Binding単独の入力と後続操作の既定を変更しません。

複数行にまたがる連続ドラッグでは、開始済みの`MayaEditSession`を
`apply_plugs_values(..., edit_session=session)`へ渡し、操作終了時に`finish()`すると、
各位置の一括入力を1回のUndoへまとめられます。

`FloatSpinBox.setValueRequestHandler()`、`FloatSpinBox.setStepRequestHandler()`、
`FloatSlider.setValueRequestHandler()`、`BoolCheckBox.setValueRequestHandler()`、
`EnumComboBox.setValueRequestHandler()`、`StringLineEdit.setValueRequestHandler()`へ
関数を設定すると、既存Viewの入力を利用側で処理できます。
関数がTrueを返した入力は元のViewModelへ重ねて渡しません。Sliderの`editStarted`と
`editFinished`を編集セッションの開始・終了へ接続できます。未設定時の既存入力は変わりません。

## 属性名のドラッグ編集と正負反転

[`ValueDrag`](README.md#valuedragによる属性名のドラッグ編集)が通知する段数・真偽値・倍率を、
`MayaPlugsDragEdit`で各対象の開始値に適用できます。1回のドラッグにつき1つ作成し、
解放時は`commit()`、Escや対象変更時は`cancel()`で必ず終了してください。

```python
from bd_util.maya.ui import (
    MayaPlugsDragEdit,
    can_negate_plugs_values,
    negate_plugs_values,
)

rows = [tx_binding, rx_binding]
drag = MayaPlugsDragEdit(rows, steps=[0.1, 5.0])
try:
    drag.preview_steps(1)  # X移動を0.1cm、X回転を5度増やす
    drag.preview_steps(3)  # 開始値から0.3cm、15度増やす
    changed = drag.commit()
finally:
    drag.cancel()  # 確定済みなら何もしない

if can_negate_plugs_values(rows):
    negate_plugs_values(rows)
```

- 数値の`steps`は各行の正の刻み幅です。距離はcm、角度は度、整数行は整数で渡します。
  `preview_steps(n)`は各属性の上下限で止まります。
- 倍率編集には`steps`を省略できます。`minimum`と`maximum`は全属性に共通の倍率範囲で、
  制限がない側は`None`です。`preview_factor(factor)`は正の倍率をこの範囲に収め、
  適用した倍率を返します。整数の丸めは数値欄への乗算入力と同じです。
- 列挙の`preview_steps(n)`は各行の表示順で移動し、先頭・末尾で止まります。
  定義にない開始値は維持します。真偽値の`preview_bool(None)`は混在していた開始値へ戻します。
  数値・列挙・真偽値は操作ごとに種類を揃えてください。
- `can_negate_plugs_values`は反転できる0以外の数値が1つでもあれば`True`を返します。
  `negate_plugs_values`はロックなどで編集できない対象や反転結果が範囲外の数値を除き、
  変更を1回のUndoにまとめます。

仮反映ではMPlugに直接書き込み、接続属性では書き込み中だけAuto Keyを抑制します。
確定時に各開始値へ戻してから[通常の一括入力](#異なる属性群を一操作で編集する)の処理で
最終差分を検証します。通常キー・Animation Layer・SDKへの入力規則も共通です。
取消時や最終値が開始値と同じ場合はUndo履歴を増やしません。
外部で変更・削除・ロックされた値、時刻移動によって再評価された時間入力は上書きしません。

### 工程4-11 ラダーからの入力

`bdChannelBox` の値編集モードでは、
[共通ラダー](README.md#工程4-11-ドラッグ中のラダー)の段が変わっても
1回のドラッグに対する `MayaPlugsDragEdit` を維持します。
上の例は複数の単位を扱える汎用APIの例です。ツールの左ドラッグでは従来どおり
操作元と同じ型・単位の行を選び、各行の増減量を開始時の実値に適用します。
中ドラッグは単位を問わず全対象に共通する正の倍率を使います。

`preview_deltas()` は構築時のBindingと同じ順で、各行の開始値からの累積増減量を受け取ります。
`steps` は省略できます。距離はcm、角度は度、整数行には整数を指定します。
次の例ではXとYの刻み幅を途中で1と0.5から0.1と0.05へ変え、最後に各ノードの
X移動を3.2 cm、Y移動を1.6 cm増やします。

```python
drag = MayaPlugsDragEdit([tx_binding, ty_binding])
try:
    drag.preview_deltas((3.0, 1.5))
    drag.preview_deltas((3.2, 1.6))
    changed = drag.commit()
finally:
    drag.cancel()
```

各ノードの属性ごとに上下限で止まります。増減量が0の行は各開始値へ戻ります。
行数や型、数値が不正なら書込み前に例外を送出します。乗算では `minimum` と `maximum` を
`ValueDrag.set_factor_range()` に渡し、`factor_changed` の累積倍率を `preview_factor()` に渡します。

段の切り替えではBindingのStep、保存済みの個人設定、属性の実値を変更しません。
横移動時の仮反映、Auto Keyの抑制、アニメーションレイヤーへの確定、取消と外部変更の扱いは
従来の規則を保ちます。共通部品からツールの選択状態や設定を直接参照しません。

### 工程4-12 入力欄からの選択

工程4-12-6-3で、bdCtrlShpEditorは [`AttributeRowSelection`](README.md#属性名の複数選択)、
bdChannelBoxは [`FieldSelectionDrag`](README.md#tab移動と入力欄からの範囲選択) を使い、
値欄やStep欄の縦ドラッグで複数行を選択できるようにしました。bdChannelBoxでは
Stringの文字欄と、数値入力中に一時表示する一括入力欄も対象です。

縦方向に決まると、選択変更前に開始行の下書きを `MayaAttributeRow.discard_pending_input()`
で破棄します。bdChannelBoxの一時欄では確定済みの表示値に戻して編集済みの印を消し、
その欄で新しい入力を待ちます。例えばXに `9` と入力したままZまで縦に選択すると、
X・Y・Zの値は変わりません。そのまま `5` を入力して確定すると、3行に5が適用されます。
選択だけでは `MayaPlugsDragEdit` による仮反映を開始せず、Undo履歴も増えません。

どの列で離しても、押し始めた欄で次の入力を受け付けます。値欄では既存の型・単位・
編集可否の規則に従います。Stepの設定は、選択範囲のうちStep欄を持つ行だけに適用します。
例えばXのStepが1、YのStepが2のとき、XのStep欄からYまで選び、`1` と再入力して
確定すると `step_changed` の通知を受けてYも1になります。Stepの設定はMayaの属性値と
Undo履歴に影響しません。

縦の範囲選択中は [`FieldTextSelection`](README.md#tab移動と入力欄からの範囲選択) で
編集対象の文字を全選択します。選択範囲が縮むと外れた欄の強調を解除し、入力開始後も
他の行の文字は選択されたままです。数値の直接入力と四則演算で対象が異なる場合は、
ツールが演算子に応じて表示対象を更新します。Enterで確定したら次の通常入力の対象へ戻し、
新しい表示文字を全選択します。Enterで一時入力欄を閉じたら、元の値欄にフォーカスを戻します。
入力欄から範囲を選んだ場合だけ、続けて `begin()` と `set_targets()` を呼びます。
文字選択には既存の入力欄と取得済みの属性情報を使います。
選択表示のためにBindingを再接続したり、Mayaへ値を照会したりする必要はありません。

## Undo、失敗復旧、終了

bool・enum・数値・stringの確定は対象群をまとめてUndo一回になります。
floatのドラッグは、各位置を全対象へ即時反映し、全ドラッグをUndo一回にまとめます。
全てが同じ格納値になる要求では書込みやUndoを追加しません。
代表と同値でも後続に差分がある場合は、一括入力を実行します。

適用途中で失敗した場合、今回の入力で変更した対象を同じUndo chunk内で
元へ戻します。`edit_connected=True`ではAuto Keyで追加・更新されたキーも復旧します。
ドラッグでは直前の成功した位置を維持し、ドラッグを終了します。
復旧処理も失敗する外部変更があった場合は、元の失敗と復旧失敗を
`ExceptionGroup`として通知します。復旧に成功した失敗操作は、値を変えない
Undo項目として残る場合があります。既存のUndo履歴を削除して隠しません。

callbackはBinding内でnodeごとにまとめ、各callbackへそのnodeの対象だけを渡します。
複数選択でも通知のたびに全nodeの対象を走査しません。同じnodeの複数属性も維持します。
dirty通知は対象plugとcompound祖先だけを照合し、関係するBindingの再読取りを
次のQt event loopへ集約します。無関係な属性のdirtyでは値・編集可否・ViewModelを更新しません。
接続先の再計算やアニメーションによるdirtyも同じ対象判定で同期します。
単位変更・Undo／Redo・明示的な`refresh()`では従来どおり全対象を再同期します。
対象削除は無効状態として保持し、削除Undoや同名再作成へ自動再接続しません。
明示終了・Qt ownerの破棄・Maya終了でcallbackと開いているUndoを解除します。
選択変更やWindow closeを所有するcontrollerは、Viewを破棄する前にBindingを終了させてください。

## 検証

既存のノードを使うenumサンプルです。起動時に値を揃えたり、ノードを作成・削除したりしません。

```python
from bd_util._sample.maya.ui.enum_sample import maya_plugs

window = maya_plugs.show(["pCube1", "pCube2"])
# 追加属性の場合: maya_plugs.show(["settingsA", "settingsB"], "mode")
```

ComboBox・RadioButtonGroup・Labelに加え、混在、編集可能件数、対象ごとの除外理由を表示します。
「代表値に揃える」は明示入力、Refreshは読取り専用です。`maya_plugs.dispose()`で終了します。

- `tests/maya/ui/test_plugs_binding.py`: 無書込み初期表示、混在、同値揃え、範囲、
  単位、lock・接続、単発・連続Undo、部分失敗の復旧、削除とcallback解放。
- `tests/ui/test_plugs_binding_views.py`: 既存ComboBox・SpinBox・Sliderとの接続。
- `tests/ui/test_value_request_handlers.py`: 既存Viewから外側への値・上下・連続入力の委譲。
- `tests/typecheck/maya_plugs_binding_contract.py`: 状態APIと既存Viewへの受け渡し型。
- `tests/maya/ui/test_plugs_value_edits.py`: 異単位・異種・複数行の一括入力、全件事前検証、
  readonly、重複拒否、一回Undo、全行の失敗復旧。
- `tests/maya/ui/test_enum_operation_validation.py`: 1000カスタムenumの定義取得回数とUndo／Redo、
  途中・終了時の定義変更、readonly・同値・別行の対象、全員が同じ新定義への変更、
  raw文字列が同じ割当変更、値の復旧と復旧失敗、呼出し終了後の既定検証への復帰。
- `tests/typecheck/maya_plugs_value_edits_contract.py`: 型付き入力とunionの補完契約。
- `tests/maya/ui/test_enum_plugs_binding.py`: enum定義の一致・変更、未定義値、混在、Undo、途中失敗、寿命。
- `tests/maya/ui/test_plugs_binding_notifications.py`: 無関係なdirtyによる再読取りの抑止、
  接続先・計算出力・時間変更の同期、親compound、同一nodeの複数対象、削除と遅延同期の終了。
- `tests/ui/test_enum_plugs_binding_views.py`: enum Viewの共有、同値選択、複数プラグのサンプル。
- `tests/typecheck/enum_binding_contract.py`: enum属性群の値・状態・Viewへの受け渡し型。

開発中はtargeted pytest、最終確認は`scripts/verify.cmd`を使用します。
