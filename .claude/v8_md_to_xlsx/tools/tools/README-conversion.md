# MD Table Format Conversion Tools

## 📋 Overview

Tools to convert design spec MD files from old format to new Excel-compatible format.

## 🎯 Purpose

Convert markdown tables in `design-specs/*.md` files to match the Excel template structure:
- Remove `項目ID` column
- Add `グリッド`, `小数桁`, `初期値` columns
- Transform `必須` to `検/登/訂/削` format
- Merge `バリデーション` into `備考`
- Use 2-row header format

## 📁 Files

### 1. `convert-md-table-format.py`
Main batch conversion script for all MD files.

**Usage:**
```bash
cd v8_md_to_xlsx/tools
python convert-md-table-format.py
```

**Features:**
- Converts all `*-基本設計_v2.md` files in `design-specs/` folder
- Creates new files with `_new_format` suffix
- Interactive confirmation before conversion
- Error handling and progress reporting

**Output:**
```
design-specs/
├── DriverMaster-基本設計_v2_new_format.md
├── InvoiceRegistration-基本設計_v2_new_format.md
├── InvoiceTableRegistration-基本設計_v2_new_format.md
├── KeyboardInvoiceRegistration-基本設計_v2_new_format.md
├── OkurijoHaisyaEdit-基本設計_v2_new_format.md
└── TokuisakiMaster-基本設計_v2_new_format.md
```

### 2. `test-convert-single-file.py`
Test script for single file conversion.

**Usage:**
```bash
cd v8_md_to_xlsx/tools
python test-convert-single-file.py
```

**Features:**
- Converts only `TokuisakiMaster-基本設計_v2.md`
- Creates test file with `_TEST` suffix
- Shows file size comparison
- Useful for verifying conversion logic before batch run

## 🔄 Conversion Rules

### Column Transformations

| Old Format | New Format | Logic |
|------------|------------|-------|
| No. | No. | Direct copy |
| 項目名 | 画面項目名 | Direct copy |
| 項目ID | ❌ REMOVED | - |
| - | グリッド | ✨ ADD (always `-`) |
| 参照DB | データベース | Direct copy (keep full text) |
| bind_field | データベース項目 | Direct copy |
| 種別 | 種別 | Direct copy |
| データ型 | 型 | Direct copy |
| 最大文字数 | 桁数 | Direct copy |
| - | 小数桁 | ✨ ADD (always `-`) |
| 必須 | 必須 | 🔄 TRANSFORM (see below) |
| 入出力 | I/O | Direct copy |
| - | 初期値 | ✨ ADD (always `-`) |
| 表示形式 | 表示フォーマット | Direct copy |
| バリデーション | ❌ REMOVED | Merged to 備考 |
| 備考 | 備考 | Merge with validation |

### 必須 Column Transformation

Based on section name:

| Section | Old Value | New Value |
|---------|-----------|-----------|
| 検索条件エリア | `O` | `O/-/-/-` |
| 検索条件エリア | `-` | `-/-/-/-` |
| 編集フォーム | `O` | `-/O/O/-` |
| 編集フォーム | `-` | `-/-/-/-` |
| 一覧グリッド | any | `-/-/-/-` |

### バリデーション Merge

**Before:**
```markdown
| バリデーション | 備考 |
| CDropDownListValidator: 未選択エラー JCMNE000012 | 荷主/業者の切り替え |
```

**After:**
```markdown
| 備考 |
| 荷主/業者の切り替え
バリデーション: CDropDownListValidator: 未選択エラー JCMNE000012 |
```

### Header Format

**Before (1 row):**
```markdown
| No. | 項目名 | 項目ID | 種別 | ... |
| --- | ------ | ------ | ---- | ... |
```

**After (2 rows):**
```markdown
| No. | 画面項目名 | グリッド | データベース | ... | 必須 | ... |
|     |           |         |             | ... | 検/登/訂/削 | ... |
| --- | --------- | ------- | ----------- | ... | ---- | ... |
```

## 🧪 Testing Workflow

1. **Test single file first:**
   ```bash
   python test-convert-single-file.py
   ```

2. **Review output:**
   - Open `design-specs/TokuisakiMaster-基本設計_v2_TEST.md`
   - Check sections 1.4.1, 1.4.2, 1.4.3
   - Verify:
     - ✅ Headers have 2 rows
     - ✅ 必須 column shows `検/登/訂/削` format
     - ✅ バリデーション merged into 備考
     - ✅ New columns added (グリッド, 小数桁, 初期値)
     - ✅ 項目ID column removed

3. **Run batch conversion:**
   ```bash
   python convert-md-table-format.py
   ```

4. **Clean up test files:**
   ```bash
   rm ../design-specs/*_TEST.md
   ```

## 📝 Example Conversion

### Before (Old Format)
```markdown
#### 1.4.1 検索条件エリア

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 | 表示形式 | 最大文字数 | バリデーション | bind_field | 参照DB | 備考 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- | -------- | ---------- | -------------- | ---------- | ------ | ---- |
| 1 | 荷主/業者 | comboBoxKubun | DropDownList | String | I | O | ドロップダウン | - | CDropDownListValidator: 未選択エラー JCMNE000012 | cdNm | MTB010_CODE_MGR (ITEM_CD=得意先マスタ区分) | 荷主/業者の切り替え |
```

### After (New Format)
```markdown
#### 1.4.1 検索条件エリア

| No. | 画面項目名 | グリッド | データベース | データベース項目 | 種別 | 型 | 桁数 | 小数桁 | 必須 | I/O | 初期値 | 表示フォーマット | 備考 |
|     |           |         |             |                |      |     |      |        | 検/登/訂/削 |     |        |                |      |
| --- | --------- | ------- | ----------- | -------------- | ---- | --- | ---- | ------ | -------- | --- | ------ | -------------- | ---- |
| 1 | 荷主/業者 | - | MTB010_CODE_MGR (ITEM_CD=得意先マスタ区分) | cdNm | DropDownList | String | - | - | O/-/-/- | I | - | ドロップダウン | 荷主/業者の切り替え
バリデーション: CDropDownListValidator: 未選択エラー JCMNE000012 |
```

## ⚠️ Important Notes

1. **Original files are NOT modified** - New files are created with suffix
2. **Section detection** - Conversion logic depends on section names (検索条件エリア, 編集フォーム, 一覧グリッド)
3. **Empty values** - All empty fields default to `-`
4. **参照DB format** - Full text with conditions is preserved (e.g., `MTB010_CODE_MGR (ITEM_CD=...)`)

## 🐛 Troubleshooting

### Issue: Script fails with encoding error
**Solution:** Ensure all MD files are UTF-8 encoded

### Issue: Table not converted
**Solution:** Check that table has `| No. |` in header row

### Issue: Wrong 必須 format
**Solution:** Verify section name contains `検索`, `編集`, or `一覧`

## 📚 Related Files

- `../design-specs/*-基本設計_v2.md` - Original MD files
- `../design-specs/*-基本設計_v2_new_format.md` - Converted files
- `named-ranges-spec.yaml` - Excel template named ranges specification
- `template-audit-v1.json` - Excel template structure audit

## 🔗 Integration

After conversion, the new MD files can be used with:
- `../parser/data_tables_parser.py` - Parse tables to model objects
- `../injector/sheet_writers/*.py` - Write to Excel sheets
- `tdc-design-doc-xlsx-generator.py` - Main orchestrator

## 📅 Version History

- **v1.0** (2026-04-23): Initial version
  - Batch conversion support
  - 2-row header format
  - 必須 column split logic
  - バリデーション merge to 備考
