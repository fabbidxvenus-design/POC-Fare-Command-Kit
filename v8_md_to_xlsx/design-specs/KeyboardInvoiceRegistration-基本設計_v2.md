# JIGS-TMS（住宅配送システム） 画面仕様書

## 表紙

- **システム名**: JIGS-TMS（住宅配送システム）
- **機能名**: キーボード送り状登録
- **画面ID**: JBus0230
- **年月日**: 2026-03-30
- **会社名**: Fabbi
- **作成者**: FARE (AI Reverse Engineering)
- **承認者**: {承認者名}

---

## 改訂履歴

| 版数 | 日付 | 関連機能 | 変更内容 | 変更者 | 備考 |
| ---- | ---- | -------- | -------- | ------ | ---- |
| 1.0 | 2026-03-30 | (-) | 新規作成 | FARE | Legacy: KeyboardInvoiceRegistrationView.mxml, KeyboardInvoiceRegistrationAction.as, KeyboardInvoiceRegistrationValidator.mxml, KeyboardInvoiceRegistrationLogicImpl.java, KeyboardInvoiceRegistrationHelper.as |

---

## 画面一覧

1. [キーボード送り状登録](#1-キーボード送り状登録)

---

## 画面処理遷移図

```mermaid
flowchart LR
    Menu[メインメニュー] -->|業務メニュー選択| Current[キーボード送り状登録<br/>JBus0230]
    Current -->|登録 F5| Current
    Current -->|全件クリア F6| Current
    Current -->|コピー| Current
    Current -->|地区コード補正| API[keyboardInvoiceRegistrationService<br/>outPutOkurisakiAdr]

    style Current fill:#d1ecf1
    style Menu fill:#f8d7da
    style API fill:#fff3cd
```

**凡例**：
- **業務メニュー選択**: メインメニューからキーボード送り状登録を開く
- 本画面は単一画面内で車両勢力情報と最大10件の送り状を一括登録する業務画面である

---

## 1. キーボード送り状登録

### 1.1 画面概要

- **画面ID**: JBus0230
- **画面名**: キーボード送り状登録 (KeyboardInvoiceRegistration)
- **画面種別**: 業務（送り状一括登録）
- **目的**: キーボード操作により車両勢力情報（配車日・業者・号車・ドライバー等）と最大10件の送り状データ（出荷日・荷主・品種・送り先・個数・重量等）を一括入力し、送り状テーブル・送り状運賃テーブルへ登録する。車両勢力チェック時は号車割付・運賃計算も自動実行する
- **利用者**: 配送管理者、営業所担当者
- **関連DTO**: `KeyboardInvoiceRegistrationDto` (extends `BaseDto`)
- **関連テーブル**: TB103_OKURIJO, TB401_OKURIJO_FARE, TB301_HAISYA_JISSEKI, MTB201_EIGYO, MTB215_TOKUISAKI, MTB216_NO_CONTROL, MTB221_HAISO_GYOSYA, MTB222_GOSYA, MTB223_DRIVER, MTB224_SYASYU, MTB232_OMS_CMN_MANAGE, MTB253_TUMITI, MTB264_JITYO_KBN, MTB600_BUZAI_CTL, MTB010_CODE_MGR
- **サービス名**: `keyboardInvoiceRegistrationService`

| Legacy Source | Language | LOC | Notes |
|--------------|----------|-----|-------|
| KeyboardInvoiceRegistrationView.mxml | MXML (Flex) | ~900 | 画面レイアウト定義。10件の送り状入力欄を繰り返し定義 |
| KeyboardInvoiceRegistrationAction.as | ActionScript 3 | 520 | イベントハンドラ。10件分のコピー・クリア・FocusOutを個別定義 |
| KeyboardInvoiceRegistrationValidator.mxml | MXML (Flex) | ~500 | バリデーション定義。10件分のバリデータを繰り返し定義 |
| KeyboardInvoiceRegistrationLogicImpl.java | Java | ~1200 | サーバーサイドビジネスロジック。マスタチェック・送り状登録・運賃計算・号車割付 |
| KeyboardInvoiceRegistrationHelper.as | ActionScript 3 | ~600 | 画面制御ヘルパー。初期値設定・コピー・クリア・DTO組立 |
| KeyboardInvoiceRegistrationDto.as | ActionScript 3 | 146 | クライアント側DTO定義 |
| KeyboardInvoiceRegistrationDto.java | Java | 149 | サーバー側DTO定義 |
| KeyboardInvoiceRegistrationService.java | Java | 60 | サービスクラス（Logic委譲） |
| KeyboardInvoiceRegistrationLogic.java | Java | 58 | ロジックインターフェース |
| KeyboardInvoiceRegistrationException.java | Java | 93 | 取込エラー例外クラス |

### 1.2 画面遷移

- **前の画面**: メインメニュー（業務メニュー）
- **次の画面**:
  - 登録(F5) → 自画面（登録完了後、送り状Noが各レコードに反映）
  - 全件クリア(F6) → 自画面（初期状態に戻す）
  - コピー → 自画面（当該レコードの出荷日・納期日・荷主CD・品種CDを次レコードにコピー）
  - クリア → 自画面（当該レコードの入力内容を初期化）

### 1.3 画面レイアウト

```
+----------------------------------------------------------------------+
| キーボード送り状登録(JBus0230)                                        |
+----------------------------------------------------------------------+
| ▼ 車両勢力情報入力 (CPanel: boxInvoiceDataCarPower) H:17%             |
| +----------------------------------+-------------------------------+  |
| | [v]配車情報                      | 《キー操作メモ》              |  |
| | 配車日*[____] 配車No[____]       | ・Tab: 次の入力項目           |  |
| | 業者CD*[____] 号車No*[____]      | ・Shift+Tab: 前の入力項目     |  |
| |   運行回数*[__] ドライバーCD[___]| ・F5: 車両&送り状登録         |  |
| | 配車メモ[________________]       | ・F6: 画面クリア              |  |
| |   下払い運賃[______]             | ・Space: チェックON/OFF       |  |
| +--[errMsgCarPower]----------------+-------------------------------+  |
+----------------------------------------------------------------------+
| ▼ 送り状項目入力 (CHidePanel: initPodData) H:74%                     |
| +------------------------------------------------------------------+ |
| | [CScroller: scOrderList]                                         | |
| | +--------------------------------------------------------------+ | |
| | | [v]送り状(1)  | 出荷日*[____] 納期日*[____]                   | | |
| | | [コピー]      | 荷主CD*[____] 品種CD*[____]                   | | |
| | | [クリア]      | 積地CD*[__] 送り先CD*[____] 送り先名[______]  | | |
| | |               | 送り先JIS[____] 送り先住所[________________]  | | |
| | |               | 個数*[__] 重量*[____] 請求運賃[____]         | | |
| | |               |   送り状No[______]                           | | |
| | |               | 送り状記事[______________]                   | | |
| | |               |   記事(品名)[________________]               | | |
| | |  [errMsg1]    | 《ボタン操作メモ》 (レコード1のみ表示)       | | |
| | +--------------------------------------------------------------+ | |
| | | [v]送り状(2)  | (同上構成 x 9レコード = 2~10)                | | |
| | | ...           |                                              | | |
| | +--------------------------------------------------------------+ | |
| +------------------------------------------------------------------+ |
+----------------------------------------------------------------------+
| [登録(F5)]  [全件クリア(F6)]                                         |
+----------------------------------------------------------------------+
```

- **レイアウト画像**: {画像を添付}

**ボタン定義**:

| ボタン名 | ボタンID | 配置 | 活性/非活性 | 画面遷移 | 備考 |
| -------- | -------- | ---- | ----------- | -------- | ---- |
| 登録(F5) | buttonRegist | 画面下部 | 常時活性 | 自画面 | F5キー押下でも発火。チェック済み送り状レコードを一括登録する |
| 全件クリア(F6) | buttonAllClear | 画面下部 | 常時活性 | 自画面 | F6キー押下でも発火。全レコードの入力内容を初期化する |
| コピー (1-10) | buttonSelectCopy1~10 | 各送り状レコード左側 | 常時活性 | 自画面 | 当該レコードの出荷日・納期日・荷主CD・品種CDを次の未チェックレコードにコピーする |
| クリア (1-10) | buttonSelectClear1~10 | 各送り状レコード左側 | 常時活性 | 自画面 | 当該レコードの入力内容を初期化する |

### 1.4 表示項目

#### 1.4.1 車両勢力情報入力エリア (Vehicle Power Section)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 配車情報チェック | checkBoxSearchHaisya | CheckBox | Boolean | 入力 | - | チェックボックス | - | - | carInfoCheack | DispatchHeader | 初期値:ON。車両勢力情報の登録要否を制御 |
| 2 | 配車日 | textInputHaisyabi | TextInput | String | 入力 | ○ | YYYYMMDD | 8 | CDateValidator。必須、日付形式チェック | haisyabi | TB301_HAISYA_JISSEKI | 初期値:システム日付。半角数値のみ |
| 3 | 配車No | textInputHaisyaNo | TextInput | String | 出力 | - | テキスト | - | - | haisyaNo | TB301_HAISYA_JISSEKI | 読取専用（背景色:グレー）。登録後に採番値を表示 |
| 4 | 業者CD | textInputGyosyaCd | TextInput | String | 入力 | ○ | 半角英数 | 8 | CStringValidator。必須 | gyosyaCd | MTB221_HAISO_GYOSYA | 配送業者マスタ存在チェック対象 |
| 5 | 号車No | textInputGosyaNo | TextInput | String | 入力 | ○ | 半角英字 | 8 | CStringValidator。必須 | gosyaNo | MTB222_GOSYA | restrict:halfWidthCharacterOnly |
| 6 | 運行回数 | textInputUnkoKaisu | TextInput | Number | 入力 | ○ | 数値右寄せ | 2 | CNumberValidator。必須、整数、最大99 | unkoKaisu | TB301_HAISYA_JISSEKI | restrict:halfWidthNumberOnly |
| 7 | ドライバーCD | textInputDriverCd | TextInput | String | 入力 | - | 半角英数 | 9 | - | driverCd | MTB223_DRIVER | ドライバーマスタ存在チェック。存在時にドライバー名を補完 |
| 8 | 配車メモ | textInputHaisyaMemo | TextInput | String | 入力 | - | テキスト | 128 | CStringValidator。最大256バイト | bikoHarai | TB301_HAISYA_JISSEKI | - |
| 9 | 下払い運賃 | textInputHaraiFare | TextInput | String | 入力 | - | 数値右寄せ | 7 | 半角数値のみ | haraiFare | DispatchHeader | 重量按分で各送り状に配分される |

#### 1.4.2 送り状項目入力エリア (Invoice Record Section) x10件

| No. | 項目名 | 項目ID (N=1~10) | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | # | rowIndex | DataGridColumn | Number | 出力 | - | 行番号 | - | - | rowIndex | InvoiceRow | DataGridの行番号列 |
| 2 | 作業日 | sagyobi | DataGridColumn | String | 入力 | ○ | YYYYMMDD | 8 | CDateValidator。必須、日付形式チェック | sagyobi | TB103_OKURIJO | 初期値:システム日付。半角数値のみ |
| 3 | 納期日 | nokibi | DataGridColumn | String | 入力 | ○ | YYYYMMDD | 8 | CDateValidator。必須、日付形式チェック | nokibi | TB103_OKURIJO | 初期値:システム日付。2020/02/03追加 |
| 4 | 荷主CD | ninukitaCd | DataGridColumn | String | 入力 | ○ | 半角英数 | 10 | CStringValidator。必須 | ninuKitaCd | MTB215_TOKUISAKI | 先頭2桁=荷主CD、残り=寄託者CD。得意先マスタ存在チェック |
| 5 | 品種 | hinsyuCd | DataGridColumn | String | 入力 | ○ | 半角英数 | 6 | CStringValidator。必須 | hinsyuCd | MTB600_BUZAI_CTL | 部材コントロールマスタ or 運賃契約マスタで請求品種を決定 |
| 6 | 積地 | tumitiCd | DataGridColumn | String | 入力 | ○ | 半角英数 | 2 | CStringValidator。必須 | tumitiCd | MTB253_TUMITI / MTB201_EIGYO | 初期値:ユーザー営業所CD。営業所マスタ→積地マスタの順で検索 |
| 7 | 送り先CD | okurisakiCd | DataGridColumn | String | 入力 | ○ | 半角英数 | 30 | CStringValidator。必須 | okurisakiCd | MTB215_TOKUISAKI | 初期値:"Z"。"Z"=Z打ち（手入力モード）、それ以外=得意先マスタ参照 |
| 8 | 送り先名 | okurisakiNm | DataGridColumn | String | 入力 | - | テキスト | 128 | CStringValidator。最大256バイト | okurisakiNm | MTB215_TOKUISAKI | マスタ参照時は自動補完。Z打ち時は手入力必須 |
| 9 | JIS | okuJisCd | DataGridColumn | String | 入力 | - | 半角数値 | 5 | CStringValidator。固定5桁 | okuJisCd | ZIPCODE_MASTER | FocusOut時にサーバーへ住所補正リクエスト送信 |
| 10 | 住所 | okurisakiAdr | DataGridColumn | String | 入力 | - | テキスト | 120 | CStringValidator。最大240バイト | okurisakiAdr | MTB215_TOKUISAKI | マスタ参照時は自動補完。JISコード入力時は自動補正 |
| 11 | 個数 | kosu | DataGridColumn | Number | 入力 | ○ | 数値右寄せ | - | CNumberValidator。必須、整数、最大99999 | kosu | TB103_OKURIJO | 半角数値のみ |
| 12 | 重量 | juryo | DataGridColumn | Number | 入力 | ○ | 数値右寄せ | - | CNumberValidator。小数3桁、最大9999999.999 | juryo | TB103_OKURIJO | 半角数値+小数点。下払い運賃の重量按分に使用 |
| 13 | 運賃 | seikyuFare | DataGridColumn | String | 入力 | - | 数値右寄せ | 7 | 半角数値のみ | seikyuFare | TB401_OKURIJO_FARE | 手入力請求運賃（車上運賃） |
| 14 | 送り状No | okuNo | DataGridColumn | String | 入力 | - | 半角数値 | 10 | CStringValidator。最大10桁 | okuNo | TB103_OKURIJO | 未入力時は自動採番。入力時は重複チェック+DR7チェックデジット検証 |
| 15 | 記事 | okurijoKiji | DataGridColumn | String | 入力 | - | テキスト | 128 | CStringValidator。最大256バイト | biko | TB103_OKURIJO | 備考欄 |
| 16 | 品名 | kijiHinmei | DataGridColumn | String | 入力 | - | テキスト | 40 | CStringValidator。最大40文字 | kijiHinmei | TB103_OKURIJO | 2018/11/16追加 |

### 1.5 機能概要

#### 1.5.1 機能一覧

1. **初期表示**: 画面起動時にバリデータを初期化し、車両勢力情報・送り状レコード1件目にシステム日付等のデフォルト値を設定する
2. **送り状登録(F5)**: チェック済みの送り状レコードを入力バリデーション・マスタ存在チェック後にTB103_OKURIJO及びTB401_OKURIJO_FAREへ一括登録する。車両勢力チェックON時は配車実績登録・号車割付・運賃計算も実行する
3. **地区コード住所補正**: 送り先JISコード(textInputOkuJisCdN)のFocusOut時に郵便番号マスタから住所を自動補正する
4. **送り先CDチェック**: 送り先CD(textInputOkurisakiCdN)のFocusOut時にZ打ち判定を行い、マスタ参照または手入力モードを切り替える
5. **コピー**: 選択レコードの出荷日・納期日・荷主CD・品種CDを次の未チェックレコードにコピーする
6. **レコードクリア**: 選択レコードの入力内容を初期値に戻す
7. **全件クリア(F6)**: 全10レコード及び車両勢力情報を初期状態にリセットする
8. **ファンクションキー制御**: F5で登録ボタン発火、F6で全件クリアボタン発火

#### 1.5.2 機能詳細

1. **初期表示**: `helper.setInitValidators()` でバリデータ生成後、`helper.setInitInfo()` で配車日にシステム日付、送り状レコード1にチェックON・出荷日/納期日にシステム日付・積地CDにユーザー営業所CD・送り先CDに"Z"を設定する。レコード2~10はチェックOFF
2. **送り状登録**: `helper.getRegistInvoiceData()` でチェック済みレコードのDTOリストを組立て、`Validator.validateAll()` でクライアントバリデーション実行後、`service.registInvoice(dto)` を呼び出す。サーバーサイドでは荷主・品種・積地・送り先の各マスタ存在チェック、送り状No採番/重複チェック/DR7検証、請求品種決定、下払運賃重量按分、配送区分決定、検収日計算、勘定年月計算を実施し、TB103/TB401へINSERTする。車両勢力チェックON時はTB301配車実績登録、号車割付処理(carDispatchHelper)、運賃計算(fareCalc)も実行する
3. **地区コード住所補正**: `service.outPutOkurisakiAdr(dto)` を呼び出し、JISコードから郵便番号マスタを検索して住所を返却する

### 1.6 イベント一覧

| No. | イベント | 画面遷移 | 振る舞い | サービス呼出 | 処理名称 | チェック有無 |
| --- | -------- | -------- | -------- | ------------ | -------- | ------------ |
| 1 | 画面初期化 (onAssembleComplete) | × | 1.7.1 初期表示処理 | 有り | getInitData | 無し |
| 2 | 登録ボタンクリック / F5 (buttonRegistClick) | × | 1.7.2 送り状登録処理 | 有り | registInvoice | 有り |
| 3 | 送り先JIS FocusOut (textInputOkuJisCdN FocusOut) | × | 1.7.3 地区コード住所補正 | 有り | outPutOkurisakiAdr | 無し |
| 4 | 送り先CD FocusOut (textInputOkurisakiCdN FocusOut) | × | 1.7.4 送り先CDチェック | 無し | - | 有り |
| 5 | コピーボタンクリック (buttonSelectCopyN Click) | × | 1.7.5 コピー処理 | 無し | - | 無し |
| 6 | クリアボタンクリック (buttonSelectClearN Click) | × | 1.7.6 レコードクリア処理 | 無し | - | 無し |
| 7 | 全件クリアボタンクリック / F6 (buttonAllClearClick) | × | 1.7.7 全件クリア処理 | 無し | - | 無し |

### 1.7 振る舞い定義

#### 1.7.1 初期表示処理

**Scenario**:
- **Given**: ユーザーがキーボード送り状登録画面を開いた状態
- **When**: 画面の組み立て完了イベント (onAssembleComplete) が発火する
- **Then**: バリデータが初期化され、車両勢力情報・送り状レコードにデフォルト値が設定される

**処理フロー**:

```mermaid
flowchart TD
    Start([画面AssembleComplete]) --> CallLater[view.callLater<br/>onInitAfterFunction]
    CallLater --> Validator[helper.setInitValidators<br/>バリデータ生成]
    Validator --> Init[helper.setInitInfo<br/>デフォルト値設定]
    Init --> SetView[helper.setInitView<br/>画面初期表示]
    SetView --> End1([初期化完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `onAssembleComplete` イベントで `view.callLater(onInitAfterFunction)` を呼び出す
2. `helper.setInitValidators()` で `ValidatorFactory.getInstance(view)` からバリデータを取得する
3. `helper.setInitInfo()` で以下のデフォルト値を設定する:
   - 配車情報チェックボックス: ON
   - 配車日: システム日付 (`dataManager.systemDate`)
   - 配車No: 読取専用（背景グレー）
   - 送り状レコード1: チェックON、出荷日=システム日付、納期日=システム日付、積地CD=ユーザー営業所CD、送り先CD="Z"
   - 送り状レコード2~10: チェックOFF、出荷日=システム日付、納期日=システム日付、積地CD=ユーザー営業所CD、送り先CD="Z"
4. `service.getInitData()` を呼び出し、成功時に `helper.setInitView()` で画面を初期表示する

#### 1.7.2 送り状登録処理

**Scenario**:
- **Given**: 車両勢力情報と1件以上の送り状レコードがチェック・入力されている状態
- **When**: ユーザーが「登録(F5)」ボタンをクリック、またはF5キーを押下する
- **Then**: 入力値がバリデーションされ、問題なければ送り状・送り状運賃が登録される。車両勢力チェックON時は配車実績・号車割付・運賃計算も実行される

**処理フロー**:

```mermaid
flowchart TD
    Start([登録ボタンクリック/F5]) --> GetDto[helper.getRegistInvoiceData<br/>チェック済みレコードをDTO組立]
    GetDto --> CntCheck{チェック件数 == 0?}
    CntCheck -->|Yes| Alert0[CAlert: CROSCE01012<br/>チェックなしエラー]
    Alert0 --> End3([処理中断])
    CntCheck -->|No| ErrCheck[helper.setErrMsg<br/>サーバー側エラーチェック]
    ErrCheck --> Validate[Validator.validateAll<br/>クライアントバリデーション]
    Validate --> VCheck{エラー有り?}
    VCheck -->|Yes| ShowErr[エラー項目にフォーカス<br/>エラーメッセージ表示]
    ShowErr --> End4([処理中断])
    VCheck -->|No| Lock[setOperationRestrict<br/>操作ロック]
    Lock --> Call[service.registInvoice<br/>送り状一括登録]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> ServerErr{サーバーエラー有り?}
    ServerErr -->|Yes| ShowSrvErr[helper.setErrMsg<br/>エラー表示]
    ShowSrvErr --> End5([エラー終了])
    ServerErr -->|No| SetResult[helper.setOkurijoRegist<br/>送り状No等を画面に反映]
    SetResult --> Msg[CAlert: JCMNI000010<br/>登録完了メッセージ]
    Msg --> End1([登録完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style Alert0 fill:#ffe1e1
    style ShowErr fill:#ffe1e1
    style ShowSrvErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
    style End4 fill:#ffe1e1
    style End5 fill:#ffe1e1
```

**処理の流れ**:
1. `helper.getRegistInvoiceData()` でチェック済みの送り状レコードを `KeyboardInvoiceRegistrationDto` に組み立てる
2. `cntCheckOkurijo == 0` の場合、CROSCE01012（チェックなし）エラーを表示して処理中断
3. `helper.setErrMsg(dto)` でサーバー返却エラーのチェックを行う
4. `Validator.validateAll(validators)` で全バリデータを実行する
5. バリデーションエラーがある場合、最初のエラー項目にフォーカスしてエラーメッセージを表示し処理中断
6. `setOperationRestrict()` で操作ロック
7. `service.registInvoice(dto)` を呼び出す

**サーバーサイド処理** (KeyboardInvoiceRegistrationLogicImpl.registInvoice):
1. **車両勢力チェックON時**: 業者コードの配送業者マスタ存在チェック、配車実績の配車済み/計算済みチェックを実施。エラー時はリターン
2. **送り状レコードループ** (チェック済みのみ):
   a. 荷主CD分解（先頭2桁=荷主、残り=寄託者）
   b. 個数・重量の必須チェック
   c. 重量データの請求/下払フィールドへの転記
   d. 下払い運賃が入力されている場合、重量按分で各送り状に配分（最終レコードに端数集約）
   e. 送り状Noの処理: 未入力→MTB216_NO_CONTROLで自動採番、入力済→TB103重複チェック+DR7チェックデジット検証
   f. 荷主+寄託者の得意先マスタ(MTB215)存在チェック、荷主名補完
   g. 品種CDから請求品種決定: TGC運賃計算フラグにより部材コントロールマスタ(MTB600)または運賃契約マスタ(MTB010_KEIYAKU)を検索
   h. 下払品種コード設定: excelHaraiHinsyuSetFlg="1"なら"SITA"固定、それ以外は請求品種CDと同値
   i. 積地CDチェック: 自営業所→営業所マスタ、他営業所→営業所マスタ→積地マスタ(MTB253)の順で情報補完
   j. 発地区コード取得: 得意先マスタからtokuisakiTikuCd01/02を取得
   k. 送り先CDチェック: "Z"=Z打ち（名称・地区CD・住所の3項目必須）、それ以外=得意先マスタ存在チェック+情報補完
   l. 業者振り分け処理: 業者未指定時に `gyosyaClassificationHelper.getGyosya()` で自動決定
   m. 配送区分決定: 便区分(MTB221)+地長区分(MTB264)から `JigsUtil.getHaisoKbn()` で決定
   n. OMS共通設定(MTB232)から検収日（請求/下払）を設定
   o. 請求勘定年月の計算: 得意先マスタの締日に基づき決定
   p. TB103送り状エンティティ生成、TB401送り状運賃エンティティ生成
3. **一括INSERT**: TB401_OKURIJO_FAREを先にINSERT、次にTB103_OKURIJOをINSERT
4. **車両勢力チェックON時の追加処理**:
   a. 号車マスタ(MTB222)の登録（論理削除済復活 or 新規INSERT）
   b. 配車実績(TB301)の新規登録（車複の補完含む）
   c. 号車割付処理 (`carDispatchHelper.updateForCarCrack()`)
   d. 運賃計算 (`carDispatchHelper.fareCalc()`)
   e. 配車NoをDTOにセット（チェックデジット付き）

#### 1.7.3 地区コード住所補正

**Scenario**:
- **Given**: 送り先JISコードフィールドにJISコード（5桁）が入力されている状態
- **When**: 当該フィールドからフォーカスが外れる (FocusOut)
- **Then**: サーバーに住所補正リクエストが送信され、対応する住所が送り先住所フィールドに自動設定される

**処理フロー**:

```mermaid
flowchart TD
    Start([textInputOkuJisCdN FocusOut]) --> CreateDto[DTOにokurijoIndex=N<br/>okuJisCd=入力値をセット]
    CreateDto --> Call[service.outPutOkurisakiAdr]
    Call --> Decision{サービス応答}
    Decision -->|成功| SetAdr[textInputOkurisakiAdrN.text<br/>= dto.okurisakiAdr]
    SetAdr --> End1([補正完了])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release[releaseOperationRestrict]
    Release --> End2([エラー終了])

    style Start fill:#e1f5ff
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
```

**処理の流れ**:
1. `textInputOkuJisCdN` のFocusOutイベントで `KeyboardInvoiceRegistrationDto` を生成する
2. `dto.okurijoIndex` にレコードインデックス（0~9）、`dto.okuJisCd` に入力値を設定する
3. `service.outPutOkurisakiAdr(dto)` を呼び出す
4. 成功時: 返却された `dto.okurisakiAdr` を対応する `textInputOkurisakiAdrN` に設定する
5. 失敗時: サーバーエラーメッセージを表示する

#### 1.7.4 送り先CDチェック

**Scenario**:
- **Given**: 送り先CDフィールドに値が入力されている状態
- **When**: 当該フィールドからフォーカスが外れる (FocusOut)
- **Then**: Z打ちチェック (`helper.cheackOkurisakiCdInput()`) が実行され、入力値の妥当性が検証される

**処理フロー**:

```mermaid
flowchart TD
    Start([textInputOkurisakiCdN FocusOut]) --> Check[helper.cheackOkurisakiCdInput<br/>レコードインデックス=N]
    Check --> End1([チェック完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `textInputOkurisakiCdN` のFocusOutイベントで `helper.cheackOkurisakiCdInput(index)` を呼び出す
2. 入力値がZ打ちパターンに該当するかを判定し、必要に応じてエラー表示を行う

#### 1.7.5 コピー処理

**Scenario**:
- **Given**: 送り状レコードNに出荷日・納期日・荷主CD・品種CDが入力されている状態
- **When**: ユーザーがレコードNの「コピー」ボタンをクリックする
- **Then**: 当該レコードの出荷日・納期日・荷主CD・品種CDが次の未チェックレコードにコピーされる

**処理フロー**:

```mermaid
flowchart TD
    Start([コピーボタンNクリック]) --> Copy[helper.copyToNextRecord<br/>レコードインデックス=N]
    Copy --> End1([コピー完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `buttonSelectCopyN` のクリックイベントで `helper.copyToNextRecord(index)` を呼び出す
2. 当該レコードの出荷日・納期日・荷主CD・品種CDを次の未チェックレコードにコピーする

#### 1.7.6 レコードクリア処理

**Scenario**:
- **Given**: 送り状レコードNに入力データが存在する状態
- **When**: ユーザーがレコードNの「クリア」ボタンをクリックする
- **Then**: 当該レコードの全入力項目が初期値に戻る

**処理フロー**:

```mermaid
flowchart TD
    Start([クリアボタンNクリック]) --> Clear[helper.clearOkurijoRecord<br/>レコードインデックス=N]
    Clear --> End1([クリア完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `buttonSelectClearN` のクリックイベントで `helper.clearOkurijoRecord(index)` を呼び出す
2. 当該レコードの全入力項目を初期値（出荷日=システム日付、積地CD=営業所CD、送り先CD="Z"等）に戻す

#### 1.7.7 全件クリア処理

**Scenario**:
- **Given**: 画面に車両勢力情報・送り状データが入力されている状態
- **When**: ユーザーが「全件クリア(F6)」ボタンをクリック、またはF6キーを押下する
- **Then**: 全10レコード及び車両勢力情報が初期状態にリセットされる

**処理フロー**:

```mermaid
flowchart TD
    Start([全件クリアボタン/F6]) --> ClearAll[helper.clearAllRecord<br/>全レコードクリア]
    ClearAll --> End1([クリア完了])

    style Start fill:#e1f5ff
    style End1 fill:#e1ffe1
```

**処理の流れ**:
1. `buttonAllClear` のクリックイベントで `helper.clearAllRecord()` を呼び出す
2. 全10件の送り状レコード及び車両勢力情報を初期状態にリセットする

### 1.8 データマッピング

| No. | DTO Class | DTO Field | Java Type | DB Table | DB Column | 画面項目名 | I/O |
| --- | --------- | --------- | --------- | -------- | --------- | ---------- | --- |
| 1 | KeyboardInvoiceRegistrationDto | eigyoCd | String | - | - | 営業所コード（セッション値） | In |
| 2 | KeyboardInvoiceRegistrationDto | carInfoCheack | Boolean | - | - | 配車情報チェック | In |
| 3 | KeyboardInvoiceRegistrationDto | haisyabi | String | TB301_HAISYA_JISSEKI | HAISYABI | 配車日 | In |
| 4 | KeyboardInvoiceRegistrationDto | haisyaNo | String | TB301_HAISYA_JISSEKI | HAISYA_NO | 配車No | Out |
| 5 | KeyboardInvoiceRegistrationDto | haisyaNoWithCheckDigit | String | - | - | 配車No+チェックデジット | Out |
| 6 | KeyboardInvoiceRegistrationDto | gyosyaCd | String | MTB221_HAISO_GYOSYA | GYOSYA_CD | 業者CD | In |
| 7 | KeyboardInvoiceRegistrationDto | gosyaNo | String | MTB222_GOSYA | GOSYA_NO | 号車No | In |
| 8 | KeyboardInvoiceRegistrationDto | unkoKaisu | Integer | TB301_HAISYA_JISSEKI | UNKO_KAISU | 運行回数 | In |
| 9 | KeyboardInvoiceRegistrationDto | driverCd | String | MTB223_DRIVER | DRIVER_CD | ドライバーCD | In |
| 10 | KeyboardInvoiceRegistrationDto | driverNm | String | MTB223_DRIVER | DRIVER_NM | ドライバー名 | Out |
| 11 | KeyboardInvoiceRegistrationDto | haraiFare | String | - | - | 下払い運賃 | In |
| 12 | KeyboardInvoiceRegistrationDto | bikoHarai | String | TB301_HAISYA_JISSEKI | MEMO | 配車メモ | In |
| 13 | KeyboardInvoiceRegistrationDto | sijiSyasyu | String | TB301_HAISYA_JISSEKI | SIJI_SYASYU | 指示車種（デフォルト"099"） | In |
| 14 | KeyboardInvoiceRegistrationDto | cntCheckOkurijo | Integer | - | - | チェック済み送り状件数 | In |
| 15 | KeyboardInvoiceRegistrationDto | keyboardOkurijoList | List\<KeyboardOkurijoRegistrationDataModel\> | - | - | 送り状レコードリスト（最大10件） | In/Out |
| 16 | KeyboardInvoiceRegistrationDto | errMsgForHaisyaList | ArrayList\<String\> | - | - | 配車情報エラーメッセージリスト | Out |
| 17 | KeyboardInvoiceRegistrationDto | errMsgForOkurijoList | ArrayList\<String\> | - | - | 送り状情報エラーメッセージリスト | Out |
| 18 | KeyboardInvoiceRegistrationDto | juryoGokei | String | - | - | 合計重量（重量按分計算用） | In |
| 19 | KeyboardInvoiceRegistrationDto | okurijoIndex | Integer | - | - | 送り状レコードインデックス（住所補正用） | In |
| 20 | KeyboardInvoiceRegistrationDto | okuJisCd | String | ZIPCODE_MASTER | ZIPCODE | 送り先JISコード（住所補正用） | In |
| 21 | KeyboardInvoiceRegistrationDto | okurisakiAdr | String | ZIPCODE_MASTER | ADDRESS | 送り先住所（住所補正結果） | Out |

### 1.9 業務ルール

| No. | ルール | 条件 | 処理内容 | ソース |
| --- | ------ | ---- | -------- | ------ |
| 1 | 送り状No自動採番 | 送り状No未入力時 | MTB216_NO_CONTROLから送り状No採番値を取得する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:431-435] |
| 2 | 送り状No重複チェック | 送り状No入力時 | TB103_OKURIJOに同一送り状Noが存在する場合はエラーとする | [Source: KeyboardInvoiceRegistrationLogicImpl.java:441-444] |
| 3 | DR7チェックデジット | 送り状No入力時（10桁） | 先頭9桁の数値を7で割った余りと10桁目を照合し、不一致ならエラー | [Source: KeyboardInvoiceRegistrationLogicImpl.java:610-616] |
| 4 | 荷主CD分解 | 送り状登録時 | 荷主CD（10桁）の先頭2桁を荷主コード、残りを寄託者コードとして分解する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:372-373] |
| 5 | Z打ち判定 | 送り先CDが"Z"（全Zパターン）の場合 | 送り先名称・送り先地区CD・送り先住所の3項目全てが入力必須となる。いずれか未入力でエラー | [Source: KeyboardInvoiceRegistrationLogicImpl.java:628-633] |
| 6 | 送り先マスタ補完 | 送り先CDがZ打ちでない場合 | 得意先マスタ(MTB215)から名称・地区CD・住所・電話・FAXを自動補完する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:636-657] |
| 7 | 請求品種決定（非TGC） | TGC運賃計算フラグ != "1" | 部材コントロールマスタ(MTB600)から品種CDで検索し、請求品種CD・部材大分類CD・品種名を取得する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:474-487] |
| 8 | 請求品種決定（TGC） | TGC運賃計算フラグ = "1" | 運賃契約マスタ(MTB010_KEIYAKU)から請求先CD+業者CD+品種CDで検索する。業者CD=OTHERでもフォールバック検索する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:489-531] |
| 9 | 下払品種コード設定 | excelHaraiHinsyuSetFlg="1"の場合 | 下払品種CDに"SITA"を設定する。それ以外は請求品種CDと同値を設定する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:536-550] |
| 10 | 下払い運賃重量按分 | 下払い運賃入力かつ車両勢力チェックON | 各送り状の重量/合計重量の比率で下払い運賃を按分する。最終レコードに端数を集約する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:396-412] |
| 11 | 配送区分自動決定 | 配送区分がデフォルト"00"の場合 | 業者マスタの便区分(MTB221)+地長マスタの地長区分(MTB264)から `JigsUtil.getHaisoKbn()` で配送区分を決定する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:691-722] |
| 12 | 業者自動振り分け | 業者CDが未指定の場合 | `gyosyaClassificationHelper.getGyosya()` で荷主・寄託者・送り先地区・個数・重量等から業者を自動決定する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:666-688] |
| 13 | 検収日設定 | OMS共通設定(MTB232)が存在する場合 | seikyuKensyubiKbn/haraiKensyubiKbnに基づき、搬入日/出荷予定日/納期日のいずれかを検収日とする | [Source: KeyboardInvoiceRegistrationLogicImpl.java:766-797] |
| 14 | 請求勘定年月計算 | 検収日設定後 | 得意先マスタの締日(kitaSimebi01)と検収日を比較し、当月or翌月の勘定年月を決定する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:1019-1041] |
| 15 | 配車済みチェック | 車両勢力チェックON時 | TB301_HAISYA_JISSEKIに同一車両の配車済みレコードが存在する場合はエラー | [Source: KeyboardInvoiceRegistrationLogicImpl.java:347-349] |
| 16 | 計算済みチェック | 車両勢力チェックON時 | 配車実績に紐づく送り状が請求or下払計算済みの場合はエラー | [Source: KeyboardInvoiceRegistrationLogicImpl.java:354-358] |
| 17 | 号車マスタ自動登録 | 車両勢力チェックON時 | MTB222_GOSYAに未登録の場合は自動新規登録、論理削除済の場合は復活更新する | [Source: KeyboardInvoiceRegistrationLogicImpl.java:870-885] |
| 18 | 営業所スコープ | 全データ取得時 | セッションの営業所コード (sessionHelper.getSessionEigyoCd()) で全テーブルを絞り込む | [Source: KeyboardInvoiceRegistrationLogicImpl.java:256] |
| 19 | 操作ロック | サービス呼出中 | サービス呼び出し前に操作をロックし、応答後にロックを解除する | [Source: KeyboardInvoiceRegistrationAction.as:buttonRegistClick] |
| 20 | コピー対象フィールド | コピーボタン押下時 | 出荷日・納期日・荷主CD・品種CDの4項目のみコピーする | [Source: KeyboardInvoiceRegistrationHelper.as:copyToNextRecord] |

