# Referencia del código

Contrato operativo: carga inicial en raw. Los componentes históricos de
sustitución/restauración permanecen internos y no tienen comandos en la CLI.

Generado por `python tools/generate_code_reference.py`. No editar a mano.

Incluye módulos, clases, métodos privados, propiedades y funciones. Las firmas
sin anotaciones reflejan el código existente; el contrato se explica debajo.

## src/tfm_data_collector/__init__.py

[Código fuente](../src/tfm_data_collector/__init__.py)

Paquete de recopilación de series financieras del TFM.

La ejecución pública es ``python -m tfm_data_collector``. Importar el
paquete no inicia descargas ni conexiones. Véase README.md y docs/.

## src/tfm_data_collector/__main__.py

[Código fuente](../src/tfm_data_collector/__main__.py)

CLI de carga inicial en raw: Yahoo/FRED hasta 21/10/2026, WIKI completo hasta 2018.

No aplica migraciones, sustituye datos ni ofrece restitución. Las credenciales se
leen solo al ejecutar, nunca al importar. La validación aislada inyecta sus dobles.

### `DownloadCommand`

```python
class DownloadCommand
```

```text
Carga fuentes seleccionadas; detiene el lote ante el primer fallo.

Cada símbolo/serie se confirma por separado; WIKI completo es una transacción.
Repetir un destino ya cargado se rechaza sin modificarlo. Los destinos aún
vacíos pueden seleccionarse explícitamente tras un fallo de lote.
```

### `DownloadCommand.run`

```python
def run(self) -> None
```

```text
Valida argumentos, prepara dependencias y cierra siempre el motor.

Sin --source selecciona las fuentes activas del catálogo. No hay fechas
configurables ni restore. Salidas: 0 éxito, 2 argumentos, 1 carga fallida.
```

## src/tfm_data_collector/application/__init__.py

[Código fuente](../src/tfm_data_collector/application/__init__.py)

Casos de uso: coordinación de descargas, archivos y persistencia.

Los proveedores realizan el acceso externo; los repositorios delimitan las
transacciones. No se calculan indicadores de investigación en esta capa.

## src/tfm_data_collector/application/download_fred_service.py

[Código fuente](../src/tfm_data_collector/application/download_fred_service.py)

Descarga y archivo de instantáneas FRED completas.

Módulo conservado pendiente de integración CLI. Produce JSON; la importación
se realiza mediante FredRepository. El comando actual no invoca este servicio. Un archivo representa una consulta y todas sus páginas.

### `DownloadFredService`

```python
class DownloadFredService
```

```text
Archiva una instantánea completa sin transformar valores ni fechas.
```

### `DownloadFredService.__init__`

```python
def __init__(self, provider: FredProvider, directory: Path) -> None
```

```text
Asocia el proveedor FRED y la carpeta directory de archivos JSON.

No crea la carpeta ni hace peticiones hasta execute().
```

### `DownloadFredService.execute`

```python
def execute(self, series_id: str, start: date, end: date, as_of: date | None=None) -> Path
```

```text
Descarga una serie y devuelve la ruta de su instantánea JSON.

Args:
    series_id: identificador FRED, normalizado por el proveedor.
    start: primera fecha de observación solicitada, inclusiva.
    end: última fecha de observación solicitada, inclusiva.
    as_of: fecha de versión FRED/ALFRED; None utiliza el valor del servidor.

Returns:
    Path: JSON terminado con downloaded_at UTC; nombre con serie, fecha y UUID.

Raises:
    ValueError: solicitud inválida.
    RuntimeError: fallo de FRED o paginación incoherente.
    OSError: fallo de escritura.

Escribe primero un .part y lo renombra al terminar; limpia el .part en
finally. No inserta en PostgreSQL ni reanuda páginas FRED interrumpidas.
```

## src/tfm_data_collector/application/download_wiki_service.py

[Código fuente](../src/tfm_data_collector/application/download_wiki_service.py)

Descarga paginada WIKI con archivo previo e importación reanudable.

Cada carpeta identifica una instantánea. El bloqueo fcntl requiere Unix.
La página archivada es el punto de recuperación; el commit PostgreSQL
confirma conjuntamente su cabecera, filas y recuento.

### `write_archive`

```python
def write_archive(path, payload)
```

```text
Serializa payload a JSON UTF-8 y devuelve los bytes archivados.

Args:
    path: Path destino, cuya carpeta debe existir.
    payload: contenido serializable; NaN e infinitos no están permitidos.

Escribe un .tmp, hace flush/fsync del archivo y lo renombra a path.
El renombrado puede sustituir un destino existente; el llamante protege
la carpeta con bloqueo. No hace fsync del directorio. Propaga errores de
serialización y de E/S; un fallo puede dejar el temporal para diagnóstico.
```

### `DownloadWikiService`

```python
class DownloadWikiService
```

```text
Archiva e importa páginas. Reanuda sin repetir filas confirmadas.
```

### `DownloadWikiService.__init__`

```python
def __init__(self, provider, repository, output, delay=0.7)
```

```text
Asocia provider, repository, output y la pausa delay entre páginas.

provider expone fetch_page(cursor); repository expone start, import_page
y finish. output se convierte a Path. delay se expresa en segundos
(por defecto 0.7); no es un limitador global de peticiones.
```

