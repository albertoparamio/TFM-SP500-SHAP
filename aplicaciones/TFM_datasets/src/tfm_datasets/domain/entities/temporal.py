"""Configuración y fronteras inmutables; H representa transiciones bursátiles."""
from dataclasses import dataclass
from datetime import date
import re

from tfm_datasets.domain.enums.temporal import TemporalCriterion


@dataclass(frozen=True)
class TemporalConfiguration:
    criterion: TemporalCriterion = TemporalCriterion.NINGUNO
    value: int | str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.criterion, bool) or not isinstance(self.criterion, (int, TemporalCriterion)):
            raise ValueError("El criterio temporal debe ser un entero entre 0 y 4.")
        try:
            object.__setattr__(self, "criterion", TemporalCriterion(self.criterion))
        except ValueError:
            raise ValueError("El criterio temporal debe estar entre 0 y 4.") from None
        if self.criterion == TemporalCriterion.NINGUNO:
            if self.value is not None:
                raise ValueError("NINGUNO no admite un valor adicional.")
        elif self.criterion == TemporalCriterion.FECHAAÑO:
            if not isinstance(self.value, str) or not re.fullmatch(r"[0-9]{2}-[0-9]{2}", self.value):
                raise ValueError("FECHAAÑO exige el formato mm-dd, por ejemplo 01-15.")
            try:
                date(2000, int(self.value[:2]), int(self.value[3:]))
            except ValueError:
                raise ValueError("FECHAAÑO no es una fecha válida en formato mm-dd.") from None
        else:
            maximum = {TemporalCriterion.DIASEMANA: 5, TemporalCriterion.DIAMES: 30,
                       TemporalCriterion.DIAAÑO: 365}[self.criterion]
            if type(self.value) is not int or not 1 <= self.value <= maximum:
                raise ValueError(f"{self.criterion.name} exige un entero entre 1 y {maximum}.")

    def matches(self, day: date) -> bool:
        """Evalúa días naturales; los cierres se filtran después, sin desplazarlos."""
        if self.criterion == TemporalCriterion.NINGUNO:
            return True
        if self.criterion == TemporalCriterion.DIASEMANA:
            return day.isoweekday() == self.value
        if self.criterion == TemporalCriterion.DIAMES:
            return day.day == self.value
        if self.criterion == TemporalCriterion.DIAAÑO:
            return day.timetuple().tm_yday == self.value
        return day.strftime("%m-%d") == self.value

    def to_dict(self) -> dict:
        return {"criterion": int(self.criterion), "name": self.criterion.name, "value": self.value}


@dataclass(frozen=True)
class MasterInterval:
    sessions: tuple[date, ...]

    @property
    def start(self) -> date:
        return self.sessions[0]

    @property
    def end(self) -> date:
        return self.sessions[-1]

    @property
    def key(self) -> str:
        return f"H{len(self.sessions)-1}:{self.start.isoformat()}:{self.end.isoformat()}"