### 1.10 エラーメッセージ

| エラーID | メッセージ | 表示条件 | 種別 | 発生元 | 備考 |
| -------- | ---------- | -------- | ---- | ------ | ---- |
| ERR_KEYBOARD_001 | CROSCE01012: チェックされた送り状がありません | cntCheckOkurijo == 0 | Error | 画面側 | 1件もチェックされていない状態で登録ボタン押下時 |
| ERR_KEYBOARD_002 | JCMNE000011: {0}を入力してください | 配車日が未入力 | Error | 画面側 | CDateValidator。パラメータ:「配車日」 |
| ERR_KEYBOARD_003 | JCMNE000026: {0}の形式で入力してください | 配車日の日付形式不正 | Error | 画面側 | CDateValidator。パラメータ:「YYYYMMDD」 |
| ERR_KEYBOARD_004 | JCMNE000011: {0}を入力してください | 業者CDが未入力 | Error | 画面側 | CStringValidator。パラメータ:「業者CD」 |
| ERR_KEYBOARD_005 | JCMNE000011: {0}を入力してください | 号車Noが未入力 | Error | 画面側 | CStringValidator。パラメータ:「号車No」 |
| ERR_KEYBOARD_006 | JCMNE000011: {0}を入力してください | 運行回数が未入力 | Error | 画面側 | CNumberValidator。パラメータ:「運行回数」 |
| ERR_KEYBOARD_007 | JCMNE000011: {0}を入力してください | 出荷日が未入力 | Error | 画面側 | CDateValidator。パラメータ:「出荷日」 |
| ERR_KEYBOARD_008 | JCMNE000011: {0}を入力してください | 納期日が未入力 | Error | 画面側 | CDateValidator。パラメータ:「納期日」 |
| ERR_KEYBOARD_009 | JCMNE000011: {0}を入力してください | 荷主CDが未入力 | Error | 画面側 | CStringValidator。パラメータ:「荷主CD」 |
| ERR_KEYBOARD_010 | JCMNE000011: {0}を入力してください | 品種CDが未入力 | Error | 画面側 | CStringValidator。パラメータ:「品種」 |
| ERR_KEYBOARD_011 | JCMNE000011: {0}を入力してください | 積地CDが未入力 | Error | 画面側 | CStringValidator。パラメータ:「積地CD」 |
| ERR_KEYBOARD_012 | JCMNE000011: {0}を入力してください | 送り先CDが未入力 | Error | 画面側 | CStringValidator。パラメータ:「送り先CD」 |
| ERR_KEYBOARD_013 | JCMNE000011: {0}を入力してください | 個数が未入力 | Error | 画面側 | CNumberValidator。パラメータ:「個数」 |
| ERR_KEYBOARD_014 | 【配送業者マスタ未登録】[業者コード] | MTB221に業者CDが存在しない | Error | API側 | 配車情報エラーメッセージ欄に表示 |
| ERR_KEYBOARD_015 | 【配車済みエラー】[配車No:{N}]配車実績に既に同じ車両が配車済みで存在します | TB301に同一車両の配車済みレコードが存在 | Error | API側 | haisyaZumiFlg != 未配車 |
| ERR_KEYBOARD_016 | 【計算済みエラー】[配車No:{N}]既に同じ車両が計算済みで存在します | 紐づく送り状が計算済み | Error | API側 | seikyuCalcZumiFlg or haraiCalcZumiFlg = 計算済 |
| ERR_KEYBOARD_017 | 【必須項目エラー】[個数]のいずれかが未入力です | 個数が未入力（サーバー側） | Error | API側 | 送り状情報エラーメッセージ欄に表示 |
| ERR_KEYBOARD_018 | 【必須項目エラー】[重量]のいずれかが未入力です | 重量が未入力（サーバー側） | Error | API側 | 送り状情報エラーメッセージ欄に表示 |
| ERR_KEYBOARD_019 | 【登録済みエラー】[送り状No]は既に登録されております | TB103に同一送り状Noが存在 | Error | API側 | 手入力送り状No重複時 |
| ERR_KEYBOARD_020 | 【送り状NO.チェック】送り状Noのチェックデジットが不正です | okuNo先頭9桁 % 7 != 10桁目 | Error | API側 | DR7チェックデジット不一致 |
| ERR_KEYBOARD_021 | 【得意先マスタ未登録】[荷主コード&寄託者コード] | MTB215に荷主+寄託者の組み合わせが存在しない | Error | API側 | 送り状情報エラーメッセージ欄に表示 |
| ERR_KEYBOARD_022 | 【部材コントロールマスタ未登録】[請求品種コード] | MTB600に品種CDが存在しない（非TGCモード） | Error | API側 | 送り状情報エラーメッセージ欄に表示 |
| ERR_KEYBOARD_023 | 【運賃契約マスタ未登録】[請求品種コード] | MTB010_KEIYAKUに契約が存在しない（TGCモード） | Error | API側 | 特定品種(isEtcHinsyuCd)はスルー |
| ERR_KEYBOARD_024 | 【未入力】[送り先名称・送り先地区CD・送り先住所]のいずれかが未入力です | Z打ち時に3項目のいずれかが未入力 | Error | API側 | 送り先CD="Z"使用時の必須チェック |
| ERR_KEYBOARD_025 | 【得意先マスタ未登録】[送り先CD]がマスタに存在しません | MTB215に送り先CDが存在しない | Error | API側 | Z打ちでない場合のマスタ存在チェック |
| ERR_KEYBOARD_026 | 【必須項目エラー】[送り先CD]が未入力です | 送り先CDが空文字（サーバー側） | Error | API側 | 送り先CD未入力のサーバー側チェック |
| ERR_KEYBOARD_027 | JCMNE000002 | KeyboardInvoiceRegistrationException発生時 | Error | API側 | 取込エラー（STATUS_IMPORT_ERROR）またはシステムエラー（STATUS_SYSTEM_ERROR） |
| ERR_KEYBOARD_028 | JCMNI000010: 登録が完了しました | 登録成功時 | Info | 画面側 | CAlertで表示。正常完了メッセージ |

