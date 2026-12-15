# Operación del cargador inicial

## Configuración

`.env` del directorio de ejecución: DB_HOST, DB_PORT, DB_NAME, DB_USER y DB_PASSWORD.
La lectura no interpola variables; SQLAlchemy construye la URL sin concatenar claves.
FRED necesita FRED_API_KEY y WIKI NASDAQ_DATA_LINK_API_KEY. Se validan las claves del
lote seleccionado antes de iniciar cargas. El timeout de conexión es 10 segundos.

## Destinos vacíos

No se necesita ningún dato previo. Sí deben existir las tablas y sus claves.
`sql/001_initial_raw.sql` instala explícitamente ocho tablas en una base nueva sin
`raw`; se niega a operar si ese esquema existe. No es una migración ni se ejecuta
automáticamente. Las migraciones históricas 002/003/004 no son necesarias.

Yahoo rechaza un ticker existente; FRED rechaza una serie existente; WIKI exige
las tres tablas de su universo vacías. No se limpian destinos ni se sobrescriben.
El control se repite bajo bloqueo durante la transacción para evitar carreras.

## Temporales y trazabilidad

Yahoo utiliza un ZIP temporal verificado; WIKI archivos JSON temporales por página.
Se eliminan al terminar o fallar. FRED conserva su payload en memoria hasta insertar.
No se escriben copias diarias, históricos ni archivos de recuperación del SQL previo.

Los metadatos originales se guardan en JSONB. FRED registra `source_file` como
`initial-load:memory`; WIKI registra `archive_directory` como
`initial-load:no-local-archive`. Son marcadores explícitos, no rutas recuperables.
Los hashes FRED/WIKI identifican contenido serializado; no activan sustituciones.

## Fallos

Cada instrumento Yahoo o serie FRED es atómico. WIKI completo se inserta después de
terminar la descarga y se confirma en una sola transacción. Esto requiere espacio
temporal y capacidad de PostgreSQL para el volumen completo; la prueba con datos
simulados no es una medición del volumen real de WIKI.

Un fallo de inserción o confirmación revierte la unidad actual. Una desconexión que
haga incierto el resultado del commit requiere inspeccionar el destino antes de
reintentar. No repetir automáticamente ni borrar para «desbloquear» la carga.
Los símbolos anteriores del lote ya confirmados permanecen.

## Auditoría

No ejecutar contra la base real. La validación utiliza `tools/run_tests_isolated.py`,
un PostgreSQL 16 privado desechable y respuestas de fuente simuladas. No se aplican
migraciones ni se consulta la conexión real durante esta validación.
