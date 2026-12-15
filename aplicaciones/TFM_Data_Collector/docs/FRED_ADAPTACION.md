> Registro histórico de octubre de 2026. Sus instrucciones operativas y estados
> no son el contrato vigente. Consultar README.md y docs/COMANDOS.md para la carga
> inicial autorizada el 12/12/2026. No ejecutar migraciones a partir de este registro.

# Adaptación FRED — esquema y persistencia preparados; comandos pendientes

## Acuerdo

Cada descarga obtiene todo el histórico de una serie y sustituye sus datos y
metadatos aunque coincidan recuento, fecha o valores. Descarga vacía, incompleta
o con menos registros que la versión vigente: rechazar sin sustituir.
No se aplica ETL, calendario, redondeo ni deduplicación por hash.

Primera copia diaria en `data/fred/historicos/SERIE/SERIE_YYMMDD.zip`, fecha local
de creación. Nunca sobrescribir esa copia. No permite recuperar estados
intermedios del mismo día. Restitución explícita por serie y archivo.

## Inspección real de 29/10/2026

Las tablas raw.fred_series, raw.fred_downloads y raw.fred_observations existen
con el esquema antiguo; no contienen series, descargas ni observaciones.
No se detectaron claves foráneas externas ni vistas dependientes. La inspección
se ejecutó en una transacción de solo lectura; no descargó datos de FRED.

## Migración 004 preparada

**No aplicada a la base real. No ejecutarla todavía:** el repositorio ya está
adaptado al esquema 004, pero faltan la integración y validación de los comandos.

- Mantiene las tres tablas y todas las columnas de datos originales.
- Retira content_sha256 y su restricción de unicidad.
- Añade previous_backup nullable a fred_downloads: referencia a la copia diaria;
  NULL en la primera carga sin datos previos.
- Limita fred_downloads a una descarga por series_id mediante UNIQUE.
- Mantiene claves primarias y relaciones entre series, descargas y observaciones.
- No borra filas; no usa CASCADE. Bloquea las tablas durante la transacción.
- Si todavía existe content_sha256 y hay datos antiguos, se detiene sin cambios:
  debe prepararse su exportación y verificación, nunca elegir o borrar en silencio.
- Permite repetir la migración sobre el esquema nuevo, incluso con datos.

El repositorio adaptado sustituye observaciones y descarga en una transacción
por serie. Conserva valores originales como texto (incluido `.`) y JSON original.
La restitución recupera también los metadatos, petición y metadatos de página.

## Validación aislada

Pruebas de migración inicial/repetida, unicidad por serie, conservación de valores,
protección de datos antiguos, rollback de cambios de esquema ante dependencias
externas y mantenimiento de la clave foránea de observaciones. El ejecutor de
pruebas configura FRED_SCHEMA_TEST_DSN en un PostgreSQL desechable, sin leer .env.

## Pendiente, en orden

1. **Preparado y probado en aislamiento:** repositorio, archivo diario, sustitución y restitución.
2. Integrar comandos FRED seleccionados o catálogo completo.
3. Validar descargas completas/revisiones/repeticiones y fallos en pruebas aisladas.
4. Aplicar migración real con autorización y realizar las pruebas manuales del usuario.
5. Actualizar documentación definitiva y retirar rutas antiguas tras validar el reemplazo.

Yahoo queda cerrado y no cambia en esta etapa. WIKI continúa pendiente.

Validación de la etapa anterior (solo esquema): 193 pruebas superadas, ninguna omitida.

## Etapa de persistencia completada — 30/10/2026

227 pruebas superadas, ninguna omitida. Cubren revisión con igual número de filas,
repetición idéntica, archivo diario/cambio de día, restitución de menos filas,
escritura por bloques, errores de inserción/commit, interrupción y reintento,
modificación concurrente, copia dañada y normalización de instantes SQL a UTC.
El repositorio antiguo se archivó externamente antes de sustituirlo. No se ha
aplicado 004 ni realizado una descarga real. Próxima etapa: integración CLI.