### 1.11 権限マトリクス

| ロール | 検索 | 登録 | 更新 | 削除 | CSV | 承認 |
| ------ | ---- | ---- | ---- | ---- | --- | ---- |
| 配送管理者 | - | ✓ | - | - | - | - |
| 営業所担当者 | - | ✓ | - | - | - | - |

> **注記**: 本画面は登録専用画面であり、検索・更新・削除・CSV出力機能は存在しない。権限制御の詳細はセッション情報及び `BaseAction.setOperationRestrict()` に依存するため、移行時に要確認事項とする。

### 1.12 テーブルアクセス

| Table | JP Name | C | R | U | D | DAO Class | 備考 |
| ----- | ------- | - | - | - | - | --------- | ---- |
| TB103_OKURIJO | 送り状テーブル | ✓ | ✓ | - | - | TB103OkurijoDao | 送り状本体の登録。重複チェック・計算済みチェックでも参照 |
| TB401_OKURIJO_FARE | 送り状運賃テーブル | ✓ | - | - | - | TB401OkurijoFareDao | 送り状運賃の登録。請求/下払の全運賃項目を初期値0で生成 |
| TB301_HAISYA_JISSEKI | 配車実績テーブル | ✓ | ✓ | ✓ | - | TB301HaisyaJissekiDao | 車両勢力チェックON時のみ。配車実績登録・配車済みチェック |
| MTB201_EIGYO | 営業所マスタ | - | ✓ | - | - | MTB201EigyoDao | 営業所情報・TGC運賃計算フラグ・下払品種設定フラグの取得 |
| MTB215_TOKUISAKI | 得意先マスタ | - | ✓ | - | - | MTB215TokuisakiDao | 荷主・送り先の存在チェック・情報補完。締日から勘定年月計算 |
| MTB216_NO_CONTROL | No管理マスタ | - | ✓ | ✓ | - | MTB216NoControlDao | 送り状Noの自動採番 |
| MTB221_HAISO_GYOSYA | 配送業者マスタ | - | ✓ | - | - | MTB221HaisoGyosyaDao | 業者CDの存在チェック。便区分の取得 |
| MTB222_GOSYA | 号車マスタ | ✓ | ✓ | ✓ | - | MTB222GosyaDao | 号車存在チェック・自動登録・論理削除復活 |
| MTB223_DRIVER | ドライバーマスタ | - | ✓ | - | - | MTB223DriverDao | ドライバーCD存在チェック・ドライバー名補完 |
| MTB224_SYASYU | 車種マスタ | - | ✓ | - | - | MTB224SyasyuDao | 指示車種コードの参照 |
| MTB232_OMS_CMN_MANAGE | OMS共通設定管理マスタ | - | ✓ | - | - | MTB232OmsCmnManageDao | 検収日区分（請求/下払）の取得 |
| MTB253_TUMITI | 積地マスタ | - | ✓ | - | - | MTB253TumitiDao | 積地情報の存在チェック・情報補完 |
| MTB264_JITYO_KBN | 地長区分マスタ | - | ✓ | - | - | MTB264JityoKbnDao | 地長区分の取得（配送区分決定用） |
| MTB600_BUZAI_CTL | 部材コントロールマスタ | - | ✓ | - | - | MTB600BuzaiCtlDao | 品種CDから請求品種CD・部材大分類CD取得 |
| MTB010_CODE_MGR | コードマスタ | - | ✓ | - | - | MTB010CodeMgrDao | 内税計算フラグ(CALC_HIGHWAY_PARKING)の取得 |
| MTB010_KEIYAKU | 運賃契約マスタ | - | ✓ | - | - | MTB010KeiyakuDao | TGCモード時の請求品種決定 |
| ZIPCODE_MASTER | 郵便番号マスタ | - | ✓ | - | - | ZipcodeMasterDao | JISコードから住所補正 |

