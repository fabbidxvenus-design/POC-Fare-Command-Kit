# JIGS-TMS（住宅配送システム） 画面仕様書

## 表紙

- **システム名**: JIGS-TMS（住宅配送システム）
- **機能名**: ドライバーマスタメンテナンス
- **画面ID**: JMst0600
- **年月日**: 2026-03-30
- **会社名**: Fabbi
- **作成者**: FARE (AI Reverse Engineering)
- **承認者**: {承認者名}

---

## 改訂履歴

| 版数 | 日付 | 関連機能 | 変更内容 | 変更者 | 備考 |
| ---- | ---- | -------- | -------- | ------ | ---- |
| 1.0 | 2026-03-30 | (-) | 新規作成 | FARE | Legacy: DriverMasterView.mxml, DriverMasterAction.as, DriverMasterValidator.mxml, DriverMasterLogicImpl.java |

---

## 画面一覧

1. [ドライバーマスタメンテナンス](#1-ドライバーマスタメンテナンス)

---

## 画面処理遷移図

```mermaid
flowchart LR
    Menu[メインメニュー] -->|マスタメニュー選択| Current[ドライバーマスタメンテナンス<br/>JMst0600]
    Current -->|検索| Current
    Current -->|新規登録/更新/削除| Current
    Current -->|CSV出力| CSV[CSVファイル]
    Current -->|メニューへ戻る| Menu

    style Current fill:#d1ecf1
    style Menu fill:#f8d7da
    style CSV fill:#fff3cd
```

**凡例**：
- **マスタメニュー選択**: メインメニューからドライバーマスタメンテナンスを開く
- 本画面は単一画面内で検索・登録・更新・削除を完結するマスタメンテナンス画面である

---

## 1. ドライバーマスタメンテナンス

### 1.1 画面概要

- **画面ID**: JMst0600
- **画面名**: ドライバーマスタメンテナンス (DriverMaster)
- **画面種別**: マスタメンテナンス
- **目的**: 配送ドライバー情報（氏名、免許、連絡先、勤務時間等）の登録・参照・更新・削除を行い、配送計画の基礎データを維持管理する
- **利用者**: 配送管理者、営業所管理者
- **関連DTO**: `DriverMasterDto` (extends `BaseDto`)
- **関連テーブル**: MTB223_DRIVER, MTB221_HAISO_GYOSYA, MTB222_GOSYA, MTB010_CODE_MGR
- **サービス名**: `driverMasterService`

| Legacy Source | Language | LOC | Notes |
|--------------|----------|-----|-------|
| DriverMasterView.mxml | MXML (Flex) | 213 | 画面レイアウト定義 |
| DriverMasterAction.as | ActionScript 3 | 358 | イベントハンドラ・サービス呼出 |
| DriverMasterValidator.mxml | MXML (Flex) | 35 | バリデーション定義 |
| DriverMasterLogicImpl.java | Java | 184 | サーバーサイドビジネスロジック |

### 1.2 画面遷移

- **前の画面**: メインメニュー（マスタメニュー）
- **次の画面**:
  - 新規登録 → 自画面（登録完了後、一覧再取得）
  - 更新 → 自画面（更新完了後、一覧再取得）
  - 削除 → 自画面（削除完了後、一覧再取得）
  - CSV → CSVファイルダウンロード（画面遷移なし）
  - クリア → 自画面（初期状態に戻す）

### 1.3 画面レイアウト

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ ドライバーマスタメンテナンス (JMst0600)                                        │
├──────────────────────────────────────────────────────────────────────────────┤
│ ▼ 検索パネル (CHidePanel: 折りたたみ可能)                                      │
│ ┌──────────────────────┬──────────────────┬──────────────────────────┐       │
│ │ 業者                 │ 号車             │ ドライバー               │       │
│ │ [PartialMatchSelector│ [PartialMatch    │ [PartialMatchSelector    │       │
│ │  gyosyaCd+gyosyaNm] │  Selector        │  driverCd+driverNm]     │       │
│ │  W:650 H:100         │  gosyaNo]        │  W:330 H:100            │       │
│ │                      │  W:250 H:100     │                         │       │
│ └──────────────────────┴──────────────────┴──────────────────────────┘       │
│                                              [クリア] [検索]                 │
├──────────────────────────────────────────────────────────────────────────────┤
│ ┌────────────────────────────────────────┬──────────────────────────────┐    │
│ │ ドライバー一覧グリッド (80%)           │ 編集フォーム (20%)           │    │
│ │ ┌────┬────────┬────────┬────────┬──┐   │ ┌──────────────────────────┐ │    │
│ │ │DrvCD│名漢字 │名カナ  │Lv│免許│..│   │ │*ドライバーCD [____130px] │ │    │
│ │ ├────┼────────┼────────┼──┼────┼──┤   │ │*ドライバー名漢字[250px] │ │    │
│ │ │    │        │        │  │    │  │   │ │ ドライバー名カナ [250px] │ │    │
│ │ │    │        │        │  │    │  │   │ │ ドライバーLv      [50px] │ │    │
│ │ │    │        │        │  │    │  │   │ │ 保持免許    [DropDown]   │ │    │
│ │ │    │        │        │  │    │  │   │ │ 電話番号        [180px]  │ │    │
│ │ │    │        │        │  │    │  │   │ │ メールアドレス  [280px]  │ │    │
│ │ │    │        │        │  │    │  │   │ │ カードキーNo     [50px]  │ │    │
│ │ │    │        │        │  │    │  │   │ │ 出社時間   [TimeField]   │ │    │
│ │ │    │        │        │  │    │  │   │ │ 退社時間   [TimeField]   │ │    │
│ │ │    │        │        │  │    │  │   │ │ 表示順          [50px]   │ │    │
│ │ │    │        │        │  │    │  │   │ │ 業者名    [DropDown280]  │ │    │
│ │ └────┴────────┴────────┴──┴────┴──┘   │ ├──────────────────────────┤ │    │
│ │ (CAdvancedDataGrid: ソート可、          │ │ [新規登録][更新][削除]   │ │    │
│ │  右クリックメニュー付、横スクロール有)  │ │ [CSV]                   │ │    │
│ │                                        │ └──────────────────────────┘ │    │
│ └────────────────────────────────────────┴──────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────────────┘
```

- **レイアウト画像**: `DriverMaster.png` を参照

**ボタン定義**:

| ボタン名 | ボタンID | 配置 | 活性/非活性 | 画面遷移 | 備考 |
| -------- | -------- | ---- | ----------- | -------- | ---- |
| クリア | buttonClear | 検索パネル内右下 | 常時活性 | 自画面（初期化） | 検索条件・フォーム・グリッドをクリアする |
| 検索 | buttonSearch | 検索パネル内右下 | 常時活性 | 自画面 | 検索条件に基づきドライバー一覧を取得する |
| 新規登録 | buttonRegister | 編集フォーム下部右寄せ | 常時活性 | 自画面 | CConfirmButton（確認ダイアログ付き）。入力値を新規登録する |
| 更新 | buttonUpdate | 編集フォーム下部右寄せ | 常時活性 | 自画面 | CConfirmButton（確認ダイアログ付き）。選択行を更新する |
| 削除 | buttonDelete | 編集フォーム下部右寄せ | 常時活性 | 自画面 | CConfirmButton（確認ダイアログ付き）。選択行を論理削除する |
| CSV | buttonCsv | 編集フォーム下部右寄せ | 常時活性 | なし（ファイルDL） | グリッド表示内容をCSVファイルとしてダウンロードする |

### 1.4 表示項目

#### 1.4.1 検索条件エリア (Search Area)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 業者 | multiSelectorGyosya | PartialMatchSelector | List | 入力 | - | gyosyaCd + gyosyaNm | - | - | gyosyaCd, gyosyaNm | MTB221_HAISO_GYOSYA | W:650 H:100。複数選択可。部分一致検索対応 |
| 2 | 号車 | multiSelectorGosya | PartialMatchSelector | List | 入力 | - | gosyaNo | - | - | gosyaNo | MTB222_GOSYA | W:250 H:100。複数選択可。labelField=gosyaNo |
| 3 | ドライバー | multiSelectorDriver | PartialMatchSelector | List | 入力 | - | driverCd + driverNm | - | - | driverCd, driverNm | MTB223_DRIVER | W:330 H:100。複数選択可。部分一致検索対応 |

#### 1.4.2 一覧グリッド (Data Grid)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | ドライバーCD | - | GridColumn | String | 出力 | - | テキスト | - | - | driverCd | MTB223_DRIVER | W:100 |
| 2 | ドライバー名漢字 | - | GridColumn | String | 出力 | - | テキスト | - | - | driverNm | MTB223_DRIVER | W:170 |
| 3 | ドライバー名カナ | - | GridColumn | String | 出力 | - | テキスト | - | - | driverNmKn | MTB223_DRIVER | W:170 |
| 4 | ドライバーLv | - | GridColumn | String | 出力 | - | 数値右寄せ | - | - | driverLv | MTB223_DRIVER | W:50, textAlign:right |
| 5 | 保持免許 | - | GridColumn | String | 出力 | - | 中央寄せ | - | - | driverLicenseNm | MTB010_CODE_MGR | W:50, textAlign:center。コードマスタ名称表示 |
| 6 | 電話番号 | - | GridColumn | String | 出力 | - | テキスト | - | - | tel | MTB223_DRIVER | W:70 |
| 7 | メールアドレス | - | GridColumn | String | 出力 | - | テキスト | - | - | mailAdr | MTB223_DRIVER | W:180 |
| 8 | カードキーNo | - | GridColumn | String | 出力 | - | テキスト | - | - | cardKeyNo | MTB223_DRIVER | W:50 |
| 9 | 標準出社時間 | - | GridColumn | String | 出力 | - | 時刻(HH:MM) | - | - | stdSyussyaTm | MTB223_DRIVER | W:70, format:time, textAlign:center |
| 10 | 標準退社時間 | - | GridColumn | String | 出力 | - | 時刻(HH:MM) | - | - | stdTaisyaTm | MTB223_DRIVER | W:70, format:time, textAlign:center |
| 11 | 表示順 | - | GridColumn | String | 出力 | - | 数値 | - | - | hyojiSort | MTB223_DRIVER | W:30 |
| 12 | 業者CD | - | GridColumn | String | 出力 | - | テキスト | - | - | gyosyaCd | MTB221_HAISO_GYOSYA | W:170 |

#### 1.4.3 編集フォーム (Edit Form)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | ドライバーCD | textInputDriverCd | TextInput | String | 入力 | ○ | 半角英数+ハイフン | 9 | 必須。CByteArrayValidator | driverCd | MTB223_DRIVER | W:130。入力時自動大文字変換。restrict:hyphen+halfWidthAll |
| 2 | ドライバー名漢字 | textInputDriverNm | TextInput | String | 入力 | ○ | テキスト | 15 | 必須。CByteArrayValidator | driverNm | MTB223_DRIVER | W:250。requiredItem表示 |
| 3 | ドライバー名カナ | textInputDriverNmKn | TextInput | String | 入力 | - | 半角カタカナ | 15 | - | driverNmKn | MTB223_DRIVER | W:250。restrict:halfWidthKatakanaAndSign |
| 4 | ドライバーLv | textInputDriverLv | TextInput | Number | 入力 | - | 数値右寄せ | 2 | 半角数値のみ | driverLv | MTB223_DRIVER | W:50。format:number。restrict:halfWidthNumberOnly |
| 5 | 保持免許 | comboBoxDriverLicense | DropDownList | String | 入力 | - | コードマスタ名称 | - | - | driverLicense | MTB010_CODE_MGR | labelField:cdNm。コードマスタITEM_CD=DRIVER_LICENSE |
| 6 | 電話番号 | textInputTel | TextInput | String | 入力 | - | 半角数値+ハイフン | 20 | - | tel | MTB223_DRIVER | W:180。restrict:halfWidthNumberOnly+hyphen |
| 7 | メールアドレス | textInputMailAdr | TextInput | String | 入力 | - | 半角英数記号 | 40 | - | mailAdr | MTB223_DRIVER | W:280。restrict:halfWidthCharacterOnly |
| 8 | カードキーNo | textInputCardKeyNo | TextInput | String | 入力 | - | 半角英数 | 3 | - | cardKeyNo | MTB223_DRIVER | W:50。restrict:halfWidthCharacterOnly |
| 9 | 出社時間 | textInputStdSyussyaTm | TimeField | String | 入力 | - | 時刻(HHMM) | 4 | CTimeFieldValidator。時刻形式チェック | stdSyussyaTm | MTB223_DRIVER | W:70。restrict:halfWidthNumberOnly |
| 10 | 退社時間 | textInputStdTaisyaTm | TimeField | String | 入力 | - | 時刻(HHMM) | 4 | CTimeFieldValidator。時刻形式チェック | stdTaisyaTm | MTB223_DRIVER | W:70。restrict:halfWidthNumberOnly |
| 11 | 表示順 | textInputHyojiSort | TextInput | String | 入力 | - | 数値 | 4 | 半角数値のみ | hyojiSort | MTB223_DRIVER | W:50。restrict:halfWidthNumberOnly |
| 12 | 業者名 | comboBoxGyosyaCd | DropDownList | String | 入力 | - | gyosyaCd + gyosyaNm | - | - | gyosyaCd | MTB221_HAISO_GYOSYA | W:280。formatItem1:gyosyaCd, formatItem2:gyosyaNm |

### 1.5 機能概要

#### 1.5.1 機能一覧

1. **初期表示**: 画面起動時にドライバー・業者・号車・資格の選択リストデータを取得し、検索条件セレクタ及び編集フォームのドロップダウンを初期化する
2. **検索**: 業者・号車・ドライバーの複数選択条件により、該当するドライバー一覧を検索・表示する
3. **グリッド選択**: 一覧グリッドの行選択時に、当該ドライバー情報を右側の編集フォームへ展開する
4. **新規登録**: 編集フォームの入力内容をバリデーション後、ドライバーマスタへ新規登録する（論理削除済データが存在する場合は復活更新）
5. **更新**: 編集フォームの入力内容をバリデーション後、既存ドライバーレコードを更新する（楽観的排他制御による競合検出付き）
6. **削除**: 選択中のドライバーレコードを論理削除する（物理削除は行わない）
7. **CSV出力**: グリッド表示内容をCSVファイルとして出力・ダウンロードする
8. **クリア**: 検索条件・グリッド・編集フォームを全て初期状態に戻す
9. **検索パネル折りたたみ**: 検索パネルのタイトルバーをダブルクリックすることで検索条件エリアの表示/非表示を切り替える
10. **ドライバーCD自動大文字変換**: ドライバーCDフィールドの入力値を自動的に大文字に変換する

#### 1.5.2 機能詳細

1. **初期表示**: `driverMasterService.getInitData()` を呼び出し、DTOに格納された `driverList`（全ドライバー）、`gyosyaList`（全業者）、`gosyaList`（全号車）、`driverLicenseList`（資格マスタ）を取得する。営業所コード（セッション値）及び削除フラグ=未削除を条件として各マスタを絞り込む
2. **検索**: `driverMasterService.doSearch()` を呼び出す。検索条件として業者コード配列・号車番号配列・ドライバーコード配列を送信し、AND条件で絞り込んだ結果を `searchResultDriverList` として返却する
3. **新規登録**: 論理削除済データの存在チェックを実施する。論理削除済レコードが存在する場合は `delFlg` を未削除に戻し `updateUnlessNull` で復活更新する。存在しない場合は `insert` で新規登録する。処理後は全ドライバーリスト及び検索結果（検索実行済みの場合）を再取得する
4. **更新**: `updateByRowid` で行IDベースの更新を実施する。更新件数が1件でない場合は `NotSingleRowUpdatedRuntimeException` をスローする（楽観的排他制御）。処理後はリストを再取得する
5. **削除**: `delFlg` を削除済に設定し `updateLogicalDelete` で論理削除を実施する。処理後はリストを再取得する
6. **CSV出力**: `FileUtils.doAdvancedDataGridToFile()` を使用し、グリッドの現在表示内容を「ドライバーマスタ」というファイル名でCSV出力する

### 1.6 イベント一覧

| No. | イベント | 画面遷移 | 振る舞い | サービス呼出 | 処理名称 | チェック有無 |
| --- | -------- | -------- | -------- | ------------ | -------- | ------------ |
| 1 | 画面初期化 (onAssembleComplete) | × | 1.7.1 初期表示処理 | 有り | getInitData | 無し |
| 2 | 検索ボタンクリック (buttonSearchClick) | × | 1.7.2 検索処理 | 有り | doSearch | 無し |
| 3 | 新規登録ボタンクリック (buttonRegisterClick) | × | 1.7.3 新規登録処理 | 有り | doInsert | 有り |
| 4 | 更新ボタンクリック (buttonUpdateClick) | × | 1.7.4 更新処理 | 有り | doUpdate | 有り |
| 5 | 削除ボタンクリック (buttonDeleteClick) | × | 1.7.5 削除処理 | 有り | doDelete | 有り |
| 6 | CSVボタンクリック (buttonCsvClick) | × | 1.7.6 CSV出力処理 | 無し | - | 無し |
| 7 | クリアボタンクリック (buttonClearClick) | × | 1.7.7 クリア処理 | 無し | - | 無し |
| 8 | グリッド行選択 (dataGridDriverChange) | × | 1.7.8 グリッド選択処理 | 無し | - | 無し |
| 9 | 検索パネルダブルクリック (hidePanelSearchDoubleClick) | × | 1.7.9 パネル折りたたみ | 無し | - | 無し |
| 10 | ドライバーCDフィールド変更 (textInputDriverCdChange) | × | 1.7.10 自動大文字変換 | 無し | - | 無し |

### 1.7 振る舞い定義

#### 1.7.1 初期表示処理

**Scenario**:
- **Given**: ユーザーがドライバーマスタメンテナンス画面を開いた状態
- **When**: 画面の組み立て完了イベント (onAssembleComplete) が発火する
- **Then**: ドライバー・業者・号車・資格リストが取得され、検索条件セレクタとフォームのドロップダウンが初期化される

**処理フロー**:

```mermaid
flowchart TD
    Start([画面AssembleComplete]) --> Init[helper.initView<br/>画面初期化]
    Init --> Validator[ValidatorFactory<br/>バリデータ生成]
    Validator --> Lock[setOperationRestrict<br/>操作ロック]
    Lock --> Call[driverMasterService<br/>.getInitData]
    Call --> Focus[helper.initFocus<br/>初期フォーカス設定]
    Focus --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict<br/>操作ロック解除]
    Release1 --> SetData[helper.setInitResponse<br/>セレクタ・DDLに<br/>データ設定]
    SetData --> End1([初期化完了])
    Decision -->|失敗| Error1[showServerErrorMessage<br/>エラー表示]
    Error1 --> Release2[releaseOperationRestrict<br/>操作ロック解除]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. `helper.initView()` で画面の初期化を行う
