> Registro histórico de octubre de 2026. Sus instrucciones operativas y estados
> no son el contrato vigente. Consultar README.md y docs/COMANDOS.md para la carga
> inicial autorizada el 12/12/2026. No ejecutar migraciones a partir de este registro.

# Limpieza del punto 8

Todos los originales anteriores a esta entrega se conservaron fuera del proyecto:

`/home/aparamio/.codex/.chatgpt-projects/g-p-6ac85edba0b48191a6cbcd8f044b5dd6/work/yahoo_step8/archivo_pre_limpieza`

La copia incluye código, pruebas, Markdown, migraciones y referencias SQL afectadas.
No contiene .env ni una copia nueva de data/. Datos, .pkl y ZIP históricos no se alteran.
No se eliminaron tablas ni se aplicaron migraciones. No se hizo commit.

## Criterio

La ruta Yahoo anterior se retira tras validar su reemplazo (puntos 5–7).
ETL y calendarios salen del árbol operativo. FRED/WIKI se conservan porque no
existe un reemplazo integrado validado. No se presenta su presencia como una CLI operativa.
La proyección SQL necesaria se trasladó al repositorio vigente; no se pierde ningún campo.
prepare_yahoo, ayuda provisional del paso 4, y sus cuatro pruebas se retiran; sus
casos de bloqueo/fallo/preparación están cubiertos por servicio e integración.

## Inventario archivado/retirado o sustituido

| Ruta anterior | Motivo |
|---|---|
| docs/ARQUITECTURA.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/BASE_DE_DATOS.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/CALENDAR_AUTHORITY.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/CATALOGO_DOWNLOADER.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/CODIGO.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/COMANDOS.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/CONTRATO_DOWNLOADER.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/DATOS.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/DIARIO_ETL_WIKI.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_CALENDAR.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_FRED.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_FRED_LOAD.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_WIKI.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_YAHOO.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_YAHOO_FIELDS.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/ETL_YAHOO_VOLUME.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/MANTENIMIENTO.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/OPERACION.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/PERSISTENCIA_REVISIONES.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/PLAN_DOWNLOADER.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/REINICIO_VALIDACION.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/HISTORICAL_PROGRESS.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/candidate_NASDAQ_2002_2026.csv | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/candidate_NYSE_1927_2026.csv | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/candidate_SIFMA_US_1962_2026.csv | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/candidate_manifest.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/historical_diagnostic.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/historical_discrepancies.csv | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/wiki_calendar_diagnostic.csv | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_diagnostics/wiki_calendar_summary.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/fred_calendar.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/fred_primary.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/nasdaq_calendar_20261025.html | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/nasdaqlisted_20261025.txt | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/nyse_calendar_20261025.html | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/otherlisted_20261025.txt | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/registry_inventory_v1.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/registry_inventory_v2.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/calendar_evidence/wiki_calendar.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/database_catalog.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/etl_check_wiki.sql | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/etl_wiki_result.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/PASO_03_YAHOO_TEMPORAL.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/PASO_04_YAHOO_COMPARACION.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/PASO_05_YAHOO_SUSTITUCION.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/PASO_06_YAHOO_RESTITUCION.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/PASO_07_YAHOO_VALIDACION.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/REVISION_01.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/REVISION_02.md | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/revision_01_hashes.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| docs/validacion/revision_02_local.json | Documentación o evidencia previa; se conserva externamente y se reescribe la documentación vigente. |
| migrations/001_downloader_revisions.sql | Diseño de versionado anterior no usado por el downloader actual. No se alteran tablas ya existentes. |
| sql/COMMENTARIOS.sql | Exportación/comentarios de esquema histórico; no representan el estado actual. |
| sql/ESQUEMA.sql | Exportación/comentarios de esquema histórico; no representan el estado actual. |
| src/tfm_data_collector/application/download_instrument_service.py | Sustituido por ReplaceYahooService validado; modo incremental abandonado. |
| src/tfm_data_collector/application/instrument_field_inspector.py | Exploración manual sin consumidores; fuera del downloader operativo. |
| src/tfm_data_collector/domain/__init__.py | Directorio vacío reservado sin consumidores. |
| src/tfm_data_collector/infrastructure/daily_price_repository.py | Upsert incremental obsoleto; proyección necesaria trasladada a repositorio vigente. |
| src/tfm_data_collector/infrastructure/history_archive.py | Archivo pickle sustituido por ZIP completo verificado. |
| src/tfm_data_collector/infrastructure/instrument_repository.py | Ruta incremental sustituida por transacción completa. |
| src/tfm_data_collector/infrastructure/market_session_service.py | Calendario fuera del downloader; ETL separado. |
| src/tfm_data_collector/infrastructure/vix9d_session_service.py | Calendario fuera del downloader; ETL separado. |
| src/tfm_data_collector/infrastructure/vix_session_service.py | Calendario fuera del downloader; ETL separado. |
| tests/etl_test_calendar.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_calendar_authority.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_features.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_fred.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_fred_lineage.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_fred_project_calendar.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_fred_resolution.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_volume_interpolation.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_wiki.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_yahoo.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_yahoo_market_fields.py | Prueba ETL; módulos separados del proyecto. |
| tests/etl_test_yahoo_volume.py | Prueba ETL; módulos separados del proyecto. |
| tests/test_downloader_migration.py | Contrato incremental/calendario/versionado antiguo sustituido; no prueba el contrato actual. |
| tests/test_history_calendar.py | Contrato incremental/calendario/versionado antiguo sustituido; no prueba el contrato actual. |
| tests/test_vix9d_sessions.py | Contrato incremental/calendario/versionado antiguo sustituido; no prueba el contrato actual. |
| tests/test_vix_sessions.py | Contrato incremental/calendario/versionado antiguo sustituido; no prueba el contrato actual. |
| tests/test_yahoo_update.py | Contrato incremental/calendario/versionado antiguo sustituido; no prueba el contrato actual. |

Los documentos con el mismo nombre se reescriben; los demás se conservan solo
externamente. docs/CODIGO.md se regenera desde el código final, no es un manual antiguo.
El directorio domain vacío y dependencias de calendario se retiran. No se desinstalan
paquetes del entorno que puedan ser utilizados por el proyecto ETL separado.

## Estado final

La validación final y el inventario de instalación se registran en
`/home/aparamio/.codex/.chatgpt-projects/g-p-6ac85edba0b48191a6cbcd8f044b5dd6/work/yahoo_step8/ESTADO.md`.

Validación final del punto 8: **185 pruebas superadas, 0 omitidas** en PostgreSQL aislado; revisión Ruff de src/tools superada.
