
"""Consola del coordinador: plan sin conexiones, comprobación y ejecución explícita."""

import argparse
import os
import subprocess
import tempfile
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from typing import Any

import psycopg
from dotenv import set_key

from .bootstrap import DatabaseBootstrap
from .config import Credentials, Settings
from .database import ModelDatabase
from .experiment import Experiment
from .messages import announce
from .pipeline import ApplicationRunner, Pipeline, Stage


class EndPhaseAction(argparse.Action):
    """Acepta los alias coincidentes y rechaza finales contradictorios."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: Any,
        option_string: str | None = None,
    ) -> None:
        previous = getattr(namespace, "level", None)
        if previous is not None and previous != values:
            parser.error("--to y --level deben coincidir si se indican juntos.")
        namespace.level = values


def main(argv: list[str] | None = None) -> int:
    """Ejecuta la orden elegida y comunica errores sin revelar datos de conexión.

    La fase 6 puede ejecutarse de manera independiente, sin
    conexión a PostgreSQL, o consecutivamente a la fase 5.

    Args:
        argv: Argumentos de la línea de comandos. Si es None,
            se utilizan los argumentos recibidos por el proceso.

    Returns:
        Código de salida del proceso.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Proceso TFM: RAW → CLEAN → MODEL → "
            "tfm-datasets → experimento"
        )
    )

    parser.add_argument(
        "command",
        choices=["plan", "check", "run"],
        nargs="?",
        default="plan",
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "config.toml",
    )

    parser.add_argument(
        "--database",
        help="Nombre de la base destino; sustituye DB_NAME del .env",
    )

    parser.add_argument(
        "--expect-database",
        help="Nombre exacto de la base de reproducción",
    )

    parser.add_argument(
        "--to",
        "--level",
        dest="level",
        action=EndPhaseAction,
        type=int,
        choices=range(1, 7),
        default=None,
        help=(
            "Fase final: 1 BD, 2 RAW, 3 CLEAN, 4 MODEL, "
            "5 datasets, 6 experimento (por defecto: 5)."
        ),
    )

    parser.add_argument(
        "--from",
        dest="from_level",
        type=int,
        choices=range(1, 7),
        default=1,
        help=(
            "Fase inicial incluida (por defecto: 1). "
            "Las fases 2–5 requieren una base existente. "
            "La fase 6 independiente no requiere PostgreSQL."
        ),
    )

    # Selección explícita de datasets para la fase 6 independiente.
    parser.add_argument(
        "--dataset-id",
        type=str,
        default=None,
        help=(
            "Identificador del conjunto de datasets existente. "
            "Obligatorio cuando se ejecuta exclusivamente la fase 6."
        ),
    )

    args = parser.parse_args(argv)

    # Mantener el rango predeterminado original: fases 1–5.
    if args.level is None:
        args.level = 5

    if args.from_level > args.level:
        parser.error("--from no puede ser mayor que --to/--level.")

    if args.database is not None and not args.database:
        parser.error("--database no puede estar vacío.")

    if (
        args.database is not None
        and args.expect_database is not None
        and args.database != args.expect_database
    ):
        parser.error("--database y --expect-database deben coincidir.")

    # Identificar la ejecución independiente de la fase 6.
    standalone_experiment = (
        args.from_level == 6 and args.level == 6
    )

    # Validar la selección de datasets antes de iniciar operaciones.
    if standalone_experiment:
        if args.dataset_id is None:
            parser.error(
                "La fase 6 independiente requiere --dataset-id."
            )

        if Experiment.DATASETS_PATTERN.fullmatch(
            args.dataset_id
        ) is None:
            parser.error(
                "--dataset-id debe cumplir el formato "
                "datasets_FECHAHORA_UUID."
            )

        if (
            args.database is not None
            or args.expect_database is not None
        ):
            parser.error(
                "La fase 6 independiente no admite "
                "--database ni --expect-database."
            )

    elif args.dataset_id is not None:
        parser.error(
            "--dataset-id solo se admite cuando se ejecuta "
            "exclusivamente la fase 6."
        )

    expected_database = args.expect_database or args.database

    try:
        settings = Settings.load(
            args.config,
            level=args.level,
            from_level=args.from_level,
        )

        # Mostrar el plan sin ejecutar operaciones ni conectar a PostgreSQL.
        if args.command == "plan":
            descriptions = [
                "Crear una base NUEVA, instalar estructura y cargar calendario y catálogos MODEL",
                "TFM_Data_Collector: download (Yahoo/FRED hasta 21/10/2026; WIKI completo)",
                "TFM_ETL_RawToClean: run",
                "SELECT model.calculate_all_model_schema()",
                "tfm-datasets "
                + (
                    f"batch {settings.motor_csv}"
                    if settings.motor_mode == "batch"
                    else "run"
                ),
                "Crear archivo maestro de trazabilidad del experimento",
            ]

            if args.database is not None:
                DatabaseBootstrap(
                    Credentials({"DB_NAME": args.database}),
                    args.database,
                    settings.resources_dir,
                    settings.maintenance_database,
                )

                label = (
                    "Base nueva"
                    if args.from_level == 1
                    else "Base existente"
                )

                print(f"{label}: {args.database}")

            print(
                f"Fases solicitadas: "
                f"{args.from_level}–{args.level}"
            )

            for number, description in enumerate(
                descriptions[args.from_level - 1 : args.level],
                start=args.from_level,
            ):
                print(f"{number}. {description}")

            # Informar del mecanismo de selección de datasets.
            if args.level == 6:
                if standalone_experiment:
                    print(f"Datasets seleccionados: {args.dataset_id}")
                    print("PostgreSQL: no requerido.")
                else:
                    print(
                        "Datasets: selección automática del conjunto "
                        "generado en la fase 5."
                    )

            print(
                "Plan únicamente: no conecta con la base "
                "ni ejecuta aplicaciones."
            )

            return 0

        # ---------------------------------------------------------
        # FASE 6 INDEPENDIENTE
        # ---------------------------------------------------------
        # Esta rama se ejecuta antes de cargar credenciales,
        # crear gestores de base de datos o adquirir bloqueos SQL.
        if standalone_experiment:
            announce(
                "Comprobación previa: configuración, "
                "datasets y experimento."
            )

            runner = ApplicationRunner(
                settings=settings,
                credentials=None,
                dataset_id=args.dataset_id,
            )

            runner.check(
                level=args.level,
                from_level=args.from_level,
            )

            # El comando check no crea el archivo maestro.
            if args.command == "check":
                print(
                    "Fase 6: comprobación correcta. "
                    "No se ha creado ni modificado ningún experimento."
                )
                return 0

            # El comando run ejecuta la etapa y genera su informe.
            stages = runner.stages(
                database=None,
                level=args.level,
                from_level=args.from_level,
            )

            Pipeline(
                stages,
                settings.reports_dir,
                level=args.level,
                from_level=args.from_level,
            ).run()

            return 0

        # ---------------------------------------------------------
        # EJECUCIÓN CON OPERACIONES SOBRE POSTGRESQL
        # ---------------------------------------------------------
        # Se conserva el procedimiento original para las fases
        # 1–5 y para las ejecuciones consecutivas hasta la fase 6.
        if not expected_database:
            parser.error(
                "check y run requieren --database o --expect-database."
            )

        announce(
            "Comprobación previa: configuración, aplicaciones y destino."
        )

        credentials = Credentials.load(
            settings.env_file,
            level=args.level,
            database=args.database,
            from_level=args.from_level,
        )

        database = ModelDatabase(
            credentials,
            expected_database,
        )

        bootstrap = DatabaseBootstrap(
            credentials,
            expected_database,
            settings.resources_dir,
            settings.maintenance_database,
        )

        # Las comprobaciones de PostgreSQL solo abarcan las fases 1–5.
        database_level = min(args.level, 5)

        with ExitStack() as stack:
            if args.database is not None:
                # Ambos adaptadores leen .env: usar una copia privada
                # con el mismo destino.
                temporary = stack.enter_context(
                    tempfile.TemporaryDirectory(prefix="tfm-total-")
                )

                env_file = Path(temporary) / ".env"

                descriptor = os.open(
                    env_file,
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600,
                )

                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(settings.env_file.read_bytes())

                set_key(
                    str(env_file),
                    "DB_NAME",
                    args.database,
                )

                settings = replace(
                    settings,
                    env_file=env_file,
                )

            runner = ApplicationRunner(
                settings,
                credentials,
            )

            runner.check(
                level=args.level,
                from_level=args.from_level,
            )

            if args.command == "check":
                if args.from_level == 1:
                    with bootstrap.connect_admin(
                        readonly=True
                    ) as admin:
                        bootstrap.check(admin)

                else:
                    database.check_existing(
                        args.from_level,
                        database_level,
                        resources_dir=settings.resources_dir,
                    )

                print(
                    f"Fases {args.from_level}–{args.level}: "
                    "comprobación correcta. "
                    "No se ha creado ni modificado la base."
                )

                return 0

            with bootstrap.connect_admin() as admin:
                # Bloqueo de sesión en mantenimiento: incluye
                # la creación y todas las etapas.
                if admin.execute(
                    "SELECT pg_try_advisory_lock(726021202,hashtext(%s))",
                    (expected_database,),
                ).fetchone() != (True,):
                    raise ValueError(
                        "Ya hay otra ejecución de TFM_total "
                        "para este destino."
                    )

                stages: list[Stage] = []

                if args.from_level == 1:
                    stages.append(
                        Stage(
                            "Preparar base nueva",
                            lambda: bootstrap.create(admin),
                        )
                    )

                else:
                    database.check_existing(
                        args.from_level,
                        database_level,
                        resources_dir=settings.resources_dir,
                    )

                # Incorporar las etapas solicitadas, incluida
                # la creación del experimento cuando corresponda.
                stages.extend(
                    runner.stages(
                        database,
                        level=args.level,
                        from_level=args.from_level,
                    )
                )

                Pipeline(
                    stages,
                    settings.reports_dir,
                    level=args.level,
                    from_level=args.from_level,
                ).run()

            return 0

    except KeyboardInterrupt:
        print(
            "Proceso interrumpido. "
            "Las etapas ya confirmadas no se deshacen."
        )
        return 130

    except psycopg.Error as error:
        print(
            f"Error de PostgreSQL ({type(error).__name__}); "
            "proceso detenido."
        )
        return 3

    except (
        ValueError,
        KeyError,
        OSError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as error:
        # Nunca se incluyen DSN, contraseñas ni salidas
        # completas de los subprocesos.
        print(f"No se puede completar el proceso: {error}")
        return 1

