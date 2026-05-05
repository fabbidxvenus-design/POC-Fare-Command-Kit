# JIGS-TMS（住宅配送システム） 画面仕様書

## 表紙

- **システム名**: JIGS-TMS（住宅配送システム）
- **機能名**: 送り状配車編集
- **画面ID**: Jbus5300
- **年月日**: 2026-03-30
- **会社名**: Fabbi
- **作成者**: FARE (AI Reverse Engineering)
- **承認者**: {承認者名}

---

## 改訂履歴

| 版数 | 日付 | 関連機能 | 変更内容 | 変更者 | 備考 |
| ---- | ---- | -------- | -------- | ------ | ---- |
| 1.0 | 2026-03-30 | (-) | 新規作成 | FARE | Legacy: OkurijoHaisyaEditView.mxml, OkurijoHaisyaEditAction.as, OkurijoHaisyaEditSearchValidator.mxml, OkurijoHaisyaEditOkurijoListValidator.mxml, OkurijoHaisyaEditHaisyaListValidator.mxml, OkurijoHaisyaEditLogicImpl.java |

---

## 画面一覧

1. [送り状配車編集](#1-送り状配車編集)

---

## 画面処理遷移図

```mermaid
flowchart LR
    Menu[メインメニュー] -->|業務メニュー選択| Current[送り状配車編集<br/>Jbus5300]
    Current -->|参照検索/更新検索| Current
    Current -->|送り状編集| Sub1[送り状登録画面<br/>InvoiceRegistration]
    Current -->|一括編集 送り状| Sub2[送り状項目一括編集<br/>BatchEditOkurijo]
    Current -->|一括編集 配車| Sub3[配車項目一括編集<br/>BatchEditHaisya]
    Current -->|住所検索| Sub4[住所検索<br/>SearchAddress]
    Sub1 -->|閉じる| Current
    Sub2 -->|閉じる| Current
    Sub3 -->|閉じる| Current
    Sub4 -->|閉じる| Current
    Current -->|更新| Current
    Current -->|メニューへ戻る| Menu

    style Current fill:#d1ecf1
    style Menu fill:#f8d7da
    style Sub1 fill:#fff3cd
    style Sub2 fill:#fff3cd
    style Sub3 fill:#fff3cd
    style Sub4 fill:#fff3cd
```

**凡例**：
- **業務メニュー選択**: メインメニューから送り状配車編集を開く
- 本画面は検索条件エリア・送り状一覧グリッド・配車一覧グリッドの3部構成であり、送り状及び配車データの一括参照・編集を行う業務画面である
- サブウィンドウ（送り状登録・一括編集・住所検索）はモーダルポップアップとして表示される

---

## 1. 送り状配車編集

### 1.1 画面概要

- **画面ID**: Jbus5300
- **画面名**: 送り状配車編集 (OkurijoHaisyaEdit)
- **画面種別**: 業務（送り状・配車データの検索・編集）
- **目的**: 送り状（TB103_OKURIJO）及び配車実績（TB301_HAISYA_JISSEKI）のデータを条件検索し、送り状項目・配車項目の一括編集・個別編集・送り状コピー・更新を行うことで、配送業務データを効率的に維持管理する
- **利用者**: 配送管理者、営業所管理者、配車担当者
- **関連DTO**: `OkurijoHaisyaEditDto` (extends `BaseDto`)
- **関連テーブル**: TB103_OKURIJO, TB301_HAISYA_JISSEKI, TB401_OKURIJO_FARE, MTB010_CODE_MGR, MTB201_EIGYO, MTB214_TIKU_GRP, MTB215_TOKUISAKI, MTB216_NO_CONTROL, MTB221_HAISO_GYOSYA, MTB222_GOSYA, MTB223_DRIVER, MTB224_SYASYU, MTB232_OMS_CMN_MANAGE, MTB233_DAISYA
- **サービス名**: `okurijoHaisyaEditService`

| Legacy Source | Language | LOC | Notes |
|--------------|----------|-----|-------|
| OkurijoHaisyaEditView.mxml | MXML (Flex) | 752 | 画面レイアウト定義（検索条件+送り状グリッド+配車グリッド） |
| OkurijoHaisyaEditAction.as | ActionScript 3 | 743 | イベントハンドラ・サービス呼出・サブウィンドウ制御 |
| OkurijoHaisyaEditSearchValidator.mxml | MXML (Flex) | 24 | 検索条件バリデーション定義 |
| OkurijoHaisyaEditOkurijoListValidator.mxml | MXML (Flex) | 69 | 送り状一覧バリデーション定義 |
| OkurijoHaisyaEditHaisyaListValidator.mxml | MXML (Flex) | 35 | 配車一覧バリデーション定義 |
| OkurijoHaisyaEditLogicImpl.java | Java | 1000+ | サーバーサイドビジネスロジック（検索・更新・コピー・配車更新） |
| OkurijoHaisyaEditDto.java | Java | 167 | DTO定義（検索条件+コンボデータ+結果リスト） |
| OkurijoHaisyaEditOkurijoModel.java | Java | 189 | 送り状モデル |
| OkurijoHaisyaEditHaisyaModel.java | Java | 85 | 配車モデル |

### 1.2 画面遷移

- **前の画面**: メインメニュー（業務メニュー）
- **次の画面**:
  - 参照検索 → 自画面（検索結果表示、参照モード）
  - 更新検索 → 自画面（検索結果表示、更新モード）
  - 送り状編集 → InvoiceRegistrationView（モーダルポップアップ）
  - 一括編集（送り状） → BatchEditOkurijoView（モーダルポップアップ）
  - 一括編集（配車） → BatchEditHaisyaView（モーダルポップアップ）
  - 住所検索 → SearchAddressView（モーダルポップアップ）
  - 更新 → 自画面（更新完了後、再検索）
  - クリア → 自画面（初期状態に戻す）

### 1.3 画面レイアウト

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ 送り状配車編集 (Jbus5300)                                                              │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ ▼ 検索条件パネル (CPanel: panelSearchCondition)  height=56%                           │
│ ┌────────────────────────────────────────────────────────────────────────────────┐   │
│ │ 送り状項目                                                                     │   │
│ │ ┌──────────┬──────────┬──────────┬──────────┬──────────┬──────────┐            │   │
│ │ │日付項目*  │配送区分   │荷主      │地区G      │生成区分   │表示順     │            │   │
│ │ │[DDL 90px]│[Multi    │[Partial  │[Multi    │[Multi    │[Multi    │            │   │
│ │ │Date~Date │ 120x80]  │ 212x80]  │ 120x80]  │ 180x80]  │ 160x80]  │            │   │
│ │ └──────────┴──────────┴──────────┴──────────┴──────────┴──────────┘            │   │
│ │ ┌──────────┬──────────┬──────────┬──────────┬──────────┬────────────────────┐  │   │
│ │ │送り先名称 │送り先住所 │送り先JIS │請求品種CD │請求品種名称│請求配送物量項目     │  │   │
│ │ │[160px]   │[169px]   │[60px]   │[68px]    │[220px]   │[DDL+From~To]      │  │   │
│ │ └──────────┴──────────┴──────────┴──────────┴──────────┴────────────────────┘  │   │
│ │ ┌──────────┬──────────┬──────────┬──────────┬──────────┬────────────────────┐  │   │
│ │ │邸No      │発倉庫    │出庫No    │送り状No  │下払品種CD │下払品種名称         │  │   │
│ │ │[130px]   │[60px]    │[90px]   │[100px]   │[68px]    │[220px]            │  │   │
│ │ └──────────┴──────────┴──────────┴──────────┴──────────┘                      │   │
│ │ ┌────────────────────────┬──────────┐                                          │   │
│ │ │下払配送物量項目          │記事項目   │  経路CD [DDL 140px]                       │   │
│ │ │[DDL+From~To]           │[DDL+Text]│                                          │   │
│ │ └────────────────────────┴──────────┘                                          │   │
│ │ 配車項目                                                                       │   │
│ │ ┌──────────┬──────────┬──────────┬──────────┬──────────┬──────────┐            │   │
│ │ │積込日     │業者      │号車No    │車種      │ﾄﾞﾗｲﾊﾞｰ名 │経路CD     │            │   │
│ │ │[From~To] │[Multi    │[90px]   │[DDL 140] │[120px]   │[DDL 140] │            │   │
│ │ │状態[DDL] │ 220x80]  │         │          │          │          │            │   │
│ │ └──────────┴──────────┴──────────┴──────────┴──────────┴──────────┘            │   │
│ ├────────────────────────────────────────────────────────────────────────────────┤   │
│ │ [クリア] [参照検索] [更新検索] [更新]   参照/更新モードラベル                      │   │
│ └────────────────────────────────────────────────────────────────────────────────┘   │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ ▼ 送り状項目編集 (Pod: podOkurijo) 背景色=#DCE6F1                                     │
│ [全選択] [送り状編集] [一括編集]                                                       │
│ [全解除] [送り状コピー]                                                                │
│ ┌───┬────┬────┬────┬────┬────┬────┬──────┬──────┬──────┬──────┬─────┬─────┬────┐  │
│ │✓  │状態 │集約│作業日│出荷日│納期│配送区分│荷主CD│寄託CD│名称│地区G│生成区分│発地区│...│  │
│ ├───┼────┼────┼────┼────┼────┼────┼──────┼──────┼──────┼──────┼─────┼─────┼────┤  │
│ │   │    │    │    │    │    │    │      │      │      │      │     │     │    │  │
│ │ CAdvancedDataGrid: lockedColumnCount=6, 横スクロール有, ソート不可               │  │
│ │ groupItemRenderer, treeColumn=gridColShowMtmKbn                                │  │
│ └───┴────┴────┴────┴────┴────┴────┴──────┴──────┴──────┴──────┴─────┴─────┴────┘  │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ ▼ 配車項目編集 (Pod: podHaisya) 背景色=#EBF1DE                                       │
│ [全選択] [送り状コピー] [一括編集]                                                     │
│ [全解除]                                                                             │
│ ┌───┬────┬────┬────┬────┬────┬────┬────┬────┬────┬────┬──────┬────┬────┬────┐     │
│ │✓  │状態 │積込日│業者│号車No│車種│車腹│重量│請求│下払│ﾄﾞﾗｲﾊﾞｰ│便  │送件│配車No│     │
│ ├───┼────┼────┼────┼────┼────┼────┼────┼────┼────┼────┼──────┼────┼────┼────┤     │
│ │   │    │    │    │    │    │    │    │    │    │    │      │    │    │    │     │
│ │ CAdvancedDataGrid: lockedColumnCount=5, 横スクロール有, ソート不可               │     │
│ └───┴────┴────┴────┴────┴────┴────┴────┴────┴────┴────┴──────┴────┴────┴────┘     │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

- **レイアウト画像**: `OkurijoHaisyaEdit.png` を参照

**ボタン定義**:

| ボタン名 | ボタンID | 配置 | 活性/非活性 | 画面遷移 | 備考 |
| -------- | -------- | ---- | ----------- | -------- | ---- |
| クリア | buttonClear | 検索パネル下部 | 常時活性 | 自画面（初期化） | 未登録データ存在時は確認ダイアログ表示 |
| 参照検索 | buttonSearch | 検索パネル下部 | 常時活性 | 自画面 | 参照モードで検索。未登録データ存在時は確認ダイアログ (JBUS5300I01) |
| 更新検索 | buttonUpdateSearch | 検索パネル下部 | 常時活性 | 自画面 | 更新モードで検索。未登録データ存在時は確認ダイアログ (JBUS5300I01) |
| 更新 | buttonUpdate | 検索パネル下部 | 常時活性 | 自画面 | 送り状・配車データを一括更新。確認ダイアログ (JCMNI000002) 表示後実行。幹線データ生成済は対象外 |
| 全選択（送り状） | buttonSelectAllOkurijo | 送り状Pod内上部 | 更新モード時のみ有効 | なし | 送り状一覧の全行を選択状態にする。関連配車もチェックON |
| 送り状編集 | buttonEditOkurijo | 送り状Pod内上部 | 常時活性 | InvoiceRegistrationView | 選択行の送り状詳細を編集するサブウィンドウを開く。幹線データ生成済は対象外 |
| 一括編集（送り状） | buttonEditSelectedOkurijo | 送り状Pod内上部 | 常時活性 | BatchEditOkurijoView | チェック選択された送り状項目の一括編集サブウィンドウを開く |
| 全解除（送り状） | buttonReleaseAllOkurijo | 送り状Pod内下部 | 更新モード時のみ有効 | なし | 送り状一覧の全行選択を解除する |
| 送り状コピー（送り状） | buttonCopyOkurijo | 送り状Pod内下部 | 常時活性 | なし | 選択中の送り状をコピーしてグリッドに追加する |
| 全選択（配車） | buttonSelectAllHaisya | 配車Pod内上部 | 更新モード時のみ有効 | なし | 配車一覧の全行を選択状態にする。未割付行はスキップ。関連送り状もチェックON |
| 送り状コピー（配車） | buttonCopyOkurijoInHaisya | 配車Pod内上部 | 常時活性 | なし | 配車側から送り状をコピーする |
| 一括編集（配車） | buttonEditSelectedHaisya | 配車Pod内上部 | 常時活性 | BatchEditHaisyaView | チェック選択された配車項目の一括編集サブウィンドウを開く |
| 全解除（配車） | buttonReleaseAllHaisya | 配車Pod内下部 | 更新モード時のみ有効 | なし | 配車一覧の全行選択を解除する |

### 1.4 表示項目

#### 1.4.1 検索条件 (Search Area)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 日付項目 | dateItemKbn | Select | String | 入力 | - | 選択 | - | - | dateItemKbn | OkurijoHaisyaSearchParams | DOM label |
| 2 | 日付From | dateFrom | TextInput | Date | 入力 | - | YYYYMMDD | 8 | - | dateFrom | OkurijoHaisyaSearchParams | DOM label |
| 3 | 日付To | dateTo | TextInput | Date | 入力 | - | YYYYMMDD | 8 | - | dateTo | OkurijoHaisyaSearchParams | DOM label |
| 4 | 送り先名称 | okurisakiNm | TextInput | String | 入力 | - | テキスト | 128 | - | okurisakiNm | OkurijoHaisyaSearchParams | DOM label |
| 5 | 送り先住所 | okurisakiAdr | TextInput | String | 入力 | - | テキスト | 60 | - | okurisakiAdr | OkurijoHaisyaSearchParams | DOM label |
| 6 | 送り先JIS | okurisakiJis | TextInput | String | 入力 | - | 半角数値 | 5 | - | okurisakiJis | OkurijoHaisyaSearchParams | DOM label |
| 7 | 請求品種CD | seikyuHinsyuCd | TextInput | String | 入力 | - | 半角英数 | 6 | - | seikyuHinsyuCd | OkurijoHaisyaSearchParams | DOM label |
| 8 | 請求品種名称 | seikyuHinsyuNm | TextInput | String | 入力 | - | テキスト | 20 | - | seikyuHinsyuNm | OkurijoHaisyaSearchParams | DOM label |
| 9 | 請求品種物量項目 | seikyuHaisoButuryoItem | Select | String | 入力 | - | 選択 | - | - | seikyuHaisoButuryoItem | OkurijoHaisyaSearchParams | DOM label |
| 10 | 請求品種物量 | seikyuHaisoButuryo | TextInput | Decimal | 入力 | - | From/To | 10 | - | seikyuHaisoButuryo | OkurijoHaisyaSearchParams | DOM label |
| 11 | 邸No | teiNo | TextInput | String | 入力 | - | 半角英数 | 15 | - | teiNo | OkurijoHaisyaSearchParams | DOM label |
| 12 | 発倉庫 | hatuSokoCd | TextInput | String | 入力 | - | 半角英数 | 2 | - | hatuSokoCd | OkurijoHaisyaSearchParams | DOM label |
| 13 | 出庫No | syukoNo | TextInput | String | 入力 | - | 半角英数 | 6 | - | syukoNo | OkurijoHaisyaSearchParams | DOM label |
| 14 | 送り状No | okuNo | TextInput | String | 入力 | - | 半角数値 | 10 | - | okuNo | OkurijoHaisyaSearchParams | DOM label |
| 15 | 下払品種CD | haraiHinsyuCd | TextInput | String | 入力 | - | 半角英数 | 6 | - | haraiHinsyuCd | OkurijoHaisyaSearchParams | DOM label |
| 16 | 下払品種名称 | haraiHinsyuNm | TextInput | String | 入力 | - | テキスト | 20 | - | haraiHinsyuNm | OkurijoHaisyaSearchParams | DOM label |
| 17 | 下払品種物量項目 | haraiHaisoButuryoItem | Select | String | 入力 | - | 選択 | - | - | haraiHaisoButuryoItem | OkurijoHaisyaSearchParams | DOM label |
| 18 | 記事項目 | kijiItem | Select | String | 入力 | - | 選択 | - | - | kijiItem | OkurijoHaisyaSearchParams | DOM label |
| 19 | 記事 | kiji | TextInput | String | 入力 | - | テキスト | 40 | - | kiji | OkurijoHaisyaSearchParams | DOM label |
| 20 | 経路区分(送り状) | keiroCdOkurijo | Select | String | 入力 | - | 選択 | - | - | keiroCdOkurijo | OkurijoHaisyaSearchParams | DOM label |
| 21 | 配車日From | haisyabiFrom | TextInput | Date | 入力 | - | YYYYMMDD | 8 | - | haisyabiFrom | OkurijoHaisyaSearchParams | DOM label |
| 22 | 配車日To | haisyabiTo | TextInput | Date | 入力 | - | YYYYMMDD | 8 | - | haisyabiTo | OkurijoHaisyaSearchParams | DOM label |
| 23 | ステータス | status | Select | String | 入力 | - | 選択 | - | - | status | OkurijoHaisyaSearchParams | DOM label |
| 24 | 号車No | gosyaNo | TextInput | String | 入力 | - | 半角英数 | 9 | - | gosyaNo | OkurijoHaisyaSearchParams | DOM label |
| 25 | 車種 | syasyuCd | Select | String | 入力 | - | 選択 | - | - | syasyuCd | OkurijoHaisyaSearchParams | DOM label |
| 26 | ドライバー名称 | driverNm | TextInput | String | 入力 | - | テキスト | 15 | - | driverNm | OkurijoHaisyaSearchParams | DOM label |
| 27 | 経路区分(配車) | keiroCdHaisya | Select | String | 入力 | - | 選択 | - | - | keiroCdHaisya | OkurijoHaisyaSearchParams | DOM label |
| 28 | 配送区分 | haisoKbnList | Select | String | 入力 | - | 選択 | - | - | haisoKbnList | OkurijoHaisyaSearchParams | DOM label |
| 29 | 荷主 | ninusiList | Select | String | 入力 | - | 選択 | - | - | ninusiList | OkurijoHaisyaSearchParams | DOM label |

#### 1.4.2 送り状一覧 (5件)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 選択 | selected | DataGridColumn | Boolean | 入出力 | - | チェック | - | - | selected | OkurijoModel | DOM header |
| 2 | 集約 | syuyaku | DataGridColumn | String | 出力 | - | テキスト | - | - | syuyaku | OkurijoModel | DOM header |
| 3 | 配送区分 | haisoKbn | DataGridColumn | String | 出力 | - | テキスト | - | - | haisoKbn | OkurijoModel | DOM header |
| 4 | 送り先名称 | okurisakiNm | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiNm | OkurijoModel | DOM header |
| 5 | 送り先住所 | okurisakiAdr | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiAdr | OkurijoModel | DOM header |
| 6 | 配送物量 | haisoButuryo | DataGridColumn | Number | 出力 | - | 数値 | - | - | haisoButuryo | OkurijoModel | DOM header |
| 7 | 個数 | kosu | DataGridColumn | Number | 入出力 | - | 数値 | - | - | kosu | OkurijoModel | DOM header |
| 8 | 重量 | juryo | DataGridColumn | Number | 入出力 | - | 数値 | - | - | juryo | OkurijoModel | DOM header |
| 9 | 才数 | saisu | DataGridColumn | Number | 出力 | - | 数値 | - | - | saisu | OkurijoModel | DOM header |
| 10 | まとめ個数 | mtmKosu | DataGridColumn | Number | 出力 | - | 数値 | - | - | mtmKosu | OkurijoModel | DOM header |
| 11 | まとめ重量 | mtmJuryo | DataGridColumn | Number | 出力 | - | 数値 | - | - | mtmJuryo | OkurijoModel | DOM header |
| 12 | まとめ才数 | mtmSaisu | DataGridColumn | Number | 出力 | - | 数値 | - | - | mtmSaisu | OkurijoModel | DOM header |
| 13 | 実重量 | jitsuJuryo | DataGridColumn | Number | 出力 | - | 数値 | - | - | jitsuJuryo | OkurijoModel | DOM header |
| 14 | 下払品種 | haraiHinsyu | DataGridColumn | String | 入出力 | - | テキスト | - | - | haraiHinsyu | OkurijoModel | DOM header |
| 15 | 荷主名 | ninuNm | DataGridColumn | String | 出力 | - | テキスト | - | - | ninuNm | OkurijoModel | DOM header |
| 16 | 配車記事 | haisyaKiji | DataGridColumn | String | 入出力 | - | テキスト | - | - | haisyaKiji | OkurijoModel | DOM header |
| 17 | 請求金額 | seikyuKingaku | DataGridColumn | Number | 出力 | - | 金額 | - | - | seikyuKingaku | OkurijoModel | DOM header |
| 18 | 下払金額 | haraiKingaku | DataGridColumn | Number | 出力 | - | 金額 | - | - | haraiKingaku | OkurijoModel | DOM header |
| 19 | 送り状No | okuNo | DataGridColumn | String | 出力 | - | テキスト | - | - | okuNo | OkurijoModel | DOM header |
| 20 | ステータス | status | DataGridColumn | String | 出力 | - | テキスト | - | - | status | OkurijoModel | DOM header |
| 21 | 記事 | okurijoKiji | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurijoKiji | OkurijoModel | DOM header |

#### 1.4.3 配車実績 (2件)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 配車No | haisyaNo | DataGridColumn | String | 出力 | - | テキスト | - | - | haisyaNo | HaisyaModel | DOM header |
| 2 | 作業日 | sagyobi | DataGridColumn | Date | 出力 | - | YYYYMMDD | - | - | sagyobi | HaisyaModel | DOM header |
| 3 | 業者CD | gyosyaCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | gyosyaCd | HaisyaModel | DOM header |
| 4 | 業者名 | gyosyaNm | DataGridColumn | String | 出力 | - | テキスト | - | - | gyosyaNm | HaisyaModel | DOM header |
| 5 | 号車No | gosyaNo | DataGridColumn | String | 入出力 | - | テキスト | - | - | gosyaNo | HaisyaModel | DOM header |
| 6 | ドライバーCD | driverCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | driverCd | HaisyaModel | DOM header |
| 7 | ドライバー名称 | driverNm | DataGridColumn | String | 出力 | - | テキスト | - | - | driverNm | HaisyaModel | DOM header |
| 8 | 積込日 | tumikomiBi | DataGridColumn | Date | 出力 | - | YYYYMMDD | - | - | tumikomiBi | HaisyaModel | DOM header |
| 9 | 送り状No一覧 | okuNoList | DataGridColumn | String | 出力 | - | テキスト | - | - | okuNoList | HaisyaModel | DOM header |

### 1.5 機能概要

#### 1.5.1 機能一覧

1. **初期表示**: 画面起動時に各種コンボデータ（日付項目、配送区分、荷主、地区G、生成区分、表示順、物量項目、記事項目、経路区分、業者、車種、状態、輸送区分、料金区分、ドライバー、台車、処理区分）を取得しセレクタ及びグリッドのコンボカラムを初期化する
2. **参照検索**: 検索条件に基づき送り状一覧及び配車一覧を参照モードで取得・表示する（グリッド編集不可）
3. **更新検索**: 検索条件に基づき送り状一覧及び配車一覧を更新モードで取得・表示する（グリッド編集可能）
4. **更新**: 送り状一覧及び配車一覧の編集内容をサーバーへ一括送信し、DBを更新する。コピー送り状は新規登録、既存送り状は更新。配車実績も更新する
5. **送り状編集**: 選択された送り状の詳細編集をInvoiceRegistrationViewサブウィンドウで行う
6. **一括編集（送り状）**: チェック選択された送り状項目をBatchEditOkurijoViewサブウィンドウで一括変更する
7. **一括編集（配車）**: チェック選択された配車項目をBatchEditHaisyaViewサブウィンドウで一括変更する
8. **全選択/全解除（送り状）**: 送り状一覧の全行チェックON/OFF。チェックON時は関連配車行も連動してONにする
9. **全選択/全解除（配車）**: 配車一覧の全行チェックON/OFF。チェックON時は関連送り状行も連動してONにする（未割付行は除外）
10. **送り状コピー**: 選択された送り状をコピーしてグリッドに追加する。送り状側・配車側の両方からコピー可能
11. **住所検索**: 送り状一覧の発地区CDカラムのボタンクリックで住所検索ダイアログを開き、JISコード及び住所を取得する
12. **クリア**: 検索条件・グリッド・編集状態を全て初期状態に戻す。未登録データ存在時は確認ダイアログを表示する
13. **まとめ送り状表示**: 送り状一覧はまとめ区分（親子関係）によりツリー表示する（親の下に子がぶら下がる構造）

#### 1.5.2 機能詳細

1. **初期表示**: `okurijoHaisyaEditService.getInitData()` を呼び出し、DTOに格納された20種類超のコンボデータを取得する。営業所コード（セッション値）及び削除フラグ=未削除を条件として各マスタを絞り込む。経路コード更新不可フラグ（MTB010_CODE_MGR自拠点コード検索）の取得も行う
2. **参照検索/更新検索**: `okurijoHaisyaEditService.search()` を呼び出す。サーバーサイドでは送り状一覧取得（`selectOkuijoList`）と配車一覧取得（`selectHaisyaList`）を順次実行する。送り状検索結果はまとめ区分に基づき親子関係に成形する。排他制御用の送り状リストも同時取得する。文字列条件は部分一致（LIKE %値%）で検索する
3. **更新**: 送り状ごとに`validateOkurijo`でJISコード検証を行い、コピー送り状（originalOkuNo非null）は新規INSERT、既存送り状はUPDATEする。配車ごとに配車日の一意制約チェック、業者変更時の配車解除・再割付を行う。更新後は自動的に再検索を実行する
4. **送り状コピー**: コピー元送り状のデータを大部分引き継ぎつつ、送り状Noを新規採番（MTB216_NO_CONTROL）し、一部フィールド（まとめ区分=集約無、配車済フラグ=未配車、請求計算済フラグ=未計算 等）を初期値で設定する。運賃テーブル（TB401_OKURIJO_FARE）も新規登録する

### 1.6 イベント一覧

| No. | イベント | 画面遷移 | 振る舞い | サービス呼出 | 処理名称 | チェック有無 |
| --- | -------- | -------- | -------- | ------------ | -------- | ------------ |
| 1 | 画面初期化 (onAssembleComplete) | x | 1.7.1 初期表示処理 | 有り | getInitData | 無し |
| 2 | 参照検索ボタンクリック (buttonSearchClick) | x | 1.7.2 参照検索処理 | 有り | search | 有り（検索条件バリデーション） |
| 3 | 更新検索ボタンクリック (buttonUpdateSearchClick) | x | 1.7.3 更新検索処理 | 有り | search | 有り（検索条件バリデーション） |
| 4 | 更新ボタンクリック (buttonUpdateClick) | x | 1.7.4 更新処理 | 有り | update | 有り（一覧バリデーション+幹線データ検証） |
| 5 | クリアボタンクリック (buttonClearClick) | x | 1.7.5 クリア処理 | 無し | - | 有り（未登録データ確認） |
| 6 | 送り状編集ボタンクリック (buttonEditOkurijoClick) | ○（サブウィンドウ） | 1.7.6 送り状編集処理 | 有り | selectOkurijo | 有り（幹線データ検証） |
| 7 | 一括編集ボタン送り状 (buttonEditSelectedOkurijoClick) | ○（サブウィンドウ） | 1.7.7 送り状一括編集処理 | 無し | - | 有り（選択チェック） |
| 8 | 一括編集ボタン配車 (buttonEditSelectedHaisyaClick) | ○（サブウィンドウ） | 1.7.8 配車一括編集処理 | 無し | - | 有り（選択チェック） |
| 9 | 全選択ボタン送り状 (buttonSelectAllOkurijoClick) | x | 1.7.9 送り状全選択 | 無し | - | 無し |
| 10 | 全解除ボタン送り状 (buttonReleaseAllOkurijoClick) | x | 1.7.10 送り状全解除 | 無し | - | 無し |
| 11 | 全選択ボタン配車 (buttonSelectAllHaisyaClick) | x | 1.7.11 配車全選択 | 無し | - | 無し |
| 12 | 全解除ボタン配車 (buttonReleaseAllHaisyaClick) | x | 1.7.12 配車全解除 | 無し | - | 無し |
| 13 | 送り状コピーボタン送り状 (buttonCopyOkurijoClick) | x | 1.7.13 送り状コピー（送り状側） | 無し | - | 無し |
| 14 | 送り状コピーボタン配車 (buttonCopyOkurijoInHaisyaClick) | x | 1.7.14 送り状コピー（配車側） | 無し | - | 無し |
| 15 | 送り状一覧データ変更 (dataGridOkurijoGridCellChange) | x | 1.7.15 送り状セル変更 | 無し | - | 無し |
| 16 | 配車一覧データ変更 (dataGridHaisyaGridCellChange) | x | 1.7.16 配車セル変更 | 無し | - | 無し |
| 17 | 送り状一覧ボタンクリック (dataGridOkurijoGridCellClick) | ○（サブウィンドウ） | 1.7.17 住所検索ポップアップ | 無し | - | 無し |

### 1.7 振る舞い定義

#### 1.7.1 初期表示処理

**Scenario**:
- **Given**: ユーザーが送り状配車編集画面を開いた状態
- **When**: 画面の組み立て完了イベント (onAssembleComplete) が発火する
- **Then**: 20種類超のコンボデータが取得され、検索条件セレクタ及びグリッドコンボカラムが初期化される

**処理フロー**:

```mermaid
flowchart TD
    Start([画面AssembleComplete]) --> Init[helper.initView<br/>画面初期化]
    Init --> Validator[ValidatorFactory<br/>検索バリデータ生成]
    Validator --> Lock[setOperationRestrict<br/>操作ロック]
    Lock --> Call[okurijoHaisyaEditService<br/>.getInitData]
    Call --> Decision{サービス応答}
    Decision -->|成功| SetData[helper.setInitResponse<br/>コンボデータ設定]
    SetData --> Release1[releaseOperationRestrict]
    Release1 --> End1([初期化完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. `helper.initView()` で画面の初期化を行う
2. `ValidatorFactory.getInstanceByValidator()` で検索用バリデータインスタンスを取得する
3. `setOperationRestrict()` でユーザー操作をロックする
4. サービス先 `okurijoHaisyaEditService` に対して `getInitData(new OkurijoHaisyaEditDto())` を呼び出す
5. 成功時: `helper.setInitResponse(dto)` で以下のコンボデータを画面に設定する
   - 日付項目、配送区分、荷主、地区G、生成区分、表示順、物量項目、記事項目、経路区分、業者、車種、状態、輸送区分、料金区分、ドライバー、台車、処理区分、営業所情報
6. 失敗時: サーバーエラーメッセージを表示する
7. いずれの場合も操作ロックを解除する

**サーバーサイド処理** (getInitData):
1. セッションから営業所コード取得
2. MTB001_DATEから現在日付取得
3. MTB010_CODE_MGRから各種コンボデータ取得（日付選択、配送区分、登録区分、配車画面検索内容選択、記事選択、経路区分、配車実績状態管理、輸送区分、料金区分、処理区分）
4. MTB215_TOKUISAKIから荷主コンボデータ取得
5. MTB214_TIKU_GRPから地区Gコンボデータ取得
6. 表示順はOkurijoHaisyaEditSortItem定数からプログラム生成
7. MTB221_HAISO_GYOSYAから業者コンボデータ取得
8. MTB224_SYASYUから車種コンボデータ取得
9. MTB223_DRIVERからドライバーコンボデータ取得
10. MTB233_DAISYAから台車コンボデータ取得
11. MTB201_EIGYOから営業所情報取得
12. 経路コード更新不可フラグ判定（自拠点コードでMTB010検索、データあれば非活性）

#### 1.7.2 参照検索処理

**Scenario**:
- **Given**: 検索条件が入力されている状態
- **When**: ユーザーが「参照検索」ボタンをクリックする
- **Then**: 参照モードで送り状一覧・配車一覧が表示される（グリッド編集不可）

**処理フロー**:

```mermaid
flowchart TD
    Start([参照検索ボタンクリック]) --> Validate[searchValidator<br/>検索条件バリデーション]
    Validate --> VCheck{バリデーション結果}
    VCheck -->|エラー有り| End3([処理中断])
    VCheck -->|エラー無し| UnregCheck{未登録データ<br/>存在チェック}
    UnregCheck -->|存在する| Confirm[CAlert: JBUS5300I01<br/>確認ダイアログ]
    Confirm -->|はい| DoSearch[doSearch<br/>updateSearch=false]
    Confirm -->|いいえ| End4([処理中断])
    UnregCheck -->|存在しない| DoSearch
    DoSearch --> Lock[setOperationRestrict]
    Lock --> Call[okurijoHaisyaEditService<br/>.search]
    Call --> Decision{サービス応答}
    Decision -->|成功| SetData[helper.setSearchResponse<br/>グリッドにデータ設定]
    SetData --> Release1[releaseOperationRestrict]
    Release1 --> End1([検索完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. `CValidator.validateAll(searchValidator)` で検索条件のバリデーションを実行する（日付項目必須、日付From必須）
2. `helper.existUnregisteredData()` で未登録データの存在を確認する
3. 未登録データが存在する場合、確認ダイアログ (JBUS5300I01) を表示する
4. `doSearch(false)` で参照モード検索を実行する
5. 成功時: `helper.setSearchResponse(dto)` で送り状一覧・配車一覧をグリッドに設定する

#### 1.7.3 更新検索処理

**Scenario**:
- **Given**: 検索条件が入力されている状態
- **When**: ユーザーが「更新検索」ボタンをクリックする
- **Then**: 更新モードで送り状一覧・配車一覧が表示される（グリッド編集可能）

**処理の流れ**:
1. 参照検索処理 (1.7.2) と同一フローだが、`doSearch(true)` で更新モードを指定する
2. 更新モードではグリッド内のDateColumn/TextColumn/ComboColumnが編集可能になる
3. モードラベル (`labelOKurijoReferenceUpdate`) の表示スタイルが更新モードに切り替わる

#### 1.7.4 更新処理

**Scenario**:
- **Given**: 更新検索後にグリッド上でデータが編集されている状態
- **When**: ユーザーが「更新」ボタンをクリックし確認ダイアログでOKを選択する
- **Then**: 送り状及び配車データがDBに反映され、再検索が実行される

**処理フロー**:

```mermaid
flowchart TD
    Start([更新ボタンクリック]) --> TgcCheck[helper.validateEditOkurijo<br/>幹線データ生成チェック]
    TgcCheck -->|生成済あり| TgcErr[CAlert: IKINAI_JBUS0100I01<br/>幹線データ対象外]
    TgcErr --> End5([処理中断])
    TgcCheck -->|OK| BizValid[helper.validateBeforUpdate<br/>入力バリデーション]
    BizValid -->|NG| End4([処理中断])
    BizValid -->|OK| Confirm[CAlert: JCMNI000002<br/>更新確認ダイアログ]
    Confirm -->|はい| Lock[setOperationRestrict]
    Lock --> Call[okurijoHaisyaEditService<br/>.update]
    Call --> Decision{サービス応答}
    Decision -->|成功| Msg[CAlert: JCMNI000012<br/>更新完了メッセージ]
    Msg --> SetData[helper.setUpdateResponse]
    SetData --> Release1[releaseOperationRestrict]
    Release1 --> End1([更新完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style TgcErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. `helper.validateEditOkurijo()` でTGCKAN（幹線データ）生成済送り状がないか検証する
2. 幹線データ生成済の場合はエラーメッセージ (IKINAI_JBUS0100I01) を表示し中断する
3. `helper.validateBeforUpdate()` でグリッド入力値のバリデーションを実行する
4. 確認ダイアログ (JCMNI000002) を表示する
5. `helper.getUpdateRequest()` で編集データをDTOに設定する
6. `okurijoHaisyaEditService.update()` を呼び出す
7. 成功時: 更新完了メッセージ (JCMNI000012) を表示し、`helper.setUpdateResponse()` で画面を更新する

**サーバーサイド処理** (update):
1. 送り状ごとの処理:
   - `validateOkurijo`: 発地区CD (hatuTikuCd) のJISコード検証（ZipcodeMasterに存在チェック）
   - `originalOkuNo` が非null（コピー送り状）の場合: `insertOkurijo` で新規登録（送り状No採番→TB103INSERT→TB401INSERT）
   - `originalOkuNo` がnull（既存送り状）の場合: 請求検収日・下払検収日・請求勘定年月を算出し `updateOkurijo` でTB103更新。skg = ceil(haraiJuryo) で切り上げ計算
2. 配車ごとの処理:
   - 配車日変更時: TB301に同一キーが既存か一意制約チェック
   - 業者変更時（配車済の場合）: 一旦配車解除→号車再割付
   - ドライバー名変更 or 業者変更時: 配車結果送信履歴登録
   - TB301更新
   - 号車Noと業者CDが設定されている場合: MTB222_GOSYAに号車が未登録なら自動INSERT
3. 更新後は自動的に再検索を実行する

#### 1.7.5 クリア処理

**Scenario**:
- **Given**: 検索条件やグリッドにデータが表示されている状態
- **When**: ユーザーが「クリア」ボタンをクリックする
- **Then**: 画面が初期状態に戻る

**処理の流れ**:
1. `helper.existUnregisteredData()` で未登録データの存在を確認する
2. 未登録データが存在する場合、確認ダイアログ (JBUS5300I01) を表示する
3. `helper.clear()` で検索条件・グリッド・編集状態をクリアする

#### 1.7.6 送り状編集処理

**Scenario**:
- **Given**: 送り状一覧にデータが表示されている状態
- **When**: ユーザーが「送り状編集」ボタンをクリックする
- **Then**: 選択された送り状の詳細編集サブウィンドウ (InvoiceRegistrationView) が開く

**処理フロー**:

```mermaid
flowchart TD
    Start([送り状編集ボタンクリック]) --> ListCheck{送り状リスト<br/>件数チェック}
    ListCheck -->|0件| EmptyErr[CAlert: JCMNE000012<br/>送り状未選択]
    EmptyErr --> End3([処理中断])
    ListCheck -->|1件以上| TgcCheck[helper.validateEditOkurijo<br/>幹線データチェック]
    TgcCheck -->|生成済| TgcErr[CAlert: IKINAI_JBUS0100I01]
    TgcErr --> End4([処理中断])
    TgcCheck -->|OK| Lock[setOperationRestrict]
    Lock --> Call[okurijoHaisyaEditService<br/>.selectOkurijo]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release[releaseOperationRestrict]
    Release --> PopUp[InvoiceRegistrationView<br/>ポップアップ表示]
    PopUp --> End1([サブウィンドウ表示])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style EmptyErr fill:#ffe1e1
    style TgcErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. 選択された送り状の件数をチェック（0件の場合エラー）
2. TGCKAN生成済チェック
3. `okurijoHaisyaEditService.selectOkurijo()` で送り状詳細データを取得する
4. InvoiceRegistrationViewをモーダルポップアップとして表示する
5. サブウィンドウの初期状態として `stateFromBusinessForEdit` を設定する
6. 参照/更新モードに応じて更新ボタン・削除ボタンの活性/非活性を切り替える
7. サブウィンドウ閉じ時に `isUpdated` がtrueの場合、再検索を実行する

#### 1.7.7 送り状一括編集処理

**処理の流れ**:
1. `helper.existSelectedOkurijo()` で選択チェックを確認（未選択の場合 JCMNE000012 エラー）
2. BatchEditOkurijoViewをモーダルポップアップとして表示する
3. サブウィンドウ閉じ時に `isUpdated` がtrueの場合、`helper.setBatchEditOkurijoResult()` で一覧に反映する

#### 1.7.8 配車一括編集処理

**処理の流れ**:
1. `helper.existSelectedHaisya()` で選択チェックを確認（未選択の場合 JCMNE000012 エラー）
2. BatchEditHaisyaViewをモーダルポップアップとして表示する
3. サブウィンドウ閉じ時に `isUpdated` がtrueの場合、`helper.setBatchEditHaisyaResult()` で一覧に反映する

#### 1.7.9 送り状全選択

**処理の流れ**:
1. 更新モードでない場合は処理しない
2. 送り状一覧の全行に対して `rowSelected = true` を設定する
3. 子送り状にも選択状態を伝播する (`helper.setChildOkurijo`)
4. 配車Noが設定されている行は、同配車の関連データもチェックONにする (`helper.selectRelationalDataByOkurijo`)

#### 1.7.10 送り状全解除

**処理の流れ**:
1. 更新モードでない場合は処理しない
2. 送り状一覧の全行に対して `rowSelected = false` を設定する
3. 子送り状にも解除状態を伝播する

#### 1.7.11 配車全選択

**処理の流れ**:
1. 更新モードでない場合は処理しない
2. 配車一覧の全行に対して `rowSelected = true` を設定する
3. 状態が「未割付」の行はスキップする（関連データ連動なし）
4. それ以外の行は同配車の関連データもチェックONにする (`helper.selectRelationalDataByHaisya`)

#### 1.7.12 配車全解除

**処理の流れ**:
1. 更新モードでない場合は処理しない
2. 配車一覧の全行に対して `rowSelected = false` を設定する

#### 1.7.13 送り状コピー（送り状側）

**処理の流れ**:
1. `helper.copyOkurijo("okurijo")` を呼び出し、送り状グリッドの選択行をコピーする

#### 1.7.14 送り状コピー（配車側）

**処理の流れ**:
1. `helper.copyOkurijo("haisya")` を呼び出し、配車グリッドの選択行に紐づく送り状をコピーする

#### 1.7.15 送り状セル変更

**処理の流れ**:
1. 変更された送り状データを取得する
2. 子送り状に変更値を伝播する (`helper.setChildOkurijo`)
3. 変更フィールドが `rowSelected`（選択チェック）の場合:
   - チェックONかつ配車Noが設定されている場合、同配車の関連データもチェックONにする

#### 1.7.16 配車セル変更

**処理の流れ**:
1. 変更された配車データを取得する
2. 変更フィールドが `rowSelected`（選択チェック）の場合:
   - チェックONかつ状態が「未割付」でない場合、同配車の関連データもチェックONにする

#### 1.7.17 住所検索ポップアップ

**処理の流れ**:
1. 発地区CDカラムのボタンクリックで SearchAddressView をモーダルポップアップとして表示する
2. 初期値として現在行の `hatuTikuCd` と `hatuTikuNm` をサブウィンドウに設定する
3. サブウィンドウ閉じ時にJISコードが選択されていた場合、`hatuTikuCd` と `hatuTikuNm` を更新する
4. 子送り状にも変更値を伝播する

### 1.8 データマッピング

| No. | DTO Class | DTO Field | Java Type | DB Table | DB Column | 画面項目名 | I/O |
| --- | --------- | --------- | --------- | -------- | --------- | ---------- | --- |
| 1 | OkurijoHaisyaEditDto | dateItemKbn | String | - | - | 日付項目区分 | I |
| 2 | OkurijoHaisyaEditDto | dateFrom | String | - | - | 日付From | I |
| 3 | OkurijoHaisyaEditDto | dateTo | String | - | - | 日付To | I |
| 4 | OkurijoHaisyaEditDto | haisoKbnList | List\<String\> | - | - | 配送区分リスト | I |
| 5 | OkurijoHaisyaEditDto | ninusiList | List\<String\> | - | - | 荷主リスト | I |
| 6 | OkurijoHaisyaEditDto | tikuGrpList | List\<String\> | - | - | 地区Gリスト | I |
| 7 | OkurijoHaisyaEditDto | okuEntKbnList | List\<String\> | - | - | 生成区分リスト | I |
| 8 | OkurijoHaisyaEditDto | dispOrderList | List\<String\> | - | - | 表示順リスト | I |
| 9 | OkurijoHaisyaEditDto | okurisakiNm | String | TB103_OKURIJO | OKURISAKI_NM | 送り先名称 | I |
| 10 | OkurijoHaisyaEditDto | okurisakiAdr | String | TB103_OKURIJO | OKURISAKI_ADR | 送り先住所 | I |
| 11 | OkurijoHaisyaEditDto | okurisakiJis | String | TB103_OKURIJO | OKURISAKI_TIKU_CD | 送り先JIS | I |
| 12 | OkurijoHaisyaEditDto | okurijoList | List\<OkurijoModel\> | TB103_OKURIJO | - | 送り状一覧 | O |
| 13 | OkurijoHaisyaEditDto | haisyaList | List\<HaisyaModel\> | TB301_HAISYA_JISSEKI | - | 配車一覧 | O |
| 14 | OkurijoHaisyaEditOkurijoModel | okuNo | Long | TB103_OKURIJO | OKU_NO | 送り状No | I/O |
| 15 | OkurijoHaisyaEditOkurijoModel | sagyobi | String | TB103_OKURIJO | SAGYOBI | 作業日 | I/O |
| 16 | OkurijoHaisyaEditOkurijoModel | syukabi | String | TB103_OKURIJO | SYUKABI | 出荷日 | I/O |
| 17 | OkurijoHaisyaEditOkurijoModel | nokibi | String | TB103_OKURIJO | NOKIBI | 納期 | I/O |
| 18 | OkurijoHaisyaEditOkurijoModel | haisoKbn | String | TB103_OKURIJO | HAISO_KBN | 配送区分 | I/O |
| 19 | OkurijoHaisyaEditOkurijoModel | ninuCd | String | TB103_OKURIJO | NINU_CD | 荷主CD | O |
| 20 | OkurijoHaisyaEditOkurijoModel | kitaCd | String | TB103_OKURIJO | KITA_CD | 寄託者CD | O |
| 21 | OkurijoHaisyaEditOkurijoModel | hatuTikuCd | String | TB103_OKURIJO | HATU_TIKU_CD01+02 | 発地区CD | I/O |
| 22 | OkurijoHaisyaEditOkurijoModel | seikyuHinsyuCd | String | TB103_OKURIJO | SEIKYU_HINSYU_CD | 請求品種CD | I/O |
| 23 | OkurijoHaisyaEditOkurijoModel | seikyuJuryo | Double | TB103_OKURIJO | SEIKYU_JURYO | 請求重量 | I/O |
| 24 | OkurijoHaisyaEditOkurijoModel | seikyuKosu | Integer | TB103_OKURIJO | SEIKYU_KOSU | 請求個数 | I/O |
| 25 | OkurijoHaisyaEditOkurijoModel | seikyuConvRyubei | Double | TB103_OKURIJO | SEIKYU_CONV_RYUBEI | 請求立米 | I/O |
| 26 | OkurijoHaisyaEditOkurijoModel | haraiHinsyuCd | String | TB103_OKURIJO | HARAI_HINSYU_CD | 下払品種CD | I/O |
| 27 | OkurijoHaisyaEditOkurijoModel | haraiJuryo | Double | TB103_OKURIJO | HARAI_JURYO | 下払重量 | I/O |
| 28 | OkurijoHaisyaEditOkurijoModel | haraiKosu | Integer | TB103_OKURIJO | HARAI_KOSU | 下払個数 | I/O |
| 29 | OkurijoHaisyaEditOkurijoModel | sijiSyasyuCd | String | TB103_OKURIJO | SIJI_SYASYU_CD | 指示車種 | I/O |
| 30 | OkurijoHaisyaEditHaisyaModel | haisyaNo | String | TB301_HAISYA_JISSEKI | HAISYA_NO | 配車No | O |
| 31 | OkurijoHaisyaEditHaisyaModel | haisyabi | String | TB301_HAISYA_JISSEKI | HAISYABI | 積込日 | I/O |
| 32 | OkurijoHaisyaEditHaisyaModel | gyosyaCd | String | TB301_HAISYA_JISSEKI | GYOSYA_CD | 業者CD | I/O |
| 33 | OkurijoHaisyaEditHaisyaModel | gosyaNo | String | TB301_HAISYA_JISSEKI | GOSYA_NO | 号車No | I/O |
| 34 | OkurijoHaisyaEditHaisyaModel | syasyuCd | String | TB301_HAISYA_JISSEKI | SYASYU_CD | 車種CD | I/O |
| 35 | OkurijoHaisyaEditHaisyaModel | driverCd | String | TB301_HAISYA_JISSEKI | DRIVER_CD | ドライバーCD | I/O |
| 36 | OkurijoHaisyaEditHaisyaModel | driverNm | String | TB301_HAISYA_JISSEKI | DRIVER_NM | ドライバー名 | I/O |
| 37 | OkurijoHaisyaEditHaisyaModel | keiroCd | String | TB301_HAISYA_JISSEKI | KEIRO_CD | 経路CD | I/O |
| 38 | OkurijoHaisyaEditHaisyaModel | daisyaCd | String | TB301_HAISYA_JISSEKI | DAISYA_CD | 台車CD | I/O |

### 1.9 業務ルール

| No. | ルール | 条件 | 処理内容 | ソース |
| --- | ------ | ---- | -------- | ------ |
| 1 | 未登録データ確認 | 検索・クリア操作時 | 未登録の編集データが存在する場合、確認ダイアログ (JBUS5300I01) を表示して破棄するか確認する | [Source: OkurijoHaisyaEditAction.as:140-160] |
| 2 | 幹線データ生成チェック | 更新・送り状編集操作時 | TGCKAN件数 (tgckanCnt) が存在する送り状は編集・更新対象外。エラーメッセージ (IKINAI_JBUS0100I01) を表示する | [Source: OkurijoHaisyaEditAction.as:244-252] |
| 3 | 参照/更新モード制御 | 参照検索/更新検索 | 参照検索ではグリッド編集不可、更新検索では編集可能。モードラベルのスタイルも切り替わる | [Source: OkurijoHaisyaEditAction.as:131-196] |
| 4 | 選択連動（送り状→配車） | 送り状チェックON時 | 同一配車Noを持つ関連配車行もチェックONにする | [Source: OkurijoHaisyaEditAction.as:526-537] |
| 5 | 選択連動（配車→送り状） | 配車チェックON時 | 同一配車Noを持つ関連送り状行もチェックONにする（未割付行は除外） | [Source: OkurijoHaisyaEditAction.as:568-579] |
| 6 | JISコード検証 | 更新処理のサーバー検証 | 発地区CD (hatuTikuCd) がZipcodeMasterに存在しない場合エラー (JBUS5300E03) | [Source: OkurijoHaisyaEditLogicImpl.java:535-543] |
| 7 | 配車日一意制約 | 配車更新時 | 配車日を変更した場合、同一キー (eigyoCd+haisyaNo+haisyabi) のレコードが既存ならエラー (JBUS5300E02) | [Source: OkurijoHaisyaEditLogicImpl.java:911-924] |
| 8 | 業者変更時の配車解除・再割付 | 配車更新時 | 配車済で業者が変更された場合、一旦配車解除→号車再割付を行う | [Source: OkurijoHaisyaEditLogicImpl.java:896-989] |
| 9 | 号車マスタ自動登録 | 配車更新時 | 業者CDと号車Noが設定されておりMTB222_GOSYAに未登録の場合、号車マスタを自動INSERT | [Source: OkurijoHaisyaEditLogicImpl.java:991-996] |
| 10 | まとめ送り状親子構造 | 検索結果表示 | mtmKbn=親の送り状にmtmKbn=子の送り状をchildren配列として格納し、ツリー表示する | [Source: OkurijoHaisyaEditLogicImpl.java:470-496] |
| 11 | 子送り状への変更伝播 | グリッド編集時 | 親送り状の値変更は子送り状にも同値を伝播する (helper.setChildOkurijo) | [Source: OkurijoHaisyaEditAction.as:601-624] |
| 12 | 送り状コピー初期値 | コピー新規登録時 | まとめ区分=集約無、配車済フラグ=未配車、運行回数=0、各種送信フラグ=未送信で設定する | [Source: OkurijoHaisyaEditLogicImpl.java:598-887] |
| 13 | SKG自動計算 | 送り状更新時 | skg = Math.ceil(haraiJuryo)。上限99999 | [Source: OkurijoHaisyaEditLogicImpl.java:579-583] |
| 14 | 経路コード非活性制御 | 初期表示時 | 自拠点コードでMTB010_CODE_MGR (経路コード更新不可) を検索し、データ存在時は経路CDコンボを非活性にする | [Source: OkurijoHaisyaEditLogicImpl.java:310-323] |
| 15 | 配車結果送信履歴登録 | 配車更新時 | ドライバー名変更 or 配車済業者変更の場合、配車結果送信履歴を登録する | [Source: OkurijoHaisyaEditLogicImpl.java:903-906] |
| 16 | 請求検収日・下払検収日算出 | 送り状更新時 | OMS共通管理マスタ (MTB232) と得意先マスタ (MTB215) を参照し、請求検収日・請求勘定年月・下払検収日を算出する | [Source: OkurijoHaisyaEditLogicImpl.java:356-380] |

### 1.10 エラーメッセージ

| エラーID | メッセージ | 表示条件 | 種別 | 発生元 | 備考 |
| -------- | ---------- | -------- | ---- | ------ | ---- |
| ERR_OKURIJO_001 | JBUS5300I01: 未登録のデータがあります。破棄してよろしいですか？ | 検索・クリア時に未登録データが存在する場合 | Warning | 画面側 | YES/NOダイアログ |
| ERR_OKURIJO_002 | JCMNE000012: {0}を選択してください | 送り状が0件で送り状編集・一括編集を実行した場合 | Error | 画面側 | パラメータ: "送り状" |
| ERR_OKURIJO_003 | JCMNI000002: 更新しますか？ | 更新ボタン押下時 | Info | 画面側 | YES/NOダイアログ |
| ERR_OKURIJO_004 | JCMNI000012: 更新が完了しました | 更新処理成功時 | Info | 画面側 | OKダイアログ |
| ERR_OKURIJO_005 | IKINAI_JBUS0100I01: {0}送り状は{1}対象外です | TGCKAN生成済送り状に対する操作時 | Error | 画面側 | パラメータ: "幹線データを生成した", "更新"/"送り状編集" |
| ERR_OKURIJO_006 | JCMNE000011: {0}を入力してください | 検索条件バリデーション（日付未入力） | Error | 画面側 | バリデータ自動表示 |
| ERR_OKURIJO_007 | JCMNE000012: {0}を選択してください | 検索条件バリデーション（日付項目未選択） | Error | 画面側 | バリデータ自動表示 |
| ERR_OKURIJO_008 | JBUS5300E03: 発地区CD {1} は郵便番号マスタに存在しません | JISコード検証失敗 | Error | API側 | サーバーサイド検証 |
| ERR_OKURIJO_009 | JBUS5300E02: 配車No {0} の配車日 {1} は既に存在しています | 配車日一意制約違反 | Error | API側 | サーバーサイド検証 |
| ERR_OKURIJO_010 | JCMNE000019: {0}の形式が正しくありません | 発地区CDの正規表現チェック失敗 | Error | 画面側 | ^[0-9]{5}$ |
| ERR_OKURIJO_011 | JCMNE000015: {0}バイト以下で入力してください | バイト数超過 | Error | 画面側 | 各TextColumn項目 |
| ERR_OKURIJO_012 | JCMNE000011: {0}を入力してください | 送り状一覧必須項目（作業日/出荷日/納期/請求品種CD/請求重量/請求個数/請求立米/下払品種CD/下払重量/下払個数/下払立米/邸No） | Error | 画面側 | バリデータ自動表示 |
| ERR_OKURIJO_013 | JCMNE000012: {0}を選択してください | 送り状一覧必須選択項目（配送区分/指示車種） | Error | 画面側 | バリデータ自動表示 |

### 1.11 権限マトリクス

| ロール | 検索 | 登録 | 更新 | 削除 | CSV | 承認 |
| ------ | ---- | ---- | ---- | ---- | --- | ---- |
| 配送管理者 | ✓ | - | ✓ | - | - | - |
| 営業所管理者 | ✓ | - | ✓ | - | - | - |
| 配車担当者 | ✓ | - | ✓ | - | - | - |

※ 本画面では新規登録・削除・CSV出力のボタンは存在しない。送り状コピー（新規登録相当）は更新ボタンの更新処理内で実行される。権限制御はセッション単位の営業所コードで暗黙的に行われる。

### 1.12 テーブルアクセス

| Table | JP Name | C | R | U | D | DAO Class | 備考 |
| ----- | ------- | - | - | - | - | --------- | ---- |
| MTB001_DATE | 日付管理マスタ | - | ✓ | - | - | MTB001DateDao | 現在日付取得 |
| MTB010_CODE_MGR | コードマスタ | - | ✓ | - | - | MTB010CodeMgrDao | 各種コンボデータ取得。経路コード更新不可判定 |
| MTB201_EIGYO | 営業所マスタ | - | ✓ | - | - | MTB201EigyoDao | 営業所情報取得 |
| MTB214_TIKU_GRP | 地区グループマスタ | - | ✓ | - | - | MTB214TikuGrpDao | 地区Gコンボデータ |
| MTB215_TOKUISAKI | 得意先マスタ | - | ✓ | - | - | MTB215TokuisakiDao | 荷主コンボデータ。請求勘定年月算出 |
| MTB216_NO_CONTROL | Noコントロールマスタ | - | ✓ | ✓ | - | MTB216NoControlDao | 送り状No採番 |
| MTB221_HAISO_GYOSYA | 配送業者マスタ | - | ✓ | - | - | MTB221HaisoGyosyaDao | 業者コンボデータ |
| MTB222_GOSYA | 号車マスタ | ✓ | ✓ | - | - | MTB222GosyaDao | 号車マスタ自動登録。号車コンボデータ |
| MTB223_DRIVER | ドライバーマスタ | - | ✓ | - | - | MTB223DriverDao | ドライバーコンボデータ |
| MTB224_SYASYU | 車種マスタ | - | ✓ | - | - | MTB224SyasyuDao | 車種コンボデータ |
| MTB232_OMS_CMN_MANAGE | OMS共通管理マスタ | - | ✓ | - | - | MTB232OmsCmnManageDao | 請求検収日算出 |
| MTB233_DAISYA | 台車マスタ | - | ✓ | - | - | MTB233DaisyaDao | 台車コンボデータ |
| TB103_OKURIJO | 送り状テーブル | ✓ | ✓ | ✓ | - | TB103OkurijoDao | 送り状検索・更新・コピー新規登録。排他制御 |
| TB301_HAISYA_JISSEKI | 配車実績テーブル | - | ✓ | ✓ | - | TB301HaisyaJissekiDao | 配車検索・更新。一意制約チェック。配車解除 |
| TB401_OKURIJO_FARE | 送り状運賃テーブル | ✓ | - | - | - | TB401OkurijoFareDao | コピー送り状の運賃新規登録 |
| ZIPCODE_MASTER | 郵便番号マスタ | - | ✓ | - | - | ZipcodeMasterDao | JISコード検証 |

### 1.13 SQL定義

#### SQL-001: 送り状一覧検索

- **Type**: SELECT
- **Used by**: search → selectOkuijoList (Section 1.7.2)

```sql
-- okurijoDao.selectForOkurijoHaisyaEdit(searchCondition)
-- 検索条件: eigyoCd, dateItemKbn, dateFrom/To, haisoKbnList, ninusiList,
--           tikuGrpList, okuEntKbnList, okurisakiNm(LIKE), okurisakiAdr(LIKE),
--           okurisakiJis, seikyuHinsyuCd, seikyuHinsyuNm(LIKE), teiNo,
--           hatuSokoCd, syukoNo, okuNo, haraiHinsyuCd, haraiHinsyuNm(LIKE),
--           kiji(LIKE), keiroCdOkurijo, buturyoItemFrom/To, dispOrder
-- 結果: OkurijoHaisyaEditOkurijoModel リスト（まとめ区分ソート含む）
SELECT tb103.*, ...
FROM TB103_OKURIJO tb103
WHERE tb103.EIGYO_CD = :eigyoCd
  AND tb103.DEL_FLG = '0'
  AND <日付条件: dateItemKbn に応じて SAGYOBI/SYUKABI/NOKIBI 等を切り替え>
  AND <各種条件: IN句, LIKE, 範囲等>
ORDER BY <dispOrder による動的ソート>
```

#### SQL-002: 配車一覧検索

- **Type**: SELECT
- **Used by**: search → selectHaisyaList (Section 1.7.2)

```sql
-- haisyaDao.selectForOkurijoHaisyaEdit(searchCondition)
-- 検索条件: 送り状検索条件に加え、haisyabiFrom/To, status, gyosyaCdList,
--           gosyaNo, syasyuCd, driverNm(LIKE), keiroCdHaisya
SELECT tb301.*, ...
FROM TB301_HAISYA_JISSEKI tb301
  JOIN TB103_OKURIJO tb103 ON tb301.EIGYO_CD = tb103.EIGYO_CD
    AND tb301.HAISYA_NO = tb103.HAISYA_NO
    AND tb301.HAISYABI = tb103.TUMIKOMIBI
WHERE tb301.EIGYO_CD = :eigyoCd
  AND tb301.DEL_FLG = '0'
  AND <各種条件>
```

#### SQL-003: 送り状更新

- **Type**: UPDATE
- **Used by**: update → updateOkurijo (Section 1.7.4)

```sql
-- okurijoDao.updateForOkurijoHaisyaEdit(entity)
UPDATE TB103_OKURIJO
SET SAGYOBI = :sagyobi, SYUKABI = :syukabi, NOKIBI = :nokibi,
    HAISO_KBN = :haisoKbn, HATU_TIKU_CD01 = :hatuTikuCd01,
    HATU_TIKU_CD02 = :hatuTikuCd02, HATU_SOKO_CD = :hatuSokoCd,
    SEIKYU_HINSYU_CD = :seikyuHinsyuCd, SEIKYU_HINSYU_NM = :seikyuHinsyuNm,
    SEIKYU_JURYO = :seikyuJuryo, SEIKYU_HAISO_BUTURYO = :seikyuHaisoButuryo,
    SEIKYU_KOSU = :seikyuKosu, SEIKYU_CONV_RYUBEI = :seikyuConvRyubei,
    HARAI_HINSYU_CD = :haraiHinsyuCd, HARAI_HINSYU_NM = :haraiHinsyuNm,
    HARAI_JURYO = :haraiJuryo, HARAI_HAISO_BUTURYO = :haraiHaisoButuryo,
    HARAI_KOSU = :haraiKosu, HARAI_JITU_RYUBEI = :haraiJituRyubei,
    SIJI_SYASYU_CD = :sijiSyasyuCd, HAISYA_KIJI01 = :haisyaKiji01,
    HAISYA_KIJI02 = :haisyaKiji02, BIKO = :biko,
    HAISYA_SYORI_KBN = :haisyaSyoriKbn, YUSO_KBN = :yusoKbn,
    RYOKIN_KBN = :ryokinKbn, KEIRO_CD = :keiroCd, TEI_NO = :teiNo,
    SKG = :skg, SEIKYU_KENSYUBI = :seikyuKensyubi,
    HARAI_KENSYUBI = :haraiKensyubi, SEIKYU_KANJYO_YM = :seikyuKanjyoYm,
    UPD_DT = CURRENT_TIMESTAMP, FLEX_CLIENTID = :flexClientid
WHERE EIGYO_CD = :eigyoCd AND OKU_NO = :okuNo AND DEL_FLG = '0'
```

#### SQL-004: 配車実績更新

- **Type**: UPDATE
- **Used by**: update → updateHaisya (Section 1.7.4)

```sql
-- haisyaDao.updateForOkurijoHaisyaEdit(entity, lastHaisyabi)
UPDATE TB301_HAISYA_JISSEKI
SET HAISYABI = :haisyabi, GYOSYA_CD = :gyosyaCd, GOSYA_NO = :gosyaNo,
    SYASYU_CD = :syasyuCd, SYAHUKU = :syahuku, DRIVER_CD = :driverCd,
    DRIVER_NM = :driverNm, DRIVER_TEL = :driverTel,
    KEIRO_CD = :keiroCd, DAISYA_CD = :daisyaCd,
    UPD_DT = CURRENT_TIMESTAMP, FLEX_CLIENTID = :flexClientid
WHERE EIGYO_CD = :eigyoCd AND HAISYA_NO = :haisyaNo
  AND HAISYABI = :lastHaisyabi AND DEL_FLG = '0'
```

#### SQL-005: 送り状コピー（新規登録）

- **Type**: INSERT
- **Used by**: update → insertOkurijo (Section 1.7.4)

```sql
-- okurijoDao.insert(entity) + okurijoFareDao.insert(fareEntity)
INSERT INTO TB103_OKURIJO (EIGYO_CD, OKU_NO, ...) VALUES (:eigyoCd, :okuNo, ...)
INSERT INTO TB401_OKURIJO_FARE (EIGYO_CD, OKU_NO, ...) VALUES (:eigyoCd, :okuNo, ...)
```

### 1.14 実装ノート

- **Legacy Tech**: Adobe Flex 4 (MXML + ActionScript 3) + Java (Seasar2 Framework, S2JDBC)
- **Target Tech**: React + TypeScript (フロントエンド) + Java/Spring Boot (バックエンド)
- **Expected行数**: 送り状一覧: 数十~数百件（営業所・日付条件による）、配車一覧: 数十~数百件
- **ページネーション**: なし（全件一括取得）
- **既知の制約**:
  - まとめ送り状の親子ツリー表示は CAdvancedDataGrid の treeColumn+groupItemRenderer で実現しており、React側では同等のツリーグリッドコンポーネントが必要
  - グリッド内セル編集（DateColumn, TextColumn, ComboColumn, CheckColumn, ButtonColumn の5種）は専用ItemRendererで実装されており、React移行時にインラインエディタの設計が重要
  - lockedColumnCount (送り状=6列、配車=5列) による固定列機能が必要
  - 排他制御は tableRowId + updCnt ベース（楽観的ロック）
  - 配車更新時の業者変更→配車解除→再割付は複数テーブルにまたがるトランザクション処理
  - 号車マスタ自動登録は配車更新時の副作用としてINSERTが発生する
- **移行ノート**:
  - 検索条件の CMultiSelector / PartialMatchSelector は React の多選択コンポーネント（react-select等）に置き換え
  - CAdvancedDataGrid のツリー機能は AG Grid / TanStack Table 等のツリーデータ対応グリッドで実現
  - Pod (ドラッグ・リサイズ可能パネル) は Resizable Split Pane で代替
  - サブウィンドウ（モーダルポップアップ）は React Modal / Dialog コンポーネントで実現
  - 経路コード更新不可フラグによる動的な活性/非活性制御をフロントエンドで実装する

### 1.15 未解決事項

- [ ] OQ-001: helper.existUnregisteredData() の判定ロジック詳細（Helper.as未提供のため推定）。コピー送り状の有無やグリッド編集状態で判定していると推定される -- owner: 開発チーム
- [ ] OQ-002: helper.validateBeforUpdate() のバリデーション詳細。OkurijoListValidator + HaisyaListValidator の全項目一括実行と推定されるが、Helper.as未提供のため確認が必要 -- owner: 開発チーム
- [ ] OQ-003: helper.copyOkurijo() のクライアントサイドコピーロジック詳細。グリッドへの行追加方法とoriginalOkuNoの設定方法の確認が必要 -- owner: 開発チーム
- [ ] OQ-004: 配車更新時の号車マスタ自動登録ロジック (LogicImpl L991以降) の全容。号車マスタの初期値設定の確認が必要 -- owner: 開発チーム
- [ ] OQ-005: 請求検収日 (setSeikyuKensyubi) / 下払検収日 (getHaraiKensyubi) / 請求勘定年月 (seikyuKanjyoYm) の算出ロジック詳細。OMS共通管理マスタ・得意先締切日との比較ロジックの確認が必要 -- owner: 開発チーム
- [ ] OQ-006: InvoiceRegistrationView / BatchEditOkurijoView / BatchEditHaisyaView のサブウィンドウ仕様は本画面仕様書のスコープ外。別途設計書が必要 -- owner: BA
- [ ] OQ-007: 配車結果送信履歴登録 (CarDispatchHelper.insertForHaisyaSendHistory) の送信先及びデータフォーマットの確認が必要 -- owner: 開発チーム
