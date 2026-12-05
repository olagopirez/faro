import os
import sys

os.environ["LED_SIMULAR"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

import leds  # noqa: E402


@pytest.fixture
def motor():
    return leds.Motor(leds.Tira(10), 0.6)


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    import importlib
    import shutil

    destino = tmp_path / "config.json"
    shutil.copy(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "config.json"), destino)
    monkeypatch.setenv("FARO_CONFIG", str(destino))
    import app
    importlib.reload(app)
    cli = app.app.test_client()
    cli.config_path = destino
    yield cli
    app.motor.apagar()