### 1.13 SQL定義

#### SQL-001: 送り状No自動採番

- **Type**: SELECT + UPDATE (sequence取得)
- **Used by**: registInvoice (Section 1.7.2)

```sql
-- MTB216NoControlDao.getSequence
-- NO_CONTOROL_EIGYOCD_COMMON, NoControlKbn.送り状No
SELECT NEXT_NO
FROM   MTB216_NO_CONTROL
WHERE  EIGYO_CD     = :eigyoCdCommon
  AND  NO_CTRL_KBN  = :noCtrlKbn
FOR UPDATE;

UPDATE MTB216_NO_CONTROL
SET    NEXT_NO  = NEXT_NO + 1
WHERE  EIGYO_CD     = :eigyoCdCommon
  AND  NO_CTRL_KBN  = :noCtrlKbn;
```

#### SQL-002: 送り状No重複チェック

- **Type**: SELECT (COUNT)
- **Used by**: registInvoice (Section 1.7.2)

```sql
-- TB103OkurijoDao.getCountByEigyoCdAndOkuNo
SELECT COUNT(*)
FROM   TB103_OKURIJO
WHERE  EIGYO_CD = :eigyoCd
  AND  OKU_NO   = :okuNo
  AND  DEL_FLG  = :delFlg
```

#### SQL-003: 配送業者マスタ存在チェック

