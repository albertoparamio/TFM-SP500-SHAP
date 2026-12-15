

"""Exportación exclusiva de intervalos a CSV UTF-8 de trece columnas.

La representación externa identifica instrumentos y horizonte sin cambiar las
claves del dataset de entrada. Los archivos se crean en results/datasets bajo
la raíz recibida. No sobrescribe archivos, pero una excepción durante la
escritura puede dejar un CSV parcial: no se utiliza reemplazo atómico.
"""

import csv
import json
import re
from datetime import date, datetime
from pathlib import Path
from tfm_datasets.paths import resolve_path
from typing import Any


class IntervalDatasetExporter:
    """Valida la estructura y serializa intervalos con nombres descriptivos.

    No mantiene estado ni modifica las filas originales. La validez económica de
    precios, objetivos e incidencias corresponde al constructor de intervalos;
    aquí se comprueban parámetros y conjuntos de claves.
    """

    @staticmethod
    def _safe_name(value: str) -> str:
        """Elimina caracteres no permitidos en un componente del nombre.

        Args:
            value (str): Texto del que solo se conservan letras ASCII, dígitos,
                guion y guion bajo; no translitera ni sustituye los caracteres.

        Returns:
            str: Componente no vacío. Entradas distintas pueden producir el mismo
                resultado, por ejemplo '^GSPC' y 'GSPC'.

        Raises:
            ValueError: value no es str o no queda ningún carácter permitido.
        """

        if not isinstance(value, str):
            raise ValueError(
                "M04: componente no válido para el nombre del CSV."
            )

        result = re.sub(r"[^A-Za-z0-9_-]", "", value)

        if not result:
            raise ValueError(
                "M04: componente vacío para el nombre del CSV."
            )

        return result

    @staticmethod
    def _format_date(value: Any) -> str:
        """Forma una fecha compacta para el nombre del CSV.

        Args:
            value (Any): date, datetime o cadena aceptada por date.fromisoformat.
                En datetime se ignora la hora sin convertir la zona horaria.

        Returns:
            str: Fecha en formato YYYYMMDD.

        Raises:
            ValueError: Cadena de fecha inválida o tipo no admitido.
        """

        if isinstance(value, (date, datetime)):
            return value.strftime("%Y%m%d")

        if isinstance(value, str):
            try:
                return date.fromisoformat(value).strftime("%Y%m%d")
            except ValueError as exc:
                raise ValueError(
                    f"M04: fecha no válida: {value}"
                ) from exc

        raise ValueError(
            "M04: tipo de fecha no válido."
        )

    def export(
        self,
        interval_rows: list[dict[str, Any]],
        feature_id: int,
        feature_code: str,
        target_ticker: str,
        predictor_ticker: str,
        horizon_h: int,
        execution_id: str,
        project_root: Path,
    ) -> Path:
        """Crea un CSV por ejecución sin sobrescribir un archivo existente.

        Args:
            interval_rows (list[dict[str, Any]]): Lista no vacía. Cada fila debe tener
                exactamente las trece claves internas del constructor: fecha_inicio,
                fecha_fin, x_{feature_id}_inicio, x_{feature_id}_fin, nivel_inicio,
                nivel_fin, retorno_intervalo, volatilidad_diaria_inicio,
                volatilidad_h_inicio, objetivo_y, estado_objetivo, estado_datos y
                motivos_incidencia. No se validan sus magnitudes numéricas.
            feature_id (int): Entero positivo, no bool, usado para identificar X.
            feature_code (str): Código no vacío compuesto por letras ASCII, dígitos
                o guion bajo, sin sanitización posterior.
            target_ticker (str): Símbolo del objetivo, normalizado con _safe_name.
            predictor_ticker (str): Símbolo predictor, normalizado con _safe_name.
            horizon_h (int): Horizonte positivo de sesiones, no bool; etiqueta H.
            execution_id (str): Identificador no vacío con letras ASCII, dígitos,
                guion o guion bajo.
            project_root (Path): Raíz donde se crea results/datasets si no existe.

        Returns:
            Path: Ruta escrita, relativa o absoluta según project_root. El nombre
                concatena objetivo, predictor si los tickers originales difieren,
                código, Hh, primera fecha inicial, última fecha final y execution_id.
                El CSV usa coma y conserva trece columnas: fechas, dos X descriptivas,
                niveles, retorno, volatilidades diaria y Hh, Y, estados e incidencias.
                date/datetime se serializan con isoformat; listas de incidencias se
                codifican como JSON Unicode y None se escribe como campo vacío.

        Raises:
            ValueError: Filas vacías, parámetros inválidos, claves adicionales o
                ausentes, ticker no utilizable o fechas extremas inválidas.
            FileExistsError: El archivo de destino ya existe (apertura en modo 'x').
            OSError: No se puede crear el directorio o escribir el archivo.
            TypeError: Una lista de incidencias no es serializable como JSON o la
                raíz no es convertible a Path.
            csv.Error: El escritor CSV no puede serializar una fila.

        Notes:
            Las fechas del nombre proceden de la primera y última fila sin ordenar.
            Las cadenas de fecha interiores se escriben sin validación; un datetime
            conserva su hora en el contenido aunque el nombre solo incluya la fecha.
        """

        # -----------------------------------------------------
        # 1. VALIDACIÓN DE PARÁMETROS
        # -----------------------------------------------------

        if not interval_rows:
            raise ValueError(
                "M04: no existen intervalos para exportar."
            )

        if (
            not isinstance(feature_id, int)
            or isinstance(feature_id, bool)
            or feature_id <= 0
        ):
            raise ValueError(
                "M04: feature_id debe ser un entero positivo."
            )

        if (
            not isinstance(feature_code, str)
            or not re.fullmatch(r"[A-Za-z0-9_]+", feature_code)
        ):
            raise ValueError(
                "M04: código de característica no válido."
            )

        if (
            not isinstance(horizon_h, int)
            or isinstance(horizon_h, bool)
            or horizon_h <= 0
        ):
            raise ValueError(
                "M04: horizon_h debe ser un entero positivo."
            )

        if (
            not isinstance(execution_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]+", execution_id)
        ):
            raise ValueError(
                "M04: identificador de ejecución no válido."
            )

        # -----------------------------------------------------
        # 2. IDENTIFICACIÓN DE INSTRUMENTOS
        # -----------------------------------------------------

        target_name = self._safe_name(target_ticker)
        predictor_name = self._safe_name(predictor_ticker)

        # -----------------------------------------------------
        # 3. CLAVES INTERNAS DEL DATASET
        # -----------------------------------------------------

        internal_start = f"x_{feature_id}_inicio"
        internal_end = f"x_{feature_id}_fin"
        internal_target = "objetivo_y"

        internal_fields = (
            "fecha_inicio",
            "fecha_fin",
            internal_start,
            internal_end,
            "nivel_inicio",
            "nivel_fin",
            "retorno_intervalo",
            "volatilidad_diaria_inicio",
            "volatilidad_h_inicio",
            internal_target,
            "estado_objetivo",
            "estado_datos",
            "motivos_incidencia",
        )

        # -----------------------------------------------------
        # 4. NOMBRES DEFINITIVOS DE LAS COLUMNAS CSV
        # -----------------------------------------------------

        # Variables predictoras X.
        csv_start = (
            f"x_{predictor_name}_{feature_code}_inicio"
        )

        csv_end = (
            f"x_{predictor_name}_{feature_code}_fin"
        )

        # Niveles del instrumento objetivo.
        csv_level_start = (
            f"nivel_{target_name}_inicio"
        )

        csv_level_end = (
            f"nivel_{target_name}_fin"
        )

        # Retorno del instrumento objetivo.
        csv_return = (
            f"retorno_{target_name}_H{horizon_h}"
        )

        # Volatilidad diaria al inicio.
        csv_volatility_daily = (
            f"volatilidad_{target_name}_diaria"
        )

        # Volatilidad escalada al horizonte H.
        csv_volatility_h = (
            f"volatilidad_{target_name}_H{horizon_h}"
        )

        # Variable objetivo Y.
        csv_target = (
            f"y_{target_name}_H{horizon_h}"
        )

        # -----------------------------------------------------
        # 5. ORDEN DEFINITIVO DE LAS 13 COLUMNAS
        # -----------------------------------------------------

        fields = (
            "fecha_inicio",
            "fecha_fin",
            csv_start,
            csv_end,
            csv_level_start,
            csv_level_end,
            csv_return,
            csv_volatility_daily,
            csv_volatility_h,
            csv_target,
            "estado_objetivo",
            "estado_datos",
            "motivos_incidencia",
        )

        # -----------------------------------------------------
        # 6. MAPA DE RENOMBRADO PARA LA EXPORTACIÓN
        # -----------------------------------------------------

        rename_map = {
            internal_start: csv_start,
            internal_end: csv_end,
            "nivel_inicio": csv_level_start,
            "nivel_fin": csv_level_end,
            "retorno_intervalo": csv_return,
            "volatilidad_diaria_inicio": csv_volatility_daily,
            "volatilidad_h_inicio": csv_volatility_h,
            internal_target: csv_target,
        }

        # -----------------------------------------------------
        # 7. VALIDACIÓN ESTRUCTURAL DEL DATASET
        # -----------------------------------------------------

        expected_fields = set(internal_fields)

        for index, row in enumerate(interval_rows, start=1):

            actual_fields = set(row)

            if actual_fields != expected_fields:
                raise ValueError(
                    "M04: estructura incorrecta en el intervalo "
                    f"{index}. "
                    f"Faltantes: "
                    f"{sorted(expected_fields - actual_fields)}. "
                    f"Adicionales: "
                    f"{sorted(actual_fields - expected_fields)}."
                )

        # -----------------------------------------------------
        # 8. FECHAS EFECTIVAS DEL DATASET
        # -----------------------------------------------------

        first_date = self._format_date(
            interval_rows[0]["fecha_inicio"]
        )

        last_date = self._format_date(
            interval_rows[-1]["fecha_fin"]
        )

        # -----------------------------------------------------
        # 9. CONSTRUCCIÓN DEL NOMBRE DEL ARCHIVO
        # -----------------------------------------------------

        name_parts = [target_name]

        # Incluir predictor únicamente cuando sea diferente.
        if target_ticker != predictor_ticker:
            name_parts.append(predictor_name)

        name_parts.extend(
            (
                feature_code,
                f"H{horizon_h}",
                first_date,
                last_date,
                execution_id,
            )
        )

        filename = "_".join(name_parts) + ".csv"

        # -----------------------------------------------------
        # 10. DIRECTORIO DE EXPORTACIÓN
        # -----------------------------------------------------

        output_dir = (
            resolve_path(project_root)
            / "results"
            / "datasets"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        output_path = output_dir / filename

        # -----------------------------------------------------
        # 11. EXPORTACIÓN DEL DATASET
        # -----------------------------------------------------

        # Modo "x": impide sobrescribir archivos existentes.
        with output_path.open(
            "x",
            encoding="utf-8",
            newline="",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields,
                extrasaction="raise",
            )

            writer.writeheader()

            for row in interval_rows:

                # Copia independiente:
                # no modificar el dataset interno.
                export_row = row.copy()

                # Renombrado descriptivo de las variables.
                for internal_name, csv_name in rename_map.items():
                    export_row[csv_name] = export_row.pop(
                        internal_name
                    )

                # Fechas en formato ISO.
                for field in (
                    "fecha_inicio",
                    "fecha_fin",
                ):

                    value = export_row[field]

                    if isinstance(value, (date, datetime)):
                        export_row[field] = value.isoformat()

                # Serialización JSON de incidencias.
                incidents = export_row[
                    "motivos_incidencia"
                ]

                if isinstance(incidents, list):
                    export_row[
                        "motivos_incidencia"
                    ] = json.dumps(
                        incidents,
                        ensure_ascii=False,
                    )

                writer.writerow(export_row)

        # -----------------------------------------------------
        # 12. RESULTADO
        # -----------------------------------------------------

        return output_path
