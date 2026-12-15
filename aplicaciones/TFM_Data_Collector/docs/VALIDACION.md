# Validación de la carga inicial — 12/12/2026

**Resultado: 252 pruebas superadas, ninguna omitida, en 23,04 segundos.**
Revisión Ruff de `src` y `tools` superada. Sintaxis Python y enlaces locales de
la documentación comprobados. Referencia `docs/CODIGO.md` regenerada desde AST.

## Entorno y aislamiento

Python 3.13.16, entorno `tfm-data-collector`, PostgreSQL 16 creado desde cero en
un directorio temporal, con socket Unix privado y sin TCP. Ejecutado con
`python -B tools/run_tests_isolated.py` sobre la copia candidata del proyecto.
El ejecutor inyectó los DSN de pruebas y no leyó el `.env` del proyecto real.
El servidor desechable se detuvo al finalizar. No se conectó con la base real,
no se aplicaron migraciones allí y no se modificaron sus datos ni esquemas.

## Evidencia del contrato vigente

- Instalación de las ocho tablas con `sql/001_initial_raw.sql` sin datos previos.
- Yahoo: 20/10 y 21/10 aceptados; 22/10 excluido incluso si el proveedor lo entrega.
- Yahoo: fecha local del 21/10 a las 23:30 conservada, sin desplazamiento a UTC.
- FRED: petición desde el inicio de la serie hasta 21/10 inclusive, todas las páginas,
  valores textuales y `.` preservados. Respuesta posterior al corte rechazada.
- WIKI: todas las páginas y tickers recibidos, nulos y valores originales; fechas
  hasta 2018. Respuesta posterior a 2018 rechazada íntegramente.
- Repetición rechazada antes de descargar, sin modificar datos existentes.
- Fechas fuera de contrato rechazadas también en el repositorio.
- Fallos de inserción y de commit: reversión completa para las tres fuentes.
- Error en la segunda página WIKI durante descarga o inserción: ninguna carga parcial.
- Dos cargas FRED simultáneas: una confirmada, otra rechazada, sin duplicados.
- Corrupción de fechas por trigger detectada antes del commit.
- Catálogo completo: 22 Yahoo, cinco FRED y WIKI mediante la CLI y servicios reales.
- Datos testigo de `clean`, `control` y `model` intactos tras esa carga completa.
- Carga de otro instrumento sin alterar los precios del previamente cargado.
- Instalador rechazado si `raw` ya existe; compatibilidad con columnas opcionales
  de las migraciones antiguas, probadas solo en PostgreSQL desechable.

## Límites de esta validación

Las respuestas de Yahoo, FRED y WIKI son simuladas. El SQL, las restricciones,
los bloqueos y las transacciones se ejecutaron en PostgreSQL real desechable.
No se han probado autenticación, disponibilidad o cobertura actuales de las fuentes,
ni el consumo de recursos del universo WIKI real. El corte temporal no equivale a
una versión de datos conocida en octubre de 2026; no se solicita as_of.

La suite incluye regresiones de componentes históricos de sustitución/restauración
que ya no están conectados a la CLI. Sus pruebas no habilitan comandos antiguos.
Los recuentos históricos 185, 193 y 227 correspondían a contratos/etapas de octubre,
no a la validación del cargador inicial. Se conservan en los registros históricos.

No se ha publicado ni creado un repositorio remoto en GitHub.
