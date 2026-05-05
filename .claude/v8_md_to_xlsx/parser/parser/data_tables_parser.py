"""Parsers for 5 data tables from `*-基本設計_v2.md`:

1. 表示項目 → item_list (subsectioned: 検索条件エリア / 一覧グリッド / 編集フォーム)
2. イベント一覧 → events
3. データマッピング → transfer
4. エラーメッセージ → validation
5. 項目制御仕様 → control (derived from item_list)

Handles MD → model enum mapping with defensive fallbacks for unknown values.
"""
from __future__ import annotations

import re
from typing import Any

from .section_extractor import find_section_range, find_subsections
from .table_parser import parse_md_tables

# ─── Enum mappings (MD value → model Literal) ────────────────────────────────

_COMPONENT_TYPE_MAP = {
    "TextInput": "TextInput", "TextArea": "TextArea",
    "NumberInput": "NumberInput", "DatePicker": "DatePicker",
    "DropDownList": "DropDownList", "CAutoCompleteComboBox": "CAutoCompleteComboBox",
    "CRadioButton": "CRadioButton", "CCheckBox": "CCheckBox",
    "CMultiSelector": "CMultiSelector", "GridColumn": "GridColumn",
    "Label": "Label", "Button": "Button", "Link": "Link",
    "Image": "Image", "Panel": "Panel", "Tab": "Tab",
    # v5-style aliases
    "PartialMatchSelector": "CAutoCompleteComboBox",
    "TimeField": "TextInput",
    "ComboBox": "DropDownList",
    "CheckBox": "CCheckBox",
    "RadioButton": "CRadioButton",
}

_DATA_TYPE_MAP = {
    "String": "String", "Integer": "Integer", "Long": "Long",
    "Double": "Double", "BigDecimal": "BigDecimal",
    "Date": "Date", "DateTime": "DateTime", "Boolean": "Boolean",
    "boolean": "Boolean",
    "CodeMgrModel": "CodeMgrModel", "List": "List",
    "ArrayCollection": "ArrayCollection", "Object": "Object",
    "Number": "Integer",  # Flex Number → Integer fallback
    "int": "Integer", "float": "Double",
}

_IO_MAP = {
    "入力": "I", "出力": "O", "入出力": "I/O", "I/O": "I/O",
    "I": "I", "O": "O", "-": "-",
    "隠し": "-",
}

_EVENT_TYPE_MAP = {
    "ボタン": "ボタン", "画面": "ロード", "ロード": "ロード",
    "アンロード": "アンロード", "タイマー": "タイマー",
    "行選択": "行選択", "行クリック": "行クリック",
    "セル編集": "セル編集", "ドロップダウン": "ドロップダウン",
    "テキスト入力": "テキスト入力", "ラジオボタン": "ラジオボタン",
    "チェックボックス": "チェックボックス", "キーボード": "キーボード",
}

# Suffix patterns in parenthesized method names → event kind
# e.g. "textInputDriverCdChange" → フィールド変更, "hidePanelSearchDoubleClick" → ダブルクリック
_EVENT_METHOD_SUFFIX_MAP = [
    ("DoubleClick", "ダブルクリック"),
    ("Change",      "フィールド変更"),
]

# Method name prefixes that indicate screen lifecycle events (type=画面)
# e.g. onAssembleComplete, onLoad, onInitialize, creationComplete
_SCREEN_EVENT_PREFIXES = (
    "onAssemble", "onLoad", "onInit", "onCreation",
    "creationComplete", "applicationComplete", "initialize",
)
_SCREEN_EVENT_EXACT = {
    "onAssembleComplete", "creationComplete", "applicationComplete",
    "initialize", "onInitialize", "onLoad",
}


def _norm_component(raw: str | None) -> str:
    """Map MD 種別 → ComponentType enum. Fallback to TextInput."""
    if not raw:
        return "TextInput"
    v = raw.strip()
    return _COMPONENT_TYPE_MAP.get(v, "TextInput")


