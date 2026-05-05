# Bugfix Requirements Document

## Introduction

The v8_md_to_xlsx capturer package currently uses hardcoded CSS selectors to locate section bounding boxes in the DOM, which leads to incorrect bbox detection and section capture with fake/placeholder dimensions. This bug affects all screen captures where sections are identified by generic CSS selectors (e.g., ".ant-collapse", ".MuiDataGrid-root", "form.ant-form") that may match wrong elements or fail to find the actual section containers.

The fix will implement a DOM scanning approach that cross-references section names from the MD specification with visible text content in the DOM, using fuzzy matching to accurately identify the correct elements and return real bounding box coordinates.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN `md_section_reader.py` builds a scroll selector using `_build_scroll_selector()` THEN the system returns a hardcoded CSS selector from `_SELECTOR_MAP` based on keyword matching (e.g., "検索" → ".ant-collapse")

1.2 WHEN `browser_driver.py` calls `find_section_bbox()` with a generic CSS selector THEN the system may match wrong elements or multiple elements, returning bbox coordinates that do not correspond to the actual section

1.3 WHEN section images are captured using incorrect bbox coordinates THEN the system produces images with fake/placeholder dimensions (e.g., 1200x120 pixels) and suspiciously small file sizes (e.g., 761 bytes)

1.4 WHEN annotations are drawn on section images THEN the system places numbered circles at coordinates based on fake bbox values rather than actual DOM positions

1.5 WHEN the CSS selector is too generic (e.g., "form.ant-form") THEN the system may match the first form element found rather than the specific section form referenced in the MD specification

### Expected Behavior (Correct)

2.1 WHEN building a section locator THEN the system SHALL extract the section heading text from the MD specification (e.g., "1.4.1 検索条件エリア" → "検索条件エリア")

2.2 WHEN scanning the DOM for section elements THEN the system SHALL query all potential section containers within the main content area and extract their visible text content

2.3 WHEN matching MD section names to DOM elements THEN the system SHALL perform fuzzy text matching between the MD section name and each DOM element's text content to find the best match

2.4 WHEN a matching DOM element is found THEN the system SHALL return the accurate bounding box coordinates from `getBoundingClientRect()` for that specific element

2.5 WHEN no fuzzy match is found above a confidence threshold THEN the system SHALL fall back to the current CSS selector approach from `_SELECTOR_MAP` and log a warning

2.6 WHEN section images are captured using accurate bbox coordinates THEN the system SHALL produce images with real dimensions matching the actual DOM element size and appropriate file sizes

2.7 WHEN annotations are drawn on section images THEN the system SHALL place numbered circles at coordinates corresponding to the actual DOM positions of UI elements

### Unchanged Behavior (Regression Prevention)

3.1 WHEN capturing the S0 overview screenshot THEN the system SHALL CONTINUE TO capture the full page without using section-specific bbox detection

3.2 WHEN `_SELECTOR_MAP` is used as a fallback (no fuzzy match found) THEN the system SHALL CONTINUE TO return CSS selectors based on keyword matching as it does currently

3.3 WHEN `find_section_bbox()` receives a CSS selector that matches multiple elements THEN the system SHALL CONTINUE TO return the element with the largest area (most likely the main content section)

3.4 WHEN section capture fails after MAX_RETRIES attempts THEN the system SHALL CONTINUE TO mark the section as failed and proceed with remaining sections

3.5 WHEN the annotator draws bounding boxes and numbered circles on the overview image THEN the system SHALL CONTINUE TO use the same color palette and circle positioning logic

3.6 WHEN setup flows are executed before capture THEN the system SHALL CONTINUE TO support both manual override via `screen_flows.yaml` and auto-inferred flows from MD sections

3.7 WHEN capturing sections S1..SN THEN the system SHALL CONTINUE TO capture them before S0 overview to ensure all data is populated and visible