### `DownloadWikiService.execute`

```python
def execute(self, resume=None)
```

```text
Inicia una instantánea o continúa la carpeta indicada en resume.

Args:
    resume: ruta con manifest.json y páginas guardadas; None crea un UUID.

Returns:
    Path: carpeta absoluta de la descarga completada.

Raises:
    ValueError: falta el manifiesto o estructura archivada inválida.
    RuntimeError: carpeta bloqueada por otro proceso o fallo de proveedor.
    OSError: fallo de archivos; SQLAlchemyError si falla persistencia.

Imprime la ruta para reanudar. Usa flock exclusivo no bloqueante durante
_run; se libera al salir incluso si hay error. No borra archivos fallidos.
```

### `DownloadWikiService._run`

```python
def _run(self, directory)
```

```text
Recorre páginas archivadas y continúa desde el último cursor disponible.

Args:
    directory: carpeta bloqueada que contiene el manifiesto WIKI/PRICES.

Returns:
    Path: la misma carpeta cuando next_cursor_id es None.

Comprueba numeración consecutiva desde cero, cursores encadenados,
columnas estables y ausencia de ciclos. Archiva cada respuesta JSON antes
de validarla; importa con SHA-256 de los bytes. Reproduce las páginas ya
importadas sin duplicarlas y marca complete al alcanzar el final.
Los errores estructurales, de red o base de datos se propagan. No valida
la continuidad temporal, unicidad ticker/fecha ni cobertura económica.
```

## src/tfm_data_collector/application/initial_load_service.py

[Código fuente](../src/tfm_data_collector/application/initial_load_service.py)

Coordina la carga inicial de las tres fuentes sin ETL ni acceso a otras capas.

### `InitialLoadService`

```python
class InitialLoadService
```

```text
Descarga primero y carga después; los temporales nunca son respaldos de raw.
```

### `InitialLoadService.__init__`

```python
def __init__(self, repository)
```

```text
Asocia el repositorio sin abrir conexiones ni descargar.
```

### `InitialLoadService.yahoo`

```python
def yahoo(self, provider)
```

```text
Solicita hasta el corte inclusivo y carga un instrumento vacío.

El proveedor acota la solicitud y el DataFrame; el repositorio vuelve a
comprobar fechas antes de insertar. El temporal se elimina al salir.
```

### `InitialLoadService.fred`

```python
def fred(self, provider, symbol)
```

```text
Carga todas las observaciones de una serie hasta el corte, sin revisiones as_of.
```

### `InitialLoadService.wiki`

```python
def wiki(self, provider)
```

```text
Descarga WIKI completo a temporales y carga todas sus páginas atómicamente.

No filtra por ticker ni recorta fechas. Una fecha posterior a 2018 indica
una respuesta fuera del contrato y cancela la carga entera. Se mantiene
una página en memoria y se eliminan los temporales al terminar o fallar.
```

## src/tfm_data_collector/application/replace_yahoo_service.py

[Código fuente](../src/tfm_data_collector/application/replace_yahoo_service.py)

Descarga completa, comparación, respaldo y sustitución Yahoo.

### `YahooDownloadResult`

```python
@dataclass(frozen=True)
class YahooDownloadResult
```

```text
Resultado confirmado; diferencia igualdad de sustitución de filas.
```

### `ReplaceYahooService`

```python
class ReplaceYahooService
```

```text
Mantiene el bloqueo durante toda la operación; no aplica calendarios ni ETL.
```

### `ReplaceYahooService.__init__`

```python
def __init__(self, provider, repository, archives, temporary_archive=None)
```

```text
Asocia proveedor, persistencia y archivos; no descarga hasta execute().
```

### `ReplaceYahooService.execute`

```python
def execute(self)
```

```text
Confirma o descarta bajo bloqueo; conserva evidencia ante cualquier fallo.
```

### `ReplaceYahooService._cleanup`

```python
@staticmethod
def _cleanup(temporary)
```

```text
Un fallo de limpieza posterior al éxito no se presenta como fallo SQL.
```

## src/tfm_data_collector/application/restore_yahoo_service.py

[Código fuente](../src/tfm_data_collector/application/restore_yahoo_service.py)

Restitución explícita de una copia Yahoo, sin contactar con la fuente.

### `YahooRestoreResult`

```python
@dataclass(frozen=True)
class YahooRestoreResult
```

```text
Filas restituidas y ruta de la primera copia diaria conservada.
```

### `RestoreYahooService`

```python
class RestoreYahooService
```

```text
Asegura una copia diaria antes de recuperar el instrumento.
```

### `RestoreYahooService.__init__`

```python
def __init__(self, repository, archives)
```

```text
Asocia repositorio y archivo histórico sin abrir conexiones.
```

### `RestoreYahooService.execute`

```python
def execute(self, symbol: str, backup: Path) -> YahooRestoreResult
```

```text
Valida antes de escribir; no elimina el archivo seleccionado ni el respaldo.
```

## src/tfm_data_collector/download_arguments.py

[Código fuente](../src/tfm_data_collector/download_arguments.py)

Argumentos de download y restore; sin red ni PostgreSQL.

Las tres fuentes están integradas en la carga inicial. Yahoo y FRED sin símbolos
utilizan su catálogo activo; WIKI siempre se carga completo.

### `_symbol`

