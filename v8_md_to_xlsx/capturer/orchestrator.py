"""CaptureOrchestrator — coordinates the full capture pipeline."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import yaml

from .exceptions import CaptureRunError
from .models import CaptureResult, SectionBBox, SectionCapturePlan
from .annotator import PALETTE

_MAX_RETRIES = 3
_RETRY_DELAY = 2.0
_SCREEN_FLOWS_PATH = Path(__file__).parent / "screen_flows.yaml"


class CaptureOrchestrator:
    """Coordinates ServerManager, BrowserDriver, MDSectionReader, and Annotator."""

    MAX_RETRIES = _MAX_RETRIES
    RETRY_DELAY = _RETRY_DELAY

    def __init__(
        self,
        server_manager: Any,
        browser_driver: Any,
        reader: Any,
        annotator: Any,
        screen_map: dict[str, str],
    ) -> None:
        self.server_manager = server_manager
        self.browser_driver = browser_driver
        self.reader = reader
        self.annotator = annotator
        self.screen_map = screen_map

    def run(
        self,
        md_path: Path,
        out_dir: Path,
        annotate: bool = True,
        force: bool = False,
    ) -> CaptureResult:
        """Run the full capture pipeline for one MD file."""
        md_path = Path(md_path)
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        plans = self.reader.read(md_path)
        raw_lines = md_path.read_text(encoding="utf-8-sig").split("\n") if md_path.exists() else []
        screen_name = self.reader._extract_screen_name(md_path, raw_lines)
        url_path = self.screen_map.get(screen_name)

        result = CaptureResult(screen_name=screen_name, out_dir=out_dir, plans=plans)
        base_url = f"http://localhost:{getattr(self.server_manager, 'vite_port', 5173)}"

        with self.server_manager:
            with self.browser_driver:
                # 1. Login and navigate to the screen via sidebar menu
                self.browser_driver.login(base_url)
                if url_path:
                    self.browser_driver.navigate(f"{base_url}{url_path}")
                else:
                    print(f"  [WARN] screen '{screen_name}' not in screen_map, using current page")

                # 2. Run screen-specific setup flow to populate data
                # Priority: screen_flows.yaml override → auto-inferred from MD sections
                screen_flows = {}
                if _SCREEN_FLOWS_PATH.exists():
                    screen_flows = yaml.safe_load(_SCREEN_FLOWS_PATH.read_text(encoding="utf-8")) or {}

                if screen_name in screen_flows:
                    setup_steps = screen_flows[screen_name] or []
                    print(f"  Using manual setup flow ({len(setup_steps)} steps)...")
                else:
                    setup_steps = self.reader.infer_setup_flow(plans)
                    if setup_steps:
                        print(f"  Using auto-inferred setup flow ({len(setup_steps)} steps)...")

                # 2a. Pre-collect field bboxes BEFORE setup flow
                # (some sections like Search Area may be collapsed/hidden after setup)
                section_plans = [p for p in plans if p.index > 0]
                pre_field_bboxes: dict[str, list] = {}
                if annotate:
                    # Expand any collapsed panels so fields are visible for bbox detection
                    try:
                        self.browser_driver._page.evaluate("""() => {
                            // Click any collapsed ant-collapse headers to expand them
                            const headers = document.querySelectorAll(
                                '.ant-collapse-header[aria-expanded="false"], ' +
                                '.ant-collapse-item:not(.ant-collapse-item-active) .ant-collapse-header'
                            );
                            headers.forEach(h => h.click());
                        }""")
                        self.browser_driver._page.wait_for_timeout(500)
                    except Exception:
                        pass
                    # Only pre-collect for non-search sections
                    # Search sections should be collected after setup flow when data is populated
                    for plan in section_plans:
                        if plan.items and plan.scroll_selector:
                            # Skip search sections - they need setup flow first
                            if "検索" in plan.name or "Search" in plan.name:
                                continue
                            if (
                                ".MuiDataGrid-root" in plan.scroll_selector
                                or plan.scroll_selector.startswith("__DATAGRID_INDEX__:")
                            ):
                                continue
                            if self.browser_driver.section_has_tabs(plan.scroll_selector):
                                continue
                            pre_field_bboxes[plan.name] = self.browser_driver.find_field_bboxes(
                                plan.scroll_selector, plan.items
                            )

                if setup_steps:
                    self.browser_driver.execute_setup_flow(setup_steps)

                # 3. Collect section bboxes from DOM (for S0 annotation and section crops)
                section_bboxes = self._collect_section_bboxes(section_plans)
                # Map index → bbox dict for quick lookup
                bbox_by_index = {
                    b.section_name: {"x": b.x, "y": b.y, "width": b.width, "height": b.height}
                    for b in section_bboxes
                }

                # 4. Capture S1..SN — crop to DOM bbox
                overview_plan = plans[0]
                overview_path = out_dir / f"{overview_plan.slug}.png"

                for plan in plans[1:]:
                    out_path = out_dir / f"{plan.slug}.png"
                    if not force and out_path.exists():
                        result.succeeded.append(plan.index)
                        continue
                    bbox = bbox_by_index.get(plan.name)
                    ok = self._capture_with_retry(plan, out_path, bbox=bbox)
                    if ok and annotate:
                        # Use pre-collected bboxes (before setup) for sections that may be hidden after setup
                        # Fall back to post-setup query for sections that appear after setup (e.g. EditForm)
                        is_datagrid = bool(
                            plan.scroll_selector
                            and (
                                ".MuiDataGrid-root" in plan.scroll_selector
                                or plan.scroll_selector.startswith("__DATAGRID_INDEX__:")
                            )
                        )
                        is_tabbed = bool(
                            not is_datagrid
                            and plan.scroll_selector
                            and self.browser_driver.section_has_tabs(plan.scroll_selector)
                        )
                        if is_datagrid:
                            field_bboxes = self.browser_driver.datagrid_stitched_field_bboxes(plan.items)
                            annotation_bbox = {"x": 8, "y": 8, "width": 0, "height": 0}
                        elif is_tabbed:
                            field_bboxes = self.browser_driver.tabbed_stitched_field_bboxes()
                            annotation_bbox = {"x": 0, "y": 0, "width": 0, "height": 0}
                        else:
                            field_bboxes = pre_field_bboxes.get(plan.name)
                            annotation_bbox = bbox
                        if not is_datagrid and not is_tabbed and not field_bboxes and plan.items:
                            field_bboxes = self.browser_driver.find_field_bboxes(
                                plan.scroll_selector, plan.items
                            )
                        self._safe_annotate_section(out_path, plan.items, field_bboxes or [], annotation_bbox)
                    if ok:
                        result.succeeded.append(plan.index)
                    else:
                        result.failed.append(plan.index)

                # 5. Capture S0 overview last (all sections visible with data)
                if force or not overview_path.exists():
                    self.browser_driver.scroll_to_top()
                    ok = self._capture_with_retry(overview_plan, overview_path)
                    if ok and annotate:
                        # Section captures can change UI state (for example active tabs).
                        # Re-read bboxes for the overview so annotations match the
                        # currently visible DOM in the final overview screenshot.
                        overview_bboxes = self._collect_section_bboxes(section_plans)
                        self._safe_annotate_overview(overview_path, overview_bboxes)
                    if ok:
                        result.succeeded.append(overview_plan.index)
                    else:
                        result.failed.append(overview_plan.index)
                else:
                    result.succeeded.append(overview_plan.index)

        self._print_summary(result)

        if result.all_failed:
            raise CaptureRunError(
                f"All {len(plans)} sections failed for screen '{screen_name}'"
            )
        return result

    def _collect_section_bboxes(self, section_plans: list[SectionCapturePlan]) -> list[SectionBBox]:
        """Query DOM bounding boxes for each section selector.
        
        Uses fuzzy text matching first (via section_text), then falls back to CSS selector.
        Logs which method was used for each section.
        """
        bboxes = []
        for i, plan in enumerate(section_plans):
            if not plan.scroll_selector:
                continue
            # Pass section_text to enable fuzzy text matching
            # Browser driver will try text matching first, then fall back to CSS selector
            rect = self.browser_driver.find_section_bbox(
                plan.scroll_selector,
                section_name=plan.section_text
            )
            if rect:
                bboxes.append(SectionBBox(
                    section_name=plan.name,
                    x=int(rect["x"]),
                    y=int(rect["y"]),
                    width=int(rect["width"]),
                    height=int(rect["height"]),
                    color=PALETTE[i % len(PALETTE)],
                ))
            else:
                print(f"  [WARN] bbox not found for section '{plan.name}' ({plan.scroll_selector})")
        return bboxes

    def _capture_with_retry(self, plan: SectionCapturePlan, out_path: Path, bbox: dict | None = None) -> bool:
        """Capture one section with up to MAX_RETRIES attempts."""
        for attempt in range(self.MAX_RETRIES):
            try:
                if plan.index == 0:
                    # S0: full-page overview
                    self.browser_driver.screenshot(out_path, full_page=True)
                elif plan.scroll_selector and (
                    ".MuiDataGrid-root" in plan.scroll_selector
                    or plan.scroll_selector.startswith("__DATAGRID_INDEX__:")
                ):
                    # MUI DataGrid virtualizes content in an internal scroller.
                    # Capture all scroll tiles and stitch them into one section image.
                    self.browser_driver.screenshot_datagrid_full(out_path, plan.scroll_selector, plan.items)
                elif plan.scroll_selector and self.browser_driver.section_has_tabs(plan.scroll_selector):
                    # Only the active tab pane is visible, so capture each tab and stitch.
                    self.browser_driver.screenshot_tabbed_section_full(out_path, plan.scroll_selector, plan.items, bbox)
                elif bbox:
                    # S1..SN: crop to DOM bounding box
                    self.browser_driver.screenshot_bbox(out_path, bbox)
                else:
                    # Fallback: scroll + viewport screenshot
                    if plan.scroll_selector:
                        found = self.browser_driver.scroll_to(plan.scroll_selector)
                        if not found:
                            print(f"  [WARN] selector '{plan.scroll_selector}' not found for {plan.name}")
                    self.browser_driver.screenshot(out_path, full_page=False)
                return True
            except Exception as exc:
                print(f"  [WARN] attempt {attempt + 1}/{self.MAX_RETRIES} failed for {plan.name}: {exc}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
        return False

    def _safe_annotate_overview(self, img_path: Path, section_bboxes: list[SectionBBox]) -> None:
        try:
            self.annotator.annotate_overview(img_path, section_bboxes)
        except Exception as exc:
            print(f"  [WARN] overview annotation failed: {exc}")

    def _safe_annotate_section(self, img_path: Path, items: list[str], field_bboxes: list = [], section_bbox: dict | None = None) -> None:
        try:
            self.annotator.annotate_section(img_path, items, field_bboxes, section_bbox)
        except Exception as exc:
            print(f"  [WARN] section annotation failed: {exc}")

    def _print_summary(self, result: CaptureResult) -> None:
        total = len(result.plans)
        print(f"\n[Capture Summary] {result.screen_name}")
        print(f"  Total:   {total}")
        print(f"  Success: {result.success_count}")
        print(f"  Failed:  {result.failure_count}")
        if result.failed:
            failed_names = [result.plans[i].name for i in result.failed if i < len(result.plans)]
            print(f"  Failed sections: {', '.join(failed_names)}")
