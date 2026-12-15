# FRED: carga inicial hasta el 21/10/2026 incluido

La CLI admite `download --source fred`, con series explícitas o catálogo activo.
El proveedor toma el comienzo de la serie de sus metadatos y pide todas las páginas
hasta observation_end=2026-10-21. Una respuesta fuera del intervalo se rechaza.

Se conservan valores textuales, incluido `.`, JSON original, fechas de observación
y vigencia y metadatos. No se solicita as_of: no es una reconstrucción de los valores
que se conocían en octubre de 2026. No se aplican calendario, rellenos ni redondeo.

La serie debe estar ausente. Serie, descarga y observaciones se insertan en una
transacción; una repetición se rechaza sin modificar datos. No hay sustitución,
restauración ni copias diarias en la CLI. El esquema original con content_sha256
es válido; 004 no es requisito y no se aplica automáticamente.

Las pruebas usan respuestas FRED simuladas y PostgreSQL desechable. El plan antiguo
se conserva como [registro histórico](docs/FRED_ADAPTACION.md), no como trabajo
pendiente del contrato vigente.