- **Type**: SELECT
- **Used by**: registInvoice (Section 1.7.2) - 車両勢力チェック

```sql
-- MTB221HaisoGyosyaDao.findByPrimaryKey
SELECT *
FROM   MTB221_HAISO_GYOSYA
WHERE  EIGYO_CD  = :eigyoCd
  AND  GYOSYA_CD = :gyosyaCd
  AND  DEL_FLG   = :delFlg
```

#### SQL-004: 配車実績検索

- **Type**: SELECT
- **Used by**: registInvoice (Section 1.7.2) - 車両勢力チェック

```sql
-- TB301HaisyaJissekiDao.findByCondiiontsOtherThanPrimaryKey
SELECT *
FROM   TB301_HAISYA_JISSEKI
WHERE  EIGYO_CD    = :eigyoCd
  AND  GYOSYA_CD   = :gyosyaCd
  AND  HAISYABI    = :haisyabi
  AND  GOSYA_NO    = :gosyaNo
  AND  UNKO_KAISU  = :unkoKaisu
  AND  DEL_FLG     = :delFlg
```

#### SQL-005: 得意先マスタ検索（荷主）

- **Type**: SELECT
- **Used by**: registInvoice (Section 1.7.2) - 荷主存在チェック

```sql
-- MTB215TokuisakiDao.findByPrimaryKey
SELECT *
FROM   MTB215_TOKUISAKI
WHERE  EIGYO_CD    = :eigyoCd
  AND  SYS_KBN     = :sysKbn    -- 荷主
  AND  NINU_CD     = :ninuCd
  AND  KITA_CD     = :kitaCd
  AND  DEL_FLG     = :delFlg
```

