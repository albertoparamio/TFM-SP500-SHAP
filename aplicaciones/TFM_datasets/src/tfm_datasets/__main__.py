"""Entrada para ejecutar el paquete con python -m tfm_datasets.

Importa la aplicación Typer ya registrada y la invoca solo cuando el módulo
se ejecuta como programa principal. Sin subcomando inicia el flujo interactivo;
los comandos y sus códigos de salida se gestionan en tfm_datasets.cli.app.
"""

from tfm_datasets.cli.app import app


if __name__ == "__main__":
    app()
