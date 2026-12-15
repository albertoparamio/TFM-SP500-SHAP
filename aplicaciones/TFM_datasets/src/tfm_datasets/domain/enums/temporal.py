"""Criterios de inicio de la rejilla temporal maestra."""
from enum import IntEnum


class TemporalCriterion(IntEnum):
    NINGUNO = 0
    DIASEMANA = 1
    DIAMES = 2
    DIAAÑO = 3
    FECHAAÑO = 4
