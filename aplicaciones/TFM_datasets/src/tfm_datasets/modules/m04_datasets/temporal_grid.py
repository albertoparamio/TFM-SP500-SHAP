"""Generación por calendario independiente de la cobertura de cada predictor."""
from dataclasses import dataclass
from datetime import date, timedelta
import hashlib
import json

from tfm_datasets.domain.entities.temporal import MasterInterval, TemporalConfiguration
from tfm_datasets.domain.enums.temporal import TemporalCriterion


@dataclass(frozen=True)
class TemporalGrid:
    intervals: tuple[MasterInterval, ...]
    metadata: dict

    def select(self, start: date, end: date) -> tuple[MasterInterval, ...]:
        """Recorta únicamente intervalos completos, sin regenerar fronteras."""
        return tuple(i for i in self.intervals if start <= i.start and i.end <= end)


class MasterTemporalGridBuilder:
    VERSION = "1"

    @staticmethod
    def validate_calendar(calendar: list[dict], anchor: date | None = None) -> list[date]:
        """Exige calendario diario completo y conocido desde el anclaje."""
        if not calendar:
            raise ValueError("Rejilla NYSE: calendario vacío.")
        dates = [r.get("date") for r in calendar]
        if any(type(d) is not date for d in dates) or dates != sorted(set(dates)):
            raise ValueError("Rejilla NYSE: fechas inválidas, duplicadas o desordenadas.")
        relevant = [r for r in calendar if anchor is None or r["date"] >= anchor]
        if not relevant:
            raise ValueError("Rejilla NYSE: anclaje fuera de cobertura.")
        for previous, current in zip(relevant, relevant[1:]):
            if current["date"] - previous["date"] != timedelta(days=1):
                raise ValueError("Rejilla NYSE: faltan fechas en el calendario; no se puede contar H.")
        if any(r.get("status") not in {"OPEN", "CLOSED"} for r in relevant):
            raise ValueError("Rejilla NYSE: calendario con estados desconocidos.")
        sessions = [r["date"] for r in relevant if r["status"] == "OPEN"]
        if not sessions or (anchor is not None and sessions[0] != anchor):
            raise ValueError("Rejilla NYSE: el anclaje debe ser una sesión OPEN disponible.")
        return sessions

    def build(self, calendar: list[dict], horizon_h: int,
              configuration: TemporalConfiguration, anchor: date) -> TemporalGrid:
        if type(horizon_h) is not int or horizon_h <= 0:
            raise ValueError("El horizonte H debe ser un entero positivo.")
        sessions = self.validate_calendar(calendar, anchor)
        intervals = []
        overlap = incomplete = 0
        last_end = -1
        for position, day in enumerate(sessions):
            if configuration.criterion == TemporalCriterion.NINGUNO:
                if position % horizon_h:
                    continue
            elif not configuration.matches(day):
                continue
            if position < last_end:
                overlap += 1
                continue
            end = position + horizon_h
            if end >= len(sessions):
                incomplete += 1
                continue
            intervals.append(MasterInterval(tuple(sessions[position:end+1])))
            last_end = end
        closed = sum(r["status"] == "CLOSED" and configuration.matches(r["date"])
                     for r in calendar if r["date"] >= anchor) if configuration.criterion else 0
        fingerprint = hashlib.sha256("\n".join(d.isoformat() for d in sessions).encode()).hexdigest()
        definition = {**configuration.to_dict(), "anchor": anchor.isoformat(),
                      "horizon_h": horizon_h, "algorithm_version": self.VERSION,
                      "closed_day_policy": "SKIP", "shared_boundary": True}
        grid_id = hashlib.sha256(json.dumps(definition, sort_keys=True).encode()).hexdigest()
        return TemporalGrid(tuple(intervals), {
            **definition, "grid_id": grid_id, "calendar_sessions_sha256": fingerprint,
            "calendar_source": "control.market_calendar", "calendar_market_assumption": "NYSE",
            "master_interval_count": len(intervals), "discarded_overlap": overlap,
            "discarded_incomplete": incomplete, "discarded_closed": closed,
        })
