# Comandos de carga inicial

Ejecutar desde la raíz con Python 3.13 y `.env` preparado. La CLI normal escribe en
la conexión configurada: **no usarla contra la base real para validar cambios**.

```bash
python -m tfm_data_collector download --source yahoo
python -m tfm_data_collector download --source yahoo --symbols SPY "^GSPC" "^SP500TR"
python -m tfm_data_collector download --source fred
python -m tfm_data_collector download --source fred --symbols DGS10 DGS2
python -m tfm_data_collector download --source wiki
python -m tfm_data_collector download
python -m tfm_data_collector download --help
```

| Opción | Contrato |
|---|---|
| `--source yahoo/fred/wiki` | Opcional; omitida selecciona todas las fuentes activas. |
| `--symbols ...` | Yahoo/FRED; omitida selecciona sus entradas activas. Normaliza mayúsculas y elimina duplicados conservando orden. |
| `--help` | Ayuda sin descarga ni conexión. |

WIKI siempre completo y sin símbolos. Yahoo/FRED tienen fecha máxima fija
21/10/2026 incluida; WIKI admite su universo hasta 2018. No hay `--start`, `--end`,
`--as-of`, `--dry-run`, `--update`, `--sync`, `--wiki-resume` ni `restore`.

Un destino ocupado se rechaza antes de descargar y vuelve a comprobarse bajo
bloqueo al insertar. No existe el resultado antiguo «sin cambios» ni sustitución.
Mensaje de éxito: `Carga inicial FUENTE SÍMBOLO: N filas.` N es el total cargado.

Un fallo detiene el lote. Las cargas anteriores confirmadas no se revierten; se
pueden solicitar los símbolos pendientes. WIKI no deja páginas SQL parciales.
Códigos de salida: 0 éxito, 2 argumentos/selección inválidos, 1 fallo controlado.

## Pruebas aisladas

```bash
python tools/run_tests_isolated.py
```

Usa exclusivamente PostgreSQL desechable y fuentes simuladas. El ejecutor no lee
el `.env` real y no descarga datos financieros de Internet.
