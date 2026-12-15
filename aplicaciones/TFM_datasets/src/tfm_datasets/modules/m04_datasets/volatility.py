
"""Segundo momento EWMA causal de retornos simples, sin anualización.

Para r_t se calcula v_0 = r_0**2 y v_t = lambda*v_(t-1) +
(1-lambda)*r_t**2; sigma_t = sqrt(v_t). Se asume media cero y no se estima ni
resta una media muestral. sigma_t incorpora r_t: está disponible al cierre
de t, no antes de observar ese retorno. No se aplica corrección de sesgo,
ventana de calentamiento ni uso de datos futuros.
"""

from typing import Any
from math import isfinite, sqrt


class EWMAVolatilityCalculator:
    """Estima volatilidad diaria mediante una recurrencia de media cero.

    Attributes:
        decay (float): Peso lambda del segundo momento anterior, entre 0 y 1.
        alpha (float): Peso 1 - decay del retorno actual al cuadrado.

    Cada llamada a calculate inicia de nuevo la recurrencia; no conserva estado
    estimado entre series. Las entradas y sus filas no se modifican.
    """

    def __init__(self, decay: float = 0.94) -> None:
        """Valida y guarda los pesos de la recurrencia EWMA.

        Args:
            decay (float): Lambda finito estrictamente entre 0 y 1; acepta int o
                float salvo bool. El valor predeterminado es 0.94.

        Raises:
            ValueError: decay no cumple las restricciones numéricas.
        """

        if (
            isinstance(decay, bool)
            or not isinstance(decay, (int, float))
            or not isfinite(decay)
            or not 0.0 < decay < 1.0
        ):
            raise ValueError(
                "M04.2: decay EWMA debe estar entre 0 y 1."
            )

        self.decay = float(decay)
        self.alpha = 1.0 - self.decay

    def calculate(
        self,
        observations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calcula sigma_t incluyendo el retorno de la propia sesión t.

        Args:
            observations (list[dict[str, Any]]): Serie no vacía en orden temporal
                estrictamente creciente. Cada fila contiene date comparable y return
                como int o float finito, excluido bool. No verifica el tipo date.

        Returns:
            dict[str, Any]: observations contiene copias de las filas originales con
                ewma_volatility = sqrt(v_t). metadata incluye status='VALID',
                method='EWMA_ZERO_MEAN_SECOND_MOMENT', decay, alpha,
                initialization='FIRST_SQUARED_RETURN' y total_observations.
                El primer sigma es abs(r_0); los retornos y sigmas son fracciones,
                no porcentajes ni magnitudes anualizadas.

        Raises:
            ValueError: Serie vacía, fechas repetidas/desordenadas o retornos inválidos.
            KeyError: Falta date o return.
            TypeError: Las fechas no son comparables entre sí.
            OverflowError: Un retorno finito desborda al elevarlo al cuadrado.

        Notes:
            No se comprueba de nuevo la finitud del segundo momento calculado.
            La continuidad bursátil y la procedencia de los retornos son externas.
        """

        if not observations:
            raise ValueError(
                "M04.2: no existen retornos para calcular EWMA."
            )

        result = []
        variance = None
        previous_date = None

        for observation in observations:
            current_date = observation["date"]
            value = observation["return"]

            if (
                previous_date is not None
                and current_date <= previous_date
            ):
                raise ValueError(
                    "M04.2: fechas desordenadas o duplicadas."
                )

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
            ):
                raise ValueError(
                    f"M04.2: retorno simple no válido en {current_date}."
                )

            squared_return = float(value) ** 2

            if variance is None:
                variance = squared_return
            else:
                variance = (
                    self.decay * variance
                    + self.alpha * squared_return
                )

            result.append({
                **observation,
                "ewma_volatility": sqrt(variance),
            })

            previous_date = current_date

        return {
            "observations": result,
            "metadata": {
                "status": "VALID",
                "method": "EWMA_ZERO_MEAN_SECOND_MOMENT",
                "decay": self.decay,
                "alpha": self.alpha,
                "initialization": "FIRST_SQUARED_RETURN",
                "total_observations": len(result),
            },
        }
