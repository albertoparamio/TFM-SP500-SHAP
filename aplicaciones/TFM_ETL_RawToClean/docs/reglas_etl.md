# Reglas reproducidas y trazabilidad

## Entradas y orden

La aplicación parte de los ocho objetos RAW del cargador y del calendario `control.market_calendar`. Exige una descarga FRED por serie y un registro WIKI por ticker y fecha. Usa las correspondencias históricas FRED y WIKI; Yahoo se identifica por ticker, sin fijar sus identificadores numéricos locales.

Se procesa Yahoo, FRED y WIKI dentro de una transacción. No se utilizan triggers: el orquestador invoca el ETL cuando la carga RAW completa ha terminado.

## Yahoo

1. Excluir las fechas posteriores al 21/10/2026.
2. Excluir los volúmenes cero de `^GSPC` anteriores a 1950 y las sesiones cerradas de `^VIX`.
3. Mantener `^SP500TR` únicamente donde existe fecha correspondiente de `^GSPC` dentro del intervalo aceptado.
4. Reparar los tres ceros auditados: XLI (26/01/1999), UUP (15/03/2007) y `^GSPC` (24/05/2023), con la media de cinco observaciones anteriores y cinco posteriores.
5. Copiar el volumen de `^GSPC` a `^SP500TR` por fecha.

No se transforman precios, dividendos ni desdoblamientos de Yahoo.

## FRED

Se conservan únicamente sesiones OPEN hasta el 21/10/2026 incluido. Los huecos `.` de DGS10, DGS2 y VIXCLS se interpolan linealmente usando la posición de las sesiones OPEN. Se redondea a dos decimales mediante `round(NUMERIC, 2)`. Después se completan los huecos T10Y2Y restando DGS2 de DGS10 ya redondeados.

Únicamente cambia `value_original`; el JSON `original` conserva la respuesta de FRED, incluidos sus valores `.`. Un hueco sin vecinos suficientes causa error y reversión. No se extrapolan extremos.

## WIKI

Se mantiene todo el universo hasta 2018, excluyendo sesiones CLOSED.

- Volumen cero: media de diez muestras positivas del mismo ticker, preferentemente cinco anteriores y cinco posteriores; en los extremos se compensa con más muestras del lado disponible. `volume` y `adj_volume` se calculan independientemente sobre valores previos inmutables. Ambas medias imputadas se redondean a entero. Los valores originales positivos, incluso fraccionarios, se conservan sin redondeo.
- High/low ausentes: si también falta open, se utiliza close para open/high/low; en caso contrario se forma el rango con open y close. Se aplica el mismo criterio a campos ajustados.
- Open ausente con rango conocido: media de high, low y close previo, limitada al intervalo low–high.
- Open fuera de rango: media de close actual y previo, limitada al mismo intervalo. La selección se basa en el open sin ajustar y corrige simultáneamente ambas aperturas.
- Sesión 08/11/2017: se reconstruyen los tickers presentes el 07/11/2017. OHLC toma el cierre anterior; OHLC ajustado toma el cierre ajustado anterior. El volumen es la media de hasta cinco observaciones a cada lado, sin compensar extremos. El volumen ajustado conserva el factor `adj_volume / volume` de la fila anterior. Dividendos y split se copian de esa fila. Se preservan download/page y se asigna ordinal `-ordinal_anterior-1`.
- Solo el volumen sin ajustar de la sesión reconstruida se redondea posteriormente a entero. Su volumen ajustado permanece calculado a partir de la media sin redondear.

El parche se rechaza si ya hay registros del 08/11/2017. Su aplicación automática presupone el universo histórico auditado; entradas diferentes requieren revisar las reglas, no completar datos por aproximación silenciosa.

## Auditoría

`control_etl_runs` registra balances y versión; `control_etl_audit` conserva exclusiones y estados antes/después de cada regla. `etl_rule_details` añade muestras o parámetros de cálculo, y `etl_manifests` registra límites y hash de referencias por fuente. Son dos tablas auxiliares nuevas dentro de CLEAN.

`audit_wiki_20171108` conserva la propuesta previa al redondeo, sus muestras y su procedencia; el redondeo posterior queda registrado por separado. Los identificadores y fechas de las nuevas ejecuciones son nuevos: no se falsifican metadatos de las ejecuciones históricas.

Se mantiene el contrato de las tres tablas de datos CLEAN y sus claves foráneas a RAW. La tabla histórica `control_etl_interpolations` se conserva en el contrato; la trazabilidad detallada nueva utiliza `etl_rule_details` para representar también transformaciones de varios campos JSON sin pérdida de precisión NUMERIC.

El calendario distribuido conserva el estado `verified` original; su inclusión no equivale a certificar externamente sus decisiones. La comparación previa exige las mismas fechas y estados OPEN/CLOSED.

El calendario de referencia termina el **21/10/2026 incluido** (36.454 fechas). La comprobación de cobertura exige sesiones solo para las fechas admitidas de cada fuente; las observaciones posteriores se excluyen por su límite temporal.
