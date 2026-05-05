"""Template injector — writes a Document into template.xlsx via Named Ranges.

Public API:
    inject(document, template_path, output_path, images=None) -> InjectorReport
"""
from __future__ import annotations

from .orchestrator import InjectorReport, inject

__all__ = ["inject", "InjectorReport"]
