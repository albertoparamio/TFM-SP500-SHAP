# Arquitectura vigente: carga inicial

`DownloadCommand` → argumentos y catálogo → `InitialLoadService` → proveedores
Yahoo/FRED/WIKI → `InitialLoadRepository` → ocho tablas del esquema `raw`.
`Database` construye la conexión bajo demanda. Importar módulos no descarga ni conecta.
`load_policy.py` define el límite inclusivo Yahoo/FRED y el último año WIKI.

## Responsabilidades

- CLI: selección del catálogo, claves, comprobación previa del lote y mensajes.
- Servicio: petición acotada Yahoo/FRED; descarga completa paginada WIKI y temporales.
- Proveedores: acceso a la fuente y validación de su respuesta; sin escrituras SQL.
- Repositorio: rechazo de destinos existentes, validación final de fechas, inserciones
  por bloques, comprobación de recuentos/fecha máxima y confirmación transaccional.
- PostgreSQL: claves y relaciones. No se toca `clean`, `control`, `model` ni calendarios.

No hay UPDATE, DELETE ni upsert en el cargador inicial. Cada unidad bloquea las
tablas de su fuente durante la inserción y vuelve a comprobar que el destino está
vacío. El bloqueo serializa escritores de esas tablas; no se mantiene durante la
descarga externa. Timeout de adquisición de bloqueo: 10 segundos.

## Fechas y contenido

Yahoo solicita `period=max`, `interval=1d`, `end=2026-10-22` exclusivo y elimina
cualquier fila posterior al 21/10/2026 que todavía entregue el proveedor. Se usa la
fecha local del índice, sin convertir primero a UTC. El repositorio también rechaza
fechas fuera del contrato. No se añade ni exige una observación en la fecha límite.

FRED obtiene su fecha inicial de los metadatos de la serie y solicita todas las
páginas hasta `observation_end=2026-10-21`. Una respuesta fuera del intervalo se
rechaza entera. Se conservan valores textuales, incluido `.`. No se pide `as_of`.

WIKI no recibe filtro de fecha o ticker. Se descargan todas sus páginas, se verifican
columnas, cursores y fechas, y se cargan en una única transacción. Una fecha posterior
a 2018 es una respuesta inesperada que cancela la carga, no una fila que se elimina.
Se utiliza disco temporal para evitar mantener el universo completo en memoria.
Una página de datos se inserta en bloques de 1.000 filas.

## Compatibilidad interna

Los servicios `ReplaceYahooService`, `RestoreYahooService`, `DownloadFredService`
y `DownloadWikiService` y sus repositorios históricos permanecen como componentes
internos de regresión; la CLI no los ejecuta. El nuevo repositorio reutiliza únicamente
la preparación de filas Yahoo y la validación del payload FRED, que no escriben.
No se presentan los comandos o migraciones antiguos como requisitos de esta carga.

La carga inicial no conserva copias diarias ni crea `raw.yahoo_series`. Si ya existen
las columnas Yahoo `source_payload/source_position`, las rellena. Puede cargar FRED
con su esquema original o el esquema 004, sin modificar ninguno de ellos.
