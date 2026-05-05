"""capturer — auto-capture-screenshot package.

Public API: capture_screen()
"""

from __future__ import annotations

from pathlib import Path

import yaml

from .annotator import Annotator
from .browser_driver import BrowserDriver
from .md_section_reader import MDSectionReader
from .models import CaptureResult
from .orchestrator import CaptureOrchestrator
from .server_manager import ServerManager

_SCREEN_MAP_PATH = Path(__file__).parent / "screen_map.yaml"


def capture_screen(
    md_path: Path,
    app_dir: Path,
    out_dir: Path,
    annotate: bool = True,
    force: bool = False,
) -> CaptureResult:
    """Entry point for CLI and standalone mode.

    Initializes all dependencies, loads screen_map.yaml, and runs
    CaptureOrchestrator.run().
    """
    screen_map: dict[str, str] = yaml.safe_load(_SCREEN_MAP_PATH.read_text(encoding="utf-8"))

    orchestrator = CaptureOrchestrator(
        server_manager=ServerManager(app_dir=Path(app_dir)),
        browser_driver=BrowserDriver(),
        reader=MDSectionReader(),
        annotator=Annotator(),
        screen_map=screen_map,
    )

    return orchestrator.run(
        md_path=Path(md_path),
        out_dir=Path(out_dir),
        annotate=annotate,
        force=force,
    )