```python
def _symbol(value: str) -> str
```

```text
Normaliza identificadores; rechaza entradas vacías o con espacios internos.
```

### `parse_download_args`

```python
def parse_download_args(argv: list[str]) -> argparse.Namespace
```

```text
Acepta únicamente --source y --symbols, además de la ayuda estándar.

source=None significa todas las fuentes; symbols=None, todo el catálogo
de la fuente. Los símbolos repetidos se solicitan una sola vez, en orden.
WIKI siempre se descarga completo. No decide fechas ni consulta el catálogo.
```

### `parse_restore_args`

```python
def parse_restore_args(argv: list[str]) -> argparse.Namespace
```

```text
Exige una copia concreta y un símbolo Yahoo; no permite restituciones masivas.
```

## src/tfm_data_collector/download_catalog.py

[Código fuente](../src/tfm_data_collector/download_catalog.py)

Carga estricta del catálogo del estudio, sin red ni acceso a PostgreSQL.

El catálogo empaquetado es el predeterminado. Una ruta explícita lo sustituye
por completo; no se mezclan entradas silenciosamente. No almacena credenciales.
La CLI usa las entradas activas de las tres fuentes para la carga inicial.

### `CatalogError`

```python
class CatalogError(ValueError)
```

```text
El catálogo no satisface el contrato de configuración.
```

### `_object`

```python
def _object(value: object, keys: set[str], location: str) -> dict
```

```text
Exige claves exactas para detectar erratas y opciones no implementadas.
```

### `_enabled`

```python
def _enabled(value: object, location: str) -> None
```

```text
Exige una bandera booleana explícita, sin convertir números o textos.
```

### `_unique_pairs`

```python
def _unique_pairs(pairs: list[tuple[str, object]]) -> dict
```

```text
Evita que JSON oculte claves duplicadas mediante su último valor.
```

### `validate_catalog`

```python
def validate_catalog(catalog: object) -> dict
```

```text
Valida fuentes, símbolos, activación y zona de la fecha corriente.

No consulta calendarios ni el ETL. La versión 2 no contiene modalidades:
Yahoo/FRED usan el corte fijo; WIKI conserva su universo completo. Las versiones antiguas
se rechazan para evitar interpretar silenciosamente políticas obsoletas.
```

### `load_catalog`

```python
def load_catalog(path: Path | None=None) -> dict
```

```text
Lee JSON UTF-8 empaquetado o una sustitución completa por ruta explícita.

Raises:
    CatalogError: estructura o JSON inválidos.
    OSError: archivo externo ausente o no legible.
```

## src/tfm_data_collector/infrastructure/__init__.py

[Código fuente](../src/tfm_data_collector/infrastructure/__init__.py)

Adaptadores de Yahoo, FRED, Nasdaq, PostgreSQL y almacenamiento local.

Incluye calendarios operativos y archivos originales. Las credenciales
proceden de .env y no deben incluirse en código, documentos ni Git.

## src/tfm_data_collector/infrastructure/database.py

[Código fuente](../src/tfm_data_collector/infrastructure/database.py)

Construcción y ciclo de vida del motor SQLAlchemy para PostgreSQL.

Lee .env sin interpolación; crea la URL sin concatenar contraseñas.
La conexión efectiva se abre cuando un consumidor utiliza el motor.

### `Database`

```python
class Database
```

```text
Gestiona la conexión del proyecto con PostgreSQL.
```

### `Database.__init__`

```python
def __init__(self, env_path: Path) -> None
```

```text
Prepara el motor con las variables DB_* del archivo env_path.

Args:
    env_path: Path al .env; DB_HOST, DB_PORT, DB_NAME, DB_USER y
        DB_PASSWORD son obligatorias. No se interpola el contenido.

Raises:
    FileNotFoundError: falta el archivo.
    ValueError: falta configuración o el puerto no es entero.

El motor usa pool_pre_ping y timeout de conexión de 10 segundos. No crea
la base de datos, roles ni tablas; la conexión se establece bajo demanda.
```

### `Database.engine`

```python
@property
def engine(self) -> Engine
```

```text
Devuelve el Engine compartido por los repositorios.

El llamante no recibe una conexión abierta ni una transacción. La propiedad
no comprueba por sí sola que PostgreSQL esté accesible.
```

### `Database.check_connection`

```python
def check_connection(self) -> dict[str, str]
```

```text
Abre una conexión y devuelve database_name y username efectivos.

Returns:
    dict[str, str]: nombres obtenidos del servidor.

Raises:
    SQLAlchemyError: conexión o consulta fallida.

No modifica datos. No devuelve contraseña ni URL de conexión.
```

### `Database.close`

```python
def close(self) -> None
```

```text
Libera las conexiones del pool mediante Engine.dispose().

Returns:
    None. No elimina la base ni los archivos y no confirma transacciones
    abiertas de otros consumidores.
```

## src/tfm_data_collector/infrastructure/fred_archive.py

[Código fuente](../src/tfm_data_collector/infrastructure/fred_archive.py)

Primera copia diaria FRED en ZIP, verificada y sin sobrescritura.

### `normalize`

```python
def normalize(value)
```

```text
Convierte fechas SQL a ISO reversible; conserva valores originales y JSON.
```

### `canonical`

```python
def canonical(value)
```

