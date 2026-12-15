<a id="anexo-5-entregables"></a>

# Anexo 5. Entregables

<a id="indice-entregables"></a>

## Índice

- [E01 — Resultados del cribado univariante](#user-content-e01-resultados-del-cribado-univariante)
- [E02 — Catálogo definitivo de características](#user-content-e02-catalogo-definitivo-de-caracteristicas)
- [E03 — Agrupaciones e indicadores compuestos](#user-content-e03-agrupaciones-e-indicadores-compuestos)
  - [E03.01 — Composición de agrupaciones](#user-content-e03-01-composicion-de-agrupaciones)
  - [E03.02 — Comparación predictiva agregada](#user-content-e03-02-comparacion-predictiva-agregada)
  - [E03.03 — MDA, sombras y selección](#user-content-e03-03-mda-sombras-y-seleccion)
  - [E03.04 — Comparación individual de compuestos](#user-content-e03-04-comparacion-individual-de-compuestos)
- [E04 — Evaluación y selección de modelos](#user-content-e04-evaluacion-y-seleccion-de-modelos)
  - [E04.01 — Resultados predictivos](#user-content-e04-01-resultados-predictivos)
  - [E04.02 — IC por bloque](#user-content-e04-02-ic-por-bloque)
  - [E04.03 — Contrastes de la escalera](#user-content-e04-03-contrastes-de-la-escalera)
  - [E04.04 — Puerta de skill](#user-content-e04-04-puerta-de-skill)
  - [E04.05 — Contraste frente a sombras](#user-content-e04-05-contraste-frente-a-sombras)
- [E05 — Análisis de estabilidad SHAP](#user-content-e05-analisis-de-estabilidad-shap)
  - [E05.01 — Curvas de dependencia por bloque](#user-content-e05-01-curvas-de-dependencia-por-bloque)
  - [E05.02 — Estabilidad de pendientes](#user-content-e05-02-estabilidad-de-pendientes)
  - [E05.03 — Dispersión funcional](#user-content-e05-03-dispersion-funcional)
  - [E05.04 — Curvas SHAP de sombras](#user-content-e05-04-curvas-shap-de-sombras)
  - [E05.05 — Contraste de estabilidad frente a sombras](#user-content-e05-05-contraste-de-estabilidad-frente-a-sombras)
  - [E05.06 — Evaluación final SHAP](#user-content-e05-06-evaluacion-final-shap)
- [E06 — Evaluación económica fuera de muestra](#user-content-e06-evaluacion-economica-fuera-de-muestra)
  - [E06.01 — Comparación de estrategias OOS](#user-content-e06-01-comparacion-de-estrategias-oos)
  - [E06.02 — Comparación económica temporal](#user-content-e06-02-comparacion-economica-temporal)
  - [E06.03 — Serie económica OOS](#user-content-e06-03-serie-economica-oos)
- [E07 — Deflated Sharpe Ratio](#user-content-e07-deflated-sharpe-ratio)
  - [E07.01 — DSR en descubrimiento](#user-content-e07-01-dsr-en-descubrimiento)
  - [E07.02 — DSR en descubrimiento y OOS](#user-content-e07-02-dsr-en-descubrimiento-y-oos)
- [E08 — Resultado PBO](#user-content-e08-resultado-pbo)
- [E09 — Validación fuera de muestra](#user-content-e09-validacion-fuera-de-muestra)
  - [E09.01 — Protocolo de validación](#user-content-e09-01-protocolo-de-validacion)
  - [E09.02 — Resultados predictivos OOS](#user-content-e09-02-resultados-predictivos-oos)

<a id="e01-resultados-del-cribado-univariante"></a>

## E01 — Resultados del cribado univariante

Archivo: E01_resultados_cribado_univariante.csv

Dimensiones: 78 registros × 13 campos.

Unidad de registro: Experimento univariante.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Integra la capacidad predictiva individual, la inferencia estadística, la multiplicidad, las sombras y la estabilidad. Es necesario para justificar el cribado inicial y la continuidad hacia el análisis multivariante.

78 experimentos: 71 incorporados a la explotación consolidada y siete conservados por trazabilidad.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Característica | Texto | Texto / identificador | Identificador del predictor. |
| N | Entero | Recuento / índice | Número de observaciones efectivas. |
| IC Spearman | Real | [−1, 1] | Correlación de Spearman entre predictor y objetivo. |
| t HAC | Real | Adimensional | Estadístico de contraste del IC con corrección HAC. |
| p-valor IC | Real | [0, 1] | P-valor nominal del contraste del IC. |
| p ajustado BH | Real | [0, 1] | P-valor ajustado mediante Benjamini–Hochberg. |
| BH 5% | Booleano | True/False | Significación con FDR del 5 %. |
| BH 10% | Booleano | True/False | Significación con FDR del 10 %. |
| p sombras | Real | [0, 1] | P-valor empírico frente a sombras. |
| Supera P95 | Booleano | True/False | Superación del percentil 95 de las magnitudes de IC de las sombras. |
| Estabilidad | Booleano | True/False | Cumplimiento de la consistencia temporal del signo del IC. |
| Selección 5% | Booleano | True/False | Selección conjunta en el escenario BH 5 %. |
| Selección 10% | Booleano | True/False | Selección conjunta en el escenario BH 10 %. |

**Particularidades**

Los valores ausentes corresponden a resultados no disponibles o no evaluados; no equivalen a resultados negativos.

Se observan valores ausentes en 6 campos. No deben interpretarse automáticamente como cero o falso.

[Volver al índice](#user-content-indice-entregables)

<a id="e02-catalogo-definitivo-de-caracteristicas"></a>

## E02 — Catálogo definitivo de características

Archivo: E02_catalogo_definitivo_caracteristicas.csv

Dimensiones: 78 registros × 35 campos.

Unidad de registro: Experimento univariante.

Ámbito temporal: Descubrimiento y validación OOS de compuestos.

**Contexto y finalidad**

Integra la trayectoria de cada característica desde el cribado hasta la composición congelada. Permite justificar selección y descarte sin atribuir a los integrantes la evidencia OOS de sus compuestos.

78 experimentos del universo inicial, incluidos los no consolidados.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| identificador_experimento | Texto | Texto / identificador | Identificador original del experimento. |
| codigo_h5 | Texto | Texto / identificador | Código normalizado del predictor con horizonte H5. |
| familia_caracteristica | Texto | Texto / identificador | Familia del predictor. |
| denominacion_academica | Texto | Texto / identificador | Denominación descriptiva académica. |
| estado_final | Texto | Categoría / identificador | Clasificación final del predictor. |
| motivo_seleccion_descarte | Texto | Categoría / identificador | Motivo de selección o descarte. |
| integrante_modelo_congelado | Booleano | True/False | Pertenencia a algún compuesto congelado. |
| compuestos_congelados | Texto | Categoría / identificador | Identificadores o alias de compuestos congelados que lo contienen. |
| evidencia_oos_compuestos | Texto | Categoría / identificador | Evidencia predictiva OOS de los compuestos asociados. |
| robustez_definitiva_compuestos | Texto | Categoría / identificador | Dictamen de robustez de los compuestos asociados. |
| robustez_individual_definitiva | Texto | Categoría / identificador | Estado de evaluación individual definitiva. |
| incluido_explotacion | Booleano | True/False | Inclusión en la explotación consolidada. |
| caracteristica_viabilidad | Texto | Texto / identificador | Identificador del predictor en el registro de viabilidad. |
| codigo_caracteristica | Texto | Texto / identificador | Código de característica en el catálogo de origen. |
| observaciones_descubrimiento_viabilidad | Real | Adimensional | Observaciones disponibles en descubrimiento para viabilidad. |
| viable_temporal | Booleano | True/False | Cumplimiento de viabilidad temporal. |
| motivo_no_viabilidad_temporal | Real | Adimensional | Motivo de falta de viabilidad temporal. |
| p_valor_hac_original | Real | [0, 1] | P-valor nominal HAC. |
| p_valor_ajustado_bh | Real | [0, 1] | P-valor ajustado por BH. |
| evidencia_bh_05 | Booleano | True/False | Evidencia BH al 5 %. |
| evidencia_bh_10 | Booleano | True/False | Evidencia BH al 10 %. |
| supera_criba_metodologica | Booleano | True/False | Cumplimiento del cribado metodológico. |
| motivo_exclusion_metodologica | Real | Adimensional | Motivo de exclusión metodológica. |
| supera_criterio_sombras | Booleano | True/False | Cumplimiento del contraste frente a sombras. |
| supera_criterio_estabilidad | Booleano | True/False | Cumplimiento de estabilidad temporal. |
| seleccion_bh_05_m10 | Booleano | True/False | Selección BH 5 % en módulo 10. |
| seleccion_bh_10_m10 | Booleano | True/False | Selección BH 10 % en módulo 10. |
| caracteristica_conservada | Texto | Categoría / identificador | Predictor retenido en la comparación intrafamiliar. |
| correlacion_redundancia | Real | [0, 1] | Magnitud de correlación de Spearman usada para redundancia. |
| ic_caracteristica_excluida | Real | [−1, 1] | IC del predictor excluido. |
| ic_caracteristica_conservada | Real | [−1, 1] | IC del predictor conservado. |
| exclusion_intrafamiliar | Booleano | True/False | Indicador de exclusión intrafamiliar. |
| compuestos_seleccionados_fase2 | Texto | Categoría / identificador | Compuestos seleccionados en Fase 2 que incluyen el predictor. |
| integrante_seleccion_fase2 | Booleano | True/False | Pertenencia a la selección de Fase 2. |
| numero_compuestos | Entero | Recuento / índice | Número de compuestos seleccionados que lo incluyen. |

**Particularidades**

La evidencia OOS de los compuestos no acredita individualmente sus integrantes. Los campos ausentes no se imputan.

Se observan valores ausentes en 26 campos. No deben interpretarse automáticamente como cero o falso.

[Volver al índice](#user-content-indice-entregables)

<a id="e03-agrupaciones-e-indicadores-compuestos"></a>

## E03 — Agrupaciones e indicadores compuestos

<a id="e03-01-composicion-de-agrupaciones"></a>

### E03.01 — Composición de agrupaciones

Archivo: E03_01_composicion_agrupaciones.csv

Dimensiones: 61 registros × 10 campos.

Unidad de registro: Característica por escenario y agrupación.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Expone la estructura económica y estadística de las agrupaciones y sus pesos. Es necesaria para reconstruir los compuestos y explicar la reducción de redundancia.

61 asignaciones de características entre los escenarios BH.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Escenario | Texto | Categoría / identificador | Escenario de selección BH. |
| Característica | Texto | Texto / identificador | Código de la característica. |
| Familia | Texto | Categoría / identificador | Familia del predictor. |
| Categoría económica | Texto | Categoría / identificador | Categoría económica asignada. |
| Clúster original | Entero | Recuento / índice | Identificador del clúster previo a reconciliación. |
| Agrupación | Texto | Categoría / identificador | Identificador de agrupación reconciliada. |
| Denominación | Texto | Categoría / identificador | Nombre descriptivo de la agrupación. |
| Orientación | Entero | −1, +1 | Signo de orientación económica. |
| Peso individual | Real | Proporción / escala unitaria | Peso individual dentro del compuesto. |
| Peso con signo | Real | Proporción / escala unitaria | Peso individual multiplicado por la orientación. |

<a id="e03-02-comparacion-predictiva-agregada"></a>

### E03.02 — Comparación predictiva agregada

Archivo: E03_02_comparacion_predictiva.csv

Dimensiones: 4 registros × 13 campos.

Unidad de registro: Escenario y ámbito de evaluación.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Resume la comparación de compuestos frente a su mejor integrante. Permite valorar si la agregación aporta capacidad predictiva.

Cuatro combinaciones de escenario y ámbito.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Escenario | Texto | Categoría / identificador | Escenario BH. |
| Ámbito de evaluación | Texto | Categoría / identificador | Ámbito de evaluación. |
| Comparaciones | Entero | Recuento / índice | Número de comparaciones realizadas. |
| Evaluables | Entero | Recuento / índice | Comparaciones evaluables. |
| No evaluables | Entero | Recuento / índice | Comparaciones no evaluables. |
| IC medio compuesto | Real | [−1, 1] | Media del IC de los compuestos. |
| IC medio mejor integrante | Real | [−1, 1] | Media del IC de los mejores integrantes. |
| Diferencia IC media | Real | Adimensional | Media de la diferencia de IC. |
| Diferencia IC mediana | Real | Adimensional | Mediana de la diferencia de IC. |
| Compuesto superior | Entero | Recuento / índice | Comparaciones favorables al compuesto. |
| Igualdad | Entero | Recuento / índice | Comparaciones con igualdad. |
| Integrante superior | Entero | Recuento / índice | Comparaciones favorables al integrante. |
| Compuesto no inferior (%) | Real | [0, 100] % | Porcentaje de comparaciones evaluables donde el compuesto no es inferior. |

<a id="e03-03-mda-sombras-y-seleccion"></a>

### E03.03 — MDA, sombras y selección

Archivo: E03_03_mda_sombras_seleccion.csv

Dimensiones: 139 registros × 23 campos.

Unidad de registro: Unidad candidata por escenario y representación.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Integra importancia por perturbación (MDA), estabilidad por bloques y contraste frente a sombras. Es necesaria para explicar la selección de unidades candidatas.

139 unidades evaluadas en las distintas representaciones y escenarios.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Escenario | Texto | Categoría / identificador | Escenario BH. |
| Representación | Texto | Categoría / identificador | Tipo de representación del predictor o compuesto. |
| Identificador clúster | Texto | Texto / identificador | Identificador del clúster o unidad. |
| Integrantes | Texto | Texto / identificador | Características integrantes. |
| Número integrantes | Entero | Recuento / índice | Número de integrantes. |
| Bloques totales | Entero | Recuento / índice | Número total de bloques. |
| Bloques evaluables | Entero | Recuento / índice | Número de bloques evaluables. |
| Bloques positivos | Entero | Recuento / índice | Número de bloques con MDA positiva. |
| MDA media sin sombras | Real | Adimensional | MDA media en evaluación sin sombras. |
| MDA media | Real | Adimensional | MDA media de la evaluación con sombras. |
| MDA mediana | Real | Adimensional | Mediana de MDA. |
| Desviación típica MDA | Real | Adimensional | Desviación típica de MDA. |
| MDA media sombras | Real | Adimensional | Media de MDA de las sombras. |
| P95 sombras | Real | Adimensional | Percentil 95 de MDA de sombras. |
| MDA positiva | Booleano | True/False | Indicador de MDA positiva. |
| Mayoría bloques | Booleano | True/False | Cumplimiento de mayoría de bloques positivos. |
| Supera P95 | Booleano | True/False | Superación de la referencia P95. |
| Robustez acreditada | Booleano | True/False | Indicador de robustez según criterios de esta fase. |
| Clasificación | Texto | Categoría / identificador | Clasificación de la unidad. |
| Selección definitiva | Booleano | True/False | Indicador de selección definitiva. |
| Selección exploratoria | Booleano | True/False | Indicador de selección exploratoria. |
| Selección continuidad | Booleano | True/False | Indicador de selección para continuidad. |
| Ranking MDA | Entero | Recuento / índice | Posición en la ordenación MDA. |

<a id="e03-04-comparacion-individual-de-compuestos"></a>

### E03.04 — Comparación individual de compuestos

Archivo: E03_04_comparacion_individual_compuestos.csv

Dimensiones: 415 registros × 20 campos.

Unidad de registro: Comparación por escenario, partición y compuesto.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Conserva el detalle de las comparaciones que sustentan el resumen agregado. Permite comprobar que el mejor integrante se elige con entrenamiento y se compara en evaluación.

415 comparaciones; no equivalen a 415 compuestos distintos.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Escenario | Texto | Categoría / identificador | Escenario BH. |
| Partición CPCV | Texto | Texto / identificador | Identificador de partición CPCV. |
| Compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| Tipo de compuesto | Texto | Categoría / identificador | Clasificación del tipo de compuesto. |
| Número de integrantes | Entero | Recuento / índice | Número de integrantes. |
| Compuesto unitario | Booleano | True/False | Indicador de compuesto de un solo integrante. |
| Mejor integrante | Texto | Texto / identificador | Predictor con mejor IC absoluto en entrenamiento. |
| Familia del mejor integrante | Texto | Categoría / identificador | Familia del mejor integrante. |
| IC absoluto entrenamiento | Real | [0, 1] | Magnitud del IC del integrante en entrenamiento. |
| Ámbito de evaluación | Texto | Categoría / identificador | Ámbito de evaluación de la comparación. |
| Observaciones | Entero | Recuento / índice | Número de observaciones de evaluación. |
| IC compuesto | Real | [−1, 1] | IC del compuesto. |
| IC mejor integrante | Real | [−1, 1] | IC del mejor integrante. |
| Diferencia IC | Real | Adimensional | IC del compuesto menos IC del integrante. |
| Estado compuesto | Texto | Categoría / identificador | Estado de evaluación del compuesto. |
| Estado integrante | Texto | Categoría / identificador | Estado de evaluación del integrante. |
| Evaluable | Booleano | True/False | Indicador de comparación evaluable. |
| Resultado comparativo | Texto | Categoría / identificador | Resultado de la comparación. |
| Selección exclusiva entrenamiento | Booleano | True/False | Indicador de selección del integrante solo con entrenamiento. |
| Utilización OOS reservado | Booleano | True/False | Indicador de utilización del OOS reservado. |

**Particularidades**

La selección del mejor integrante se realiza exclusivamente en entrenamiento; el OOS reservado no interviene.

[Volver al índice](#user-content-indice-entregables)

<a id="e04-evaluacion-y-seleccion-de-modelos"></a>

## E04 — Evaluación y selección de modelos

<a id="e04-01-resultados-predictivos"></a>

### E04.01 — Resultados predictivos

Archivo: E04_01_resultados_predictivos.csv

Dimensiones: 6 registros × 9 campos.

Unidad de registro: Modelo.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Compara las métricas predictivas de los modelos candidatos y señala el elegido. Es necesario para contextualizar la selección del modelo.

Seis modelos evaluados.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Modelo | Texto | Categoría / identificador | Identificador del modelo. |
| Observaciones | Entero | Recuento / índice | Número de observaciones de evaluación. |
| IC Spearman | Real | [−1, 1] | Correlación de Spearman entre predicción y objetivo. |
| Correlación Pearson | Real | [−1, 1] | Correlación lineal de Pearson. |
| RMSE | Real | Adimensional | Raíz del error cuadrático medio. |
| MAE | Real | Adimensional | Error absoluto medio. |
| R2 referencia entrenamiento | Real | Adimensional | Coeficiente de determinación respecto a la referencia de entrenamiento. |
| Acierto de signo | Real | [0, 1] | Proporción de signos correctamente predichos. |
| Modelo seleccionado | Booleano | True/False | Indicador de modelo seleccionado. |

<a id="e04-02-ic-por-bloque"></a>

### E04.02 — IC por bloque

Archivo: E04_02_ic_por_bloque.csv

Dimensiones: 8 registros × 7 campos.

Unidad de registro: Bloque temporal.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Muestra el comportamiento predictivo de cada modelo por bloque. Es necesario para estudiar la consistencia temporal y sustentar las comparaciones pareadas.

Ocho bloques de evaluación.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Bloque | Texto | Categoría / identificador | Identificador del bloque. |
| Combinación univariante | Real | [−1, 1] | IC de la combinación univariante. |
| OLS | Real | [−1, 1] | IC de mínimos cuadrados ordinarios. |
| Ridge | Real | [−1, 1] | IC del modelo Ridge. |
| LightGBM | Real | [−1, 1] | IC de LightGBM. |
| GAM | Real | [−1, 1] | IC del modelo aditivo generalizado. |
| Huber | Real | [−1, 1] | IC de la regresión Huber. |

<a id="e04-03-contrastes-de-la-escalera"></a>

### E04.03 — Contrastes de la escalera

Archivo: E04_03_contrastes_escalera.csv

Dimensiones: 3 registros × 30 campos.

Unidad de registro: Contraste entre modelos.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Documenta los contrastes pareados y las decisiones de promoción de complejidad. Permite justificar la selección del modelo sin depender únicamente del IC agregado.

Tres contrastes de la escalera de modelos.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Contraste | Texto | Categoría / identificador | Identificador del contraste. |
| Carácter | Texto | Categoría / identificador | Carácter del contraste. |
| Escalón | Entero | Recuento / índice | Escalón de la comparación. |
| Modelo referencia | Texto | Categoría / identificador | Modelo de referencia. |
| Modelo candidato | Texto | Categoría / identificador | Modelo candidato. |
| Bloques comparados | Entero | Recuento / índice | Número de bloques comparados. |
| IC medio referencia | Real | [−1, 1] | IC medio de la referencia. |
| IC medio candidato | Real | [−1, 1] | IC medio del candidato. |
| Diferencia IC media | Real | Adimensional | Media de diferencias de IC. |
| Diferencia IC mediana | Real | Adimensional | Mediana de diferencias de IC. |
| Desviación diferencias | Real | Adimensional | Desviación típica de diferencias. |
| Error estándar | Real | Adimensional | Error estándar de la diferencia media. |
| Victorias | Entero | Recuento / índice | Bloques favorables al candidato. |
| Derrotas | Entero | Recuento / índice | Bloques desfavorables al candidato. |
| Empates | Entero | Recuento / índice | Bloques con empate. |
| Proporción victorias | Real | [0, 1] | Proporción de victorias. |
| Estadístico t | Real | Adimensional | Estadístico t del contraste pareado. |
| Grados de libertad | Entero | Recuento / índice | Grados de libertad del contraste. |
| p-valor | Real | [0, 1] | P-valor del contraste. |
| IC95 inferior | Real | Adimensional | Límite inferior del intervalo de confianza del 95 %. |
| IC95 superior | Real | Adimensional | Límite superior del intervalo de confianza del 95 %. |
| Evaluable | Booleano | True/False | Indicador de contraste evaluable. |
| Cumple mayoría | Booleano | True/False | Cumplimiento de mayoría de victorias. |
| Cumple mejora media | Booleano | True/False | Cumplimiento de mejora media. |
| Cumple significación | Booleano | True/False | Cumplimiento de significación. |
| Cumple promoción | Booleano | True/False | Cumplimiento conjunto de promoción. |
| Promoción aplicada | Booleano | True/False | Indicador de promoción efectivamente aplicada. |
| Estado | Texto | Categoría / identificador | Estado del contraste o decisión. |
| Motivo | Texto | Categoría / identificador | Motivo de la decisión. |
| Modelo ganador | Booleano | True/False | Modelo retenido tras el contraste. |

<a id="e04-04-puerta-de-skill"></a>

### E04.04 — Puerta de skill

Archivo: E04_04_puerta_skill.csv

Dimensiones: 4 registros × 7 campos.

Unidad de registro: Criterio de aceptación predictiva.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Resume los criterios de capacidad predictiva exigidos al modelo. Es necesaria para distinguir la selección relativa de la acreditación de skill.

Cuatro criterios registrados.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Identificador criterio | Texto | Categoría / identificador | Identificador del criterio. |
| Criterio | Texto | Categoría / identificador | Descripción del criterio. |
| Carácter | Texto | Categoría / identificador | Carácter metodológico del criterio. |
| Resultado | Real | Adimensional | Resultado observado. |
| Referencia | Texto | Categoría / identificador | Referencia o umbral de comparación. |
| Superado | Booleano | True/False | Indicador de superación. |
| Estado | Texto | Categoría / identificador | Estado de evaluación. |

<a id="e04-05-contraste-frente-a-sombras"></a>

### E04.05 — Contraste frente a sombras

Archivo: E04_05_contraste_sombras.csv

Dimensiones: 2 registros × 9 campos.

Unidad de registro: Modalidad de contraste.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Compara el IC del candidato con la distribución nula de modelos sombra. Permite documentar la evidencia frente al azar y distinguir el contraste principal del diagnóstico.

Dos modalidades de contraste.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Contraste | Texto | Categoría / identificador | Identificador del contraste. |
| Carácter | Texto | Categoría / identificador | Carácter metodológico. |
| Réplicas | Entero | Recuento / índice | Número de réplicas sombra. |
| IC candidato | Real | [−1, 1] | IC del modelo candidato. |
| IC medio sombras | Real | [−1, 1] | IC medio de las sombras. |
| P95 sombras | Real | Adimensional | Percentil 95 de IC de sombras. |
| Margen sobre P95 | Real | Adimensional | Diferencia entre IC candidato y P95. |
| Sombras iguales o superiores | Entero | Recuento / índice | Número de sombras con IC igual o superior. |
| Criterio superado | Booleano | True/False | Indicador de superación del criterio. |

[Volver al índice](#user-content-indice-entregables)

<a id="e05-analisis-de-estabilidad-shap"></a>

## E05 — Análisis de estabilidad SHAP

<a id="e05-01-curvas-de-dependencia-por-bloque"></a>

### E05.01 — Curvas de dependencia por bloque

Archivo: E05_01_curvas_dependencia_bloques.csv

Dimensiones: 3.200 registros × 12 campos.

Unidad de registro: Bloque, compuesto y punto de malla.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Recoge las curvas SHAP originales por bloque. Es necesaria para representar y comparar la forma de la relación explicativa entre periodos.

3.200 puntos: cuatro compuestos, ocho bloques y 100 puntos por curva.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| bloque_id | Texto | Categoría / identificador | Identificador del bloque. |
| compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| alias | Texto | Categoría / identificador | Alias del compuesto. |
| punto_malla | Entero | Recuento / índice | Índice del punto de malla. |
| valor_compuesto | Real | Adimensional | Valor del compuesto en la malla. |
| valor_shap | Real | Adimensional | Valor SHAP de la curva. |
| shap_mediano | Real | Adimensional | Mediana de valores SHAP. |
| shap_q25 | Real | Adimensional | Primer cuartil de valores SHAP. |
| shap_q75 | Real | Adimensional | Tercer cuartil de valores SHAP. |
| pendiente | Real | Adimensional | Pendiente de la curva. |
| intercepto_curva | Real | Adimensional | Intercepto de la curva. |
| numero_particiones | Entero | Recuento / índice | Número de particiones que contribuyen. |

<a id="e05-02-estabilidad-de-pendientes"></a>

### E05.02 — Estabilidad de pendientes

Archivo: E05_02_estabilidad_pendientes.csv

Dimensiones: 8 registros × 15 campos.

Unidad de registro: Nivel de agregación y compuesto.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Resume la variación y dirección de las pendientes SHAP. Es necesaria para caracterizar la estabilidad direccional de las relaciones explicativas.

Ocho registros correspondientes a los niveles de agregación y cuatro compuestos.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| nivel | Texto | Categoría / identificador | Nivel de agregación. |
| compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| alias | Texto | Categoría / identificador | Alias del compuesto. |
| unidades | Entero | Recuento / índice | Número de unidades evaluadas. |
| pendiente_media | Real | Adimensional | Media de pendientes. |
| pendiente_mediana | Real | Adimensional | Mediana de pendientes. |
| pendiente_desviacion | Real | Adimensional | Desviación típica de pendientes. |
| pendiente_minima | Real | Adimensional | Pendiente mínima. |
| pendiente_maxima | Real | Adimensional | Pendiente máxima. |
| coeficiente_variacion | Real | Adimensional | Coeficiente de variación de pendientes. |
| pendientes_positivas | Entero | Recuento / índice | Número de pendientes positivas. |
| pendientes_negativas | Entero | Recuento / índice | Número de pendientes negativas. |
| pendientes_nulas | Entero | Recuento / índice | Número de pendientes nulas. |
| signo_constante | Booleano | True/False | Indicador de constancia del signo. |
| sentido_relacion | Texto | Categoría / identificador | Sentido de la relación. |

<a id="e05-03-dispersion-funcional"></a>

### E05.03 — Dispersión funcional

Archivo: E05_03_dispersion_funcional.csv

Dimensiones: 8 registros × 8 campos.

Unidad de registro: Nivel de agregación y compuesto.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Cuantifica la separación entre curvas SHAP, complementando el análisis de pendientes. Permite comparar estabilidad funcional relativa.

Ocho registros para los niveles de agregación y cuatro compuestos.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| nivel | Texto | Categoría / identificador | Nivel de agregación. |
| compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| alias | Texto | Categoría / identificador | Alias del compuesto. |
| unidades | Entero | Recuento / índice | Número de unidades evaluadas. |
| puntos_malla | Entero | Recuento / índice | Número de puntos de malla. |
| dispersion_funcional_rmse | Real | Adimensional | Dispersión cuadrática media de las curvas. |
| magnitud_curva_media_rms | Real | Adimensional | Magnitud cuadrática media de la curva media. |
| dispersion_funcional_relativa | Real | Adimensional | Dispersión funcional relativa a la magnitud de la curva media. |

<a id="e05-04-curvas-shap-de-sombras"></a>

### E05.04 — Curvas SHAP de sombras

Archivo: E05_04_curvas_sombras.csv

Dimensiones: 1.120.000 registros × 6 campos.

Unidad de registro: Réplica, partición, compuesto y punto de malla.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Conserva las curvas de referencia generadas con sombras. Es necesaria para representar la variabilidad nula y contrastar las curvas originales.

1.120.000 puntos de curvas sombra, desglosados por réplica, partición, compuesto y malla.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| replica_id | Texto | Categoría / identificador | Identificador de réplica sombra. |
| particion_id | Texto | Categoría / identificador | Identificador de partición. |
| compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| punto_malla | Entero | Recuento / índice | Índice del punto de malla. |
| valor_compuesto | Real | Adimensional | Valor del compuesto en la malla. |
| valor_shap | Real | Adimensional | Valor SHAP de la sombra. |

**Particularidades**

El número de filas excede el límite de una hoja de Calc (1.048.576); utilizar lectura programática para el dataset completo.

<a id="e05-05-contraste-de-estabilidad-frente-a-sombras"></a>

### E05.05 — Contraste de estabilidad frente a sombras

Archivo: E05_05_contraste_sombras.csv

Dimensiones: 16 registros × 17 campos.

Unidad de registro: Compuesto y métrica.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Compara las métricas SHAP originales con las referencias empíricas de sombras. Permite explicar la evidencia favorable de estabilidad e importancia.

16 contrastes: cuatro compuestos por cuatro métricas.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| alias | Texto | Categoría / identificador | Alias del compuesto. |
| metrica | Texto | Categoría / identificador | Código de la métrica. |
| nombre_metrica | Texto | Categoría / identificador | Nombre descriptivo de la métrica. |
| valor_original | Real | Adimensional | Valor observado en el compuesto original. |
| media_sombras | Real | Adimensional | Media de la métrica en sombras. |
| mediana_sombras | Real | Adimensional | Mediana de la métrica en sombras. |
| percentil_referencia | Entero | Recuento / índice | Percentil usado como referencia. |
| valor_referencia | Real | Adimensional | Valor del percentil de referencia. |
| sentido_contraste | Texto | Categoría / identificador | Dirección favorable del contraste. |
| margen_favorable | Real | Adimensional | Margen favorable respecto a la referencia. |
| sombras_evaluables | Entero | Recuento / índice | Número de sombras evaluables. |
| sombras_no_evaluables | Entero | Recuento / índice | Número de sombras no evaluables. |
| sombras_iguales_o_mejores | Entero | Recuento / índice | Número de sombras iguales o mejores que el original. |
| evaluable | Booleano | True/False | Indicador de contraste evaluable. |
| superado | Booleano | True/False | Indicador de superación. |
| estado | Texto | Categoría / identificador | Estado del contraste. |

<a id="e05-06-evaluacion-final-shap"></a>

### E05.06 — Evaluación final SHAP

Archivo: E05_06_evaluacion_final_shap.csv

Dimensiones: 4 registros × 13 campos.

Unidad de registro: Compuesto.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Integra importancia, estabilidad direccional, dispersión y contrastes frente a sombras. Es necesaria para sintetizar la evidencia explicativa de cada compuesto.

Cuatro compuestos evaluados.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| compuesto | Texto | Categoría / identificador | Identificador del compuesto. |
| alias | Texto | Categoría / identificador | Alias del compuesto. |
| importancia_shap | Real | Adimensional | Importancia SHAP del compuesto. |
| consistencia_direccional | Real | [0, 1] | Consistencia de la dirección de las pendientes. |
| coeficiente_variacion | Real | Adimensional | Coeficiente de variación de pendientes. |
| dispersion_funcional_relativa | Real | Adimensional | Dispersión funcional relativa. |
| contrastes | Entero | Recuento / índice | Número de contrastes previstos. |
| contrastes_evaluables | Entero | Recuento / índice | Número de contrastes evaluables. |
| contrastes_superados | Entero | Recuento / índice | Número de contrastes superados. |
| importancia_relativa | Real | [0, 1] | Importancia relativa del compuesto. |
| estabilidad_direccional_completa | Booleano | True/False | Indicador de estabilidad direccional completa. |
| contraste_sombras_completo | Booleano | True/False | Indicador de superación completa del contraste frente a sombras. |
| evidencia_favorable | Booleano | True/False | Indicador conjunto de evidencia favorable. |

**Particularidades**

La estabilidad explicativa de una combinación lineal no acredita por sí sola robustez predictiva.

[Volver al índice](#user-content-indice-entregables)

<a id="e06-evaluacion-economica-fuera-de-muestra"></a>

## E06 — Evaluación económica fuera de muestra

<a id="e06-01-comparacion-de-estrategias-oos"></a>

### E06.01 — Comparación de estrategias OOS

Archivo: E06_01_comparacion_estrategias_OOS.csv

Dimensiones: 2 registros × 14 campos.

Unidad de registro: Estrategia.

Ámbito temporal: Validación OOS.

**Contexto y finalidad**

Resume rentabilidad, riesgo, exposición y costes de SMART y DUMMY. Es necesaria para comparar la utilidad económica fuera de muestra.

Dos estrategias: SMART y DUMMY.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| estrategia | Texto | Categoría / identificador | Identificador de estrategia. |
| inicio_inversion | Fecha | AAAA-MM-DD | Fecha inicial de inversión. |
| fin_inversion | Fecha | AAAA-MM-DD | Fecha final de inversión. |
| observaciones | Entero | Recuento / índice | Número de observaciones. |
| capital_inicial | Real | Capital normalizado | Capital al inicio. |
| capital_final | Real | Capital normalizado | Capital al final. |
| rentabilidad_acumulada | Real | Proporción / escala unitaria | Rentabilidad acumulada. |
| rentabilidad_anualizada | Real | Proporción / escala unitaria | Rentabilidad anualizada. |
| volatilidad_anualizada | Real | Proporción / escala unitaria | Volatilidad anualizada. |
| sharpe_neto | Real | Adimensional | Ratio de Sharpe neto. |
| max_drawdown | Real | Proporción / escala unitaria | Máxima caída desde un máximo patrimonial. |
| exposicion_media_absoluta | Real | Proporción / escala unitaria | Media de la exposición absoluta. |
| turnover_acumulado | Real | Proporción / escala unitaria | Rotación acumulada de posiciones. |
| costes_acumulados | Real | Proporción / escala unitaria | Costes acumulados de negociación. |

<a id="e06-02-comparacion-economica-temporal"></a>

### E06.02 — Comparación económica temporal

Archivo: E06_02_comparacion_descubrimiento_OOS.csv

Dimensiones: 4 registros × 4 campos.

Unidad de registro: Métrica económica.

Ámbito temporal: Descubrimiento y OOS.

**Contexto y finalidad**

Contrasta las métricas económicas de descubrimiento y validación. Es necesaria para contextualizar su evolución temporal.

Cuatro métricas económicas comparadas.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| metrica | Texto | Categoría / identificador | Nombre de la métrica. |
| descubrimiento | Real | Adimensional | Valor en descubrimiento. |
| oos | Real | Adimensional | Valor en OOS. |
| variacion_absoluta | Real | Adimensional | Diferencia entre OOS y descubrimiento. |

**Particularidades**

Comparabilidad parcial: descubrimiento CPCV y validación walk-forward.

<a id="e06-03-serie-economica-oos"></a>

### E06.03 — Serie económica OOS

Archivo: E06_03_serie_economica_OOS.csv

Dimensiones: 173 registros × 25 campos.

Unidad de registro: Periodo operativo.

Ámbito temporal: Validación OOS.

**Contexto y finalidad**

Recoge predicciones, posiciones, retornos, costes y patrimonio de las estrategias. Es necesaria para reconstruir la evolución patrimonial y explicar las métricas agregadas.

173 periodos operativos disponibles en la serie exportada.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| fecha_inicio | Fecha | AAAA-MM-DD | Fecha inicial del periodo. |
| fecha_fin | Fecha | AAAA-MM-DD | Fecha final del periodo. |
| id_unidad | Texto | Categoría / identificador | Identificador de unidad predictiva. |
| id_ventana | Texto | Categoría / identificador | Identificador de ventana walk-forward. |
| anio | Entero | Año | Año asociado a la ventana. |
| fecha_reentrenamiento | Fecha | AAAA-MM-DD | Fecha de reentrenamiento. |
| indice_historico | Entero | Recuento / índice | Índice de la observación en el histórico. |
| prediccion | Real | Adimensional | Predicción del modelo. |
| objetivo_realizado | Real | Adimensional | Valor realizado del objetivo normalizado. |
| retorno_objetivo | Real | Proporción / escala unitaria | Retorno realizado del instrumento objetivo. |
| percentil_smart | Real | [0, 1] | Percentil histórico de la predicción SMART. |
| posicion_smart | Real | Proporción / escala unitaria | Posición de SMART. |
| calentamiento | Booleano | True/False | Indicador de periodo de calentamiento. |
| posicion_dummy | Real | Proporción / escala unitaria | Posición de DUMMY. |
| turnover_smart | Real | Proporción / escala unitaria | Rotación de SMART. |
| coste_smart | Real | Proporción / escala unitaria | Coste de negociación de SMART. |
| retorno_bruto_smart | Real | Proporción / escala unitaria | Retorno bruto de SMART. |
| retorno_neto_smart | Real | Proporción / escala unitaria | Retorno neto de SMART. |
| patrimonio_smart | Real | Capital normalizado | Patrimonio de SMART. |
| turnover_dummy | Real | Proporción / escala unitaria | Rotación de DUMMY. |
| coste_dummy | Real | Proporción / escala unitaria | Coste de negociación de DUMMY. |
| retorno_bruto_dummy | Real | Proporción / escala unitaria | Retorno bruto de DUMMY. |
| retorno_neto_dummy | Real | Proporción / escala unitaria | Retorno neto de DUMMY. |
| patrimonio_dummy | Real | Capital normalizado | Patrimonio de DUMMY. |
| ratio_patrimonial_smart_dummy | Real | Adimensional | Cociente de patrimonios SMART y DUMMY. |

[Volver al índice](#user-content-indice-entregables)

<a id="e07-deflated-sharpe-ratio"></a>

## E07 — Deflated Sharpe Ratio

<a id="e07-01-dsr-en-descubrimiento"></a>

### E07.01 — DSR en descubrimiento

Archivo: E07_01_DSR_descubrimiento.csv

Dimensiones: 3 registros × 17 campos.

Unidad de registro: Escenario de multiplicidad.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Documenta el Deflated Sharpe Ratio y sus parámetros. Es necesario para evaluar el efecto de la multiplicidad y la no normalidad sobre el Sharpe observado.

Tres escenarios de número de intentos.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| escenario | Texto | Categoría / identificador | Identificador del escenario. |
| numero_intentos | Real | Intentos | Número de intentos considerado, efectivo o nominal. |
| observaciones | Entero | Recuento / índice | Número de observaciones. |
| sharpe_semanal_observado | Real | Adimensional | Sharpe observado semanal. |
| sharpe_anualizado_observado | Real | Adimensional | Sharpe observado anualizado. |
| sharpe_referencia_semanal | Real | Adimensional | Sharpe semanal de referencia ajustado por multiplicidad. |
| sharpe_referencia_anualizado | Real | Adimensional | Sharpe anualizado de referencia. |
| desviacion_sharpes | Real | Adimensional | Desviación típica de los Sharpe considerados. |
| asimetria | Real | Adimensional | Asimetría de retornos. |
| curtosis | Real | Adimensional | Curtosis de retornos. |
| estadistico | Real | Adimensional | Estadístico utilizado para el DSR. |
| dsr | Real | [0, 1] | Deflated Sharpe Ratio. |
| umbral | Real | [0, 1] | Umbral de aceptación del DSR. |
| margen_sobre_umbral | Real | Adimensional | Diferencia entre DSR y umbral. |
| superado | Booleano | True/False | Indicador de superación. |
| estado | Texto | Categoría / identificador | Estado de evaluación. |
| caracter | Texto | Categoría / identificador | Carácter metodológico del escenario. |

<a id="e07-02-dsr-en-descubrimiento-y-oos"></a>

### E07.02 — DSR en descubrimiento y OOS

Archivo: E07_02_DSR_descubrimiento_OOS.csv

Dimensiones: 3 registros × 8 campos.

Unidad de registro: Escenario de multiplicidad.

Ámbito temporal: Descubrimiento y OOS.

**Contexto y finalidad**

Compara el DSR en ambos periodos. Es necesario para explicar la persistencia o degradación de la evidencia ajustada por sobreajuste.

Tres escenarios comparables de multiplicidad.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| escenario | Texto | Categoría / identificador | Identificador del escenario. |
| numero_intentos | Real | Intentos | Número de intentos considerado. |
| dsr_descubrimiento | Real | [0, 1] | DSR en descubrimiento. |
| superado_descubrimiento | Booleano | True/False | Superación del umbral en descubrimiento. |
| dsr_oos | Real | [0, 1] | DSR en OOS. |
| superado_oos | Booleano | True/False | Superación del umbral en OOS. |
| variacion_dsr | Real | Adimensional | Diferencia entre DSR OOS y descubrimiento. |
| umbral | Real | [0, 1] | Umbral de aceptación. |

[Volver al índice](#user-content-indice-entregables)

<a id="e08-resultado-pbo"></a>

## E08 — Resultado PBO

Archivo: E08_resultado_PBO.csv

Dimensiones: 1 registros × 13 campos.

Unidad de registro: Evaluación agregada PBO.

Ámbito temporal: Descubrimiento.

**Contexto y finalidad**

Resume la probabilidad de sobreajuste del backtest y sus diagnósticos. Es necesaria para valorar la selección de estrategias dentro del universo comparable.

Un resumen agregado de seis estrategias, ocho bloques y 70 combinaciones.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| estrategias | Entero | Recuento / índice | Número de estrategias comparables. |
| observaciones | Entero | Recuento / índice | Número de observaciones. |
| bloques | Entero | Recuento / índice | Número de bloques. |
| combinaciones | Entero | Recuento / índice | Número de combinaciones de bloques. |
| eventos_sobreajuste | Entero | Recuento / índice | Número de eventos clasificados como sobreajuste. |
| pbo | Real | [0, 1] | Probabilidad de sobreajuste del backtest. |
| umbral | Real | [0, 1] | Umbral máximo de aceptación. |
| margen_favorable | Real | Adimensional | Diferencia favorable entre umbral y PBO. |
| probabilidad_sharpe_negativo | Real | [0, 1] | Proporción de combinaciones con Sharpe fuera de muestra negativo. |
| degradacion_media_sharpe | Real | Adimensional | Degradación media del Sharpe entre entrenamiento y evaluación. |
| frecuencia_seleccion_modelo_final | Real | [0, 1] | Frecuencia de selección del modelo final. |
| superado | Booleano | True/False | Indicador de superación del criterio PBO. |
| estado | Texto | Categoría / identificador | Estado de la evidencia. |

**Particularidades**

La evaluación se limita a las estrategias comparables; no representa todos los intentos registrados.

[Volver al índice](#user-content-indice-entregables)

<a id="e09-validacion-fuera-de-muestra"></a>

## E09 — Validación fuera de muestra

<a id="e09-01-protocolo-de-validacion"></a>

### E09.01 — Protocolo de validación

Archivo: E09_01_protocolo_validacion.csv

Dimensiones: 11 registros × 2 campos.

Unidad de registro: Indicador de control.

Ámbito temporal: Validación OOS.

**Contexto y finalidad**

Documenta la congelación y activación del holdout. Es necesario para acreditar la trazabilidad del protocolo y el consumo de la ejecución reservada.

Once indicadores de control del protocolo.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Indicador | Texto | Identificador | Nombre del indicador de control. |
| Resultado | Texto | Valor heterogéneo | Valor registrado del indicador: identificador, fecha, hash, contador, estado o booleano según el indicador. |

<a id="e09-02-resultados-predictivos-oos"></a>

### E09.02 — Resultados predictivos OOS

Archivo: E09_02_resultados_predictivos_OOS.csv

Dimensiones: 5 registros × 17 campos.

Unidad de registro: Unidad predictiva.

Ámbito temporal: Descubrimiento y OOS.

**Contexto y finalidad**

Compara la capacidad predictiva de las unidades congeladas entre periodos. Es necesario para documentar la persistencia del IC, su significación y degradación.

Cinco unidades: cuatro compuestos y el modelo final.

**Descripción de los campos**

| Campo | Tipo de dato | Dominio o unidad | Descripción |
| --- | --- | --- | --- |
| Unidad | Texto | Categoría / identificador | Alias de la unidad predictiva. |
| Identificador | Texto | Categoría / identificador | Identificador de la unidad. |
| Inicio descubrimiento | Fecha | AAAA-MM-DD | Fecha inicial de descubrimiento. |
| Fin descubrimiento | Fecha | AAAA-MM-DD | Fecha final de descubrimiento. |
| N descubrimiento | Entero | Recuento / índice | Observaciones de descubrimiento. |
| Inicio OOS | Fecha | AAAA-MM-DD | Fecha inicial OOS. |
| Fin OOS | Fecha | AAAA-MM-DD | Fecha final OOS. |
| N OOS | Entero | Recuento / índice | Observaciones OOS. |
| IC descubrimiento | Real | [−1, 1] | IC de Spearman en descubrimiento. |
| IC OOS | Real | [−1, 1] | IC de Spearman en OOS. |
| p-valor descubrimiento | Real | [0, 1] | P-valor nominal en descubrimiento. |
| p-valor OOS | Real | [0, 1] | P-valor nominal en OOS. |
| Variación IC | Real | Adimensional | Diferencia entre IC OOS e IC de descubrimiento. |
| Shrinkage IC | Real | Adimensional | Reducción relativa del IC respecto a descubrimiento. |
| Signo conservado | Booleano | True/False | Indicador de conservación del signo del IC. |
| Significativo descubrimiento | Booleano | True/False | Indicador de significación en descubrimiento. |
| Significativo OOS | Booleano | True/False | Indicador de significación en OOS. |

**Particularidades**

Los p-valores son nominales. Las unidades pueden presentar coberturas temporales distintas.

[Volver al índice](#user-content-indice-entregables)

