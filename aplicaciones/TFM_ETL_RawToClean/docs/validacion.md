# Validación de la aplicación

## Entorno y aislamiento

Validación realizada el 12/12/2026 con Python 3.13 y PostgreSQL 16.16. Se creó un clúster PostgreSQL desechable bajo `/tmp`, accesible únicamente por socket local, sin escucha TCP. La base histórica se abrió en una transacción `REPEATABLE READ, READ ONLY` para copiar las entradas RAW, el calendario y las tablas CLEAN de referencia. Esa conexión se cerró antes de ejecutar el ETL.

La aplicación trabaja exclusivamente contra la copia. No se han ejecutado transformaciones, triggers ni actualizaciones sobre la base histórica.

## Pruebas automáticas

Los 13 casos de integración y configuración comprueban:

- Reconstrucción de datos, auditoría y conservación de RAW.
- Reversión completa de una simulación válida.
- Rechazo de CLEAN ocupado, conservando su contenido.
- Reversión ante un hueco FRED que no puede resolverse.
- Identidad obligatoria de la base de destino.
- Prohibición de sobrescribir el calendario.
- Ocultación de secretos en la representación de la configuración.
- Rechazo de un calendario distinto del auditado.
- Media de cinco vecinos por lado en Yahoo, exclusión de festivos VIX y conservación de MODEL.
- Compensación de muestras WIKI en extremos y redondeo de la imputación.
- Conservación de los volúmenes positivos fraccionarios de origen.
- Inspección en una transacción de solo lectura.
- Reutilización de un único objeto temporal durante 3.000 propuestas consecutivas.

Se verifican además el estilo con Ruff y los tipos con Mypy en modo estricto.

## Comparación integral

La referencia se copia con el mismo límite temporal de salida: Yahoo y FRED hasta el 21/10/2026 incluido; WIKI completo. La comparación emplea las claves primarias y contrasta todas las columnas mediante `to_jsonb`, incluyendo metadatos de origen. Se cuentan filas ausentes, adicionales y diferentes. Los registros de auditoría nuevos se verifican funcionalmente: sus identificadores y marcas de ejecución no deben coincidir con una ejecución histórica.

Resultado definitivo: **cero filas ausentes, adicionales o diferentes** en las tres fuentes.

| Fuente | Filas comparadas | Diferencias |
|---|---:|---:|
| Yahoo | 160.041 | 0 |
| FRED | 55.735 | 0 |
| WIKI | 15.391.587 | 0 |
| Total | 15.607.363 | 0 |

Tiempo del ETL completo, incluida la confirmación y sus validaciones: **232 segundos (3 minutos y 52 segundos)** en la copia de pruebas de este equipo. La preparación de la copia y la comparación histórica posterior no están incluidas en ese tiempo. El servidor de pruebas utilizó 512 MB de shared_buffers. El tiempo puede variar con la máquina y la configuración.

Las 13 pruebas automatizadas, Ruff y Mypy estricto finalizaron correctamente. El informe reproducible de resultados está en `docs/resultados_validacion.json`.

Para repetir la comparación contra una referencia ya copiada en el esquema `reference` de una base de pruebas:

```bash
python scripts/compare_reference.py --env-file pruebas.env --report reports/comparacion.json
```

La herramienta de comparación solicita una conexión de solo lectura. No copia ni transforma datos, ni obtiene credenciales de otra aplicación. La preparación de la referencia debe conservar los ocho objetos RAW y las claves de procedencia, así como las tres tablas de datos CLEAN.

## Límites

El resultado se refiere a las entradas auditadas. Para reproducir la totalidad del experimento aún deben integrarse los pasos posteriores del TFM y el orquestador general. La aplicación no descarga otra versión del universo ni modifica automáticamente reglas para adaptarse a datos diferentes.

## Precisión recuperada durante la comparación

La primera ejecución integral detectó 74.419 diferencias WIKI. Se verificaron las 271.370 filas con volumen cero en RAW: aplicar redondeo a entero a las medias imputadas de `volume` y `adj_volume` eliminaba todas esas diferencias (cero diferencias residuales). Se incorporó esa regla; los volúmenes originales positivos no se redondean. Esta comprobación evita confundir la conservación de decimales originales con la precisión de las imputaciones.

## Sincronización del calendario tras la limpieza

El 12/12/2026 se recortó la referencia a 36.454 fechas, hasta el 21/10/2026 incluido, eliminando las 71 fechas posteriores. Se verificó la igualdad de todos los campos de cada fecha con el calendario de la base real mediante una consulta de solo lectura.

La cobertura del calendario se comprueba únicamente para observaciones dentro del límite de cada fuente. Los registros posteriores siguen excluyéndose y quedando auditados, aunque no tengan fecha en el calendario. La exigencia de cobertura dentro del intervalo se mantiene.

Validación de esta actualización: 16 pruebas de integración/configuración superadas, Ruff y Mypy estricto correctos. Las pruebas utilizan bases desechables independientes. No se repitió la comparación integral histórica: sus resultados anteriores y el hash de aquel código se conservan como evidencia de esa ejecución. No se modificaron datos de la base real durante esta sincronización.