```text
Serializa para verificar la copia íntegra, sin calcular hashes.
```

### `sync_directory`

```python
def sync_directory(path)
```

```text
Confirma la publicación del nombre de archivo en el directorio Linux.
```

### `FredHistoricalArchive`

```python
class FredHistoricalArchive
```

```text
Conserva SERIE/SERIE_YYMMDD.zip, fecha local; reutiliza la primera del día.
```

### `FredHistoricalArchive.__init__`

```python
def __init__(self, directory=None)
```

```text
Selecciona el directorio sin crear archivos ni abrir conexiones.
```

### `FredHistoricalArchive.save`

```python
def save(self, snapshot)
```

```text
Valida raw, escribe/relee un parcial y publica sin sobrescribir otra copia.
```

### `FredHistoricalArchive.read`

```python
@staticmethod
def read(path)
```

```text
Verifica formato, CRC, identidad, filas y coherencia del ZIP; no extrae archivos.
```

### `FredHistoricalArchive.verify_daily`

```python
def verify_daily(self, path, symbol)
```

```text
Verifica que la primera copia diaria sea legible y de la serie solicitada.
```

## src/tfm_data_collector/infrastructure/fred_provider.py

[Código fuente](../src/tfm_data_collector/infrastructure/fred_provider.py)

Cliente HTTP FRED API v1: metadatos y observaciones paginadas.

Conserva valores como texto y no convierte el marcador de ausencia punto.
Sin as_of deja que FRED seleccione su fecha de consulta, evitando depender
del cambio de día en la zona horaria local.

### `FredProvider`

```python
class FredProvider
```

```text
Obtiene metadatos y observaciones originales mediante FRED API v1.
```

### `FredProvider.__init__`

```python
def __init__(self, api_key: str) -> None
```

```text
Valida y conserva api_key sin espacios exteriores.

Raises:
    ValueError: clave vacía. No comprueba autenticación contra la red.
```

### `FredProvider._request`

```python
def _request(self, endpoint: str, params: dict) -> dict
```

```text
Solicita endpoint de FRED con params y formato JSON.

Returns:
    dict: respuesta original del servidor.

Añade la clave solo a la petición, con timeout de 30 segundos. Ante error
HTTP intenta leer hasta 16 KiB de detalle, oculta clave/URLs y limita el
mensaje a 600 caracteres. RuntimeError representa los errores controlados
de HTTP, conexión, JSON o respuesta de error. No implementa reintentos.
```

### `FredProvider.fetch`

```python
def fetch(self, series_id: str, start: date, end: date, as_of: date | None=None) -> dict
```

```text
Obtiene metadatos y todas las páginas de observaciones de una serie.

Args:
    series_id: código alfanumérico con guion bajo, normalizado a mayúsculas.
    start: fecha de observación inicial inclusiva.
    end: fecha de observación final inclusiva; debe ser >= start.
    as_of: versión histórica opcional; se envía como ambos realtime_*.

Returns:
    dict: source, series_id, request sin clave, metadata, pages y recuento.

Raises:
    ValueError: identificador, intervalo o as_of futuro inválidos.
    RuntimeError: fallo externo, metadatos ausentes o paginación inconsistente.

Pide unidades originales (lin), orden ascendente y hasta 100.000 filas por
página. Mantiene todas las páginas en memoria. No descarga todas las
revisiones históricas al omitir as_of y no transforma valores ausentes.
```

### `FredProvider.fetch_initial`

```python
def fetch_initial(self, series_id: str, cutoff: date) -> dict
```

```text
Obtiene la serie desde su primera observación hasta cutoff incluido.

Usa observation_start de los metadatos para evitar una fecha inicial
arbitraria. Rechaza una respuesta fuera del intervalo solicitado; no
oculta páginas incoherentes mediante recortes. No pide una versión as_of.
```

## src/tfm_data_collector/infrastructure/fred_repository.py

[Código fuente](../src/tfm_data_collector/infrastructure/fred_repository.py)

Versión vigente FRED: sustitución y restitución transaccionales, sin ETL ni hash.

### `FredRepository`

```python
class FredRepository
```

```text
Mantiene una versión por serie y conserva todos los valores originales.
```

### `FredRepository.__init__`

```python
def __init__(self, engine)
```

```text
Define las tres tablas FRED en memoria usando engine.

La definición SQLAlchemy no crea objetos. Usa el
esquema raw y claves de instantánea descritas en docs/BASE_DE_DATOS.md.
```

### `FredRepository.symbol`

```python
@staticmethod
def symbol(value)
```

```text
Normaliza una serie y evita nombres de archivo o identificadores inválidos.
```

### `FredRepository.require_schema`

```python
def require_schema(self)
```

```text
Exige las tablas migradas y unicidad por serie; nunca aplica migraciones.
```

### `FredRepository.read_archive`

```python
@staticmethod
def read_archive(path)
```

```text
Valida el temporal completo y prepara fechas SQL, sin alterar valores.

Devuelve payload, instante de recepción y filas. Conserva '.' y JSON
original; rechaza archivos vacíos, otra serie o recuentos incoherentes.
```

### `FredRepository.prepare_payload`

```python
@staticmethod
def prepare_payload(payload)
```

```text
Comprueba identidad y completitud del transporte, no calidad financiera.
```

### `FredRepository.locked`

