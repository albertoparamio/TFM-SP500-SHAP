"""Referencia local persistente: nunca se recalcula al ampliar el histórico."""
from datetime import date
from pathlib import Path
import json
import os
import tempfile

from tfm_datasets.modules.m04_datasets.temporal_grid import MasterTemporalGridBuilder


class TemporalAnchorStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def resolve(self, calendar: list[dict]) -> date:
        if not self.path.exists():
            sessions = MasterTemporalGridBuilder.validate_calendar(calendar)
            payload = {"version": 1, "anchor": sessions[0].isoformat(),
                       "source": "control.market_calendar", "market_assumption": "NYSE"}
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(dir=self.path.parent, prefix=".anchor-")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(payload, handle, indent=2)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                try:
                    os.link(name, self.path)  # Publicación atómica sin sobrescribir otro proceso.
                except FileExistsError:
                    pass
            finally:
                Path(name).unlink(missing_ok=True)
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if payload["version"] != 1:
                raise ValueError("Versión no admitida")
            anchor = date.fromisoformat(payload["anchor"])
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Referencia temporal inválida en {self.path}: {exc}") from exc
        MasterTemporalGridBuilder.validate_calendar(calendar, anchor)
        return anchor
