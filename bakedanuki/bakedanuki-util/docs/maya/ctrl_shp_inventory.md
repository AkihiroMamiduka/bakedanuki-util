# 工程6-1 本体32形状の属性構成と互換性

[形状の拡充](ctrl_shp.md#第6段階-形状の拡充)に向け、Maya 2025・2026・2027 の
`mayapy` で各年の `bdUtilNodes.mll` を読み、通常版32型・変形版32型を生成して調べました。
[検証手順](node_operator/testing.md#工程6-1-本体64型の属性照合)で照合した定義は3世代で一致しました。
Gallery とフォーカス2型は対象外です。ここでは属性の互換性を扱い、置換動作は工程6-3以降で確認します。

- 通常版は **10通りの構成**です。末端属性のロングネームは全体で **80種類**、全形状共通で **30種類** です。
- 同名の末端は全て型・単位・既定値・上下限が一致します。**親が違う Scale の4項目**と
  **項目名の集合が違う `partType`** は個別に扱います。
- 通常版と変形版で共通部分の構成は同じです。**軸カラー4形状の変形版は Scale 専用**です。

## 形状別の構成

表の項目数は通常版のチャンネルボックスの末端と、継承した DrawOverride の7項目を合計したものです。
区切り、Compound の親、変形入力を含めません。構成は区切りごとの末端名とその順序で分類します。
右端は実際に存在する区画と値の違いです。

| 組 | 形状名 | 項目数 | 構成 |
| --- | --- | ---: | --- |
| A | Cube、Sphere、Octahedron、Cylinder、Capsule、SquareArrowAxial、DiamondArrowAxial、CircleArrowAxial、ArrowSpatial、SquareArrowSpatial、DiamondArrowSpatial、CircleArrowSpatial | 77 | Cube の全区画 |
| B | Square、Circle、Diamond、Triangle、ArrowPlanar、SquareArrowPlanar、DiamondArrowPlanar、CircleArrowPlanar | 67 | A から `axisSwap` を除き、Offset 5項目、Scale 4項目 |
| C | Line | 54 | B の Offset は軸1のみ。Scale 区画と `geoScale`・`axisScale` なし |
| D | CrossLine | 63 | B から Scale 区画を除く |
| E | CrossLine3Axis | 64 | D の Offset を6項目に変更 |
| F | ColorCube | 71 | A から `geoRotate`・`axisRotate` を除く |
| G | ColorCornerCube | 72 | F の Axis の末尾に `cornerWidth` を追加 |
| H | ColorCrossLine3Axis、ColorSphere | 59 | F から Scale 区画を除く |
| I | ArcRadial、ArcAxial、CrossArcRadial、CrossArcAxial | 59 | B の Scale の次に `arcAngle` の区画。Fin、GuideLine、`partMainSize`・`partSubSize`、`finTmp`・`guideTmp` なし。`partType` に `AtApex` を追加 |
| J | Gear | 54 | B から Part、GuideLine、`partTmp`・`guideTmp` を除く |

### 区画と末端の順序

`cmds.listAttr(channelBox=True)` の順に読み、`_` だけの属性で区切ります。
Cube の末尾は下線11個の区切りが9個の区切りより先に来ます。下線の数で並べ替えると順序が変わります。
下表の `XYZ` と `123` はそれぞれ3成分を表します。

| 区画 | 末端の順序と差分 |
| --- | --- |
| Axis | `axis1`、`axis2`、A・F・G・H のみ `axisSwap`、G のみ `cornerWidth` |
| Offset | 6項目は `offset1P`、`offset1N`、`offset2P`、`offset2N`、`offset3P`、`offset3N`。5項目では軸2が `offset2` のみ。Line は先頭2項目だけ |
| Scale | 12項目は `scale1P2`、`scale1P3`、`scale1N2`、`scale1N3`、`scale2P1`、`scale2P3`、`scale2N1`、`scale2N3`、`scale3P1`、`scale3P2`、`scale3N1`、`scale3N2`。4項目の構成は下記参照 |
| 円弧のみ | `arcAngle` |
| Fin | `fin`、`finType`、`finOffsetH`、`finScaleW` |
| Part | `part`、`partShape`、`partType`、`partOffset`、`partSize`、`partMainSize`、`partSubSize`、`partScaleL`、`partScaleW`、`partScaleH` |
| Wide | `wide`、`wideWidth` |
| GuideLine | `guideLine` |
| OffsetLine | `offsetLine` |
| Transform | `rootSize`、`geoOffsetXYZ`、`geoRotateXYZ`、`geoScaleXYZ`、`axisOffset123`、`axisRotate123`、`axisScale123`、`size` |
| Template | `bodyTmp`、`rateTmp`、`invertTmp`、`partTmp`、`finTmp`、`guideTmp`、`offsetTmp` |
| Draw | `drawOnTop`、`transparency`、`drawStyle`、`drawWidth` |
| DrawOverride（継承） | `overrideEnabled`、`overrideRGBColors`、`overrideColor`、`overrideColorR`、`overrideColorG`、`overrideColorB`、`overrideColorA` |

本体の全設定のうち接続可能なのは `drawOnTop`、`transparency`、`drawWidth` と DrawOverride の7項目です。
変形入力は別途扱います。軸カラーでもこの7項目を保持できます。固定の軸色と設定値の表示は区別します。

## 形状間で共有できる値

全496組を比較しました。表は両方に存在し、型と単位が一致する末端の数です。
行・列は[構成表](#形状別の構成)の組に対応します。対角はその構成の項目数です。
`partType` は共通の選択肢がある場合に1項目と数えています。

| 組 | A | B | C | D | E | F | G | H | I | J |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 77 | 66 | 54 | 62 | 64 | 71 | 71 | 59 | 57 | 53 |
| B | 66 | 67 | 54 | 63 | 62 | 60 | 60 | 56 | 58 | 54 |
| C | 54 | 54 | 54 | 54 | 54 | 48 | 48 | 48 | 45 | 41 |
| D | 62 | 63 | 54 | 63 | 62 | 56 | 56 | 56 | 54 | 50 |
| E | 64 | 62 | 54 | 62 | 64 | 58 | 58 | 58 | 53 | 49 |
| F | 71 | 60 | 48 | 56 | 58 | 71 | 71 | 59 | 51 | 47 |
| G | 71 | 60 | 48 | 56 | 58 | 71 | 72 | 59 | 51 | 47 |
| H | 59 | 56 | 48 | 56 | 58 | 59 | 59 | 59 | 47 | 43 |
| I | 57 | 58 | 45 | 54 | 53 | 51 | 51 | 47 | 59 | 49 |
| J | 53 | 54 | 41 | 50 | 49 | 47 | 47 | 43 | 49 | 54 |

例えば **Cube → Circle** は77項目中66項目が共通です。Cube 固有の11項目は
`axisSwap`、`offset2P`・`offset2N` と Scale の8項目です。Circle 側だけの `offset2` は別に保持します。
同じ54項目の Line と Gear でも共通なのは41項目です。項目数や表示位置で値を対応付けると誤ります。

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
