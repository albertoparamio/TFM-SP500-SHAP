# WIKI: universo histórico completo hasta 2018

`download --source wiki` carga todas las páginas de WIKI/PRICES, sin filtrar tickers
ni imponer el corte de Yahoo/FRED. El conjunto termina en 2018; una respuesta con
fechas posteriores se rechaza entera, sin recortarla ni alterar valores.

Las páginas se descargan a temporales. Se verifican estructura, columnas, fechas,
cadena de cursores y final de paginación. Después se insertan las tres tablas WIKI
en una única transacción. Un fallo revierte la carga completa. Se conservan nulos,
valores originales y todas las filas; no se interpreta como composición del S&P 500.

Las tablas deben estar vacías. No se actualiza una descarga anterior, no se duplica
el universo y no hay reanudación parcial ni opción --wiki-resume en la CLI actual.
Los temporales se eliminan al finalizar; no se ofrece recuperación desde un archivo
local. La integridad de la paginación no demuestra cobertura económica del proveedor.

La validación usa páginas simuladas y PostgreSQL desechable. No acredita acceso
vigente a Nasdaq ni tiempos/recursos para el universo real completo.
