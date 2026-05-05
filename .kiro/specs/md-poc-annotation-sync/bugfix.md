# Bugfix Requirements Document

## Introduction

This bugfix addresses annotation position mismatches between POC screenshots (ground truth) and MD design specification files. The user manually discovered that annotation positions/numbering in MD design spec files do not match the corresponding POC screenshot annotations. POC screenshots serve as the authoritative source of truth, and MD files must be synchronized to match POC exactly.

**Affected Files:**
- v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md
- v8_md_to_xlsx/design-specs/TokuisakiMaster-基本設計_v2.md
- v8_md_to_xlsx/design-specs/InvoiceRegistration-基本設計_v2.md
- v8_md_to_xlsx/design-specs/InvoiceTableRegistration-基本設計_v2.md
- v8_md_to_xlsx/design-specs/KeyboardInvoiceRegistration-基本設計_v2.md
- v8_md_to_xlsx/design-specs/OkurijoHaisyaEdit-基本設計_v2.md

**POC Screenshot Directories (Ground Truth):**
- v8_md_to_xlsx/screens-v8/POC/DriverMaster/
- v8_md_to_xlsx/screens-v8/POC/TokuisakiMaster/
- v8_md_to_xlsx/screens-v8/POC/InvoiceRegistration/
- v8_md_to_xlsx/screens-v8/POC/InvoiceTableRegistration/
- v8_md_to_xlsx/screens-v8/POC/KeyboardInvoiceRegistration/
- v8_md_to_xlsx/screens-v8/POC/OkurijoHaisyaEdit/

**Impact:** Inconsistency between documentation and actual UI implementation causes confusion for developers and testers.

---

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN comparing MD design spec annotation positions with POC screenshot annotations THEN the system shows mismatched annotation numbering/positions between the two sources

1.2 WHEN developers reference MD design spec files for UI implementation THEN they encounter annotations that do not correspond to the actual POC screenshot layout

1.3 WHEN testers validate UI against MD design specs THEN they find discrepancies between documented annotations and POC ground truth

### Expected Behavior (Correct)

2.1 WHEN comparing MD design spec annotation positions with POC screenshot annotations THEN the system SHALL show identical annotation numbering and positions between both sources

2.2 WHEN developers reference MD design spec files for UI implementation THEN they SHALL find annotations that exactly match the POC screenshot layout

2.3 WHEN testers validate UI against MD design specs THEN they SHALL find complete consistency between documented annotations and POC ground truth, with POC serving as the authoritative source

### Unchanged Behavior (Regression Prevention)

3.1 WHEN MD design spec files contain non-annotation content (text descriptions, tables, specifications) THEN the system SHALL CONTINUE TO preserve all non-annotation content unchanged

3.2 WHEN POC screenshots exist for screens not listed in the affected files THEN the system SHALL CONTINUE TO leave those unrelated MD files unchanged

3.3 WHEN processing MD files that have correct annotations matching POC THEN the system SHALL CONTINUE TO preserve those correct annotations without modification
