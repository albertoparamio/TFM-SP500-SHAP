# Impresiones HTML de los notebooks del TFM

Exportadas el 15 de diciembre de 2026 con nbconvert 7.16.6, sin ejecutar celdas ni modificar los notebooks o sus resultados. Se conserva el Markdown y las salidas guardadas; se excluye el código de entrada y sus indicadores de ejecución.

## Consulta

Con acceso autorizado al repositorio privado, abrir uno de los enlaces siguientes, descargar el archivo mediante **Download raw file** y abrir el `.html` descargado en un navegador. GitHub no presenta estos HTML como páginas web en su visor de archivos. También se puede descargar o clonar el repositorio y abrir los archivos de esta carpeta.

Cada HTML incorpora sus estilos, imágenes, informes embebidos y MathJax 3.2.2 (representación SVG de fórmulas), por lo que su contenido se puede consultar sin conexión. Los enlaces originales a otros documentos o rutas locales son referencias complementarias: esos archivos no se incorporan al HTML y pueden requerir el repositorio completo o la ruta original. No se ha activado GitHub Pages ni modificado la privacidad.

## Archivos

Los nombres completos coinciden con los originales, cambiando únicamente `.ipynb` por `.html`.

| HTML | Tamaño (MiB) | Notebook original |
|---|---:|---|
| [TFM_00_Bulk_Analisis_Predictivo_Univariante.html](TFM_00_Bulk_Analisis_Predictivo_Univariante.html) | 2.39 | [IPYNB](../TFM_00_Bulk_Analisis_Predictivo_Univariante.ipynb) |
| [TFM_01_Analisis_Predictivo_Univariante.html](TFM_01_Analisis_Predictivo_Univariante.html) | 5.34 | [IPYNB](../TFM_01_Analisis_Predictivo_Univariante.ipynb) |
| [TFM_02_Explotacion_Resultados_Univariantes.html](TFM_02_Explotacion_Resultados_Univariantes.html) | 18.45 | [IPYNB](../TFM_02_Explotacion_Resultados_Univariantes.ipynb) |
| [TFM_03_Reduccion_Redundancia_Indicadores_Compuestos.html](TFM_03_Reduccion_Redundancia_Indicadores_Compuestos.html) | 15.95 | [IPYNB](../TFM_03_Reduccion_Redundancia_Indicadores_Compuestos.ipynb) |
| [TFM_04_FASE4_Modelizacion_Multivariante_Estabilidad_SHAP.html](TFM_04_FASE4_Modelizacion_Multivariante_Estabilidad_SHAP.html) | 8.37 | [IPYNB](../TFM_04_FASE4_Modelizacion_Multivariante_Estabilidad_SHAP.ipynb) |
| [TFM_05_FASE5_validacion_OOS.html](TFM_05_FASE5_validacion_OOS.html) | 3.73 | [IPYNB](../TFM_05_FASE5_validacion_OOS.ipynb) |
| [TFM_06_FASE6_Entregables.html](TFM_06_FASE6_Entregables.html) | 3.14 | [IPYNB](../TFM_06_FASE6_Entregables.ipynb) |

## Procedencia y particularidades

El experimento maestro de referencia es `345c3a71841a45a6b5ef074dcb699505`. TFM_00 y TFM_02–TFM_06 conservan las referencias originales a ese experimento. TFM_02 corresponde a la ejecución final `EXPLOTACION_SPY_H5_20261214T135321799724Z_a13510252f3f`.

TFM_01 muestra una ejecución individual, modalidad admitida del notebook maestro, sobre `SPY_BVAR_5_H5` del experimento `8640ea21916d458887fa0717d6191309`. Se conserva expresamente esa ejecución y sus resultados; no se presenta como una ejecución del experimento maestro de referencia.

TFM_03 contiene ocho indicadores de progreso interactivos sin estado de widget guardado. Se conserva su salida textual original (incluidos los porcentajes guardados), sin simular ni reconstruir progreso. Se ajusta el contraste de los encabezados de las tablas académicas en el HTML.

Las salidas históricas, advertencias, tablas abreviadas por pandas, textos metodológicos y rutas se reproducen tal como estaban guardados. La exportación no actualiza ni concilia esos contenidos con ejecuciones posteriores.

## Verificación

- Revisión visual por muestreo de los siete HTML: inicio, tablas, figuras y cierre.
- Apertura en Chrome sin conexión: imágenes cargadas y fórmulas sin errores; sin solicitudes HTTP/HTTPS necesarias para la representación.
- Conservación de todas las celdas Markdown y de los bytes de las imágenes PNG de las salidas; ausencia de entradas de código.
- Archivos originales comprobados mediante SHA-256 antes y después.
- Todos los archivos están por debajo de 25 MiB, 50 MiB y 100 MiB: no requieren Git LFS. GitHub advierte por encima de 50 MiB y bloquea archivos superiores a 100 MiB en Git convencional ([documentación](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)).

### Huellas SHA-256 de los notebooks de origen

| Notebook | SHA-256 |
|---|---|
| TFM_00_Bulk_Analisis_Predictivo_Univariante.ipynb | `93f03d5d2861b0d221cae6107ebcc6507948138efae8e58a5e41429363e0af86` |
| TFM_01_Analisis_Predictivo_Univariante.ipynb | `f8ae57a911039cac5c865eb02a37ccfd436f6fb26d674fb4ca3e3985a4afa736` |
| TFM_02_Explotacion_Resultados_Univariantes.ipynb | `70b6f420a240b50cedae8c6c0e39d8fd0a1e06c30c50784b17d7932f6722bf3b` |
| TFM_03_Reduccion_Redundancia_Indicadores_Compuestos.ipynb | `368054f8581e1af107e32c17abdb16eeef927ea23dc0fed4f2692b67b896aee7` |
| TFM_04_FASE4_Modelizacion_Multivariante_Estabilidad_SHAP.ipynb | `695b42cc09a2ac68d26233e29994af57aaf2dfaeb2391dac43951dbfcab076fe` |
| TFM_05_FASE5_validacion_OOS.ipynb | `2f5dcfbfc10dc2bb32146d4f2cbdd6464bbeaa4babf8adc717436e54fe61c632` |
| TFM_06_FASE6_Entregables.ipynb | `b3efd22d40d4125424ee070dd86896060716a2cc9b6acf78e597e457dcd777ad` |
