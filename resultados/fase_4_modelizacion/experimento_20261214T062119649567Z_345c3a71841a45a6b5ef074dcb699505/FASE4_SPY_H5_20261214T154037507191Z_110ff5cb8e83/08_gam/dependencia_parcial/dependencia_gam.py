
import sys
import json

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ruta = Path(sys.argv[1])

with (ruta / "configuracion.json").open() as archivo:
    configuracion = json.load(archivo)

registros = []

for ficha in configuracion["modelos"]:

    modelo = joblib.load(
        ficha["ruta_modelo"]
    )

    for dominio in configuracion["dominios"]:

        indice = dominio["indice_compuesto"]

        valores = np.linspace(
            dominio["limite_inferior"],
            dominio["limite_superior"],
            dominio["numero_puntos"],
        )

        referencia = dominio["punto_referencia"]

        X = np.tile(
            configuracion["puntos_referencia"],
            (len(valores), 1),
        ).astype(float)

        X[:, indice] = valores

        X_referencia = np.asarray(
            configuracion["puntos_referencia"],
            dtype=float,
        ).reshape(1, -1)

        contribuciones = modelo.partial_dependence(
            term=indice,
            X=X,
        )

        contribucion_referencia = float(
            modelo.partial_dependence(
                term=indice,
                X=X_referencia,
            )[0]
        )

        contribuciones_centradas = (
            contribuciones
            - contribucion_referencia
        )

        assert np.isfinite(
            contribuciones_centradas
        ).all()

        registros.extend([

            {

                "particion_id": ficha["particion_id"],

                "configuracion_id": (
                    ficha["configuracion_id"]
                ),

                "cluster_id": dominio["cluster_id"],

                "alias": dominio["alias"],

                "indice_punto": i,

                "valor_compuesto": float(valor),

                "contribucion_original": float(
                    contribucion_original
                ),

                "contribucion_referencia": (
                    contribucion_referencia
                ),

                "contribucion_centrada": float(
                    contribucion_centrada
                ),

                "punto_referencia": referencia,

            }

            for i, (
                valor,
                contribucion_original,
                contribucion_centrada,
            ) in enumerate(

                zip(
                    valores,
                    contribuciones,
                    contribuciones_centradas,
                )

            )

        ])

pd.DataFrame(registros).to_parquet(
    ruta / "curvas_dependencia.parquet",
    index=False,
)
