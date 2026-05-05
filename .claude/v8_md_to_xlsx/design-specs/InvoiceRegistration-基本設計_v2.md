# JIGS-TMS 画面仕様書

## 表紙

- **システム名**: JIGS-TMS
- **機能名**: 送り状登録
- **画面ID**: JBus0200
- **年月日**: 2026-03-30
- **会社名**: Fabbi
- **作成者**: FARE (AI Reverse Engineering)
- **承認者**: {承認者名}

---

## 改訂履歴

| 版数 | 日付 | 関連機能 | 変更内容 | 変更者 | 備考 |
| ---- | ---- | -------- | -------- | ------ | ---- |
| 1.0 | 2026-03-30 | (-) | 新規作成 | FARE | Legacy: InvoiceRegistrationView.mxml, InvoiceRegistrationAction.as, InvoiceRegistrationBehavior.as, InvoiceRegistrationHelper.as, InvoiceRegistrationValidator.mxml, InvoiceRegistrationLogicImpl.java |

---

## 画面一覧

1. [送り状登録](#1-送り状登録)

---

## 画面処理遷移図

```mermaid
flowchart LR
    Menu[メインメニュー] -->|業務メニュー選択| Current[送り状登録<br/>JBus0200]
    Business[配車画面等] -->|編集/追加| Current
    Current -->|登録| Current
    Current -->|更新| Business
    Current -->|削除| Business
    Current -->|Excel取込| Excel[Excelファイル]
    Current -->|閉じる| Business

    style Current fill:#d1ecf1
    style Menu fill:#f8d7da
    style Business fill:#f8d7da
    style Excel fill:#fff3cd
```

**凡例**：
- **業務メニュー選択**: メインメニューから送り状登録を開く（stateDefault）
- **編集/追加**: 配車画面等から送り状の編集（stateFromBusinessForEdit）または追加（stateFromBusinessForAdd）で開く
- 本画面は3つのステート（通常・編集・追加）を持ち、入力フォーム＋データグリッドによる送り状データの一括管理を行う

---

## 1. 送り状登録

### 1.1 画面概要

- **画面ID**: JBus0200
- **画面名**: 送り状登録 (InvoiceRegistration)
- **画面種別**: 業務
- **目的**: 送り状（配送伝票）の新規登録・編集・更新・削除を行い、配送指図の基礎データを作成・管理する。請求先・送り先・物量・運賃・配送区分等の配送に必要な全情報を入力し、一括で送り状テーブルへ登録する
- **利用者**: 配送管理者、営業所担当者
- **関連DTO**: `InvoiceRegistrationDto` (extends `BaseDto`)
- **関連テーブル**: TB103_OKURIJO, TB401_OKURIJO_FARE, TB402_OKURIJO_FARE_DETAIL, TB102_SASZ_DETAIL, TB117_COLLECTION, TB118_OUTBOUND, TB119_OKURIJO_BIKO, TB301_HAISYA_JISSEKI, MTB201_EIGYO, MTB215_TOKUISAKI, MTB216_NO_CONTROL, MTB217_BUZAI, MTB221_HAISO_GYOSYA, MTB222_GOSYA, MTB224_SYASYU, MTB232_OMS_CMN_MANAGE, MTB253_TUMITI, MTB264_JITYO_KBN, MTB600_BUZAI_CTL, MTB010_CODE_MGR
- **サービス名**: `invoiceRegistrationService`

| Legacy Source | Language | LOC | Notes |
|--------------|----------|-----|-------|
| InvoiceRegistrationView.mxml | MXML (Flex) | 1,100+ | 画面レイアウト定義（入力フォーム＋データグリッド） |
| InvoiceRegistrationAction.as | ActionScript 3 | 1,000+ | イベントハンドラ・サービス呼出 |
| InvoiceRegistrationHelper.as | ActionScript 3 | 4,200+ | フォーム操作・データ変換・バリデーション補助 |
| InvoiceRegistrationBehavior.as | ActionScript 3 | 265 | 更新・削除・コンボボックス検索の振る舞い |
| InvoiceRegistrationValidator.mxml | MXML (Flex) | 265 | バリデーション定義 |
| InvoiceRegistrationLogicImpl.java | Java | 5,000+ | サーバーサイドビジネスロジック |
| InvoiceRegistrationDto.java | Java | 241 | サーバーサイドDTO |
| InvoiceRegistrationService.java | Java | 111 | サービスクラス |

### 1.2 画面遷移

- **前の画面**: メインメニュー（業務メニュー）、配車画面（編集/追加モード時）
- **次の画面**:
  - 登録ボタン → 自画面（登録完了後、グリッドに追加済データが反映）
  - 更新ボタン → 呼出元画面（更新完了メッセージ表示後、閉じる）
  - 削除ボタン → 呼出元画面（削除完了メッセージ表示後、閉じる）
  - 閉じるボタン → 呼出元画面（ポップアップクローズ）
  - 住所検索ボタン → 住所検索サブ画面（SearchAddressView）
  - 明細追加ボタン → 明細登録サブ画面（DetailImportView）
  - Excel取込ボタン → Excel取込サブ画面（TakeInvoiceFileView）

### 1.3 画面レイアウト

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 送り状登録(JBus0200) / 送り状編集(JBus0200) / 送り状追加(JBus0200)               │
│ (CHidePanel: 折りたたみ可能、CScroller: スクロール対応)                           │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 請求先CD[AutoComplete300]  荷主CD[30,disabled]  寄託者CD[60,disabled]            │
│ 荷主名[380,disabled]                                                            │
│ 部材[DDL150]  品種[DDL300]  (通常|引取り|回収|キャンセル) 下払品種更新(する|しない) │
│ [送り状№(編集時のみ)]  出荷日[Date80]  搬入日[Date80]  納期[Date80]  作業日[Date80]│
│ 発地区CD[AutoComplete200]                                                       │
│ 積地CD[AutoComplete250]  積地地区CD[AutoComplete200]  積地住所[600]              │
│ ┌─── 送り先情報 ──────────────────────────────────────────────────────────┐       │
│ │ 送り先CD[AutoComplete300]  □マスタ検索  送り先名[380]                   │       │
│ │ 荷主指定地区CD[AutoComplete200]                                         │       │
│ │ 郵便番号[70] 運賃計算地区CD[50] 住所[600] [住所検索]                     │       │
│ │ TEL[105] FAX[105] 邸別メモ1[300,disabled] 邸別メモ2[300,disabled]       │       │
│ └──────────────────────────────────────────────────────────────────────────┘      │
│ 邸№[85] 邸名[375]                                                               │
│ ┌─── 請求 ──────────────────────────────────────────────────────────────┐        │
│ │ 個数[50] 配送物量[95] 重量[95] 立米[95] 数量[95] 才数[95] 個口[50]    │        │
│ │ 容積[90]                                                               │        │
│ ├─── 下払 ──────────────────────────────────────────────────────────────┤        │
│ │ 個数[50] 配送物量[95] 重量[95] 立米[95] 数量[95] 才数[95] 個口[50]    │        │
│ │ 容積[90]                                                               │        │
│ └──────────────────────────────────────────────────────────────────────────┘      │
│ 記事[320]  記事(品名)[320]  備考[375]                                            │
│ 配送区分[DDL120] 指示車種[AutoComplete] 業者CD[AutoComplete290]                  │
│ 業者送り状No[190,disabled]                                                       │
│ 時間指定(AM|PM|指定無) 開始時間[TimeField] ～ 終了時間[TimeField]                │
│ 号車No[64] 運行回数[40] 積込日[Date80] □復荷                                    │
│                                     [追加] [変更を確定] [クリア] [閉じる]        │
│ ┌─── 荷送人情報 ──────────────────────────────────────────────────────┐           │
│ │ 部門CD[70] チャータ№[70] チャータトン[70]                            │           │
│ │ 荷送人CD[80] 荷送人名[320]                                           │           │
│ │ 地区CD[50] 住所[600] [住所検索]                                      │           │
│ ├─── 運賃情報 ────────────────────────────────────────────────────────┤           │
│ │ 車上運賃[70] 集荷料金[70] 配達料金[70] 中継料金[70]                  │           │
│ │ 発地地区割増[70] 着地地区割増[70] 発地冬季割増[70] 着地冬季割増[70]  │           │
│ │ 保険料金[70] 代引手数料金[70] フェリー料金[70]                       │           │
│ │ その他料金1[70] その他料金2[70] その他料金3[70]                      │           │
│ │ 立替先CD[70] 立替金額[70] 出荷倉庫[70]                              │           │
│ ├─── 料金区分 ────────────────────────────────────────────────────────┤           │
│ │ 輸送区分[DDL120] 元着区分[DDL120] 未収区分[DDL120] 計算区分[DDL120] │           │
│ ├─── 送り先メール・代引等 ────────────────────────────────────────────┤           │
│ │ 送り先メールアドレス[352] 代引区分[DDL120] 代引金額[120] 取扱注意[DDL120]│       │
│ └──────────────────────────────────────────────────────────────────────────┘      │
│ ┌─── 荷主固有情報 ─────────────────────────────────────────────────────┐          │
│ │ 拡張記事1[260] 拡張記事2[260] 拡張記事3[260]                          │          │
│ │ 拡張記事4[260] 拡張記事5[260] 拡張記事6[260]                          │          │
│ └──────────────────────────────────────────────────────────────────────────┘      │
│ ┌─── 記事内容情報 ─────────────────────────────────────────────────────┐          │
│ │ 記事内容1[260] 記事内容2[260] 記事内容3[260]                          │          │
│ └──────────────────────────────────────────────────────────────────────────┘      │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 閲覧＆登録パネル                                                                 │
│ ┌────────────────────────────────────────────────────────────────────────────┐   │
│ │ [CAdvancedDataGrid] チェック列 | 編集 | 明細 | 送り状№ | 登録区分 | ...   │   │
│ │ (横スクロール、ソート、右クリックメニュー、lockedColumnCount=3)            │   │
│ └────────────────────────────────────────────────────────────────────────────┘   │
│ [ボタン] [Excel取込] [全選択] [全解除] [登録] [削除] [更新]                      │
└─────────────────────────────────────────────────────────────────────────────────┘
```

- **レイアウト画像**: {画像を添付}

**ボタン定義**:

| ボタン名 | ボタンID | 配置 | 活性/非活性 | 画面遷移 | 備考 |
| -------- | -------- | ---- | ----------- | -------- | ---- |
| 追加 | buttonAddToDataGrid | フォーム内右下 | 常時活性（編集モード時非表示） | 自画面 | フォーム入力内容をグリッドに1行追加する |
| 変更を確定 | buttonFixEditDataToDataGrid | フォーム内右下 | グリッド行編集時に活性化 | 自画面 | 編集中の行の変更をグリッドに反映する |
| クリア | buttonFormClear | フォーム内右下 | 常時活性（編集モード時非表示） | 自画面 | 入力フォームをクリアする |
| 閉じる | buttonClose | フォーム内右下 | 編集/追加モード時のみ表示 | 呼出元画面 | ポップアップを閉じて呼出元に戻る |
| 住所検索 | buttonSearchAddress | 送り先情報パネル内 | 常時活性 | サブ画面 | 住所検索サブ画面を表示する |
| 荷送人住所検索 | buttonSearchNiokuriAddress | 荷送人情報パネル内 | 常時活性 | サブ画面 | 荷送人住所検索サブ画面を表示する |
| Excel取込 | buttonTakeExcel | グリッド下部 | 常時活性 | サブ画面 | Excel取込サブ画面を表示する |
| 全選択 | buttonSelectAll | グリッド下部 | 常時活性 | 自画面 | グリッド全行のチェックをONにする |
| 全解除 | buttonReleaseAll | グリッド下部 | 常時活性 | 自画面 | グリッド全行のチェックをOFFにする |
| 登録 | buttonRegist | グリッド下部 | 常時活性 | 自画面 | チェック済み行を送り状テーブルへ一括登録する |
| 削除 | buttonDeleteInvoice | グリッド下部（編集モード時） | 編集モード時表示 | 呼出元画面 | 対象送り状を削除する |
| 更新 | buttonUpdateInvoice | グリッド下部（編集モード時） | 編集モード時表示 | 呼出元画面 | 対象送り状を更新する |

### 1.4 表示項目

#### 1.4.1 入力フォーム（5タブ）

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 送り状No | okuNo | FormField | String | 出力 | - | テキスト | - | - | okuNo | InvoiceRegFormState | 基本情報タブ |
| 2 | 発地区CD | hatuTikuCd | FormField | String | 入力 | ○ | テキスト | - | - | hatuTikuCd | InvoiceRegFormState | 基本情報タブ |
| 3 | 出荷日 | syukabi | FormField | Date | 入力 | ○ | 日付 | - | - | syukabi | InvoiceRegFormState | 基本情報タブ |
| 4 | 搬入日 | gnbHnybi | FormField | Date | 入力 | ○ | 日付 | - | - | gnbHnybi | InvoiceRegFormState | 基本情報タブ |
| 5 | 納期 | noki | FormField | Date | 入力 | ○ | 日付 | - | - | noki | InvoiceRegFormState | 基本情報タブ |
| 6 | 作業日 | sagyobi | FormField | Date | 入力 | ○ | 日付 | - | - | sagyobi | InvoiceRegFormState | 基本情報タブ |
| 7 | 請求先CD | ninukitaCd | FormField | String | 入力 | ○ | テキスト | - | - | ninukitaCd | InvoiceRegFormState | 基本情報タブ |
| 8 | 荷主CD | ninuCd | FormField | String | 出力 | - | テキスト | - | - | ninuCd | InvoiceRegFormState | 基本情報タブ |
| 9 | 寄託者CD | kitaCd | FormField | String | 出力 | - | テキスト | - | - | kitaCd | InvoiceRegFormState | 基本情報タブ |
| 10 | 荷主名 | ninuNm | FormField | String | 出力 | - | テキスト | - | - | ninuNm | InvoiceRegFormState | 基本情報タブ |
| 11 | 部材大分類 | buzaiLrgBnriCd | FormField | String | 入力 | ○ | 選択 | - | - | buzaiLrgBnriCd | InvoiceRegFormState | 基本情報タブ |
| 12 | 請求品種CD | hinsyuCd | FormField | String | 入力 | ○ | 選択 | - | - | hinsyuCd | InvoiceRegFormState | 基本情報タブ |
| 13 | 積地CD | tumitiCd | FormField | String | 入力 | - | テキスト | - | - | tumitiCd | InvoiceRegFormState | 基本情報タブ |
| 14 | 積込日 | tumikomibi | FormField | Date | 入力 | - | 日付 | - | - | tumikomibi | InvoiceRegFormState | 基本情報タブ |
| 15 | 時間指定From | hanyutmFrom | FormField | String | 入力 | - | 時刻 | - | - | hanyutmFrom | InvoiceRegFormState | 基本情報タブ |
| 16 | 時間指定To | hanyutmTo | FormField | String | 入力 | - | 時刻 | - | - | hanyutmTo | InvoiceRegFormState | 基本情報タブ |
| 17 | 送り先CD | okuCd | FormField | String | 入力 | ○ | テキスト | - | - | okuCd | InvoiceRegFormState | 基本情報タブ |
| 18 | 送り先名 | okuNm | FormField | String | 入力 | ○ | テキスト | - | - | okuNm | InvoiceRegFormState | 基本情報タブ |
| 19 | 郵便番号 | zipCd | FormField | String | 入力 | - | テキスト | - | - | zipCd | InvoiceRegFormState | 基本情報タブ |
| 20 | 荷主指定地区CD | okurisakiTikuCd | FormField | String | 入力 | - | テキスト | - | - | okurisakiTikuCd | InvoiceRegFormState | 基本情報タブ |
| 21 | 運賃計算地区CD | changeOkurisakiTikuCd | FormField | String | 入力 | - | テキスト | - | - | changeOkurisakiTikuCd | InvoiceRegFormState | 基本情報タブ |
| 22 | 送り先住所 | okuAdr | FormField | String | 入力 | ○ | テキスト | - | - | okuAdr | InvoiceRegFormState | 基本情報タブ |
| 23 | TEL | okuTel | FormField | String | 入力 | - | テキスト | - | - | okuTel | InvoiceRegFormState | 基本情報タブ |
| 24 | FAX | okuFax | FormField | String | 入力 | - | テキスト | - | - | okuFax | InvoiceRegFormState | 基本情報タブ |
| 25 | 邸別メモ1 | teibetuMemo01 | FormField | String | 出力 | - | テキスト | - | - | teibetuMemo01 | InvoiceRegFormState | 基本情報タブ |
| 26 | 邸別メモ2 | teibetuMemo02 | FormField | String | 出力 | - | テキスト | - | - | teibetuMemo02 | InvoiceRegFormState | 基本情報タブ |
| 27 | 邸No | teiNo | FormField | String | 入力 | ○ | テキスト | - | - | teiNo | InvoiceRegFormState | 基本情報タブ |
| 28 | 邸名 | teiNm | FormField | String | 入力 | ○ | テキスト | - | - | teiNm | InvoiceRegFormState | 基本情報タブ |
| 29 | 配送区分 | haisoKbn | FormField | String | 入力 | - | 選択 | - | - | haisoKbn | InvoiceRegFormState | 基本情報タブ |
| 30 | AM/PM | ampm | FormField | String | 入力 | - | 選択 | - | - | ampm | InvoiceRegFormState | 基本情報タブ |
| 31 | 元着区分 | motoTyakuKbn | FormField | String | 入力 | - | 選択 | - | - | motoTyakuKbn | InvoiceRegFormState | 基本情報タブ |
| 32 | 未収区分 | misyuKbn | FormField | String | 入力 | - | 選択 | - | - | misyuKbn | InvoiceRegFormState | 基本情報タブ |
| 33 | 料金区分 | fareKbn | FormField | String | 入力 | - | 選択 | - | - | fareKbn | InvoiceRegFormState | 基本情報タブ |
| 34 | 車種区分 | syasyuKbn | FormField | String | 入力 | - | 選択 | - | - | syasyuKbn | InvoiceRegFormState | 基本情報タブ |
| 35 | 温度区分 | ondoKbn | FormField | String | 入力 | - | 選択 | - | - | ondoKbn | InvoiceRegFormState | 基本情報タブ |
| 36 | 積合区分 | tumiawaseKbn | FormField | String | 入力 | - | 選択 | - | - | tumiawaseKbn | InvoiceRegFormState | 基本情報タブ |
| 37 | 請求個数 | seikyuKosu | FormField | Number | 入力 | - | 数値 | - | - | seikyuKosu | InvoiceRegFormState | 数量・記事タブ |
| 38 | 請求配送物量 | seikyuHaisoButuryo | FormField | Number | 入力 | - | 数値 | - | - | seikyuHaisoButuryo | InvoiceRegFormState | 数量・記事タブ |
| 39 | 重量(kg) | seikyuJuryo | FormField | Number | 入力 | - | 数値 | - | - | seikyuJuryo | InvoiceRegFormState | 数量・記事タブ |
| 40 | 換算立米 | seikyuConvRyubei | FormField | Number | 入力 | - | 数値 | - | - | seikyuConvRyubei | InvoiceRegFormState | 数量・記事タブ |
| 41 | 請求数量 | seikyuSuryo | FormField | Number | 入力 | - | 数値 | - | - | seikyuSuryo | InvoiceRegFormState | 数量・記事タブ |
| 42 | 請求才数 | seikyuSaisu | FormField | Number | 入力 | - | 数値 | - | - | seikyuSaisu | InvoiceRegFormState | 数量・記事タブ |
| 43 | 小口 | seikyuKoguti | FormField | Number | 入力 | - | 数値 | - | - | seikyuKoguti | InvoiceRegFormState | 数量・記事タブ |
| 44 | 請求容積 | seikyuYoseki | FormField | Number | 入力 | - | 数値 | - | - | seikyuYoseki | InvoiceRegFormState | 数量・記事タブ |
| 45 | 指図No | szNo | FormField | String | 入力 | - | テキスト | - | - | szNo | InvoiceRegFormState | 数量・記事タブ |
| 46 | 契約No | kykNo | FormField | String | 入力 | - | テキスト | - | - | kykNo | InvoiceRegFormState | 数量・記事タブ |
| 47 | 記事 | kiji | FormField | String | 入力 | - | テキスト | - | - | kiji | InvoiceRegFormState | 数量・記事タブ |
| 48 | 記事(品名) | kijiHinmei | FormField | String | 入力 | - | テキスト | - | - | kijiHinmei | InvoiceRegFormState | 数量・記事タブ |
| 49 | 業者CD | gyosyaCd | FormField | String | 入力 | - | テキスト | - | - | gyosyaCd | InvoiceRegFormState | 数量・記事タブ |
| 50 | 業者名 | gyosyaNm | FormField | String | 出力 | - | テキスト | - | - | gyosyaNm | InvoiceRegFormState | 数量・記事タブ |
| 51 | 指示車種 | sijiSyasyuCd | FormField | String | 入力 | - | 選択 | - | - | sijiSyasyuCd | InvoiceRegFormState | 数量・記事タブ |
| 52 | 計算区分 | keisanKbn | FormField | String | 入力 | - | 選択 | - | - | keisanKbn | InvoiceRegFormState | 数量・記事タブ |
| 53 | 下払業者CD | haraiGyosyaCd | FormField | String | 入力 | - | テキスト | - | - | haraiGyosyaCd | InvoiceRegFormState | 下払タブ |
| 54 | 下払業者名 | haraiGyosyaNm | FormField | String | 出力 | - | テキスト | - | - | haraiGyosyaNm | InvoiceRegFormState | 下払タブ |
| 55 | 下払号車 | haraiGosyaNo | FormField | String | 入力 | - | テキスト | - | - | haraiGosyaNo | InvoiceRegFormState | 下払タブ |
| 56 | 下払運賃 | haraiFare | FormField | Number | 入力 | - | 金額 | - | - | haraiFare | InvoiceRegFormState | 下払タブ |
| 57 | 下払高速 | haraiHighwayFee | FormField | Number | 入力 | - | 金額 | - | - | haraiHighwayFee | InvoiceRegFormState | 下払タブ |
| 58 | 下払駐車 | haraiParkingFee | FormField | Number | 入力 | - | 金額 | - | - | haraiParkingFee | InvoiceRegFormState | 下払タブ |
| 59 | 下払その他 | haraiOtherFee | FormField | Number | 入力 | - | 金額 | - | - | haraiOtherFee | InvoiceRegFormState | 下払タブ |
| 60 | 下払合計 | haraiTotal | FormField | Number | 出力 | - | 金額 | - | - | haraiTotal | InvoiceRegFormState | 下払タブ |
| 61 | 請求運賃 | seikyuFare | FormField | Number | 入力 | - | 金額 | - | - | seikyuFare | InvoiceRegFormState | 運賃計算タブ |
| 62 | 高速代 | highwayFee | FormField | Number | 入力 | - | 金額 | - | - | highwayFee | InvoiceRegFormState | 運賃計算タブ |
| 63 | 駐車代 | parkingFee | FormField | Number | 入力 | - | 金額 | - | - | parkingFee | InvoiceRegFormState | 運賃計算タブ |
| 64 | その他 | otherFee | FormField | Number | 入力 | - | 金額 | - | - | otherFee | InvoiceRegFormState | 運賃計算タブ |
| 65 | 割増/割引 | discountFee | FormField | Number | 入力 | - | 金額 | - | - | discountFee | InvoiceRegFormState | 運賃計算タブ |
| 66 | 合計 | seikyuTotal | FormField | Number | 出力 | - | 金額 | - | - | seikyuTotal | InvoiceRegFormState | 運賃計算タブ |
| 67 | 拡張記事1 | kiji01 | FormField | String | 入力 | - | テキスト | - | - | kiji01 | InvoiceRegFormState | 拡張記事タブ |
| 68 | 拡張記事2 | kiji02 | FormField | String | 入力 | - | テキスト | - | - | kiji02 | InvoiceRegFormState | 拡張記事タブ |
| 69 | 拡張記事3 | kiji03 | FormField | String | 入力 | - | テキスト | - | - | kiji03 | InvoiceRegFormState | 拡張記事タブ |
| 70 | 拡張記事4 | kiji04 | FormField | String | 入力 | - | テキスト | - | - | kiji04 | InvoiceRegFormState | 拡張記事タブ |
| 71 | 拡張記事5 | kiji05 | FormField | String | 入力 | - | テキスト | - | - | kiji05 | InvoiceRegFormState | 拡張記事タブ |
| 72 | 拡張記事6 | kiji06 | FormField | String | 入力 | - | テキスト | - | - | kiji06 | InvoiceRegFormState | 拡張記事タブ |
| 73 | 荷主情報 | ninushiInfo | FormField | String | 入力 | - | テキスト | - | - | ninushiInfo | InvoiceRegFormState | 拡張記事タブ |

#### 1.4.2 送り状一覧 DataGrid

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 選択 | selected | DataGridColumn | Boolean | 入出力 | - | チェック | - | - | selected | InvoiceRegGridRow | DOM headerは空文字 |
| 2 | 出荷日 | syukabi | DataGridColumn | Date | 出力 | - | 日付 | - | - | syukabi | InvoiceRegGridRow | DOM header |
| 3 | 搬入日 | gnbHnybi | DataGridColumn | Date | 出力 | - | 日付 | - | - | gnbHnybi | InvoiceRegGridRow | DOM header |
| 4 | 納期 | noki | DataGridColumn | Date | 出力 | - | 日付 | - | - | noki | InvoiceRegGridRow | DOM header |
| 5 | 作業日 | sagyobi | DataGridColumn | Date | 出力 | - | 日付 | - | - | sagyobi | InvoiceRegGridRow | DOM header |
| 6 | 荷主CD | ninuCd | DataGridColumn | String | 出力 | - | テキスト | - | - | ninuCd | InvoiceRegGridRow | DOM header |
| 7 | 寄託者CD | kitaCd | DataGridColumn | String | 出力 | - | テキスト | - | - | kitaCd | InvoiceRegGridRow | DOM header |
| 8 | 荷主名 | ninuNm | DataGridColumn | String | 出力 | - | テキスト | - | - | ninuNm | InvoiceRegGridRow | DOM header |
| 9 | 送り先CD | okuCd | DataGridColumn | String | 出力 | - | テキスト | - | - | okuCd | InvoiceRegGridRow | DOM header |
| 10 | 送り先名 | okuNm | DataGridColumn | String | 出力 | - | テキスト | - | - | okuNm | InvoiceRegGridRow | DOM header |
| 11 | 送り先住所 | okuAdr | DataGridColumn | String | 出力 | - | テキスト | - | - | okuAdr | InvoiceRegGridRow | DOM header |
| 12 | 郵便番号 | zipCd | DataGridColumn | String | 出力 | - | テキスト | - | - | zipCd | InvoiceRegGridRow | DOM header |
| 13 | 品種CD | seikyuHinsyuCd | DataGridColumn | String | 出力 | - | テキスト | - | - | seikyuHinsyuCd | InvoiceRegGridRow | DOM header |
| 14 | 指図No | szNo | DataGridColumn | String | 出力 | - | テキスト | - | - | szNo | InvoiceRegGridRow | DOM header |
| 15 | 契約No | kykNo | DataGridColumn | String | 出力 | - | テキスト | - | - | kykNo | InvoiceRegGridRow | DOM header |
| 16 | 記事 | kiji | DataGridColumn | String | 出力 | - | テキスト | - | - | kiji | InvoiceRegGridRow | DOM header |
| 17 | 個数 | seikyuKosu | DataGridColumn | Number | 出力 | - | 数値 | - | - | seikyuKosu | InvoiceRegGridRow | DOM header |
| 18 | 重量 | seikyuJuryo | DataGridColumn | Number | 出力 | - | 数値 | - | - | seikyuJuryo | InvoiceRegGridRow | DOM header |
| 19 | 数量 | seikyuSuryo | DataGridColumn | Number | 出力 | - | 数値 | - | - | seikyuSuryo | InvoiceRegGridRow | DOM header |
| 20 | 業者CD | gyosyaCd | DataGridColumn | String | 出力 | - | テキスト | - | - | gyosyaCd | InvoiceRegGridRow | DOM header |
| 21 | 業者名 | gyosyaNm | DataGridColumn | String | 出力 | - | テキスト | - | - | gyosyaNm | InvoiceRegGridRow | DOM header |
| 22 | 配送区分 | haisoKbn | DataGridColumn | String | 出力 | - | テキスト | - | - | haisoKbn | InvoiceRegGridRow | DOM header |
| 23 | エラー | errMsg | DataGridColumn | String | 出力 | - | テキスト | - | - | errMsg | InvoiceRegGridRow | DOM header |

##### 旧: 入力フォーム - 基本情報エリア (Basic Info)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 請求先CD | autoCompleteComboBoxNinukitaCd | AutoCompleteComboBox | String | 入力 | ○ | ninukitaCd + tokuisakiRk | - | 必須。CAutoCompleteComboBoxValidator。リストデータ必須 | ninukitaCd | MTB215_TOKUISAKI | W:300。荷主CD+寄託者CD |
| 2 | 荷主CD | textInputNinuCd | TextInput | String | 出力 | - | テキスト | 4 | - | ninuCd | MTB217_BUZAI | W:30。disabled。請求先CD選択時に自動設定 |
| 3 | 寄託者CD | textInputKitaCd | TextInput | String | 出力 | - | テキスト | 6 | - | kitaCd | MTB215_TOKUISAKI | W:60。disabled。請求先CD選択時に自動設定 |
| 4 | 荷主名 | textInputNinuNm | TextInput | String | 出力 | - | テキスト | 30 | - | ninuNm | MTB215_TOKUISAKI | W:380。disabled |
| 5 | 部材 | comboBoxBuzaiLrgCd | DropDownList | String | 入力 | ○ | buzaiLrgBnriCd + buzaiLrgBnriNm | - | 必須。CDropDownListValidator | buzaiLrgBnriCd | MTB600_BUZAI_CTL | W:150 |
| 6 | 品種 | comboBoxSeikyuHinsyuCd | DropDownList | String | 入力 | ○ | hinsyuCd + hinsyuNm | - | 必須。CDropDownListValidator | hinsyuCd | MTB600_BUZAI_CTL / KeiyakuModel | W:300。部材選択に連動 |
| 7 | 登録区分 | radioButtonGroupOkuEntKbn | RadioButtonGroup | String | 入力 | ○ | 通常/引取り/回収/キャンセル | - | デフォルト:通常 | okuEntKbn | MTB010_CODE_MGR | キャンセル選択時にキャンセル率NumericStepper表示 |
| 8 | キャンセル率 | numericStepperCancelRate | NumericStepper | Number | 入力 | - | 数値右寄せ | 3 | max:999 | cancelRate | InvoiceRegFormState | キャンセル選択時のみvisible |
| 9 | 下払品種更新 | radioButtonGroupHaraiHinsyuUpdate | RadioButtonGroup | String | 入力 | - | する/しない | - | デフォルト:する | haraiHinsyuUpdate | InvoiceRegFormState | - |

##### 旧: 入力フォーム - 日付・発地区エリア (Date & Origin)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 10 | 送り状№ | textInputOkuNo | TextInput | String | 出力 | - | テキスト | - | - | okuNo | TB103_OKURIJO | W:90。disabled。編集モード時のみ表示 |
| 11 | 出荷日 | dateFieldSyukabi | DateField | Date | 入力 | ○ | 日付(yyyy/MM/dd) | - | 必須。CDateValidator | syukabi | TB103_OKURIJO | W:80。editable |
| 12 | 搬入日 | dateFieldGenbaHanyubi | DateField | Date | 入力 | ○ | 日付(yyyy/MM/dd) | - | 必須。CDateValidator | genbaHanyubi | TB103_OKURIJO | W:80。editable |
| 13 | 納期 | dateFieldNokibi | DateField | Date | 入力 | ○ | 日付(yyyy/MM/dd) | - | 必須。CDateValidator | nokibi | TB103_OKURIJO | W:80。editable |
| 14 | 作業日 | dateFieldSagyobi | DateField | Date | 入力 | ○ | 日付(yyyy/MM/dd) | - | 必須。CDateValidator | sagyobi | TB103_OKURIJO | W:80。editable |
| 15 | 発地区CD | autoCompleteComboBoxHatuTikuCd | AutoCompleteComboBox | String | 入力 | ○ | jisCode + keyCityName | - | 必須。CAutoCompleteComboBoxValidator。リストデータ必須 | hatuTikuCd | MTB253_TUMITI | W:200 |

##### 旧: 入力フォーム - 積地エリア (Loading Place)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 16 | 積地CD | autoCompleteComboBoxTumitiCd | AutoCompleteComboBox | String | 入力 | - | tumitiCd + tumitiNm | - | CAutoCompleteComboBoxValidator | tumitiCd | MTB253_TUMITI | W:250 |
| 17 | 積地地区CD | autoCompleteComboBoxTumitiTikuCd | AutoCompleteComboBox | String | 入力 | - | jisCode + keyCityName | - | リストデータ必須(required=false) | tumitiTikuCd | MTB253_TUMITI | W:200 |
| 18 | 積地住所 | textInputTumitiAdr | TextInput | String | 入力 | - | テキスト | 120 | - | tumitiAdr | MTB253_TUMITI | W:600 |

##### 旧: 入力フォーム - 送り先情報エリア (Destination Info)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 19 | 送り先CD | autoCompleteComboBoxOkurisakiCd | AutoCompleteComboBox | String | 入力 | ○ | kitaCd + tokuisakiNmKj | - | 必須。CAutoCompleteComboBoxValidator | okurisakiCd | MTB215_TOKUISAKI | W:300。CByteArrayValidator maxByte:30。CRegExpValidator 半角英数+ハイフン+スペース |
| 20 | マスタ検索 | checkBoxSearchOkurisaki | CheckBox | Boolean | 入力 | - | チェックボックス | - | - | searchOkurisakiKbn | InvoiceRegFormState | ONの場合、送り先CDをマスタから検索 |
| 21 | 送り先名 | textInputOkurisakiNm | TextInput | String | 入力 | ○ | テキスト | 128 | CByteArrayValidator maxByte:256 | okurisakiNm | MTB215_TOKUISAKI | W:380 |
| 22 | 荷主指定地区CD | autoCompleteComboBoxOkurisakiTikuCd | AutoCompleteComboBox | String | 入力 | ○ | jisCode + keyCityName | - | 必須。CAutoCompleteComboBoxValidator。リストデータ必須 | okurisakiTikuCd | MTB253_TUMITI | W:200 |
| 23 | 郵便番号 | textInputOkurisakiZipCd | TextInput | String | 入力 | - | 半角数値 | 7 | CZipCodeValidator | okurisakiZipCd | InvoiceRegFormState | W:70。restrict:halfWidthNumberOnly |
| 24 | 運賃計算地区CD | textInputChangeOkurisakiTikuCd | TextInput | String | 入力 | - | 半角数値5桁 | 5 | CRegExpValidator ^[0-9]{5}$ | changeOkurisakiTikuCd | InvoiceRegFormState | W:50。restrict:halfWidthNumberOnly |
| 25 | 住所 | textInputOkurisakiAdr | TextInput | String | 入力 | ○ | テキスト | 120 | CByteArrayValidator maxByte:240 | okurisakiAdr | MTB215_TOKUISAKI | W:600 |
| 26 | TEL | textInputOkurisakiTel | TextInput | String | 入力 | - | 電話番号 | 20 | CPhoneNumberValidator | okurisakiTel | MTB215_TOKUISAKI | W:105。restrict:halfWidthNumberMinusOnly |
| 27 | FAX | textInputOkurisakiFax | TextInput | String | 入力 | - | FAX番号 | 13 | CPhoneNumberValidator | okurisakiFax | MTB215_TOKUISAKI | W:105。restrict:halfWidthNumberMinusOnly |
| 28 | 邸別メモ1 | textInputTeibetuMemo01 | TextInput | String | 出力 | - | 全角 | 128 | CByteArrayValidator maxByte:256 | teibetuMemo01 | MTB215_TOKUISAKI | W:300。disabled |
| 29 | 邸別メモ2 | textInputTeibetuMemo02 | TextInput | String | 出力 | - | 全角 | 128 | CByteArrayValidator maxByte:256 | teibetuMemo02 | MTB215_TOKUISAKI | W:300。disabled |

##### 旧: 入力フォーム - 邸情報エリア (Contract Info)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 30 | 邸№ | textInputTeiNo | TextInput | String | 入力 | ○ | 半角 | 30 | 必須。CByteArrayValidator maxByte:30 | teiNo | TB103_OKURIJO | W:85。restrict:halfWidthAll |
| 31 | 邸名 | textInputTeiNmKj | TextInput | String | 入力 | ○ | テキスト | 128 | 必須。CByteArrayValidator maxByte:256 | teiNmKj | TB103_OKURIJO | W:375 |

##### 旧: 入力フォーム - 請求物量エリア (Billing Quantity)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 32 | 請求個数 | textInputSeikyuKosu | TextInput | Number | 入力 | ○ | 数値右寄せ | 5 | 必須。CNumberValidator precision:0 max:99999 | seikyuKosu | TB103_OKURIJO | W:50。format:number |
| 33 | 請求配送物量 | textInputSeikyuHaisoButuryo | TextInput | Decimal | 入力 | - | 小数右寄せ | 10 | CNumberValidator precision:3 max:9999999.999 | seikyuHaisoButuryo | TB103_OKURIJO | W:95。format:decimal |
| 34 | 請求重量 | textInputSeikyuJuryo | TextInput | Decimal | 入力 | - | 小数右寄せ | 10 | CNumberValidator precision:3 max:9999999.999 | seikyuJuryo | TB103_OKURIJO | W:95。format:decimal |
| 35 | 請求立米 | textInputSeikyuConvRyubei | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 10 | 必須。CNumberValidator precision:3 max:9999999.999 | seikyuConvRyubei | TB103_OKURIJO | W:95。format:decimal |
| 36 | 請求数量 | textInputSeikyuSuryo | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 10 | 必須。CNumberValidator precision:3 max:9999999.999 | seikyuSuryo | TB103_OKURIJO | W:95。format:decimal |
| 37 | 請求才数 | textInputSeikyuSaisu | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 10 | 必須。CNumberValidator precision:3 max:9999999.999 | seikyuSaisu | TB103_OKURIJO | W:95。format:decimal |
| 38 | 請求個口 | textInputSeikyuKoguti | TextInput | Number | 入力 | ○ | 数値右寄せ | 5 | 必須。CNumberValidator precision:0 max:99999 | seikyuKoguti | TB103_OKURIJO | W:50。format:number |
| 39 | 請求容積 | textInputSeikyuYoseki | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 9 | 必須。CNumberValidator precision:3 max:999999.999 | seikyuYoseki | TB103_OKURIJO | W:90。format:decimal |

##### 旧: 入力フォーム - 下払物量エリア (Subcontract Quantity)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 40 | 下払個数 | textInputHaraiKosu | TextInput | Number | 入力 | ○ | 数値右寄せ | 5 | 必須。CNumberValidator precision:0 max:99999 | haraiKosu | TB103_OKURIJO | W:50。format:number |
| 41 | 下払配送物量 | textInputHaraiHaisoButuryo | TextInput | Decimal | 入力 | - | 小数右寄せ | 10 | CNumberValidator precision:3 max:9999999.999 | haraiHaisoButuryo | TB103_OKURIJO | W:95。format:decimal |
| 42 | 下払重量 | textInputHaraiJuryo | TextInput | Decimal | 入力 | - | 小数右寄せ | 10 | CNumberValidator precision:3 max:9999999.999 | haraiJuryo | TB103_OKURIJO | W:95。format:decimal |
| 43 | 下払立米 | textInputHaraiJituRyubei | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 10 | 必須。CNumberValidator precision:3 max:9999999.999 | haraiJituRyubei | TB103_OKURIJO | W:95。format:decimal |
| 44 | 下払数量 | textInputHaraiSuryo | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 10 | 必須。CNumberValidator precision:3 max:9999999.999 | haraiSuryo | TB103_OKURIJO | W:95。format:decimal |
| 45 | 下払才数 | textInputHaraiSaisu | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 10 | 必須。CNumberValidator precision:3 max:9999999.999 | haraiSaisu | TB103_OKURIJO | W:95。format:decimal |
| 46 | 下払個口 | textInputHaraiKoguti | TextInput | Number | 入力 | ○ | 数値右寄せ | 5 | 必須。CNumberValidator precision:0 max:99999 | haraiKoguti | TB103_OKURIJO | W:50。format:number |
| 47 | 下払容積 | textInputHaraiYoseki | TextInput | Decimal | 入力 | ○ | 小数右寄せ | 9 | 必須。CNumberValidator precision:3 max:999999.999 | haraiYoseki | TB103_OKURIJO | W:90。format:decimal |

##### 旧: 入力フォーム - 配送・記事エリア (Delivery & Notes)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 48 | 記事 | textInputHaisyaKiji01 | TextInput | String | 入力 | - | テキスト | 40 | CStringValidator maxLength:40 | haisyaKiji01 | TB103_OKURIJO | W:320 |
| 49 | 記事(品名) | textInputHaisyaKiji02 | TextInput | String | 入力 | - | テキスト | 40 | CStringValidator maxLength:40 | haisyaKiji02 | TB103_OKURIJO | W:320 |
| 50 | 備考 | textInputBiko | TextInput | String | 入力 | - | テキスト | 128 | CStringValidator maxLength:128 | biko | TB103_OKURIJO | W:375 |
| 51 | 配送区分 | comboBoxHaisoKbn | DropDownList | String | 入力 | ○ | cd + cdNm | - | 必須。CDropDownListValidator | haisoKbn | MTB010_CODE_MGR | W:120 |
| 52 | 指示車種 | autoCompleteComboBoxSijiSyasyu | AutoCompleteComboBox | String | 入力 | ○ | syasyuCd + syasyuNm | - | 必須。CAutoCompleteComboBoxValidator。リストデータ必須 | sijiSyasyuCd | MTB224_SYASYU | - |
| 53 | 業者CD | autoCompleteComboBoxGyosyaCd | AutoCompleteComboBox | String | 入力 | - | gyosyaCd + gyosyaNm | - | CAutoCompleteComboBoxValidator(required=false)。リストデータ必須 | gyosyaCd | MTB221_HAISO_GYOSYA | W:290 |
| 54 | 業者送り状No | textInputGyosyaOkuNo | TextInput | String | 出力 | - | 半角英数 | 20 | - | gyosyaOkuNo | TB103_OKURIJO | W:190。disabled |

##### 旧: 入力フォーム - 時間指定・号車エリア (Time & Vehicle)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 55 | 時間指定(AM/PM/指定無) | radioButtonGroupAmpm | RadioButtonGroup | String | 入力 | - | AM/PM/指定無 | - | デフォルト:指定無 | ampm | MTB010_CODE_MGR | - |
| 56 | 開始時間 | textInputHanyutmFrom | TimeField | String | 入力 | - | 時刻(HHMM) | 4 | CTimeFieldValidator | hanyutmFrom | TB103_OKURIJO | - |
| 57 | 終了時間 | textInputHanyutmTo | TimeField | String | 入力 | - | 時刻(HHMM) | 4 | CTimeFieldValidator | hanyutmTo | TB103_OKURIJO | - |
| 58 | 号車No | textInputGosyaNo | TextInput | String | 入力 | ○ | 半角英数 | 9 | 必須。CStringValidator | gosyaNo | MTB222_GOSYA | W:64。restrict:halfWidthCharacterOnly |
| 59 | 運行回数 | textInputUnkoKaisu | TextInput | Number | 入力 | ○ | 数値右寄せ | 2 | 必須。CStringValidator | unkoKaisu | TB103_OKURIJO | W:40。restrict:halfWidthNumberOnly |
| 60 | 積込日 | dateFieldTumikomibi | DateField | Date | 入力 | - | 日付(yyyy/MM/dd) | - | CDateValidator | tumikomibi | TB103_OKURIJO | W:80 |
| 61 | 復荷 | checkboxFukuni | CheckBox | Boolean | 入力 | - | チェックボックス | - | - | fukuniFlg | TB103_OKURIJO | - |

##### 旧: 入力フォーム - 荷送人・運賃・料金区分エリア (Sender & Fare)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 62 | 部門CD | textInputBumonCd | TextInput | String | 入力 | - | 半角 | 9 | - | bumonCd | TB103_OKURIJO | W:70 |
| 63 | チャータ№ | textInputCharterNo | TextInput | String | 入力 | - | テキスト | 3 | - | charterNo | TB103_OKURIJO | W:70 |
| 64 | チャータトン | textInputCharterTon | TextInput | Number | 入力 | - | 数値 | 5 | - | charterTon | TB103_OKURIJO | W:70。restrict:halfWidthNumberOnly |
| 65 | 荷送人CD | textInputNiokuriCd | TextInput | String | 入力 | - | 半角 | 10 | - | niokuriCd | MTB215_TOKUISAKI | W:80 |
| 66 | 荷送人名 | textInputNiokuriNm | TextInput | String | 入力 | - | テキスト | 25 | CStringValidator | niokuriNm | MTB215_TOKUISAKI | W:320 |
| 67 | 荷送人地区CD | textInputNiokuriTikuCd | TextInput | String | 入力 | - | 半角数値 | 5 | CStringValidator | niokuriTikuCd | InvoiceRegFormState | W:50。restrict:halfWidthNumberOnly |
| 68 | 荷送人住所 | textInputNiokuriAdr | TextInput | String | 入力 | - | テキスト | 45 | CStringValidator | niokuriAdr | InvoiceRegFormState | W:600 |
| 69 | 車上運賃 | textInputFareSyajyo | TextInput | Number | 入力 | - | 数値 | 7 | - | fareSyajyo | TB401_OKURIJO_FARE | W:70。restrict:halfWidthNumberOnly |
| 70 | 集荷料金 | textInputFareCollect | TextInput | Number | 入力 | - | 数値 | 7 | - | fareCollect | TB401_OKURIJO_FARE | W:70 |
| 71 | 配達料金 | textInputFareHaitatu | TextInput | Number | 入力 | - | 数値 | 7 | - | fareHaitatu | TB401_OKURIJO_FARE | W:70 |
| 72 | 中継料金 | textInputFareTyukei | TextInput | Number | 入力 | - | 数値 | 7 | - | fareTyukei | TB401_OKURIJO_FARE | W:70 |
| 73 | 発地地区割増料金 | textInputFareHatuTikuMasi | TextInput | Number | 入力 | - | 数値 | 7 | - | fareHatuTikuMasi | TB401_OKURIJO_FARE | W:70 |
| 74 | 着地地区割増料金 | textInputFareTyakuTikuMasi | TextInput | Number | 入力 | - | 数値 | 7 | - | fareTyakuTikuMasi | TB401_OKURIJO_FARE | W:70 |
| 75 | 発地冬季割増料金 | textInputFareHatuToukiMasi | TextInput | Number | 入力 | - | 数値 | 7 | - | fareHatuToukiMasi | TB401_OKURIJO_FARE | W:70 |
| 76 | 着地冬季割増料金 | textInputFareTyakuToukiMasi | TextInput | Number | 入力 | - | 数値 | 7 | - | fareTyakuToukiMasi | TB401_OKURIJO_FARE | W:70 |
| 77 | 保険料金 | textInputFareHoken | TextInput | Number | 入力 | - | 数値 | 7 | - | fareHoken | TB401_OKURIJO_FARE | W:70 |
| 78 | 代引手数料金 | textInputFareDaibikiTesu | TextInput | Number | 入力 | - | 数値 | 7 | - | fareDaibikiTesu | TB401_OKURIJO_FARE | W:70 |
| 79 | フェリー料金 | textInputFareFerry | TextInput | Number | 入力 | - | 数値 | 7 | - | fareFerry | TB401_OKURIJO_FARE | W:70 |
| 80 | その他料金1 | textInputFareOther01 | TextInput | Number | 入力 | - | 数値 | 7 | - | fareOther01 | TB401_OKURIJO_FARE | W:70 |
| 81 | その他料金2 | textInputFareOther02 | TextInput | Number | 入力 | - | 数値 | 7 | - | fareOther02 | TB401_OKURIJO_FARE | W:70 |
| 82 | その他料金3 | textInputFareOther03 | TextInput | Number | 入力 | - | 数値 | 7 | - | fareOther03 | TB401_OKURIJO_FARE | W:70 |
| 83 | 立替先CD | textInputTatekaeCd | TextInput | String | 入力 | - | 半角 | 8 | - | tatekaeCd | MTB215_TOKUISAKI | W:70 |
| 84 | 立替金額 | textInputTatekaeFare | TextInput | Number | 入力 | - | 数値 | 7 | - | tatekaeFare | TB401_OKURIJO_FARE | W:70 |
| 85 | 出荷倉庫 | textInputSyukaSokoCd | TextInput | String | 入力 | - | 半角 | 200 | - | syukaSokoCd | MTB253_TUMITI | W:70 |
| 86 | 輸送区分 | comboBoxYusoKbn | DropDownList | String | 入力 | - | cd + cdNm | - | - | yusoKbn | MTB010_CODE_MGR | W:120 |
| 87 | 元着区分 | comboBoxMotoTyakuKbn | DropDownList | String | 入力 | ○ | cd + cdNm | - | 必須。CDropDownListValidator | motoTyakuKbn | MTB010_CODE_MGR | W:120 |
| 88 | 未収区分 | comboBoxMisyuKbn | DropDownList | String | 入力 | ○ | cd + cdNm | - | 必須。CDropDownListValidator | misyuKbn | MTB010_CODE_MGR | W:120 |
| 89 | 計算区分 | comboBoxFareKbn | DropDownList | String | 入力 | ○ | cd + cdNm | - | 必須。CDropDownListValidator | fareKbn | MTB010_CODE_MGR | W:120 |

##### 旧: 入力フォーム - メール・代引・拡張エリア (Extended Info)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 90 | 送り先メールアドレス | textInputOkurisakiMailAdr | TextInput | String | 入力 | - | 半角 | 100 | - | okurisakiMailAdr | TB103_OKURIJO | W:352。restrict:halfWidthAll |
| 91 | 代引区分 | comboBoxDaibikiKbn | DropDownList | String | 入力 | - | cd + cdNm | - | - | daibikiKbn | MTB010_CODE_MGR | W:120 |
| 92 | 代引金額 | textInputDaibikiCost | TextInput | Number | 入力 | - | 数値 | 7 | - | daibikiCost | TB103_OKURIJO | W:120。disabled |
| 93 | 取扱注意 | comboBoxHandlingWarn | DropDownList | String | 入力 | - | cd + cdNm | - | - | handlingWarn | MTB010_CODE_MGR | W:120 |
| 94 | 拡張記事1 | textInputExtKiji1 | TextInput | String | 入力 | - | テキスト | 30 | - | extKiji1 | TB103_OKURIJO | W:260 |
| 95 | 拡張記事2 | textInputExtKiji2 | TextInput | String | 入力 | - | テキスト | 30 | - | extKiji2 | TB103_OKURIJO | W:260 |
| 96 | 拡張記事3 | textInputExtKiji3 | TextInput | String | 入力 | - | テキスト | 30 | - | extKiji3 | TB103_OKURIJO | W:260 |
| 97 | 拡張記事4 | textInputExtKiji4 | TextInput | String | 入力 | - | テキスト | 30 | - | extKiji4 | TB103_OKURIJO | W:260 |
| 98 | 拡張記事5 | textInputExtKiji5 | TextInput | String | 入力 | - | テキスト | 30 | - | extKiji5 | TB103_OKURIJO | W:260 |
| 99 | 拡張記事6 | textInputExtKiji6 | TextInput | String | 入力 | - | テキスト | 30 | - | extKiji6 | TB103_OKURIJO | W:260 |
| 100 | 記事内容1 | textInputKijiBody01 | TextInput | String | 入力 | - | テキスト | 30 | - | kijiBody01 | TB103_OKURIJO | W:260。活性化条件リストで制御 |
| 101 | 記事内容2 | textInputKijiBody02 | TextInput | String | 入力 | - | テキスト | 30 | - | kijiBody02 | TB103_OKURIJO | W:260。活性化条件リストで制御 |
| 102 | 記事内容3 | textInputKijiBody03 | TextInput | String | 入力 | - | テキスト | 30 | - | kijiBody03 | TB103_OKURIJO | W:260。活性化条件リストで制御 |

##### 旧: 一覧グリッド (Data Grid)

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | (チェック) | - | GridColumn | Boolean | 入力 | - | チェックボックス | - | - | isSelected | InvoiceRegFormState | W:20。sortable:false。行選択用 |
| 2 | (編集) | - | GridColumn | Button | 入力 | - | ボタン | - | - | editButtonLabel | InvoiceRegFormState | W:55。sortable:false。行編集ボタン |
| 3 | (明細) | - | GridColumn | Button | 入力 | - | ボタン | - | - | detailAddButtonLabel | InvoiceRegFormState | W:55。sortable:false。明細追加ボタン |
| 4 | 送り状№ | - | GridColumn | String | 出力 | - | テキスト | - | - | okuNo | TB103_OKURIJO | W:80 |
| 5 | 登録区分 | - | GridColumn | String | 出力 | - | テキスト | - | - | okuEntKbnNm | MTB010_CODE_MGR | W:75 |
| 6 | 出荷日 | - | GridColumn | Date | 出力 | - | 日付 | - | - | syukabi | TB103_OKURIJO | W:75。format:date |
| 7 | 搬入日 | - | GridColumn | Date | 出力 | - | 日付 | - | - | genbaHanyubi | TB103_OKURIJO | W:75。format:date |
| 8 | 納期 | - | GridColumn | Date | 出力 | - | 日付 | - | - | nokibi | TB103_OKURIJO | W:75。format:date |
| 9 | 作業日 | - | GridColumn | Date | 出力 | - | 日付 | - | - | sagyobi | TB103_OKURIJO | W:75。format:date |
| 10 | 発地区CD | - | GridColumn | String | 出力 | - | テキスト | - | - | showHatuTikuCd | TB103_OKURIJO | W:85 |
| 11 | 荷主CD | - | GridColumn | String | 出力 | - | テキスト | - | - | ninuCd | TB103_OKURIJO | W:55 |
| 12 | 寄託者CD | - | GridColumn | String | 出力 | - | テキスト | - | - | kitaCd | TB103_OKURIJO | W:60 |
| 13 | 荷主名 | - | GridColumn | String | 出力 | - | テキスト | - | - | ninuNm | MTB215_TOKUISAKI | W:100 |
| 14 | 品種 | - | GridColumn | String | 出力 | - | テキスト | - | - | showHinsyuCd | MTB600_BUZAI_CTL | W:65 |
| 15 | 送り先CD | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiCd | TB103_OKURIJO | W:60 |
| 16 | 送り先名 | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiNm | TB103_OKURIJO | W:100 |
| 17 | 送り先住所 | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiAdr | TB103_OKURIJO | W:100 |
| 18 | 郵便番号 | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiZipCd | TB103_OKURIJO | W:60 |
| 19 | 荷主指定地区CD | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiTikuCd | TB103_OKURIJO | W:85 |
| 20 | 運賃計算地区CD | - | GridColumn | String | 出力 | - | テキスト | - | - | changeOkurisakiTikuCd | TB103_OKURIJO | W:85 |
| 21 | TEL | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiTel | TB103_OKURIJO | W:100 |
| 22 | FAX | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiFax | TB103_OKURIJO | W:100 |
| 23 | 契約№ | - | GridColumn | String | 出力 | - | テキスト | - | - | teiNo | TB103_OKURIJO | W:80 |
| 24 | 記事 | - | GridColumn | String | 出力 | - | テキスト | - | - | haisyaKiji01 | TB103_OKURIJO | W:100 |
| 25 | 記事(品名) | - | GridColumn | String | 出力 | - | テキスト | - | - | haisyaKiji02 | TB103_OKURIJO | W:100 |
| 26 | 備考 | - | GridColumn | String | 出力 | - | テキスト | - | - | biko | TB103_OKURIJO | W:100 |
| 27 | 個数 | - | GridColumn | Number | 出力 | - | 数値右寄せ | - | - | seikyuKosu | TB103_OKURIJO | W:50。format:number |
| 28 | 配送物量 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuHaisoButuryo | TB103_OKURIJO | W:50。format:decimal |
| 29 | 重量 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuJuryo | TB103_OKURIJO | W:50。format:decimal |
| 30 | 立米 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuConvRyubei | TB103_OKURIJO | W:50。format:decimal |
| 31 | 数量 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuSuryo | TB103_OKURIJO | W:50。format:decimal |
| 32 | 才数 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuSaisu | TB103_OKURIJO | W:50。format:decimal |
| 33 | 個口 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuKoguti | TB103_OKURIJO | W:50。format:decimal |
| 34 | 容積 | - | GridColumn | Decimal | 出力 | - | 小数右寄せ | - | - | seikyuYoseki | TB103_OKURIJO | W:50。format:decimal |
| 35 | 業者CD | - | GridColumn | String | 出力 | - | テキスト | - | - | gyosyaCd | MTB221_HAISO_GYOSYA | W:60 |
| 36 | 業者名 | - | GridColumn | String | 出力 | - | テキスト | - | - | gyosyaNm | MTB221_HAISO_GYOSYA | W:100 |
| 37 | 業者送り状No | - | GridColumn | String | 出力 | - | テキスト | - | - | gyosyaOkuNo | TB103_OKURIJO | W:100 |
| 38 | 配送区分 | - | GridColumn | String | 出力 | - | テキスト | - | - | haisoKbn | MTB010_CODE_MGR | W:60 |
| 39 | 指示車種 | - | GridColumn | String | 出力 | - | テキスト | - | - | sijiSyasyuNm | MTB224_SYASYU | W:80 |
| 40 | AM/PM | - | GridColumn | String | 出力 | - | テキスト | - | - | showAmpm | MTB010_CODE_MGR | W:60 |
| 41 | 開始時間 | - | GridColumn | String | 出力 | - | 時刻 | - | - | hanyutmFrom | TB103_OKURIJO | W:60。format:time |
| 42 | 終了時間 | - | GridColumn | String | 出力 | - | 時刻 | - | - | hanyutmTo | TB103_OKURIJO | W:60。format:time |
| 43 | 号車No | - | GridColumn | String | 出力 | - | テキスト | - | - | gosyaNo | MTB222_GOSYA | W:75 |
| 44 | 運行回数 | - | GridColumn | Number | 出力 | - | 数値右寄せ | - | - | unkoKaisu | TB103_OKURIJO | W:75 |
| 45 | 積込日 | - | GridColumn | Date | 出力 | - | 日付 | - | - | tumikomibi | TB103_OKURIJO | W:75。format:date |
| 46 | 復荷 | - | GridColumn | String | 出力 | - | テキスト | - | - | showFukuniFlg | MTB010_CODE_MGR | W:40 |
| 47 | 積地CD | - | GridColumn | String | 出力 | - | テキスト | - | - | syukaSokoCd | MTB253_TUMITI | W:60 |
| 48 | 積地名 | - | GridColumn | String | 出力 | - | テキスト | - | - | syukaSokoNm | MTB253_TUMITI | W:100 |
| 49 | 積地住所 | - | GridColumn | String | 出力 | - | テキスト | - | - | syukaSokoAdr | MTB253_TUMITI | W:100 |
| 50 | 積地地区CD | - | GridColumn | String | 出力 | - | テキスト | - | - | syukaSokoTikuCd | MTB253_TUMITI | W:85 |
| 51 | 送り先メールアドレス | - | GridColumn | String | 出力 | - | テキスト | - | - | okurisakiMailAdr | TB103_OKURIJO | W:140 |
| 52 | 代引区分 | - | GridColumn | String | 出力 | - | テキスト | - | - | showDaibikiKbn | MTB010_CODE_MGR | W:75 |
| 53 | 代引金額 | - | GridColumn | Number | 出力 | - | 通貨(JPY)右寄せ | - | - | daibikiCost | TB103_OKURIJO | W:75。format:currencyJPY。sortable:false |
| 54 | 取扱注意 | - | GridColumn | String | 出力 | - | テキスト | - | - | showHandlingWarn | MTB010_CODE_MGR | W:75 |
| 55 | 明細No | - | GridColumn | Number | - | - | - | - | - | detailNo | TB103_OKURIJO | W:30。visible:false |
| 56 | 拡張記事1 | - | GridColumn | String | 出力 | - | テキスト | - | - | extKiji1 | TB103_OKURIJO | W:130 |
| 57 | 拡張記事2 | - | GridColumn | String | 出力 | - | テキスト | - | - | extKiji2 | TB103_OKURIJO | W:130 |
| 58 | 拡張記事3 | - | GridColumn | String | 出力 | - | テキスト | - | - | extKiji3 | TB103_OKURIJO | W:130 |
| 59 | 拡張記事4 | - | GridColumn | String | 出力 | - | テキスト | - | - | extKiji4 | TB103_OKURIJO | W:130 |
| 60 | 拡張記事5 | - | GridColumn | String | 出力 | - | テキスト | - | - | extKiji5 | TB103_OKURIJO | W:130 |
| 61 | 拡張記事6 | - | GridColumn | String | 出力 | - | テキスト | - | - | extKiji6 | TB103_OKURIJO | W:130 |
| 62 | 記事内容1 | - | GridColumn | String | 出力 | - | テキスト | - | - | kijiBody01 | TB103_OKURIJO | W:130 |
| 63 | 記事内容2 | - | GridColumn | String | 出力 | - | テキスト | - | - | kijiBody02 | TB103_OKURIJO | W:130 |
| 64 | 記事内容3 | - | GridColumn | String | 出力 | - | テキスト | - | - | kijiBody03 | TB103_OKURIJO | W:130 |
| 65 | (空白) | - | GridColumn | - | - | - | - | - | - | - | - | W:1。sortable:false。レイアウト調整用 |

### 1.5 機能概要

#### 1.5.1 機能一覧

1. **初期表示**: 画面起動時にコンボボックスデータ（請求先、部材、品種、登録区分、配送区分、車種、業者、区分マスタ等）を取得し、入力フォームのドロップダウンを初期化する
2. **フォーム入力→グリッド追加**: 入力フォームの内容をバリデーション後、データグリッドに1行追加する（まだDBには保存しない）
3. **グリッド行編集**: グリッドの「編集」ボタンをクリックすると、当該行のデータがフォームに展開される。「変更を確定」で編集内容をグリッドに反映する
4. **一括登録**: チェック済みのグリッド行をサーバーへ送信し、TB103_OKURIJO、TB401_OKURIJO_FARE等へ一括登録する
5. **送り状更新（編集モード）**: 他画面から呼び出された送り状データを更新する
6. **送り状削除（編集モード）**: 他画面から呼び出された送り状データを削除する
7. **住所検索**: 郵便番号や地区CDから住所を検索し、送り先住所フィールドに反映する
8. **荷送人住所検索**: 荷送人の住所を検索し、荷送人住所フィールドに反映する
9. **Excel取込**: Excel形式の送り状データをファイルからインポートしグリッドに展開する
10. **全選択/全解除**: グリッドの全行チェック状態をON/OFFする
11. **明細登録**: グリッド行の「明細」ボタンをクリックし、明細登録サブ画面を開く
12. **コンボボックス連動**: 請求先CD選択時に荷主CD・寄託者CD・荷主名を自動設定し、部材・品種間の連動を行う
13. **フォームクリア**: 入力フォームの全項目を初期状態に戻す
14. **パネル折りたたみ**: CHidePanelタイトルバーダブルクリックでフォームエリアの表示/非表示を切り替える

#### 1.5.2 機能詳細

1. **初期表示**: `invoiceRegistrationService.getInitData()` を呼び出し、DTOに格納された `seikyusakiList`（請求先）、`buzaiCtlList`/`buzaiLrgList`（部材）、`seikyuHinsyuList`（品種）、`okuEntKbnList`（登録区分）、`haisoKbnList`（配送区分）、`syasyuList`（車種）、`gyosyaCdList`（業者）、`motoTyakuKbnList`/`misyuKbnKbnList`/`fareKbnList`（料金区分）、`ampmList`/`fukuniFlgList`/`daibikiKbnList`/`handlingWarnList`/`yusoKbnList`（各種区分）、`omsCmnManageModelList`（OMS共通設定）、`tumitiList`（積地）、`jisCodeList`（JISコード）、`userEigyoModel`（ユーザー営業所）を取得する
2. **フォーム入力→グリッド追加**: `CValidator.validateAll()` で全バリデータ実行後、`invoiceRegistrationService.addChkMst()` でマスタ存在チェックを行い、OKなら `helper.addNewDataToDataGrid()` でグリッドに追加する
3. **一括登録**: `invoiceRegistrationService.registInvoice()` でチェック済み行を送信。サーバーサイドでTB103_OKURIJOへINSERT、TB401_OKURIJO_FAREへ運賃データINSERT、NO_CONTROLテーブルで送り状番号を採番する
4. **送り状更新**: `invoiceRegistrationService.updateInvoice()` で対象行を更新。更新前に `helper.validateUpdateInvoice()` でリクエスト検証を実施する
5. **送り状削除**: `invoiceRegistrationService.deleteInvoice()` で対象行を削除。削除前に `helper.validateDeleteInvoice()` でリクエスト検証を実施し、確認ダイアログを表示する

### 1.6 イベント一覧

| No. | イベント | 画面遷移 | 振る舞い | サービス呼出 | 処理名称 | チェック有無 |
| --- | -------- | -------- | -------- | ------------ | -------- | ------------ |
| 1 | 画面初期化 (onAssembleComplete) | x | 1.7.1 初期表示処理 | 有り | getInitData | 無し |
| 2 | 追加ボタンクリック (buttonAddToDataGridClick) | x | 1.7.2 グリッド追加処理 | 有り | addChkMst | 有り |
| 3 | 変更を確定ボタンクリック (buttonFixEditDataToDataGridClick) | x | 1.7.3 グリッド行変更確定処理 | 有り | editChkMst | 有り |
| 4 | 登録ボタンクリック (buttonRegistClick) | x | 1.7.4 一括登録処理 | 有り | registInvoice | 有り |
| 5 | 更新ボタンクリック (buttonUpdateInvoiceClick) | ○ | 1.7.5 更新処理 | 有り | updateInvoice | 有り |
| 6 | 削除ボタンクリック (buttonDeleteInvoiceClick) | ○ | 1.7.6 削除処理 | 有り | deleteInvoice | 有り |
| 7 | 住所検索ボタンクリック (buttonSearchAddressClick) | x | 1.7.7 住所検索 | 無し | - | 無し |
| 8 | 荷送人住所検索ボタンクリック (buttonSearchNiokuriAddressClick) | x | 1.7.8 荷送人住所検索 | 無し | - | 無し |
| 9 | Excel取込ボタンクリック (buttonTakeExcelClick) | x | 1.7.9 Excel取込 | 無し | - | 無し |
| 10 | 全選択ボタンクリック (buttonSelectAllClick) | x | 1.7.10 全選択 | 無し | - | 無し |
| 11 | 全解除ボタンクリック (buttonReleaseAllClick) | x | 1.7.11 全解除 | 無し | - | 無し |
| 12 | フォームクリアボタンクリック (buttonFormClearClick) | x | 1.7.12 フォームクリア | 無し | - | 無し |
| 13 | 閉じるボタンクリック (buttonCloseClick) | ○ | 1.7.13 画面クローズ | 無し | - | 無し |
| 14 | 請求先CD変更 (componentChangeHandlerByCmnManage) | x | 1.7.14 請求先連動 | 有り | searchComboboxList | 無し |
| 15 | グリッド行編集ボタンクリック (dataGridInvoiceCellEvent) | x | 1.7.15 行編集開始 | 無し | - | 無し |
| 16 | グリッド行明細ボタンクリック (dataGridInvoiceCellEvent) | x | 1.7.16 明細登録画面表示 | 無し | - | 無し |
| 17 | パネルダブルクリック (panelAddDoubleClick) | x | 1.7.17 パネル折りたたみ | 無し | - | 無し |

### 1.7 振る舞い定義

#### 1.7.1 初期表示処理

**Scenario**:
- **Given**: ユーザーが送り状登録画面を開いた状態
- **When**: 画面の組み立て完了イベント (onAssembleComplete) が発火する
- **Then**: コンボボックスデータが取得され、入力フォームのドロップダウンが初期化される

**処理フロー**:

```mermaid
flowchart TD
    Start([画面AssembleComplete]) --> Init[helper.setInitValidators<br/>バリデータ初期化]
    Init --> Lock[setOperationRestrict<br/>操作ロック]
    Lock --> Call[invoiceRegistrationService<br/>.getInitData]
    Call --> Register[イベントリスナー登録<br/>請求先CD,部材,品種,<br/>出荷日,搬入日等]
    Register --> Decision{サービス応答}
    Decision -->|成功| SetData[helper.setInitInfo<br/>コンボボックスにデータ設定]
    SetData --> InitView[helper.setInitView<br/>初期表示設定]
    InitView --> Focus[helper.initFocus<br/>請求先CDにフォーカス]
    Focus --> Release1[releaseOperationRestrict]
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
1. `helper.setInitValidators()` でバリデータを初期化する
2. `setOperationRestrict()` でユーザー操作をロックする
3. サービス先 `invoiceRegistrationService` に対して `getInitData(new BaseDto())` を呼び出す
4. 請求先CD、部材、品種、出荷日、搬入日、積地地区CD、輸送区分等にChangeイベントリスナーを登録する
5. 成功時: `helper.setInitInfo(dto)` でコンボボックスにデータ設定、`helper.setInitView()` で初期表示設定、`helper.initFocus()` で請求先CDにフォーカスを設定する
6. 失敗時: サーバーエラーメッセージを表示する

#### 1.7.2 グリッド追加処理

**Scenario**:
- **Given**: 入力フォームに送り状データが入力されている状態
- **When**: ユーザーが「追加」ボタンをクリックする
- **Then**: 入力値がバリデーション・マスタチェック後、データグリッドに1行追加される

**処理フロー**:

```mermaid
flowchart TD
    Start([追加ボタンクリック]) --> Validate[CValidator.validateAll<br/>全バリデータ実行]
    Validate --> VCheck{バリデーション結果}
    VCheck -->|エラー有り| ShowErr[エラー項目にフォーカス<br/>ツールチップでエラー表示]
    ShowErr --> End3([処理中断])
    VCheck -->|エラー無し| Lock[setOperationRestrict]
    Lock --> MstChk[invoiceRegistrationService<br/>.addChkMst<br/>マスタ存在チェック]
    MstChk --> MstResult{マスタチェック結果}
    MstResult -->|OK| AddRow[helper.addNewDataToDataGrid<br/>グリッドに行追加]
    AddRow --> Release1[releaseOperationRestrict]
    Release1 --> End1([追加完了])
    MstResult -->|NG| WarnMsg[マスタチェック警告表示]
    WarnMsg --> Release2[releaseOperationRestrict]
    Release2 --> End2([処理中断])

    style Start fill:#e1f5ff
    style ShowErr fill:#ffe1e1
    style WarnMsg fill:#fff3cd
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
```

**処理の流れ**:
1. `CValidator.validateAll(helper.validators)` で全入力項目のバリデーションを実行する
2. エラーがある場合、最初のエラー項目にフォーカスを設定し、スクロール位置を調整してツールチップでエラーメッセージを表示する
3. `helper.getchkInvoiceData()` でマスタチェック用DTOを取得し、`invoiceRegistrationService.addChkMst()` を呼び出す
4. マスタチェックOKの場合: `helper.addNewDataToDataGrid()` でグリッドに行を追加する
5. マスタチェックNGの場合: 該当項目にエラー表示する

#### 1.7.3 グリッド行変更確定処理

**Scenario**:
- **Given**: グリッドの行を編集中（フォームに当該行のデータが展開されている状態）
- **When**: ユーザーが「変更を確定」ボタンをクリックする
- **Then**: 入力値がバリデーション・マスタチェック後、グリッドの該当行が更新される

**処理の流れ**:
1. `CValidator.validateAll()` で全バリデータ実行する
2. `invoiceRegistrationService.editChkMst()` でマスタチェックを実施する
3. OKの場合、`helper.fixEditDataToDataGrid()` でグリッドの該当行を更新する

#### 1.7.4 一括登録処理

**Scenario**:
- **Given**: データグリッドにチェック済みの送り状データが存在する状態
- **When**: ユーザーが「登録」ボタンをクリックする
- **Then**: チェック済み行がサーバーへ送信され、送り状テーブルに登録される

**処理フロー**:

```mermaid
flowchart TD
    Start([登録ボタンクリック]) --> GetReq[helper.getRegistInvoiceRequest<br/>チェック済み行取得]
    GetReq --> ValidReq[helper.validateRegistInvoice<br/>リクエスト検証]
    ValidReq --> RCheck{検証結果}
    RCheck -->|NG| ShowErr[CAlert: エラーメッセージ]
    ShowErr --> End3([処理中断])
    RCheck -->|OK| Lock[setOperationRestrict]
    Lock --> Call[invoiceRegistrationService<br/>.registInvoice]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> RemoveRows[helper.removeRegisteredData<br/>登録済み行をグリッドから削除]
    RemoveRows --> Msg[CAlert: 登録完了メッセージ]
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
```

**処理の流れ**:
1. `helper.getRegistInvoiceRequest()` でチェック済みのグリッド行からDTOを生成する
2. `helper.validateRegistInvoice()` でリクエスト内容を検証する（チェック行が0件でないか等）
3. `invoiceRegistrationService.registInvoice()` を呼び出す
4. 成功時: 登録済み行をグリッドから削除し、登録完了メッセージを表示する
5. 失敗時: サーバーエラーメッセージを表示する

#### 1.7.5 更新処理

**Scenario**:
- **Given**: 編集モード（stateFromBusinessForEdit）で送り状データが表示されている状態
- **When**: ユーザーが「更新」ボタンをクリックする
- **Then**: データが検証後、送り状テーブルが更新され、呼出元画面に戻る

**処理フロー**:

```mermaid
flowchart TD
    Start([更新ボタンクリック]) --> GetReq[helper.getUpdateInvoiceRequest<br/>更新リクエスト取得]
    GetReq --> Validate[helper.validateUpdateInvoice<br/>リクエスト検証]
    Validate --> VCheck{検証結果}
    VCheck -->|NG| ShowErr[CAlert: エラーメッセージ]
    ShowErr --> End3([処理中断])
    VCheck -->|OK| Lock[setOperationRestrict]
    Lock --> Call[invoiceRegistrationService<br/>.updateInvoice]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> Msg[CAlert: JCMNI000012<br/>更新完了メッセージ]
    Msg --> Close[isUpdated=true<br/>閉じるボタン発火]
    Close --> End1([更新完了・画面クローズ])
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
1. `helper.getUpdateInvoiceRequest()` で更新用DTOを生成する
2. `helper.validateUpdateInvoice(dto)` でリクエスト検証する
3. 検証NGの場合、エラーメッセージ表示して処理中断する
4. `invoiceRegistrationService.updateInvoice()` を呼び出す
5. 成功時: 更新完了メッセージ(JCMNI000012)を表示し、`isUpdated=true` にして閉じるボタンを発火させ呼出元に戻る
6. 失敗時: サーバーエラーメッセージを表示する

#### 1.7.6 削除処理

**Scenario**:
- **Given**: 編集モードで送り状データが表示されている状態
- **When**: ユーザーが「削除」ボタンをクリックし、確認ダイアログでYESを選択する
- **Then**: 送り状が削除され、呼出元画面に戻る

**処理フロー**:

```mermaid
flowchart TD
    Start([削除ボタンクリック]) --> GetReq[helper.getDeleteInvoiceRequest<br/>削除リクエスト取得]
    GetReq --> Validate[helper.validateDeleteInvoice<br/>リクエスト検証]
    Validate --> VCheck{検証結果}
    VCheck -->|NG| ShowErr[CAlert: エラーメッセージ]
    ShowErr --> End3([処理中断])
    VCheck -->|OK| Confirm[CAlert: JBUS0200I02<br/>削除確認ダイアログ]
    Confirm --> CCheck{ユーザー選択}
    CCheck -->|NO| End4([キャンセル])
    CCheck -->|YES| Lock[setOperationRestrict]
    Lock --> Call[invoiceRegistrationService<br/>.deleteInvoice]
    Call --> Decision{サービス応答}
    Decision -->|成功| Release1[releaseOperationRestrict]
    Release1 --> Msg[CAlert: JCMNI000011<br/>削除完了メッセージ]
    Msg --> Close[isUpdated=true<br/>閉じるボタン発火]
    Close --> End1([削除完了・画面クローズ])
    Decision -->|失敗| Error1[showServerErrorMessage]
    Error1 --> Release2[releaseOperationRestrict]
    Release2 --> End2([エラー終了])

    style Start fill:#e1f5ff
    style ShowErr fill:#ffe1e1
    style Error1 fill:#ffe1e1
    style End1 fill:#e1ffe1
    style End2 fill:#ffe1e1
    style End3 fill:#ffe1e1
    style End4 fill:#f5f5f5
```

**処理の流れ**:
1. `helper.getDeleteInvoiceRequest()` で削除用DTOを生成する
2. `helper.validateDeleteInvoice(dto)` でリクエスト検証する
3. 確認ダイアログ(JBUS0200I02)を表示し、NOの場合は処理をキャンセルする
4. `invoiceRegistrationService.deleteInvoice()` を呼び出す
5. 成功時: 削除完了メッセージ(JCMNI000011)を表示し、閉じるボタンを発火させ呼出元に戻る
6. 失敗時: サーバーエラーメッセージを表示する

#### 1.7.7 住所検索

**処理の流れ**:
1. `SearchAddressView` をポップアップとして生成する
2. 現在のフォーム値（郵便番号、地区CD、住所）をサブ画面の初期値に設定する
3. サブ画面クローズ時: `helper.setEditAddress()` で検索結果をフォームに反映する

#### 1.7.8 荷送人住所検索

**処理の流れ**:
1. `SearchAddressView` を荷送人住所用として生成する
2. 荷送人フィールドの値をサブ画面の初期値に設定する
3. サブ画面クローズ時: 荷送人住所フィールドに検索結果を反映する

#### 1.7.9 Excel取込

**処理の流れ**:
1. `TakeInvoiceFileView` をポップアップとして生成する
2. サブ画面クローズ時: 取り込んだデータをグリッドに展開する

#### 1.7.10 全選択

**処理の流れ**:
1. グリッドの全行について `isSelected` をtrueに設定する

#### 1.7.11 全解除

**処理の流れ**:
1. グリッドの全行について `isSelected` をfalseに設定する

#### 1.7.12 フォームクリア

**処理の流れ**:
1. `helper.clearForm()` で入力フォームの全項目をクリアする
2. `helper.initFocus()` で初期フォーカス（請求先CD）を設定する

#### 1.7.13 画面クローズ

**処理の流れ**:
1. `CTitleWindow` としての親を取得し、`CPopUpManager.removePopUp()` でポップアップを閉じる

#### 1.7.14 請求先連動

**処理の流れ**:
1. 請求先CDの変更を検知し、荷主CD・寄託者CD・荷主名を自動設定する
2. 必要に応じて `invoiceRegistrationService.searchComboboxList()` を呼び出し、送り先CDリスト等を再取得する
3. `helper.setNinusiActive()` / `helper.setNinusiDetail()` で荷主関連の表示を更新する
4. `helper.okuCdComboBoxFilterByNinuCd()` で送り先CDコンボボックスを荷主CDでフィルタリングする

#### 1.7.15 行編集開始

**処理の流れ**:
1. グリッドの「編集」ボタンクリック時に、当該行のデータをフォームに展開する
2. 「変更を確定」ボタンを活性化する

#### 1.7.16 明細登録画面表示

**処理の流れ**:
1. グリッドの「明細」ボタンクリック時に、`DetailImportView` をポップアップとして表示する
2. 当該行の送り状データをサブ画面に渡す

#### 1.7.17 パネル折りたたみ

**処理の流れ**:
1. ダブルクリックイベントのターゲットが `Label` 型かを判定する
2. `Label` 型の場合、`panelAdd.hideContentsBase()` で表示/非表示を切り替える

### 1.8 データマッピング

| No. | DTO Class | DTO Field | Java Type | DB Table | DB Column | 画面項目名 | I/O |
| --- | --------- | --------- | --------- | -------- | --------- | ---------- | --- |
| 1 | InvoiceRegistrationDto | seikyusakiList | List\<TokuisakiModel\> | MTB215_TOKUISAKI | - | 請求先CDドロップダウン | Out |
| 2 | InvoiceRegistrationDto | okuCdList | List\<TokuisakiModel\> | MTB215_TOKUISAKI | - | 送り先CDドロップダウン | Out |
| 3 | InvoiceRegistrationDto | gyosyaCdList | List\<HaisoGyosyaModel\> | MTB221_HAISO_GYOSYA | - | 業者CDドロップダウン | Out |
| 4 | InvoiceRegistrationDto | motoTyakuKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 元着区分ドロップダウン | Out |
| 5 | InvoiceRegistrationDto | misyuKbnKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 未収区分ドロップダウン | Out |
| 6 | InvoiceRegistrationDto | fareKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 計算区分ドロップダウン | Out |
| 7 | InvoiceRegistrationDto | haisoKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 配送区分ドロップダウン | Out |
| 8 | InvoiceRegistrationDto | syasyuList | List\<SyasyuModel\> | MTB224_SYASYU | - | 車種ドロップダウン | Out |
| 9 | InvoiceRegistrationDto | jisCodeList | List\<ZipcodeMasterModel\> | - | - | JISコード（地区CD）リスト | Out |
| 10 | InvoiceRegistrationDto | ampmList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | AM/PM区分リスト | Out |
| 11 | InvoiceRegistrationDto | fukuniFlgList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 復荷フラグリスト | Out |
| 12 | InvoiceRegistrationDto | buzaiCtlList | List\<BuzaiCtlModel\> | MTB600_BUZAI_CTL | - | 品種リスト | Out |
| 13 | InvoiceRegistrationDto | buzaiLrgList | List\<BuzaiCtlModel\> | MTB600_BUZAI_CTL | - | 部材大分類リスト | Out |
| 14 | InvoiceRegistrationDto | omsCmnManageModelList | List\<OmsCmnManageModel\> | MTB232_OMS_CMN_MANAGE | - | OMS共通設定リスト | Out |
| 15 | InvoiceRegistrationDto | userEigyoModel | EigyoModel | MTB201_EIGYO | - | ユーザー営業所情報 | Out |
| 16 | InvoiceRegistrationDto | okuEntKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 登録区分リスト | Out |
| 17 | InvoiceRegistrationDto | daibikiKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 代引区分リスト | Out |
| 18 | InvoiceRegistrationDto | handlingWarnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 取扱注意リスト | Out |
| 19 | InvoiceRegistrationDto | yusoKbnList | List\<CodeMgrModel\> | MTB010_CODE_MGR | - | 輸送区分リスト | Out |
| 20 | InvoiceRegistrationDto | tumitiList | List\<TumitiModel\> | MTB253_TUMITI | - | 積地リスト | Out |
| 21 | InvoiceRegistrationDto | seikyuHinsyuList | List\<KeiyakuModel\> | - | - | 請求品種リスト(契約マスタ) | Out |
| 22 | InvoiceRegistrationDto | okurijoExcelList | List\<OkurijoExcelModel\> | - | - | 登録用送り状データリスト | In |
| 23 | InvoiceRegistrationDto | comboboxSearchKbn | String | - | - | コンボボックス検索区分 | In |
| 24 | InvoiceRegistrationDto | searchOkurisakiKbn | boolean | - | - | 送り先CD検索区分 | In |
| 25 | InvoiceRegistrationDto | ninuKitaCd | String | - | - | 請求先CD（品種取得用） | In |
| 26 | InvoiceRegistrationDto | kijiBodyEnableConditionList | List\<String\> | - | - | 記事内容活性化条件リスト | Out |
| 27 | InvoiceRegistrationDto | detailImportList | List\<DetailImportModel\> | - | - | 明細登録用リスト | In |

### 1.9 業務ルール

| No. | ルール | 条件 | 処理内容 | ソース |
| --- | ------ | ---- | -------- | ------ |
| 1 | 送り状番号採番 | 一括登録時 | MTB216_NO_CONTROLテーブルで送り状番号を連番採番し、TB103_OKURIJO.OKU_NOに設定する | [Source: InvoiceRegistrationLogicImpl.java] |
| 2 | 運賃テーブル同時作成 | 送り状登録時 | TB103_OKURIJOへのINSERT時に、対応するTB401_OKURIJO_FAREレコードも同時に作成する | [Source: InvoiceRegistrationLogic.java:53-54] |
| 3 | 作業日自動設定 | 作業日区分(MTB232_OMS_CMN_MANAGE.SAGYOBI_KBN)に従い自動設定 | 1:搬入日 / 2:出荷予定日 を作業日として自動設定する | [Source: InvoiceRegistration.json:field_chains] |
| 4 | 請求先連動 | 請求先CD変更時 | 荷主CD・寄託者CD・荷主名を自動設定し、送り先CDリストを荷主CDでフィルタリングする | [Source: InvoiceRegistrationAction.as:159-171] |
| 5 | 部材・品種連動 | 部材選択変更時 | 部材大分類CDに基づき品種リストをフィルタリングする。ZZZZ=一般の場合は全品種表示 | [Source: InvoiceRegistrationAction.as:119] |
| 6 | マスタ存在チェック | 追加・変更確定時 | 荷送人CD、立替先CD、出荷倉庫CDのマスタ存在チェックを行い、存在しない場合は警告表示する | [Source: InvoiceRegistrationAction.as:320-324] |
| 7 | 操作ロック | サービス呼出中 | 全てのサービス呼び出し前に操作をロックし、応答後に解除する | [Source: InvoiceRegistrationAction.as:全handler] |
| 8 | 営業所スコープ | 全データ取得時 | セッションの営業所コードで全マスタデータを絞り込む | [Source: InvoiceRegistrationLogicImpl.java] |
| 9 | ステート制御 | 画面起動モードに依存 | stateDefault:通常登録、stateFromBusinessForEdit:編集(削除/更新可)、stateFromBusinessForAdd:追加(Excel取込不可) | [Source: InvoiceRegistrationView.mxml:78-150] |
| 10 | 計算済みフラグチェック | 更新/削除時 | 計算済みフラグがONの場合、InvoiceRegistrationCalcZumiFlgExceptionをスローする | [Source: InvoiceRegistrationCalcZumiFlgException.java] |
| 11 | 号車チェック | 登録時 | 号車番号の妥当性をチェックし、不正な場合はInvoiceRegistrationGosyaExceptionをスローする | [Source: InvoiceRegistrationGosyaException.java] |
| 12 | 送り状番号チェック | 登録時 | 送り状番号の重複等をチェックし、不正な場合はInvoiceRegistrationOkuNoExceptionをスローする | [Source: InvoiceRegistrationOkuNoException.java] |

### 1.10 エラーメッセージ

| エラーID | メッセージ | 表示条件 | 種別 | 発生元 | 備考 |
| -------- | ---------- | -------- | ---- | ------ | ---- |
| ERR_INVREG_001 | JCMNE000012: {0}を選択してください | 請求先CDが未選択 | Error | 画面側 | CAutoCompleteComboBoxValidator |
| ERR_INVREG_002 | JCMNE000020: リストにないデータです | 請求先CDがリストに存在しない | Error | 画面側 | requiredListDataError |
| ERR_INVREG_003 | JCMNE000012: {0}を選択してください | 部材が未選択 | Error | 画面側 | CDropDownListValidator |
| ERR_INVREG_004 | JCMNE000012: {0}を選択してください | 品種が未選択 | Error | 画面側 | CDropDownListValidator |
| ERR_INVREG_005 | JCMNE000011: {0}を入力してください | 出荷日が未入力 | Error | 画面側 | CDateValidator |
| ERR_INVREG_006 | JCMNE000011: {0}を入力してください | 搬入日が未入力 | Error | 画面側 | CDateValidator |
| ERR_INVREG_007 | JCMNE000011: {0}を入力してください | 納期が未入力 | Error | 画面側 | CDateValidator |
| ERR_INVREG_008 | JCMNE000011: {0}を入力してください | 作業日が未入力 | Error | 画面側 | CDateValidator |
| ERR_INVREG_009 | JCMNE000012: {0}を選択してください | 発地区CDが未選択 | Error | 画面側 | CAutoCompleteComboBoxValidator |
| ERR_INVREG_010 | JCMNE000012: {0}を選択してください | 邸№が未入力 | Error | 画面側 | CByteArrayValidator |
| ERR_INVREG_011 | JCMNE000015: {0}バイト以下で入力してください | 邸名が最大バイト超過 | Error | 画面側 | CByteArrayValidator maxByte:256 |
| ERR_INVREG_012 | JBUS0200E03: {0}バイト以下で入力してください | 送り先CDバイト数超過 | Error | 画面側 | CByteArrayValidator maxByte:30 |
| ERR_INVREG_013 | JBUS0200E04: {0}で入力してください | 送り先CD形式不正 | Error | 画面側 | CRegExpValidator 半角英数字 |
| ERR_INVREG_014 | JBUS0200E05: 郵便番号の形式が不正です | 郵便番号形式不正 | Error | 画面側 | CZipCodeValidator |
| ERR_INVREG_015 | JCMNE000019: {0}の形式が不正です | 運賃計算地区CDが数字5桁でない | Error | 画面側 | CRegExpValidator ^[0-9]{5}$ |
| ERR_INVREG_016 | JCMNE000019: {0}の形式が不正です | 電話番号/FAX番号形式不正 | Error | 画面側 | CPhoneNumberValidator |
| ERR_INVREG_017 | JCMNE000011: {0}を入力してください | 請求個数/立米/数量/才数/個口/容積が未入力 | Error | 画面側 | CNumberValidator |
| ERR_INVREG_018 | JCMNE000019: {0}の時刻形式が不正です | 開始時間/終了時間形式不正 | Error | 画面側 | CTimeFieldValidator |
| ERR_INVREG_019 | JCMNE000012: {0}を選択してください | 配送区分/指示車種/元着区分/未収区分/料金区分が未選択 | Error | 画面側 | CDropDownListValidator |
| ERR_INVREG_020 | JBUS0200I02: 削除してよろしいですか？ | 削除ボタンクリック時 | Warning | 画面側 | 確認ダイアログ（YES/NO） |
| ERR_INVREG_021 | (サーバーエラーメッセージ) | サービス呼び出し失敗時 | Error | API側 | showServerErrorMessage |
| ERR_INVREG_022 | InvoiceRegistrationCalcZumiFlgException | 計算済みデータへの更新/削除試行時 | Error | API側 | 計算済みフラグチェック |
| ERR_INVREG_023 | InvoiceRegistrationGosyaException | 号車番号不正 | Error | API側 | 号車妥当性チェック |
| ERR_INVREG_024 | InvoiceRegistrationOkuNoException | 送り状番号不正 | Error | API側 | 送り状番号重複等 |

### 1.11 権限マトリクス

| ロール | 検索 | 登録 | 更新 | 削除 | CSV | 承認 |
| ------ | ---- | ---- | ---- | ---- | --- | ---- |
| 配送管理者 | - | ✓ | ✓ | ✓ | - | - |
| 営業所担当者 | - | ✓ | ✓ | ✓ | - | - |
| 一般ユーザー | - | ✓ | - | - | - | - |

> **注記**: 本画面は検索機能を持たない登録専用画面である。権限制御の詳細はレガシーコード上では `BaseAction.setOperationRestrict()` により制御されている。更新・削除は編集モード（stateFromBusinessForEdit）時のみアクセス可能であり、呼出元画面での権限チェックに依存する。

### 1.12 テーブルアクセス

| Table | JP Name | C | R | U | D | DAO Class | 備考 |
| ----- | ------- | - | - | - | - | --------- | ---- |
| TB103_OKURIJO | 送り状テーブル | ✓ | ✓ | ✓ | ✓ | TB103OkurijoDao | 主テーブル。送り状ヘッダ情報 |
| TB401_OKURIJO_FARE | 送り状運賃テーブル | ✓ | ✓ | ✓ | ✓ | TB401OkurijoFareDao | 運賃情報。送り状登録時に同時作成 |
| TB402_OKURIJO_FARE_DETAIL | 送り状運賃明細テーブル | ✓ | ✓ | ✓ | ✓ | TB402OkurijoFareDetailDao | 運賃明細情報 |
| TB102_SASZ_DETAIL | 指図明細テーブル | - | ✓ | - | - | TB102SaszDetailDao | 指図情報参照用 |
| TB117_COLLECTION | 回収テーブル | ✓ | ✓ | - | - | TB117CollectionDao | 回収情報 |
| TB118_OUTBOUND | 出庫テーブル | ✓ | ✓ | - | - | TB118OutboundDao | 出庫情報 |
| TB119_OKURIJO_BIKO | 送り状備考テーブル | ✓ | ✓ | ✓ | - | TB119OkurijoBikoDao | 備考情報 |
| TB301_HAISYA_JISSEKI | 配車実績テーブル | - | ✓ | ✓ | - | TB301HaisyaJissekiDao | 配車実績参照・更新 |
| MTB201_EIGYO | 営業所マスタ | - | ✓ | - | - | MTB201EigyoDao | 営業所情報取得 |
| MTB215_TOKUISAKI | 得意先マスタ | - | ✓ | - | - | MTB215TokuisakiDao | 請求先・送り先情報取得 |
| MTB216_NO_CONTROL | 番号管理マスタ | - | ✓ | ✓ | - | MTB216NoControlDao | 送り状番号採番 |
| MTB217_BUZAI | 部材マスタ | - | ✓ | - | - | MTB217BuzaiDao | 部材情報取得 |
| MTB221_HAISO_GYOSYA | 配送業者マスタ | - | ✓ | - | - | MTB221HaisoGyosyaDao | 業者リスト取得 |
| MTB222_GOSYA | 号車マスタ | - | ✓ | - | - | MTB222GosyaDao | 号車情報取得 |
| MTB224_SYASYU | 車種マスタ | - | ✓ | - | - | MTB224SyasyuDao | 車種リスト取得 |
| MTB232_OMS_CMN_MANAGE | OMS共通管理マスタ | - | ✓ | - | - | MTB232OmsCmnManageDao | 共通設定情報取得 |
| MTB253_TUMITI | 積地マスタ | - | ✓ | - | - | MTB253TumitiDao | 積地リスト取得 |
| MTB264_JITYO_KBN | 事業所区分マスタ | - | ✓ | - | - | MTB264JityoKbnDao | 事業所区分取得 |
| MTB600_BUZAI_CTL | 部材制御マスタ | - | ✓ | - | - | MTB600BuzaiCtlDao | 部材大分類・品種取得 |
| MTB010_CODE_MGR | コードマスタ | - | ✓ | - | - | MTB010CodeMgrDao | 各種区分コード取得 |

### 1.13 SQL定義

#### SQL-001: 初期化データ取得（コンボボックスデータ）

- **Type**: SELECT (複数)
- **Used by**: getInitData (Section 1.7.1)

```sql
-- 請求先リスト
SELECT * FROM MTB215_TOKUISAKI
WHERE EIGYO_CD = :eigyoCd AND DEL_FLG = '0'
ORDER BY NINUKITA_CD;

-- 部材大分類リスト
SELECT * FROM MTB600_BUZAI_CTL
WHERE EIGYO_CD = :eigyoCd AND DEL_FLG = '0'
ORDER BY BUZAI_LRG_BNRI_CD;

-- コードマスタ（配送区分、元着区分、未収区分、計算区分、AM/PM、復荷フラグ等）
SELECT * FROM MTB010_CODE_MGR
WHERE SYS_KBN = :sysKbn AND EIGYO_CD = :eigyoCd
  AND ITEM_CD = :itemCd AND DEL_FLG = '0'
ORDER BY HYOJI_SORT;

-- 車種リスト
SELECT * FROM MTB224_SYASYU
WHERE EIGYO_CD = :eigyoCd AND DEL_FLG = '0'
ORDER BY SYASYU_CD;

-- 配送業者リスト
SELECT * FROM MTB221_HAISO_GYOSYA
WHERE EIGYO_CD = :eigyoCd AND DEL_FLG = '0'
ORDER BY GYOSYA_CD;

-- OMS共通設定
SELECT * FROM MTB232_OMS_CMN_MANAGE
WHERE EIGYO_CD = :eigyoCd;

-- 積地リスト
SELECT * FROM MTB253_TUMITI
WHERE EIGYO_CD = :eigyoCd AND DEL_FLG = '0'
ORDER BY TUMITI_CD;
```

#### SQL-002: 送り状番号採番

- **Type**: SELECT + UPDATE
- **Used by**: registInvoice (Section 1.7.4)

```sql
-- 現在の最大番号取得
SELECT OKU_NO FROM MTB216_NO_CONTROL
WHERE EIGYO_CD = :eigyoCd AND ITEM_CD = 'OKU_NO'
FOR UPDATE;

-- 番号更新
UPDATE MTB216_NO_CONTROL
SET OKU_NO = OKU_NO + :count
WHERE EIGYO_CD = :eigyoCd AND ITEM_CD = 'OKU_NO';
```

#### SQL-003: 送り状登録

- **Type**: INSERT
- **Used by**: registInvoice (Section 1.7.4)

```sql
-- 送り状ヘッダ
INSERT INTO TB103_OKURIJO (
    EIGYO_CD, OKU_NO, OKU_ENT_KBN, SYUKABI, GENBA_HANYUBI,
    NOKIBI, SAGYOBI, HATU_TIKU_CD, NINU_CD, KITA_CD,
    OKURISAKI_CD, OKURISAKI_NM, OKURISAKI_ADR, OKURISAKI_ZIP_CD,
    OKURISAKI_TIKU_CD, OKURISAKI_TEL, OKURISAKI_FAX,
    TEI_NO, TEI_NM_KJ, HINSYU_CD,
    SEIKYU_KOSU, SEIKYU_HAISO_BUTURYO, SEIKYU_JURYO,
    SEIKYU_CONV_RYUBEI, SEIKYU_SURYO, SEIKYU_SAISU,
    SEIKYU_KOGUTI, SEIKYU_YOSEKI,
    HAISO_KBN, SIJI_SYASYU_CD, GYOSYA_CD,
    HANYUTM_FROM, HANYUTM_TO, AMPM,
    GOSYA_NO, UNKO_KAISU, TUMIKOMIBI, FUKUNI_FLG,
    HAISYA_KIJI01, HAISYA_KIJI02, BIKO,
    -- 追加項目
    DEL_FLG, UPD_CNT
) VALUES (
    :eigyoCd, :okuNo, :okuEntKbn, :syukabi, :genbaHanyubi,
    :nokibi, :sagyobi, :hatuTikuCd, :ninuCd, :kitaCd,
    :okurisakiCd, :okurisakiNm, :okurisakiAdr, :okurisakiZipCd,
    :okurisakiTikuCd, :okurisakiTel, :okurisakiFax,
    :teiNo, :teiNmKj, :hinsyuCd,
    :seikyuKosu, :seikyuHaisoButuryo, :seikyuJuryo,
    :seikyuConvRyubei, :seikyuSuryo, :seikyuSaisu,
    :seikyuKoguti, :seikyuYoseki,
    :haisoKbn, :sijiSyasyuCd, :gyosyaCd,
    :hanyutmFrom, :hanyutmTo, :ampm,
    :gosyaNo, :unkoKaisu, :tumikomibi, :fukuniFlg,
    :haisyaKiji01, :haisyaKiji02, :biko,
    '0', 0
);
```

#### SQL-004: 送り状運賃登録

- **Type**: INSERT
- **Used by**: registInvoice (Section 1.7.4)

```sql
INSERT INTO TB401_OKURIJO_FARE (
    EIGYO_CD, OKU_NO, FARE_SYAJYO, FARE_COLLECT,
    FARE_HAITATU, FARE_TYUKEI,
    FARE_HATU_TIKU_MASI, FARE_TYAKU_TIKU_MASI,
    FARE_HATU_TOUKI_MASI, FARE_TYAKU_TOUKI_MASI,
    FARE_HOKEN, FARE_DAIBIKI_TESU, FARE_FERRY,
    FARE_OTHER01, FARE_OTHER02, FARE_OTHER03,
    TATEKAE_CD, TATEKAE_FARE
) VALUES (
    :eigyoCd, :okuNo, :fareSyajyo, :fareCollect,
    :fareHaitatu, :fareTyukei,
    :fareHatuTikuMasi, :fareTyakuTikuMasi,
    :fareHatuToukiMasi, :fareTyakuToukiMasi,
    :fareHoken, :fareDaibikiTesu, :fareFerry,
    :fareOther01, :fareOther02, :fareOther03,
    :tatekaeCd, :tatekaeFare
);
```

#### SQL-005: 送り状更新

- **Type**: UPDATE
- **Used by**: updateInvoice (Section 1.7.5)

```sql
UPDATE TB103_OKURIJO
SET    SYUKABI = :syukabi, GENBA_HANYUBI = :genbaHanyubi,
       NOKIBI = :nokibi, SAGYOBI = :sagyobi,
       OKURISAKI_NM = :okurisakiNm, OKURISAKI_ADR = :okurisakiAdr,
       -- (全更新可能カラム)
       UPD_CNT = UPD_CNT + 1
WHERE  EIGYO_CD = :eigyoCd AND OKU_NO = :okuNo
  AND  UPD_CNT = :updCnt;
```

#### SQL-006: 送り状削除

- **Type**: DELETE / UPDATE
- **Used by**: deleteInvoice (Section 1.7.6)

```sql
-- 送り状ヘッダ削除（または論理削除）
DELETE FROM TB103_OKURIJO
WHERE EIGYO_CD = :eigyoCd AND OKU_NO = :okuNo;

-- 関連運賃データ削除
DELETE FROM TB401_OKURIJO_FARE
WHERE EIGYO_CD = :eigyoCd AND OKU_NO = :okuNo;
```

### 1.14 実装ノート

- **Legacy Tech**: Adobe Flex 4 (MXML + ActionScript 3) + Java (Seasar2/S2Dao)
- **Target Tech**: React + TypeScript (フロントエンド), Spring Boot (バックエンド)
- **Expected行数**: 1回の登録で数十件の送り状を一括投入するケースが一般的
- **ページネーション**: なし（グリッドはクライアントサイドで全件保持、横スクロール対応）
- **既知の制約**:
  - 本画面はJIGS-TMS最大規模の画面の一つ（Helper単体で4200行超、LogicImpl単体で5000行超）
  - 3つのステート（stateDefault/stateFromBusinessForEdit/stateFromBusinessForAdd）により画面の動作が大きく変わる
  - `CAutoCompleteComboBox` は入力値による部分一致フィルタ付きコンボボックスカスタムコンポーネント
  - `CHidePanel` は折りたたみ可能パネル、`CScroller` でフォームエリア全体がスクロール対応
  - lockedColumnCount=3 でチェック列・編集ボタン・明細ボタンの3列を固定表示
  - 送り先情報パネルの表示/非表示や運賃情報の表示はOMS共通設定(MTB232)に依存する
  - 2022/03/09追加: 代引区分・代引金額・取扱注意
  - 2022/06/10追加: 明細登録機能（明細ボタン・DetailImportView）
  - 2023/03/06追加: 拡張記事1-6（荷主固有情報パネル）
  - 2025/03/05追加: 記事内容1-3（記事内容情報パネル）、活性化条件リストによる動的制御
  - 2025/09/25追加: 回収明細登録機能（CollectDetailImportView）
- **移行ノート**:
  - `CAutoCompleteComboBox` は React の Combobox + 自動補完 + フィルタコンポーネントとして実装する
  - `CHidePanel` は Accordion/Collapsible パネルとして実装する
  - `CScroller` は CSS overflow-y: auto で実現する
  - `CAdvancedDataGrid` は DataTable（ソート・固定列・横スクロール・チェック列・ボタン列対応）に置換する
  - `CDateField` は Date Picker コンポーネントに置換する
  - `CTimeField` は Time Input コンポーネント（HHMM形式）に置換する
  - `CRadioButtonGroup` は Radio Group コンポーネントに置換する
  - `CNumericStepper` は Number Input（上下ボタン付き）に置換する
  - `RemotingService` (AMF) は REST API 呼び出しに置換する
  - サブ画面（住所検索、Excel取込、明細登録）はModal/Dialog として実装する
  - 3つのステートは React の state/props で制御する（例: `mode: 'default' | 'edit' | 'add'`）
  - サーバーサイドの Seasar2/S2Dao は Spring Boot + MyBatis/JPA に移行する
  - セッション管理は Spring Security のセッション機能に移行する

### 1.15 未解決事項

- [ ] OQ-001: `InvoiceRegistrationHelper.as` の具体的なデータ変換ロジック（4200行超のファイルの詳細解析が必要） -- owner: BA
- [ ] OQ-002: `InvoiceRegistrationLogicImpl.java` の全ビジネスロジック詳細（5000行超のファイルの詳細解析が必要） -- owner: BA
- [ ] OQ-003: OMS共通設定(MTB232_OMS_CMN_MANAGE)による動的表示制御の完全な仕様 -- owner: BA
- [ ] OQ-004: 送り先CD `checkBoxSearchOkurisaki` チェック時のマスタ検索モードの詳細動作 -- owner: BA
- [ ] OQ-005: 記事内容フィールド(kijiBody01-03)の活性化条件リストの具体的な条件定義 -- owner: 顧客
- [ ] OQ-006: 回収区分選択時の追加フィールド表示ロジック（回収明細登録画面との連携） -- owner: BA
- [ ] OQ-007: Excel取込ファイルのフォーマット仕様（OkurijoExcelModelのカラムマッピング） -- owner: BA
- [ ] OQ-008: 下払物量と請求物量の連動ルール（下払品種更新ラジオボタンの具体的影響範囲） -- owner: 顧客
- [ ] OQ-009: 運賃関連フィールド（車上運賃〜その他料金3）の表示条件と計算ロジック -- owner: BA
- [ ] OQ-010: `InvoiceRegisterAndModifyLogicImpl.java`（86KB）との関連性と機能分担 -- owner: BA
- [ ] OQ-011: `KeyboardInvoiceRegistrationLogicImpl.java`（86KB）のキーボード入力版との差異 -- owner: BA
- [ ] OQ-012: 権限制御の詳細仕様（ステート別のボタン表示/非表示以外のアクセス制御） -- owner: 顧客
