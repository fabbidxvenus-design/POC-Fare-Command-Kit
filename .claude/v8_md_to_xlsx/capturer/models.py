"""Data models for the capturer package."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List


@dataclass
class SectionCapturePlan:
    index: int                    # 0 = overview, 1..N = sections
    name: str                     # tên section (e.g. "検索条件エリア")
    slug: str                     # filename slug (e.g. "s1-kensaku-joken-eria")
    items: List[str]              # danh sách tên items từ ### 1.4
    scroll_selector: str | None   # CSS selector để scroll đến section
    excel_order: int              # thứ tự trong Excel (= index)
    section_text: str | None = None  # clean section name for text matching (e.g. "検索条件エリア")


@dataclass
class SectionBBox:
    section_name: str
    x: int
    y: int
    width: int
    height: int
    color: str                    # hex color từ palette


@dataclass
class FieldBBox:
    """Bounding box coordinates for an individual field element within a section.

    Stores real DOM bounding box data obtained via JavaScript getBoundingClientRect(),
    used to position numbered annotation circles accurately on section screenshots.
    """

    field_name: str   # e.g. "運送会社コード"
    item_number: int  # 1-indexed position in items list
    x: int            # left edge coordinate (pixels)
    y: int            # top edge coordinate (pixels)
    width: int        # bounding box width (pixels)
    height: int       # bounding box height (pixels)


@dataclass
class CaptureResult:
    screen_name: str
    out_dir: Path
    plans: List[SectionCapturePlan]
    succeeded: List[int] = field(default_factory=list)   # indices thành công
    failed: List[int] = field(default_factory=list)      # indices thất bại

    @property
    def success_count(self) -> int:
        return len(self.succeeded)

    @property
    def failure_count(self) -> int:
        return len(self.failed)

    @property
    def all_failed(self) -> bool:
        return len(self.failed) > 0 and len(self.succeeded) == 0
