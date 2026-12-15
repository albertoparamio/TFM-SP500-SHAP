# Referencias CSV del TFM

Exportación coherente de solo lectura del 12/12/2026. Los seis CSV conservan columnas, identificadores y tipos originales. `manifest.json` registra recuentos, claves primarias y SHA-256.

Formato PostgreSQL COPY CSV HEADER, UTF-8: NULL sin comillas; cadena vacía entre comillas. No volver a guardar mediante hojas de cálculo.

TFM_total carga el calendario y los cuatro catálogos MODEL al crear una base nueva. El catálogo CLEAN se conserva como referencia, pero lo genera el ETL; no se precarga. No se importa nada a una base existente.