def _norm_data_type(raw: str | None) -> str:
    """Map MD データ型 → DataType enum. Fallback to String."""
    if not raw:
        return "String"
    v = raw.strip()
    # Handle "List<DriverModel>" → "List"
    if v.startswith("List") or "List<" in v:
        return "List"
    return _DATA_TYPE_MAP.get(v, "String")


def _norm_io(raw: str | None) -> str | None:
    """Map MD 入出力 → IoType enum."""
    if not raw:
        return None
    v = raw.strip()
    return _IO_MAP.get(v)


def _norm_required(raw: str | None) -> str | None:
    """Map MD 必須 → RequiredMark. Accepts ○/〇/yes/✓."""
    if not raw:
        return None
    v = raw.strip()
    if v in ("○", "〇", "✓", "yes", "Y", "Yes"):
        return "〇"
    return None


def _norm_event_kind(raw: str | None) -> str:
    """Map MD イベント type → EventType enum.

    Detection order:
    1. JP keyword in event label (e.g. "ボタンクリック" → ボタン)
    2. Camel-case method name suffix in parentheses (e.g. "...Change" → フィールド変更)
    3. Fallback: ボタン
    """
    if not raw:
        return "ボタン"
    v = raw.strip()
    # 1. JP keyword match
    for key in _EVENT_TYPE_MAP:
        if key in v:
            return _EVENT_TYPE_MAP[key]
    # 2. Extract parenthesized method name and check camelCase suffix
    m = re.search(r"\((\w+)\)", v)
    method = m.group(1) if m else None
    # 3. Screen lifecycle event detection (onAssembleComplete etc.) → ロード
    if method:
        if method in _SCREEN_EVENT_EXACT:
            return "ロード"
        for prefix in _SCREEN_EVENT_PREFIXES:
            if method.startswith(prefix):
                return "ロード"
        for suffix, kind in _EVENT_METHOD_SUFFIX_MAP:
            if method.endswith(suffix):
                return kind
    # 4. Plain text screen lifecycle keywords without parentheses → ロード
    v_lower = v.lower()
    if any(p.lower() in v_lower for p in _SCREEN_EVENT_EXACT):
        return "ロード"
    return "ボタン"


# ─── 1. Item list (画面項目一覧) ─────────────────────────────────────────────

def parse_item_list_tables(lines: list[str]) -> list[dict[str, Any]]:
    """Parse 1.4 表示項目 subsections → list of ItemEntry-shaped dicts."""
    subs = find_subsections(lines, "表示項目", subsection_level=4)
    entries: list[dict[str, Any]] = []
    running_no = 0
    for title, (s, e) in subs.items():
        # Clean section name: strip "1.4.1 " prefix and "(...)" suffix
        section = re.sub(r"^\d+(\.\d+)*\s*", "", title)
        section = re.sub(r"\s*\(.*\)", "", section).strip()
        tables = parse_md_tables(lines[s:e])
        if not tables:
            continue
        for row in tables[0]:
            running_no += 1
            io_val = _norm_io(row.get("入出力") or row.get("I/O"))
            req_mark = _norm_required(row.get("必須"))
            
            # Extract component_id from 項目ID column
            component_id_raw = (row.get("項目ID") or "").strip()
            component_id = component_id_raw if component_id_raw and component_id_raw != "-" else None
            
            entry = {
                "section": section,
                "no": int(row.get("No.", running_no)) if row.get("No.", "").isdigit() else running_no,
                "item_name": (row.get("項目名") or "").strip() or "(未記載)",
                "component_id": component_id,
                "grid": None,
                "db_table": (row.get("参照DB") or "").strip() or None,
                "db_col": (row.get("bind_field") or "").strip() or None,
                "component_type": _norm_component(row.get("種別")),
                "data_type": _norm_data_type(row.get("データ型")),
                "length": (row.get("最大文字数") or "").strip() or None,
                "decimal": None,
                "required_search": req_mark if "検索" in section else None,
                "required_insert": req_mark if "編集" in section else None,
                "required_update": req_mark if "編集" in section else None,
                "required_delete": None,
                "io": io_val,
                "default_value": None,
                "display_format": (row.get("表示形式") or "").strip() or None,
                "validation": (row.get("バリデーション") or "").strip() or None,
                "remarks": (row.get("備考") or "").strip() or None,
            }
            entries.append(entry)
    return entries


