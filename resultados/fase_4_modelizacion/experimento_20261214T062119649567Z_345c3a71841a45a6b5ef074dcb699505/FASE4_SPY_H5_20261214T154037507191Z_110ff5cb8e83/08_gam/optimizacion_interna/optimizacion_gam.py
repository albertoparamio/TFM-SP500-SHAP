
import sys
import json
import warnings

from pathlib import Path

import numpy as np
import pandas as pd

from scipy.stats import spearmanr
from pygam import LinearGAM, s

ruta = Path(sys.argv[1])

with (ruta / "configuracion.json").open() as archivo:
    configuracion = json.load(archivo)

with (ruta / "inventario.json").open() as archivo:
    inventario = json.load(archivo)

parametros_fijos = configuracion["parametros_fijos"]
espacio = configuracion["espacio"]

resultados = []
predicciones = []

for ficha in inventario:

    particion_id = ficha["particion_id"]
    ventana_id = ficha["ventana_id"]

    with np.load(
        ruta / ficha["archivo"],
        allow_pickle=False,
    ) as datos:

        X_train = datos["X_train"]
        X_val = datos["X_val"]
        y_train = datos["y_train"]
        y_val = datos["y_val"]
        indices = datos["indices"]

    for hiperparametros in espacio:

        configuracion_id = hiperparametros[
            "configuracion_id"
        ]

        n_splines = hiperparametros["n_splines"]
        lam = hiperparametros["lam"]

        fila = {
            "particion_id": particion_id,
            "ventana_id": ventana_id,
            "configuracion_id": configuracion_id,
            "n_splines": n_splines,
            "lam": lam,
            "observaciones_entrenamiento": len(y_train),
            "observaciones_validacion": len(y_val),
            "ic_spearman": np.nan,
            "rmse": np.nan,
            "evaluable": False,
            "convergencia": False,
            "prediccion_constante": False,
            "grados_libertad_efectivos": np.nan,
            "advertencias": "",
            "error": "",
        }

        try:

            terminos = s(
                0,
                n_splines=n_splines,
                spline_order=parametros_fijos[
                    "spline_order"
                ],
                lam=lam,
            )

            for j in range(1, X_train.shape[1]):

                terminos += s(
                    j,
                    n_splines=n_splines,
                    spline_order=parametros_fijos[
                        "spline_order"
                    ],
                    lam=lam,
                )

            modelo = LinearGAM(
                terminos,
                fit_intercept=parametros_fijos[
                    "fit_intercept"
                ],
                max_iter=parametros_fijos["max_iter"],
                tol=parametros_fijos["tol"],
            )

            with warnings.catch_warnings(
                record=True
            ) as avisos:

                warnings.simplefilter("always")

                modelo.fit(X_train, y_train)

                y_pred = modelo.predict(X_val)

            fila["advertencias"] = " | ".join(
                str(aviso.message)
                for aviso in avisos
            )

            diferencias = modelo.logs_.get(
                "diffs",
                [],
            )

            convergencia = bool(
                len(diferencias) > 0
                and np.isfinite(diferencias[-1])
                and diferencias[-1]
                < parametros_fijos["tol"]
            )

            fila["convergencia"] = convergencia

            fila["grados_libertad_efectivos"] = float(
                modelo.statistics_["edof"]
            )

            predicciones_finitas = bool(
                np.isfinite(y_pred).all()
            )

            prediccion_constante = bool(
                np.allclose(
                    y_pred,
                    y_pred[0],
                    rtol=0,
                    atol=1e-12,
                )
            )

            fila["prediccion_constante"] = (
                prediccion_constante
            )

            if predicciones_finitas:

                fila["rmse"] = float(
                    np.sqrt(
                        np.mean((y_val - y_pred) ** 2)
                    )
                )

            if (
                convergencia
                and predicciones_finitas
                and not prediccion_constante
                and np.unique(y_val).size > 1
            ):

                ic = float(
                    spearmanr(
                        y_val,
                        y_pred,
                    ).statistic
                )

                fila["ic_spearman"] = ic
                fila["evaluable"] = bool(
                    np.isfinite(ic)
                )

            if predicciones_finitas:

                predicciones.extend([

                    {
                        "particion_id": particion_id,
                        "ventana_id": ventana_id,
                        "configuracion_id": (
                            configuracion_id
                        ),
                        "indice_observacion": int(indice),
                        "objetivo": float(objetivo),
                        "prediccion": float(prediccion),
                    }

                    for indice, objetivo, prediccion
                    in zip(indices, y_val, y_pred)

                ])

        except Exception as error:

            fila["error"] = (
                f"{type(error).__name__}: {error}"
            )

        resultados.append(fila)

pd.DataFrame(resultados).to_parquet(
    ruta / "resultados.parquet",
    index=False,
)

pd.DataFrame(predicciones).to_parquet(
    ruta / "predicciones.parquet",
    index=False,
)
