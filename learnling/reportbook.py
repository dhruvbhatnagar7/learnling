"""Session reports kept on the stand, for the Reports view of the phone page.

Each session gets one small JSON file in `~/learnling-reports/`: the quick
report right after the session, and the full report once it has been scored
in the background. Nothing here leaves the stand; the page that shows them is
served on the home WiFi only. No audio and no child's name is stored, only the
report text.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path

REPORT_FOLDER = Path.home() / "learnling-reports"
#: How many sessions the Reports view lists.
SHOWN = 30


class ReportBook:
    def __init__(self, folder: Path | None = None):
        self.folder = Path(folder or REPORT_FOLDER)
        self._lock = threading.Lock()

    def add_session(self, quick: str, full_coming: bool) -> str:
        """Store a session's quick report; returns its id for the full report later."""
        now = datetime.now()
        with self._lock:
            self.folder.mkdir(parents=True, exist_ok=True)
            stem = now.strftime("%Y%m%d-%H%M%S")
            n = 1
            while (self.folder / f"{stem}.json").exists():
                n += 1
                stem = now.strftime("%Y%m%d-%H%M%S") + f"-{n}"
            entry = {"id": stem, "when": now.isoformat(timespec="seconds"), "quick": quick,
                     "full": None, "full_status": "scoring" if full_coming else "none"}
            self._write(entry)
        return stem

    def add_full(self, session_id: str, full: str | None) -> None:
        """The full report for a session; `None` if it could not be made."""
        with self._lock:
            path = self.folder / f"{session_id}.json"
            if not path.exists():
                return
            entry = json.loads(path.read_text())
            entry["full"] = full
            entry["full_status"] = "ready" if full else "failed"
            self._write(entry)

    def sessions(self, limit: int = SHOWN) -> list[dict]:
        """Newest first."""
        if not self.folder.exists():
            return []
        entries = []
        for path in self.folder.glob("*.json"):
            try:
                entries.append(json.loads(path.read_text()))
            except (OSError, ValueError):
                continue
        entries.sort(key=_order, reverse=True)
        return entries[:limit]

    def _write(self, entry: dict) -> None:
        path = self.folder / f"{entry['id']}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(entry, indent=1))
        tmp.replace(path)


def _order(entry: dict) -> tuple[str, int]:
    """Oldest to newest; two sessions in the same second keep the order they were added."""
    stem = str(entry.get("id", ""))
    suffix = stem.rsplit("-", 1)[-1] if stem.count("-") == 2 else "1"
    return (str(entry.get("when", "")), int(suffix) if suffix.isdigit() else 1)