#### SQL-006: 部材コントロールマスタ検索

- **Type**: SELECT
- **Used by**: registInvoice (Section 1.7.2) - 請求品種決定（非TGC）

```sql
-- MTB600BuzaiCtlDao.findByHinsyuCd
SELECT *
FROM   MTB600_BUZAI_CTL
WHERE  EIGYO_CD   = :eigyoCd
  AND  HINSYU_CD  = :hinsyuCd
  AND  DEL_FLG    = :delFlg
```

#### SQL-007: 運賃契約マスタ検索（TGCモード）

- **Type**: SELECT
- **Used by**: registInvoice (Section 1.7.2) - 請求品種決定（TGC）

```sql
-- MTB010KeiyakuDao.selectForHinsyuNmAndBuzaiLrgBunri
SELECT *
FROM   MTB010_KEIYAKU
WHERE  BUZAI_LRG_BNRI_CD = :buzaiLrgBnriCd  -- 'ZZZZ'
  AND  EIGYO_CD           = :eigyoCd
  AND  SEIKYUSAKI_CD      = :seikyusakiCd    -- ninuCd+kitaCd or 'OTHER'
  AND  GYOSYA_CD          = :gyosyaCd        -- gyosyaCd or 'OTHER'
  AND  HINSYU_CD          = :hinsyuCd
  AND  DEL_FLG            = :delFlg
```