# ─── 2. Events (イベント一覧) ────────────────────────────────────────────────

def _build_event_remarks(
    event_name: str,
    behavior: str,
    service_call: str,
    process_name: str,
    check_flag: str,
    business_rules: dict[int, dict[str, str]],
) -> str:
    """Build rich remarks for Events sheet by analyzing event data and business rules.
    
    Args:
        event_name: Event name (e.g., "buttonSearchClick")
        behavior: 振る舞い column (e.g., "検索処理")
        service_call: サービス呼出 column (有り/無し)
        process_name: 処理名称 column (e.g., "doSearch")
        check_flag: チェック有無 column (e.g., "有り (検索バリデーション)" or "無し")
        business_rules: Map of rule_no → rule data
    
    Returns:
        Rich description string
    """
    parts = []
    
    # Base: behavior description
    if behavior and behavior != "-":
        parts.append(behavior)
    
    # Add service call info
    if service_call == "有り" and process_name and process_name != "-":
        parts.append(f"サービス: {process_name}")
    
    # Add validation info - check if check_flag contains "有り"
    if "有り" in check_flag:
        # Extract validation type from parentheses if available
        # e.g., "有り (検索バリデーション)" → "検索バリデーション実行"
        import re
        match = re.search(r'\(([^)]+)\)', check_flag)
        if match:
            validation_type = match.group(1)
            parts.append(f"{validation_type}実行")
        else:
            # Fallback: infer from event name or behavior
            if "検索" in event_name or "検索" in behavior:
                parts.append("検索バリデーション実行")
            elif "登録" in event_name or "更新" in event_name or "削除" in event_name:
                parts.append("更新バリデーション実行")
            elif "入力" in behavior or "チェック" in behavior:
                parts.append("入力チェック実行")
            else:
                parts.append("バリデーション実行")
    
    # Special cases based on event patterns
    if "onAssemble" in event_name or "初期" in behavior:
        parts.append("マスタデータ取得、コンポーネント初期化")
    elif "Grid" in event_name or "行選択" in behavior:
        parts.append("選択行データをフォームに反映")
    elif "Clear" in event_name or "クリア" in behavior:
        parts.append("入力フォームをクリア")
    elif "Csv" in event_name or "CSV" in behavior:
        parts.append("グリッドデータをCSVファイルに出力")
    elif "Address" in event_name or "住所検索" in behavior:
        parts.append("住所検索サブ画面を表示")
    elif "Collect" in event_name or "回収マスタ" in behavior:
        parts.append("回収マスタ登録サブ画面を表示")
    elif "Mail" in event_name or "メール" in behavior:
        parts.append("メール内容変更サブ画面を表示")
    elif "Change" in event_name and "Combobox" in event_name:
        parts.append("選択値に応じてフィルタリング")
    elif "DoubleClick" in event_name or "折りたたみ" in behavior:
        parts.append("パネルの折りたたみ/展開")
    
    return "。".join(parts) if parts else "直接処理"


