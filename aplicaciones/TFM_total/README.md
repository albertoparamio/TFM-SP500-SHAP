# TFM_total

Coordinador orientado a objetos del experimento de Alberto Paramio Galisteo. Una ejecución completa realiza, por orden:

1. **Crea una base PostgreSQL nueva**, instala los cuatro esquemas con sus 67 tablas, funciones, índices y restricciones, y carga calendario y catálogos MODEL desde CSV.
2. Invoca `TFM_Data_Collector`: Yahoo y FRED hasta **21/10/2026 inclusive**, WIKI completo hasta 2018.
3. Invoca `TFM_ETL_RawToClean`.
4. Ejecuta `model.calculate_all_model_schema()`.
5. Invoca **`motor-tfm batch SPY_H5_caracteristicas.csv`** con la ruta absoluta equivalente del CSV.

Cada aplicación utiliza su propio entorno. El cargador requiere Python 3.13 y motor-tfm 3.12. No se modifican sus fórmulas ni sus archivos.

## Configuración y ejecución

Abrir la carpeta en PyCharm, seleccionar `.venv/bin/python` y utilizar las configuraciones de plan, comprobación o ejecución. Desde terminal:

```bash
python -m pip install -e '.[dev]'
python main.py plan
python main.py check --expect-database tfm_reproduccion
python main.py run --expect-database tfm_reproduccion
```

`plan`, `check` y `run` admiten `--from` (fase inicial, por defecto 1) y
`--to` (fase final, por defecto 5). Ambos extremos están incluidos y deben ser
enteros entre 1 y 5, con inicio menor o igual al final. `--level` se conserva como
alias de `--to`: los comandos anteriores mantienen su comportamiento acumulativo.
Si se indican ambos alias, sus valores deben coincidir.

El comando instalado `tfm-total` es equivalente a `python main.py`. Por ejemplo:

```bash
cd ~/PycharmProjects/TFM_total
source .venv/bin/activate
# Base nueva: preparar la estructura y descargar RAW una sola vez.
tfm-total --config config.prueba.toml check --database tfm_prueba_total --to 2
tfm-total --config config.prueba.toml run --database tfm_prueba_total --to 2
# Conservar esa base y RAW; comprobar y ejecutar únicamente CLEAN.
tfm-total --config config.prueba.toml check --database tfm_prueba_total --from 3 --to 3
tfm-total --config config.prueba.toml run --database tfm_prueba_total --from 3 --to 3
# Tras completar CLEAN, ejecutar MODEL y datasets.
tfm-total --config config.prueba.toml run --database tfm_prueba_total --from 4 --to 5
```

`--from 2 --to 4` ejecuta RAW, CLEAN y MODEL sobre una base previamente preparada,
con RAW, CLEAN y las tablas de datos MODEL vacíos. Para evitar otra descarga de RAW se debe empezar en 3
o después, conservando la base de la ejecución anterior.

Sin argumentos se muestra solamente el plan. `plan` no conecta ni lee secretos.
`check` consulta la base en modo de solo lectura y no ejecuta las fases.
Solo se validan los entornos y las secciones de configuración de aplicaciones
seleccionadas: cargador, catálogo y claves API si se incluye 2; ETL si se incluye 3;
motor y CSV si se incluye 5. Las secciones TOML de aplicaciones omitidas pueden
faltar. Las configuraciones PyCharm existentes conservan la ejecución completa.

- Inicio en 1: exige una base nueva, permiso CREATEDB y recursos de preparación
  íntegros; conserva toda la estructura y los catálogos iniciales.
- Inicio en 2–5: exige una base existente y comprueba su identidad, PostgreSQL 16 o
  posterior y la estructura necesaria. No crea ni borra la base y no exige CREATEDB.
  `run` mantiene el bloqueo por destino en la base de mantenimiento durante toda
  la ejecución y realiza la comprobación de la base existente dentro del bloqueo.
- La fase inicial determina los destinos que deben estar vacíos, incluso si quedan
  después de `--to`: desde 2, RAW + CLEAN + datos MODEL; desde 3, CLEAN + datos MODEL;
  desde 4, datos MODEL. Los cuatro catálogos de MODEL cargados durante la creación
  y el calendario de CONTROL se conservan y no deben vaciarse. No hay limpieza automática. Al empezar en 3 se exigen entradas RAW; en 4, entradas CLEAN;
  en 5, catálogos y datos MODEL. Se comprueban también calendario y función MODEL
  cuando corresponden al intervalo.

Antes de comenzar en 3 se contrastan los identificadores y símbolos Yahoo/FRED
con `resources/reference_ids.json`, se exige que todos los instrumentos Yahoo
tengan precios y que los recuentos FRED coincidan con los metadatos de descarga.
WIKI debe tener una única descarga marcada como completa, con filas y recuento
coincidente. Estas consultas son de lectura; contar WIKI puede tardar según su tamaño.
Estos controles no certifican la cobertura económica ni detectan toda posible
alteración manual de datos o un cálculo previo incompleto. Los controles internos de cada fase se
mantienen. Seleccionar un intervalo no permite repetir una fase sobre su destino
ya poblado ni reanudar automáticamente una descarga parcial. La fase 5 conserva
el comportamiento y las validaciones propios de motor-tfm y del lote solicitado.

