# TFM Data Collector

Cargador inicial de datos del TFM de Alberto Paramio Galisteo. Contrato vigente:
12/12/2026. Destino exclusivo: esquema PostgreSQL `raw`.

| Fuente | Datos admitidos |
|---|---|
| Yahoo | Histórico diario por instrumento hasta el **21/10/2026 incluido**. |
| FRED | Todas las observaciones de cada serie hasta el **21/10/2026 incluido**. |
| WIKI | Universo histórico completo que termina en **2018**, sin selección de tickers ni recorte artificial. |

No aplica calendarios, ETL, ajustes económicos ni rellenos. La fecha límite es la
fecha de cotización/observación; no la fecha de recepción. No garantiza una
reconstrucción de los valores conocidos en 2026: los proveedores pueden revisarlos.

## Instalación y configuración

Python 3.13 y PostgreSQL. Desde la raíz del proyecto:

```bash
python -m pip install -e '.[dev]'
```

Preparar `.env` a partir de `.env.example`, con las variables `DB_*` y las claves
`FRED_API_KEY` y `NASDAQ_DATA_LINK_API_KEY` para las fuentes seleccionadas.
No compartir ni versionar el archivo de credenciales.

En una **base nueva y vacía**, el instalador explícito `sql/001_initial_raw.sql`
crea las ocho tablas necesarias. Se detiene si `raw` ya existe. No ejecutarlo
sobre la base real del TFM durante la auditoría. El comando de carga nunca crea,
modifica ni migra esquemas. Las migraciones históricas 002/003/004 no son requisito
del cargador inicial. Ver [base de datos](docs/BASE_DE_DATOS.md).

## Uso

```bash
python -m tfm_data_collector download --source yahoo --symbols SPY "^GSPC"
python -m tfm_data_collector download --source fred --symbols DGS10 DGS2
python -m tfm_data_collector download --source wiki
python -m tfm_data_collector download
```

Sin símbolos usa el catálogo activo de la fuente; sin fuente usa las tres fuentes
activas. No hay fechas configurables ni comando `restore`. Los comandos anteriores
**escriben en la base indicada por `.env`**; no son el modo de pruebas.

Cada símbolo Yahoo o serie FRED exige un destino nuevo, incluso si solo existe su
registro de catálogo sin observaciones. WIKI exige sus tres tablas vacías. Un destino
ocupado se rechaza; no se actualiza, borra ni sustituye. Los demás destinos pueden
coexistir y se conservan. Se comprueba todo el lote antes de descargar y se vuelve
a comprobar cada destino bajo bloqueo antes de insertar.

Cada símbolo/serie es una transacción. WIKI completo es una sola transacción tras
recibir todas las páginas. Un fallo detiene el lote; las unidades anteriores ya
confirmadas permanecen. Para continuar, seleccionar solo los símbolos pendientes.
No existe reanudación parcial de WIKI en esta ruta.

## Validación sin tocar la base real

```bash
python tools/run_tests_isolated.py
```

Crea un PostgreSQL 16 desechable con socket privado, sin TCP y sin leer `.env`.
Los proveedores remotos se simulan; el SQL y las transacciones son reales.
El servidor se detiene al terminar. No ejecutar la CLI normal como prueba.

- [Comandos](docs/COMANDOS.md)
- [Arquitectura](docs/ARQUITECTURA.md)
- [Operación](docs/OPERACION.md)
- [Fuentes y catálogo](docs/DATOS.md)
- [Validación](docs/VALIDACION.md)
- [Mantenimiento](docs/MANTENIMIENTO.md)
- [Referencia de código](docs/CODIGO.md)

Los componentes históricos de sustitución/restauración se conservan para no
eliminar trabajo anterior, pero no son accesibles desde la CLI vigente. Sus pruebas
son regresiones internas, no instrucciones de operación. GitHub queda pendiente
hasta terminar la auditoría de todas las aplicaciones del TFM.