#### SQL-008: 送り状INSERT

- **Type**: INSERT
- **Used by**: registInvoice (Section 1.7.2)

```sql
-- TB103OkurijoDao.insert
INSERT INTO TB103_OKURIJO (
    EIGYO_CD, OKU_NO, SAGYOBI, NOKIBI, NINU_CD, KITA_CD,
    HINSYU_CD, TUMITI_CD, OKURISAKI_CD, OKURISAKI_NM,
    OKURISAKI_TIKU_CD, OKURISAKI_ADR, KOSU, JURYO,
    SEIKYU_FARE_GOKEI, HARAI_FARE_GOKEI, HAISO_KBN,
    OKU_ENT_KBN, DEL_FLG, ...
) VALUES (
    :eigyoCd, :okuNo, :sagyobi, :nokibi, :ninuCd, :kitaCd,
    :hinsyuCd, :tumitiCd, :okurisakiCd, :okurisakiNm,
    :okurisakiTikuCd, :okurisakiAdr, :kosu, :juryo,
    :seikyuFareGokei, :haraiFareGokei, :haisoKbn,
    'HAND', '0', ...
)
```

#### SQL-009: 送り状運賃INSERT

- **Type**: INSERT
- **Used by**: registInvoice (Section 1.7.2)

```sql
-- TB401OkurijoFareDao.insert
INSERT INTO TB401_OKURIJO_FARE (
    EIGYO_CD, OKU_NO, SEIKYU_CALC_NO, HARAI_CALC_NO,
    BNKT_MOTO_OKU_NO, SEIKYU_FARE_SYAJYO, SEIKYU_FARE_GOKEI,
    HARAI_FARE_SYAJYO, HARAI_FARE_GOKEI, SEIKYU_CALC_FLG,
    HARAI_CALC_ZUMI_FLG, ...
) VALUES (
    :eigyoCd, :okuNo, :okuNo, :okuNo,
    0, :seikyuFareSyajyo, :seikyuFareGokei,
    :haraiFareSyajyo, :haraiFareGokei, '0',
    '0', ...
)
```

