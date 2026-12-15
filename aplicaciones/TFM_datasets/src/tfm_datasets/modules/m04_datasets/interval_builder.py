"""Intervalos maestros y objetivo normalizado por volatilidad inicial.

El runner aporta una plantilla NYSE independiente de la característica. Los
extremos distan H transiciones y pueden compartir sesión de frontera. Para
P_i y P_(i+h): R = P_(i+h)/P_i - 1, sigma_h = sigma_i*sqrt(h), Y = R/sigma_h.
Se conserva la ruta por posiciones cuando un consumidor directo no aporta
plantilla; la ejecución run/batch siempre utiliza la plantilla maestra.
"""


from tfm_datasets.domain.entities.temporal import MasterInterval

from datetime import date
from typing import Any
from math import sqrt, isfinite


class IntervalDatasetBuilder:
    """Construye intervalos y conserva sus incidencias sin eliminar filas.

    No mantiene estado ni modifica las observaciones. La validación de la serie
    completa y su orden se delega al flujo anterior. Un objetivo calculable puede
    coexistir con características inválidas: estado_objetivo y estado_datos
    miden condiciones distintas.
    """

    def build_intervals(
            self,
            daily_rows: list[dict[str, Any]],
            horizon_h: int,
            feature_id: int,
            master_intervals: tuple[MasterInterval, ...] | None = None,
    ) -> list[dict[str, Any]]:

        # 1. Validación de parámetros.
        """Aplica la plantilla o construye bloques históricos por posiciones.

        Args:
            daily_rows (list[dict[str, Any]]): Filas ordenadas de sesiones consecutivas
                con date, adjusted_close, ewma_volatility y feature_value. Se exige
                date al acceder a los extremos; las otras claves ausentes se tratan
                como valores inválidos. Con plantilla valida orden y sesiones interiores.
            horizon_h (int): Número positivo de transiciones por intervalo; rechaza bool.
            feature_id (int): Identificador positivo usado en las claves dinámicas
                x_{feature_id}_inicio y x_{feature_id}_fin; rechaza bool.
            master_intervals (tuple[MasterInterval, ...] | None): Plantilla previamente
                recortada por cobertura. Se comprueban sus sesiones interiores.
                None conserva el comportamiento histórico para llamadas directas.

        Returns:
            list[dict[str, Any]]: Una fila por intervalo maestro; sin plantilla,
                floor((n-1)/h) filas si hay observaciones. Cada fila contiene fecha_inicio, fecha_fin,
                nivel_inicio, nivel_fin, retorno_intervalo, volatilidad_diaria_inicio,
                volatilidad_h_inicio, objetivo_y, estado_objetivo, estado_datos,
                motivos_incidencia y las dos claves X. Las magnitudes no calculables
                son None; los valores originales de los extremos se conservan.
                Con sigma_h=0, Y no es calculable, pero VOLATILIDAD_CERO por sí sola
                no invalida estado_datos. Una X inválida no impide calcular Y.

        Raises:
            ValueError: horizon_h o feature_id no es un entero positivo admisible.
            KeyError: Un extremo carece de date.
            OverflowError: La conversión numérica de enteros extremos excede la
                capacidad de isfinite o sqrt.

        Notes:
            X_fin es una observación al final del intervalo y contiene información
            posterior a X_inicio; su presencia no autoriza usarla para predecir desde
            el inicio. El método no entrena modelos ni impone una selección causal
            de columnas. Los motivos se acumulan en el orden de las comprobaciones.
        """
        if (
                not isinstance(horizon_h, int)
                or isinstance(horizon_h, bool)
                or horizon_h <= 0
        ):
            raise ValueError("El horizonte h debe ser un entero positivo.")

        if (
                not isinstance(feature_id, int)
                or isinstance(feature_id, bool)
                or feature_id <= 0
        ):
            raise ValueError("feature_id debe ser un entero positivo.")

        if not daily_rows:
            if master_intervals:
                raise ValueError("M04: incidencia de integridad; no hay datos para la plantilla.")
            return []

        # 2. Nombres de las columnas predictoras.
        columna_x_inicio = f"x_{feature_id}_inicio"
        columna_x_fin = f"x_{feature_id}_fin"

        # 3. Validaciones numéricas.
        def numero_finito(valor: Any) -> bool:
            """Reconoce números finitos admitidos por el constructor.

            Args:
                valor (Any): Valor de un extremo que se desea comprobar.

            Returns:
                bool: Es int o float, no bool, y satisface isfinite. None y los tipos no admitidos dan False.

            Raises:
                OverflowError: Un entero demasiado grande no puede convertirse para
                    comprobar su finitud.
            """
            return (
                    isinstance(valor, (int, float))
                    and not isinstance(valor, bool)
                    and isfinite(valor)
            )

        def precio_valido(valor: Any) -> bool:
            """Comprueba que un precio sea finito y estrictamente positivo.

            Args:
                valor (Any): Valor de un extremo que se desea comprobar.

            Returns:
                bool: Cumple numero_finito y es mayor que cero. None y los tipos no admitidos dan False.

            Raises:
                OverflowError: Un entero demasiado grande no puede convertirse para
                    comprobar su finitud.
            """
            return numero_finito(valor) and valor > 0

        def volatilidad_valida(valor: Any) -> bool:
            """Comprueba que una volatilidad sea finita y no negativa.

            Args:
                valor (Any): Valor de un extremo que se desea comprobar.

            Returns:
                bool: Cumple numero_finito y es mayor o igual que cero. None y los tipos no admitidos dan False.

            Raises:
                OverflowError: Un entero demasiado grande no puede convertirse para
                    comprobar su finitud.
            """
            return numero_finito(valor) and valor >= 0

        intervals: list[dict[str, Any]] = []

        # La ruta histórica queda disponible para consumidores directos existentes.
        # El runner siempre aporta una rejilla maestra explícita.
        if master_intervals is None:
            pairs = [(daily_rows[i], daily_rows[i + horizon_h])
                     for i in range(0, len(daily_rows) - horizon_h, horizon_h)]
        else:
            dates = [r["date"] for r in daily_rows]
            if dates != sorted(set(dates)):
                raise ValueError("M04: fechas diarias duplicadas o desordenadas.")
            by_date = {r["date"]: r for r in daily_rows}
            pairs = []
            previous_end = None
            for interval in master_intervals:
                if len(interval.sessions) != horizon_h + 1:
                    raise ValueError("M04: intervalo maestro con horizonte incorrecto.")
                if tuple(sorted(set(interval.sessions))) != interval.sessions:
                    raise ValueError("M04: sesiones maestras inválidas.")
                if previous_end is not None and interval.start < previous_end:
                    raise ValueError("M04: intervalos maestros solapados.")
                missing = [d for d in interval.sessions if d not in by_date]
                if missing:
                    raise ValueError(f"M04: incidencia de integridad; faltan sesiones: {missing}.")
                pairs.append((by_date[interval.start], by_date[interval.end]))
                previous_end = interval.end

        # Se conservan exactamente las fórmulas y las claves de salida anteriores.
        for start_row, end_row in pairs:
            fecha_inicio = start_row["date"]
            fecha_fin = end_row["date"]

            nivel_inicio = start_row.get("adjusted_close")
            nivel_fin = end_row.get("adjusted_close")
            volatilidad_diaria_inicio = start_row.get(
                "ewma_volatility"
            )

            x_inicio = start_row.get("feature_value")
            x_fin = end_row.get("feature_value")

            motivos: list[str] = []

            # 5. Validación de datos.
            inicio_valido = precio_valido(nivel_inicio)
            fin_valido = precio_valido(nivel_fin)
            vol_valida = volatilidad_valida(
                volatilidad_diaria_inicio
            )

            if not inicio_valido:
                motivos.append("PRECIO_INICIO_INVALIDO")

            if not fin_valido:
                motivos.append("PRECIO_FIN_INVALIDO")

            if not vol_valida:
                motivos.append("VOLATILIDAD_INICIO_INVALIDA")

            if not numero_finito(x_inicio):
                motivos.append("CARACTERISTICA_INICIO_INVALIDA")

            if not numero_finito(x_fin):
                motivos.append("CARACTERISTICA_FIN_INVALIDA")

            # 6. Inicialización.
            retorno_intervalo = None
            volatilidad_h_inicio = None
            objetivo_y = None

            # 7. Retorno simple.
            if inicio_valido and fin_valido:
                retorno_intervalo = nivel_fin / nivel_inicio - 1.0

                if not isfinite(retorno_intervalo):
                    retorno_intervalo = None
                    motivos.append("RETORNO_NO_FINITO")

            # 8. Volatilidad escalada.
            if vol_valida:
                volatilidad_h_inicio = (
                        volatilidad_diaria_inicio * sqrt(horizon_h)
                )

                if not isfinite(volatilidad_h_inicio):
                    volatilidad_h_inicio = None
                    motivos.append("VOLATILIDAD_H_NO_FINITA")

            # 9. Variable objetivo.
            if (
                    retorno_intervalo is not None
                    and volatilidad_h_inicio is not None
                    and volatilidad_h_inicio > 0
            ):
                objetivo_y = (
                        retorno_intervalo / volatilidad_h_inicio
                )

                if not isfinite(objetivo_y):
                    objetivo_y = None
                    motivos.append("OBJETIVO_NO_FINITO")

            elif (
                    retorno_intervalo is not None
                    and volatilidad_h_inicio == 0
            ):
                motivos.append("VOLATILIDAD_CERO")

            # 10. Estados.
            estado_objetivo = (
                "VALIDO"
                if objetivo_y is not None
                else "NO_CALCULABLE"
            )

            estado_datos = (
                "VALIDO"
                if not any(
                    motivo != "VOLATILIDAD_CERO"
                    for motivo in motivos
                )
                else "INVALIDO"
            )

            # 11. Registro del intervalo.
            intervals.append(
                {
                    "fecha_inicio": fecha_inicio,
                    "fecha_fin": fecha_fin,
                    "nivel_inicio": nivel_inicio,
                    "nivel_fin": nivel_fin,
                    "retorno_intervalo": retorno_intervalo,
                    "volatilidad_diaria_inicio": (
                        volatilidad_diaria_inicio
                    ),
                    "volatilidad_h_inicio": volatilidad_h_inicio,
                    "objetivo_y": objetivo_y,
                    "estado_objetivo": estado_objetivo,
                    "estado_datos": estado_datos,
                    "motivos_incidencia": motivos,
                    columna_x_inicio: x_inicio,
                    columna_x_fin: x_fin,
                }
            )

        return intervals


