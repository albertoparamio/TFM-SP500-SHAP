# Contrato de carga en raw

Contrato del código vigente a 12/12/2026. El cargador solo inserta en estas tablas;
no escribe en `clean`, `control` ni `model`, y no cambia estructuras o calendarios.

| Fuente | Tablas | Claves principales y relaciones |
|---|---|---|
| Yahoo | `instruments`, `daily_prices` | Ticker único; precio por instrumento/fecha; FK al instrumento. |
| FRED | `fred_series`, `fred_downloads`, `fred_observations` | Serie; descarga con FK a serie; observación por descarga/ordinal. |
| WIKI | `wiki_downloads`, `wiki_pages`, `wiki_prices` | Descarga; página por descarga/número; fila por descarga/página/ordinal. |

La definición completa de columnas y tipos para una instalación vacía está en
[`sql/001_initial_raw.sql`](../sql/001_initial_raw.sql). Se basa en las ocho tablas
observadas en la revisión de solo lectura y no necesita `raw.yahoo_series`.
El script solo sirve cuando `raw` no existe; no se ha aplicado a la base real.

## Contenido

Yahoo guarda los campos SQL OHLC, adjusted_close, volume, dividends, stock_splits
y capital_gains, la fecha local de cotización y el instante de recepción. Nulos a
NULL y volumen entero; no redondea ni calcula ajustes. `instruments.metadata`
conserva los metadatos recibidos en la carga inicial. No se actualizan después.
Los campos adicionales de yfinance no tienen una proyección en el esquema base.
Si existen `source_payload/source_position` de 002, también se conservan allí.

FRED mantiene valores como texto (incluido `.`), fechas de observación y vigencia,
JSON original, petición sin clave y metadatos de paginación. En el esquema original
rellena `content_sha256`. También admite el esquema 004 sin esa columna y con
`previous_backup`, que queda NULL porque no hay sustitución ni copia diaria.
`source_file=initial-load:memory` indica que no existe un JSON local permanente.

WIKI conserva todos los campos originales de cada fila en JSONB, columnas y cursor
por página. Las claves por posición no deduplican ticker/fecha ni eliminan filas.
El universo se carga completo en una transacción, con complete=True y recuento final.
`archive_directory=initial-load:no-local-archive` indica que los temporales no se
conservan como archivo histórico.

## Límites y transacciones

Yahoo/FRED: fecha de observación <= 21/10/2026. WIKI: año <= 2018, sin exigir un día
final ni recortar el conjunto. Los límites se validan en el código y se comprueba
la fecha máxima insertada antes de confirmar. No son restricciones añadidas a la
base real, ni se promete proteger contra escrituras de aplicaciones ajenas.

El cargador rechaza destinos existentes y utiliza bloqueos de tablas para cerrar
la carrera entre comprobación e inserción. No ejecuta UPDATE/DELETE. Una unidad
completa se confirma o revierte. Otros instrumentos, series y esquemas permanecen.

## Evidencia histórica

Los documentos de octubre describían sustituciones, copias diarias y migraciones
002/003 aplicadas. La inspección posterior de la conexión configurada no mostró
esa estructura Yahoo. El cargador inicial ya no depende de ella. No se ha intentado
resolver esa discrepancia alterando la base real. La presencia de scripts de
migración no demuestra que estén aplicados en una instancia concreta.