```python
@contextmanager
def locked(self, symbol)
```

```text
Bloqueo cooperativo FRED por serie durante respaldo y escritura.
```

### `FredRepository.read_current`

```python
def read_current(self, connection, symbol)
```

```text
Lee estado SQL normalizado para archivo y comparación exacta de concurrencia.
```

### `FredRepository.read`

```python
def read(self, connection, symbol)
```

```text
Obtiene una instantánea SQL consistente sin modificar tablas.
```

### `FredRepository.prepare_snapshot`

```python
@staticmethod
def prepare_snapshot(snapshot, symbol)
```

```text
Valida respaldo SQL y reconstruye observaciones tipadas para restituir.
```

### `FredRepository.import_file`

```python
def import_file(self, path: Path, archives=None, expected_symbol=None) -> int
```

```text
Sustituye siempre una serie completa; rechaza menos filas y respalda el día.

No borra el JSON de entrada. Devuelve total de observaciones guardadas,
incluso si el archivo coincide con la versión anterior.
```

### `FredRepository.restore`

```python
def restore(self, symbol, path, archives=None)
```

```text
Restituye una copia explícita, admite menos filas y devuelve filas/copia diaria.
```

### `FredRepository.write`

```python
def write(self, connection, symbol, values, rows, previous, backup, archives)
```

```text
Revalida bajo bloqueo SQL y confirma filas/metadatos en una sola transacción.
```

## src/tfm_data_collector/infrastructure/initial_load_repository.py

[Código fuente](../src/tfm_data_collector/infrastructure/initial_load_repository.py)

Inserción inicial en raw; sin UPDATE, DELETE, migraciones ni restituciones.

### `InitialLoadRepository`

```python
class InitialLoadRepository
```

```text
Carga un instrumento, una serie o WIKI completo en una transacción.

Refleja tablas existentes. Admite las columnas opcionales de las migraciones
anteriores, pero no las necesita ni aplica. Los bloqueos de tablas cierran
la carrera entre comprobar ausencia e insertar, incluso entre procesos.
```

### `InitialLoadRepository.__init__`

```python
def __init__(self, engine)
```

```text
Asocia el motor sin conectar ni crear objetos SQL.
```

### `InitialLoadRepository.require_schema`

```python
def require_schema(self, source)
```

```text
Exige las tablas de la fuente; el instalador vacío es explícito.
```

### `InitialLoadRepository._tables`

```python
def _tables(self, connection, source)
```

```text
Refleja únicamente las tablas de la fuente con sus tipos reales.
```

### `InitialLoadRepository._assert_empty`

```python
@staticmethod
def _assert_empty(connection, tables, source, symbol=None)
```

```text
Rechaza un destino existente sin actualizarlo ni borrarlo.
```

### `InitialLoadRepository.assert_empty`

```python
def assert_empty(self, source, symbol=None)
```

```text
Comprueba el destino antes de descargar; se repite bajo bloqueo al cargar.
```

### `InitialLoadRepository._transaction`

```python
@contextmanager
def _transaction(self, source, symbol=None)
```

```text
Bloquea escritura y confirma solo al terminar todas las comprobaciones.
```

### `InitialLoadRepository._insert`

```python
@staticmethod
def _insert(connection, table, rows)
```

```text
Inserta por bloques acotados, sin confirmar parcialmente.
```

### `InitialLoadRepository._verify`

```python
@staticmethod
def _verify(connection, table, field, predicate, expected, *, wiki=False)
```

```text
Comprueba recuento y fecha máxima persistidos antes del commit.
```

### `InitialLoadRepository.load_yahoo`

```python
def load_yahoo(self, symbol, frame, metadata, received)
```

```text
Inserta precios y metadatos de un símbolo nuevo; rechaza fechas posteriores.
```

### `InitialLoadRepository.load_fred`

```python
def load_fred(self, payload)
```

```text
Inserta una serie completa hasta el corte; conserva texto, '.' y JSON.
```

### `InitialLoadRepository.load_wiki`

```python
def load_wiki(self, manifest, pages)
```

```text
Inserta todas las páginas como una única carga; cualquier fallo revierte todo.

pages es un iterable de sobres JSON ya descargados. Se verifica la cadena
completa de cursores, columnas estables y fechas hasta 2018 sin recortar.
No exige una fecha final exacta ni altera valores originales.
```

## src/tfm_data_collector/infrastructure/wiki_provider.py

[Código fuente](../src/tfm_data_collector/infrastructure/wiki_provider.py)

Cliente de páginas Nasdaq Data Link WIKI/PRICES y validación estructural.

Páginas de hasta 10.000 filas. Reintenta errores de transporte tres veces
con esperas de 2 y 4 segundos; los errores HTTP y JSON no se reintentan.
No transforma valores ni comprueba la pertenencia histórica a un índice.

### `WikiProvider`

```python
class WikiProvider
```

```text
Consulta WIKI/PRICES sin exponer credenciales en los errores.
```

### `WikiProvider.__init__`

```python
def __init__(self, api_key: str)
```

```text
Conserva api_key sin espacios; rechaza clave vacía con ValueError.

No realiza una petición de autenticación durante la construcción.
```

### `WikiProvider.fetch_page`

```python
def fetch_page(self, cursor=None)
```