2. `ValidatorFactory.getInstance()` でバリデータインスタンスを取得する
3. `setOperationRestrict()` でユーザー操作をロックする
4. サービス先 `driverMasterService` に対して `getInitData(new BaseDto())` を呼び出す
5. `helper.initFocus()` で初期フォーカスを設定する
6. 成功時: `helper.setInitResponse(dto)` でドライバーリスト・業者リスト・号車リスト・資格リストをセレクタとドロップダウンに設定する
7. 失敗時: サーバーエラーメッセージを表示する
8. いずれの場合も操作ロックを解除する

#### 1.7.2 検索処理

**Scenario**:
- **Given**: 検索条件エリアに業者・号車・ドライバーの任意の組み合わせが選択されている状態
- **When**: ユーザーが「検索」ボタンをクリックする
- **Then**: 選択された条件に合致するドライバー一覧がグリッドに表示される

**処理フロー**:

```mermaid
flowchart TD
    Start([検索ボタンクリック]) --> Lock[setOperationRestrict<br/>操作ロック]
    Lock --> Call[driverMasterService<br/>.doSearch<br/>helper.getSearchRequest]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> SetData[helper.setSearchResponse<br/>グリッドにデータ設定]
    SetData --> End1([検索完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. `setOperationRestrict()` でユーザー操作をロックする
2. `helper.getSearchRequest()` で検索条件（業者コード配列・号車番号配列・ドライバーコード配列）をDTOに設定する
3. `driverMasterService.doSearch()` を呼び出す
4. 成功時: `helper.setSearchResponse(dto)` でグリッドに検索結果を表示する
5. 失敗時: サーバーエラーメッセージを表示する

#### 1.7.3 新規登録処理

**Scenario**:
- **Given**: 編集フォームにドライバー情報が入力されている状態
- **When**: ユーザーが「新規登録」ボタンをクリックし、確認ダイアログでOKを選択する
- **Then**: 入力値がバリデーションされ、問題なければドライバーマスタに新規登録される

**処理フロー**:

```mermaid
flowchart TD
    Start([新規登録ボタンクリック]) --> Validate[Validator.validateAll<br/>全バリデータ実行]
    Validate --> VCheck{バリデーション結果}
    VCheck -->|エラー有り| ShowErr[エラー項目にフォーカス<br/>エラーメッセージ表示]
    ShowErr --> End3([処理中断])
    VCheck -->|エラー無し| BizCheck[helper.validForRegist<br/>業務チェック]
    BizCheck --> BCheck{業務チェック結果}
    BCheck -->|NG| End4([処理中断])
    BCheck -->|OK| Lock[setOperationRestrict]
    Lock --> Call[driverMasterService<br/>.doInsert<br/>helper.getSelectedDriverInfo]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> Clear[helper.clearForm<br/>フォームクリア]
    Clear --> Refresh[helper.setAfterUpdate<br/>リスト再取得]
    Refresh --> Msg[CAlert: JCMNI000010<br/>登録完了メッセージ]
    Msg --> End1([登録完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style ShowErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
    style End4 fill:#ffe1e1
```

**処理の流れ**:
1. `Validator.validateAll(validators.source)` で全入力項目のバリデーションを実行する
2. バリデーションエラーがある場合、最初のエラー項目にフォーカスを設定しエラーメッセージを表示して処理を中断する
3. `helper.validForRegist()` で業務固有のチェック（重複チェック等）を実施する
4. チェックNGの場合は処理を中断する
5. `helper.getSelectedDriverInfo()` で編集フォームの入力値をDTOに設定する
6. `driverMasterService.doInsert()` を呼び出す
7. 成功時: フォームをクリアし、一覧を再取得し、登録完了メッセージ (JCMNI000010) を表示する
8. 失敗時: サーバーエラーメッセージを表示する

**サーバーサイド処理** (DriverMasterLogicImpl.insert):
1. DTO から `MTB223DriverEntity` に変換する
2. 同一主キー（eigyoCd + driverCd）で論理削除済（delFlg=削除済）のレコードを検索する
3. 論理削除済レコードが存在する場合: `delFlg` を未削除に戻し、`updCnt` を引き継いで `updateUnlessNull` で復活更新する
4. 存在しない場合: `insert` で新規登録する
5. 処理後、全ドライバーリストを再取得する
6. 検索実行済み（`dto.isSearched`）の場合は検索結果も再取得する

#### 1.7.4 更新処理

**Scenario**:
- **Given**: グリッドで行が選択され、編集フォームに内容が展開されている状態
- **When**: ユーザーが編集内容を変更し「更新」ボタンをクリックし、確認ダイアログでOKを選択する
- **Then**: 入力値がバリデーションされ、問題なければ当該ドライバーレコードが更新される

**処理フロー**:

```mermaid
flowchart TD
    Start([更新ボタンクリック]) --> Validate[Validator.validateAll<br/>全バリデータ実行]
    Validate --> VCheck{バリデーション結果}
    VCheck -->|エラー有り| ShowErr[エラー項目にフォーカス<br/>エラーメッセージ表示]
    ShowErr --> End3([処理中断])
    VCheck -->|エラー無し| BizCheck[helper.validForRegist<br/>業務チェック]
    BizCheck --> BCheck{業務チェック結果}
    BCheck -->|NG| End4([処理中断])
    BCheck -->|OK| Lock[setOperationRestrict]
    Lock --> Call[driverMasterService<br/>.doUpdate<br/>helper.getSelectedDriverInfo]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> Clear[helper.clearForm]
    Clear --> Refresh[helper.setAfterUpdate]
    Refresh --> Msg[CAlert: JCMNI000012<br/>更新完了メッセージ]
    Msg --> End1([更新完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style ShowErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
    style End4 fill:#ffe1e1
```

**処理の流れ**:
1. `Validator.validateAll(validators.source)` で全入力項目のバリデーションを実行する
2. バリデーションエラーがある場合、最初のエラー項目にフォーカスを設定しエラーメッセージを表示して処理を中断する
3. `helper.validForRegist()` で業務固有のチェックを実施する
4. `helper.getSelectedDriverInfo()` で編集フォームの入力値をDTOに設定する
5. `driverMasterService.doUpdate()` を呼び出す
6. 成功時: フォームをクリアし、一覧を再取得し、更新完了メッセージ (JCMNI000012) を表示する
7. 失敗時: サーバーエラーメッセージを表示する

**サーバーサイド処理** (DriverMasterLogicImpl.update):
1. DTO から `MTB223DriverEntity` に変換する
2. `updateByRowid(driverEntity)` で行IDベースの更新を実施する
3. 更新件数が1件でない場合は `NotSingleRowUpdatedRuntimeException` をスローする（楽観的排他制御）
4. 処理後、全ドライバーリスト及び検索結果（検索実行済みの場合）を再取得する

#### 1.7.5 削除処理

**Scenario**:
- **Given**: グリッドで行が選択され、編集フォームに内容が展開されている状態
- **When**: ユーザーが「削除」ボタンをクリックし、確認ダイアログでOKを選択する
- **Then**: 入力値がバリデーションされ、問題なければ当該ドライバーレコードが論理削除される

**処理フロー**:

```mermaid
flowchart TD
    Start([削除ボタンクリック]) --> Validate[Validator.validateAll<br/>全バリデータ実行]
    Validate --> VCheck{バリデーション結果}
    VCheck -->|エラー有り| ShowErr[エラー項目にフォーカス<br/>エラーメッセージ表示]
    ShowErr --> End3([処理中断])
    VCheck -->|エラー無し| Lock[setOperationRestrict]
    Lock --> Call[driverMasterService<br/>.doDelete<br/>helper.getSelectedDriverInfo]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> Clear[helper.clearForm]
    Clear --> Refresh[helper.setAfterUpdate]
    Refresh --> Msg[CAlert: JCMNI000011<br/>削除完了メッセージ]
    Msg --> End1([削除完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style ShowErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
```

**処理の流れ**:
1. `Validator.validateAll(validators.source)` で全入力項目のバリデーションを実行する
2. バリデーションエラーがある場合、最初のエラー項目にフォーカスを設定しエラーメッセージを表示して処理を中断する
3. `helper.getSelectedDriverInfo()` で選択中のドライバー情報をDTOに設定する
4. `driverMasterService.doDelete()` を呼び出す
5. 成功時: フォームをクリアし、一覧を再取得し、削除完了メッセージ (JCMNI000011) を表示する
6. 失敗時: サーバーエラーメッセージを表示する

**サーバーサイド処理** (DriverMasterLogicImpl.delete):
1. DTO から `MTB223DriverEntity` に変換する
2. `delFlg` を削除済に設定する
3. `updateLogicalDelete(driverEntity)` で論理削除を実施する（物理削除は行わない）
4. 処理後、全ドライバーリスト及び検索結果（検索実行済みの場合）を再取得する

#### 1.7.6 CSV出力処理

**Scenario**:
- **Given**: グリッドにドライバーデータが表示されている状態
- **When**: ユーザーが「CSV」ボタンをクリックする
- **Then**: グリッドの表示内容がCSVファイルとしてダウンロードされる

**処理フロー**:

```mermaid
flowchart TD
    Start([CSVボタンクリック]) --> Init[FileUtils生成<br/>showCompleteMessage=true<br/>showDownLoadErrorMessage=true]
    Init --> Export[doAdvancedDataGridToFile<br/>dataGridDriver<br/>ファイル名:ドライバーマスタ]
    Export --> End1([CSV出力完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `FileUtils` インスタンスを生成し、完了メッセージ表示とエラーメッセージ表示を有効化する
2. `doAdvancedDataGridToFile(dataGridDriver, "ドライバーマスタ")` でグリッドの内容をCSVファイルに出力する

#### 1.7.7 クリア処理

**Scenario**:
- **Given**: 画面に検索条件・グリッドデータ・編集フォームデータが表示されている状態
- **When**: ユーザーが「クリア」ボタンをクリックする
- **Then**: 画面が初期状態にリセットされる

**処理フロー**:

```mermaid
flowchart TD
    Start([クリアボタンクリック]) --> Clear[helper.clear<br/>全画面クリア]
    Clear --> Focus[helper.initFocus<br/>初期フォーカス設定]
    Focus --> BtnFocus[buttonClear.setFocus<br/>クリアボタンにフォーカス]
    BtnFocus --> End1([クリア完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `helper.clear()` で検索条件セレクタ・グリッド・編集フォームを全てクリアする
2. `helper.initFocus()` で初期フォーカスを設定する
3. クリアボタンにフォーカスを設定する

#### 1.7.8 グリッド選択処理

**Scenario**:
- **Given**: グリッドにドライバー一覧が表示されている状態
- **When**: ユーザーがグリッドの行をクリックして選択する
- **Then**: 選択されたドライバーの情報が右側の編集フォームに展開される

**処理フロー**:

```mermaid
flowchart TD
    Start([グリッド行選択]) --> SetForm[helper.setInputForm<br/>選択行のデータを<br/>編集フォームに設定]
    SetForm --> End1([フォーム展開完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `helper.setInputForm()` でグリッドの選択行データを編集フォームの各項目にバインドする

#### 1.7.9 パネル折りたたみ

**Scenario**:
- **Given**: 検索パネルが表示されている状態
- **When**: ユーザーが検索パネルのタイトルバーをダブルクリックする
- **Then**: 検索条件エリアの表示/非表示が切り替わる

**処理フロー**:

```mermaid
flowchart TD
    Start([パネルダブルクリック]) --> Check{event.target<br/>is Label?}
    Check -->|Yes| Toggle[hidePanelSearch<br/>.hideContentsBase<br/>表示切替]
    Toggle --> End1([切替完了])
    Check -->|No| End2([処理なし])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
    style End2 fill:#f5f5f5
```

**処理の流れ**:
1. ダブルクリックイベントのターゲットが `Label` 型かどうかを判定する（Flex4対応）
2. `Label` 型の場合のみ `hidePanelSearch.hideContentsBase()` を呼び出し、検索条件エリアの表示/非表示を切り替える

#### 1.7.10 自動大文字変換

**Scenario**:
- **Given**: 編集フォームのドライバーCDフィールドに文字が入力された状態
- **When**: テキスト変更イベントが発火する
- **Then**: 入力値が自動的に大文字に変換される

**処理フロー**:

```mermaid
flowchart TD
    Start([ドライバーCD変更]) --> Upper[textInputDriverCd.text<br/>= text.toUpperCase]
    Upper --> End1([変換完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `textInputDriverCd.text` の値を `toUpperCase()` で大文字に変換して再設定する

### 1.8 データマッピング

| No. | DTO Class | DTO Field | Java Type | DB Table | DB Column | 画面項目名 | I/O |
| --- | --------- | --------- | --------- | -------- | --------- | ---------- | --- |
| 1 | DriverMasterDto | driverList | List\<DriverModel\> | - | - | ドライバー選択リスト (検索条件) | Out |
| 2 | DriverMasterDto | gyosyaList | List\<HaisoGyosyaModel\> | - | - | 業者選択リスト (検索条件) | Out |
| 3 | DriverMasterDto | gosyaList | List\<GosyaModel\> | - | - | 号車選択リスト (検索条件) | Out |
| 4 | DriverMasterDto | driverLicenseList | List\<CodeMgrModel\> | - | - | 保持免許ドロップダウン | Out |
| 5 | DriverMasterDto | searchResultDriverList | List\<DriverModel\> | - | - | 検索結果一覧 | Out |
| 6 | DriverMasterDto | gyosyaListArray | String[] | - | - | 検索条件:業者コード配列 | In |
| 7 | DriverMasterDto | gosyaListArray | String[] | - | - | 検索条件:号車番号配列 | In |
| 8 | DriverMasterDto | driverListArray | String[] | - | - | 検索条件:ドライバーCD配列 | In |
| 9 | DriverMasterDto | isSearched | boolean | - | - | 検索実行済みフラグ | In |
| 10 | DriverMasterDto.driverModel | eigyoCd | String | MTB223_DRIVER | EIGYO_CD | 営業所コード (セッション値) | In |
| 11 | DriverMasterDto.driverModel | driverCd | String | MTB223_DRIVER | DRIVER_CD | ドライバーCD | In/Out |
| 12 | DriverMasterDto.driverModel | driverNm | String | MTB223_DRIVER | DRIVER_NM | ドライバー名漢字 | In/Out |
| 13 | DriverMasterDto.driverModel | driverNmKn | String | MTB223_DRIVER | DRIVER_NM_KN | ドライバー名カナ | In/Out |
| 14 | DriverMasterDto.driverModel | driverLv | String | MTB223_DRIVER | DRIVER_LV | ドライバーLv | In/Out |
| 15 | DriverMasterDto.driverModel | driverLicense | String | MTB223_DRIVER | DRIVER_LICENSE | 保持免許 | In/Out |
| 16 | DriverMasterDto.driverModel | driverLicenseNm | String | MTB223_DRIVER | DRIVER_LICENSE_NM | 保持免許名称 | Out |
| 17 | DriverMasterDto.driverModel | tel | String | MTB223_DRIVER | TEL | 電話番号 | In/Out |
| 18 | DriverMasterDto.driverModel | mailAdr | String | MTB223_DRIVER | MAIL_ADR | メールアドレス | In/Out |
| 19 | DriverMasterDto.driverModel | cardKeyNo | String | MTB223_DRIVER | CARD_KEY_NO | カードキーNo | In/Out |
| 20 | DriverMasterDto.driverModel | stdSyussyaTm | String | MTB223_DRIVER | STD_SYUSSYA_TM | 出社時間 | In/Out |
| 21 | DriverMasterDto.driverModel | stdTaisyaTm | String | MTB223_DRIVER | STD_TAISYA_TM | 退社時間 | In/Out |
| 22 | DriverMasterDto.driverModel | hyojiSort | String | MTB223_DRIVER | HYOJI_SORT | 表示順 | In/Out |
| 23 | DriverMasterDto.driverModel | gyosyaCd | String | MTB223_DRIVER | GYOSYA_CD | 業者コード | In/Out |
| 24 | DriverMasterDto.driverModel | gyosyaNm | String | MTB221_HAISO_GYOSYA | GYOSYA_NM | 業者名称 | Out |
| 25 | DriverMasterDto.driverModel | tableRowId | String | MTB223_DRIVER | TABLE_ROW_ID | 行ID (排他制御用) | In/Out |
| 26 | DriverMasterDto.driverModel | updCnt | String | MTB223_DRIVER | UPD_CNT | 更新カウント (排他制御用) | In/Out |
| 27 | DriverMasterDto.driverModel | autoMailFlg | String | MTB223_DRIVER | AUTO_MAIL_FLG | 自動メールフラグ | In/Out |

### 1.9 業務ルール

| No. | ルール | 条件 | 処理内容 | ソース |
| --- | ------ | ---- | -------- | ------ |
| 1 | 論理削除方式 | 削除操作時 | 物理削除は行わず、DEL_FLG を削除済に設定する論理削除を採用する | [Source: DriverMasterLogicImpl.java:170-173] |
| 2 | 論理削除復活 | 新規登録時、同一主キーで論理削除済レコードが存在する場合 | DEL_FLG を未削除に戻し、入力値で復活更新する。updCnt は既存レコードの値を引き継ぐ | [Source: DriverMasterLogicImpl.java:120-128] |
| 3 | 楽観的排他制御 | 更新時 | TABLE_ROW_ID ベースで更新を行い、更新件数が1件でない場合は NotSingleRowUpdatedRuntimeException をスローする | [Source: DriverMasterLogicImpl.java:151-153] |
| 4 | 営業所スコープ | 全データ取得時 | セッションの営業所コード (sessionHelper.getSessionEigyoCd()) で全テーブルを絞り込む | [Source: DriverMasterLogicImpl.java:74-94] |
| 5 | 未削除フィルタ | 全データ取得時 | 全てのデータ取得にて DEL_FLG = 未削除 を条件とする | [Source: DriverMasterLogicImpl.java:76] |
| 6 | 登録/更新後リスト再取得 | 新規登録・更新・削除の成功後 | 全ドライバーリストを再取得し、検索実行済みの場合は検索結果も再取得する | [Source: DriverMasterLogicImpl.java:134-139] |
| 7 | ドライバーCD大文字変換 | ドライバーCDフィールド変更時 | 入力値を自動的に大文字に変換する | [Source: DriverMasterAction.as:354-357] |
| 8 | 操作ロック | サービス呼出中 | サービス呼び出し前に操作をロックし、応答後（成功・失敗問わず）にロックを解除する | [Source: DriverMasterAction.as:全handler] |
| 9 | 確認ダイアログ | 新規登録・更新・削除時 | CConfirmButton を使用し、実行前にユーザーへ確認ダイアログを表示する | [Source: DriverMasterView.mxml:203-205] |

### 1.10 エラーメッセージ

| エラーID | メッセージ | 表示条件 | 種別 | 発生元 | 備考 |
| -------- | ---------- | -------- | ---- | ------ | ---- |
| ERR_DRIVER_001 | JCMNE000011: {0}を入力してください | ドライバーCDが未入力 | Error | 画面側 | CByteArrayValidator。パラメータ:「ドライバーCD」 |
| ERR_DRIVER_002 | JCMNE000011: {0}を入力してください | ドライバー名が未入力 | Error | 画面側 | CByteArrayValidator。パラメータ:「ドライバー名」 |
| ERR_DRIVER_003 | JCMNE000019: {0}の時刻形式が不正です | 出社時間の形式不正 | Error | 画面側 | CTimeFieldValidator。パラメータ:「出社時間」 |
| ERR_DRIVER_004 | JCMNE000019: {0}の時刻形式が不正です | 退社時間の形式不正 | Error | 画面側 | CTimeFieldValidator。パラメータ:「退社時間」 |
| ERR_DRIVER_005 | (サーバーエラーメッセージ) | サービス呼び出し失敗時 | Error | API側 | helper.showServerErrorMessage(event) で表示 |
| ERR_DRIVER_006 | NotSingleRowUpdatedRuntimeException | 更新対象が1件でない場合（楽観的排他制御） | Error | API側 | 他ユーザーによる同時更新を検出 |
| ERR_DRIVER_007 | (業務チェックエラー) | helper.validForRegist() がfalseを返す場合 | Error | 画面側 | 重複チェック等の業務固有バリデーション |

### 1.11 権限マトリクス

| ロール | 検索 | 登録 | 更新 | 削除 | CSV | 承認 |
| ------ | ---- | ---- | ---- | ---- | --- | ---- |
| 配送管理者 | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| 営業所管理者 | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| 一般ユーザー | ✓ | - | - | - | ✓ | - |

> **注記**: 権限制御の詳細はレガシーコード上では `BaseAction.setOperationRestrict()` により制御されている。具体的なロール定義はセッション情報及びシステム共通設定に依存するため、移行時に要確認事項とする。

### 1.12 テーブルアクセス

| Table | JP Name | C | R | U | D | DAO Class | 備考 |
| ----- | ------- | - | - | - | - | --------- | ---- |
| MTB223_DRIVER | ドライバーマスタ | ✓ | ✓ | ✓ | - | MTB223DriverDao | 主テーブル。CRU操作。物理削除なし(論理削除のみ) |
| MTB221_HAISO_GYOSYA | 配送業者マスタ | - | ✓ | - | - | MTB221HaisoGyosyaDao | 業者リスト取得用。読み取りのみ |
| MTB222_GOSYA | 号車マスタ | - | ✓ | - | - | MTB222GosyaDao | 号車リスト取得用。読み取りのみ |
| MTB010_CODE_MGR | コードマスタ | - | ✓ | - | - | MTB010CodeMgrDao | 保持免許等のコード値取得用。読み取りのみ |

### 1.13 SQL定義

#### SQL-001: ドライバーリスト取得（初期化・更新後）

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1), insert/update/delete 後リスト再取得

```sql
-- MTB223DriverDao.findByEigyoCd
SELECT *
FROM   MTB223_DRIVER
WHERE  EIGYO_CD = :eigyoCd
  AND  DEL_FLG  = :delFlg   -- 未削除
ORDER BY DRIVER_CD
```

#### SQL-002: ドライバー検索

- **Type**: SELECT
- **Used by**: doSearch (Section 1.7.2)

```sql
-- MTB223DriverDao.findByGyosyaCdAndGosyaNoAndDriverCd
SELECT *
FROM   MTB223_DRIVER
WHERE  EIGYO_CD   = :eigyoCd
  AND  DEL_FLG    = :delFlg   -- 未削除
  AND  (:gyosyaListArray IS NULL OR GYOSYA_CD IN (:gyosyaListArray))
  AND  (:gosyaListArray  IS NULL OR GOSYA_NO  IN (:gosyaListArray))
  AND  (:driverListArray IS NULL OR DRIVER_CD IN (:driverListArray))
ORDER BY DRIVER_CD
```

#### SQL-003: 業者リスト取得

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
-- MTB221HaisoGyosyaDao.findByEigyoCd
SELECT *
FROM   MTB221_HAISO_GYOSYA
WHERE  EIGYO_CD = :eigyoCd
  AND  DEL_FLG  = :delFlg   -- 未削除
ORDER BY GYOSYA_CD
```

#### SQL-004: 号車リスト取得

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
-- MTB222GosyaDao.selectList
SELECT *
FROM   MTB222_GOSYA
WHERE  EIGYO_CD = :eigyoCd
  AND  DEL_FLG  = :delFlg   -- 未削除
ORDER BY GOSYA_NO
```

#### SQL-005: コードマスタ取得（保持免許）

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
-- MTB010CodeMgrDao.findByEigyoCdAndItemCd
SELECT *
FROM   MTB010_CODE_MGR
WHERE  SYS_KBN  = :sysKbn    -- CMN
  AND  EIGYO_CD = :eigyoCd
  AND  ITEM_CD  = :itemCd    -- DRIVER_LICENSE
  AND  DEL_FLG  = :delFlg    -- 未削除
ORDER BY HYOJI_SORT
```

#### SQL-006: 論理削除済チェック（新規登録時）

- **Type**: SELECT
- **Used by**: doInsert (Section 1.7.3)

```sql
-- MTB223DriverDao.findByPrimaryKey
SELECT *
FROM   MTB223_DRIVER
WHERE  EIGYO_CD  = :eigyoCd
  AND  DRIVER_CD = :driverCd
  AND  DEL_FLG   = :delFlg   -- 削除済
```

#### SQL-007: 新規登録

- **Type**: INSERT
- **Used by**: doInsert (Section 1.7.3)

```sql
-- MTB223DriverDao.insert
INSERT INTO MTB223_DRIVER (
    EIGYO_CD, DRIVER_CD, DRIVER_NM, DRIVER_NM_KN,
    DRIVER_LV, DRIVER_LICENSE, TEL, MAIL_ADR,
    CARD_KEY_NO, STD_SYUSSYA_TM, STD_TAISYA_TM,
    HYOJI_SORT, GYOSYA_CD, DEL_FLG, UPD_CNT
) VALUES (
    :eigyoCd, :driverCd, :driverNm, :driverNmKn,
    :driverLv, :driverLicense, :tel, :mailAdr,
    :cardKeyNo, :stdSyussyaTm, :stdTaisyaTm,
    :hyojiSort, :gyosyaCd, '0', 0
)
```

#### SQL-008: 更新（行IDベース）

- **Type**: UPDATE
- **Used by**: doUpdate (Section 1.7.4)

```sql
-- MTB223DriverDao.updateByRowid
UPDATE MTB223_DRIVER
SET    DRIVER_NM      = :driverNm,
       DRIVER_NM_KN   = :driverNmKn,
       DRIVER_LV      = :driverLv,
       DRIVER_LICENSE  = :driverLicense,
       TEL            = :tel,
       MAIL_ADR       = :mailAdr,
       CARD_KEY_NO    = :cardKeyNo,
       STD_SYUSSYA_TM = :stdSyussyaTm,
       STD_TAISYA_TM  = :stdTaisyaTm,
       HYOJI_SORT     = :hyojiSort,
       GYOSYA_CD      = :gyosyaCd,
       UPD_CNT        = UPD_CNT + 1
WHERE  TABLE_ROW_ID   = :tableRowId
  AND  UPD_CNT        = :updCnt
```

#### SQL-009: 論理削除

- **Type**: UPDATE
- **Used by**: doDelete (Section 1.7.5)

```sql
-- MTB223DriverDao.updateLogicalDelete
UPDATE MTB223_DRIVER
SET    DEL_FLG  = :delFlg,   -- 削除済
       UPD_CNT  = UPD_CNT + 1
WHERE  TABLE_ROW_ID = :tableRowId
  AND  UPD_CNT     = :updCnt
```

#### SQL-010: 論理削除復活更新

- **Type**: UPDATE
- **Used by**: doInsert (Section 1.7.3) - 論理削除済データ復活時

```sql
-- MTB223DriverDao.updateUnlessNull
UPDATE MTB223_DRIVER
SET    DRIVER_NM      = COALESCE(:driverNm, DRIVER_NM),
       DRIVER_NM_KN   = COALESCE(:driverNmKn, DRIVER_NM_KN),
       DRIVER_LV      = COALESCE(:driverLv, DRIVER_LV),
       DRIVER_LICENSE  = COALESCE(:driverLicense, DRIVER_LICENSE),
       TEL            = COALESCE(:tel, TEL),
       MAIL_ADR       = COALESCE(:mailAdr, MAIL_ADR),
       CARD_KEY_NO    = COALESCE(:cardKeyNo, CARD_KEY_NO),
       STD_SYUSSYA_TM = COALESCE(:stdSyussyaTm, STD_SYUSSYA_TM),
       STD_TAISYA_TM  = COALESCE(:stdTaisyaTm, STD_TAISYA_TM),
       HYOJI_SORT     = COALESCE(:hyojiSort, HYOJI_SORT),
       GYOSYA_CD      = COALESCE(:gyosyaCd, GYOSYA_CD),
       DEL_FLG        = '0',
       UPD_CNT        = :updCnt + 1
WHERE  EIGYO_CD  = :eigyoCd
  AND  DRIVER_CD = :driverCd
```

### 1.14 実装ノート

- **Legacy Tech**: Adobe Flex 4 (MXML + ActionScript 3) + Java (Seasar2/S2Dao)
- **Target Tech**: React + TypeScript (フロントエンド), Spring Boot (バックエンド)
- **Expected行数**: ドライバー数は営業所あたり数十〜数百件規模
- **ページネーション**: なし（全件取得、クライアントサイドソート）
- **既知の制約**:
  - Noカラム（行番号）はMXMLでコメントアウトされている（2016/07/12 d.nakamura del）
  - 表示順カラムは2015/07/22追加（watanabe add）
  - 業者CDカラムは2015/09/24追加（watanabe add）
  - ドライバーCD restrict変更は2017/06/08（uemura change）
  - `PartialMatchSelector` は部分一致検索対応のカスタムコンポーネントである
  - `CConfirmButton` は確認ダイアログ付きのカスタムボタンコンポーネントである
  - `CHidePanel` は折りたたみ可能なパネルコンポーネントである
  - Flex4対応として `hidePanelSearchDoubleClick` でターゲット型チェックを実施している
- **移行ノート**:
  - `PartialMatchSelector` は React 側で Combobox + 複数選択 + 部分一致フィルタコンポーネントとして実装する
  - `CConfirmButton` は React の確認ダイアログ（Modal）+ Button に置換する
  - `CHidePanel` は Accordion/Collapsible パネルとして実装する
  - `CAdvancedDataGrid` は DataTable（ソート・右クリックメニュー・横スクロール対応）に置換する
  - `CTimeField` は Time Input コンポーネント（HH:MM形式）に置換する
  - サーバーサイドの Seasar2/S2Dao は Spring Boot + MyBatis/JPA に移行する
  - `RemotingService` (AMF) は REST API 呼び出しに置換する
  - セッション管理 (`sessionHelper`) は Spring Security のセッション機能に移行する
  - 楽観的排他制御 (`updateByRowid` + `updCnt`) は `@Version` アノテーション等で実現する

### 1.15 未解決事項

- [ ] OQ-001: `helper.validForRegist()` の具体的な業務チェック内容（DriverMasterHelper の実装確認が必要） -- owner: BA
- [ ] OQ-002: 権限制御の詳細仕様（`BaseAction.setOperationRestrict()` の具体的な制御内容） -- owner: BA
- [ ] OQ-003: ドライバーCDの採番ルール（手入力のみか、自動採番対応が必要か） -- owner: 顧客
- [ ] OQ-004: コードマスタ `DRIVER_LICENSE` の具体的なコード値一覧 -- owner: BA
- [ ] OQ-005: `autoMailFlg` フィールドが画面上に表示されていないが、DTO には存在する。移行時に画面への追加が必要か -- owner: 顧客
- [ ] OQ-006: グリッドの No カラムがコメントアウトされている理由と、移行時に復活させるか -- owner: 顧客
- [ ] OQ-007: `PartialMatchSelector` の検索ロジック詳細（前方一致か部分一致か、AND/OR条件等） -- owner: BA
