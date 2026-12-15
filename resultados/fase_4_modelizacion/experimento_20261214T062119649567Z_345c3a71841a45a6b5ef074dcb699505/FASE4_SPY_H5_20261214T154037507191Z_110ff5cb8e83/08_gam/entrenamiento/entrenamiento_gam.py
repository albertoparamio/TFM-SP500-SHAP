
import sys
import json
import warnings

from pathlib import Path

import numpy as np
import pandas as pd
import joblib

from pygam import LinearGAM, s

ruta = Path(sys.argv[1])

with (ruta / "configuracion.json").open() as archivo:
    configuracion = json.load(archivo)

with (ruta / "inventario.json").open() as archivo:
    inventario = json.load(archivo)

parametros_fijos = configuracion["parametros_fijos"]

resultados = []
predicciones = []

for ficha in inventario:

    particion_id = ficha["particion_id"]
    configuracion_id = ficha["configuracion_id"]

    n_splines = ficha["n_splines"]
    lam = ficha["lam"]

    with np.load(
        ruta / ficha["archivo"],
        allow_pickle=False,
    ) as datos:

        X_train = datos["X_train"]
        X_test = datos["X_test"]
        y_train = datos["y_train"]
        indices = datos["indices"]

    terminos = s(
        0,
        n_splines=n_splines,
        spline_order=parametros_fijos["spline_order"],
        lam=lam,
    )

    for j in range(1, X_train.shape[1]):

        terminos += s(
            j,
            n_splines=n_splines,
            spline_order=parametros_fijos["spline_order"],
            lam=lam,
        )

    modelo = LinearGAM(
        terminos,
        fit_intercept=parametros_fijos["fit_intercept"],
        max_iter=parametros_fijos["max_iter"],
        tol=parametros_fijos["tol"],
    )

    with warnings.catch_warnings(record=True) as avisos:

        warnings.simplefilter("always")

        modelo.fit(X_train, y_train)

        y_pred = modelo.predict(X_test)

    diferencias = modelo.logs_.get("diffs", [])

    convergencia = bool(
        len(diferencias) > 0
        and np.isfinite(diferencias[-1])
        and diferencias[-1] < parametros_fijos["tol"]
    )

    assert convergencia, particion_id
    assert np.isfinite(y_pred).all(), particion_id

    nombre_modelo = ficha["nombre_modelo"]

    joblib.dump(
        modelo,
        ruta / nombre_modelo,
    )

    resultados.append({

        "particion_id": particion_id,

        "modelo": "GAM",

        "configuracion_id": configuracion_id,

        "n_splines": n_splines,

        "lam": lam,

        "observaciones_entrenamiento": len(y_train),

        "observaciones_prueba": len(X_test),

        "numero_predictores": X_train.shape[1],

        "numero_coeficientes": len(modelo.coef_),

        "grados_libertad_efectivos": float(
            modelo.statistics_["edof"]
        ),

        "convergencia": convergencia,

        "iteraciones": len(diferencias),

        "advertencias": " | ".join(
            str(aviso.message)
            for aviso in avisos
        ),

        "nombre_modelo": nombre_modelo,

        "estado": "AJUSTADO",

        "utilizacion_objetivo_prueba_externa": False,

        "utilizacion_oos_reservado": False,

    })

    predicciones.extend([

        {

            "particion_id": particion_id,

            "indice_observacion": int(indice),

            "configuracion_id": configuracion_id,

            "n_splines": n_splines,

            "lam": lam,

            "prediccion": float(prediccion),

            "prediccion_referencia": float(
                np.mean(y_train)
            ),

        }

        for indice, prediccion
        in zip(indices, y_pred)

    ])

pd.DataFrame(resultados).to_parquet(
    ruta / "modelos.parquet",
    index=False,
)

pd.DataFrame(predicciones).to_parquet(
    ruta / "predicciones.parquet",
    index=False,
)
