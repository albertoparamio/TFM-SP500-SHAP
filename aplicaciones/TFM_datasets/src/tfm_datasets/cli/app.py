
"""Interfaz interactiva Typer para selección y ejecución del motor TFM.

Importar el módulo instancia cli y publica app, registrando los comandos
run, select, check y batch. No conecta con PostgreSQL hasta ejecutar un comando.
La ayuda de Typer puede mostrar los docstrings de las funciones registradas.
Las entradas interactivas permiten salir con 0/q; los errores del flujo se
presentan en stderr y se traducen a código de salida 1.
"""

from tfm_datasets.domain.entities.temporal import TemporalConfiguration
from tfm_datasets.domain.enums.temporal import TemporalCriterion

from typing import Any
from pathlib import Path

import typer
from datetime import date

from tfm_datasets.application.runner import MotorTFMRunner
from tfm_datasets.modules.m04_datasets.batch import BatchExecutor, BatchResult
from tfm_datasets.infrastructure.database.connection import DatabaseConnection
from tfm_datasets.modules.m02_data_access.catalog import FeatureCatalog


class MotorTFMCLI:
    """Gestiona la aplicación Typer, las preguntas y la presentación de resultados.

    Attributes:
        app (typer.Typer): Aplicación tfm-datasets con callback y comandos registrados.

    Las preguntas usan stdin y las respuestas se muestran en la terminal. Los
    servicios del motor se crean al ejecutar el flujo, no en cada pregunta.
    """

    def __init__(self) -> None:
        """Crea la aplicación Typer y registra sus callbacks y comandos.

        Configura no_args_is_help=False: invocar sin subcomando activa el flujo
        interactivo mediante el callback main. No consulta datos ni solicita entradas.
        """
        self.app = typer.Typer(
            name="tfm-datasets",
            help="Motor experimental de estabilidad SHAP del S&P 500.",
            no_args_is_help=False,
        )
        self._register_commands()

    def _prompt_valid_id(
        self,
        message: str,
        valid_ids: set[int],
    ) -> int:
        """Repite la pregunta hasta recibir un identificador permitido o salir.

        Args:
            message (str): Texto de la pregunta, al que se añade la opción 0/q.
            valid_ids (set[int]): Identificadores admisibles. Si está vacío, ninguna
                entrada numérica puede aceptarse; el usuario debe cancelar.

        Returns:
            int: Valor decimal introducido que pertenece a valid_ids. El texto se
                recorta y convierte a minúsculas; signos y decimales se rechazan.

        Raises:
            typer.Exit: Salida con código 0 por 0, q, KeyboardInterrupt o EOFError.
                El texto '0' se interpreta como salida aunque pertenezca a valid_ids.
        """

        while True:
            try:
                value = typer.prompt(
                    f"{message} (0/q = salir)",
                    default="",
                    show_default=False,
                ).strip().lower()

                if value in {"0", "q"}:
                    typer.echo("\nSaliendo de tfm-datasets.")
                    raise typer.Exit(code=0)

                if not value.isdecimal():
                    typer.echo(
                        "Entrada incorrecta. Introduce un número entero válido."
                    )
                    continue

                identifier = int(value)

                if identifier not in valid_ids:
                    typer.echo(
                        "Identificador inexistente o no disponible. "
                        "Inténtalo de nuevo."
                    )
                    continue

                return identifier

            except (KeyboardInterrupt, EOFError):
                typer.echo("\nSaliendo de tfm-datasets.")
                raise typer.Exit(code=0)

    def _select(
        self,
        runner: MotorTFMRunner,
        features: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Pregunta por característica, instrumento predictor e instrumento objetivo.

        Args:
            runner (MotorTFMRunner): Servicio para consultar disponibilidad y validar
                las selecciones contra PostgreSQL.
            features (list[dict[str, Any]]): Catálogo no vacío con feature_id, code,
                description y parameters para mostrar en pantalla.

        Returns:
            dict[str, Any]: Selección con feature, instrument y target_instrument.
                Añade target_instrument al diccionario devuelto por validate_selection
                y muestra símbolos y conteos disponibles.

        Raises:
            ValueError: No hay instrumentos disponibles o alguna selección es inválida.
            typer.Exit: El usuario cancela una pregunta.
            KeyError: Faltan claves usadas para mostrar o interpretar los registros.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        typer.echo("\nCARACTERÍSTICAS DISPONIBLES\n")

        for feature in features:
            typer.echo(
                f"[{feature['feature_id']:>2}] "
                f"{feature['code']:<15} "
                f"{feature['description']} "
                f"{feature['parameters']}"
            )

        feature_id = self._prompt_valid_id(
            "Identificador de la característica",
            {f["feature_id"] for f in features},
        )

        # Instrumento predictor.
        instruments = runner.get_available_instruments(feature_id)

        if not instruments:
            raise ValueError(
                "No hay instrumentos disponibles para esta característica."
            )

        typer.echo("\nINSTRUMENTOS PREDICTORES DISPONIBLES\n")

        for instrument in instruments:
            typer.echo(
                f"[{instrument['instrument_id']:>2}] "
                f"{instrument['ticker']:<12} "
                f"{instrument['name']}"
            )

        instrument_id = self._prompt_valid_id(
            "Identificador del instrumento predictor",
            {i["instrument_id"] for i in instruments},
        )

        selection = runner.validate_selection(
            feature_id,
            instrument_id,
        )

        # Instrumento objetivo independiente.
        target_instruments = runner.get_available_target_instruments()

        if not target_instruments:
            raise ValueError(
                "No hay instrumentos objetivo con precios disponibles."
            )

        typer.echo("\nINSTRUMENTOS OBJETIVO DISPONIBLES\n")

        for instrument in target_instruments:
            typer.echo(
                f"[{instrument['instrument_id']:>2}] "
                f"{instrument['ticker']:<12} "
                f"{instrument['name']}"
            )

        target_instrument_id = self._prompt_valid_id(
            "Identificador del instrumento objetivo",
            {i["instrument_id"] for i in target_instruments},
        )

        target_instrument = runner.validate_reference_instrument(
            target_instrument_id
        )

        selection["target_instrument"] = target_instrument

        typer.echo("\nSELECCIÓN VALIDADA\n")

        typer.echo(
            f"Característica: {selection['feature']['code']}"
        )
        typer.echo(
            f"Parámetros: {selection['feature']['parameters']}"
        )
        typer.echo(
            f"Instrumento predictor: {selection['instrument']['ticker']}"
        )
        typer.echo(
            f"Instrumento objetivo: {target_instrument['ticker']}"
        )
        typer.echo(
            "Observaciones predictoras disponibles: "
            f"{selection['instrument']['available_observations']}"
        )
        typer.echo(
            "Precios objetivo disponibles: "
            f"{target_instrument['available_observations']}"
        )

        return selection

    def _select_date_range(
        self,
        runner: MotorTFMRunner,
        feature_id: int,
        instrument_id: int,
        target_instrument_id: int,
    ) -> tuple[date, date]:
        """Solicita extremos inclusivos presentes en ambas series no nulas.

        Args:
            runner (MotorTFMRunner): Servicio que extrae característica y precios.
            feature_id (int): Característica predictora seleccionada.
            instrument_id (int): Instrumento predictor.
            target_instrument_id (int): Instrumento que aporta adjusted_close.

        Returns:
            tuple[date, date]: Inicio y fin ordenados dentro del rango común. Cada
                extremo pertenece a la intersección de fechas con feature_value y
                adjusted_close no nulos. No comprueba aquí finitud ni continuidad
                de todas las sesiones interiores; esa validación corresponde a M03.

        Raises:
            ValueError: No hay sesiones coincidentes o la extracción/selección falla.
            typer.Exit: Cancelación mediante 0/q, interrupción o fin de entrada.
            KeyError: Faltan claves esperadas en las filas.
            TypeError: Las fechas no son comparables o no admiten operaciones de conjunto.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.

        Notes:
            Conserva una segunda definición de request_date y un segundo bucle tras
            el primer bucle de retorno. Ese bloque es inalcanzable en el flujo normal;
            se mantiene tal como está implementado.
        """

        import re
        from datetime import date

        # 1. Recuperar observaciones de la característica predictora.
        observations = runner.extract_feature(
            feature_id,
            instrument_id,
        )

        # 2. Recuperar precios ajustados del instrumento objetivo.
        prices = runner.extract_prices(target_instrument_id)

        # 3. Identificar fechas con valores predictores disponibles.
        feature_dates = {
            row["date"]
            for row in observations
            if row["feature_value"] is not None
        }

        # 4. Identificar fechas con precios objetivo disponibles.
        price_dates = {
            row["date"]
            for row in prices
            if row["adjusted_close"] is not None
        }

        # 5. Calcular sesiones coincidentes.
        common_dates = feature_dates & price_dates

        if not common_dates:
            raise ValueError(
                "No existen sesiones coincidentes entre el "
                "instrumento predictor y el instrumento objetivo."
            )

        first_date = min(common_dates)
        last_date = max(common_dates)

        typer.echo("\nRANGO MÁXIMO COINCIDENTE")
        typer.echo(f"Desde: {first_date}")
        typer.echo(f"Hasta: {last_date}")
        typer.echo("Formato obligatorio: AAAA-MM-DD")
        typer.echo("Introduce 0 o q para salir.\n")

        # 6. Solicitar y validar cada fecha.
        def request_date(message: str, default: date) -> date:
            """Solicita una fecha válida dentro del conjunto de sesiones comunes.

            Args:
                message (str): Texto mostrado al solicitar la fecha.
                default (date): Fecha propuesta al aceptar la entrada vacía.

            Returns:
                date: Fecha con texto AAAA-MM-DD válido, comprendida entre first_date y
                    last_date y perteneciente a common_dates, capturados del ámbito externo.
                    Las entradas inválidas muestran un mensaje y repiten la pregunta.

            Raises:
                typer.Exit: Código 0 por 0/q, KeyboardInterrupt o EOFError.

            Notes:
                Esta función local aparece dos veces en el método. La segunda definición
                está detrás de un bucle que retorna o lanza una excepción, y no se alcanza
                durante el flujo normal. Ambas conservan el mismo contrato de entrada.
            """

            while True:
                try:
                    value = typer.prompt(
                        message,
                        default=str(default),
                    ).strip()

                    if value.lower() in {"0", "q"}:
                        typer.echo("\nSaliendo de tfm-datasets.")
                        raise typer.Exit(code=0)

                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                        typer.echo(
                            "ERROR: formato incorrecto. "
                            "Utiliza AAAA-MM-DD."
                        )
                        continue

                    try:
                        selected = date.fromisoformat(value)
                    except ValueError:
                        typer.echo(
                            "ERROR: la fecha introducida no existe."
                        )
                        continue

                    if not first_date <= selected <= last_date:
                        typer.echo(
                            "ERROR: fecha fuera del rango permitido "
                            f"[{first_date}, {last_date}]."
                        )
                        continue

                    if selected not in common_dates:
                        typer.echo(
                            "ERROR: no es una sesión disponible "
                            "en ambos instrumentos."
                        )
                        continue

                    return selected

                except (KeyboardInterrupt, EOFError):
                    typer.echo("\nSaliendo de tfm-datasets.")
                    raise typer.Exit(code=0)

        # 7. Seleccionar el intervalo temporal completo.
        while True:
            start_date = request_date(
                "Fecha inicial",
                first_date,
            )

            end_date = request_date(
                "Fecha final",
                last_date,
            )

            if start_date > end_date:
                typer.echo(
                    "\nERROR: la fecha inicial es posterior "
                    "a la fecha final. Repite la selección.\n"
                )
                continue

            typer.echo("\nINTERVALO TEMPORAL VALIDADO")
            typer.echo(f"Desde: {start_date}")
            typer.echo(f"Hasta: {end_date}")

            return start_date, end_date


        def request_date(message: str, default: date) -> date:
            """Solicita una fecha válida dentro del conjunto de sesiones comunes.

            Args:
                message (str): Texto mostrado al solicitar la fecha.
                default (date): Fecha propuesta al aceptar la entrada vacía.

            Returns:
                date: Fecha con texto AAAA-MM-DD válido, comprendida entre first_date y
                    last_date y perteneciente a common_dates, capturados del ámbito externo.
                    Las entradas inválidas muestran un mensaje y repiten la pregunta.

            Raises:
                typer.Exit: Código 0 por 0/q, KeyboardInterrupt o EOFError.

            Notes:
                Esta función local aparece dos veces en el método. La segunda definición
                está detrás de un bucle que retorna o lanza una excepción, y no se alcanza
                durante el flujo normal. Ambas conservan el mismo contrato de entrada.
            """

            while True:
                try:
                    value = typer.prompt(
                        message,
                        default=str(default),
                    ).strip()

                    if value.lower() in {"0", "q"}:
                        typer.echo("\nSaliendo de tfm-datasets.")
                        raise typer.Exit(code=0)

                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                        typer.echo(
                            "ERROR: formato incorrecto. "
                            "Utiliza AAAA-MM-DD."
                        )
                        continue

                    try:
                        selected = date.fromisoformat(value)
                    except ValueError:
                        typer.echo(
                            "ERROR: la fecha introducida no existe."
                        )
                        continue

                    if not first_date <= selected <= last_date:
                        typer.echo(
                            "ERROR: fecha fuera del rango permitido "
                            f"[{first_date}, {last_date}]."
                        )
                        continue

                    if selected not in common_dates:
                        typer.echo(
                            "ERROR: no es una sesión disponible "
                            "en ambos instrumentos."
                        )
                        continue

                    return selected

                except (KeyboardInterrupt, EOFError):
                    typer.echo("\nSaliendo de tfm-datasets.")
                    raise typer.Exit(code=0)

        while True:
            start_date = request_date(
                "Fecha inicial",
                first_date,
            )

            end_date = request_date(
                "Fecha final",
                last_date,
            )

            if start_date > end_date:
                typer.echo(
                    "\nERROR: la fecha inicial es posterior "
                    "a la fecha final. Repite la selección.\n"
                )
                continue

            typer.echo("\nINTERVALO TEMPORAL VALIDADO")
            typer.echo(f"Desde: {start_date}")
            typer.echo(f"Hasta: {end_date}")

            return start_date, end_date

    def _select_horizon(self) -> int:
        """Solicita un horizonte entero positivo en sesiones, proponiendo cinco.

        Returns:
            int: Número decimal positivo escrito por el usuario. No impone máximo
                ni verifica aún que existan suficientes observaciones para el horizonte.

        Raises:
            typer.Exit: Código 0 por 0/q, KeyboardInterrupt o EOFError.

        Notes:
            Repite la pregunta para entradas no decimales o no positivas y muestra
            el horizonte aceptado antes de devolverlo.
        """

        typer.echo("\nCONSTRUCCIÓN DEL DATASET DE TRABAJO\n")

        while True:
            try:
                value = typer.prompt(
                    "Horizonte del intervalo (sesiones bursátiles)",
                    default="5",
                ).strip().lower()

                if value in {"0", "q"}:
                    typer.echo("\nSaliendo de tfm-datasets.")
                    raise typer.Exit(code=0)

                if not value.isdecimal() or int(value) <= 0:
                    typer.echo(
                        "ERROR: introduce un número entero positivo."
                    )
                    continue

                horizon_h = int(value)

                typer.echo(
                    f"\nHorizonte seleccionado: "
                    f"{horizon_h} sesiones bursátiles."
                )

                return horizon_h

            except (KeyboardInterrupt, EOFError):
                typer.echo("\nSaliendo de tfm-datasets.")
                raise typer.Exit(code=0)

    @staticmethod
    def _parse_temporal(criterion: int, value: str | None) -> TemporalConfiguration:
        if criterion in (1, 2, 3):
            if value is None or not value.isascii() or not value.isdecimal():
                raise ValueError("El criterio seleccionado requiere un valor entero.")
            return TemporalConfiguration(criterion, int(value))
        return TemporalConfiguration(criterion, value)

    def _select_temporal(self) -> TemporalConfiguration:
        """0 es NINGUNO; solo q cancela en este menú."""
        typer.echo("\nINICIO DE LOS INTERVALOS")
        typer.echo("0 NINGUNO\n1 DIASEMANA (1–5, lunes–viernes)\n2 DIAMES (1–30)"
                   "\n3 DIAAÑO (1–365)\n4 FECHAAÑO (mm-dd)")
        while True:
            try:
                raw = typer.prompt("Criterio (q = salir)", default="0").strip()
                if raw.lower() == "q":
                    raise typer.Exit(code=0)
                if raw not in {"0", "1", "2", "3", "4"}:
                    raise ValueError("Selecciona un criterio entre 0 y 4.")
                criterion = int(raw)
                value = None
                if criterion:
                    value = typer.prompt("Valor (mm-dd)" if criterion == 4 else "Valor").strip()
                    if value.lower() == "q":
                        raise typer.Exit(code=0)
                configuration = self._parse_temporal(criterion, value)
                typer.echo(f"Inicio: {configuration.criterion.name}; valor: {configuration.value}.")
                typer.echo("Horizonte fijo; candidatos solapados y días cerrados se omiten.")
                return configuration
            except ValueError as exc:
                typer.echo(f"Selección incongruente: {exc}")
            except (KeyboardInterrupt, EOFError):
                raise typer.Exit(code=0)

    @staticmethod
    def _show_grid(metadata: dict) -> None:
        typer.echo(
            f"Rejilla: {metadata['name']} ({metadata['value']}); "
            f"H={metadata['horizon_h']}; referencia={metadata['anchor']}; "
            f"intervalos seleccionados={metadata['selected_interval_count']}."
        )
        typer.echo(
            "Candidatos descartados desde la referencia hasta el fin solicitado: "
            f"solapamiento={metadata['discarded_overlap']}, "
            f"día cerrado={metadata['discarded_closed']}, "
            f"horizonte incompleto={metadata['discarded_incomplete']}."
        )

    def _execute(self, selection_only: bool = False) -> None:
        """Inicializa el motor, recoge la selección y opcionalmente ejecuta M02–M04.

        Args:
            selection_only (bool): Si es True, termina tras seleccionar característica,
                predictor y objetivo. Si es False, solicita fechas y horizonte,
                ejecuta run (con persistencia JSON/CSV) y muestra el resumen de resultados.

        Raises:
            typer.Exit: Propaga las salidas explícitas; convierte cualquier otra
                Exception del bloque en código 1 tras mostrar su mensaje en stderr.

        Notes:
            No devuelve el resumen del runner. Informa conteos de observaciones,
            intervalos, objetivos válidos/no calculables y datos inválidos en stdout.
        """

        try:
            runner = MotorTFMRunner()
            features = runner.initialize()

            if not selection_only:
                typer.echo("\nMOTOR TFM — EJECUCIÓN PRINCIPAL")
                typer.echo(
                    f"Características cargadas: {len(features)}"
                )

            selection = self._select(runner, features)

            if selection_only:
                return

            feature_id = selection["feature"]["feature_id"]
            instrument_id = selection["instrument"]["instrument_id"]
            target_instrument_id = (
                selection["target_instrument"]["instrument_id"]
            )

            start_date, end_date = self._select_date_range(
                runner,
                feature_id,
                instrument_id,
                target_instrument_id,
            )

            horizon_h = self._select_horizon()
            temporal_configuration = self._select_temporal()

            results = runner.run(
                feature_id=feature_id,
                instrument_id=instrument_id,
                target_instrument_id=target_instrument_id,
                start_date=start_date,
                end_date=end_date,
                horizon_h=horizon_h,
                temporal_configuration=temporal_configuration,
            )

            self._show_grid(results["m04_temporal_grid"])
            typer.echo("\nEXTRACCIÓN DE DATOS COMPLETADA\n")

            typer.echo(
                "Observaciones de la característica: "
                f"{results['feature_observations']}"
            )
            typer.echo(
                "Precios ajustados del instrumento objetivo: "
                f"{results['price_observations']}"
            )
            typer.echo(
                "Fechas del calendario NYSE: "
                f"{results['calendar_observations']}"
            )

            typer.echo(
                "\nInstrumento predictor ID: "
                f"{results['feature_instrument_id']}"
            )
            typer.echo(
                "Instrumento objetivo ID: "
                f"{results['target_instrument_id']}"
            )

            typer.echo("\nDATASET DE TRABAJO CONSTRUIDO\n")

            typer.echo(
                "Horizonte del intervalo: "
                f"{results['m04_3_horizon_h']} sesiones bursátiles"
            )

            typer.echo(
                "Intervalos construidos: "
                f"{results['m04_3_interval_count']}"
            )

            typer.echo(
                "Objetivos válidos: "
                f"{results['m04_3_valid_targets']}"
            )

            objetivos_no_calculables = (
                results["m04_3_interval_count"]
                - results["m04_3_valid_targets"]
            )

            typer.echo(
                "Objetivos no calculables: "
                f"{objetivos_no_calculables}"
            )

            typer.echo(
                "Intervalos con datos inválidos: "
                f"{results['m04_3_invalid_data']}"
            )

            typer.echo("\nEjecución finalizada correctamente.")

        except typer.Exit:
            raise
        except Exception as exc:
            typer.echo(f"Error: {exc}", err=True)
            raise typer.Exit(code=1) from exc

    def _execute_batch(self, csv_path: Path) -> None:
        """Ejecuta un lote no interactivo y presenta sus resultados.

        Args:
            csv_path (Path): Archivo CSV de configuraciones experimentales.

        Raises:
            typer.Exit: Código 1 ante errores o resultados no satisfactorios;
                código 130 si el usuario interrumpe el lote.
        """
        def show_progress(position: int, total: int, result: BatchResult) -> None:
            """Muestra el resultado de una fila sin alterar su contenido."""
            code = result.raw_row.get("Código", "")
            predictor = result.raw_row.get("Instrumento predictor", "")
            target = result.raw_row.get("Instrumento objetivo", "")
            horizon = result.raw_row.get("H", "")
            typer.echo(
                f"[{position}/{total}] Fila {result.row_number} | "
                f"{code} | {predictor} -> {target} | H={horizon} | "
                f"{result.status.value} | {result.duration_seconds:.2f} s"
            )
            if result.temporal_grid:
                self._show_grid(result.temporal_grid)
            if result.error_message:
                typer.echo(f"  {result.error_message}", err=True)

        executor: BatchExecutor | None = None
        try:
            typer.echo("\nMOTOR TFM — GENERACIÓN MASIVA DE DATASETS\n")
            typer.echo(f"Archivo: {csv_path}")
            executor = BatchExecutor(
                runner=MotorTFMRunner(),
                csv_path=csv_path,
                progress_callback=show_progress,
            )
            report = executor.execute()
            summary = report.get_summary()
            typer.echo("\nRESUMEN DEL LOTE\n")
            typer.echo(f"Estado: {report.status}")
            for label, key in (
                ("Configuraciones solicitadas", "total_configurations"),
                ("Datasets generados", "total_successful"),
                ("Configuraciones inválidas", "total_invalid_configurations"),
                ("Duplicados", "total_duplicates"),
                ("Validaciones fallidas", "total_validation_failed"),
                ("Errores de ejecución", "total_execution_failed"),
                ("No ejecutadas", "total_not_executed"),
                ("Intervalos", "total_intervals"),
                ("Objetivos válidos", "total_valid_targets"),
                ("Objetivos no calculables", "total_invalid_targets"),
                ("Intervalos con datos inválidos", "total_invalid_data"),
            ):
                typer.echo(f"{label}: {summary[key]}")
            typer.echo(f"Duración: {report.duration_seconds:.2f} s")
            typer.echo(f"Informes: {report.output_dir}")
            if report.status != "COMPLETED":
                raise typer.Exit(code=1)
        except typer.Exit:
            raise
        except KeyboardInterrupt as exc:
            typer.echo("\nLote interrumpido por el usuario.", err=True)
            if executor is not None and executor.report is not None:
                typer.echo(f"Directorio de informes: {executor.report.output_dir}")
            raise typer.Exit(code=130) from exc
        except Exception as exc:
            typer.echo(f"Error: {exc}", err=True)
            if executor is not None and executor.report is not None:
                typer.echo(f"Directorio de informes: {executor.report.output_dir}")
            raise typer.Exit(code=1) from exc

    def _register_commands(self) -> None:
        """Registra el callback sin subcomando y los comandos run, select, check y batch.

        Modifica self.app mediante decoradores Typer. Las funciones locales capturan
        self; registrarlas no ejecuta sus consultas ni sus preguntas interactivas.
        """

        @self.app.callback(invoke_without_command=True)
        def main(
            ctx: typer.Context,
            credentials_file: Path | None = typer.Option(
                None, "--credentials-file", envvar="TFM_DATASETS_CREDENTIALS_FILE",
                help="Archivo externo de servicios libpq; seleccionar servicio con PGSERVICE.",
            ),
        ) -> None:
            """Inicia el flujo interactivo cuando no se especifica un subcomando.

            Args:
                ctx (typer.Context): Contexto de Typer cuyo invoked_subcommand determina
                    si debe iniciarse la ejecución principal.

            Raises:
                typer.Exit: Cancelación o fallo comunicado por _execute.
            """
            if credentials_file is not None:
                import os
                from tfm_datasets.paths import resolve_path
                credentials_file = resolve_path(credentials_file)
                if not credentials_file.is_file():
                    raise typer.BadParameter("No existe el archivo externo de credenciales.")
                os.environ["PGSERVICEFILE"] = str(credentials_file)
            if ctx.invoked_subcommand is None:
                self._execute()

        @self.app.command("run")
        def run() -> None:
            """Ejecuta la selección interactiva y la generación del dataset M02–M04.

            Muestra los resultados y permite que el runner escriba JSON y CSV.

            Raises:
                typer.Exit: Código 0 por cancelación o código 1 ante un error del flujo.
            """
            self._execute()

        @self.app.command("select")
        def select() -> None:
            """Selecciona característica, predictor y objetivo y muestra su disponibilidad.

            Consulta PostgreSQL y valida la selección sin solicitar fechas ni construir
            el dataset. No devuelve el diccionario seleccionado al invocador.

            Raises:
                typer.Exit: Código 0 por cancelación o código 1 ante un error del flujo.
            """
            self._execute(selection_only=True)

        @self.app.command("batch")
        def batch(
            csv_path: Path = typer.Argument(..., help="CSV con nueve columnas, incluidas Intervalo y N_intervalo."),
        ) -> None:
            """Genera datasets con el criterio temporal definido en cada fila del CSV."""
            self._execute_batch(csv_path)

        @self.app.command("check")
        def check() -> None:
            """Comprueba PostgreSQL y muestra el catálogo unido con sus familias.

            Imprime la base de datos, el número de características y sus códigos y
            parámetros. No valida las tablas destino ni ejecuta el diagnóstico M03.

            Raises:
                typer.Exit: Código 1 si el catálogo está vacío o falla la conexión,
                    consulta o presentación. Conserva las salidas explícitas y muestra
                    otros errores en stderr antes de convertirlos en código 1.
            """
            try:
                database = DatabaseConnection()
                info = database.test_connection()

                typer.echo("Conexión PostgreSQL: OK")
                typer.echo(f"Base de datos: {info['database']}")

                catalog = FeatureCatalog(database)
                features = catalog.load_catalog()

                if not features:
                    typer.echo("El catálogo de características está vacío.")
                    raise typer.Exit(code=1)

                typer.echo(f"Características cargadas: {len(features)}\n")

                for feature in features:
                    typer.echo(
                        f"{feature['feature_id']:>3} | "
                        f"{feature['code']:<15} | "
                        f"{feature['parameters']}"
                    )

                typer.echo("\nM02: carga del catálogo completada.")

            except typer.Exit:
                raise
            except Exception as exc:
                typer.echo(f"Error: {exc}", err=True)
                raise typer.Exit(code=1) from exc


cli = MotorTFMCLI()
app = cli.app
