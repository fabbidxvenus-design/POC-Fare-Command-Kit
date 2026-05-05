# JIGS-TMS（住宅配送システム） 画面仕様書

## 表紙

- **システム名**: JIGS-TMS（住宅配送システム）
- **機能名**: 得意先マスタメンテナンス
- **画面ID**: JMst0400
- **年月日**: 2026-03-30
- **会社名**: Fabbi
- **作成者**: FARE (AI Reverse Engineering)
- **承認者**: {承認者名}

---

## 改訂履歴

| 版数 | 日付 | 関連機能 | 変更内容 | 変更者 | 備考 |
| ---- | ---- | -------- | -------- | ------ | ---- |
| 1.0 | 2026-03-30 | (-) | 新規作成 | FARE | Legacy: TokuisakiMasterView.mxml, TokuisakiMasterAction.as, TokuisakiMasterSearchValidator.mxml, TokuisakiMasterUpdateValidator.mxml, TokuisakiMasterLogicImpl.java |

---

## 画面一覧

1. [得意先マスタメンテナンス](#1-得意先マスタメンテナンス)

---

## 画面処理遷移図

```mermaid
flowchart LR
    Menu[メインメニュー] -->|マスタメニュー選択| Current[得意先マスタメンテナンス<br/>JMst0400]
    Current -->|検索| Current
    Current -->|新規登録/更新/削除| Current
    Current -->|住所検索| SubAddr[住所検索サブ画面<br/>SearchAddressView]
    Current -->|回収マスタ登録| SubKaisyu[回収品種マスタ<br/>KaisyuMasterView]
    Current -->|メール内容変更| SubMail[荷主メール送信登録<br/>TokuisakiChangeMailView]
    Current -->|TGCB新規登録| SubTgcb[寄託者締切情報入力<br/>TokuisakiMasterTgcbTargetSiteView]
    Current -->|CSV出力| CSV[CSVファイル]
    Current -->|メニューへ戻る| Menu
    SubAddr -->|閉じる| Current
    SubKaisyu -->|閉じる| Current
    SubMail -->|閉じる| Current
    SubTgcb -->|閉じる・再検索| Current

    style Current fill:#d1ecf1
    style Menu fill:#f8d7da
    style CSV fill:#fff3cd
    style SubAddr fill:#e8f5e9
    style SubKaisyu fill:#e8f5e9
    style SubMail fill:#e8f5e9
    style SubTgcb fill:#e8f5e9
```

**凡例**：
- **マスタメニュー選択**: メインメニューから得意先マスタメンテナンスを開く
- 本画面は検索・登録・更新・削除を完結するマスタメンテナンス画面である
- 住所検索・回収マスタ登録・メール内容変更・寄託者締切情報入力はサブ画面としてポップアップ表示する

---

## 1. 得意先マスタメンテナンス

### 1.1 画面概要

- **画面ID**: JMst0400
- **画面名**: 得意先マスタメンテナンス (TokuisakiMaster)
- **画面種別**: マスタメンテナンス
- **目的**: 得意先（荷主/寄託者/業者）の基本情報（名称、住所、連絡先、締切日、SMS設定、メール送信先、回収業務設定等）の登録・参照・更新・削除を行い、配送業務の基礎マスタデータを維持管理する
- **利用者**: 配送管理者、営業所管理者
- **関連DTO**: `TokuisakiMasterDto` (extends `BaseDto`)
- **関連テーブル**: MTB215_TOKUISAKI, MTB010_CODE_MGR, MTB201_EIGYO, MTB244_TORIHIKISAKI, MTB232_OMS_CMN_MANAGE, MTB105_USER, MTB106_USER_TENPO, MTB217_BUZAI
- **サービス名**: `tokuisakiMasterService`

| Legacy Source | Language | LOC | Notes |
|--------------|----------|-----|-------|
| TokuisakiMasterView.mxml | MXML (Flex) | ~690 | 画面レイアウト定義 |
| TokuisakiMasterAction.as | ActionScript 3 | 688 | イベントハンドラ・サービス呼出 |
| TokuisakiMasterHelper.as | ActionScript 3 | ~600 | データバインディング・振る舞い制御 |
| TokuisakiMasterSearchValidator.mxml | MXML (Flex) | 36 | 検索バリデーション定義 |
| TokuisakiMasterUpdateValidator.mxml | MXML (Flex) | 63 | 更新バリデーション定義 |
| TokuisakiMasterLogicImpl.java | Java | ~690 | サーバーサイドビジネスロジック |
| TokuisakiMasterDto.java | Java | 118 | データ転送オブジェクト |
| TokuisakiMasterService.java | Java | 93 | サービスファサード |

### 1.2 画面遷移

- **前の画面**: メインメニュー（マスタメニュー）
- **次の画面**:
  - 新規登録 → 自画面（登録完了後、一覧再取得）
  - 更新 → 自画面（更新完了後、一覧再取得）
  - 削除 → 自画面（削除完了後、一覧再取得）
  - 住所検索 → SearchAddressView（ポップアップ、閉じると住所情報を親画面へ反映）
  - 回収マスタ登録 → KaisyuMasterView（ポップアップ、荷主区分かつ既存データ選択時のみ活性）
  - メール内容変更 → TokuisakiChangeMailView（ポップアップ、メール送信区分選択時のみ活性）
  - 寄託者締切情報入力 → TokuisakiMasterTgcbTargetSiteView（ポップアップ、TGCB対象拠点かつ荷主区分の新規登録時のみ表示）
  - CSV → CSVファイルダウンロード（画面遷移なし）
  - クリア → 自画面（初期状態に戻す）

### 1.3 画面レイアウト

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│ 得意先マスタメンテナンス (JMst0400)                                                │
├──────────────────────────────────────────────────────────────────────────────────┤
│ ▼ 検索パネル (CHidePanel: 折りたたみ可能)                                          │
│ ┌──────────────┬──────────────────┬───────────────────────┬─────────────┬──────┐ │
│ │ 荷主/業者     │ 荷主CD           │ 寄託者CD              │ 業者名       │メール│ │
│ │ [DropDown    │ [MultiSelector   │ [MultiSelector        │ [TextInput  │送信先│ │
│ │  comboBoxKubun│  multiSelector   │  multiSelectorKitaku  │  textInput  │情報  │ │
│ │  W:100]       │  NinusiCd        │  Cd W:400 H:100       │  SearchNm   │設定  │ │
│ │               │  W:250 H:100]    │  formatItem1=kitaCd   │  W:230]     │[Combo│ │
│ │               │                  │  formatItem2=名]       │             │ Box] │ │
│ └──────────────┴──────────────────┴───────────────────────┴─────────────┴──────┘ │
│                                                            [クリア] [検索]        │
├──────────────────────────────────────────────────────────────────────────────────┤
│ ┌──────────────────────────────────────────┬────────────────────────────────┐     │
│ │ 得意先一覧グリッド (80%)                  │ 編集フォーム (ScrollBox)         │     │
│ │ ┌──────┬──────┬──────┬────┬────┬──┐      │ ┌────────────────────────────┐  │     │
│ │ │荷主CD│寄託CD│得意先名│郵便│地区│..│      │ │*区分      [DropDown W:100] │  │     │
│ │ ├──────┼──────┼──────┼────┼────┼──┤      │ │*荷主CD    [Text W:60]      │  │     │
│ │ │ (行データ)                       │      │ │*寄託者CD  [Text W:80]      │  │     │
│ │ │                                  │      │ │ 得意先名  [Text W:280]     │  │     │
│ │ │                                  │      │ │ 得意先カナ[Text W:280]     │  │     │
│ │ │                                  │      │ │ 得意先名略称[Text W:280]   │  │     │
│ │ │  (ソート可・列D&D・右クリック可)   │      │ │ 郵便番号  [Text W:50]      │  │     │
│ │ │                                  │      │ │ 地区コード[Text W:50]      │  │     │
│ │ │                                  │      │ │              [住所検索]     │  │     │
│ │ │                                  │      │ │ 住所      [Text W:280]     │  │     │
│ │ │                                  │      │ │ 電話番号  [Text W:100]     │  │     │
│ │ │                                  │      │ │ FAX       [Text W:100]     │  │     │
│ │ │                                  │      │ │*共通CD1   [Text W:100]     │  │     │
│ │ │                                  │      │ │ 共通CD2   [Text W:100]     │  │     │
│ │ │                                  │      │ │ 店間後送り状運賃引継ぎ       │  │     │
│ │ │                                  │      │ │   (○)無し (○)有り          │  │     │
│ │ │                                  │      │ │ 締切日1,2,3 [50][50][50]   │  │     │
│ │ │                                  │      │ │ SMS送信タイトル[Text W:280] │  │     │
│ │ │                                  │      │ │ SMS送信記載電話番号区分      │  │     │
│ │ │                                  │      │ │   (○)無し (○)ドライバー    │  │     │
│ │ │                                  │      │ │   (○)得意先のSMS掲載電話番号│  │     │
│ │ │                                  │      │ │ SMS掲載電話番号[Text W:150] │  │     │
│ │ │                                  │      │ │ 回収業務  (○)無し (○)有り  │  │     │
│ │ │                                  │      │ │         [回収マスタ登録]     │  │     │
│ │ │                                  │      │ │ 持戻送り状作成               │  │     │
│ │ │                                  │      │ │   (○)しない (○)する        │  │     │
│ │ │                                  │      │ │ 持戻自動配車                 │  │     │
│ │ │                                  │      │ │   (○)しない (○)する        │  │     │
│ │ │                                  │      │ │▼メール送信先情報設定(折畳可) │  │     │
│ │ │                                  │      │ │ メール送信区分[Combo W:200] │  │     │
│ │ │                                  │      │ │         [メール内容変更]     │  │     │
│ │ │                                  │      │ │ 荷主担当者1~10               │  │     │
│ │ │                                  │      │ │   担当者名[Text W:280]      │  │     │
│ │ │                                  │      │ │   メール  [Text W:280]      │  │     │
│ │ │                                  │      │ │ パスワード[Text W:280]      │  │     │
│ │ └──────────────────────────────────┘      │ └────────────────────────────┘  │     │
│ └──────────────────────────────────────────┴────────────────────────────────┘     │
├──────────────────────────────────────────────────────────────────────────────────┤
│ [新規登録] [更新] [削除] [CSV]                                                    │
└──────────────────────────────────────────────────────────────────────────────────┘
```

- **レイアウト画像**: {画像を添付}

**ボタン定義**:

| ボタン名 | ボタンID | 配置 | 活性/非活性 | 画面遷移 | 備考 |
| -------- | -------- | ---- | ----------- | -------- | ---- |
| クリア | buttonClear | 検索パネル内 | 常に活性 | 自画面 | 検索条件・入力フォーム・グリッドをクリアし初期状態に戻す |
| 検索 | buttonSearch | 検索パネル内 | 常に活性 | 自画面 | 検索バリデーション後、条件に合致する得意先一覧を取得・表示 |
| 住所検索 | buttonSearchAddress | 編集フォーム内 | 常に活性 | SearchAddressViewポップアップ | 郵便番号・地区コード・住所を連携してサブ画面を開く |
| 回収マスタ登録 | buttonCollect | 編集フォーム内 | 条件付き活性 | KaisyuMasterViewポップアップ | 荷主区分選択かつグリッドから選択済み（荷主CD・寄託者CDが更新前と一致）の場合のみ活性。初期非活性 |
| メール内容変更 | btnMailText | 編集フォーム内 | 条件付き活性 | TokuisakiChangeMailViewポップアップ | メール送信区分選択時かつ入力チェックOK時のみ活性。初期非活性 |
| 新規登録 | buttonRegister | フッターボタンバー | 常に活性 | 自画面 | 更新バリデーション後、得意先データを新規登録。TGCB対象拠点かつ荷主区分の場合は寄託者締切情報入力サブ画面を表示 |
| 更新 | buttonUpdate | フッターボタンバー | 条件付き活性 | 自画面 | グリッド行選択時に活性。更新バリデーション後、得意先データを更新 |
| 削除 | buttonDelete | フッターボタンバー | 条件付き活性 | 自画面 | グリッド行選択時に活性。更新バリデーション後、得意先データを論理削除 |
| CSV | buttonCsv | フッターボタンバー | 条件付き活性 | CSVダウンロード | 検索実行後に活性。グリッド表示データをCSVファイルとしてダウンロード |

### 1.4 表示項目

#### 1.4.1 検索条件エリア

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 荷主/業者 | comboBoxKubun | DropDownList | String | I | O | ドロップダウン | - | CDropDownListValidator: 未選択エラー JCMNE000012 | cdNm | MTB010_CODE_MGR (ITEM_CD=得意先マスタ区分) | 荷主/業者の切り替え。変更時に荷主CDセレクタ・寄託者CDセレクタをフィルタリング |
| 2 | 荷主CD | multiSelectorNinusiCd | CMultiSelector | List | I | - | 複数選択リスト W:250 H:100 | - | - | ninuCd | MTB215_TOKUISAKI | 区分選択に連動。荷主:systemKbn=N、業者:systemKbn=O+ninuCd=XE |
| 3 | 寄託者CD | multiSelectorKitakuCd | CMultiSelector | List | I | - | 複数選択リスト W:400 H:100 | - | - | kitaCd + tokuisakiNmKj | MTB215_TOKUISAKI | 荷主CDセレクタ選択に連動してフィルタリング |
| 4 | 業者名 | textInputSearchNm | TextInput | String | I | - | テキスト W:230 | - | - | - | - | 部分一致検索用 |
| 5 | メール送信先情報設定 | frontSystemList | CAutoCompleteComboBox | CodeMgrModel | I | - | コンボボックス W:200 | - | - | cdNm | MTB010_CODE_MGR (ITEM_CD=フロントシステム) | 検索条件として使用 |

#### 1.4.2 一覧グリッド (CAdvancedDataGrid)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 荷主CD | - | GridColumn | String | O | - | W:80 | - | - | ninuCd | MTB215_TOKUISAKI.NINU_CD | React DOM headerName |
| 2 | 寄託者CD | - | GridColumn | String | O | - | W:100 | - | - | kitaCd | MTB215_TOKUISAKI.KITA_CD | React DOM headerName |
| 3 | 得意先名 | - | GridColumn | String | O | - | W:200 | - | - | tokuisakiNm | MTB215_TOKUISAKI.TOKUISAKI_NM_KJ | React DOM headerName |
| 4 | 得意先カナ | - | GridColumn | String | O | - | W:170 | - | - | tokuisakiNmKn | MTB215_TOKUISAKI.TOKUISAKI_NM_KN | React DOM headerName |
| 5 | 得意先略称 | - | GridColumn | String | O | - | W:120 | - | - | tokuisakiRk | MTB215_TOKUISAKI.TOKUISAKI_RK | React DOM headerName |
| 6 | 郵便番号 | - | GridColumn | String | O | - | W:90 | - | - | yubinNo | MTB215_TOKUISAKI.TOKUISAKI_ZIP_CD | React DOM headerName |
| 7 | 地区CD | - | GridColumn | String | O | - | W:80 | - | - | chikuCd | MTB215_TOKUISAKI.TOKUISAKI_TIKU_CD01+02 | React DOM headerName |
| 8 | 住所 | - | GridColumn | String | O | - | W:250 | - | - | jusho | MTB215_TOKUISAKI.TOKUISAKI_ADR01_KJ+02 | React DOM headerName |
| 9 | 電話番号 | - | GridColumn | String | O | - | W:130 | - | - | tel | MTB215_TOKUISAKI.TOKUISAKI_TEL | React DOM headerName |
| 10 | FAX | - | GridColumn | String | O | - | W:130 | - | - | fax | MTB215_TOKUISAKI.TOKUISAKI_FAX | React DOM headerName |
| 11 | 共通コード01 | - | GridColumn | String | O | - | W:100 | - | - | kyotsuCd01 | MTB215_TOKUISAKI.KITA_COMMON_CD01 | React DOM headerName |
| 12 | 共通コード02 | - | GridColumn | String | O | - | W:100 | - | - | kyotsuCd02 | MTB215_TOKUISAKI.KITA_COMMON_CD02 | React DOM headerName |
| 13 | 締切日1 | - | GridColumn | Number | O | - | W:70 | - | - | shimekiri1 | MTB215_TOKUISAKI.KITA_SIMEBI01 | React DOM headerName |
| 14 | 締切日2 | - | GridColumn | Number | O | - | W:70 | - | - | shimekiri2 | MTB215_TOKUISAKI.KITA_SIMEBI02 | React DOM headerName |
| 15 | 締切日3 | - | GridColumn | Number | O | - | W:70 | - | - | shimekiri3 | MTB215_TOKUISAKI.KITA_SIMEBI03 | React DOM headerName |
| 16 | 寄託者締切日1 | - | GridColumn | Number | O | - | W:80 | - | - | kitaSimebi01 | MTB215_TOKUISAKI.KITA_SIMEBI01 | React DOM headerName |
| 17 | 寄託者締切日2 | - | GridColumn | Number | O | - | W:80 | - | - | kitaSimebi02 | MTB215_TOKUISAKI.KITA_SIMEBI02 | React DOM headerName |
| 18 | 寄託者締切日3 | - | GridColumn | Number | O | - | W:80 | - | - | kitaSimebi03 | MTB215_TOKUISAKI.KITA_SIMEBI03 | React DOM headerName |
| 19 | 寄託者締切区分1 | - | GridColumn | String | O | - | W:80 | - | - | kitaSimeKbn01 | MTB010_CODE_MGR (寄託者締切区分) | React DOM headerName |
| 20 | 寄託者締切区分2 | - | GridColumn | String | O | - | W:80 | - | - | kitaSimeKbn02 | MTB010_CODE_MGR (寄託者締切区分) | React DOM headerName |
| 21 | 寄託者締切区分3 | - | GridColumn | String | O | - | W:80 | - | - | kitaSimeKbn03 | MTB010_CODE_MGR (寄託者締切区分) | React DOM headerName |
| 22 | 初回勘定年月 | - | GridColumn | String | O | - | W:100 | - | - | kanjyoYm | MTB215_TOKUISAKI.KANJYO_YM | React DOM headerName |
| 23 | SMS送信タイトル | - | GridColumn | String | O | - | W:150 | - | - | smsSendTitle | MTB215_TOKUISAKI.SMS_SEND_TITLE | React DOM headerName |
| 24 | SMS掲載電話番号 | - | GridColumn | String | O | - | W:130 | - | - | smsSendTel | MTB215_TOKUISAKI.SMS_SEND_TEL | React DOM headerName |
| 25 | 運賃引継ぎ | - | GridColumn | String | O | - | W:100 | - | - | sendDataFareSetFlgNm | MTB215_TOKUISAKI (名称変換) | React DOM headerName |
| 26 | フロントシステム | - | GridColumn | String | O | - | W:130 | - | - | frontSystem | MTB010_CODE_MGR (フロントシステム名称) | React DOM headerName |
| 27 | 寄託者締切区分 | - | GridColumn | String | O | - | W:120 | - | - | kitaSimeKbn | MTB010_CODE_MGR (寄託者締切区分) | React DOM headerName |
| 28 | 区分 | - | GridColumn | String | O | - | W:60 | - | - | kbn | MTB010_CODE_MGR (得意先マスタ区分) | React DOM headerName |

#### 1.4.3 編集フォーム

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 荷主CD | textInputNinuCd | TextInput | String | I | O | 基本情報タブ: テキスト W:60 | 4 | CStringValidator: 必須 JCMNE000011, 半角英数カナのみ | ninuCd | MTB215_TOKUISAKI.NINU_CD | 変更時に回収マスタ登録ボタンの活性制御 |
| 2 | 寄託者CD | textInputKitaCd | TextInput | String | I | O | 基本情報タブ: テキスト W:80 | 6 | CByteArrayValidator: 必須 JCMNE000011, 半角英数カナのみ | kitaCd | MTB215_TOKUISAKI.KITA_CD | 変更時に回収マスタ登録ボタンの活性制御 |
| 3 | 得意先名 | textInputKitaNm | TextInput | String | I | - | 基本情報タブ: テキスト W:280, IME:ひらがな | 30 | CByteArrayValidator: maxByteLength=60 超過エラー JCMNE000015 | tokuisakiNmKj | MTB215_TOKUISAKI.TOKUISAKI_NM_KJ | 画面label[title]=得意先名 |
| 4 | 郵便番号 | textInputZipCd | TextInput | String | I | - | 基本情報タブ: テキスト W:50 + 住所検索ボタン | 7 | 半角数字のみ | tokuisakiZipCd | MTB215_TOKUISAKI.TOKUISAKI_ZIP_CD | |
| 5 | 地区コード | textInputTikuCd | TextInput | String | I | - | 基本情報タブ: テキスト W:50, textAlign:right | 5 | CRegExpValidator: ^[0-9]{5}$ 形式エラー JCMNE000019 半角数字のみ | tokuisakiTikuCdConcat | MTB215_TOKUISAKI.TOKUISAKI_TIKU_CD01+02 | 画面上は5桁連結表示、更新時に先頭2桁=CD01, 残り3桁=CD02に分割 |
| 6 | 住所 | textInputAdr | TextInput | String | I | - | 基本情報タブ: テキスト W:280 | 45 | CByteArrayValidator: maxByteLength=90 超過エラー JCMNE000015 | tokuisakiAdrKjConcat | MTB215_TOKUISAKI.TOKUISAKI_ADR01_KJ+02 | サーバー側で30byte区切りでADR01/ADR02に分割保存 |
| 7 | 電話番号 | textInputTel | TextInput | String | I | - | 基本情報タブ: テキスト W:100 | 20 | CPhoneNumberValidator: 形式エラー JCMNE000019 半角数字+ハイフン | tokuisakiTel | MTB215_TOKUISAKI.TOKUISAKI_TEL | |
| 8 | FAX | textInputFax | TextInput | String | I | - | 基本情報タブ: テキスト W:100 | 20 | CPhoneNumberValidator: 形式エラー JCMNE000019 半角数字+ハイフン | tokuisakiFax | MTB215_TOKUISAKI.TOKUISAKI_FAX | |
| 9 | 共通コード1 | textInputKitaCommonCd01 | TextInput | String | I | O | 基本情報タブ: テキスト W:100 | 8 | 半角英数のみ。サーバー側: MTB244_TORIHIKISAKIに未登録ならエラー（営業所マスタのcommonCdがNULLでない場合のみ） | kitaCommonCd01 | MTB215_TOKUISAKI.KITA_COMMON_CD01 | 画面label[title]=共通コード1 |
| 10 | 共通コード2 | textInputKitaCommonCd02 | TextInput | String | I | - | 基本情報タブ: テキスト W:100 | 8 | 半角英数のみ | kitaCommonCd02 | MTB215_TOKUISAKI.KITA_COMMON_CD02 | 画面label[title]=共通コード2 |
| 11 | 締切日1 | textInputKitaSimebi01 | TextInput | String | I | - | 基本情報タブ: テキスト W:50, textAlign:right | 2 | 半角数字のみ | kitaSimebi01 | MTB215_TOKUISAKI.KITA_SIMEBI01 | |
| 12 | 締切日2 | textInputKitaSimebi02 | TextInput | String | I | - | 基本情報タブ: テキスト W:50, textAlign:right | 2 | 半角数字のみ | kitaSimebi02 | MTB215_TOKUISAKI.KITA_SIMEBI02 | |
| 13 | 締切日3 | textInputKitaSimebi03 | TextInput | String | I | - | 基本情報タブ: テキスト W:50, textAlign:right | 2 | 半角数字のみ | kitaSimebi03 | MTB215_TOKUISAKI.KITA_SIMEBI03 | |
| 14 | 寄託者締切区分 | kitaSimeKbn | Select | CodeMgrModel | I | - | OMS設定タブ: コンボボックス | - | - | kitaSimeKbn | MTB010_CODE_MGR (寄託者締切区分) | 画面label[title]=寄託者締切区分 |
| 15 | 寄託者締切日 | kitaSimebi | Select | CodeMgrModel | I | - | OMS設定タブ: コンボボックス | - | - | kitaSimebi | MTB010_CODE_MGR (寄託者締切日) | 画面label[title]=寄託者締切日 |
| 16 | フロントシステム | frontSystem | Select | CodeMgrModel | I | - | ユーザー設定タブ: コンボボックス | - | - | frontSystemNm | MTB010_CODE_MGR (フロントシステム) | 画面label[title]=フロントシステム |
| 17 | 担当者名01 | textInputTantoNm01 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 25 | - | tantoNm01 | MTB215_TOKUISAKI.TANTO_NM01 | |
| 18 | メールアドレス01 | textInputTantoMailaddress01 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 256 | 半角英数のみ | tantoMailaddress01 | MTB215_TOKUISAKI.TANTO_MAILADDRESS01 | |
| 19 | 担当者名02 | textInputTantoNm02 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 25 | - | tantoNm02 | MTB215_TOKUISAKI.TANTO_NM02 | |
| 20 | メールアドレス02 | textInputTantoMailaddress02 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 256 | 半角英数のみ | tantoMailaddress02 | MTB215_TOKUISAKI.TANTO_MAILADDRESS02 | |
| 21 | 担当者名03 | textInputTantoNm03 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 25 | - | tantoNm03 | MTB215_TOKUISAKI.TANTO_NM03 | |
| 22 | メールアドレス03 | textInputTantoMailaddress03 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 256 | 半角英数のみ | tantoMailaddress03 | MTB215_TOKUISAKI.TANTO_MAILADDRESS03 | |
| 23 | 担当者名04 | textInputTantoNm04 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 25 | - | tantoNm04 | MTB215_TOKUISAKI.TANTO_NM04 | |
| 24 | メールアドレス04 | textInputTantoMailaddress04 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 256 | 半角英数のみ | tantoMailaddress04 | MTB215_TOKUISAKI.TANTO_MAILADDRESS04 | |
| 25 | 担当者名05 | textInputTantoNm05 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 25 | - | tantoNm05 | MTB215_TOKUISAKI.TANTO_NM05 | |
| 26 | メールアドレス05 | textInputTantoMailaddress05 | TextInput | String | I | - | ユーザー設定タブ: テキスト W:280 | 256 | 半角英数のみ | tantoMailaddress05 | MTB215_TOKUISAKI.TANTO_MAILADDRESS05 | |
| 27 | 回収品種マスタ | buttonCollect | Button | - | I | - | 部材設定タブ: ボタン | - | - | - | MTB217_BUZAI | 回収品種マスタサブ画面を開く |

### 1.5 機能概要

#### 1.5.1 機能一覧

1. **初期表示**: 画面ロード時にマスタ区分リスト・荷主CDリスト・寄託者CDリスト・フロントシステムリスト・TGCB対象拠点フラグ等の初期データを取得
2. **検索**: 区分・荷主CD・寄託者CD・業者名・メール送信先情報設定の条件で得意先一覧を取得
3. **新規登録**: 入力フォームの内容でMTB215_TOKUISAKIにデータを新規登録。荷主区分の場合はMTB232_OMS_CMN_MANAGEも連動登録。フロントシステム=01の場合はMTB105_USER/MTB106_USER_TENPOも登録
4. **更新**: 選択行のデータを入力フォームの内容で更新。荷主CD/寄託者CD変更時はOMS共通管理マスタ・部材マスタも連動更新
5. **削除**: 選択行のデータを論理削除（DEL_FLG=1）。連動してMTB105_USER/MTB106_USER_TENPO/MTB217_BUZAI/MTB232_OMS_CMN_MANAGEも削除
6. **CSV出力**: グリッド表示データをCSVファイルとしてダウンロード
7. **クリア**: 検索条件・入力フォーム・グリッドをクリアし初期状態に戻す
8. **住所検索**: 郵便番号・地区コード・住所をサブ画面に連携して住所検索を行い、結果を反映
9. **回収マスタ登録**: 荷主CD・寄託者CDをサブ画面に連携して回収品種マスタを登録
10. **メール内容変更**: 荷主情報をサブ画面に連携してメール送信内容を変更
11. **寄託者締切情報入力**: TGCB対象拠点での新規登録時に締切区分・日数を入力するサブ画面を表示

#### 1.5.2 機能詳細

1. **初期表示**: サービス`getInitData`を呼び出し、区分ドロップダウン・荷主CDセレクタ・寄託者CDセレクタ・フロントシステムリストを設定。TGCB対象拠点の場合は締切日入力欄を非表示。更新・削除・CSV・回収マスタ登録・メール内容変更ボタンは初期非活性
2. **検索**: 検索バリデーション（区分の選択必須）実行後、選択された荷主CD配列・寄託者CD配列・区分・業者名・フロントシステムを条件にサービス`doSearch`を呼び出し。結果0件の場合はアラートJCMNI000009表示
3. **新規登録**: 更新バリデーション実行後、入力フォームからTokuisakiModelを構築。TGCB対象拠点かつ荷主区分の場合はサブ画面をポップアップ。それ以外はサービス`doInsert`を直接呼出。登録成功時はアラートJCMNI000010表示、フォームクリア後再検索
4. **更新**: 更新バリデーション実行後、サービス`doUpdate`呼出。更新成功時はアラートJCMNI000012表示、フォームクリア後再検索
5. **削除**: 更新バリデーション実行後、サービス`doDelete`呼出。削除成功時はアラートJCMNI000011表示、フォームクリア後再検索

### 1.6 イベント一覧

| No. | イベント | 画面遷移 | 振る舞い | サービス呼出 | 処理名称 | チェック有無 |
| --- | -------- | -------- | -------- | ------------ | -------- | ------------ |
| 1 | onAssembleComplete | x | 初期化処理 | 有り | getInitData | 無し |
| 2 | buttonSearchClick | x | 検索処理 | 有り | doSearch | 有り (検索バリデーション) |
| 3 | buttonRegisterClick | △ | 新規登録処理 | 有り | doInsert | 有り (更新バリデーション) |
| 4 | buttonUpdateClick | x | 更新処理 | 有り | doUpdate | 有り (更新バリデーション) |
| 5 | buttonDeleteClick | x | 削除処理 | 有り | doDelete | 有り (更新バリデーション) |
| 6 | buttonCsvClick | x | CSV出力 | 無し | - | 無し |
| 7 | buttonClearClick | x | クリア処理 | 無し | - | 無し |
| 8 | dataGridChange | x | グリッド行選択時入力フォーム反映 | 無し | - | 無し |
| 9 | buttonSearchAddressClick | ○ | 住所検索サブ画面表示 | 無し | - | 無し |
| 10 | buttonCollectClick | ○ | 回収マスタ登録サブ画面表示 | 無し | - | 無し |
| 11 | btnMailTextClick | ○ | メール内容変更サブ画面表示 | 無し | - | 有り (入力チェック) |
| 12 | comboBoxKubunChange | x | 検索区分変更 | 無し | - | 無し |
| 13 | comboBoxSelectKubunChange | x | 編集区分変更 | 無し | - | 無し |
| 14 | multiSelectorNinusiCdChange | x | 荷主CD選択変更 | 無し | - | 無し |
| 15 | textInputNinuCdChange | x | 荷主CD入力変更 | 無し | - | 無し |
| 16 | textInputKitaCdChange | x | 寄託者CD入力変更 | 無し | - | 無し |
| 17 | frontsystem2Change | x | メール送信区分変更 | 無し | - | 無し |
| 18 | hidePanelSearchDoubleClick | x | 検索パネル折りたたみ/展開 | 無し | - | 無し |
| 19 | hidePanelFrontSystemDoubleClick | x | メール送信先情報パネル折りたたみ/展開 | 無し | - | 無し |

### 1.7 振る舞い定義

#### 1.7.1 初期表示 (onAssembleComplete)

**Scenario**:
- **Given**: 画面が初めてロードされた
- **When**: AssembleCompleteイベント発火
- **Then**: マスタデータが取得され、各コンポーネントが初期化される

**処理フロー**:

```mermaid
flowchart TD
    Start([画面ロード]) --> Init[initView: グリッド初期化]
    Init --> Validator[バリデータインスタンス生成<br/>Search/Update]
    Validator --> HidePanel[メール送信先情報パネル折りたたみ]
    HidePanel --> Lock[操作ロック]
    Lock --> Call[service.getInitData呼出]
    Call --> Success{成功?}
    Success -->|成功| SetData[setInitResponse:<br/>区分リスト設定<br/>荷主CDリスト設定<br/>寄託者CDリスト設定<br/>フロントシステム設定<br/>TGCB判定<br/>ボタン初期活性制御]
    SetData --> Focus[initFocus: フォーカス設定]
    Success -->|失敗| Error[サーバーエラー表示]
    Focus --> End([完了])
    Error --> End

    style Start fill:#e1f5ff
    style Error fill:#ffe1e1
    style End fill:#e1ffe1
```

**処理の流れ**:
1. ビュー初期化（initView）
2. 検索バリデータ・更新バリデータのインスタンスを生成
3. メール送信先情報設定パネルを折りたたみ
4. ユーザー操作をロック
5. `tokuisakiMasterService.getInitData`を呼出
6. 成功時: 区分リスト、荷主CDリスト（荷主/業者）、寄託者CDリスト、TGCB対象拠点フラグ、寄託者締切区分リスト、フロントシステムリストを設定。回収マスタ登録/更新/削除/CSV/メール内容変更ボタンを非活性化。TGCB対象拠点の場合は締切日1,2,3を非表示
7. フォーカス設定

#### 1.7.2 検索 (buttonSearchClick)

**Scenario**:
- **Given**: 検索条件が入力されている
- **When**: 検索ボタンがクリックされた
- **Then**: 条件に合致する得意先一覧がグリッドに表示される

**処理フロー**:

```mermaid
flowchart TD
    Start([検索ボタンクリック]) --> Validate{検索バリデーション}
    Validate -->|NG| ShowError[エラー表示<br/>エラー項目にフォーカス]
    Validate -->|OK| Lock[操作ロック]
    Lock --> Call[service.doSearch呼出<br/>荷主CD配列/寄託者CD配列<br/>区分/業者名/フロントシステム]
    Call --> Success{成功?}
    Success -->|成功| SetGrid[グリッドにデータ設定<br/>更新/削除/CSVボタン活性化]
    Success -->|失敗| Error[サーバーエラー表示]
    SetGrid --> End([完了])
    ShowError --> End
    Error --> End

    style Start fill:#e1f5ff
    style ShowError fill:#ffe1e1
    style Error fill:#ffe1e1
    style End fill:#e1ffe1
```

**処理の流れ**:
1. 検索バリデーション実行（区分の選択必須チェック）
2. NG: エラーメッセージ表示、エラー項目にフォーカス移動
3. OK: ユーザー操作をロック
4. 荷主CDリスト・寄託者CDリスト・区分（荷主/業者→systemKbn=N/O変換）・業者名（部分一致）・フロントシステムを検索条件としてサービスを呼出
5. サーバー側: 営業所コード＋systemKbn＋荷主CD配列＋寄託者CD配列＋業者名＋フロントシステムでMTB215_TOKUISAKI検索。寄託者締切区分はMTB010_CODE_MGRから名称変換して結合
6. 結果0件: アラートJCMNI000009表示
7. 結果あり: グリッドにデータ設定、更新/削除/CSVボタン活性化

#### 1.7.3 新規登録 (buttonRegisterClick)

**Scenario**:
- **Given**: 入力フォームに新規データが入力されている
- **When**: 新規登録ボタンがクリックされた
- **Then**: 得意先データが登録され、一覧が再表示される

**処理フロー**:

```mermaid
flowchart TD
    Start([新規登録ボタンクリック]) --> Validate{更新バリデーション}
    Validate -->|NG| ShowError[エラー表示<br/>エラー項目にフォーカス]
    Validate -->|OK| GetDto[入力内容をDTO構築]
    GetDto --> TgcbCheck{TGCB対象拠点<br/>かつ荷主区分?}
    TgcbCheck -->|Yes| SubWindow[寄託者締切情報入力<br/>サブ画面ポップアップ]
    SubWindow --> SubClose[サブ画面クローズ時<br/>→再検索]
    TgcbCheck -->|No| Lock[操作ロック]
    Lock --> Call[service.doInsert呼出]
    Call --> Success{成功?}
    Success -->|成功| Clear[フォームクリア<br/>再検索<br/>アラートJCMNI000010]
    Success -->|失敗| Error[サーバーエラー表示]
    Clear --> End([完了])
    ShowError --> End
    Error --> End
    SubClose --> End

    style Start fill:#e1f5ff
    style ShowError fill:#ffe1e1
    style Error fill:#ffe1e1
    style End fill:#e1ffe1
```

**処理の流れ**:
1. 更新バリデーション実行（区分・荷主CD・寄託者CD必須、得意先名バイト長、地区コード形式、電話番号形式、FAX形式、住所バイト長）
2. NG: エラー表示、エラー項目フォーカス
3. OK: 入力フォームからTokuisakiMasterDto構築
4. TGCB対象拠点かつ荷主区分の場合: 寄託者締切情報入力サブ画面をポップアップ、サブ画面クローズ時に再検索
5. それ以外: 操作ロック → `doInsert`呼出
6. サーバー側処理:
   - 住所を30byte区切りでADR01/ADR02に分割
   - 共通CD1がMTB244_TORIHIKISAKIに未登録かチェック（営業所マスタのcommonCdがNULLでない場合のみ）
   - 論理削除済みデータが存在する場合はDEL_FLG=0に更新
   - 新規の場合はINSERT
   - フロントシステム=01の場合: MTB105_USER/MTB106_USER_TENPOに自動登録（パスワード8桁自動生成）
   - MTB217_BUZAI論理削除済みデータがあれば復元
   - 荷主区分(systemKbn=N)の場合: MTB232_OMS_CMN_MANAGEに連動登録（buzaiLrgBnriCd=ZZZZ）
7. 成功時: フォームクリア、再検索、アラートJCMNI000010

#### 1.7.4 更新 (buttonUpdateClick)

**Scenario**:
- **Given**: グリッドから行が選択され、入力フォームが編集されている
- **When**: 更新ボタンがクリックされた
- **Then**: 得意先データが更新され、一覧が再表示される

**処理フロー**:

```mermaid
flowchart TD
    Start([更新ボタンクリック]) --> Validate{更新バリデーション}
    Validate -->|NG| ShowError[エラー表示]
    Validate -->|OK| Lock[操作ロック]
    Lock --> Call[service.doUpdate呼出]
    Call --> Success{成功?}
    Success -->|成功| Clear[フォームクリア<br/>再検索<br/>アラートJCMNI000012]
    Success -->|失敗| Error[サーバーエラー表示]
    Clear --> End([完了])
    ShowError --> End
    Error --> End

    style Start fill:#e1f5ff
    style ShowError fill:#ffe1e1
    style Error fill:#ffe1e1
    style End fill:#e1ffe1
```

**処理の流れ**:
1. 更新バリデーション実行
2. OK: 操作ロック → `doUpdate`呼出
3. サーバー側処理:
   - 住所30byte分割
   - 共通CD1の取引先マスタ存在チェック
   - MTB215_TOKUISAKIをROWIDベースで更新（楽観ロック）
   - フロントシステム=01の場合: MTB105_USERが未登録なら新規登録
   - 荷主区分の場合: MTB232_OMS_CMN_MANAGE連動更新（荷主CD/寄託者CD変更時は旧データ論理削除＋新データ登録）
   - MTB217_BUZAI: 更新前荷主寄託者CDに紐づく部材マスタの荷主寄託者CDも更新
4. 成功時: フォームクリア、再検索、アラートJCMNI000012

#### 1.7.5 削除 (buttonDeleteClick)

**Scenario**:
- **Given**: グリッドから行が選択されている
- **When**: 削除ボタンがクリックされた
- **Then**: 得意先データが論理削除され、一覧が再表示される

**処理フロー**:

```mermaid
flowchart TD
    Start([削除ボタンクリック]) --> Validate{更新バリデーション}
    Validate -->|NG| ShowError[エラー表示]
    Validate -->|OK| Lock[操作ロック]
    Lock --> Call[service.doDelete呼出]
    Call --> Success{成功?}
    Success -->|成功| Clear[フォームクリア<br/>再検索<br/>アラートJCMNI000011]
    Success -->|失敗| Error[サーバーエラー表示]
    Clear --> End([完了])
    ShowError --> End
    Error --> End

    style Start fill:#e1f5ff
    style ShowError fill:#ffe1e1
    style Error fill:#ffe1e1
    style End fill:#e1ffe1
```

**処理の流れ**:
1. 更新バリデーション実行
2. OK: 操作ロック → `doDelete`呼出
3. サーバー側処理:
   - MTB215_TOKUISAKI論理削除（DEL_FLG=1）
   - MTB105_USER/MTB106_USER_TENPOがあれば物理削除
   - MTB217_BUZAI論理削除
   - 荷主区分の場合: MTB232_OMS_CMN_MANAGE連動論理削除
4. 成功時: フォームクリア、再検索、アラートJCMNI000011

#### 1.7.6 グリッド行選択 (dataGridChange)

**処理の流れ**:
1. 選択行のTokuisakiModelデータをformDataにバインド
2. 各入力項目に値が自動反映
3. 更新ボタン・削除ボタンを活性化
4. 回収マスタ登録ボタン: 荷主区分かつ荷主CD/寄託者CDが更新前データと一致する場合のみ活性
5. メール内容変更ボタン: メール送信区分が選択されている場合に活性チェック
6. 選択前の荷主CD/寄託者CDをpreUpdateDataに保持（更新時の変更検知用）

#### 1.7.7 区分コンボボックス変更

**検索区分変更 (comboBoxKubunChange)**:
1. 荷主CDセレクタをフィルタリング（荷主: systemKbn=N、業者: systemKbn=O+ninuCd=XE）
2. 寄託者CDセレクタをフィルタリング（選択された荷主CDに連動）
3. 検索フォームの活性制御

**編集区分変更 (comboBoxSelectKubunChange)**:
1. 業者区分データの設定
2. 回収マスタ登録ボタンの活性制御（荷主区分以外は非活性）

#### 1.7.8 CSV出力 (buttonCsvClick)

**処理の流れ**:
1. FileUtilsインスタンスを生成
2. グリッドデータを「得意先マスタ」ファイル名でCSV出力
3. 完了メッセージ表示

### 1.8 データマッピング

| No. | DTO Class | DTO Field | Java Type | DB Table | DB Column | 画面項目名 | I/O |
| --- | --------- | --------- | --------- | -------- | --------- | ---------- | --- |
| 1 | TokuisakiMasterDto | tokuisakiKbnList | List&lt;CodeMgrModel&gt; | MTB010_CODE_MGR | SYSTEM_KBN, ITEM_CD, CD, CD_NM | 区分リスト | O |
| 2 | TokuisakiMasterDto | ninuCdList | List&lt;TokuisakiModel&gt; | MTB215_TOKUISAKI | EIGYO_CD, NINU_CD, KITA_CD, TOKUISAKI_NM_KJ | 荷主CDリスト | O |
| 3 | TokuisakiMasterDto | kitakuCdList | List&lt;TokuisakiModel&gt; | MTB215_TOKUISAKI | EIGYO_CD, NINU_CD, KITA_CD, TOKUISAKI_NM_KJ | 寄託者CDリスト | O |
| 4 | TokuisakiMasterDto | searchTokuisakiList | List&lt;TokuisakiModel&gt; | MTB215_TOKUISAKI | (全カラム) | 検索結果一覧 | O |
| 5 | TokuisakiMasterDto | kbnModel | CodeMgrModel | MTB010_CODE_MGR | CD | 検索区分 | I |
| 6 | TokuisakiMasterDto | updateModel | TokuisakiModel | MTB215_TOKUISAKI | (全カラム) | 更新対象データ | I |
| 7 | TokuisakiMasterDto | preUpdateModel | TokuisakiModel | - | - | 更新前データ | I |
| 8 | TokuisakiMasterDto | preNinuCd | String | - | - | 更新前荷主CD | I |
| 9 | TokuisakiMasterDto | preKitaCd | String | - | - | 更新前寄託者CD | I |
| 10 | TokuisakiMasterDto | tgcbTargetSiteFlg | Boolean | MTB010_CODE_MGR | (TGCB対象拠点存在判定) | TGCB対象拠点フラグ | O |
| 11 | TokuisakiMasterDto | kitaSimeKbnList | List&lt;CodeMgrModel&gt; | MTB010_CODE_MGR | (寄託者締切区分) | 寄託者締切区分リスト | O |
| 12 | TokuisakiMasterDto | kitaSimebiList | List&lt;CodeMgrModel&gt; | MTB010_CODE_MGR | (寄託者締切日) | 寄託者締切日リスト | O |
| 13 | TokuisakiMasterDto | frontSystemList | List&lt;CodeMgrModel&gt; | MTB010_CODE_MGR | (フロントシステム) | フロントシステムリスト(検索) | O |
| 14 | TokuisakiMasterDto | frontSystem2 | List&lt;CodeMgrModel&gt; | MTB010_CODE_MGR | (フロントシステム) | フロントシステムリスト(編集) | O |
| 15 | TokuisakiMasterDto | searchFrontSystem | CodeMgrModel | - | - | 検索フロントシステム | I |
| 16 | TokuisakiMasterDto | password | String | (自動生成) | - | パスワード | O |
| 17 | TokuisakiMasterDto | tokuisakiNmKj | String | - | - | 業者名(部分一致検索) | I |
| 18 | TokuisakiMasterDto | isSearched | boolean | - | - | 検索実行済フラグ | I |

### 1.9 業務ルール

| No. | ルール | 条件 | 処理内容 | ソース |
| --- | ------ | ---- | -------- | ------ |
| 1 | 区分による荷主CDフィルタ | 区分=荷主 | systemKbn=Nの荷主CDのみ表示 | [Source: TokuisakiMasterHelper.as:filterFunctionMultiSelectorNinusiList] |
| 2 | 区分による荷主CDフィルタ | 区分=業者 | systemKbn=O かつ ninuCd=XEの荷主CDのみ表示 | [Source: TokuisakiMasterHelper.as:filterFunctionMultiSelectorNinusiList] |
| 3 | 寄託者CDの連動フィルタ | 荷主CDセレクタに選択あり | 選択された荷主CDに紐づく寄託者CDのみ表示 | [Source: TokuisakiMasterHelper.as:filterFunctionMultiSelectorKitakuList] |
| 4 | 共通CD1の取引先マスタチェック | 新規登録/更新時 | 共通CD1がMTB244_TORIHIKISAKIに未登録の場合はエラー（営業所マスタのcommonCdがNULLでない場合のみ） | [Source: TokuisakiMasterLogicImpl.java:269-283] |
| 5 | 論理削除済みデータの復元 | 新規登録時、同一PK（営業所CD+systemKbn+荷主CD+寄託者CD）のDEL_FLG=1データが存在 | DEL_FLG=0に更新（INSERT代替） | [Source: TokuisakiMasterLogicImpl.java:287-294] |
| 6 | フロントシステムユーザー自動登録 | 新規登録/更新時にfrontSystemCd=01 | MTB105_USER/MTB106_USER_TENPOにcompanyCd=BUS、userCd=荷主CD+寄託者CDで登録。パスワード8桁英数字自動生成 | [Source: TokuisakiMasterLogicImpl.java:299-313] |
| 7 | OMS共通管理マスタ連動登録 | 新規登録時、systemKbn=N | MTB232_OMS_CMN_MANAGEに規定値（sagyobiKbn=9, seikyuKensyubiKbn=2等）で登録 | [Source: TokuisakiMasterLogicImpl.java:328-344] |
| 8 | OMS共通管理マスタ連動更新 | 更新時、systemKbn=N | 荷主CD/寄託者CD変更時は旧データ論理削除＋新データ登録。変更なしの場合はsendDataFareSetFlgのみ更新 | [Source: TokuisakiMasterLogicImpl.java:454-471] |
| 9 | 部材マスタ連動 | 新規登録時 | MTB217_BUZAI論理削除済みデータがあれば復元 | [Source: TokuisakiMasterLogicImpl.java:317-326] |
| 10 | 部材マスタ連動更新 | 更新時 | 更新前荷主寄託者CDに紐づくMTB217_BUZAIの荷主寄託者CDを新しい値に更新 | [Source: TokuisakiMasterLogicImpl.java:475-483] |
| 11 | 住所分割保存 | 新規登録/更新時 | 入力住所を先頭30byteをADR01_KJ、残りをADR02_KJ（最大60byte）に分割保存 | [Source: TokuisakiMasterLogicImpl.java:263-266] |
| 12 | 地区コード分割 | 更新リクエスト構築時 | 画面上の5桁地区コードを先頭2桁=TIKU_CD01、残り3桁=TIKU_CD02に分割 | [Source: TokuisakiMasterHelper.as:363-366] |
| 13 | TGCB対象拠点判定 | 初期表示時 | MTB010_CODE_MGRでITEM_CD=TGCB対象拠点、CD=ログイン営業所コードのレコードが存在すればTGCB対象 | [Source: TokuisakiMasterLogicImpl.java:151-158] |
| 14 | TGCB対象拠点での新規登録 | TGCB対象拠点かつ荷主区分で新規登録 | 寄託者締切情報入力サブ画面をポップアップし、そこで締切区分・日数を入力してから登録 | [Source: TokuisakiMasterAction.as:222-243] |
| 15 | 新規登録時の締切情報クリア | 新規登録時 | kitaSimeKbn01~03, kitaSimeNitsu01~03, kanjyoYmを空文字にクリア（コピー登録時の引き継ぎ防止） | [Source: TokuisakiMasterHelper.as:387-394] |
| 16 | 回収マスタ登録ボタン活性条件 | 荷主区分選択かつ荷主CD/寄託者CDが更新前データと一致 | buttonCollect活性化 | [Source: TokuisakiMasterHelper.as:252-270] |
| 17 | メール送信区分によるDTO振り分け | frontSystemCd=03の場合 | 担当者名/メールアドレスを営業担当者(eigyoTantoNm/eigyoTantoMailaddress)にマッピング。それ以外は荷主担当者にマッピング | [Source: TokuisakiMasterHelper.as:416-479] |
| 18 | 楽観ロック制御 | 更新時 | ROWIDベースの更新で排他制御。更新件数が1でない場合はNotSingleRowUpdatedRuntimeException | [Source: TokuisakiMasterLogicImpl.java:408-410] |
| 19 | 拠点別寄託者締切区分取得 | 初期表示時 | 営業所コードがﾅLまたはﾅTの場合は拠点固有の寄託者締切区分を取得。それ以外はCMN共通 | [Source: TokuisakiMasterLogicImpl.java:234-238] |

### 1.10 エラーメッセージ

| エラーID | メッセージ | 表示条件 | 種別 | 発生元 | 備考 |
| -------- | ---------- | -------- | ---- | ------ | ---- |
| ERR_TOKUISAKI_001 | JCMNE000012: {0}を選択してください | 区分が未選択 | Error | 画面側 | {0}=区分 |
| ERR_TOKUISAKI_002 | JCMNE000011: {0}を入力してください | 荷主CDが未入力 | Error | 画面側 | {0}=荷主CD |
| ERR_TOKUISAKI_003 | JCMNE000011: {0}を入力してください | 寄託者CDが未入力 | Error | 画面側 | {0}=寄託者CD |
| ERR_TOKUISAKI_004 | JCMNE000015: {0}文字以下で入力してください | 得意先名が60byte超過 | Error | 画面側 | {0}=30 |
| ERR_TOKUISAKI_005 | JCMNE000019: {0}の形式が不正です | 地区コードが5桁数字でない | Error | 画面側 | {0}=地区コード |
| ERR_TOKUISAKI_006 | JCMNE000019: {0}の形式が不正です | 電話番号の形式不正 | Error | 画面側 | {0}=電話番号 |
| ERR_TOKUISAKI_007 | JCMNE000019: {0}の形式が不正です | FAX番号の形式不正 | Error | 画面側 | {0}=FAX番号 |
| ERR_TOKUISAKI_008 | JCMNE000015: {0}以下で入力してください | 住所が90byte超過 | Error | 画面側 | {0}=90byte |
| ERR_TOKUISAKI_009 | JCMNI000009: 検索結果が0件です | 検索結果0件 | Info | 画面側 | |
| ERR_TOKUISAKI_010 | 取引先マスタに登録されていない共通CDは登録できません。 | 共通CD1がMTB244_TORIHIKISAKIに未登録 | Error | API側 | 営業所マスタのcommonCdがNULLでない場合のみ |
| ERR_TOKUISAKI_011 | NotSingleRowUpdatedRuntimeException | 楽観ロック失敗（更新件数!=1） | Error | API側 | 排他制御エラー |
| ERR_TOKUISAKI_012 | JCMNI000010: 登録が完了しました | 新規登録成功 | Info | 画面側 | |
| ERR_TOKUISAKI_013 | JCMNI000012: 更新が完了しました | 更新成功 | Info | 画面側 | |
| ERR_TOKUISAKI_014 | JCMNI000011: 削除が完了しました | 削除成功 | Info | 画面側 | |

### 1.11 権限マトリクス

| ロール | 検索 | 登録 | 更新 | 削除 | CSV | 住所検索 | 回収マスタ | メール変更 |
| ------ | ---- | ---- | ---- | ---- | --- | -------- | ---------- | ---------- |
| 配送管理者 | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| 営業所管理者 | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ○ |

> **注**: 権限制御はBaseActionのsetOperationRestrictで共通制御。画面固有の権限マトリクスはレガシーコードからは明示的に確認できないため、全操作を許可として記載。実装時に要確認。

### 1.12 テーブルアクセス

| Table | JP Name | C | R | U | D | DAO Class | 備考 |
| ----- | ------- | - | - | - | - | --------- | ---- |
| MTB215_TOKUISAKI | 得意先マスタ | ○ | ○ | ○ | ○ | MTB215TokuisakiDao | 主テーブル。論理削除（DEL_FLG）。ROWID更新 |
| MTB010_CODE_MGR | コード管理マスタ | - | ○ | - | - | MTB010CodeMgrDao | 区分リスト、TGCB判定、寄託者締切区分、フロントシステム取得 |
| MTB201_EIGYO | 営業所マスタ | - | ○ | - | - | MTB201EigyoDao | 共通CD1チェック時にcommonCdのNULL判定 |
| MTB244_TORIHIKISAKI | 取引先マスタ | - | ○ | - | - | MTB244TorihikisakiDao | 共通CD1の存在チェック |
| MTB232_OMS_CMN_MANAGE | OMS共通管理マスタ | ○ | ○ | ○ | ○ | MTB232OmsCmnManageDao | 荷主区分時の連動CRUD |
| MTB105_USER | ユーザーマスタ | ○ | ○ | - | ○ | MTB105UserDao | フロントシステム=01時のユーザー登録/削除 |
| MTB106_USER_TENPO | ユーザー店舗マスタ | ○ | ○ | - | ○ | MTB106UserTenpoDao | フロントシステム=01時の店舗登録/削除 |
| MTB217_BUZAI | 部材マスタ | - | ○ | ○ | ○ | MTB217BuzaiDao | 得意先連動の論理削除/復元/荷主寄託者CD更新 |

### 1.13 SQL定義

#### SQL-001: 初期データ取得 - 区分リスト

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT * FROM MTB010_CODE_MGR
WHERE SYSTEM_KBN = 'CMN'
  AND EIGYO_CD = :eigyoCd
  AND ITEM_CD = '得意先マスタ区分'
  AND DEL_FLG = '0'
ORDER BY HYOJI_SORT;
```

#### SQL-002: 初期データ取得 - 荷主CDリスト (荷主)

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT DISTINCT NINU_CD, SYSTEM_KBN, EIGYO_CD
FROM MTB215_TOKUISAKI
WHERE EIGYO_CD = :eigyoCd
  AND SYSTEM_KBN = 'N'
  AND DEL_FLG = '0';
```

#### SQL-003: 初期データ取得 - 荷主CDリスト (業者)

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT DISTINCT NINU_CD, SYSTEM_KBN, EIGYO_CD
FROM MTB215_TOKUISAKI
WHERE EIGYO_CD = :eigyoCd
  AND SYSTEM_KBN = 'O'
  AND NINU_CD = 'XE'
  AND DEL_FLG = '0';
```

#### SQL-004: 初期データ取得 - 寄託者CDリスト

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT NINU_CD, KITA_CD, TOKUISAKI_NM_KJ, SYSTEM_KBN
FROM MTB215_TOKUISAKI
WHERE EIGYO_CD = :eigyoCd
  AND SYSTEM_KBN = :systemKbn
  AND DEL_FLG = '0'
ORDER BY NINU_CD, KITA_CD;
```

#### SQL-005: TGCB対象拠点判定

- **Type**: SELECT
- **Used by**: getInitData (Section 1.7.1)

```sql
SELECT * FROM MTB010_CODE_MGR
WHERE SYSTEM_KBN = 'CMN'
  AND ITEM_CD = 'TGCB対象拠点'
  AND CD = :eigyoCd
  AND DEL_FLG = '0';
```

#### SQL-006: 得意先検索

- **Type**: SELECT
- **Used by**: doSearch (Section 1.7.2)

```sql
SELECT t.*, cm.CD_NM AS KITA_SIME_KBN01_NM, cm2.CD_NM AS KITA_SIME_KBN02_NM, cm3.CD_NM AS KITA_SIME_KBN03_NM
FROM MTB215_TOKUISAKI t
LEFT JOIN MTB010_CODE_MGR cm ON cm.SYSTEM_KBN = :codeMgrSysKbn AND cm.ITEM_CD = '寄託者締切区分' AND cm.CD = t.KITA_SIME_KBN01
LEFT JOIN MTB010_CODE_MGR cm2 ON cm2.SYSTEM_KBN = :codeMgrSysKbn AND cm2.ITEM_CD = '寄託者締切区分' AND cm2.CD = t.KITA_SIME_KBN02
LEFT JOIN MTB010_CODE_MGR cm3 ON cm3.SYSTEM_KBN = :codeMgrSysKbn AND cm3.ITEM_CD = '寄託者締切区分' AND cm3.CD = t.KITA_SIME_KBN03
WHERE t.EIGYO_CD = :eigyoCd
  AND t.SYSTEM_KBN = :systemKbn
  AND t.NINU_CD IN (:ninuCds)
  AND CONCAT(t.NINU_CD, t.KITA_CD) IN (:ninuKitaCds)
  AND t.DEL_FLG = '0'
  AND (:tokuisakiNmKj IS NULL OR t.TOKUISAKI_NM_KJ LIKE '%' || :tokuisakiNmKj || '%')
  AND (:searchFrontSystem IS NULL OR t.FRONT_SYSTEM_CD = :searchFrontSystem)
ORDER BY t.NINU_CD, t.KITA_CD;
```

> **注**: 営業所コードがﾅLまたはﾅTの場合、codeMgrSysKbnに営業所コードを使用（拠点固有の寄託者締切区分名称を取得）

#### SQL-007: 得意先登録

- **Type**: INSERT
- **Used by**: doInsert (Section 1.7.3)

```sql
INSERT INTO MTB215_TOKUISAKI (
  EIGYO_CD, SYSTEM_KBN, NINU_CD, KITA_CD,
  TOKUISAKI_NM_KJ, TOKUISAKI_NM_KN, TOKUISAKI_RK,
  TOKUISAKI_ZIP_CD, TOKUISAKI_TIKU_CD01, TOKUISAKI_TIKU_CD02,
  TOKUISAKI_ADR01_KJ, TOKUISAKI_ADR02_KJ,
  TOKUISAKI_TEL, TOKUISAKI_FAX,
  KITA_COMMON_CD01, KITA_COMMON_CD02,
  KITA_SIMEBI01, KITA_SIMEBI02, KITA_SIMEBI03,
  SMS_SEND_TITLE, SMS_SEND_TEL_KBN, SMS_SEND_TEL,
  SEND_DATA_FARE_SET_FLG, COLLECT_BUSINESS_FLG, RETURN_OKU_FLG, RETURN_AUTO_FLG,
  FRONT_SYSTEM_CD, FRONT_SYSTEM_NM,
  TANTO_NM01, TANTO_MAILADDRESS01, ..., TANTO_NM10, TANTO_MAILADDRESS10,
  DEL_FLG, ENT_DT, UPD_DT
) VALUES (:values);
```

#### SQL-008: 得意先更新

- **Type**: UPDATE
- **Used by**: doUpdate (Section 1.7.4)

```sql
UPDATE MTB215_TOKUISAKI
SET TOKUISAKI_NM_KJ = :tokuisakiNmKj,
    TOKUISAKI_NM_KN = :tokuisakiNmKn,
    TOKUISAKI_RK = :tokuisakiRk,
    TOKUISAKI_ZIP_CD = :tokuisakiZipCd,
    TOKUISAKI_TIKU_CD01 = :tikuCd01,
    TOKUISAKI_TIKU_CD02 = :tikuCd02,
    TOKUISAKI_ADR01_KJ = :adr01Kj,
    TOKUISAKI_ADR02_KJ = :adr02Kj,
    TOKUISAKI_TEL = :tel,
    TOKUISAKI_FAX = :fax,
    KITA_COMMON_CD01 = :kitaCommonCd01,
    KITA_COMMON_CD02 = :kitaCommonCd02,
    KITA_SIMEBI01 = :kitaSimebi01,
    KITA_SIMEBI02 = :kitaSimebi02,
    KITA_SIMEBI03 = :kitaSimebi03,
    SMS_SEND_TITLE = :smsSendTitle,
    SMS_SEND_TEL_KBN = :smsSendTelKbn,
    SMS_SEND_TEL = :smsSendTel,
    SEND_DATA_FARE_SET_FLG = :sendDataFareSetFlg,
    COLLECT_BUSINESS_FLG = :collectBusinessFlg,
    RETURN_OKU_FLG = :returnOkuFlg,
    RETURN_AUTO_FLG = :returnAutoFlg,
    UPD_DT = :updDt,
    UPD_CNT = UPD_CNT + 1
WHERE ROWID = :rowid
  AND DEL_FLG = '0';
```

#### SQL-009: 得意先論理削除

- **Type**: UPDATE
- **Used by**: doDelete (Section 1.7.5)

```sql
UPDATE MTB215_TOKUISAKI
SET DEL_FLG = '1',
    UPD_DT = :updDt,
    UPD_CNT = UPD_CNT + 1
WHERE EIGYO_CD = :eigyoCd
  AND SYSTEM_KBN = :systemKbn
  AND NINU_CD = :ninuCd
  AND KITA_CD = :kitaCd
  AND DEL_FLG = '0';
```

#### SQL-010: OMS共通管理マスタ登録

- **Type**: INSERT
- **Used by**: doInsert (Section 1.7.3)

```sql
INSERT INTO MTB232_OMS_CMN_MANAGE (
  EIGYO_CD, NINUKITA_CD, BUZAI_LRG_BNRI_CD,
  KANI_OKURIJO_HYOJI_FLG, SEND_DATA_FARE_SET_FLG,
  SAGYOBI_KBN, SEIKYU_KENSYUBI_KBN, HARAI_KENSYUBI_KBN,
  SEIKYU_BUTURYO_KBN, HARAI_BUTURYO_KBN, HAISO_BUTURYO_KBN,
  SYSTEM_KBN, HAISO_BUTURYO_KBN2, HAISO_BUTURYO_KEISU2,
  INTEGRATION_BUTURYO_KBN, INTEGRATION_BUTURYO_KEISU, DEL_FLG
) VALUES (
  :eigyoCd, :ninukitaCd, 'ZZZZ',
  '0', :sendDataFareSetFlg,
  '9', '2', '2', '2', '2', '3', '1', '3', 1, '3', 1, '0'
);
```

#### SQL-011: 共通CD1の取引先マスタ存在チェック

- **Type**: SELECT
- **Used by**: doInsert/doUpdate (Section 1.7.3/1.7.4)

```sql
SELECT * FROM MTB244_TORIHIKISAKI
WHERE TORIHIKISAKI_CD = :kitaCommonCd01;
```

### 1.14 実装ノート

- **Legacy Tech**: Adobe Flex 4 (MXML + ActionScript 3) + Java (Seasar2 Framework, S2Dao)
- **Target Tech**: React + TypeScript + REST API (Java/Spring Boot)
- **Expected行数**: 数千件（営業所単位で得意先を管理）
- **ページネーション**: なし（全件取得してクライアント側でグリッド表示）
- **既知の制約**:
  - 住所は画面上1フィールドだがDB上は2カラム（ADR01_KJ: 30byte, ADR02_KJ: 60byte）で分割保存。React移行時も同じ分割ロジックが必要
  - 地区コードは画面上5桁だがDB上は2カラム（TIKU_CD01: 2桁, TIKU_CD02: 3桁）で分割保存
  - フロントシステムCd=01時のユーザー自動登録・パスワード生成はセキュリティ要件の見直しが必要
  - 担当者名/メールアドレスはfrontSystemCd=03の場合に営業担当者(eigyoTanto)フィールドにマッピングされる分岐あり
  - TGCB対象拠点の判定ロジックはMTB010_CODE_MGRの存在チェックに依存
  - 営業所コードﾅL/ﾅTの場合は寄託者締切区分の参照先が変わる拠点固有ロジックあり
- **移行ノート**:
  - CHidePanel → React: collapsible panel component (Accordion等)
  - CMultiSelector → React: multi-select component (react-select等)
  - CAutoCompleteComboBox → React: autocomplete/combobox component
  - CAdvancedDataGrid → React: data grid (AG Grid, TanStack Table等)
  - CRadioButtonGroup → React: radio group component
  - FileUtils.doAdvancedDataGridToFile → React: CSV export library
  - Seasar2 RemotingService → REST API (fetch/axios)
  - S2Dao → JPA/MyBatis

### 1.15 未解決事項

- [ ] OQ-001: 権限マトリクスの詳細要件 — レガシーコードでは画面固有の権限制御が確認できない。BaseActionの共通制御のみ。ロール別の操作制限があるか要確認 — owner: BA/PL
- [ ] OQ-002: フロントシステムCd=01時のユーザー自動登録・パスワード生成のセキュリティ要件 — パスワードをランダム8桁英数字で生成し画面に表示している。移行先でのパスワードポリシー・通知方法を検討する必要あり — owner: セキュリティ/PL
- [ ] OQ-003: SMS送信機能の現行運用状況 — SMS送信タイトル・電話番号区分の設定はあるが、実際のSMS送信処理は本画面からは確認できない。関連する送信処理画面の特定が必要 — owner: BA
- [ ] OQ-004: 回収マスタ登録・メール内容変更サブ画面の仕様 — KaisyuMasterView, TokuisakiChangeMailViewは別画面として設計文書作成が必要 — owner: BA
- [ ] OQ-005: 拠点固有ロジック(ﾅL/ﾅT)の一般化可否 — 営業所コードによる寄託者締切区分の参照先切替が特定拠点にハードコードされている。React移行時に設定テーブル化するか要検討 — owner: SE/PL
- [ ] OQ-006: MTB215_TOKUISAKIテーブルの全114カラムの内、画面で使用されないカラムの扱い — 画面から直接操作しないカラム（送り先関連、パック関連等）がDB上に多数存在。移行時のデータ互換性確認が必要 — owner: SE
