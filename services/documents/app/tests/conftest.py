from typing import Any

import pytest
from environs import Env

from documents.conf.settings import Settings


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "env(**values): override environment variables")


@pytest.fixture
def default_env() -> dict[str, Any]:
    return {
        "DOCUMENTS_SERVICE_NAME": "documents",
        "DOCUMENTS_ENVIRONMENT": "dev",
        "DOCUMENTS_LOG_LEVEL": "debug",
        "DOCUMENTS_LOG_FORMAT": "console",
        "DOCUMENTS_HOST": "localhost",
        "DOCUMENTS_PORT": 8000,
    }


@pytest.fixture(autouse=True)
def prepare_env(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    default_env: dict[str, Any],
) -> None:
    prefix = Settings.model_config.get("env_prefix")
    if prefix is not None:
        env = Env()
        env.read_env()
        with env.prefixed(prefix):
            for key in env.dump():
                monkeypatch.delenv(key, raising=False)

    for key, value in default_env.items():
        monkeypatch.setenv(key, str(value))

    for marker in request.node.iter_markers("env"):
        for key, value in marker.kwargs.items():
            if value is None:
                monkeypatch.delenv(key, raising=False)
            else:
                monkeypatch.setenv(key, str(value))
