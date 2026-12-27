# 工程6-1 本体32形状の属性構成と互換性

[形状の拡充](ctrl_shp.md#第6段階-形状の拡充)に向け、Maya 2025・2026・2027 の
`mayapy` で各年の `bdUtilNodes.mll` を読み、通常版32型・変形版32型を生成して調べました。
[検証手順](node_operator/testing.md#工程6-1-本体64型の属性照合)で照合した定義は3世代で一致しました。
Gallery とフォーカス2型は対象外です。

**工程6-15-6の再集計**　工程6-1で管理していた DrawOverride の7項目に、Maya から継承する
`overrideDisplayType` を加えました。全64型に共通するため、各型の管理項目数と形状間で
共有できる項目数はそれぞれ1増えます。以下の表は追加後の値です。

**工程6-15-8の区画変更**　ColorCornerCube の両版で、Axis の末尾にあった `cornerWidth` を
[Corner 区画](ctrl_shp.md#colorcornercube-の-corner-区画)に移しました。区切りが1つ増え、末端の数と各形状との共通項目数は変わりません。

- 通常版は **10通りの構成**です。末端属性のロングネームは全体で **81種類**（旧80種類）、
  全形状共通で **31種類**（旧30種類）です。
- 同名の末端は全て型・単位・既定値・上下限が一致します。**親が違う Scale の4項目**と
  **項目名の集合が違う `partType`** は個別に扱います。
- 通常版と変形版で共通部分の構成は同じです。**軸カラー4形状の変形版は Scale 専用**です。

## 形状別の構成

各型のチャンネルボックスの末端と、継承した DrawOverride の8項目を合計します。
区切り、Compound の親、接続専用の変形入力は含めません。変形版は軸カラー4形状を除き、
`deformType` が1項目加わります。32形状の合計は通常版2,224項目、変形版2,252項目です。
構成は区切りごとの末端名とその順序で分類します。

| 組 | 形状名 | 通常版 | 変形版 | 構成 |
| --- | --- | ---: | ---: | --- |
| A | Cube、Sphere、Octahedron、Cylinder、Capsule、SquareArrowAxial、DiamondArrowAxial、CircleArrowAxial、ArrowSpatial、SquareArrowSpatial、DiamondArrowSpatial、CircleArrowSpatial | 78 | 79 | Cube の全区画 |
| B | Square、Circle、Diamond、Triangle、ArrowPlanar、SquareArrowPlanar、DiamondArrowPlanar、CircleArrowPlanar | 68 | 69 | A から `axisSwap` を除き、Offset 5項目、Scale 4項目 |
| C | Line | 55 | 56 | B の Offset は軸1のみ。Scale 区画と `geoScale`・`axisScale` なし |
| D | CrossLine | 64 | 65 | B から Scale 区画を除く |
| E | CrossLine3Axis | 65 | 66 | D の Offset を6項目に変更 |
| F | ColorCube | 72 | 72 | A から `geoRotate`・`axisRotate` を除く |
| G | ColorCornerCube | 73 | 73 | F の Scale と Fin の間に Corner 区画を追加 |
| H | ColorCrossLine3Axis、ColorSphere | 60 | 60 | F から Scale 区画を除く |
| I | ArcRadial、ArcAxial、CrossArcRadial、CrossArcAxial | 60 | 61 | B の Scale の次に `arcAngle` の区画。Fin、GuideLine、`partMainSize`・`partSubSize`、`finTmp`・`guideTmp` なし。`partType` に `AtApex` を追加 |
| J | Gear | 55 | 56 | B から Part、GuideLine、`partTmp`・`guideTmp` を除く |

### 区画と末端の順序

`cmds.listAttr(channelBox=True)` の順に読み、`_` だけの属性で区切ります。
末尾の Template と Draw の区切りは、Cube で下線11個・9個、ColorCornerCube で11個・10個の順です。
下線の数で並べ替えると順序が変わります。
下表の `XYZ` と `123` はそれぞれ3成分を表します。

| 区画 | 末端の順序と差分 |
| --- | --- |
| Axis | `axis1`、`axis2`、A・F・G・H のみ `axisSwap` |
| Offset | 6項目は `offset1P`、`offset1N`、`offset2P`、`offset2N`、`offset3P`、`offset3N`。5項目では軸2が `offset2` のみ。Line は先頭2項目だけ |
| Scale | 12項目は `scale1P2`、`scale1P3`、`scale1N2`、`scale1N3`、`scale2P1`、`scale2P3`、`scale2N1`、`scale2N3`、`scale3P1`、`scale3P2`、`scale3N1`、`scale3N2`。4項目の構成は下記参照 |
| Arc（I のみ） | `arcAngle` |
| Corner（G のみ） | `cornerWidth` |
| Fin | `fin`、`finType`、`finOffsetH`、`finScaleW` |
| Part | `part`、`partShape`、`partType`、`partOffset`、`partSize`、`partMainSize`、`partSubSize`、`partScaleL`、`partScaleW`、`partScaleH` |
| Wide | `wide`、`wideWidth` |
| GuideLine | `guideLine` |
| OffsetLine | `offsetLine` |
| Transform | `rootSize`、`geoOffsetXYZ`、`geoRotateXYZ`、`geoScaleXYZ`、`axisOffset123`、`axisRotate123`、`axisScale123`、`size` |
| Template | `bodyTmp`、`rateTmp`、`invertTmp`、`partTmp`、`finTmp`、`guideTmp`、`offsetTmp` |
| Draw | `drawOnTop`、`transparency`、`drawStyle`、`drawWidth` |
| DrawOverride（継承） | `overrideEnabled`、`overrideRGBColors`、`overrideColor`、`overrideColorR`、`overrideColorG`、`overrideColorB`、`overrideColorA`、`overrideDisplayType` |

本体の全設定のうち接続可能なのは `drawOnTop`、`transparency`、`drawWidth` と DrawOverride の8項目です。
変形入力は別途扱います。軸カラーでもこの8項目を保持できます。固定の軸色と設定値の表示は区別します。
`overrideDisplayType` は `0 Normal`（初期値）、`1 Template`、`2 Reference` の列挙属性です。
シェイプ全体の表示タイプを指定し、線の一部を調整する Template 区画とは独立しています。

## 形状間で共有できる値

通常版32形状の全496組を比較しました。表は両方に存在し、型と単位が一致する末端の数です。
行・列は[構成表](#形状別の構成)の組に対応します。対角はその構成の項目数です。
`partType` は共通の選択肢がある場合に1項目と数えています。

| 組 | A | B | C | D | E | F | G | H | I | J |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 78 | 67 | 55 | 63 | 65 | 72 | 72 | 60 | 58 | 54 |
| B | 67 | 68 | 55 | 64 | 63 | 61 | 61 | 57 | 59 | 55 |
| C | 55 | 55 | 55 | 55 | 55 | 49 | 49 | 49 | 46 | 42 |
| D | 63 | 64 | 55 | 64 | 63 | 57 | 57 | 57 | 55 | 51 |
| E | 65 | 63 | 55 | 63 | 65 | 59 | 59 | 59 | 54 | 50 |
| F | 72 | 61 | 49 | 57 | 59 | 72 | 72 | 60 | 52 | 48 |
| G | 72 | 61 | 49 | 57 | 59 | 72 | 73 | 60 | 52 | 48 |
| H | 60 | 57 | 49 | 57 | 59 | 60 | 60 | 60 | 48 | 44 |
| I | 58 | 59 | 46 | 55 | 54 | 52 | 52 | 48 | 60 | 50 |
| J | 54 | 55 | 42 | 51 | 50 | 48 | 48 | 44 | 50 | 55 |

例えば **Cube → Circle** は78項目中67項目が共通です。Cube 固有の11項目は
`axisSwap`、`offset2P`・`offset2N` と Scale の8項目です。Circle 側だけの `offset2` は別に保持します。
同じ55項目の Line と Gear でも共通なのは42項目です。項目数や表示位置で値を対応付けると誤ります。

### 互換判定で注意する差

- **Scale の親**　A・F・G の14形状では `double2` の子、B・I・J の13形状では
  `scale1P3`、`scale1N3`、`scale3P1`、`scale3N1` の順で独立した `double` です。
  182組で親が異なります。例えば `scale1P.scale1P3` と `scale1P3` は同名の末端として扱い、
  読み書きにはそれぞれの型の `attr_path` を使います。他の5形状にはこの区画がありません。
- **Part の列挙項目**　27形状の `partType` は `0 AtEnd`・`1 AtEnds`、
  円弧4形状はさらに `2 AtApex` を持ちます。108組で項目が異なります。Gear には Part がありません。
  [項目名の引き継ぎと一時保持](ctrl_shp.md#属性構成と形状間の互換性)を適用します。
- **Cube にない末端**　`offset2` は `doubleLinear`、既定値 0 cm、上下限なしです。
  `cornerWidth` は `doubleLinear`、既定値 0.2 cm、下限 0 cm です。
  `arcAngle` は `doubleAngle`、既定値 180°、範囲 0～360° です。NodeOperator が持つ
  角度の既定値はラジアンなので、度に換算して照合します。
- **値と外観**　同じ値でも形状によって見た目は変わります。例えば Capsule の軸方向の
  オフセットは両端の半球の中心を決め、ColorCube は一部の倍率を絶対値で描画します。
  設定の取得にはプラグの値を使い、変形前の範囲は工程6-6で形状ごとに検証します。

## 変形版の2種類

| 対象 | チャンネルボックスの追加区画 | 接続入力（複合親を含む） |
| --- | --- | --- |
| A～E・I・J の28形状 | 先頭に `deformType`。Matrix・Scale・Quat・Rotate の順で既定値は Matrix | `deformMatrix`、`deformScale` と XYZ、`deformQuat` と XYZW、`deformRotate` と XYZ、`deformRotateOrder` の15プラグ |
| F～H の軸カラー4形状 | 追加なし。Scale 専用 | `deformScale` と XYZ の4プラグ |

変形版の判定にはノード型を使います。`deformType` の有無だけでは軸カラーの両版を区別できません。
形状調整用の Scale 区画と接続入力の `deformScale` も独立しています。
例えば ColorSphere には Scale 区画がなく、変形版には `deformScale` があります。

後続の工程では、型ごとに変形タイプを選べるか、どの接続先が存在するかを確認します。
軸カラーの取得・復元で存在しない `deformType` を照会せず、Scale だけを扱います。
他の入力を持つ形状との往復、手動切断、本体からフォーカスへのコピーは、
元の変形タイプや退避した配線を意図せず失わないかを検証します。