#### SQL-010: 住所補正（JISコード）

- **Type**: SELECT
- **Used by**: outPutOkurisakiAdr (Section 1.7.3)

```sql
-- ZipcodeMasterDao (推定)
SELECT ADDRESS
FROM   ZIPCODE_MASTER
WHERE  ZIPCODE = :okuJisCd
```

### 1.14 実装ノート

- **Legacy Tech**: Adobe Flex 4 (MXML + ActionScript 3) + Java (Seasar2/S2Dao)
- **Target Tech**: React + TypeScript (フロントエンド), Spring Boot (バックエンド)
- **Expected行数**: 1回の登録で最大10件の送り状レコード。配車実績は1件
- **ページネーション**: なし（10件固定のフォーム入力画面）
- **既知の制約**:
  - 送り状入力レコードは10件固定でMXML上にハードコーディングされている（動的追加不可）
  - 各レコードのイベントハンドラ (FocusOut, Click) がAction.asに10件分個別定義されている
  - バリデータもValidator.mxmlに10件分個別定義されている
  - `textInputOkurisakiCd` のZ打ちチェック(`cheackOkurisakiCdInput`)は Helper 側で実装
  - 配車No入力欄は `editable="false"` `enabled="false"` で常時読取専用
  - F5/F6キーのハンドリングは `BaseView` の `onF5KeyDownProcess`/`onF6KeyDownProcess` をオーバーライドして実装
  - 2018/11/16 記事品名(kijiHinmei)フィールドが追加されている
  - 2020/02/03 納期日(nokibi)フィールドが追加されている
  - 2022/10/04 業者振り分け処理・配送区分自動決定・地区コード結合処理が追加されている
  - 2024/01/26 邸No.の補完処理が復活している
  - `SKIP_FARE_CALC_FLG` がコード内に存在するが、リリース時は `false` に設定する必要がある（FIXME注記あり）
  - `KeyboardInvoiceRegistrationException` は取込ステータス（0:取込中、1:取込済み、2:取込エラー、3:システムエラー）を持つ
- **移行ノート**:
  - 10件のハードコーディングされた送り状入力欄はReact側で配列ベースの動的レンダリングに置換する
  - 各レコード個別のイベントハンドラはインデックスパラメータを受け取る共通ハンドラに統合する
  - `RemotingService` (AMF) は REST API 呼び出しに置換する
  - `CTextInput` の `restrict` プロパティによる入力制限は HTML input の `pattern` 属性またはカスタムフックで実現する
  - `CDateValidator`/`CNumberValidator`/`CStringValidator` は React Hook Form + Zod スキーマに置換する
  - `CAlert.show()` は通知コンポーネント（Toast/Dialog）に置換する
  - ファンクションキー(F5/F6)のハンドリングは `useEffect` + `keydown` イベントリスナーで実装する
  - サーバーサイドの Seasar2/S2Dao は Spring Boot + MyBatis/JPA に移行する
  - `sessionHelper` のセッション管理は Spring Security に移行する
  - 号車割付処理 (`carDispatchHelper`) と運賃計算 (`fareCalc`) は既存の共通ロジックをそのまま移行する
  - Z打ち判定ロジック（送り先CDが全"Z"の場合の特殊処理）は React 側で明示的にUIモードを切り替える実装とする

### 1.15 未解決事項

- [ ] OQ-001: `helper.copyToNextRecord()` のコピー先決定ロジック詳細（次の未チェックレコードか、単純に次のレコードか） -- owner: BA
- [ ] OQ-002: `helper.cheackOkurisakiCdInput()` のZ打ち判定の具体的なロジック（"Z"のみか、"ZZ"等の複数Zパターンか、`TOKUISAKI_REGIST_ESCAPE_CAHR` プロパティの具体値） -- owner: BA
- [ ] OQ-003: `helper.getRegistInvoiceData()` で合計重量(juryoGokei)の計算タイミングと方法 -- owner: BA
- [ ] OQ-004: `outPutOkurisakiAdr` の具体的なSQL（郵便番号マスタのテーブル構造とJISコード→住所の変換ロジック） -- owner: BA
- [ ] OQ-005: `gyosyaClassificationHelper.getGyosya()` の業者振り分けアルゴリズム詳細 -- owner: BA
- [ ] OQ-006: `JigsUtil.getHaisoKbn()` の配送区分決定ロジック詳細（便区分+地長区分のマッピングルール） -- owner: BA
- [ ] OQ-007: 送り状入力件数を10件固定から可変にする要件があるか -- owner: 顧客
- [ ] OQ-008: `SKIP_FARE_CALC_FLG` のFIXME対応状況（本番環境で確実にfalseになっているか） -- owner: 開発チーム
- [ ] OQ-009: 権限制御の詳細仕様（`BaseAction.setOperationRestrict()` の具体的な制御内容、ロール別のアクセス制御） -- owner: BA
- [ ] OQ-010: エラーメッセージ表示領域(errMsgCarPower/errMsgOkurijoN)の表示方式詳細（複数エラーの表示方法、スクロール等） -- owner: BA
- [ ] OQ-011: `HinsyuUtil.isEtcHinsyuCd()` の「その他品種」に該当する品種CDの一覧 -- owner: BA
- [ ] OQ-012: 邸No.補完処理の復活(2024/01/26)の背景と、移行時に必要か -- owner: 顧客
