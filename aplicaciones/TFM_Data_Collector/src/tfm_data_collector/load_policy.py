"""Contrato temporal de la carga inicial; fechas de observación, no de recepción."""

from datetime import date

MAX_OBSERVATION_DATE = date(2026, 10, 21)
WIKI_LAST_YEAR = 2018


def validate_dates(dates, *, wiki=False):
    """Rechaza fechas ausentes o fuera del contrato; no transforma valores.

    Yahoo/FRED admiten el 21/10/2026 incluido. WIKI conserva íntegramente su
    universo histórico y rechaza una respuesta inesperada posterior a 2018.
    No exige observaciones en el último día ni rellena huecos de calendario.
    """
    for value in dates:
        if type(value) is not date:
            raise ValueError("Fecha de observación inválida.")
        if (wiki and value.year > WIKI_LAST_YEAR) or (
            not wiki and value > MAX_OBSERVATION_DATE
        ):
            raise ValueError("Fecha de observación posterior al límite autorizado.")
