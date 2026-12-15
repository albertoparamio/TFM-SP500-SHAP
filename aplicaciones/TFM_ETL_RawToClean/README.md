# TFM_ETL_RawToClean

Aplicación Python orientada a objetos para reproducir el paso **RAW → CLEAN** del TFM de Alberto Paramio Galisteo. Se ejecuta después de `TFM_Data_Collector`, con RAW ya cargado y CLEAN vacío. No descarga datos ni publica contenido en GitHub.

Yahoo y FRED se limitan al **21/10/2026 incluido**. WIKI conserva su universo completo hasta 2018. El proceso reutiliza el calendario histórico congelado y mantiene las claves que enlazan los datos con su procedencia RAW.

## Preparación en PyCharm

1. Abrir esta carpeta como proyecto.
2. Configurar un intérprete Python 3.12 o posterior, preferiblemente en un entorno virtual independiente.
3. Instalar el proyecto desde la terminal del proyecto:

   ```bash
   python -m pip install -r requirements-dev.lock
   python -m pip install --no-deps -e .
   ```

4. Copiar `.env.example` a `.env` y configurar **la base de reproducción**, con RAW cargado. No utilizar las credenciales de la base histórica para ejecutar el ETL.
5. Ejecutar `main.py` con los parámetros indicados a continuación, o utilizar el módulo desde la terminal.

PostgreSQL 16 es la versión de referencia. Para reproducir los cálculos se usa su aritmética `NUMERIC`; los valores WIKI no se convierten a `float` de Python.

## Ejecución por etapas

Inspección de solo lectura (también es la operación predeterminada):

```bash
python -m tfm_etl_raw_to_clean inspect --env-file .env
```

Si la nueva base aún no tiene calendario, instalar la referencia distribuida. Esta orden es independiente del ETL y rechaza sustituir datos existentes:

```bash
python -m tfm_etl_raw_to_clean init-calendar --expect-database tfm_reproduccion
```

Ensayar el proceso completo con reversión al finalizar:

```bash
python -m tfm_etl_raw_to_clean simulate --expect-database tfm_reproduccion
```

Cargar CLEAN en la base de reproducción:

```bash
python -m tfm_etl_raw_to_clean run --expect-database tfm_reproduccion
```

`simulate` realiza escrituras transaccionales únicamente en el destino de reproducción y después las revierte. No es una consulta de solo lectura. Tanto `simulate` como `run` rechazan un CLEAN con datos y bloquean la base histórica `tfm_sp500_shap`. No hay borrado automático ni opción para forzar una recarga sobre datos existentes.

## Integración con el futuro orquestador

```python
from pathlib import Path
from tfm_etl_raw_to_clean import ETLService, Settings

settings = Settings.from_env_file(Path("config/reproduccion.env"))
result = ETLService(settings).run("tfm_reproduccion", commit=True)
```

La llamada no depende de la interfaz de consola ni de PyCharm. Una única transacción comprende todas las fuentes, auditorías y comprobaciones. Cualquier error revierte el conjunto. Se utiliza un bloqueo de coordinación para impedir ejecuciones concurrentes de esta aplicación sobre la misma base. La carga RAW debe haber terminado antes de invocar este paso.

## Organización

- `config.py`: configuración explícita y límites del experimento.
- `repository.py`: acceso SQL, referencias y registro de transformaciones.
- `sources.py`: contrato abstracto `SourceETL` y clases `YahooETL`, `FredETL`, `WikiETL`.
- `service.py`: coordinación, comprobaciones y transacción.
- `cli.py`: interfaz para consola y PyCharm.
- `sql/`: reglas SQL versionadas, documentadas y distribuidas con el paquete.
- `references.json`: calendario y correspondencias de instrumentos congelados desde la auditoría.
- `tests/`: ensayos sobre bases PostgreSQL desechables.

Todas las clases, módulos y funciones contienen documentación en español y anotaciones de tipos. Los comentarios explican decisiones de cálculo y trazabilidad.

## Documentación y pruebas

Consultar [reglas del ETL](docs/reglas_etl.md) y [validación](docs/validacion.md).

```bash
python -m ruff check .
python -m mypy src
python -m pytest -q
```

Las pruebas de integración necesitan `TFM_TEST_ADMIN_DSN` apuntando a un **PostgreSQL desechable mediante un socket bajo `/tmp/`**; sin esta variable se omiten expresamente. Cada prueba crea y elimina su propia base con nombre aleatorio. Nunca toman la configuración `.env` de la aplicación.

## Reproducibilidad y permisos

La igualdad histórica depende de las mismas entradas RAW, del calendario y de las reglas. Las API de origen pueden revisar observaciones: descargar de nuevo no garantiza por sí solo obtener los mismos datos. Conservar los archivos originales, sus hashes y las versiones usadas es parte de la reproducción completa del TFM.

El usuario del ETL necesita lectura en RAW y CONTROL y permisos de creación/escritura en CLEAN. No necesita modificar RAW ni MODEL. La instalación inicial del calendario requiere permisos adicionales en CONTROL. No se incluyen credenciales, datos históricos de precios ni archivos locales de PyCharm en el repositorio.

El calendario de referencia termina el **21/10/2026 incluido** (36.454 fechas). La comprobación de cobertura exige sesiones solo para las fechas admitidas de cada fuente; las observaciones posteriores se excluyen por su límite temporal.