```text
Solicita una página de WIKI/PRICES con el cursor indicado.

Args:
    cursor: token de continuación; None pide la primera página sin filtros.

Returns:
    dict: JSON recibido, todavía sin validación de estructura.

Pide 10.000 filas y timeout de 60 segundos. Repite la misma petición hasta
tres intentos si falla el transporte, incluidas lecturas HTTP incompletas,
con pausas de 2 y 4 segundos. Los HTTPError (incluido 429) y errores JSON
producen RuntimeError sin reintento. No incluye claves ni URL en errores.
```

### `validate_page`

```python
def validate_page(payload)
```

```text
Comprueba la estructura de una respuesta WIKI sin limpiar sus valores.

Args:
    payload: JSON con datatable.columns, datatable.data y meta.next_cursor_id.

Returns:
    tuple: nombres de columnas, filas originales y siguiente cursor o None.

Exige columnas únicas, ticker y date, longitud coherente de filas,
ticker no vacío y fechas ISO. Un cursor de continuación requiere filas.
Propaga KeyError, TypeError o ValueError ante estructura inválida.
No valida OHLC, unicidad ticker/fecha ni calendario bursátil.
```

## src/tfm_data_collector/infrastructure/wiki_repository.py

[Código fuente](../src/tfm_data_collector/infrastructure/wiki_repository.py)

Persistencia de instantáneas WIKI en tres tablas PostgreSQL.

Identifica filas por descarga/página/posición, no por ticker/fecha.
La idempotencia evita reimportar una página, pero no deduplica registros
repetidos por el proveedor ni instantáneas independientes.

### `WikiRepository`

```python
class WikiRepository
```

```text
Instantáneas separadas; cada página se importa en una transacción.
```

### `WikiRepository.__init__`

```python
def __init__(self, engine, schema='raw')
```

```text
Define las tablas WIKI para engine en schema (raw por defecto).

schema puede ser un esquema aislado de pruebas. No crea el esquema ni las
tablas durante la construcción. Los JSONB conservan los campos originales.
```

### `WikiRepository.create_tables`

```python
def create_tables(self)
```

```text
Crea las tablas WIKI ausentes; el esquema debe existir previamente.

No migra tablas existentes. Propaga errores SQLAlchemy de DDL o permisos.
```

### `WikiRepository.start`

```python
def start(self, manifest, directory)
```

```text
Registra manifest y directory si la descarga no estaba registrada.

manifest aporta download_id y started_at; directory es la ruta del archivo.
Inicializa complete=False y row_count=0. Conflictos de clave no actualizan
el registro existente. Confirma una transacción independiente.
```

### `WikiRepository.import_page`

```python
def import_page(self, run_id, number, envelope, digest)
```

```text
Importa una página de forma atómica y devuelve el número de filas nuevas.

Args:
    run_id: descarga previamente registrada.
    number: número de página desde cero.
    envelope: received_at con zona, request_cursor y response original.
    digest: SHA-256 de los bytes archivados, calculado por el servicio.

Comprueba estructura y recepción, inserta cabecera y filas en bloques de
1.000 y aumenta row_count en una sola transacción. Si ya existe la página,
exige la misma huella y devuelve 0; una huella distinta genera ValueError.
SQLAlchemyError revierte cabecera, filas y recuento conjuntamente.
No recalcula digest ni deduplica ticker/fecha entre páginas.
```

### `WikiRepository.finish`

```python
def finish(self, run_id)
```

```text
Marca complete=True para run_id en una transacción independiente.

El servicio debe haber comprobado el fin de paginación. Este método no
verifica por sí solo la integridad del archivo ni la cobertura del mercado.
```

## src/tfm_data_collector/infrastructure/yahoo_replacement_repository.py

[Código fuente](../src/tfm_data_collector/infrastructure/yahoo_replacement_repository.py)

Persistencia completa Yahoo: copia comprobada y sustitución atómica por símbolo.

### `YahooReplacementRepository`

```python
class YahooReplacementRepository(YahooSnapshotRepository)
```

```text
Usa la conexión del bloqueo durante lectura, sustitución y commit.

Requiere migraciones 002 y 003. Las columnas antiguas son una proyección compatible;
source_payload conserva todos los campos originales. Nunca migra por sí solo.
```

### `YahooReplacementRepository._normalize_value`

```python
@staticmethod
def _normalize_value(value: object, is_volume: bool) -> int | float | None
```

```text
Convierte value al tipo SQL esperado según is_volume.

Returns:
    None si pandas lo considera ausente; int para volumen integral;
    float para el resto. Conserva ceros.

Raises:
    ValueError: volumen fraccionario o conversión numérica imposible.
    TypeError: valor incompatible con la conversión.

No verifica rangos OHLC, volumen negativo ni todas las formas de infinito.
```

### `YahooReplacementRepository.require_schema`

```python
def require_schema(self)
```

```text
Comprueba el contrato mínimo antes de contactar con Yahoo.
```

### `YahooReplacementRepository.read_current`

```python
def read_current(self, connection, symbol)
```

```text
Incluye la versión activa en la copia y valida las filas completas.
```

### `YahooReplacementRepository.projected_values`

```python
@staticmethod
def projected_values(record)
```

```text
Representación SQL compatible; el payload conserva además tipos y extras.
```

### `YahooReplacementRepository.frame_from_snapshot`

