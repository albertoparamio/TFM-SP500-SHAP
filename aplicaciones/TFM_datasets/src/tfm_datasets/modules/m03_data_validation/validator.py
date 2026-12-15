
"""Diagnóstico secuencial M03 de estructura, valores y cobertura temporal.

Las comprobaciones devuelven informes, no corrigen ni eliminan observaciones.
M03.1 precede a M03.2, M03.2 a M03.3 y M03.3 a M03.4; M03.5 exige las cuatro
etapas válidas para autorizar M04. Llamar directamente a etapas posteriores
con estructuras inválidas puede provocar excepciones en lugar de informes.
"""

from typing import Any

import math
from datetime import date, datetime
from numbers import Real


class DataValidator:
    """Aplica reglas estructurales y temporales a datos de M02 sin mutarlos.

    Attributes:
        REQUIRED_FIELDS (dict[str, dict[str, str]]): Campos mínimos y categorías
            de tipos para feature, prices y calendar. Permite claves adicionales.
        VALID_STATUSES (set[str]): Estados de calendario OPEN, CLOSED y UNKNOWN.

    No mantiene resultados entre llamadas. Los índices row de los diagnósticos
    son de base cero. verified debe ser booleano, pero no se exige que sea True.
    """

    REQUIRED_FIELDS: dict[str, dict[str, str]] = {
        "feature": {
            "date": "date",
            "feature_value": "numeric",
        },
        "prices": {
            "date": "date",
            "adjusted_close": "numeric",
        },
        "calendar": {
            "date": "date",
            "status": "status",
            "session_type": "text",
            "verified": "boolean",
        },
    }

    VALID_STATUSES: set[str] = {"OPEN", "CLOSED", "UNKNOWN"}

    def validate_structure(
        self,
        observations: list[dict[str, Any]],
        prices: list[dict[str, Any]],
        calendar: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Diagnostica estructura y tipos de las tres colecciones (M03.1).

        Args:
            observations (list[dict[str, Any]]): Registros con date y feature_value.
            prices (list[dict[str, Any]]): Registros con date y adjusted_close.
            calendar (list[dict[str, Any]]): Registros con date, status, session_type
                y verified. Cada colección debe ser una lista no vacía de diccionarios.

        Returns:
            dict[str, Any]: module='M03.1', valid, checks por colección (valid,
                records y errors) y lista errors con dataset, row, field y reason.
                Una colección que no es lista tiene records=None. Los valores None
                se admiten provisionalmente, incluso en date; se comprueban tipos
                solo para valores no nulos. No detecta aquí NaN ni infinito.
        """

        datasets = {
            "feature": observations,
            "prices": prices,
            "calendar": calendar,
        }

        errors = []
        checks = {}

        for name, records in datasets.items():
            dataset_errors = self._validate_dataset(
                name,
                records,
            )

            checks[name] = {
                "valid": not dataset_errors,
                "records": (
                    len(records)
                    if isinstance(records, list)
                    else None
                ),
                "errors": len(dataset_errors),
            }

            errors.extend(dataset_errors)

        return {
            "module": "M03.1",
            "valid": not errors,
            "checks": checks,
            "errors": errors,
        }

    def _validate_dataset(
        self,
        name: str,
        records: object,
    ) -> list[dict[str, Any]]:
        """Acumula incidencias estructurales de una colección sin modificarla.

        Args:
            name (str): Clave feature, prices o calendar de REQUIRED_FIELDS.
            records (object): Objeto a comprobar como lista no vacía de diccionarios.

        Returns:
            list[dict[str, Any]]: Incidencias dataset, row, field y reason; [] si
                supera las comprobaciones. None en cualquier campo se pospone;
                se permiten campos adicionales. Filas no dict generan una incidencia.

        Raises:
            KeyError: name es desconocido y records es una lista no vacía.
        """

        errors = []

        if not isinstance(records, list):
            return [{
                "dataset": name,
                "row": None,
                "field": None,
                "reason": "El conjunto no es una lista.",
            }]

        if not records:
            return [{
                "dataset": name,
                "row": None,
                "field": None,
                "reason": "El conjunto está vacío.",
            }]

        expected_fields = self.REQUIRED_FIELDS[name]

        for index, record in enumerate(records):
            if not isinstance(record, dict):
                errors.append({
                    "dataset": name,
                    "row": index,
                    "field": None,
                    "reason": "El registro no es un diccionario.",
                })
                continue

            for field, expected_type in expected_fields.items():
                if field not in record:
                    errors.append({
                        "dataset": name,
                        "row": index,
                        "field": field,
                        "reason": "Campo obligatorio ausente.",
                    })
                    continue

                value = record[field]

                # Los nulos se diagnosticarán en M03.2.
                if value is None:
                    continue

                if not self._is_valid_type(
                    value,
                    expected_type,
                ):
                    errors.append({
                        "dataset": name,
                        "row": index,
                        "field": field,
                        "reason": (
                            "Tipo o valor incompatible: "
                            f"{type(value).__name__}"
                        ),
                    })

        return errors

    def _is_valid_type(
        self,
        value: object,
        expected_type: str,
    ) -> bool:
        """Comprueba la categoría declarada sin coaccionar el valor.

        Args:
            value (object): Valor no nulo que se desea clasificar.
            expected_type (str): date, numeric, text, boolean o status.

        Returns:
            bool: date admite date salvo datetime; numeric admite numbers.Real salvo
                bool, sin comprobar finitud; text admite str; boolean admite bool;
                status exige una cadena en VALID_STATUSES. Categorías desconocidas
                devuelven False. Decimal no pertenece en general a numbers.Real.
        """

        if expected_type == "date":
            return (
                isinstance(value, date)
                and not isinstance(value, datetime)
            )

        if expected_type == "numeric":
            return (
                isinstance(value, Real)
                and not isinstance(value, bool)
            )

        if expected_type == "text":
            return isinstance(value, str)

        if expected_type == "boolean":
            return isinstance(value, bool)

        if expected_type == "status":
            return (
                isinstance(value, str)
                and value in self.VALID_STATUSES
            )

        return False

    def validate_values(
        self,
        observations: list[dict[str, Any]],
        prices: list[dict[str, Any]],
        calendar: list[dict[str, Any]],
        parameters: dict[str, Any],
        feature_code: str,
    ) -> dict[str, Any]:
        """Diagnostica duplicados, nulos y magnitudes inválidas (M03.2).

        Args:
            observations (list[dict[str, Any]]): Serie predictora estructuralmente
                validada; se usa su orden para clasificar nulos en los extremos.
            prices (list[dict[str, Any]]): Precios con date y adjusted_close.
            calendar (list[dict[str, Any]]): Calendario con status y session_type.
            parameters (dict[str, Any]): Metadatos remitidos al diagnóstico de nulos;
                la implementación actual no los utiliza para limitar calentamiento.
            feature_code (str): Código remitido al diagnóstico, actualmente sin efecto.

        Returns:
            dict[str, Any]: module='M03.2', valid, checks con records y errors por
                colección, y lista errors. checks.feature.nulls resume total, initial,
                internal y final. Rechaza fechas duplicadas, números Real no finitos,
                precios finitos no positivos y nulos no predictores, salvo session_type
                en CLOSED/UNKNOWN. La serie predictora admite nulos consecutivos en
                ambos extremos, pero no intermedios ni una serie completamente nula.

        Raises:
            KeyError: Faltan claves requeridas por las comprobaciones.
            TypeError: Las fechas no son utilizables como claves de un conjunto.

        Notes:
            date se excluye del bucle de nulos: una fecha None aislada no se denuncia
            aquí. Se asume el contrato temporal de las etapas posteriores. No verifica
            que verified sea True ni contrasta los valores con la fórmula del catálogo.
        """

        datasets = {
            "feature": observations,
            "prices": prices,
            "calendar": calendar,
        }

        errors = []
        checks = {}

        for name, records in datasets.items():
            dataset_errors = []
            seen_dates = set()

            for index, record in enumerate(records):
                current_date = record["date"]

                # Fechas duplicadas.
                if current_date in seen_dates:
                    dataset_errors.append({
                        "dataset": name,
                        "row": index,
                        "date": str(current_date),
                        "reason": "Fecha duplicada.",
                    })

                seen_dates.add(current_date)

                # Valores nulos y numéricos no finitos.
                for field, value in record.items():
                    if field == "date":
                        continue

                    if value is None and name != "feature":

                        # session_type admite NULL en días CLOSED o UNKNOWN.
                        if (
                                name == "calendar"
                                and field == "session_type"
                                and record["status"] in {"CLOSED", "UNKNOWN"}
                        ):
                            continue

                        dataset_errors.append({
                            "dataset": name,
                            "row": index,
                            "field": field,
                            "reason": "Valor nulo.",
                        })

                    if (
                        isinstance(value, Real)
                        and not isinstance(value, bool)
                        and not math.isfinite(value)
                    ):
                        dataset_errors.append({
                            "dataset": name,
                            "row": index,
                            "field": field,
                            "reason": "Valor no finito.",
                        })

                # Precios no positivos.
                if name == "prices":
                    price = record["adjusted_close"]

                    if (
                        isinstance(price, Real)
                        and not isinstance(price, bool)
                        and math.isfinite(price)
                        and price <= 0
                    ):
                        dataset_errors.append({
                            "dataset": name,
                            "row": index,
                            "field": "adjusted_close",
                            "reason": "Precio no positivo.",
                        })

            checks[name] = {
                "records": len(records),
                "errors": len(dataset_errors),
            }

            errors.extend(dataset_errors)

        # Validación específica de nulos de la característica.
        feature_errors, null_summary = self._validate_feature_nulls(
            observations,
            parameters,
            feature_code,
        )

        errors.extend(feature_errors)

        checks["feature"]["errors"] += len(feature_errors)
        checks["feature"]["nulls"] = null_summary

        return {
            "module": "M03.2",
            "valid": not errors,
            "checks": checks,
            "errors": errors,
        }

    def _validate_feature_nulls(
        self,
        observations: list[dict[str, Any]],
        parameters: dict[str, Any],
        feature_code: str,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Clasifica nulos según su posición respecto al tramo no nulo.

        Args:
            observations (list[dict[str, Any]]): Serie con feature_value en su orden
                original; no se ordena por fechas.
            parameters (dict[str, Any]): Parámetros del catálogo, sin uso actual.
            feature_code (str): Identificador de característica, sin uso actual.

        Returns:
            tuple[list[dict[str, Any]], dict[str, int]]: Incidencias y conteos total,
                initial, internal y final. Rechaza nulos intermedios; los extremos
                pueden tener cualquier longitud. Si no hay valores no nulos, incluso
                en una lista vacía, informa 'Serie completamente nula' y cuenta todos
                los nulos como iniciales. NaN cuenta como no nulo en esta comprobación.

        Raises:
            KeyError: Una fila carece de feature_value.
        """

        errors = []

        valid_positions = [
            index
            for index, record in enumerate(observations)
            if record["feature_value"] is not None
        ]

        null_positions = [
            index
            for index, record in enumerate(observations)
            if record["feature_value"] is None
        ]

        if not valid_positions:
            return ([{
                "dataset": "feature",
                "reason": "Serie completamente nula.",
            }], {
                "total": len(null_positions),
                "initial": len(null_positions),
                "internal": 0,
                "final": 0,
            })

        first_valid = valid_positions[0]
        last_valid = valid_positions[-1]

        initial = sum(
            index < first_valid
            for index in null_positions
        )

        internal = sum(
            first_valid < index < last_valid
            for index in null_positions
        )

        final = sum(
            index > last_valid
            for index in null_positions
        )

        # Solo los nulos intermedios invalidan la serie.
        if internal:
            errors.append({
                "dataset": "feature",
                "reason": f"Nulos intermedios: {internal}",
            })

        return errors, {
            "total": len(null_positions),
            "initial": initial,
            "internal": internal,
            "final": final,
        }

    def validate_temporal_coverage(
        self,
        observations: list[dict[str, Any]],
        prices: list[dict[str, Any]],
        calendar: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Contrasta orden, calendario y alineación de las series (M03.3).

        Args:
            observations (list[dict[str, Any]]): Serie predictora no vacía con fechas
                comparables, previamente validada en estructura y valores.
            prices (list[dict[str, Any]]): Serie objetivo no vacía con date.
            calendar (list[dict[str, Any]]): Fechas y estados del calendario de control;
                debe haber superado las comprobaciones previas de duplicados.

        Returns:
            dict[str, Any]: module='M03.3', valid, checks por serie con records,
                first_date, last_date, expected_sessions, missing_sessions e
                invalid_sessions, alignment y errors. Exige fechas estrictamente
                crecientes, cobertura del calendario, ausencia de observaciones CLOSED,
                ausencia de UNKNOWN dentro de cada rango y todas las sesiones OPEN.
                alignment compara los conjuntos de fechas en la intersección de
                rangos e informa valid, common_start/common_end y, si hay intersección,
                only_feature/only_prices. No exige extremos históricos iguales.

        Raises:
            ValueError: Alguna serie financiera está vacía al calcular min/max.
            KeyError: Faltan date o status.
            TypeError: Las fechas no son comparables u organizables en conjuntos.

        Notes:
            La continuidad se mide respecto al calendario recibido; no reconstruye
            fechas ausentes en esa tabla ni consulta un calendario externo. Si se
            llama con fechas de calendario duplicadas, prevalece el último estado.
        """

        datasets = {
            "feature": observations,
            "prices": prices,
        }

        errors = []
        checks = {}

        calendar_by_date = {
            row["date"]: row["status"]
            for row in calendar
        }

        calendar_dates = set(calendar_by_date)

        for name, records in datasets.items():
            dates = [row["date"] for row in records]
            date_set = set(dates)

            first_date = min(dates)
            last_date = max(dates)

            # V17: orden cronológico estricto.
            if dates != sorted(date_set):
                errors.append({
                    "dataset": name,
                    "reason": "Fechas no estrictamente crecientes.",
                })

            # V21: cobertura del calendario.
            uncovered = date_set - calendar_dates

            if uncovered:
                errors.append({
                    "dataset": name,
                    "reason": "Fechas fuera del calendario.",
                    "count": len(uncovered),
                })

            # V18: fechas financieras en sesiones OPEN.
            invalid_sessions = {
                d for d in date_set
                if calendar_by_date.get(d) == "CLOSED"
            }

            if invalid_sessions:
                errors.append({
                    "dataset": name,
                    "reason": "Observaciones en sesiones CLOSED.",
                    "count": len(invalid_sessions),
                })

            # V22: fechas UNKNOWN en el intervalo.
            unknown = {
                d for d, status in calendar_by_date.items()
                if first_date <= d <= last_date
                and status == "UNKNOWN"
            }

            if unknown:
                errors.append({
                    "dataset": name,
                    "reason": "Fechas UNKNOWN en el intervalo.",
                    "count": len(unknown),
                })

            # V19: continuidad de sesiones OPEN.
            expected = {
                d for d, status in calendar_by_date.items()
                if first_date <= d <= last_date
                and status == "OPEN"
            }

            missing = expected - date_set

            if missing:
                errors.append({
                    "dataset": name,
                    "reason": "Sesiones OPEN sin observación.",
                    "count": len(missing),
                })

            checks[name] = {
                "records": len(records),
                "first_date": str(first_date),
                "last_date": str(last_date),
                "expected_sessions": len(expected),
                "missing_sessions": len(missing),
                "invalid_sessions": len(invalid_sessions),
            }

        # V20: alineación estricta en el intervalo común.
        feature_dates = {
            row["date"] for row in observations
        }

        price_dates = {
            row["date"] for row in prices
        }

        common_start = max(
            min(feature_dates),
            min(price_dates),
        )

        common_end = min(
            max(feature_dates),
            max(price_dates),
        )

        if common_start > common_end:
            errors.append({
                "dataset": "alignment",
                "reason": "No existe intervalo temporal común.",
            })

            alignment = {
                "valid": False,
                "common_start": None,
                "common_end": None,
            }

        else:
            feature_common = {
                d for d in feature_dates
                if common_start <= d <= common_end
            }

            price_common = {
                d for d in price_dates
                if common_start <= d <= common_end
            }

            only_feature = feature_common - price_common
            only_prices = price_common - feature_common

            if only_feature or only_prices:
                errors.append({
                    "dataset": "alignment",
                    "reason": "Fechas no coincidentes.",
                    "only_feature": len(only_feature),
                    "only_prices": len(only_prices),
                })

            alignment = {
                "valid": not (only_feature or only_prices),
                "common_start": str(common_start),
                "common_end": str(common_end),
                "only_feature": len(only_feature),
                "only_prices": len(only_prices),
            }

        return {
            "module": "M03.3",
            "valid": not errors,
            "checks": checks,
            "alignment": alignment,
            "errors": errors,
        }

    def validate_instrument_coherence(
            self,
            feature_instrument: dict[str, Any],
            reference_instrument: dict[str, Any],
            temporal: dict[str, Any],
    ) -> dict[str, Any]:
        """Comprueba alineación entre predictor y objetivo sin exigir identidad.

        Args:
            feature_instrument (dict[str, Any]): Instrumento predictor con instrument_id.
            reference_instrument (dict[str, Any]): Instrumento objetivo con instrument_id.
            temporal (dict[str, Any]): Informe M03.3 con alignment y sus claves valid,
                common_start y common_end.

        Returns:
            dict[str, Any]: module='M03.4', valid, identificadores, same_instrument,
                common_start, common_end y errors. Rechaza alignment inválido o
                common_start=None. No usa temporal.valid directamente ni rechaza
                instrumentos distintos; tampoco comprueba moneda o mercado.

        Raises:
            KeyError: Faltan claves de identificación o alineación.
        """

        errors = []

        feature_id = feature_instrument["instrument_id"]
        reference_id = reference_instrument["instrument_id"]

        alignment = temporal["alignment"]

        if not alignment["valid"]:
            errors.append({
                "reason": "Los instrumentos no presentan fechas alineadas."
            })

        if alignment["common_start"] is None:
            errors.append({
                "reason": "No existe intervalo temporal común."
            })

        return {
            "module": "M03.4",
            "valid": not errors,
            "feature_instrument_id": feature_id,
            "reference_instrument_id": reference_id,
            "same_instrument": feature_id == reference_id,
            "common_start": alignment["common_start"],
            "common_end": alignment["common_end"],
            "errors": errors,
        }

    def consolidate_validations(
        self,
        structure: dict[str, Any],
        values: dict[str, Any] | None,
        temporal: dict[str, Any] | None,
        coherence: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Resume M03.1–M03.4 y autoriza M04 solo si todas son válidas.

        Args:
            structure (dict[str, Any]): Informe M03.1 con valid y errors.
            values (dict[str, Any] | None): Informe M03.2, o None si no se ejecutó.
            temporal (dict[str, Any] | None): Informe M03.3, o None si no se ejecutó.
            coherence (dict[str, Any] | None): Informe M03.4, o None si no se ejecutó.

        Returns:
            dict[str, Any]: module='M03.5', valid, status ('VALID'/'INVALID'), checks
                por etapa ('VALID', 'INVALID' o 'NOT_EXECUTED'), total_errors sumando
                las listas de etapas ejecutadas y authorized_next_module ('M04' o
                None). Una etapa omitida impide la autorización aunque no sume errores.

        Raises:
            KeyError: Un informe ejecutado carece de valid o errors.
        """

        results = {
            "M03.1": structure,
            "M03.2": values,
            "M03.3": temporal,
            "M03.4": coherence,
        }

        checks = {
            module: (
                "NOT_EXECUTED" if result is None
                else "VALID" if result["valid"]
                else "INVALID"
            )
            for module, result in results.items()
        }

        valid = all(
            result is not None and result["valid"]
            for result in results.values()
        )

        return {
            "module": "M03.5",
            "valid": valid,
            "status": "VALID" if valid else "INVALID",
            "checks": checks,
            "total_errors": sum(
                len(result["errors"])
                for result in results.values()
                if result is not None
            ),
            "authorized_next_module": "M04" if valid else None,
        }