def parse_events_table(
    lines: list[str],
    business_rules: dict[int, dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Parse 1.6 イベント一覧 table.
    
    Args:
        lines: Full MD file lines
        business_rules: Optional business rules map (for rich remarks)
    
    Returns:
        List of event entry dicts
    """
    s, e = find_section_range(lines, "イベント一覧")
    if s == e == 0:
        return []
    tables = parse_md_tables(lines[s:e])
    if not tables:
        return []
    
    # Parse business rules if not provided
    if business_rules is None:
        business_rules = _parse_business_rules(lines)
    
    entries: list[dict[str, Any]] = []
    for i, row in enumerate(tables[0]):
        event_name = (row.get("イベント") or "").strip()
        behavior = (row.get("振る舞い") or "").strip()
        service_call = (row.get("サービス呼出") or "").strip()
        process_name = (row.get("処理名称") or "").strip()
        check_flag = (row.get("チェック有無") or "").strip()
        
        # Extract event kind from event name
        kind = _norm_event_kind(event_name)
        
        # Map 画面遷移: ○→〇, x→×, △→△
        nav_raw = (row.get("画面遷移") or "").strip()
        if nav_raw == "○" or nav_raw == "〇":
            navigation = "〇"
        elif nav_raw == "△":
            navigation = "△"
        else:
            navigation = "×"
        
        # Map 画面部分更新: サービス呼出=有り→〇, 無し→×
        partial_update = "〇" if service_call == "有り" else "×"
        
        # Build rich remarks
        remarks = _build_event_remarks(
            event_name, behavior, service_call, process_name, check_flag, business_rules
        )
        
        entries.append({
            "no": int(row.get("No.", i + 1)) if row.get("No.", "").isdigit() else i + 1,
            "event_kind": kind,
            "event_name": event_name or "(未記載)",
            "event_detail": behavior or "(未記載)",
            "navigation": navigation,
            "partial_update": partial_update,
            "reload": None,  # Always None (not derivable from MD)
            "remarks": remarks,
        })
    return entries


# ─── 3. Transfer (項目移送一覧 / データマッピング) ─────────────────────────────

def _parse_business_rules(lines: list[str]) -> dict[int, dict[str, str]]:
    """Parse 1.9 業務ルール section and return dict of rule_no → rule_data.
    
    Returns:
        {
            11: {"rule": "住所分割保存", "condition": "新規登録/更新時", "content": "入力住所を先頭30byteを..."},
            12: {"rule": "地区コード分割", "condition": "更新リクエスト構築時", "content": "画面上の5桁地区コードを..."},
            ...
        }
    """
    s, e = find_section_range(lines, "業務ルール")
    if s == e == 0:
        return {}
    
    tables = parse_md_tables(lines[s:e])
    if not tables:
        return {}
    
    rules = {}
    for row in tables[0]:
        no_str = (row.get("No.") or "").strip()
        if not no_str.isdigit():
            continue
        
        rule_no = int(no_str)
        rules[rule_no] = {
            "rule": (row.get("ルール") or "").strip(),
            "condition": (row.get("条件") or "").strip(),
            "content": (row.get("処理内容") or "").strip(),
        }
    
    return rules


def _build_transfer_remarks(
    item: dict[str, Any],
    business_rules: dict[int, dict[str, str]],
) -> str:
    """Build rich remarks for Transfer sheet by analyzing Item entry and Business Rules.
    
    Args:
        item: Item entry dict from parse_item_list_tables
        business_rules: Map of rule_no → rule data
    
    Returns:
        Rich description string (e.g., "直接マッピング", "画面→DB: 先頭30byteを...")
    """
    item_name = item.get("item_name", "")
    item_remarks = (item.get("remarks") or "").strip()
    component_type = item.get("component_type")
    component_id = item.get("component_id") or ""
    db_table = item.get("db_table") or ""
    
    # Pattern 1: Address split (30byte) - Rule 11
    if "住所" in item_name and "30byte" in item_remarks:
        return "画面→DB: 先頭30byteをADR01、残りをADR02に分割\nDB→画面: ADR01+ADR02を連結"
    
    # Pattern 2: District code split (2+3 digits) - Rule 12
    if "地区" in item_name and "5桁" in item_remarks:
        return "画面→DB: 先頭2桁をCD01、残り3桁をCD02に分割\nDB→画面: CD01+CD02を連結（5桁）"
    
    # Pattern 3: Code master lookup
    if "MTB010_CODE_MGR" in db_table:
        parts = ["MTB010_CODE_MGRから名称取得"]
        # Add code value hints from remarks if available
        if item_remarks and ("=" in item_remarks or "、" in item_remarks):
            # Extract hints like "N=荷主、O=業者"
            parts.append(item_remarks.split("。")[0] if "。" in item_remarks else item_remarks)
        return "\n".join(parts)
    
    # Pattern 4: Conditional mapping - Rule 17 (frontSystemCd=03)
    # Check Business Rule 17 for conditional mapping logic
    rule_17 = business_rules.get(17)
    if rule_17:
        rule_condition = rule_17.get("condition", "")
        rule_content = rule_17.get("content", "")
        # Check if this field is mentioned in Rule 17
        if "担当者名" in item_name and "担当者名" in rule_content and "frontSystemCd=03" in rule_condition:
            return "frontSystemCd=03の場合はeigyoTantoNmにマッピング"
        if "メールアドレス" in item_name and "メールアドレス" in rule_content and "frontSystemCd=03" in rule_condition:
            return "frontSystemCd=03の場合はeigyoTantoMailaddressにマッピング"
    
    # Pattern 5: Radio button group
    if component_type == "CRadioButton" and "/" in component_id:
        return "0=無し、1=有り\nラジオボタングループ"
    
    # Pattern 6: Search criteria only (no DB save)
    if item.get("section") == "検索条件エリア" and not item.get("db_col"):
        if "部分一致" in item_remarks:
            return "検索条件（部分一致）、DBには保存しない"
        return "検索条件のみ、DBには保存しない"
    
    # Pattern 7: Display only (code master name conversion)
    if "名称変換" in item_remarks or "表示のみ" in item_remarks:
        return "MTB010_CODE_MGRから名称変換して表示のみ"
    
    # Pattern 8: Concatenated display
    if "連結" in item_remarks and "表示" in item_remarks:
        return item_remarks
    
    # Default: Direct mapping
    return "直接マッピング"


def _determine_dto_class(item: dict[str, Any]) -> str:
    """Determine DTO class name based on item characteristics.
    
    Args:
        item: Item entry dict
    
    Returns:
        "TokuisakiModel" or "TokuisakiMasterDto"
    """
    # Search criteria without DB binding → TokuisakiMasterDto
    if item.get("section") == "検索条件エリア" and not item.get("db_col"):
        return "TokuisakiMasterDto"
    
    # Display-only derived fields → TokuisakiModel (with suffix Nm)
    item_name = item.get("item_name", "")
    if item_name.endswith("名") and item.get("io") == "O":
        return "TokuisakiModel"
    
    # Default: TokuisakiModel (entity fields)
    return "TokuisakiModel"


def _convert_to_snake_case(camel: str) -> str:
    """Convert camelCase to UPPER_SNAKE_CASE for DB column names."""
    import re
    # Insert underscore before uppercase letters
    snake = re.sub('([a-z0-9])([A-Z])', r'\1_\2', camel)
    return snake.upper()


def derive_transfer_from_items(
    item_entries: list[dict[str, Any]],
    lines: list[str],
) -> list[dict[str, Any]]:
    """Derive Transfer sheet (項目移送一覧) from Item List entries.
    
    This is the NEW approach - Transfer sheet is NOT parsed from section 1.8,
    but DERIVED from section 1.4 (Item List) + Business Rules.
    
    Args:
        item_entries: Parsed item list entries (from parse_item_list_tables)
        lines: Full MD file lines (for parsing business rules)
    
    Returns:
        List of transfer entry dicts
    """
    # Parse Business Rules for rich remarks generation
    business_rules = _parse_business_rules(lines)
    
    entries: list[dict[str, Any]] = []
    running_no = 0
    
    # Filter: Only 編集フォーム and 検索条件エリア (exclude 一覧グリッド)
    for item in item_entries:
        section = item.get("section", "")
        if section == "一覧グリッド":
            continue  # Skip grid columns
        
        running_no += 1
        
        # Determine DTO class
        dto_class = _determine_dto_class(item)
        
        # Get bind_field (DTO field name in camelCase)
        dto_field = (item.get("db_col") or "").strip() or None
        
        # Get DB table and column
        db_table = (item.get("db_table") or "").strip() or None
        db_col = None
        if dto_field and db_table and db_table != "-":
            # Convert camelCase to UPPER_SNAKE_CASE
            db_col = _convert_to_snake_case(dto_field)
        
        # Build rich remarks
        remarks = _build_transfer_remarks(item, business_rules)
        
        entries.append({
            "no": running_no,
            "dto_info": dto_class,
            "dto_phys_name": dto_field or "(未記載)",
            "data_type": item.get("data_type") or "String",
            "db_table": db_table,
            "db_col": db_col,
            "screen_item": item.get("item_name"),
            "display": item.get("component_id"),
            "remarks": remarks,
        })
    
    return entries


def parse_transfer_table(
    lines: list[str],
    item_entries: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Parse Transfer sheet - DEPRECATED, use derive_transfer_from_items instead.
    
    This function is kept for backward compatibility but should not be used.
    Transfer sheet should be derived from Item List, not parsed from section 1.8.
    """
    # If item_entries provided, use new derive approach
    if item_entries:
        return derive_transfer_from_items(item_entries, lines)
    
    # Fallback: old approach (parse section 1.8 - DTO mapping)
    # This is NOT the correct Transfer sheet!
    s, e = find_section_range(lines, "データマッピング")
    if s == e == 0:
        return []
    tables = parse_md_tables(lines[s:e])
    if not tables:
        return []
    
    entries: list[dict[str, Any]] = []
    for i, row in enumerate(tables[0]):
        raw_io = (row.get("I/O") or "").strip()
        io_map = {"In": "I", "Out": "O", "In/Out": "I/O"}
        io = io_map.get(raw_io)
        
        entries.append({
            "no": int(row.get("No.", i + 1)) if row.get("No.", "").isdigit() else i + 1,
            "dto_info": (row.get("DTO Class") or "").strip() or "(未記載)",
            "dto_phys_name": (row.get("DTO Field") or "").strip() or "(未記載)",
            "data_type": _norm_data_type(row.get("Java Type")),
            "db_table": (row.get("DB Table") or "").strip() or None,
            "db_col": (row.get("DB Column") or "").strip() or None,
            "screen_item": (row.get("画面項目名") or "").strip() or None,
            "display": None,
            "remarks": "直接マッピング",  # Fallback default
        })
    return entries


# ─── 4. Validation (バリデーション仕様 / エラーメッセージ) ─────────────────────

def _infer_validation_kind(check_summary: str, check_detail: str, message_id: str | None) -> str:
    """Infer validation 種別 from check content when MD does not provide it explicitly.

    Priority: keyword match in check_summary → check_detail → message_id → default.
    """
    combined = f"{check_summary} {check_detail} {message_id or ''}".lower()
    # 排他チェック: optimistic lock / concurrent update
    if any(k in combined for k in ("排他", "楽観", "notsinglerow", "optimistic", "concurrent")):
        return "排他チェック"
    # フォーマットチェック: format / pattern validation
    if any(k in combined for k in ("形式", "フォーマット", "format", "pattern", "時刻", "日付", "桁")):
        return "フォーマットチェック"
    # 業務チェック: business logic / service-layer
    if any(k in combined for k in ("業務", "validfor", "helper.", "logic", "business")):
        return "業務チェック"
    # システムエラー: infrastructure / service call failure
    if any(k in combined for k in ("サービス", "呼び出し", "サーバー", "service", "system", "exception", "runtime")):
        return "システムエラー"
    # 必須チェック: required / empty check (default)
    return "必須チェック"


def _build_validation_remarks(
    kind: str,
    check_summary: str,
    severity: str,
    source: str,
    original_remarks: str | None,
) -> str:
    """Build rich remarks for Validation sheet.
    
    Args:
        kind: Validation kind (必須チェック, フォーマットチェック, etc.)
        check_summary: Check summary (表示条件)
        severity: Message severity (Error, Warning, Info)
        source: Source location (画面側, API側)
        original_remarks: Original remarks from MD
    
    Returns:
        Rich description string
    """
    parts = []
    
    # Base: validation kind + source
    parts.append(f"{kind}（{source}）")
    
    # Add severity if not Error (Error is default)
    if severity != "Error":
        parts.append(f"レベル: {severity}")
    
    # Add check summary context
    if check_summary and check_summary != "(未記載)":
        # Extract key info from summary
        if "未選択" in check_summary or "未入力" in check_summary:
            parts.append("入力必須項目")
        elif "超過" in check_summary or "以下" in check_summary:
            parts.append("文字数制限")
        elif "形式" in check_summary or "不正" in check_summary or "桁" in check_summary:
            parts.append("入力形式検証")
        elif "存在" in check_summary or "未登録" in check_summary:
            parts.append("マスタ存在チェック")
        elif "失敗" in check_summary or "ロック" in check_summary:
            parts.append("排他制御")
        elif "完了" in check_summary or "成功" in check_summary:
            parts.append("処理完了通知")
        elif "0件" in check_summary or "結果" in check_summary:
            parts.append("検索結果通知")
    
    # Add original remarks if available
    if original_remarks:
        parts.append(original_remarks)
    
    return "。".join(parts)


def parse_validation_table(lines: list[str]) -> list[dict[str, Any]]:
    """Parse 1.10 エラーメッセージ table."""
    s, e = find_section_range(lines, "エラーメッセージ")
    if s == e == 0:
        return []
    tables = parse_md_tables(lines[s:e])
    if not tables:
        return []
    entries: list[dict[str, Any]] = []
    for i, row in enumerate(tables[0]):
        kind_raw = (row.get("種別") or "Error").strip()
        severity_map = {"Error": "Error", "Warning": "Warning", "Info": "Info"}
        severity = severity_map.get(kind_raw, "Error")
        check_summary = (row.get("表示条件") or "").strip() or "(未記載)"
        check_detail = (row.get("メッセージ") or "").strip() or "(未記載)"
        message_id = (row.get("エラーID") or "").strip() or None
        source = (row.get("発生元") or "").strip() or "画面側"
        original_remarks = (row.get("備考") or "").strip() or None
        
        # Infer validation kind
        kind = _infer_validation_kind(check_summary, check_detail, message_id)
        
        # Build rich remarks
        remarks = _build_validation_remarks(kind, check_summary, severity, source, original_remarks)
        
        entries.append({
            "no": i + 1,
            "kind": kind,
            "check_summary": check_summary,
            "check_detail": check_detail,
            "message_severity": severity,
            "message_id": message_id,
            "remarks": remarks,
        })
    return entries


# ─── 5. Control (derived from item_list) ─────────────────────────────────────

def derive_control_from_items(item_entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate 項目制御仕様 entries from parsed item_list.

    Rules:
    - Each item → ControlItem with same (section, no, item_name)
    - edit_mode: "〇" if io is I or I/O, "×" if O or -, else None
    - search_mode: "〇" if section is 検索条件エリア, else "×"
    - remarks: rich description based on io, validation, and original remarks
    """
    results: list[dict[str, Any]] = []
    for entry in item_entries:
        io = entry.get("io")
        section = entry.get("section") or ""
        validation = (entry.get("validation") or "").strip()  # バリデーション column
        original_remarks = (entry.get("remarks") or "").strip()  # 備考 column
        
        edit_mode = "〇" if io in ("I", "I/O") else "×"
        search_mode = "〇" if "検索" in section else "×"
        
        # Build rich remarks based on I/O type
        if io in ("I", "I/O"):
            # Input items: 入力項目。{validation}。{remarks}
            parts = ["入力項目"]
            if validation and validation != "-":
                parts.append(validation)
            if original_remarks:
                parts.append(original_remarks)
            remarks = "。".join(parts)
        elif io == "O":
            # Output-only items: 表示専用項目（出力のみ）。{remarks}
            parts = ["表示専用項目（出力のみ）"]
            if original_remarks:
                parts.append(original_remarks)
            remarks = "。".join(parts)
        else:
            # Fallback for unknown I/O types
            remarks = f"io={io or '-'} section={section or '-'}"
        
        results.append({
            "section": section or None,
            "no": entry["no"],
            "item_name": entry["item_name"],
            "edit_mode": edit_mode,
            "search_mode": search_mode,
            "add_mode": None,
            "remarks": remarks,
        })
    return results
