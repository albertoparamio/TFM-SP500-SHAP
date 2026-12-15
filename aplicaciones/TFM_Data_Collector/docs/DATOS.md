# Fuentes y catálogo

Catálogo empaquetado `src/tfm_data_collector/download_catalog.json`, versión 2.
Las tres fuentes están conectadas al cargador inicial.

- Yahoo: 22 instrumentos activos: SPY, RSP, IWM, HYG, LQD, IEF, TLT, UUP, GLD,
  XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, ^GSPC, ^SP500TR, ^VIX y ^VIX9D.
- FRED: DGS10, DGS2, T10Y2Y, VIXCLS y VXVCLS.
- WIKI: universo WIKI/PRICES completo, sin selección por símbolos.

Yahoo/FRED sin --symbols usan las entradas activas; la selección explícita permite
otros identificadores. Una fuente desactivada se rechaza. Sin --source se seleccionan
todas las fuentes activas. Las claves y estructura del catálogo se validan antes.

La zona IANA del catálogo no recorta datos ni define sesiones. El corte fijo Yahoo/FRED
es el 21/10/2026 inclusive según la fecha de la observación. WIKI conserva íntegramente
su histórico hasta 2018. No se crean observaciones artificiales hasta la fecha final.
No se filtran festivos o fines de semana, ni se mezcla el calendario con raw.

La selección de datos hasta el corte no equivale a una consulta histórica as_of.
Los valores y metadatos pueden incorporar revisiones posteriores del proveedor.
No se construye composición o ponderación histórica del S&P 500 a partir de WIKI.
