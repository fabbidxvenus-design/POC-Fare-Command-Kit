# Quick Start Guide - MD Table Conversion

## 🚀 Quick Commands

### Test Single File
```bash
cd v8_md_to_xlsx/tools
python test-convert-single-file.py
```

### Convert All Files
```bash
cd v8_md_to_xlsx/tools
python convert-md-table-format.py
```

### Clean Up Test Files
```bash
rm ../design-specs/*_TEST.md
```

## 📋 What Gets Converted

All files in `v8_md_to_xlsx/design-specs/` matching pattern `*-基本設計_v2.md`:

1. ✅ DriverMaster-基本設計_v2.md
2. ✅ InvoiceRegistration-基本設計_v2.md
3. ✅ InvoiceTableRegistration-基本設計_v2.md
4. ✅ KeyboardInvoiceRegistration-基本設計_v2.md
5. ✅ OkurijoHaisyaEdit-基本設計_v2.md
6. ✅ TokuisakiMaster-基本設計_v2.md

## 🎯 Output Files

New files created with `_new_format` suffix:
- `DriverMaster-基本設計_v2_new_format.md`
- `InvoiceRegistration-基本設計_v2_new_format.md`
- etc.

**Original files are NOT modified!**

## ✅ Verification Checklist

After conversion, check:

- [ ] Headers have 2 rows (column names + sub-headers)
- [ ] 必須 column shows `検/登/訂/削` format
- [ ] 検索条件エリア: `O` → `O/-/-/-`
- [ ] 編集フォーム: `O` → `-/O/O/-`
- [ ] 一覧グリッド: all `-/-/-/-`
- [ ] バリデーション merged into 備考 (separate line)
- [ ] New columns added: グリッド, 小数桁, 初期値 (all `-`)
- [ ] 項目ID column removed
- [ ] 参照DB keeps full text with conditions

## 📖 Full Documentation

See [README-conversion.md](./README-conversion.md) for detailed documentation.

## 🐛 Common Issues

### Issue: "No MD files found"
**Cause:** Running from wrong directory  
**Fix:** Run from `v8_md_to_xlsx/tools/` directory

### Issue: Encoding error
**Cause:** MD files not UTF-8 encoded  
**Fix:** Convert files to UTF-8

### Issue: Table not converted
**Cause:** Table header doesn't match expected format  
**Fix:** Ensure table has `| No. |` in first column

## 📞 Support

For issues or questions, check:
1. README-conversion.md (detailed docs)
2. Script comments in convert-md-table-format.py
3. Test output from test-convert-single-file.py