### Nombre de la base desde el comando

`--database` define el nombre de la base destino y sustituye `DB_NAME` para esa
invocación. No modifica el `.env` original; puede omitirse `DB_NAME` en ese archivo
si se proporciona `--database`. Las demás credenciales se siguen leyendo del `.env`.

```bash
python main.py --config config.prueba.toml plan --database tfm_prueba_total --level 3
python main.py --config config.prueba.toml check --database tfm_prueba_total --level 3
python main.py --config config.prueba.toml run --database tfm_prueba_total --level 3
```

Puede añadirse `--expect-database` como comprobación adicional: ambos nombres deben
coincidir. Sin `--database` se conserva el comportamiento anterior: `DB_NAME` del
`.env` debe coincidir con `--expect-database`. Se mantienen el rechazo de bases
reservadas, de bases existentes al comenzar en 1 y el bloqueo por destino. Todas las fases reciben el mismo
nombre; RAW y ETL usan una copia temporal privada del `.env`, eliminada al terminar,
incluso si hay un error o una interrupción. `plan` no lee credenciales ni conecta.

`config.toml` define las carpetas, intérpretes, directorio de recursos y base de mantenimiento (`postgres` por defecto). Las rutas relativas parten del TOML. `motor-tfm` debe estar instalado como comando en su entorno. Las aplicaciones y PostgreSQL deben estar instalados; el coordinador no instala el servidor ni crea usuarios.

`.env` contiene DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, FRED_API_KEY y NASDAQ_DATA_LINK_API_KEY. `DB_NAME` es el nombre de la base destino cuando no se proporciona `--database`, y en ese caso debe coincidir con `--expect-database`. Se proporciona `.env.example`. La cuenta necesita acceso a la base de mantenimiento para ejecutar y permiso CREATEDB solo al comenzar en 1. Con inicio en 1, si la base destino ya existe, el proceso **se detiene sin borrarla ni reutilizarla**, aunque esté vacía. Con inicio posterior, la base debe existir y cumplir los requisitos del intervalo. Se rechazan la base histórica `tfm_sp500_shap` y las bases de sistema.

Los secretos no se incluyen en Git, mensajes ni informes. El cargador recibe una copia temporal privada del `.env` (0600), el ETL una ruta explícita y motor-tfm las variables PG de esa misma conexión. Las variables PG heredadas se sustituyen para evitar otro destino accidental.

## Estructura y referencias congeladas

`resources/schema.sql` contiene únicamente la estructura auditada de PostgreSQL 16, incluyendo la coordinadora MODEL. La preparación **no consulta la base original**. Requiere PostgreSQL 16 o posterior; se ha probado con PostgreSQL 16.

Los recursos se validan mediante SHA-256 antes de crear la base. En la nueva base se cargan, en orden de dependencia, estos cinco CSV:

| Tabla | Filas |
|---|---:|
| control.market_calendar | 36.454 |
| model.catalog_feature_families | 42 |
| model.catalog_instruments | 3.226 |
| model.catalog_features | 179 |
| model.catalog_feature_instruments | 1.341 |

Se conservan tipos, nulos e identificadores; las secuencias de los catálogos se adelantan tras importar. **RAW y CLEAN quedan completamente vacíos**, así como las 44 tablas de datos MODEL. El CSV `clean.catalog_instruments.csv` se conserva como referencia: no se precarga porque el ETL genera su contenido y exige CLEAN vacío.

## Identificadores RAW estables

Las funciones MODEL existentes utilizan identificadores históricos, algunos con huecos. `resources/reference_ids.json` conserva las 22 correspondencias Yahoo y las 5 correspondencias FRED.

Dentro de la etapa del cargador, TFM_total prepara la secuencia de la siguiente unidad e invoca la CLI existente con `download --source ... --symbols ...`. Comprueba el identificador generado antes de continuar y, al finalizar, deja las secuencias por encima del máximo. WIKI se invoca una sola vez, completo. No se insertan metadatos ficticios, no se precargan instrumentos RAW ni se cambia el código del cargador. El catálogo de descarga se contrasta con la referencia antes de empezar; un cambio de universo requiere revisión.

Usar la base de reproducción exclusivamente durante este proceso: el bloqueo evita dos ejecuciones de TFM_total para el mismo destino, pero no impide escrituras de herramientas externas.

## Mensajes durante la ejecución

La consola muestra fecha y hora local, inicio y fin de cada etapa (1/N a N/N, siendo N el número de fases seleccionadas), el intervalo solicitado, creación de la base, instalación de estructura y recuento de cada CSV. Durante RAW muestra cada instrumento o serie (28 unidades: 22 Yahoo, 5 FRED y WIKI completo). MODEL conserva los avisos internos de sus funciones y motor-tfm muestra el avance del lote.

