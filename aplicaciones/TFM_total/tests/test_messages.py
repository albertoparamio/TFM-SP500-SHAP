"""Verifica los mensajes visibles sin ejecutar aplicaciones ni acceder a bases de datos."""

from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch

import pytest

from tfm_total.messages import StageProgress
from tfm_total.pipeline import Pipeline, Stage


def test_stage_messages_and_summary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """El éxito muestra inicio, fin numerado, resumen y tiempo total."""
    Pipeline([Stage("prueba", lambda: None)], tmp_path).run()
    output = capsys.readouterr().out
    assert "ETAPA 1/1 | INICIO | prueba" in output
    assert "ETAPA 1/1 | COMPLETADA | prueba" in output
    assert "FIN TFM_total | COMPLETADO | Tiempo total:" in output
    assert "RESUMEN | prueba" in output


def test_failure_is_not_announced_as_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Una excepción muestra error sin revelar su mensaje ni anunciar éxito."""
    with pytest.raises(RuntimeError):
        Pipeline([Stage("prueba", Mock(side_effect=RuntimeError("secreto")))], tmp_path).run()
    output = capsys.readouterr().out
    assert "ERROR | prueba" in output
    assert "FIN TFM_total | FALLIDO" in output
    assert "COMPLETADA" not in output
    assert "secreto" not in output


def test_activity_stops_when_stage_ends() -> None:
    """El aviso periódico se emite y su hilo termina al salir del contexto."""
    emitted = Event()
    with patch("tfm_total.messages.announce", side_effect=lambda _: emitted.set()) as announce:
        progress = StageProgress("operación", interval=0.01)
        with progress:
            assert emitted.wait(timeout=2)
        assert not progress.thread.is_alive()
    assert "EN CURSO | operación" in announce.call_args.args[0]
