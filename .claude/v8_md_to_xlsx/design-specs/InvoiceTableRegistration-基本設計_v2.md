# JIGS-TMS（住宅配送システム） 画面仕様書

## 表紙

- **システム名**: JIGS-TMS（住宅配送システム）
- **機能名**: 送り状テーブル登録
- **画面ID**: JBus3700
- **年月日**: 2026-03-30
- **会社名**: Fabbi
- **作成者**: FARE (AI Reverse Engineering)
- **承認者**: {承認者名}

---

## 改訂履歴

| 版数 | 日付 | 関連機能 | 変更内容 | 変更者 | 備考 |
| ---- | ---- | -------- | -------- | ------ | ---- |
| 1.0 | 2026-03-30 | (-) | 新規作成 | FARE | Legacy: InvoiceTableRegistrationView.mxml, InvoiceTableRegistrationAction.as, InvoiceTableRegistrationHelper.as, InvoiceTableRegistrationBehavior.as, InvoiceTableRegistrationLogicImpl.java, InvoiceTableRegistrationService.java, InvoiceTableRegistrationDto.java, InvoiceTableRegistrationValidator.mxml |

---

## 画面一覧

1. [送り状テーブル登録](#1-送り状テーブル登録)

---

## 画面処理遷移図

```mermaid
flowchart LR
    Menu[メインメニュー] -->|業務メニュー選択| Current[送り状テーブル登録<br/>JBus3700]
    Current -->|検索| Current
    Current -->|登録| Current
    Current -->|CSV出力| CSV[CSVファイル]
    Current -->|請求先選択| SubBnri[分類情報選択<br/>SearchBnriInfoView]
    Current -->|発着選択| SubAddr[発着地選択<br/>SearchDepatureToArrivalView]
    Current -->|配車選択| SubHaisya[配車情報選択<br/>SearchHaisyaInfoView]
    Current -->|住所検索| SubAddress[住所検索<br/>SearchAddressView]
    SubBnri -->|選択完了| Current
    SubAddr -->|選択完了| Current
    SubHaisya -->|選択完了| Current
    SubAddress -->|選択完了| Current
    Current -->|閉じる| Menu

    style Current fill:#d1ecf1
    style Menu fill:#f8d7da
    style CSV fill:#fff3cd
    style SubBnri fill:#e8daef
    style SubAddr fill:#e8daef
    style SubHaisya fill:#e8daef
    style SubAddress fill:#e8daef
```

**凡例**：
- **業務メニュー選択**: メインメニューから送り状テーブル登録画面を開く
- 本画面は検索条件に基づく送り状データの一括表示・編集・登録を行う業務画面である
- グリッド内のインラインボタンにより3種のサブウィンドウ（分類情報・発着地・配車情報）を呼び出す

---

## 1. 送り状テーブル登録

### 1.1 画面概要

- **画面ID**: JBus3700
- **画面名**: 送り状テーブル登録 (InvoiceTableRegistration)
- **画面種別**: 業務
- **目的**: 過去データ検索条件に基づき送り状データを一覧表示し、セル単位の直接編集・行コピー・サブウィンドウ連携により、請求運賃・下払運賃を含む送り状情報を一括登録する
- **利用者**: 配送管理者、営業所管理者、経理担当者
- **関連DTO**: `InvoiceTableRegistrationDto` (extends `BaseDto`)
- **関連テーブル**: TB103_OKURIJO, TB401_OKURIJO_FARE, TB301_HAISYA_JISSEKI, MTB201_EIGYO, MTB215_TOKUISAKI, MTB216_NO_CONTROL, MTB221_HAISO_GYOSYA, MTB222_GOSYA, MTB223_DRIVER, MTB224_SYASYU, MTB232_OMS_CMN_MANAGE, MTB253_TUMITI, MTB264_JITYO_KBN, MTB600_BUZAI_CTL, MTB601_BUZAI_MDL, MTB010_CODE_MGR, MTB020_CODE_PRINT
- **サービス名**: `invoiceTableRegistrationService`

| Legacy Source | Language | LOC | Notes |
|--------------|----------|-----|-------|
| InvoiceTableRegistrationView.mxml | MXML (Flex) | 1652 | 画面レイアウト・インラインScript（コピー、発着設定、配車設定、分類設定処理） |
| InvoiceTableRegistrationAction.as | ActionScript 3 | ~500 | イベントハンドラ・サービス呼出（検索、登録、CSV出力、住所検索、セル操作） |
| InvoiceTableRegistrationHelper.as | ActionScript 3 | ~200+ | ヘルパー（初期値設定、検索リクエスト組立、グリッド操作、バリデーション連携） |
| InvoiceTableRegistrationBehavior.as | ActionScript 3 | 79 | ビヘイビア（閉じるボタン処理） |
| InvoiceTableRegistrationLogicImpl.java | Java | ~500 | サーバーサイドビジネスロジック（初期化、検索、登録、運賃計算） |
| InvoiceTableRegistrationService.java | Java | 124 | サービスファサード |
| InvoiceTableRegistrationDto.java | Java | 200 | リクエスト/レスポンスDTO |
| InvoiceTableRegistrationValidator.mxml | MXML (Flex) | 28 | 日付バリデーション定義 |

### 1.2 画面遷移

- **前の画面**: メインメニュー（業務メニュー）
- **次の画面**:
  - 検索 → 自画面（検索結果をグリッドに表示）
  - 登録 → 自画面（登録完了後、再検索して最新データ表示）
  - CSV出力 → CSVファイルダウンロード（画面遷移なし）
  - クリア → 自画面（グリッド・フォームを初期化）
  - 請求先選択ボタン → 分類情報選択サブウィンドウ（モーダル）
  - 発着選択ボタン → 発着地選択サブウィンドウ（モーダル）
  - 配車選択ボタン → 配車情報選択サブウィンドウ（モーダル）
  - 住所検索ボタン → 住所検索サブウィンドウ（モーダル）
  - 閉じる → メインメニュー

### 1.3 画面レイアウト

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│ 送り状テーブル登録 (JBus3700)                                                     │
├──────────────────────────────────────────────────────────────────────────────────┤
│ ┌──────────────────────────────────────────┬─────────┬──────────────────────────┐│
│ │ 過去データ検索条件 (panelSearch W:780)    │入力初期値│ データ操作・登録          ││
│ │ ┌────────────────────────────────┬──────┐│(W:125)  │ (panelDataControl)       ││
│ │ │ 左70%                         │右30% ││         │                          ││
│ │ │ *作業日 [From]～[To]          │荷主  ││*ﾃﾞﾌｫﾙﾄ  │[全選択][全解除]           ││
│ │ │  送り先名[____220px]          │[Multi││ 日付    │                          ││
│ │ │  発地区コード[___100][住所検索]│ Sel] ││[DateFld]│[登録]  サマリグリッド     ││
│ │ │  車番[___75px]                │業者  ││         │ ┌──┬──┬────┬────┬──┐    ││
│ │ │  大分類[AutoComplete 150]     │[Multi││         │ │  │件│請求│下払│粗利│    ││
│ │ │  中分類[AutoComplete 220]     │ Sel] ││         │ │  │数│運賃│運賃│    │    ││
│ │ │  住所[____470px]              │積地  ││         │ └──┴──┴────┴────┴──┘    ││
│ │ │  □過去データを非表示          │[__170││         │              [CSV出力]    ││
│ │ │       [クリア] [検索]         │]     ││         │                          ││
│ │ └────────────────────────────────┴──────┘│         │                          ││
│ └──────────────────────────────────────────┴─────────┴──────────────────────────┘│
├──────────────────────────────────────────────────────────────────────────────────┤
│ データグリッド (dataGridOkurijo) 全幅・横スクロール・セル編集可                     │
│ ┌──┬────┬─────┬─────┬─────┬─────────────────────────────────────────────────┐    │
│ │☑ │ｺﾋﾟｰ│請求先│発着  │配車  │...動的列(DBから取得: gridPropertiesList)...     │    │
│ │  │    │選択  │選択  │選択  │ 作業日/出荷日/荷主/積地/送り先/請求運賃/下払等│    │
│ ├──┼────┼─────┼─────┼─────┼─────────────────────────────────────────────────┤    │
│ │  │[btn]│[btn] │[btn] │[btn] │ セル直接編集（Tab/Enter移動対応）             │    │
│ └──┴────┴─────┴─────┴─────┴─────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────────────────┘
```

- **レイアウト画像**: `InvoiceTableRegistration.png` を参照

**ボタン定義**:

| ボタン名 | ボタンID | 配置 | 活性/非活性 | 画面遷移 | 備考 |
| -------- | -------- | ---- | ----------- | -------- | ---- |
| 住所検索 | buttonAddress | 検索パネル内（発地区コード横） | 常時活性 | 住所検索サブウィンドウ（モーダル） | 発地区コード・住所を住所検索サブウィンドウで入力する |
| クリア | buttonClear | 検索パネル内下部 | 常時活性 | 自画面（初期化） | グリッド・フォームをクリアし、バリデーションを実行する |
| 検索 | buttonSearch | 検索パネル内下部 | 常時活性 | 自画面 | 検索条件に基づき送り状一覧を取得する。バリデーション成功時のみ実行 |
| 全選択 | buttonSelectAll | データ操作パネル内左上 | 常時活性 | なし | グリッド全行のチェックボックスをONにする |
| 全解除 | buttonReleaseAll | データ操作パネル内左下 | 常時活性 | なし | グリッド全行のチェックボックスをOFFにする |
| 登録 | buttonRegist | データ操作パネル内中央 | 初期非活性。検索後活性 | 自画面 | チェック行の送り状を一括登録する。未チェック行がある場合は警告確認ダイアログを表示。W:100 H:75 |
| CSV出力 | buttonSeikyuCsv | データ操作パネル内サマリグリッド下 | 初期非活性。検索後活性 | なし（ファイルDL） | 請求サマリデータをCSVファイルとしてダウンロードする |
| コピー | buttonCallCopy | グリッドインライン（各行col:1） | 行が編集可能時に活性 | なし | 当該行をコピーして新規行として追加する。日付はデフォルト日付を適用 |
| 請求先選択 | buttonCallBnriInfo | グリッドインライン（各行col:2） | 行が編集可能時に活性 | 分類情報選択サブウィンドウ（モーダル） | 荷主・大分類・品種を選択するサブウィンドウを開く |
| 発着選択 | buttonCallOkuriInfo | グリッドインライン（各行col:3） | 行が編集可能時に活性 | 発着地選択サブウィンドウ（モーダル） | 積地・送り先を選択するサブウィンドウを開く |
| 配車選択 | buttonCallHaisyaInfo | グリッドインライン（各行col:4） | 行が編集可能時に活性 | 配車情報選択サブウィンドウ（モーダル） | 業者・号車・ドライバーを選択するサブウィンドウを開く |

### 1.4 表示項目

#### 1.4.1 検索条件エリア (Search Area - panelSearch)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 作業日 | sagyobiRange | RangePicker | Date | 入力 | - | Start date - End date | - | - | sagyobiFrom/sagyobiTo | InvoiceTableSearchParams | DOM label |
| 2 | 荷主 | ninushi | Select | String | 入力 | - | 選択 | - | - | ninushi | InvoiceTableSearchParams | DOM label |
| 3 | 業者 | gyosya | Select | String | 入力 | - | 選択 | - | - | gyosya | InvoiceTableSearchParams | DOM label |
| 4 | 送り先名 | okurisakiNm | TextInput | String | 入力 | - | テキスト | - | - | okurisakiNm | InvoiceTableSearchParams | DOM label |

#### 1.4.2 データグリッド (Data Grid - dataGridOkurijo)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 選択 | selected | DataGridColumn | Boolean | 入出力 | - | チェック | - | - | selected | InvoiceTableRow | DOM headerは空文字 |
| 2 | 作業日 | sagyobi | DataGridColumn | Date | 入出力 | - | 日付 | - | - | sagyobi | InvoiceTableRow | DOM header |
| 3 | 請求先CD | ninukitaCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | ninukitaCd | InvoiceTableRow | DOM header |
| 4 | 荷主名 | ninuNm | DataGridColumn | String | 出力 | - | テキスト | - | - | ninuNm | InvoiceTableRow | DOM header |
| 5 | 送り先CD | okurisakiCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiCd | InvoiceTableRow | DOM header |
| 6 | 送り先名 | okurisakiNm | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiNm | InvoiceTableRow | DOM header |
| 7 | 郵便番号 | okurisakiZipCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiZipCd | InvoiceTableRow | DOM header |
| 8 | 住所 | okurisakiAdr | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiAdr | InvoiceTableRow | DOM header |
| 9 | 地区CD | okurisakiTikuCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | okurisakiTikuCd | InvoiceTableRow | DOM header |
| 10 | 発地区CD | hatuTikuCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | hatuTikuCd | InvoiceTableRow | DOM header |
| 11 | 積地 | tumitiCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | tumitiCd | InvoiceTableRow | DOM header |
| 12 | 品種CD | hinsyuCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | hinsyuCd | InvoiceTableRow | DOM header |
| 13 | 品種名 | hinsyuNm | DataGridColumn | String | 出力 | - | テキスト | - | - | hinsyuNm | InvoiceTableRow | DOM header |
| 14 | 請求個数 | seikyuKosu | DataGridColumn | Number | 入出力 | - | 数値 | - | - | seikyuKosu | InvoiceTableRow | DOM header |
| 15 | 請求重量 | seikyuJuryo | DataGridColumn | Number | 入出力 | - | 数値 | - | - | seikyuJuryo | InvoiceTableRow | DOM header |
| 16 | 請求数量 | seikyuSuryo | DataGridColumn | Number | 入出力 | - | 数値 | - | - | seikyuSuryo | InvoiceTableRow | DOM header |
| 17 | 請求運賃 | seikyuFare | DataGridColumn | Number | 入出力 | - | 金額 | - | - | seikyuFare | InvoiceTableRow | DOM header |
| 18 | 下払個数 | haraiKosu | DataGridColumn | Number | 入出力 | - | 数値 | - | - | haraiKosu | InvoiceTableRow | DOM header |
| 19 | 下払重量 | haraiJuryo | DataGridColumn | Number | 入出力 | - | 数値 | - | - | haraiJuryo | InvoiceTableRow | DOM header |
| 20 | 下払運賃 | haraiFare | DataGridColumn | Number | 入出力 | - | 金額 | - | - | haraiFare | InvoiceTableRow | DOM header |
| 21 | 粗利 | arari | DataGridColumn | Number | 出力 | - | 金額 | - | - | arari | InvoiceTableRow | DOM header |
| 22 | 高速代 | highwayFee | DataGridColumn | Number | 入出力 | - | 金額 | - | - | highwayFee | InvoiceTableRow | DOM header |
| 23 | 駐車代 | parkingFee | DataGridColumn | Number | 入出力 | - | 金額 | - | - | parkingFee | InvoiceTableRow | DOM header |
| 24 | 業者CD | gyosyaCd | DataGridColumn | String | 入出力 | - | テキスト | - | - | gyosyaCd | InvoiceTableRow | DOM header |
| 25 | 業者名 | gyosyaNm | DataGridColumn | String | 出力 | - | テキスト | - | - | gyosyaNm | InvoiceTableRow | DOM header |
| 26 | 号車No | gosyaNo | DataGridColumn | String | 入出力 | - | テキスト | - | - | gosyaNo | InvoiceTableRow | DOM header |
| 27 | 記事 | haisyaKiji01 | DataGridColumn | String | 入出力 | - | テキスト | - | - | haisyaKiji01 | InvoiceTableRow | DOM header |
| 28 | 備考 | biko | DataGridColumn | String | 入出力 | - | テキスト | - | - | biko | InvoiceTableRow | DOM header |
| 29 | エラー | errMsg | DataGridColumn | String | 出力 | - | テキスト | - | - | errMsg | InvoiceTableRow | DOM header |

**備考**: メインデータグリッドの詳細列構成はMTB020_CODE_PRINT設定（PrintApCd=セル送り状）に依存し、営業所ごとに表示列が異なる。固定列はisSelected+4つのインラインボタン列。横スクロール対応。セル直接編集モード。Tab/Enterキーで隣接セルへフォーカス移動。最終行Enterで新規行自動追加。

### 1.5 機能概要

#### 1.5.1 機能一覧

1. 画面初期化（getInitData）
2. 過去データ検索（doSearch）
3. 送り状一括登録（registInvoice）
4. 行コピー（setCopyRow）
5. 請求先選択サブウィンドウ連携（setEditBnri）
6. 発着地選択サブウィンドウ連携（setEditAddress）
7. 配車情報選択サブウィンドウ連携（setEditHaisya）
8. 住所検索サブウィンドウ連携（buttonAddressClick）
9. 全選択・全解除（selectAll / selectReleaseAll）
10. CSV出力（buttonSeikyuCsvClick）
11. セルナビゲーション（Tab/Enterキーフォーカス制御）
12. 運賃契約情報取得（getKeiyakuInfo）
13. 高速料金計算（calHighway）
14. 駐車場料金計算（calcParking）

#### 1.5.2 機能詳細

1. **画面初期化**: 画面表示時にサーバーからマスタデータ（荷主リスト、業者リスト、部材大分類リスト、部材中分類リスト、グリッド項目定義、デフォルト分類設定、消費税情報）を取得する。作業日From=当月1日、作業日To=当月末日、デフォルト日付=システム日付で初期設定する。
2. **過去データ検索**: 入力された検索条件（作業日範囲、荷主、業者、車番、積地、大分類、中分類、送り先名、発地区コード、住所）に基づき、TB103_OKURIJO / TB401_OKURIJO_FAREから送り状データを検索する。結果をメインデータグリッドとサマリグリッドに表示する。
3. **送り状一括登録**: チェック済み行の送り状データをTB103_OKURIJO / TB401_OKURIJO_FAREに登録する。登録前に配車情報チェック（号車マスタ存在確認、重複配車チェック）を実施する。処理件数・登録件数・エラー件数を結果メッセージに表示する。
4. **行コピー**: 選択行のデータを複製し、新規行としてグリッド末尾に追加する。日付項目はデフォルト日付を適用し、送り状No・料金区分は空、各種フラグは初期値、金額0項目は空文字にリセットする。
5. **請求先選択サブウィンドウ連携**: 分類情報選択サブウィンドウ（SearchBnriInfoView）を開き、荷主・大分類・請求品種を選択する。選択結果を該当行に反映する。荷主変更時は送り先情報をクリアする。
6. **発着地選択サブウィンドウ連携**: 発着地選択サブウィンドウ（SearchDepatureToArrivalView）を開き、積地・送り先・地区コード・住所等を選択する。選択結果を該当行に反映する。
7. **配車情報選択サブウィンドウ連携**: 配車情報選択サブウィンドウ（SearchHaisyaInfoView）を開き、業者・号車・車種・運行回数・ドライバーを選択する。選択結果を該当行に反映する。クリア操作時は配車関連項目を全てnullに設定する。
8. **住所検索サブウィンドウ連携**: 住所検索サブウィンドウ（SearchAddressView）を開き、発地区コード・住所を検索・入力する。選択結果を検索条件エリアの発地区コード・住所フィールドに反映する。

### 1.6 イベント一覧

| No. | イベント | 画面遷移 | 振る舞い | サービス呼出 | 処理名称 | チェック有無 |
| --- | -------- | -------- | -------- | ------------ | -------- | ------------ |
| 1 | AssembleComplete | × | 画面初期化 | 有り | getInitData | 無し |
| 2 | buttonSearchClick | × | 検索実行 | 有り | doSearch | 有り（日付バリデーション） |
| 3 | buttonClearClick | × | グリッド・フォームクリア | 無し | clearDataGrid / clearForm | 有り（バリデーション全実行） |
| 4 | buttonAddressClick | ○（サブウィンドウ） | 住所検索サブウィンドウ表示 | 無し（サブ側で実行） | - | 無し |
| 5 | buttonSelectAllClick | × | グリッド全行選択 | 無し | selectAll | 無し |
| 6 | buttonReleaseAllClick | × | グリッド全行解除 | 無し | selectReleaseAll | 無し |
| 7 | buttonRegistClick | × | 送り状一括登録 | 有り | registInvoice | 有り（未チェック行警告、必須チェック、配車情報チェック） |
| 8 | buttonSeikyuCsvClick | × | CSV出力 | 無し | CSV出力処理 | 無し |
| 9 | clickCopyHandler | × | 行コピー | 無し | setCopyRow | 無し |
| 10 | clickBnriHandler | ○（サブウィンドウ） | 請求先選択サブウィンドウ表示 | 無し（サブ側で実行） | setEditBnri | 無し |
| 11 | clickOkurisakiHandler | ○（サブウィンドウ） | 発着選択サブウィンドウ表示 | 無し（サブ側で実行） | setEditAddress | 無し |
| 12 | clickHaisyaHandler | ○（サブウィンドウ） | 配車選択サブウィンドウ表示 | 無し（サブ側で実行） | setEditHaisya | 無し |
| 13 | dataGridOkurijoKeyDown (Enter) | × | 最終行で新規行追加 + フォーカス移動 | 無し | checkLastRow | 無し |
| 14 | dataGridOkurijoKeyDown (Tab) | × | 隣接セルへフォーカス移動 | 無し | dataGridFocusChangeTabKey | 無し |
| 15 | dataGridOkurijoGridCellChange | × | チェックボックス変更 | 無し | addSelectedRow / subtractSelectedRow | 無し |
| 16 | buttonCloseClick | ○ | 画面を閉じる | 無し | CPopUpManager.removePopUp | 無し |

### 1.7 振る舞い定義

#### 1.7.1 画面初期化 (getInitData)

**Scenario**:
- **Given**: ユーザーが送り状テーブル登録画面を開いた
- **When**: AssembleComplete イベントが発生する
- **Then**: マスタデータを取得し、検索条件コンボボックスを初期化し、日付フィールドにデフォルト値を設定する

**処理フロー**:

```mermaid
flowchart TD
    Start([画面表示]) --> Init[操作制限ON]
    Init --> Call[service.getInitData 呼出]
    Call --> SetData[レスポンスDTO受信]
    SetData --> SetDate[日付初期値設定<br/>From=当月1日<br/>To=当月末日<br/>Default=システム日付]
    SetDate --> SetCombo[コンボボックス初期化<br/>荷主/業者/大分類/中分類]
    SetCombo --> SetGrid[グリッド項目定義適用<br/>gridPropertiesList]
    SetGrid --> Release[操作制限OFF]
    Release --> Focus[初期フォーカス設定]
    Focus --> End([完了])

    style Start fill:#e1f5ff
    style End fill:#e1ffe1
```

**処理の流れ**:
1. 操作制限を設定する（二重送信防止）
2. `invoiceTableRegistrationService.getInitData()` を呼び出す
3. レスポンスDTOから荷主リスト（seikyusakiList）をmultiSelectorNinusiに設定する
4. 業者リスト（gyosyaList）をmultiSelectorGyosyaに設定する
5. 部材大分類リスト（buzaiLrgBnriList）をautoCompleteBuzaiLrgBnriに設定する
6. 部材中分類リスト（buzaiMdlBnriList）をautoCompleteBuzaiMdlBnriに設定する
7. デフォルト大分類・中分類・品種をhidden項目に設定する
8. 消費税情報（taxFreight）を保持する
9. グリッド項目定義（gridPropertiesList）をメインデータグリッドに適用する
10. 日付フィールドに初期値を設定する
11. 操作制限を解除する

#### 1.7.2 過去データ検索 (doSearch)

**Scenario**:
- **Given**: ユーザーが検索条件を入力した
- **When**: 検索ボタンをクリックする
- **Then**: バリデーション後、検索条件に基づきデータを取得しグリッドに表示する

**処理フロー**:

```mermaid
flowchart TD
    Start([検索ボタンClick]) --> Validate{バリデーション}
    Validate -->|エラー| ShowErr[エラーメッセージ表示]
    ShowErr --> End2([処理終了])
    Validate -->|成功| Lock[操作制限ON]
    Lock --> Build[検索リクエスト組立<br/>getSearchRequest]
    Build --> Call[service.doSearch 呼出]
    Call --> SetResult[検索結果をグリッドに表示<br/>setSearchResponse]
    SetResult --> SetSummary[サマリグリッド更新]
    SetSummary --> Enable[登録/CSV出力ボタン活性化]
    Enable --> Release[操作制限OFF]
    Release --> End([完了])

    style Start fill:#e1f5ff
    style ShowErr fill:#ffe1e1
    style End fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. CValidator.validateAll で日付バリデーションを実行する
2. エラーがある場合はCAlertでメッセージを表示し処理を中断する
3. helper.getSearchRequest() で検索条件DTOを組み立てる（作業日From/To、荷主配列、業者配列、車番、積地、大分類CD、中分類CD）
4. `invoiceTableRegistrationService.doSearch()` を呼び出す
5. okurijoExcelList をメインデータグリッドに設定する
6. seikyuOkurijoSummaryList をサマリグリッドに設定する
7. 登録ボタン・CSV出力ボタンを活性化する

#### 1.7.3 送り状一括登録 (registInvoice)

**Scenario**:
- **Given**: ユーザーがグリッド上でデータを編集し、対象行をチェックした
- **When**: 登録ボタンをクリックする
- **Then**: チェック済み行を一括登録し、結果を表示する

**処理フロー**:

```mermaid
flowchart TD
    Start([登録ボタンClick]) --> GetData[登録データ取得<br/>getRegistInvoiceData]
    GetData --> CheckEmpty{データ有無}
    CheckEmpty -->|空| End2([処理終了])
    CheckEmpty -->|有り| CheckReq{必須チェック}
    CheckReq -->|NG| End3([処理終了])
    CheckReq -->|OK| CheckUnchecked{未チェック行<br/>有無}
    CheckUnchecked -->|有り| Confirm[警告ダイアログ<br/>JBUS3900I01]
    CheckUnchecked -->|無し| Lock[操作制限ON]
    Confirm -->|YES| Lock
    Confirm -->|NO| End4([処理終了])
    Lock --> CallRegist[service.registInvoice 呼出]
    CallRegist --> ServerCheck[配車情報チェック<br/>号車マスタ存在/重複配車]
    ServerCheck --> FormatDate[日付形式編集<br/>yyyy/MM/dd → yyyyMMdd]
    FormatDate --> Regist[TB103/TB401登録処理]
    Regist --> Result{エラー有無}
    Result -->|エラー有| ShowErrRow[エラー行表示<br/>serviceErrRow]
    Result -->|エラー無| ShowSuccess[完了メッセージ<br/>JBUS3900I02<br/>処理件数/登録件数/エラー件数]
    ShowErrRow --> Release[操作制限OFF]
    ShowSuccess --> Release
    Release --> End([完了])

    style Start fill:#e1f5ff
    style End fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
    style End4 fill:#ffe1e1
    style ShowErrRow fill:#ffe1e1
    style ShowSuccess fill:#e1ffe1
```

**処理の流れ**:
1. helper.getRegistInvoiceData() でチェック済み行のDTO一覧を取得する
2. リストが空またはnullの場合は処理終了する
3. 必須入力チェック（reqFlg）がtrueの場合は処理終了する
4. 未チェック行がある場合（uncheckedFlg=true）、確認ダイアログ（JBUS3900I01）を表示する
5. 操作制限をONにする
6. `invoiceTableRegistrationService.registInvoice()` を呼び出す
7. サーバー側: checkHaisyaInfo()で配車情報チェックを実行する
8. サーバー側: 日付形式を"/"除去して変換する
9. サーバー側: TB103_OKURIJO / TB401_OKURIJO_FAREに登録する
10. エラー行がある場合はエラー行を強調表示する
11. エラーがない場合は完了メッセージ（JBUS3900I02: 処理件数/登録件数/エラー件数）を表示する
12. 操作制限を解除し、再検索結果を表示する

#### 1.7.4 行コピー (setCopyRow)

**Scenario**:
- **Given**: グリッドにデータが表示されている
- **When**: ユーザーがコピーボタンをクリックする
- **Then**: 該当行を複製し、新規行としてグリッド末尾に追加する

**処理の流れ**:
1. コピー対象行のOkurijoExcelModelをByteArray経由でディープコピーする
2. 新規行のeditable=true, enabled=true, isChecked=true, isSelected=falseに設定する
3. 日付項目（sagyobi, syukabi, genbaHanyubi, nokibi）にデフォルト日付を適用する
4. 金額項目が"0"の場合は空文字にリセットする（請求系30+項目、下払系30+項目）
5. 送り状No（okuNo）、料金区分（ryokinKbn）をnullに設定する
6. 各種フラグ（精算業務支援送信、電子決済送信、電子決済承認）を未送信に初期化する
7. 邸No、配車No、運賃計算関連項目をリセットする
8. グリッドのdataProviderに追加し、レイアウトを再読み込みする

### 1.8 データマッピング

| No. | DTO Class | DTO Field | Java Type | DB Table | DB Column | 画面項目名 | I/O |
| --- | --------- | --------- | --------- | -------- | --------- | ---------- | --- |
| 1 | InvoiceTableRegistrationDto | sagyobiFrom | String | - | - | 作業日From | I |
| 2 | InvoiceTableRegistrationDto | sagyobiTo | String | - | - | 作業日To | I |
| 3 | InvoiceTableRegistrationDto | ninuCd | String | - | - | 荷主コード | I |
| 4 | InvoiceTableRegistrationDto | kitaCd | String | - | - | 寄託者コード | I |
| 5 | InvoiceTableRegistrationDto | ninukitaCd | String | - | - | 荷主寄託者コード | I |
| 6 | InvoiceTableRegistrationDto | ninusiArray | String[] | - | - | 選択荷主配列 | I |
| 7 | InvoiceTableRegistrationDto | gyosyaArray | String[] | - | - | 選択業者配列 | I |
| 8 | InvoiceTableRegistrationDto | SyaNo | String | - | - | 車番 | I |
| 9 | InvoiceTableRegistrationDto | Tumiti | String | - | - | 積地 | I |
| 10 | InvoiceTableRegistrationDto | buzaiLrgBnriCd | String | - | - | 部材大分類コード | I |
| 11 | InvoiceTableRegistrationDto | buzaiMdlBnriCd | String | - | - | 部材中分類コード | I |
| 12 | InvoiceTableRegistrationDto | okurijoExcelList | List\<OkurijoExcelModel\> | TB103_OKURIJO / TB401_OKURIJO_FARE | 複数列 | 送り状一覧 | I/O |
| 13 | InvoiceTableRegistrationDto | seikyuOkurijoSummaryList | List\<OkurijoExcelModel\> | TB103_OKURIJO | 集計 | サマリ一覧 | O |
| 14 | InvoiceTableRegistrationDto | seikyusakiList | List\<TokuisakiModel\> | MTB215_TOKUISAKI | 複数列 | 荷主リスト | O |
| 15 | InvoiceTableRegistrationDto | gyosyaList | List\<HaisoGyosyaModel\> | MTB221_HAISO_GYOSYA | 複数列 | 業者リスト | O |
| 16 | InvoiceTableRegistrationDto | buzaiLrgBnriList | List\<BuzaiCtlModel\> | MTB600_BUZAI_CTL | 複数列 | 部材大分類リスト | O |
| 17 | InvoiceTableRegistrationDto | buzaiMdlBnriList | List\<BuzaiMdlModel\> | MTB601_BUZAI_MDL | 複数列 | 部材中分類リスト | O |
| 18 | InvoiceTableRegistrationDto | gridPropertiesList | List\<DispItemPropertiesModel\> | MTB020_CODE_PRINT | 複数列 | グリッド項目定義 | O |
| 19 | InvoiceTableRegistrationDto | taxFreight | CodeMgrModel | MTB010_CODE_MGR | CD_NM | 消費税情報 | O |
| 20 | InvoiceTableRegistrationDto | defaultBuzaiLrgBnriList | List\<CodePrintModel\> | MTB020_CODE_PRINT | 複数列 | デフォルト大分類 | O |
| 21 | InvoiceTableRegistrationDto | defaultBuzaiMdlBnriList | List\<CodePrintModel\> | MTB020_CODE_PRINT | 複数列 | デフォルト中分類 | O |
| 22 | InvoiceTableRegistrationDto | defaultHinsyuList | List\<CodePrintModel\> | MTB020_CODE_PRINT | 複数列 | デフォルト品種 | O |
| 23 | InvoiceTableRegistrationDto | uncheckedFlg | Boolean | - | - | 未チェック有りフラグ | I |
| 24 | InvoiceTableRegistrationDto | reqFlg | Boolean | - | - | 必須入力チェック | I |
| 25 | InvoiceTableRegistrationDto | errMessage | String | - | - | エラーメッセージ | O |
| 26 | InvoiceTableRegistrationDto | errGyosyaCd | String | - | - | エラー業者CD | O |
| 27 | InvoiceTableRegistrationDto | errGosyaNo | String | - | - | エラー号車NO | O |
| 28 | InvoiceTableRegistrationDto | errUnkoKaisu | String | - | - | エラー運行回数 | O |
| 29 | InvoiceTableRegistrationDto | procCnt | Integer | - | - | 処理件数 | O |
| 30 | InvoiceTableRegistrationDto | insCnt | Integer | - | - | 登録件数 | O |
| 31 | InvoiceTableRegistrationDto | errCnt | Integer | - | - | エラー件数 | O |
| 32 | InvoiceTableRegistrationDto | updateOkurijoExcelModel | OkurijoExcelModel | - | - | 更新用送り状モデル | I |
| 33 | InvoiceTableRegistrationDto | selectedRow | Integer | - | - | グリッド選択行 | I |
| 34 | InvoiceTableRegistrationDto | tgcCalcFlg | String | MTB201_EIGYO | TGC_CALC_FLG | TGC運賃計算フラグ | O |

### 1.9 業務ルール

| No. | ルール | 条件 | 処理内容 | ソース |
| --- | ------ | ---- | -------- | ------ |
| 1 | 日付必須チェック | 作業日Fromが未入力 | バリデーションエラー（JCMNE000011: 作業日） | [Source: InvoiceTableRegistrationValidator.mxml:20-22] |
| 2 | デフォルト日付必須チェック | デフォルト作業日が未入力 | バリデーションエラー（JCMNE000011: デフォルト作業日） | [Source: InvoiceTableRegistrationValidator.mxml:23-25] |
| 3 | コピー行金額リセット | 金額項目が"0" | 空文字にリセットする（表示上の0円を消去） | [Source: InvoiceTableRegistrationView.mxml:286-509] |
| 4 | コピー行フラグ初期化 | コピー行生成時 | 精算業務支援送信=未送信、電子決済送信=未送信、電子決済承認=未送信 | [Source: InvoiceTableRegistrationView.mxml:561-563] |
| 5 | 号車マスタ存在チェック | 登録時 | 号車Noで号車マスタ（MTB222_GOSYA）を検索し、存在しない場合はエラー（JBUS3900E04） | [Source: InvoiceTableRegistrationCheckGosyaException.java:26] |
| 6 | 重複配車チェック | 登録時 | 同一出荷日・業者・号車・運行回数が既に存在する場合はエラー（JBUS3700E07） | [Source: InvoiceTableRegistrationCheckSyaryoException.java:26] |
| 7 | 地区コード存在チェック | 登録時 | マスタに地区CDが存在しない場合はエラー（JBUS3900E03） | [Source: InvoiceTableRegistrationTikuCdException.java:22] |
| 8 | 未チェック行登録警告 | 登録時、uncheckedFlg=true | 警告ダイアログ（JBUS3900I01）を表示し、YES=続行 / NO=中止 | [Source: InvoiceTableRegistrationAction.as:302-325] |
| 9 | 荷主変更時送り先クリア | 分類情報サブウィンドウで荷主を変更した場合 | 送り先関連項目（送り先CD/名/住所/地区CD/TEL/FAX/郵便番号/経度/緯度）をクリアする | [Source: InvoiceTableRegistrationView.mxml:1073-1076] |
| 10 | 高速料金内税計算制御 | MTB010_CODE_MGR.ITEM_CD=CALC_HIGHWAY_PARKING, CD="1" | 高速料金・駐車場料金入力時に内税計算を適用する | [Source: InvoiceTableRegistrationLogicImpl.java:477-486] |
| 11 | TGC運賃計算フラグ | 検索時 | MTB201_EIGYOのtgcCalcFlgを取得し、検索処理に適用する | [Source: InvoiceTableRegistrationLogicImpl.java:417-422] |
| 12 | 検索結果なし | EMPTY_CODE | 検索結果が存在しない場合のダミーコード: "ZZZZZZZZZZZZZZZ" | [Source: InvoiceTableRegistrationLogicImpl.java:104] |

### 1.10 エラーメッセージ

| エラーID | メッセージ | 表示条件 | 種別 | 発生元 | 備考 |
| -------- | ---------- | -------- | ---- | ------ | ---- |
| ERR_INVTABLE_001 | JCMNE000011: {0}は必須入力です | 作業日Fromが未入力時 | Error | 画面側 | {0}=作業日 |
| ERR_INVTABLE_002 | JCMNE000011: {0}は必須入力です | デフォルト作業日が未入力時 | Error | 画面側 | {0}=デフォルト作業日 |
| ERR_INVTABLE_003 | JBUS3900E03: 地区コードがマスタに存在しません | 登録時、地区CDが存在しない場合 | Error | API側 | InvoiceTableRegistrationTikuCdException |
| ERR_INVTABLE_004 | JBUS3900E04: 号車マスタに存在しない号車Noが指定されています | 登録時、号車マスタに号車Noが存在しない場合 | Error | API側 | InvoiceTableRegistrationCheckGosyaException |
| ERR_INVTABLE_005 | JBUS3700E07: 同一出荷日・業者・号車・運行回数が既に存在します | 登録時、重複配車が検出された場合 | Error | API側 | InvoiceTableRegistrationCheckSyaryoException |
| ERR_INVTABLE_006 | JBUS3900I01: 未チェック行があります。登録しますか？ | 登録時、未チェック行が存在する場合 | Warning | 画面側 | YES/NOダイアログ |
| ERR_INVTABLE_007 | JBUS3900I02: 処理件数:{0} 登録件数:{1} エラー件数:{2} | 登録完了後 | Info | 画面側 | 処理結果の件数表示 |
| ERR_INVTABLE_008 | サーバーエラーメッセージ | サーバー通信失敗時 | Error | API側 | helper.showServerErrorMessage(fault)で表示 |

### 1.11 権限マトリクス

| ロール | 検索 | 登録 | 更新 | 削除 | CSV | 承認 |
| ------ | ---- | ---- | ---- | ---- | --- | ---- |
| 配送管理者 | ✓ | ✓ | - | - | ✓ | - |
| 営業所管理者 | ✓ | ✓ | - | - | ✓ | - |
| 経理担当者 | ✓ | ✓ | - | - | ✓ | - |

**備考**: 権限制御はsetOperationRestrict()で画面レベルで実施される。具体的なロール別制限はサーバー側セッション（sessionHelper）の営業所コードに基づく。本画面では更新・削除操作は提供されない（登録のみ）。

### 1.12 テーブルアクセス

| Table | JP Name | C | R | U | D | DAO Class | 備考 |
| ----- | ------- | - | - | - | - | --------- | ---- |
| TB103_OKURIJO | 送り状 | ✓ | ✓ | - | - | TB103OkurijoDao | 送り状データ検索・登録 |
| TB401_OKURIJO_FARE | 送り状運賃 | ✓ | ✓ | - | - | TB401OkurijoFareDao | 運賃データ検索・登録 |
| TB301_HAISYA_JISSEKI | 配車実績 | - | ✓ | - | - | TB301HaisyaJissekiDao | 配車情報参照（号車プレート情報） |
| MTB201_EIGYO | 営業所マスタ | - | ✓ | - | - | MTB201EigyoDao | 営業所情報・TGC運賃計算フラグ取得 |
| MTB215_TOKUISAKI | 得意先マスタ | - | ✓ | - | - | MTB215TokuisakiDao | 荷主リスト取得 |
| MTB216_NO_CONTROL | 採番管理マスタ | - | ✓ | ✓ | - | MTB216NoControlDao | 送り状No採番 |
| MTB221_HAISO_GYOSYA | 配送業者マスタ | - | ✓ | - | - | MTB221HaisoGyosyaDao | 業者リスト取得 |
| MTB222_GOSYA | 号車マスタ | - | ✓ | - | - | MTB222GosyaDao | 号車情報取得・存在チェック |
| MTB223_DRIVER | ドライバーマスタ | - | ✓ | - | - | MTB223DriverDao | ドライバー情報取得 |
| MTB224_SYASYU | 車種マスタ | - | ✓ | - | - | MTB224SyasyuDao | 車種情報取得 |
| MTB232_OMS_CMN_MANAGE | OMS共通管理マスタ | - | ✓ | - | - | MTB232OmsCmnManageDao | 共通管理設定取得 |
| MTB253_TUMITI | 積地マスタ | - | ✓ | - | - | MTB253TumitiDao | 積地情報取得 |
| MTB264_JITYO_KBN | 事業所区分マスタ | - | ✓ | - | - | MTB264JityoKbnDao | 事業所区分情報取得 |
| MTB600_BUZAI_CTL | 部材管理マスタ | - | ✓ | - | - | MTB600BuzaiCtlDao | 部材大分類リスト取得 |
| MTB601_BUZAI_MDL | 部材中分類マスタ | - | ✓ | - | - | MTB601BuzaiMdlDao | 部材中分類リスト取得 |
| MTB010_CODE_MGR | コードマスタ | - | ✓ | - | - | MTB010CodeMgrDao | 消費税率、高速料金計算制御等の設定取得 |
| MTB020_CODE_PRINT | 帳票コードマスタ | - | ✓ | - | - | MTB020CodePrintDao | グリッド表示項目定義・デフォルト分類設定取得 |

### 1.13 SQL定義

#### SQL-001: 画面初期化 - 荷主リスト取得

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT *
  FROM MTB215_TOKUISAKI
 WHERE EIGYO_CD = :sessionEigyoCd
   AND SYSTEM_KBN = '荷主'
   AND DEL_FLG = '0'
 ORDER BY NINUKITA_CD
```

#### SQL-002: 画面初期化 - 業者リスト取得

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT *
  FROM MTB221_HAISO_GYOSYA
 WHERE EIGYO_CD = :sessionEigyoCd
   AND DEL_FLG = '0'
 ORDER BY GYOSYA_NM_RK
```

#### SQL-003: 画面初期化 - 部材大分類リスト取得

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT BUZAI_LRG_BNRI_CD, BUZAI_LRG_BNRI_NM
  FROM MTB600_BUZAI_CTL
 WHERE EIGYO_CD = :sessionEigyoCd
   AND DEL_FLG = '0'
 GROUP BY BUZAI_LRG_BNRI_CD, BUZAI_LRG_BNRI_NM
```

#### SQL-004: 過去データ検索

- **Type**: SELECT
- **Used by**: doSearch (Section 1.7.2)

```sql
SELECT o.*, f.*
  FROM TB103_OKURIJO o
  LEFT JOIN TB401_OKURIJO_FARE f ON o.EIGYO_CD = f.EIGYO_CD AND o.OKU_NO = f.OKU_NO
 WHERE o.EIGYO_CD = :sessionEigyoCd
   AND o.SAGYOBI BETWEEN :sagyobiFrom AND :sagyobiTo
   AND (:ninusiArray IS NULL OR o.NINUKITA_CD IN (:ninusiArray))
   AND (:gyosyaArray IS NULL OR o.GYOSYA_CD IN (:gyosyaArray))
   AND (:SyaNo IS NULL OR o.NUMBER_PLATE_SEQ_NO LIKE :SyaNo)
   AND (:Tumiti IS NULL OR o.TUMITI_NM LIKE :Tumiti)
   AND o.DEL_FLG = '0'
 ORDER BY o.SAGYOBI, o.OKU_NO
```

#### SQL-005: 送り状登録

- **Type**: INSERT
- **Used by**: registInvoice (Section 1.7.3)

```sql
INSERT INTO TB103_OKURIJO (
    EIGYO_CD, OKU_NO, SAGYOBI, SYUKABI, GENBA_HANYUBI, NOKIBI,
    NINU_CD, KITA_CD, SYUKA_SOKO_CD, SYUKA_SOKO_NM, SYUKA_SOKO_TIKU_CD,
    OKURISAKI_CD, OKURISAKI_NM, OKURISAKI_ADR, OKURISAKI_TIKU_CD,
    GYOSYA_CD, GOSYA_NO, UNKO_KAISU, DRIVER_CD,
    BUZAI_LRG_BNRI_CD, SEIKYU_HINSYU_CD,
    -- 他多数の運賃項目
    ENT_DT, ENT_PGM, UPD_DT, UPD_PGM
) VALUES (
    :eigyoCd, :okuNo, :sagyobi, :syukabi, :genbaHanyubi, :nokibi,
    :ninuCd, :kitaCd, :syukaSokoCd, :syukaSokoNm, :syukaSokoTikuCd,
    :okurisakiCd, :okurisakiNm, :okurisakiAdr, :okurisakiTikuCd,
    :gyosyaCd, :gosyaNo, :unkoKaisu, :driverCd,
    :buzaiLrgBnriCd, :seikyuHinsyuCd,
    CURRENT_TIMESTAMP, 'JBus3700', CURRENT_TIMESTAMP, 'JBus3700'
)
```

#### SQL-006: 送り状運賃登録

- **Type**: INSERT
- **Used by**: registInvoice (Section 1.7.3)

```sql
INSERT INTO TB401_OKURIJO_FARE (
    EIGYO_CD, OKU_NO, RYOKIN_KBN,
    SEIKYU_FARE_SYAJYO, SEIKYU_FARE_MASIBIKI, SEIKYU_FARE_COLLECT,
    SEIKYU_FARE_HAITATU, SEIKYU_FARE_GOKEI,
    HARAI_FARE_SYAJYO, HARAI_FARE_MASIBIKI, HARAI_FARE_COLLECT,
    HARAI_FARE_HAITATU, HARAI_FARE_GOKEI,
    -- 他多数の運賃内訳項目
    ENT_DT, ENT_PGM, UPD_DT, UPD_PGM
) VALUES (
    :eigyoCd, :okuNo, :ryokinKbn,
    :seikyuFareSyajyo, :seikyuFareMasibiki, :seikyuFareCollect,
    :seikyuFareHaitatu, :seikyuFareGokei,
    :haraiFareSyajyo, :haraiFareMasibiki, :haraiFareCollect,
    :haraiFareHaitatu, :haraiFareGokei,
    CURRENT_TIMESTAMP, 'JBus3700', CURRENT_TIMESTAMP, 'JBus3700'
)
```

### 1.14 実装ノート

- **Legacy Tech**: Adobe Flex (MXML/ActionScript 3) + Java (Seasar2/S2DAO) + BlazeDS (RemotingService)
- **Target Tech**: React + TypeScript + REST API (Java/Spring Boot)
- **Expected行数**: 数百～数千行（営業所の送り状データ量に依存）
- **ページネーション**: なし（全件表示、横スクロール対応）
- **既知の制約**:
  - グリッド列構成はMTB020_CODE_PRINT設定に依存し、営業所ごとに異なる（動的列生成が必要）
  - 請求運賃・下払運賃の内訳は各30+項目あり、全項目がセル編集対象となる
  - Tab/Enterキーによるセルナビゲーションは非表示・非活性列をスキップする複雑な制御が必要
  - コピー行生成時の金額リセット処理はグリッドのヘッダテキスト有無で制御される（営業所設定依存）
  - 高速料金・駐車場料金の内税計算制御はMTB010_CODE_MGRの設定に依存する
- **移行ノート**:
  - BlazeDS RemotingService → REST API呼出に変換
  - CAdvancedDataGrid（セル編集対応）→ React DataGrid（AG Grid / Handsontable等）に変換
  - CAutoCompleteComboBox → Combobox with autocomplete (React Select等) に変換
  - CMultiSelector → Multi-select component に変換
  - CPopUpManager → Modal dialog (React Portal等) に変換
  - グリッドのインラインボタン（コピー/請求先選択/発着選択/配車選択）→ カスタムセルレンダラーで実装
  - ByteArrayによるディープコピー → structuredClone / JSON.parse(JSON.stringify()) に変換
  - CValidatorCollection → React Hook Form / Zod等のバリデーションに変換

### 1.15 未解決事項

- [ ] OQ-001: 送り先名・住所・発地区コードによる検索の具体的なSQL条件（LIKE前方一致 or 部分一致）を確認する必要がある — owner: 開発チーム
- [ ] OQ-002: グリッド動的列（gridPropertiesList）の全列定義をMTB020_CODE_PRINT設定から抽出し、列ごとのデータ型・編集可否・表示形式を確定する必要がある — owner: BA
- [ ] OQ-003: 送り状No採番ロジック（MTB216_NO_CONTROL連携）の具体的な仕様を確認する必要がある — owner: 開発チーム
- [ ] OQ-004: CSV出力のファイルフォーマット（列順、ヘッダ名、エンコーディング）を確定する必要がある — owner: BA
- [ ] OQ-005: 過去データ非表示チェックボックスの具体的なフィルタ条件を確認する必要がある — owner: BA
- [ ] OQ-006: 運賃契約情報取得（getKeiyakuInfo）のRGU換算重量表示における詳細計算ロジックを確認する必要がある — owner: 開発チーム
