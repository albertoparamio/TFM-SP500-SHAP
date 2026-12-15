"""Mensajes inmediatos y señales de actividad durante operaciones prolongadas."""

import time
from datetime import datetime
from threading import Event, Thread
from types import TracebackType
from typing import Self


def announce(message: str) -> None:
    """Muestra hora local y texto sin retener la salida en el búfer."""
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    print(f"[{stamp}] {message}", flush=True)


class StageProgress:
    """Informa cada 30 segundos de que una etapa sigue activa, sin estimar porcentajes."""

    def __init__(self, name: str, interval: float = 30.0) -> None:
        """Configura la señal de actividad; no inicia hilos hasta entrar en el contexto."""
        self.name = name
        self.interval = interval
        self.stopped = Event()
        self.started = 0.0
        self.thread = Thread(target=self._report, daemon=True)

    def __enter__(self) -> Self:
        """Inicia el reloj y el aviso periódico mientras se ejecuta la operación."""
        self.started = time.monotonic()
        self.thread.start()
        return self

    def _report(self) -> None:
        """Espera de forma interrumpible para poder cerrar sin retrasar la etapa."""
        while not self.stopped.wait(self.interval):
            elapsed = time.monotonic() - self.started
            announce(
                f"EN CURSO | {self.name} | {elapsed:.0f} s transcurridos; esperando finalización."
            )

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Detiene los avisos tanto al terminar como al fallar o cancelar."""
        self.stopped.set()
        self.thread.join()
