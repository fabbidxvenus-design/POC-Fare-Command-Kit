# Bugfix Requirements Document

## Introduction

The 画面レイアウト (Screen Layout) sheet in the generated XLSX output has two rendering issues related to S1/S2/S3 sections that are populated from MD section 1.4 subsections:

1. **Empty section rendering**: When a screen has fewer than 3 subsections in MD section 1.4, the template still renders empty S3 (or S2/S3) sections with empty table rows and placeholder headers
2. **Missing subsection area type**: Section headers do not include the subsection area type (e.g., "検索条件エリア", "一覧グリッド") that appears in the MD file below the subsection title

These issues result in unnecessary empty sections in the output and incomplete section header information, reducing document quality and clarity.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a screen has only 2 subsections in MD section 1.4 THEN the system renders an empty S3 section with placeholder header "■ S3: 編集フォーム" and empty item table rows

1.2 WHEN a screen has only 1 subsection in MD section 1.4 THEN the system renders empty S2 and S3 sections with placeholder headers and empty item table rows

1.3 WHEN rendering section headers for S1/S2/S3 THEN the system does not include the subsection area type (e.g., "■ 検索条件エリア") that appears in the MD file below the subsection title

### Expected Behavior (Correct)

2.1 WHEN a screen has only 2 subsections in MD section 1.4 THEN the system SHALL render only S1 and S2 sections without rendering an empty S3 section

2.2 WHEN a screen has only 1 subsection in MD section 1.4 THEN the system SHALL render only the S1 section without rendering empty S2 or S3 sections

2.3 WHEN rendering section headers for S1/S2/S3 THEN the system SHALL include the subsection area type below the section title line (e.g., "■ 検索条件エリア") if present in the MD file

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a screen has exactly 3 subsections in MD section 1.4 THEN the system SHALL CONTINUE TO render all three sections (S1, S2, S3) with their respective items

3.2 WHEN rendering section items (項目名 and 種別 columns) THEN the system SHALL CONTINUE TO display item names and component types correctly in columns AF and AP

3.3 WHEN a section has more items than the template slots (>5 items) THEN the system SHALL CONTINUE TO insert extra rows and clone styles correctly

3.4 WHEN rendering the S0 overview section THEN the system SHALL CONTINUE TO populate 画面概要, 機能一覧, 業務ルール, 画面構成, and 画面遷移 fields correctly

3.5 WHEN rendering section title headers THEN the system SHALL CONTINUE TO display the format "■ S{N}: {subsection_title}（{item_count}項目）"
