# Identificación de características predictivas robustas del S&P 500 mediante el análisis de estabilidad SHAP

## Trabajo Final de Máster

- Autor: Alberto Paramio Galisteo
- Universidad: Universitat Oberta de Catalunya (UOC)
- Titulación: Máster Universitario en Ciencia de Datos
- Curso académico: 2026-2027
- Línea de trabajo: 1.A. Inversiones

## Objetivo

Identificar características con capacidad predictiva robusta sobre
el S&P 500 mediante el análisis univariante, la reducción de
redundancia, la modelización multivariante, el análisis de
estabilidad SHAP y la validación temporal fuera de muestra.

## Estructura del repositorio

| Directorio | Contenido |
|---|---|
| aplicaciones/ | Aplicaciones Python, configuraciones, recursos SQL y pruebas. |
| datasets/ | Conjuntos de datos utilizados en la investigación. |
| documentacion/ | Documentación técnica. Memoria pendiente de incorporación. |
| experimentos/ | Registro maestro y trazabilidad experimental. |
| notebooks/ | Notebooks de investigación y datos auxiliares. |
| resultados/ | Resultados experimentales y entregables. |

## Aplicaciones

- TFM_Data_Collector: adquisición de datos.
- TFM_ETL_RawToClean: depuración y transformación de datos.
- TFM_datasets: generación de características y datasets.
- TFM_total: orquestación del proceso de preparación de datos.

## Notebooks de investigación

| Notebook | Finalidad |
|---|---|
| TFM_00 | Ejecución masiva del análisis predictivo univariante. |
| TFM_01 | Análisis predictivo univariante individual. |
| TFM_02 | Explotación de resultados univariantes. |
| TFM_03 | Reducción de redundancia e indicadores compuestos. |
| TFM_04 | Modelización multivariante y estabilidad SHAP. |
| TFM_05 | Validación fuera de muestra (OOS). |
| TFM_06 | Generación de entregables. |

Las [impresiones HTML sin código de entrada](notebooks/html/README.md) permiten consultar los textos y resultados guardados tras descargarlas y abrirlas en un navegador. El índice documenta la ejecución individual de TFM_01 y la procedencia de los demás notebooks.

## Entorno tecnológico

- Ubuntu 24.04 LTS.
- Python 3.12.
- PostgreSQL 16.
- JupyterLab.
- Git y Git LFS.

## Experimento de referencia

experimento_20261214T062119649567Z_345c3a71841a45a6b5ef074dcb699505

El archivo maestro del experimento se encuentra en el directorio
experimentos/ y registra la trazabilidad de las ejecuciones.

## Archivos de gran tamaño

El repositorio utiliza Git LFS para almacenar determinados archivos
de resultados experimentales.

## Estado y licencia

Repositorio académico privado.

Memoria del TFM en proceso de finalización.

La licencia y las condiciones de redistribución de los datos de
terceros están pendientes de determinación.
