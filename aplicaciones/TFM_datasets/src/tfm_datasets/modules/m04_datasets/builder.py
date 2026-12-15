"""Selección de predictores y alineación con retornos y volatilidad diarios.

M04 requiere autorización de M03. Los retornos simples se calculan con
cierres ajustados del instrumento objetivo: r_t = P_t/P_anterior - 1.
La sesión anterior es la observación previa disponible, cuya continuidad
debe haberse validado. EWMA usa el historial completo aportado antes de
seleccionar las fechas del dataset, evitando reinicializarla en el recorte.
Solo la primera sesión del historial carece de retorno y EWMA.
"""

from typing import Any

from datetime import date
from math import isfinite

from tfm_datasets.modules.m04_datasets.volatility import (
    EWMAVolatilityCalculator,
)


class SupervisedDatasetBuilder:
    """Construye colecciones nuevas para selección, retornos y EWMA.

    No conserva estado entre llamadas ni modifica las filas de entrada. El
    instrumento predictor puede diferir del objetivo. Las comprobaciones locales
    complementan M03; no sustituyen su validación temporal completa.
    """

    def select_predictors(
        self,
        observations: list[dict[str, Any]],
        selection: dict[str, Any],
        consolidation: dict[str, Any],
        start_date: date,
        end_date: date,
    ) -> dict[str, Any]:
        """Selecciona valores finitos dentro de un intervalo inclusivo autorizado.

        Args:
            observations (list[dict[str, Any]]): Serie en el orden que se conservará,
                con date y feature_value. Solo admite nulos antes del primer valor
                no nulo; examina toda la serie, también fuera del rango solicitado.
            selection (dict[str, Any]): Diccionarios feature (feature_id, code,
                parameters) e instrument (instrument_id) de la selección validada.
            consolidation (dict[str, Any]): Resultado M03 con valid verdadero y
                authorized_next_module igual a 'M04'.
            start_date (date): Límite inicial inclusivo, no posterior al final.
            end_date (date): Límite final inclusivo. Aquí se acepta isinstance(date);
                el runner exige objetos date exactos antes de llamar.

        Returns:
            dict[str, Any]: predictors con date y feature_value convertido a float;
                metadata con status, identificación de característica e instrumento,
                predictor_column, rango solicitado, input_observations,
                selected_observations, excluded_initial_nulls, excluded_outside_range,
                first_date y last_date. Las fechas de metadata son cadenas.

        Raises:
            ValueError: Falta autorización, fechas inválidas/invertidas, serie vacía,
                fecha de fila inválida, nulos posteriores al primer valor, predictor
                no int/float finito (bool excluido) o selección sin filas.
            KeyError: Faltan claves necesarias en observaciones o selección.
            TypeError: Las fechas aceptadas no son comparables entre sí.

        Notes:
            No ordena la serie. Los nulos finales admitidos por M03.2 son rechazados
            aquí, incluso si quedan fuera del intervalo. first_date y last_date se
            toman de los extremos de la lista resultante, no de min/max.
        """

        if (
            not consolidation.get("valid")
            or consolidation.get("authorized_next_module") != "M04"
        ):
            raise ValueError(
                "M04.1: ejecución no autorizada por M03."
            )

        if not isinstance(start_date, date) or not isinstance(end_date, date):
            raise ValueError("M04.1: fechas de selección no válidas.")

        if start_date > end_date:
            raise ValueError(
                "M04.1: la fecha inicial es posterior a la final."
            )

        if not observations:
            raise ValueError(
                "M04.1: no existen observaciones de la característica."
            )

        feature = selection["feature"]
        instrument = selection["instrument"]

        predictors = []
        excluded_initial_nulls = 0
        excluded_outside_range = 0
        started = False

        for observation in observations:
            observation_date = observation["date"]
            value = observation["feature_value"]

            if not isinstance(observation_date, date):
                raise ValueError("M04.1: fecha de observación no válida.")

            # Los nulos iniciales se excluyen antes de seleccionar el rango.
            if value is None:
                if started:
                    raise ValueError(
                        "M04.1: se ha encontrado un nulo no inicial."
                    )
                excluded_initial_nulls += 1
                continue

            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(
                    "M04.1: valor predictor no numérico."
                )

            if not isfinite(value):
                raise ValueError(
                    "M04.1: valor predictor no finito."
                )

            started = True

            if not start_date <= observation_date <= end_date:
                excluded_outside_range += 1
                continue

            predictors.append({
                "date": observation_date,
                "feature_value": float(value),
            })

        if not predictors:
            raise ValueError(
                "M04.1: no existen predictores válidos en el intervalo."
            )

        metadata = {
            "status": "VALID",
            "feature_id": feature["feature_id"],
            "feature_code": feature["code"],
            "feature_parameters": feature["parameters"],
            "feature_instrument_id": instrument["instrument_id"],
            "predictor_column": "feature_value",
            "requested_start_date": str(start_date),
            "requested_end_date": str(end_date),
            "input_observations": len(observations),
            "selected_observations": len(predictors),
            "excluded_initial_nulls": excluded_initial_nulls,
            "excluded_outside_range": excluded_outside_range,
            "first_date": str(predictors[0]["date"]),
            "last_date": str(predictors[-1]["date"]),
        }

        return {
            "predictors": predictors,
            "metadata": metadata,
        }

    def build_daily_dataset(
            self,
            predictors: list[dict[str, Any]],
            prices: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Alinea cada predictor con el cierre y retorno de su propia sesión.

        Args:
            predictors (list[dict[str, Any]]): Lista no vacía con date y feature_value;
                conserva su orden y los valores predictores sin validarlos de nuevo.
            prices (list[dict[str, Any]]): Al menos dos filas con date y adjusted_close
                convertible a float, positivo y finito. La primera sesión aportada
                no necesita un precio anterior y conserva retorno None.

        Returns:
            dict[str, Any]: observations con date, feature_value, adjusted_close y
                return = P_actual/P_previo - 1 (None en la primera sesión).
                metadata contiene status='VALID',
                total_observations y fechas extremas como cadenas. Las fechas de
                precios se ordenan; duplicados se reducen conservando el último valor.

        Raises:
            ValueError: No hay predictores, faltan precios, un precio es inválido o
                alguna fecha predictora carece de precio; también si falla float().
            KeyError: Falta alguna clave requerida.
            TypeError: Un precio no es convertible o las fechas no son comparables.

        Notes:
            No exige días naturales consecutivos ni comprueba finitud del cociente
            calculado. El retorno se refiere a la sesión del predictor, no a la futura.
        """

        if not predictors:
            raise ValueError("M04.2: no existen predictores seleccionados.")

        if len(prices) < 2:
            raise ValueError("M04.2: historial de precios insuficiente.")

        # No se recuperan precios anteriores al historial aportado.
        prices_by_date = {
            observation["date"]: float(observation["adjusted_close"])
            for observation in prices
        }

        daily_returns = {}
        previous_price = None

        for observation_date in sorted(prices_by_date):
            current_price = prices_by_date[observation_date]

            if current_price <= 0 or not isfinite(current_price):
                raise ValueError("M04.2: precio ajustado no válido.")

            daily_returns[observation_date] = None
            if previous_price is not None:
                daily_returns[observation_date] = (
                        current_price / previous_price - 1.0
                )

            previous_price = current_price

        daily_dataset = []

        for predictor in predictors:
            observation_date = predictor["date"]

            if observation_date not in prices_by_date:
                raise ValueError(
                    f"M04.2: no existe precio ajustado para {observation_date}."
                )

            daily_dataset.append({
                "date": observation_date,
                "feature_value": predictor["feature_value"],
                "adjusted_close": prices_by_date[observation_date],
                "return": daily_returns[observation_date],
            })

        return {
            "observations": daily_dataset,
            "metadata": {
                "status": "VALID",
                "total_observations": len(daily_dataset),
                "first_date": str(daily_dataset[0]["date"]),
                "last_date": str(daily_dataset[-1]["date"]),
            },
        }

    def add_ewma_volatility(
            self,
            daily_dataset: dict[str, Any],
            prices: list[dict[str, Any]],
            decay: float = 0.94,
    ) -> dict[str, Any]:
        """Enriquece las filas diarias con EWMA estimada sobre todo el historial.

        Args:
            daily_dataset (dict[str, Any]): Resultado con metadata.status='VALID' y
                observations no vacías que contienen date.
            prices (list[dict[str, Any]]): Historial de al menos dos cierres ajustados,
                con date y adjusted_close; se ordena y rechaza fechas duplicadas.
            decay (float): Peso del segundo momento anterior, 0 < decay < 1;
                por defecto 0.94, validado por EWMAVolatilityCalculator.

        Returns:
            dict[str, Any]: Copias de observations con ewma_volatility de su fecha,
                o None exclusivamente en la primera sesión de precios aportada.
                Copia metadata y añade volatility con metadatos del cálculo completo,
                selected_observations e historical_start_date (fecha del primer
                retorno, no del primer precio). El cálculo incorpora el retorno
                actual y no anualiza la volatilidad.

        Raises:
            ValueError: Dataset no válido/vacío, historial insuficiente, precios
                inválidos/duplicados, decay o retornos inválidos, o falta EWMA para
                una fecha seleccionada distinta de la primera sesión. También propaga
                errores de conversión float.
            KeyError: Faltan claves de fecha o precio.
            TypeError: Precios no convertibles o fechas no comparables.
            OverflowError: Un cálculo numérico desborda durante la estimación.
        """

        if daily_dataset.get("metadata", {}).get("status") != "VALID":
            raise ValueError(
                "M04.2: el dataset diario no está validado."
            )

        observations = daily_dataset.get("observations", [])

        if not observations:
            raise ValueError(
                "M04.2: el dataset diario está vacío."
            )

        if len(prices) < 2:
            raise ValueError(
                "M04.2: historial de precios insuficiente para EWMA."
            )

        # Retornos simples del historial completo del instrumento objetivo.
        historical_returns = []
        previous_price = None
        previous_date = None

        for price_row in sorted(prices, key=lambda row: row["date"]):
            current_date = price_row["date"]
            current_price = float(price_row["adjusted_close"])

            if current_price <= 0 or not isfinite(current_price):
                raise ValueError(
                    f"M04.2: precio ajustado no válido en {current_date}."
                )

            if previous_date is not None and current_date == previous_date:
                raise ValueError(
                    f"M04.2: fecha de precio duplicada: {current_date}."
                )

            if previous_price is not None:
                historical_returns.append({
                    "date": current_date,
                    "return": current_price / previous_price - 1.0,
                })

            previous_price = current_price
            previous_date = current_date

        calculator = EWMAVolatilityCalculator(decay=decay)
        volatility_result = calculator.calculate(historical_returns)

        volatility_by_date = {
            row["date"]: row["ewma_volatility"]
            for row in volatility_result["observations"]
        }

        # La primera sesión no tiene retorno previo ni volatilidad estimable.
        volatility_by_date[min(row["date"] for row in prices)] = None

        enriched_observations = []

        for observation in observations:
            observation_date = observation["date"]

            if observation_date not in volatility_by_date:
                raise ValueError(
                    "M04.2: volatilidad EWMA no disponible "
                    f"para {observation_date}."
                )

            enriched_observations.append({
                **observation,
                "ewma_volatility": volatility_by_date[observation_date],
            })

        return {
            "observations": enriched_observations,
            "metadata": {
                **daily_dataset["metadata"],
                "volatility": {
                    **volatility_result["metadata"],
                    "selected_observations": len(enriched_observations),
                    "historical_start_date": str(
                        historical_returns[0]["date"]
                    ),
                },
            },
        }



