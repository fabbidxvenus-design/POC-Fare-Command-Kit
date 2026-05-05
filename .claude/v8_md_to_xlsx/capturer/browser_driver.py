"""BrowserDriver — Playwright wrapper for headless Chromium."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import List, Optional

from rapidfuzz import fuzz

from .models import FieldBBox

logger = logging.getLogger(__name__)

# Playwright is an optional dependency; import lazily so tests can mock it.
_playwright_mod = None


def _get_playwright():
    global _playwright_mod
    if _playwright_mod is None:
        from playwright.sync_api import sync_playwright
        _playwright_mod = sync_playwright
    return _playwright_mod


class BrowserDriver:
    """Headless Chromium driver using Playwright.

    Viewport: 1440×900 (fixed per design spec).
    """

    VIEWPORT = {"width": 1440, "height": 900}
    NETWORK_IDLE_TIMEOUT = 500  # ms

    def __init__(self) -> None:
        self._playwright = None
        self._browser = None
        self._page = None
        self._last_datagrid_headers: list[dict] = []
        self._last_tab_field_bboxes: list[FieldBBox] = []

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Launch headless Chromium with 1440×900 viewport."""
        sync_playwright = _get_playwright()
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=True)
        self._page = self._browser.new_page(viewport=self.VIEWPORT)

    def stop(self) -> None:
        """Close browser and release all resources."""
        try:
            if self._browser is not None:
                self._browser.close()
        finally:
            if self._playwright is not None:
                self._playwright.stop()
            self._browser = None
            self._page = None
            self._playwright = None

    # ------------------------------------------------------------------
    # Navigation & interaction
    # ------------------------------------------------------------------

    def login(
        self,
        base_url: str,
        username: str = "admin",
        password: str = "admin",
    ) -> None:
        """Navigate to base URL and handle account selection or login form."""
        # Vite keeps a dev websocket open for HMR, so Playwright's
        # "networkidle" can hang even after the React app is usable.
        self._page.goto(base_url, wait_until="domcontentloaded")
        self._page.wait_for_load_state("load", timeout=10000)

        # Case 1: JIGS-TMS POC account selection screen.
        # Prefer visible account text because React serializes inline styles
        # differently across builds, making style-based selectors brittle.
        for account_text in ("田中太郎", "橘 龍杜", "山田一郎"):
            try:
                account = self._page.get_by_text(account_text, exact=True)
                account.first.wait_for(state="visible", timeout=5000)
                account.first.click()
                self._page.wait_for_timeout(1500)
                return
            except Exception:
                continue

        account_card = self._page.query_selector("div[style*='cursor']")
        if account_card:
            account_card.click()
            self._page.wait_for_timeout(1500)
            return

        # Case 2: Standard username/password login form
        username_input = self._page.query_selector("input[name='username'], input[type='text']")
        password_input = self._page.query_selector("input[name='password'], input[type='password']")
        if username_input and password_input:
            username_input.fill(username)
            password_input.fill(password)
            self._page.click("button[type='submit'], input[type='submit']")
            self._page.wait_for_load_state("domcontentloaded")
            self._page.wait_for_timeout(1000)

    def navigate(self, url: str) -> None:
        """Navigate by clicking the sidebar menu item matching the URL path.

        Preserves React in-memory auth state by staying within the SPA.
        Falls back to pushState if no matching menu item found.
        """
        from urllib.parse import urlparse
        path = urlparse(url).path if url.startswith("http") else url

        # Click the ant-menu-item whose data-menu-id contains the path
        menu_item = self._page.query_selector(f"li[data-menu-id*='{path}']")
        if menu_item:
            menu_item.click()
            self._page.wait_for_timeout(1500)
            return

        # Fallback: pushState to trigger React Router
        self._page.evaluate(f"() => window.history.pushState(null, '', '{path}')")
        self._page.evaluate("() => window.dispatchEvent(new PopStateEvent('popstate'))")
        self._page.wait_for_timeout(1500)

    def screenshot(self, path: Path, full_page: bool = True) -> None:
        """Capture screenshot and save to path."""
        self._page.screenshot(path=str(path), full_page=full_page)

    def screenshot_bbox(self, path: Path, bbox: dict) -> None:
        """Capture a cropped screenshot of a specific DOM bounding box region."""
        # Take full-page screenshot first, then crop
        import tempfile
        from PIL import Image

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            tmp_path = Path(f.name)

        try:
            self._page.screenshot(path=str(tmp_path), full_page=True)
            with Image.open(tmp_path) as img:
                x, y, w, h = int(bbox["x"]), int(bbox["y"]), int(bbox["width"]), int(bbox["height"])
                scroll = self._page.evaluate("() => ({x: window.scrollX || 0, y: window.scrollY || 0})")
                x += int(scroll.get("x", 0))
                y += int(scroll.get("y", 0))
                # Add small padding
                pad = 8
                x1 = max(0, x - pad)
                y1 = max(0, y - pad)
                x2 = min(img.width, x + w + pad)
                y2 = min(img.height, y + h + pad)
                cropped = img.crop((x1, y1, x2, y2))
                cropped.save(path)
                cropped.close()
        finally:
            tmp_path.unlink(missing_ok=True)

    def section_has_tabs(self, selector: str | None) -> bool:
        """Return True when the section contains Ant Design tabs."""
        if not selector:
            return False
        root_selector = ".ant-tabs" if selector == "__TABBED_FORM__" else selector
        try:
            return bool(self._page.evaluate(
                """(sel) => {
                    const section = document.querySelector(sel);
                    if (!section) return false;
                    return section.querySelectorAll('.ant-tabs-tab[role="tab"], [role="tab"]').length > 1;
                }""",
                root_selector,
            ))
        except Exception:
            return False

    def screenshot_tabbed_section_full(
        self,
        path: Path,
        selector: str,
        field_names: List[str],
        bbox: dict | None = None,
    ) -> None:
        """Capture every visible tab in a section and stitch them vertically.

        Only one Ant Design tab pane is visible in the DOM at a time. This method
        clicks each tab, captures the section, collects field bboxes for that
        tab, and rewrites those bboxes into stitched-image coordinates.
        """
        import tempfile
        from PIL import Image, ImageDraw
        root_selector = ".ant-tabs" if selector == "__TABBED_FORM__" else selector

        tab_count = self._page.evaluate(
            """(sel) => {
                const section = document.querySelector(sel);
                if (!section) return 0;
                return section.querySelectorAll('.ant-tabs-tab[role="tab"], [role="tab"]').length;
            }""",
            root_selector,
        )
        if not tab_count or tab_count <= 1:
            if bbox:
                self.screenshot_bbox(path, bbox)
            else:
                self.screenshot(path, full_page=False)
            self._last_tab_field_bboxes = []
            return

        tmp_paths: list[Path] = []
        tab_field_bboxes: list[list[FieldBBox]] = []
        tab_section_bboxes: list[dict] = []
        try:
            for tab_index in range(int(tab_count)):
                clicked = self._page.evaluate(
                    """([sel, tabIndex]) => {
                        const section = document.querySelector(sel);
                        if (!section) return false;
                        const tabs = Array.from(section.querySelectorAll('.ant-tabs-tab[role="tab"], [role="tab"]'));
                        const tab = tabs[tabIndex];
                        if (!tab) return false;
                        tab.click();
                        return true;
                    }""",
                    [root_selector, tab_index],
                )
                if not clicked:
                    continue
                self._page.wait_for_timeout(500)

                current_bbox = self.find_section_bbox(selector) or bbox
                if not current_bbox:
                    continue

                fd, tmp_name = tempfile.mkstemp(suffix=".png")
                os.close(fd)
                tmp_path = Path(tmp_name)
                tmp_paths.append(tmp_path)
                self.screenshot_bbox(tmp_path, current_bbox)
                tab_section_bboxes.append(current_bbox)
                tab_field_bboxes.append(self.find_label_title_field_bboxes(root_selector, field_names))

            if not tmp_paths:
                if bbox:
                    self.screenshot_bbox(path, bbox)
                else:
                    self.screenshot(path, full_page=False)
                self._last_tab_field_bboxes = []
                return

            images = [Image.open(p).convert("RGB") for p in tmp_paths]
            separator = 10
            width = max(img.width for img in images)
            height = sum(img.height for img in images) + separator * (len(images) - 1)
            stitched = Image.new("RGB", (width, height), "white")
            draw = ImageDraw.Draw(stitched)

            y_offset = 0
            stitched_bboxes: list[FieldBBox] = []
            used_items: set[int] = set()
            for img, section_bbox, field_bboxes in zip(images, tab_section_bboxes, tab_field_bboxes):
                stitched.paste(img, (0, y_offset))
                for fb in field_bboxes:
                    if fb.item_number in used_items:
                        continue
                    used_items.add(fb.item_number)
                    stitched_bboxes.append(
                        FieldBBox(
                            field_name=fb.field_name,
                            item_number=fb.item_number,
                            x=int(fb.x - section_bbox["x"]),
                            y=int(fb.y - section_bbox["y"] + y_offset),
                            width=fb.width,
                            height=fb.height,
                        )
                    )
                y_offset += img.height
                if y_offset < height:
                    draw.line((0, y_offset + separator // 2, width, y_offset + separator // 2), fill=(220, 220, 220))
                    y_offset += separator

            stitched.save(path)
            self._last_tab_field_bboxes = stitched_bboxes
            stitched.close()
            for img in images:
                img.close()
        finally:
            for tmp_path in tmp_paths:
                tmp_path.unlink(missing_ok=True)

    def tabbed_stitched_field_bboxes(self) -> List[FieldBBox]:
        """Return field bboxes collected during latest tabbed section capture."""
        return self._last_tab_field_bboxes

    def find_label_title_field_bboxes(
        self,
        section_selector: str | None,
        field_names: List[str],
    ) -> List[FieldBBox]:
        """Match MD fields to Ant Design form controls using label title=.

        This is intentionally stricter than the generic fuzzy matcher. Tabbed
        forms often contain many similar labels, so only canonical label titles
        and predictable title variants are accepted.
        """
        if not section_selector:
            return []
        root_selector = ".ant-tabs" if section_selector == "__TABBED_FORM__" else section_selector

        labels = self._page.evaluate(
            """(sel) => {
                const section = document.querySelector(sel);
                if (!section) return [];
                const formItems = Array.from(section.querySelectorAll('.ant-form-item'));
                const results = [];

                for (const formItem of formItems) {
                    const label = formItem.querySelector('.ant-form-item-label label[title], label[title]');
                    if (!label) continue;
                    const title = (label.getAttribute('title') || '').trim();
                    if (!title) continue;

                    const control = formItem.querySelector(
                        'input, textarea, select, .ant-select, .ant-input, button, [role="combobox"]'
                    ) || formItem;
                    const r = control.getBoundingClientRect();
                    const style = window.getComputedStyle(control);
                    if (r.width === 0 || r.height === 0) continue;
                    if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') continue;

                    results.push({
                        title,
                        bbox: {x: r.x, y: r.y, width: r.width, height: r.height}
                    });
                }

                const buttons = Array.from(section.querySelectorAll('button'));
                for (const button of buttons) {
                    const r = button.getBoundingClientRect();
                    const style = window.getComputedStyle(button);
                    if (r.width === 0 || r.height === 0) continue;
                    if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') continue;
                    const title = (
                        button.getAttribute('title') ||
                        button.innerText ||
                        button.textContent ||
                        ''
                    ).trim();
                    if (!title) continue;
                    results.push({
                        title,
                        bbox: {x: r.x, y: r.y, width: r.width, height: r.height}
                    });
                }
                return results;
            }""",
            root_selector,
        )
        if not labels:
            return []

        used_label_indices: set[int] = set()
        results: List[FieldBBox] = []
        for item_number, field_name in enumerate(field_names, start=1):
            best_idx = None
            for idx, label in enumerate(labels):
                if idx in used_label_indices:
                    continue
                if self._label_title_matches(field_name, label["title"]):
                    best_idx = idx
                    break
            if best_idx is None:
                continue
            used_label_indices.add(best_idx)
            bbox = labels[best_idx]["bbox"]
            results.append(
                FieldBBox(
                    field_name=field_name,
                    item_number=item_number,
                    x=int(bbox["x"]),
                    y=int(bbox["y"]),
                    width=int(bbox["width"]),
                    height=int(bbox["height"]),
                )
            )
        return results

    def _normalize_label_title(self, value: str) -> str:
        """Normalize field/label names for strict title matching."""
        import re
        import unicodedata

        normalized = unicodedata.normalize("NFKC", value or "").lower()
        normalized = normalized.replace("コード", "cd")
        normalized = normalized.replace("ｃｄ", "cd")
        normalized = re.sub(r"\s+", "", normalized)
        normalized = re.sub(r"[()\[\]（）【】・_/\-]", "", normalized)
        return normalized

    def _field_title_variants(self, field_name: str) -> list[str]:
        """Return strict match variants for one MD field name."""
        import re

        normalized = self._normalize_label_title(field_name)
        variants = [normalized]

        # 担当者名02~10 -> 担当者名02, メールアドレス02~10 -> メールアドレス02
        range_match = re.match(r"^(.+?)(\d{2})[~～](\d{2})$", normalized)
        if range_match:
            variants.append(f"{range_match.group(1)}{range_match.group(2)}")

        # 寄託者締切区分01 -> 寄託者締切区分
        if len(normalized) > 2 and normalized[-2:].isdigit():
            variants.append(normalized[:-2])

        # 締切日1/2/3 -> 締切日, 共通cd1 -> 共通cd.
        if len(normalized) > 1 and normalized[-1:].isdigit():
            variants.append(normalized[:-1])

        return list(dict.fromkeys(v for v in variants if v))

    def _label_title_matches(self, field_name: str, label_title: str) -> bool:
        """Strictly decide whether an MD item matches a label title."""
        label = self._normalize_label_title(label_title)
        variants = self._field_title_variants(field_name)
        if label in variants:
            return True

        # Accept stable prefixed labels such as 寄託者締切日 for 締切日1,
        # but avoid generic short terms like 区分.
        for variant in variants:
            if len(variant) >= 4 and label.endswith(variant):
                return True
        return False

    def screenshot_datagrid_full(
        self,
        path: Path,
        selector: str = ".MuiDataGrid-root",
        field_names: List[str] | None = None,
    ) -> None:
        """Capture a MUI DataGrid, including hidden scrollable columns.

        MUI DataGrid renders content inside an internal virtual scroller. Browser
        full-page screenshots do not include content hidden behind that scroller,
        so this method captures each horizontal scroll position and stitches the
        tiles into one image. Vertical scrolling is intentionally not tiled here:
        section screenshots should stay as one grid section, while horizontal
        tiling is enough to reveal/annotate off-screen columns.
        """
        import math
        import tempfile
        from PIL import Image

        metrics = self._datagrid_scroll_metrics(selector)
        if not metrics:
            self.screenshot(path, full_page=False)
            return

        client_width = max(1, int(metrics["clientWidth"]))
        client_height = max(1, int(metrics["clientHeight"]))
        scroll_width = max(client_width, int(metrics["scrollWidth"]))

        x_positions = self._tile_positions(scroll_width, client_width)
        y_positions = [0]

        # Keep pathological grids from producing enormous image sets.
        max_tiles = 24
        if len(x_positions) > max_tiles:
            x_positions = x_positions[:max_tiles]

        tile_paths: list[Path] = []
        tile_headers: list[list[dict]] = []
        try:
            self.scroll_to(selector)
            for y in y_positions:
                for x in x_positions:
                    self._scroll_datagrid(selector, x, y)
                    self._page.wait_for_timeout(700)
                    bbox = self._datagrid_bbox(selector)
                    if not bbox:
                        continue
                    fd, tmp_name = tempfile.mkstemp(suffix=".png")
                    os.close(fd)
                    tmp = Path(tmp_name)
                    tile_paths.append(tmp)
                    self.screenshot_bbox(tmp, bbox)
                    tile_headers.append(self._visible_datagrid_headers(selector, bbox))

            if not tile_paths:
                self.screenshot(path, full_page=False)
                return

            tiles = [Image.open(p).convert("RGB") for p in tile_paths]
            tile_crop_lefts = self._datagrid_tile_crop_lefts(tile_headers, field_names or [])
            processed_tiles = [
                tile.crop((tile_crop_lefts[idx], 0, tile.width, tile.height))
                for idx, tile in enumerate(tiles)
            ]
            cols = len(x_positions)
            rows = math.ceil(len(processed_tiles) / cols)
            col_widths = [
                max(
                    processed_tiles[row * cols + col].width
                    for row in range(rows)
                    if row * cols + col < len(processed_tiles)
                )
                for col in range(cols)
            ]
            row_heights = [
                max(
                    processed_tiles[row * cols + col].height
                    for col in range(cols)
                    if row * cols + col < len(processed_tiles)
                )
                for row in range(rows)
            ]

            stitched = Image.new("RGB", (sum(col_widths), sum(row_heights)), "white")
            stitched_headers: list[dict] = []
            y_offset = 0
            for row in range(rows):
                x_offset = 0
                for col in range(cols):
                    idx = row * cols + col
                    if idx < len(processed_tiles):
                        crop_left = tile_crop_lefts[idx]
                        stitched.paste(processed_tiles[idx], (x_offset, y_offset))
                        for header in tile_headers[idx]:
                            header_x = header["x"] - crop_left
                            if header_x + header["width"] < 0:
                                continue
                            stitched_headers.append({
                                "text": header["text"],
                                "x": int(header_x + x_offset),
                                "y": int(header["y"] + y_offset),
                                "width": int(header["width"]),
                                "height": int(header["height"]),
                            })
                    x_offset += col_widths[col]
                y_offset += row_heights[row]
            stitched.save(path)
            self._last_datagrid_headers = stitched_headers
            stitched.close()
            for img in tiles:
                img.close()
            for img in processed_tiles:
                img.close()
        finally:
            self._scroll_datagrid(selector, 0, 0)
            for tile in tile_paths:
                tile.unlink(missing_ok=True)

    def _datagrid_tile_crop_lefts(
        self,
        tile_headers: list[list[dict]],
        field_names: List[str],
    ) -> list[int]:
        """Crop repeated columns from scroll tiles, keeping only newly needed fields."""
        if not tile_headers:
            return []
        if not field_names:
            return [0 for _ in tile_headers]

        import re
        import unicodedata

        def normalize(value: str) -> str:
            value = unicodedata.normalize("NFKC", value or "")
            return "".join(re.sub(r"\s+", "", value).lower())

        normalized_fields = [normalize(name) for name in field_names]
        used_fields: set[int] = set()
        crop_lefts: list[int] = []

        for tile_index, headers in enumerate(tile_headers):
            if tile_index == 0:
                crop_lefts.append(0)
            else:
                crop_left = None
                for header in headers:
                    header_text = normalize(header.get("text", ""))
                    for field_index, field_text in enumerate(normalized_fields):
                        if field_index in used_fields:
                            continue
                        score = fuzz.partial_ratio(field_text, header_text) / 100.0
                        if field_text == header_text or score >= 0.92:
                            crop_left = max(0, int(header["x"]))
                            break
                    if crop_left is not None:
                        break
                crop_lefts.append(crop_left if crop_left is not None else 0)

            for header in headers:
                header_text = normalize(header.get("text", ""))
                for field_index, field_text in enumerate(normalized_fields):
                    if field_index in used_fields:
                        continue
                    score = fuzz.partial_ratio(field_text, header_text) / 100.0
                    if field_text == header_text or score >= 0.92:
                        used_fields.add(field_index)
                        break

        return crop_lefts

    def _datagrid_scroll_metrics(self, selector: str = ".MuiDataGrid-root") -> Optional[dict]:
        """Return internal DataGrid scroller metrics used for tiled capture."""
        return self._page.evaluate(
            """(sel) => {
                const grid = sel.startsWith('__DATAGRID_INDEX__:')
                    ? document.querySelectorAll('.MuiDataGrid-root')[
                        Number.parseInt(sel.slice('__DATAGRID_INDEX__:'.length), 10)
                    ]
                    : document.querySelector(sel);
                if (!grid) return null;
                const scroller = grid.querySelector('.MuiDataGrid-virtualScroller') || grid;
                const r = grid.getBoundingClientRect();
                return {
                    x: r.x,
                    y: r.y,
                    width: r.width,
                    height: r.height,
                    clientWidth: scroller.clientWidth || r.width,
                    clientHeight: scroller.clientHeight || r.height,
                    scrollWidth: scroller.scrollWidth || r.width,
                    scrollHeight: scroller.scrollHeight || r.height
                };
            }""",
            selector,
        )

    def _tile_positions(self, total: int, viewport: int) -> list[int]:
        """Calculate scroll positions that cover a scrollable axis."""
        if total <= viewport + 4:
            return [0]
        step = max(1, viewport - 64)
        positions = list(range(0, max(1, total - viewport), step))
        last = max(0, total - viewport)
        if positions[-1] != last:
            positions.append(last)
        return positions

    def _scroll_datagrid(self, selector: str, x: int, y: int) -> None:
        """Scroll the internal MUI DataGrid viewport."""
        try:
            self._page.evaluate(
                """([sel, x, y]) => {
                    const grid = sel.startsWith('__DATAGRID_INDEX__:')
                        ? document.querySelectorAll('.MuiDataGrid-root')[
                            Number.parseInt(sel.slice('__DATAGRID_INDEX__:'.length), 10)
                        ]
                        : document.querySelector(sel);
                    if (!grid) return;
                    const scroller = grid.querySelector('.MuiDataGrid-virtualScroller') || grid;
                    scroller.scrollLeft = x;
                    scroller.scrollTop = y;
                    scroller.dispatchEvent(new Event('scroll', { bubbles: true }));
                }""",
                [selector, x, y],
            )
        except Exception:
            pass

    def _visible_datagrid_headers(self, selector: str, grid_bbox: dict) -> list[dict]:
        """Return visible column headers relative to the cropped grid tile."""
        try:
            return self._page.evaluate(
                """([sel, bbox]) => {
                    const grid = sel.startsWith('__DATAGRID_INDEX__:')
                        ? document.querySelectorAll('.MuiDataGrid-root')[
                            Number.parseInt(sel.slice('__DATAGRID_INDEX__:'.length), 10)
                        ]
                        : document.querySelector(sel);
                    if (!grid) return [];
                    const scroller = grid.querySelector('.MuiDataGrid-virtualScroller') || grid;
                    const clip = scroller.getBoundingClientRect();
                    const pad = 8;
                    const headers = Array.from(grid.querySelectorAll('[role="columnheader"]'));
                    const results = [];

                    for (const el of headers) {
                        const r = el.getBoundingClientRect();
                        if (r.width === 0 || r.height === 0) continue;
                        const cx = r.left + r.width / 2;
                        if (cx < clip.left || cx > clip.right) continue;

                        const titleEl = el.querySelector('.MuiDataGrid-columnHeaderTitle');
                        let text = titleEl
                            ? (titleEl.innerText || titleEl.textContent || '').trim()
                            : (el.innerText || el.textContent || '').split('\\n')[0].trim();
                        if (!text && el.getAttribute('data-field') === 'selected') {
                            text = '選択';
                        }
                        if (!text) continue;

                        results.push({
                            text,
                            x: r.x - bbox.x + pad,
                            y: r.y - bbox.y + pad,
                            width: r.width,
                            height: r.height,
                        });
                    }
                    return results;
                }""",
                [selector, grid_bbox],
            )
        except Exception:
            return []

    def datagrid_stitched_field_bboxes(self, field_names: List[str]) -> List[FieldBBox]:
        """Match MD item names to the latest stitched DataGrid header positions."""
        import re
        import unicodedata

        def normalize(value: str) -> str:
            value = unicodedata.normalize("NFKC", value or "")
            return "".join(re.sub(r"\s+", "", value).lower())

        headers = self._last_datagrid_headers or []
        if not headers:
            return []

        normalized_headers = [normalize(h["text"]) for h in headers]
        used: set[int] = set()
        results: List[FieldBBox] = []

        for item_number, field_name in enumerate(field_names, start=1):
            normalized_field = normalize(field_name)
            best_idx: int | None = None
            best_score = 0.0

            for idx, header_text in enumerate(normalized_headers):
                if idx in used:
                    continue
                if normalized_field == header_text:
                    best_idx = idx
                    best_score = 1.0
                    break
                score = fuzz.partial_ratio(normalized_field, header_text) / 100.0
                if score > best_score:
                    best_idx = idx
                    best_score = score

            if best_idx is None or best_score < 0.92:
                continue

            used.add(best_idx)
            header = headers[best_idx]
            results.append(
                FieldBBox(
                    field_name=field_name,
                    item_number=item_number,
                    x=int(header["x"]),
                    y=int(header["y"]),
                    width=int(header["width"]),
                    height=int(header["height"]),
                )
            )

        return results

    def _datagrid_bbox(self, selector: str = ".MuiDataGrid-root") -> Optional[dict]:
        """Return current bbox for a DataGrid root."""
        return self._page.evaluate(
            """(sel) => {
                const grid = sel.startsWith('__DATAGRID_INDEX__:')
                    ? document.querySelectorAll('.MuiDataGrid-root')[
                        Number.parseInt(sel.slice('__DATAGRID_INDEX__:'.length), 10)
                    ]
                    : document.querySelector(sel);
                if (!grid) return null;
                const r = grid.getBoundingClientRect();
                return {x: r.x, y: r.y, width: r.width, height: r.height};
            }""",
            selector,
        )

    def _expand_datagrid(self, selector: str = ".MuiDataGrid-root") -> Optional[dict]:
        """Temporarily expand DataGrid and page width for full-width capture."""
        return self._page.evaluate(
            """(sel) => {
                const grid = document.querySelector(sel);
                if (!grid) return null;

                const scroller = grid.querySelector('.MuiDataGrid-virtualScroller');
                const main = grid.querySelector('.MuiDataGrid-main');
                const viewport = grid.querySelector('.MuiDataGrid-virtualScrollerContent');
                const headers = grid.querySelector('.MuiDataGrid-columnHeaders');
                const body = document.body;
                const html = document.documentElement;
                const targets = [grid, scroller, main, viewport, headers, body, html].filter(Boolean);

                window.__codexCaptureRestore = targets.map((el) => ({
                    el,
                    cssText: el.style.cssText,
                }));

                const rect = grid.getBoundingClientRect();
                const scrollWidth = Math.ceil(Math.max(
                    rect.width,
                    grid.scrollWidth || 0,
                    scroller?.scrollWidth || 0,
                    viewport?.scrollWidth || 0
                ));
                const scrollHeight = Math.ceil(Math.max(
                    rect.height,
                    grid.scrollHeight || 0,
                    (scroller?.scrollHeight || 0) + 80
                ));
                const width = Math.min(Math.max(scrollWidth, rect.width), 6000);
                const height = Math.min(Math.max(scrollHeight, rect.height), 5000);

                body.style.minWidth = `${Math.ceil(rect.left + width + 32)}px`;
                html.style.minWidth = `${Math.ceil(rect.left + width + 32)}px`;
                grid.style.width = `${width}px`;
                grid.style.maxWidth = 'none';
                grid.style.height = `${height}px`;
                grid.style.maxHeight = 'none';
                grid.style.overflow = 'visible';
                if (main) main.style.overflow = 'visible';
                if (scroller) {
                    scroller.style.overflow = 'visible';
                    scroller.style.width = `${width}px`;
                    scroller.scrollLeft = 0;
                }
                if (headers) headers.style.width = `${width}px`;

                const r = grid.getBoundingClientRect();
                return {x: r.x, y: r.y, width: r.width, height: r.height};
            }""",
            selector,
        )

    def _restore_capture_styles(self) -> None:
        """Restore styles saved by _expand_datagrid."""
        try:
            self._page.evaluate(
                """() => {
                    const entries = window.__codexCaptureRestore || [];
                    for (const entry of entries) {
                        if (entry.el) entry.el.style.cssText = entry.cssText || '';
                    }
                    window.__codexCaptureRestore = null;
                }"""
            )
        except Exception:
            pass

    def scroll_to(self, selector: str) -> bool:
        """Scroll to element matching selector. Returns False if not found."""
        try:
            if selector == "__TABBED_FORM__":
                element = self._page.query_selector(".ant-tabs")
                if element is None:
                    return False
                element.scroll_into_view_if_needed()
                self._page.wait_for_timeout(500)
                return True
            if selector.startswith("__DATAGRID_INDEX__:"):
                found = self._page.evaluate(
                    """(sel) => {
                        const idx = Number.parseInt(sel.slice('__DATAGRID_INDEX__:'.length), 10);
                        const el = document.querySelectorAll('.MuiDataGrid-root')[idx];
                        if (!el) return false;
                        el.scrollIntoView({block: 'center', inline: 'nearest'});
                        return true;
                    }""",
                    selector,
                )
                self._page.wait_for_timeout(500)
                return bool(found)
            element = self._page.query_selector(selector)
            if element is None:
                return False
            element.scroll_into_view_if_needed()
            self._page.wait_for_timeout(500)
            return True
        except Exception:
            return False

    def scroll_to_top(self) -> None:
        """Scroll page back to top."""
        self._page.evaluate("() => window.scrollTo(0, 0)")
        self._page.wait_for_timeout(300)

    def execute_setup_flow(self, steps: list) -> None:
        """Execute a list of setup steps to populate screen data before capture."""
        for step in steps:
            action = step.get("action")
            desc = step.get("description", "")
            try:
                if action == "click":
                    el = self._page.query_selector(step["selector"])
                    if el:
                        el.click()
                    else:
                        print(f"  [WARN] setup: element not found: {step['selector']}")

                elif action == "click_button":
                    # Click button by visible text
                    btn = self._page.locator(f"button:has-text('{step['text']}')").first
                    btn.click(timeout=5000)

                elif action == "select_option":
                    # Open Ant Design select dropdown and pick option by text
                    sel = self._page.query_selector(step["selector"])
                    if sel:
                        sel.click()
                        self._page.wait_for_timeout(400)
                        option = self._page.locator(
                            f".ant-select-item-option-content:has-text('{step['value']}')"
                        ).first
                        option.click(timeout=5000)
                    else:
                        print(f"  [WARN] setup: select not found: {step['selector']}")

                elif action == "wait":
                    self._page.wait_for_timeout(step.get("ms", 500))

                elif action == "click_first_row":
                    rows = self._page.query_selector_all(step["selector"])
                    if rows:
                        rows[0].click()
                    else:
                        print(f"  [WARN] setup: no rows found: {step['selector']}")

                if desc:
                    print(f"  [setup] {desc}")
            except Exception as exc:
                print(f"  [WARN] setup step '{action}' failed: {exc}")

    def find_section_by_text(
        self,
        section_name: str,
        confidence_threshold: float = 0.7,
    ) -> Optional[dict]:
        """Find section element by fuzzy text matching and return its bounding box.

        Queries all potential section containers in the DOM, extracts their visible
        text content, and performs fuzzy matching against the section_name. Returns
        the bbox of the element with the highest similarity score if it meets the
        confidence threshold.

        Args:
            section_name: The section name to search for (e.g., "検索条件エリア")
            confidence_threshold: Minimum similarity score (0.0-1.0) to accept a match

        Returns:
            Bounding box dict {x, y, width, height} or None if no match meets threshold
        """
        try:
            # Query all potential section containers and extract their text content
            elements_with_text = self._page.evaluate(
                """() => {
                    const selectors = [
                        'div[class*="section"]',
                        'div[class*="panel"]',
                        'div[class*="area"]',
                        'section',
                        'article',
                        'main > div'
                    ];
                    const results = [];
                    const seen = new Set();
                    
                    for (const sel of selectors) {
                        const els = document.querySelectorAll(sel);
                        for (const el of els) {
                            // Skip if already processed (avoid duplicates)
                            if (seen.has(el)) continue;
                            seen.add(el);
                            
                            // Get visible text content
                            const text = (el.innerText || el.textContent || '').trim();
                            if (!text) continue;
                            
                            // Get bounding box
                            const r = el.getBoundingClientRect();
                            if (r.width === 0 || r.height === 0) continue;
                            
                            results.push({
                                text: text,
                                bbox: {x: r.x, y: r.y, width: r.width, height: r.height}
                            });
                        }
                    }
                    return results;
                }"""
            )

            if not elements_with_text:
                print(f"  [fuzzy] No section containers found in DOM")
                return None

            # Compute fuzzy match scores for each element
            best_match = None
            best_score = 0.0

            for item in elements_with_text:
                element_text = item["text"]
                # Use partial_ratio for fuzzy matching (handles substring matches well)
                score = fuzz.partial_ratio(section_name, element_text) / 100.0
                
                if score > best_score:
                    best_score = score
                    best_match = item

            # Check if best match meets confidence threshold
            if best_score >= confidence_threshold:
                print(
                    f"  [fuzzy] Match found: score={best_score:.2f}, "
                    f"text='{best_match['text'][:50]}...'"
                )
                return best_match["bbox"]
            else:
                print(
                    f"  [fuzzy] No match above threshold {confidence_threshold:.2f} "
                    f"(best score: {best_score:.2f})"
                )
                return None

        except Exception as exc:
            print(f"  [fuzzy] Error during text matching: {exc}")
            return None

    def find_section_bbox(
        self,
        selector: str,
        section_name: Optional[str] = None,
    ) -> Optional[dict]:
        """Return bounding rect of element via getBoundingClientRect(), or None.

        If section_name is provided, tries fuzzy text matching first via find_section_by_text().
        Falls back to CSS selector approach if text matching fails or returns None.

        For selectors matching multiple elements, returns the one with the largest area
        (most likely the main content section, not a nested sub-element).

        Args:
            selector: CSS selector to use for fallback matching
            section_name: Optional section name for fuzzy text matching

        Returns:
            Bounding box dict {x, y, width, height} or None if no match found
        """
        if selector == "__TABBED_FORM__":
            print("  [bbox] Using tabbed form detector")
            try:
                return self._page.evaluate(
                    """() => {
                        const root = document.querySelector('.ant-tabs');
                        if (!root) return null;
                        const parts = [
                            root.querySelector('.ant-tabs-nav'),
                            ...Array.from(root.querySelectorAll(
                                '.ant-tabs-tabpane-active .ant-form-item, ' +
                                '.ant-tabs-tabpane-active [style*="font-weight"]'
                            )),
                        ].filter(Boolean);
                        if (!parts.length) return null;
                        const rects = parts
                            .map((el) => el.getBoundingClientRect())
                            .filter((r) => r.width > 0 && r.height > 0);
                        if (!rects.length) return null;
                        const x1 = Math.min(...rects.map((r) => r.x));
                        const y1 = Math.min(...rects.map((r) => r.y));
                        const x2 = Math.max(...rects.map((r) => r.x + r.width));
                        let y2 = Math.max(...rects.map((r) => r.y + r.height));

                        // Some tab containers stretch to fill the remaining page.
                        // For invoice screens the tabbed form is immediately followed
                        // by a MUI DataGrid, so cap the form bbox before that grid.
                        const nextGrid = document.querySelector('.MuiDataGrid-root');
                        if (nextGrid) {
                            const gridRect = nextGrid.getBoundingClientRect();
                            if (gridRect.y > y1) {
                                y2 = Math.min(y2, gridRect.y - 8);
                            }
                        }
                        return {x: x1, y: y1, width: x2 - x1, height: Math.max(1, y2 - y1)};
                    }"""
                )
            except Exception:
                return None
        if selector.startswith("__DATAGRID_INDEX__:"):
            print(f"  [bbox] Using indexed DataGrid selector: '{selector}'")
            return self._datagrid_bbox(selector)

        # Try text-based matching first if section_name is provided
        if section_name:
            print(f"  [bbox] Trying fuzzy match for section: '{section_name}'")
            bbox = self.find_section_by_text(section_name)
            if bbox:
                print(f"  [bbox] Using fuzzy match result")
                return bbox
            else:
                print(f"  [bbox] Fuzzy match failed, falling back to CSS selector")

        # Fall back to CSS selector approach
        print(f"  [bbox] Using CSS selector: '{selector}'")
        try:
            result = self._page.evaluate(
                """(sel) => {
                    const els = document.querySelectorAll(sel);
                    if (!els.length) return null;
                    // Pick element with largest area (main section, not nested)
                    let best = null, bestArea = 0;
                    for (const el of els) {
                        const r = el.getBoundingClientRect();
                        const area = r.width * r.height;
                        if (area > bestArea) {
                            bestArea = area;
                            best = {x: r.x, y: r.y, width: r.width, height: r.height};
                        }
                    }
                    return best;
                }""",
                selector,
            )
            return result
        except Exception:
            return None

    def find_field_bboxes(
        self,
        section_selector: str | None,
        field_names: List[str],
        confidence_threshold: float = 0.4,
        allow_positional_fallback: bool = True,
    ) -> List[FieldBBox]:
        """Find bounding boxes for field elements within a section by fuzzy name matching.

        Queries the DOM for common field element types within the given section
        (or the whole page if section_selector is None), extracts visible text from
        labels, placeholders, and aria-labels, then uses fuzzy matching to associate
        each field_name with the best-matching DOM element.

        Args:
            section_selector: CSS selector for the containing section, or None for full page.
            field_names: Ordered list of field names to locate (e.g. ["運送会社コード", "日付"]).
            confidence_threshold: Minimum rapidfuzz partial_ratio score (0.0–1.0) to accept.

        Returns:
            List of FieldBBox objects for matched fields (unmatched fields are skipped).
        """
        import time
        start_time = time.time()
        
        # DIAGNOSTIC LOGGING: Timing information
        logger.info("=" * 80)
        logger.info("DIAGNOSTIC: find_field_bboxes called")
        logger.info("=" * 80)
        logger.info(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_time))}")
        logger.info(f"Section selector: {section_selector}")
        logger.info(f"Number of fields to match: {len(field_names)}")
        logger.info(f"Confidence threshold: {confidence_threshold}")
        logger.info("=" * 80)
        
        FIELD_SELECTORS = (
            "input, textarea, select, "
            "[role='columnheader'], "
            "[role='button'], .ant-input, .ant-select"
        )

        try:
            # Build the JS scope: either inside the section element or the whole document
            # Try multiple fallback selectors for form sections
            _form_fallbacks = [
                section_selector,
                ".ant-tabs-tabpane-active",
                ".ant-tabs-content-holder .ant-tabs-tabpane-active",
                ".ant-modal-body",
                ".ant-drawer-body",
                ".ant-card-body form",
                "form",
            ] if section_selector else [None]

            scope_js = (
                f"document.querySelector({repr(section_selector)})"
                if section_selector
                else "document"
            )
            # Build a JS expression that tries each selector in order
            if section_selector:
                fallback_js_parts = " || ".join(
                    f"document.querySelector({repr(s)})"
                    for s in _form_fallbacks if s
                )
                scope_js = f"({fallback_js_parts})"

            # Helper function to query DOM elements with visibility checks
            def _query_elements() -> list[dict]:
                return self._page.evaluate(
                    f"""() => {{
                        const scopeEl = {scope_js};
                        // If a specific selector was given but not found, return empty
                        // to avoid querying the whole page with wrong context
                        const scope = {'scopeEl' if section_selector else 'document'};
                        if (!scope) return [];
                        const fieldSelectors = {repr(FIELD_SELECTORS)};
                        const els = scope.querySelectorAll(fieldSelectors);
                        const results = [];
                        for (const el of els) {{
                            const r = el.getBoundingClientRect();
                            
                            // Enhanced visibility checks (Task 3.3)
                            // 1. Check offsetWidth and offsetHeight (more reliable than getBoundingClientRect)
                            if (el.offsetWidth === 0 || el.offsetHeight === 0) continue;
                            
                            // 2. Check bounding rect dimensions (keep existing check)
                            if (r.width === 0 || r.height === 0) continue;
                            
                            // 3. Check computed style for display: none
                            const computedStyle = window.getComputedStyle(el);
                            if (computedStyle.display === 'none') continue;
                            
                            // 4. Check visibility: hidden
                            if (computedStyle.visibility === 'hidden') continue;
                            
                            // 5. Check opacity: 0
                            if (computedStyle.opacity === '0') continue;

                            // IMPORTANT: Skip DataGrid column headers when querying form
                            // This prevents matching grid columns when we want form inputs
                            // Only skip if element is a columnheader role (not regular inputs)
                            const isColumnHeader = el.getAttribute('role') === 'columnheader';
                            const isInsideDataGrid = el.closest('.MuiDataGrid-root') !== null;
                            const isQueryingForm = {repr(section_selector)} && {repr(section_selector)}.includes('form');
                            if (isQueryingForm && isColumnHeader && isInsideDataGrid) {{
                                continue;  // Skip DataGrid column headers when querying form
                            }}

                            // Collect candidate text sources
                            const texts = [];
                            
                            // Selector priority: prefer elements with data attributes (Task 3.3)
                            const hasDataFieldName = el.hasAttribute('data-field-name');
                            const hasDataLabel = el.hasAttribute('data-label');
                            const hasPriorityAttribute = hasDataFieldName || hasDataLabel;

                            // 1. aria-label on the element itself (clean up common suffixes)
                            const ariaLabel = el.getAttribute('aria-label');
                            if (ariaLabel) {{
                                let cleaned = ariaLabel.trim();
                                // Remove common MUI DataGrid suffixes
                                cleaned = cleaned.replace(/ column menu$/i, '');
                                cleaned = cleaned.replace(/^Sort$/i, '');  // Remove standalone "Sort"
                                cleaned = cleaned.replace(/ Sort$/i, '');   // Remove " Sort" suffix
                                // Normalize whitespace (collapse multiple spaces/newlines to single space)
                                cleaned = cleaned.replace(/\\s+/g, ' ').trim();
                                if (cleaned) texts.push(cleaned);
                            }}

                            // 2. placeholder
                            const placeholder = el.getAttribute('placeholder');
                            if (placeholder) texts.push(placeholder.trim());

                            // 3. Associated <label> via id/for
                            const id = el.id;
                            if (id) {{
                                const lbl = document.querySelector('label[for="' + id + '"]');
                                if (lbl) texts.push((lbl.innerText || lbl.textContent || '').trim());
                            }}

                            // 4. Nearest ancestor label
                            const parentLabel = el.closest('label');
                            if (parentLabel) {{
                                texts.push((parentLabel.innerText || parentLabel.textContent || '').trim());
                            }}

                            // 5. Preceding sibling or parent text (common in Ant Design form items)
                            const formItem = el.closest('.ant-form-item, .form-item');
                            if (formItem) {{
                                const labelEl = formItem.querySelector(
                                    '.ant-form-item-label label, .form-label, label'
                                );
                                if (labelEl) {{
                                    const labelTitle = (labelEl.getAttribute('title') || '').trim();
                                    // Ant Design labels usually carry the canonical field name
                                    // in title=. Prefer it over rendered text, which can be
                                    // truncated or decorated by required marks.
                                    if (labelTitle) texts.push(labelTitle);

                                    const labelText = (labelEl.innerText || labelEl.textContent || '').trim();
                                    if (labelText && labelText !== labelTitle) texts.push(labelText);
                                }}
                            }}

                            // 5b. Any nearest label title, for custom controls whose input
                            // is not directly inside an .ant-form-item.
                            const nearestLabelWithTitle = el.closest('.ant-form-item')?.querySelector('label[title]');
                            if (nearestLabelWithTitle) {{
                                const nearestTitle = (nearestLabelWithTitle.getAttribute('title') || '').trim();
                                if (nearestTitle) texts.push(nearestTitle);
                            }}

                            // 6. Button inner text
                            if (el.tagName === 'BUTTON' || el.getAttribute('role') === 'button') {{
                                const btnText = (el.innerText || el.textContent || '').trim();
                                if (btnText) texts.push(btnText);
                            }}

                            // 6b. Column header inner text (MUI DataGrid)
                            if (el.getAttribute('role') === 'columnheader') {{
                                // Prefer the title span to avoid including Sort/menu button text
                                const titleEl = el.querySelector('.MuiDataGrid-columnHeaderTitle');
                                const headerText = titleEl
                                    ? (titleEl.innerText || titleEl.textContent || '').trim()
                                    : (el.innerText || el.textContent || '').split('\\n')[0].trim();
                                if (headerText) texts.push(headerText);
                            }}

                            // 7. Ant Design select displayed value
                            const antSelectValue = el.querySelector('.ant-select-selection-item');
                            if (antSelectValue) {{
                                texts.push((antSelectValue.innerText || '').trim());
                            }}

                            // 8. data-label attribute
                            const dataLabel = el.getAttribute('data-label');
                            if (dataLabel) texts.push(dataLabel.trim());

                            // 9. data-field-name attribute
                            const dataFieldName = el.getAttribute('data-field-name');
                            if (dataFieldName) texts.push(dataFieldName.trim());

                            // 10. data-name attribute
                            const dataName = el.getAttribute('data-name');
                            if (dataName) texts.push(dataName.trim());

                            // 11. title attribute
                            const titleAttr = el.getAttribute('title');
                            if (titleAttr) texts.push(titleAttr.trim());

                            // 12. Adjacent text nodes (previousSibling, nextSibling)
                            const prevSib = el.previousSibling;
                            if (prevSib && prevSib.nodeType === Node.TEXT_NODE) {{
                                const prevText = prevSib.textContent.trim();
                                if (prevText) texts.push(prevText);
                            }}
                            const nextSib = el.nextSibling;
                            if (nextSib && nextSib.nodeType === Node.TEXT_NODE) {{
                                const nextText = nextSib.textContent.trim();
                                if (nextText) texts.push(nextText);
                            }}

                            results.push({{
                                texts: texts.filter(t => t.length > 0),
                                bbox: {{ x: r.x, y: r.y, width: r.width, height: r.height }},
                                hasPriorityAttribute: hasPriorityAttribute  // Track priority for sorting
                            }});
                        }}
                    
                    // Sort results: elements with data-field-name or data-label first (Task 3.3)
                    results.sort((a, b) => {{
                        if (a.hasPriorityAttribute && !b.hasPriorityAttribute) return -1;
                        if (!a.hasPriorityAttribute && b.hasPriorityAttribute) return 1;
                        return 0;  // Maintain original order for elements with same priority
                    }});
                    
                    return results;
                }}"""
            )
            
            # Initial query
            elements_data = _query_elements()
            
            # Retry logic: if element count < field count, wait 500ms and retry once (Task 3.3)
            if len(elements_data) < len(field_names):
                logger.info(
                    "find_field_bboxes: only found %d elements but need %d fields - "
                    "waiting 500ms and retrying once (Task 3.3 retry logic)",
                    len(elements_data), len(field_names)
                )
                import time
                time.sleep(0.5)  # Wait 500ms for elements to load
                elements_data = _query_elements()  # Retry query
                logger.info(
                    "find_field_bboxes: after retry, found %d elements",
                    len(elements_data)
                )
                
        except Exception as exc:
            logger.warning("find_field_bboxes: DOM query failed: %s", exc)
            return []

        if not elements_data:
            logger.warning(
                "find_field_bboxes: no visible field elements found "
                "(section_selector=%r)", section_selector
            )
            return []

        logger.debug(
            "find_field_bboxes: found %d elements with text in section %r",
            len(elements_data), section_selector
        )
        
        # Debug: Log all element texts for troubleshooting
        if len(elements_data) < len(field_names):
            logger.warning(
                "find_field_bboxes: only found %d elements but need to match %d fields - "
                "some fields may not be visible or selector may be too narrow",
                len(elements_data), len(field_names)
            )
        
        # DIAGNOSTIC LOGGING: Log all DOM elements found with their text sources
        logger.info("=" * 80)
        logger.info("DIAGNOSTIC: All DOM elements found (before filtering)")
        logger.info("=" * 80)
        for idx, elem in enumerate(elements_data):
            logger.info(f"  Element #{idx}: texts={elem['texts']}, bbox={elem['bbox']}")
        logger.info("=" * 80)

        results: List[FieldBBox] = []

        # Normalize helper: lowercase + collapse whitespace + Unicode NFC normalization
        # + full-width to half-width conversion + punctuation stripping
        def _normalize(s: str) -> str:
            import unicodedata
            import re
            
            original = s
            
            # Step 1: Normalize to NFC form (composed) for consistent Japanese character comparison
            s_nfc = unicodedata.normalize('NFC', s)
            
            # Step 2: Full-width to half-width character conversion
            # Convert full-width ASCII characters (U+FF01-U+FF5E) to half-width (U+0021-U+007E)
            # This handles: ０-９ → 0-9, Ａ-Ｚ → A-Z, ａ-ｚ → a-z, and full-width punctuation
            s_halfwidth = ""
            for char in s_nfc:
                code = ord(char)
                # Full-width ASCII range: 0xFF01-0xFF5E maps to 0x0021-0x007E
                if 0xFF01 <= code <= 0xFF5E:
                    s_halfwidth += chr(code - 0xFEE0)
                else:
                    s_halfwidth += char
            
            # Step 3: Strip all punctuation (both ASCII and Unicode punctuation)
            # This removes: ！＂＃＄％＆＇（）＊＋，－．／：；＜＝＞？＠［＼］＾＿｀｛｜｝～
            # and ASCII: !"#$%&'()*+,-./:;<=>?@[\]^_`{|}~
            # Keep only alphanumeric, whitespace, and non-punctuation characters
            s_no_punct = ""
            for char in s_halfwidth:
                # Check if character is punctuation using Unicode category
                if not unicodedata.category(char).startswith('P'):
                    s_no_punct += char
            
            # Step 4: Lowercase and collapse whitespace (remove extra internal spaces)
            # This handles: "担当者名 01" → "担当者名01"
            s_normalized = "".join(s_no_punct.lower().split())
            
            # Debug logging: show before/after normalization
            if original != s_normalized:
                logger.debug(
                    "_normalize: '%s' → '%s' (NFC→'%s', halfwidth→'%s', no_punct→'%s')",
                    original, s_normalized, s_nfc, s_halfwidth, s_no_punct
                )
            
            return s_normalized

        normalized_field_names = [_normalize(fn) for fn in field_names]

        # Pre-compute normalized texts for each element
        normalized_elements: list[list[str]] = [
            [_normalize(t) for t in elem["texts"]]
            for elem in elements_data
        ]
        
        # DIAGNOSTIC LOGGING: Log normalized MD fields vs DOM labels side-by-side
        logger.info("=" * 80)
        logger.info("DIAGNOSTIC: Normalized MD fields vs DOM labels")
        logger.info("=" * 80)
        logger.info("MD Fields (normalized):")
        for idx, (orig, norm) in enumerate(zip(field_names, normalized_field_names), start=1):
            logger.info(f"  #{idx}: '{orig}' → '{norm}'")
        logger.info("-" * 80)
        logger.info("DOM Elements (normalized):")
        for idx, (elem, norm_texts) in enumerate(zip(elements_data, normalized_elements)):
            logger.info(f"  Element #{idx}: {elem['texts']} → {norm_texts}")
        logger.info("=" * 80)

        # Track which field indices have already been matched via exact match or fuzzy match
        exact_matched: set[int] = set()
        fuzzy_matched: set[int] = set()
        # Track which DOM element indices have been used by any match
        used_element_indices: set[int] = set()

        # --- Adaptive threshold detection (for Strategy 2 fuzzy matching only) ---
        # Detect DOM structure type by counting text source types:
        #   - form-item labels: elements whose text comes from .ant-form-item labels
        #   - aria-labels: elements with aria-label attribute text
        #   - placeholders: elements with only placeholder text (no label, no aria-label)
        # The majority type determines the fuzzy matching threshold.
        try:
            dom_structure_counts = self._page.evaluate(
                f"""() => {{
                    const scopeEl = {scope_js};
                    const scope = {'scopeEl' if section_selector else 'document'};
                    if (!scope) return {{formItemCount: 0, ariaLabelCount: 0, placeholderOnlyCount: 0}};
                    const fieldSelectors = {repr(FIELD_SELECTORS)};
                    const els = scope.querySelectorAll(fieldSelectors);

                    let formItemCount = 0;
                    let ariaLabelCount = 0;
                    let placeholderOnlyCount = 0;

                    for (const el of els) {{
                        const r = el.getBoundingClientRect();
                        if (r.width === 0 || r.height === 0) continue;

                        const hasAriaLabel = !!(el.getAttribute('aria-label') || '').trim();
                        const hasPlaceholder = !!(el.getAttribute('placeholder') || '').trim();

                        // Check for form-item label
                        const formItem = el.closest('.ant-form-item, .form-item');
                        const hasFormItemLabel = !!(formItem && formItem.querySelector(
                            '.ant-form-item-label label, .form-label, label'
                        ));

                        if (hasFormItemLabel) {{
                            formItemCount++;
                        }} else if (hasAriaLabel) {{
                            ariaLabelCount++;
                        }} else if (hasPlaceholder) {{
                            placeholderOnlyCount++;
                        }}
                    }}

                    return {{
                        formItemCount: formItemCount,
                        ariaLabelCount: ariaLabelCount,
                        placeholderOnlyCount: placeholderOnlyCount,
                    }};
                }}"""
            )

            form_item_count = dom_structure_counts.get("formItemCount", 0)
            aria_label_count = dom_structure_counts.get("ariaLabelCount", 0)
            placeholder_only_count = dom_structure_counts.get("placeholderOnlyCount", 0)

            # Determine majority type and set adaptive threshold
            # Task 3.4: Tuned thresholds for weighted average scoring
            # Weighted averages are typically lower than max scores, so thresholds are adjusted
            if form_item_count >= aria_label_count and form_item_count >= placeholder_only_count:
                adaptive_threshold = 0.45  # Lowered from 0.5 for weighted average
                majority_type = "form-item labels"
            elif aria_label_count >= placeholder_only_count:
                adaptive_threshold = 0.35  # Lowered from 0.4 for weighted average
                majority_type = "aria-labels"
            else:
                adaptive_threshold = 0.25  # Lowered from 0.3 for weighted average
                majority_type = "placeholders"

            logger.debug(
                "find_field_bboxes: DOM structure counts — form-item=%d, aria-label=%d, "
                "placeholder-only=%d → majority=%s → adaptive_threshold=%.1f",
                form_item_count, aria_label_count, placeholder_only_count,
                majority_type, adaptive_threshold,
            )

            # Override the passed-in confidence_threshold with the adaptive one
            confidence_threshold = adaptive_threshold
            if not allow_positional_fallback:
                confidence_threshold = max(confidence_threshold, 0.75)

        except Exception as exc:
            logger.warning(
                "find_field_bboxes: adaptive threshold detection failed (%s), "
                "keeping original threshold=%.2f", exc, confidence_threshold
            )
            if not allow_positional_fallback:
                confidence_threshold = max(confidence_threshold, 0.75)

        # --- Strategy 1: Exact match (case-insensitive, whitespace-normalized) ---
        for item_number, (field_name, norm_field) in enumerate(
            zip(field_names, normalized_field_names), start=1
        ):
            for elem_idx, (elem, norm_texts) in enumerate(zip(elements_data, normalized_elements)):
                if elem_idx in used_element_indices:
                    continue
                norm_field_without_numeric_suffix = norm_field[:-2] if len(norm_field) > 2 and norm_field[-2:].isdigit() else norm_field
                if norm_field in norm_texts or norm_field_without_numeric_suffix in norm_texts:
                    results.append(
                        FieldBBox(
                            field_name=field_name,
                            item_number=item_number,
                            x=int(elem["bbox"]["x"]),
                            y=int(elem["bbox"]["y"]),
                            width=int(elem["bbox"]["width"]),
                            height=int(elem["bbox"]["height"]),
                        )
                    )
                    exact_matched.add(item_number)
                    used_element_indices.add(elem_idx)
                    logger.debug(
                        "find_field_bboxes: exact match %r → confidence=1.0 bbox=%s",
                        field_name, elem["bbox"],
                    )
                    break  # Stop searching elements for this field

        # --- Strategy 2: Fuzzy matching for fields not already exact-matched ---
        logger.info("=" * 80)
        logger.info("DIAGNOSTIC: Fuzzy matching scores for all candidates")
        logger.info("=" * 80)
        
        for item_number, field_name in enumerate(field_names, start=1):
            if item_number in exact_matched:
                logger.info(f"Field #{item_number} '{field_name}': EXACT MATCH (skipping fuzzy)")
                continue  # Already matched via exact match

            logger.info(f"Field #{item_number} '{field_name}':")
            best_score = 0.0
            best_bbox: dict | None = None
            best_text = None
            best_elem_idx: int | None = None
            
            # Track all scores for diagnostic logging
            all_scores = []

            for elem_idx, elem in enumerate(elements_data):
                if elem_idx in used_element_indices:
                    continue
                for text in elem["texts"]:
                    # Use multiple fuzzy matching strategies (Task 3.4)
                    score1 = fuzz.partial_ratio(field_name, text) / 100.0
                    score2 = fuzz.token_sort_ratio(field_name, text) / 100.0
                    score3 = fuzz.token_set_ratio(field_name, text) / 100.0
                    score4 = fuzz.ratio(field_name, text) / 100.0  # Task 3.4: Full string comparison
                    
                    # Task 3.4: Enhanced prefix/suffix removal strategies
                    # Common prefixes to try removing: "標準", "共通", "基本", "詳細"
                    # Common suffixes to try removing: "コード", "名", "番号", "日付"
                    common_prefixes = ["標準", "共通", "基本", "詳細"]
                    common_suffixes = ["コード", "名", "番号", "日付"]
                    
                    # Try removing prefixes
                    field_no_prefix = field_name
                    for prefix in common_prefixes:
                        if field_name.startswith(prefix):
                            field_no_prefix = field_name[len(prefix):].strip()
                            break
                    
                    text_no_prefix = text
                    for prefix in common_prefixes:
                        if text.startswith(prefix):
                            text_no_prefix = text[len(prefix):].strip()
                            break
                    
                    score5 = fuzz.partial_ratio(field_no_prefix, text_no_prefix) / 100.0 if field_no_prefix and text_no_prefix else 0.0
                    
                    # Try removing suffixes
                    field_no_suffix = field_name
                    for suffix in common_suffixes:
                        if field_name.endswith(suffix):
                            field_no_suffix = field_name[:-len(suffix)].strip()
                            break
                    
                    text_no_suffix = text
                    for suffix in common_suffixes:
                        if text.endswith(suffix):
                            text_no_suffix = text[:-len(suffix)].strip()
                            break
                    
                    score6 = fuzz.partial_ratio(field_no_suffix, text_no_suffix) / 100.0 if field_no_suffix and text_no_suffix else 0.0
                    
                    # Try removing both prefix and suffix
                    field_clean = field_no_prefix
                    for suffix in common_suffixes:
                        if field_clean.endswith(suffix):
                            field_clean = field_clean[:-len(suffix)].strip()
                            break
                    
                    text_clean = text_no_prefix
                    for suffix in common_suffixes:
                        if text_clean.endswith(suffix):
                            text_clean = text_clean[:-len(suffix)].strip()
                            break
                    
                    score7 = fuzz.partial_ratio(field_clean, text_clean) / 100.0 if field_clean and text_clean else 0.0
                    
                    # Task 3.4: Use weighted average instead of max score
                    # Weights: prioritize full string comparison and partial ratio
                    # score1 (partial_ratio): 0.25
                    # score2 (token_sort_ratio): 0.15
                    # score3 (token_set_ratio): 0.15
                    # score4 (ratio - full string): 0.20
                    # score5 (no prefix): 0.10
                    # score6 (no suffix): 0.10
                    # score7 (no prefix/suffix): 0.05
                    score = (
                        0.25 * score1 +
                        0.15 * score2 +
                        0.15 * score3 +
                        0.20 * score4 +
                        0.10 * score5 +
                        0.10 * score6 +
                        0.05 * score7
                    )
                    
                    # Log all scores for this candidate
                    all_scores.append({
                        'elem_idx': elem_idx,
                        'text': text,
                        'score': score,
                        'score1': score1,
                        'score2': score2,
                        'score3': score3,
                        'score4': score4,
                        'score5': score5,
                        'score6': score6,
                        'score7': score7,
                    })
                    
                    if score > best_score:
                        best_score = score
                        best_bbox = elem["bbox"]
                        best_text = text
                        best_elem_idx = elem_idx
            
            # Log all scores sorted by score (descending)
            all_scores.sort(key=lambda x: x['score'], reverse=True)
            for score_info in all_scores[:5]:  # Show top 5 candidates
                logger.info(
                    f"  Element #{score_info['elem_idx']} '{score_info['text']}': "
                    f"weighted_score={score_info['score']:.2f} "
                    f"(partial={score_info['score1']:.2f}, "
                    f"token_sort={score_info['score2']:.2f}, "
                    f"token_set={score_info['score3']:.2f}, "
                    f"ratio={score_info['score4']:.2f}, "
                    f"no_prefix={score_info['score5']:.2f}, "
                    f"no_suffix={score_info['score6']:.2f}, "
                    f"no_both={score_info['score7']:.2f})"
                )

            if best_score >= confidence_threshold and best_bbox is not None:
                results.append(
                    FieldBBox(
                        field_name=field_name,
                        item_number=item_number,
                        x=int(best_bbox["x"]),
                        y=int(best_bbox["y"]),
                        width=int(best_bbox["width"]),
                        height=int(best_bbox["height"]),
                    )
                )
                fuzzy_matched.add(item_number)
                if best_elem_idx is not None:
                    used_element_indices.add(best_elem_idx)
                logger.info(
                    f"  ✓ FUZZY MATCH: score={best_score:.2f} >= threshold={confidence_threshold:.2f}"
                )
                logger.debug(
                    "find_field_bboxes: fuzzy matched %r → score=%.2f bbox=%s",
                    field_name, best_score, best_bbox,
                )
            else:
                logger.info(
                    f"  ✗ NO MATCH: best_score={best_score:.2f} < threshold={confidence_threshold:.2f}"
                )
                logger.warning(
                    "find_field_bboxes: no match for field %r "
                    "(best score=%.2f, best_text=%r, threshold=%.2f) — skipping",
                    field_name, best_score, best_text, confidence_threshold,
                )
        
        logger.info("=" * 80)

        # --- Strategy 3: Positional fallback for unmatched fields ---
        # If fuzzy matching fails (DOM labels don't match MD field names),
        # use field order as fallback: 1st unmatched field → 1st unused element
        all_matched: set[int] = exact_matched | fuzzy_matched
        unmatched_field_numbers = [
            item_number
            for item_number in range(1, len(field_names) + 1)
            if item_number not in all_matched
        ]
        unused_element_indices = [
            idx for idx in range(len(elements_data))
            if idx not in used_element_indices
        ]
        
        # Use positional fallback if there are both unmatched fields and unused elements
        # Match as many as possible (up to the minimum of unmatched fields and unused elements)
        if allow_positional_fallback and unmatched_field_numbers and unused_element_indices:
            logger.info("=" * 80)
            logger.info("DIAGNOSTIC: Positional fallback matching")
            logger.info("=" * 80)
            
            # Match as many as possible: min(unmatched_fields, unused_elements)
            num_to_match = min(len(unmatched_field_numbers), len(unused_element_indices))
            logger.debug(
                "find_field_bboxes: using positional fallback for %d unmatched fields "
                "(%d unmatched fields, %d unused elements)",
                num_to_match, len(unmatched_field_numbers), len(unused_element_indices)
            )
            
            for field_num, elem_idx in zip(unmatched_field_numbers[:num_to_match], 
                                           unused_element_indices[:num_to_match]):
                field_name = field_names[field_num - 1]
                elem = elements_data[elem_idx]
                results.append(
                    FieldBBox(
                        field_name=field_name,
                        item_number=field_num,
                        x=int(elem["bbox"]["x"]),
                        y=int(elem["bbox"]["y"]),
                        width=int(elem["bbox"]["width"]),
                        height=int(elem["bbox"]["height"]),
                    )
                )
                logger.info(
                    f"  Field #{field_num} '{field_name}' → Element #{elem_idx} (positional)"
                )
                logger.debug(
                    "find_field_bboxes: positional match field #%d %r → element #%d bbox=%s",
                    field_num, field_name, elem_idx, elem["bbox"],
                )
            
            # Log if there are still unmatched fields after positional fallback
            if len(unmatched_field_numbers) > len(unused_element_indices):
                logger.warning(
                    "find_field_bboxes: %d fields remain unmatched after positional fallback "
                    "(not enough DOM elements)",
                    len(unmatched_field_numbers) - len(unused_element_indices)
                )
            
            logger.info("=" * 80)
        
        # --- Strategy 4: Log remaining unmatched fields ---
        final_matched = {fb.item_number for fb in results}
        unmatched_fields = [
            (item_number, field_name)
            for item_number, field_name in enumerate(field_names, start=1)
            if item_number not in final_matched
        ]
        for item_number, field_name in unmatched_fields:
            logger.debug(
                "find_field_bboxes: no match for field %r (item %d) — skipping annotation",
                field_name, item_number,
            )
        
        # DIAGNOSTIC LOGGING: Summary of matching results
        positional_matched = final_matched - exact_matched - fuzzy_matched
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        logger.info("=" * 80)
        logger.info("DIAGNOSTIC: Matching Summary")
        logger.info("=" * 80)
        logger.info(f"Total fields to match: {len(field_names)}")
        logger.info(f"Total DOM elements found: {len(elements_data)}")
        logger.info(f"Successfully matched: {len(final_matched)}/{len(field_names)} ({len(final_matched)/len(field_names)*100:.1f}%)")
        logger.info(f"  - Exact matches: {len(exact_matched)}")
        logger.info(f"  - Fuzzy matches: {len(fuzzy_matched)}")
        logger.info(f"  - Positional matches: {len(positional_matched)}")
        logger.info(f"Unmatched fields: {len(unmatched_fields)}")
        if unmatched_fields:
            logger.info("Unmatched field details:")
            for item_number, field_name in unmatched_fields:
                logger.info(f"  #{item_number}: '{field_name}'")
        logger.info(f"Elapsed time: {elapsed_time:.3f} seconds")
        logger.info("=" * 80)

        return results

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "BrowserDriver":
        self.start()
        return self

    def __exit__(self, *args) -> None:
        self.stop()