```python
@classmethod
def frame_from_snapshot(cls, state)
```

```text
Reconstruye todas las filas y verifica manifiesto y proyección SQL.
```

### `YahooReplacementRepository.build_rows`

```python
@classmethod
def build_rows(cls, instrument_id, frame, received_at)
```

```text
Codifica sin filtrar; rechaza fechas incompatibles con la clave SQL diaria.
```

### `YahooReplacementRepository.replace`

```python
def replace(self, connection, symbol, temporary, previous, backup, archives, metadata)
```

```text
Relee y verifica antes del commit; cualquier error revierte todas las filas.

El llamador mantiene el advisory lock. Se bloquean escrituras SQL durante
esta transacción y se compara nuevamente raw con la lectura previa. No
borra archivos si ocurre un fallo, incluido un resultado de commit incierto.
```

### `YahooReplacementRepository.prepare_restore`

```python
@classmethod
def prepare_restore(cls, snapshot, current, symbol)
```

```text
Valida una copia para el mismo instrumento y adapta solo campos añadidos.

Requiere el instrumento existente con el mismo identificador. No remapea
claves ni inventa campos ausentes de copias antiguas salvo los dos campos
nullable añadidos por 002. Ignora content_hash retirado por 003.
```

### `YahooReplacementRepository.restore`

```python
def restore(self, connection, symbol, desired, previous, backup, archives)
```

```text
Restituye filas y metadatos bajo bloqueo; verifica antes del commit.

Puede recuperar menos filas. La copia diaria y la copia elegida se
conservan tanto en éxito como en fallo. No realiza descargas ni ETL.
```

## src/tfm_data_collector/infrastructure/yahoo_snapshot.py

[Código fuente](../src/tfm_data_collector/infrastructure/yahoo_snapshot.py)

Comparación por cantidad y última fecha; copias de raw; no sustituye registros ni aplica ETL.

### `pack`

```python
def pack(value)
```

```text
Representación reversible de valores PostgreSQL, incluidos metadatos JSON.
```

### `unpack`

```python
def unpack(value)
```

```text
Lee tipos explícitos del respaldo; no usa pickle ni ejecuta código.
```

### `sync_directory`

```python
def sync_directory(directory: Path)
```

```text
Hace durable la publicación del nombre del archivo en Linux.
```

### `YahooHistoricalArchive`

```python
class YahooHistoricalArchive
```

```text
Primera copia diaria de raw por instrumento, sin sobrescritura.
```

### `YahooHistoricalArchive.__init__`

```python
def __init__(self, directory: Path | None=None)
```

```text
Selecciona el directorio de copias; no lo crea hasta guardar.
```

### `YahooHistoricalArchive.save`

```python
def save(self, snapshot: dict) -> Path
```

```text
Conserva la primera copia del día local: TICKER/TICKER_YYMMDD.zip.

Si existe, verifica su integridad e identidad y la reutiliza. Puede no
contener el estado inmediatamente anterior a esta operación.
```

### `YahooHistoricalArchive.verify_daily`

```python
def verify_daily(self, path: Path, snapshot: dict) -> None
```

```text
Comprueba integridad e identidad de la copia diaria, no igualdad de valores.
```

### `YahooHistoricalArchive.read`

```python
@staticmethod
def read(path: Path) -> dict
```

```text
Verifica CRC, formato y recuento y devuelve el estado recuperable.
```

### `YahooSnapshotRepository`

```python
class YahooSnapshotRepository
```

```text
Bloqueo cooperativo por símbolo y lectura consistente de la tabla vigente.

No realiza migraciones. YahooReplacementRepository amplía la lectura al
almacenamiento completo. La conexión de bloqueo debe permanecer abierta durante la operación.
```

### `YahooSnapshotRepository.__init__`

```python
def __init__(self, engine)
```

```text
Conserva el motor; la conexión se abre al leer o bloquear.
```

### `YahooSnapshotRepository.locked`

```python
@contextmanager
def locked(self, symbol: str)
```

```text
Falla inmediatamente si otra operación usa el símbolo; libera al salir.

El bloqueo de sesión no evita escrituras de administradores ni del CLI
externo que no participe en este protocolo. Una conexión cuya
liberación falla se invalida para no devolver bloqueos al pool.
```

### `YahooSnapshotRepository.read`

```python
def read(self, connection, symbol: str) -> dict | None
```

```text
Lee instrumento, esquema y todas sus filas en una sola instantánea SQL.

Conserva todas las columnas existentes, incluso downloaded_at. No inventa
campos, tipos pandas o zonas del índice que el esquema antiguo no guarda.
Devuelve None si el instrumento no existe. No altera ninguna tabla.
```

### `YahooSnapshotRepository.read_current`

```python
def read_current(self, connection, symbol: str) -> dict | None
```

```text
Lee dentro de la transacción ya controlada por el llamador.
```

### `YahooPreparation`

```python
@dataclass(frozen=True)
class YahooPreparation
```

```text
Resultado bajo bloqueo; no significa que se haya escrito en raw.
```

### `compare_and_backup`

```python
def compare_and_backup(symbol, temporary, snapshot, archives)
```

```text
Decide exclusivamente por cantidad de filas y última fecha local.

Igual cantidad y última fecha se consideran sin cambios aunque difieran
precios u otros campos. Menos filas se rechaza. No redondea ni filtra datos.
El llamador mantiene el bloqueo durante toda la operación.
```

