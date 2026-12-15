# Pruebas y mantenimiento

## Pruebas exclusivamente aisladas

```bash
python tools/run_tests_isolated.py
```

Requiere Python 3.13, dependencias dev y PostgreSQL 16 en
`/usr/lib/postgresql/16/bin`. Crea un clúster nuevo temporal, con socket Unix privado
y sin TCP. Inyecta los DSN de pruebas y un archivo WIKI exclusivo; no lee `.env` ni
conecta con bases existentes. Detiene el servidor al finalizar, incluso con fallos.

`tests/test_initial_load.py` prueba el contrato vigente sobre una base sin datos,
instalada con `sql/001_initial_raw.sql`. Las respuestas de proveedores son simuladas;
se ejecutan servicios, repositorio, SQL y transacciones reales. Las pruebas antiguas
de sustitución/restauración siguen como regresiones de componentes internos sin CLI.
Ejecutar pytest sin los DSN omite integraciones y no es una validación completa.

## Documentación y estilo

```bash
python tools/generate_code_reference.py
ruff check src tools
```

El generador lee AST y reescribe `docs/CODIGO.md`; no importa el cargador ni consulta
PostgreSQL. La referencia incluye componentes internos históricos: no convierte sus
métodos en comandos disponibles. README y COMANDOS describen la operación vigente.

Actualizar pruebas y documentación al cambiar un contrato. No ejecutar migraciones,
limpiar tablas ni publicar GitHub como parte implícita de una validación.