Cada 30 segundos aparece un aviso EN CURSO con el tiempo transcurrido si la etapa no ha terminado. Es una señal de actividad del coordinador, no una estimación de porcentaje ni una garantía de que el subproceso esté avanzando. Los mensajes se muestran inmediatamente, sin esperar al final. No incluyen contraseñas ni claves API.

Al finalizar se muestran estado, duración por etapa, tiempo total y ruta del informe. Los errores y las cancelaciones se identifican y no se anuncian como éxito. Los CSV se indican como pendientes de confirmar hasta que termina la transacción de preparación.

## Fallos, interrupciones y tiempos

La ejecución se detiene ante el primer fallo. **El flujo completo no es una única transacción.** CREATE DATABASE se confirma fuera de transacción; la instalación de estructura y los cinco CSV sí se realizan juntos y se revierten si alguno falla. En ese caso queda la nueva base sin la estructura instalada, para inspección; no se elimina automáticamente. Las etapas anteriores ya confirmadas permanecen si falla una posterior; el cargador confirma unidades individuales. MODEL es transaccional dentro de su etapa.

No hay borrado, reintento ni reanudación automáticos. Tras un fallo, revisar el informe y el estado de los datos. Puede seleccionarse explícitamente una fase posterior si las anteriores terminaron correctamente y su destino está preparado; una fase parcialmente ejecutada requiere revisión. Para repetir desde 1, utilizar otra base o gestionar explícitamente la base fallida. No volver a ejecutar esperando que se borre lo anterior.

Cada ejecución registra el intervalo (`from_level`, `to_level`) y conserva `level` como alias del final, las fases previstas (`requested_stages`) y las fases iniciadas con su estado (`stages`), además de estado, duración por etapa, tiempo total y tipo de error en `reports/<identificador>.json`. Completar correctamente cualquier intervalo solicitado devuelve éxito (código 0 y `COMPLETED`). Al cancelar se detiene el grupo del subproceso activo. Los informes omiten contraseñas y mensajes potencialmente sensibles. El motor conserva sus propios directorios de resultados y su configuración `config/temporal_anchor.json`.

El tiempo de MODEL medido previamente fue de unos 9 minutos y 53 segundos. El tiempo total se registrará en cada ejecución. Los proveedores vivos pueden revisar datos o cambiar la disponibilidad histórica: congelar la estructura y los catálogos no congela sus respuestas.

## Validación de esta entrega

- Pruebas unitarias de orden, fallos, interrupción, conexión común, archivos temporales, integridad de recursos, rechazo de nombres reservados y de destinos existentes.
- Prueba PostgreSQL aislada: creación de 67 tablas y la coordinadora; cinco CSV idénticos tras exportarlos de nuevo; RAW y CLEAN vacíos; 27 identificadores preservados y secuencias ajustadas.
- Prueba de fallo intencionado en CSV: toda la instalación se revierte. No se borra una base preexistente.
- Revisión de tipos y estilo de código.

No se han ejecutado descargas ni el flujo completo de experimentos en esta entrega. La base real no se ha modificado.

### Validación de los intervalos

Pruebas automatizadas con conexiones y procesos sustituidos por dobles: los 15
intervalos en plan/check/run, alias y valores inválidos, requisitos selectivos,
protecciones de nombre y bloqueo, destinos seleccionados o posteriores no vacíos, conservación de catálogos,
entradas ausentes y descargas RAW parciales,
comprobaciones de solo lectura e informes de éxito, fallo y cancelación.
No se ha ejecutado el pipeline real ni creado bases para validar este cambio.

## Archivo de datasets tras la fase 5

`motor.datasets_archive_dir` configura el directorio de archivo en ambos TOML locales.
Tras una salida satisfactoria de motor-tfm, TFM_total copia íntegramente
`results/datasets` del proyecto motor configurado, incluidos subdirectorios y ocultos.
El nombre `datasets_FECHA_HORA_UUID` usa la fecha UTC de inicio y el identificador
del informe TFM_total (el mismo sufijo hexadecimal, sin generar otro identificador).
Nunca se sobrescribe un destino existente. Se comprueba estructura y SHA-256 de
todos los archivos de origen y copia antes de eliminar el contenido original;
la carpeta `results/datasets` permanece. No ejecutar otro motor que escriba en
el mismo directorio durante esta operación. Los enlaces simbólicos se rechazan.

El informe JSON de la etapa incluye `datasets_archive`: origen, destino, estado
de copia y estado de limpieza. Si falla la copia/verificación, se conserva el
origen; un destino parcial puede permanecer identificado por el informe fallido.
Si falla la limpieza, la copia verificada permanece y se informa del fallo;
el origen puede quedar parcialmente vaciado. Una cancelación del modo interactivo
sin generar archivos puede devolver éxito desde motor: si el inventario no cambia,
TFM_total detiene el archivado sin borrar nada. Archivos previos también se incluyen al copiar
la carpeta completa. Si se omite la opción, se mantiene el comportamiento anterior.