## src/tfm_data_collector/infrastructure/yahoo_temporary_archive.py

[Código fuente](../src/tfm_data_collector/infrastructure/yahoo_temporary_archive.py)

Temporales Yahoo verificables, sin pickle ni acceso a PostgreSQL.

Formato v1: ZIP con manifest.json y data.json. Los valores llevan etiquetas
de tipo: enteros decimales y flotantes hexadecimales evitan redondeos. No es
un archivo de restitución histórica: este ZIP representa la descarga temporal.

### `_encode`

```python
def _encode(value)
```

```text
Codifica escalares sin descartar nulos, infinitos ni precisión.
```

### `_decode`

```python
def _decode(value)
```

```text
Recupera únicamente tipos explícitos; nunca ejecuta código del archivo.
```

### `_json`

```python
def _json(value)
```

```text
Serializa UTF-8 determinista, sin números JSON no estándar.
```

### `YahooTemporaryArchive`

```python
class YahooTemporaryArchive
```

```text
Escribe y relee cada descarga en un directorio de operación exclusivo.
```

### `YahooTemporaryArchive.__init__`

```python
def __init__(self, directory: Path | None=None)
```

```text
Selecciona data/yahoo/temporales o una ruta explícita para pruebas.
```

### `YahooTemporaryArchive.save`

```python
def save(self, symbol: str, history: pd.DataFrame, request: dict) -> Path
```

```text
Publica download.zip solo después de verificar su lectura exacta.

Las filas no se ordenan, eliminan ni filtran. Se requieren etiquetas de
columna únicas de texto y un índice temporal válido con zona. Tipos no
soportados provocan error explícito. Un fallo de E/S puede dejar .partial;
no se borra evidencia ni se anuncia como una descarga verificada.
```

### `YahooTemporaryArchive.read`

```python
@staticmethod
def read(path: Path) -> tuple[dict, pd.DataFrame]
```

```text
Comprueba CRC, estructura y recuento y reconstruye los datos.

Los manifiestos antiguos siguen siendo legibles; su hash ya no se usa.
```

### `YahooTemporaryArchive.decode`

```python
@staticmethod
def decode(manifest: dict, data: bytes) -> pd.DataFrame
```

```text
Reconstruye y verifica el mismo contenido desde archivo o PostgreSQL.
```

## src/tfm_data_collector/infrastructure/yfinance_instrument_provider.py

[Código fuente](../src/tfm_data_collector/infrastructure/yfinance_instrument_provider.py)

Descarga el histórico diario completo Yahoo a ZIP, sin calendario ni ETL.

Conserva todas las columnas recibidas de yfinance y su precisión original.
No implementa descargas incrementales ni archivo pickle.

### `YFinanceInstrumentProvider`

```python
class YFinanceInstrumentProvider
```

```text
Obtiene metadatos e históricos tal como los devuelve Yahoo.
```

### `YFinanceInstrumentProvider.__init__`

```python
def __init__(self, symbol: str) -> None
```

```text
Normaliza el símbolo y crea Ticker sin descargar el histórico.
```

### `YFinanceInstrumentProvider.symbol`

```python
@property
def symbol(self) -> str
```

```text
Devuelve el símbolo normalizado empleado por el proveedor.
```

### `YFinanceInstrumentProvider.fetch_metadata`

```python
def fetch_metadata(self) -> dict[str, Any]
```

```text
Consulta get_info() y devuelve el diccionario original Yahoo.

ValueError si no hay metadatos; los errores externos se propagan. No
archiva este diccionario aquí: lo guarda YahooReplacementRepository al sustituir.
```

### `YFinanceInstrumentProvider.download_to_temporary`

```python
def download_to_temporary(self, archive: YahooTemporaryArchive | None=None, *, cutoff: date | None=None) -> Path
```

```text
Descarga el histórico diario y devuelve un ZIP temporal verificado.

cutoff limita la fecha local de cotización de forma inclusiva. Se pide
end al día siguiente (exclusivo en yfinance) y se comprueba la respuesta.
None conserva el contrato histórico de los componentes anteriores.

No consulta metadatos ni PostgreSQL y no utiliza la última fecha guardada.
Conserva todas las columnas del DataFrame entregado por yfinance, sin
seleccionar instrumentos por tipo ni aplicar calendarios. Desactiva los
ajustes, reparaciones y redondeos opcionales de la biblioteca. No es una
copia del cuerpo HTTP bruto de Yahoo. Una respuesta vacía o un error
remoto no se publica como descarga válida. La comprobación contra raw
y la sustitución pertenecen a ReplaceYahooService.
```

## src/tfm_data_collector/load_policy.py

[Código fuente](../src/tfm_data_collector/load_policy.py)

Contrato temporal de la carga inicial; fechas de observación, no de recepción.

### `validate_dates`

```python
def validate_dates(dates, *, wiki=False)
```

```text
Rechaza fechas ausentes o fuera del contrato; no transforma valores.

Yahoo/FRED admiten el 21/10/2026 incluido. WIKI conserva íntegramente su
universo histórico y rechaza una respuesta inesperada posterior a 2018.
No exige observaciones en el último día ni rellena huecos de calendario.
```

