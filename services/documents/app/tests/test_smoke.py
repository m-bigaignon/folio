import pytest

from documents.conf.settings import Settings


@pytest.mark.env(DOCUMENTS_ENVIRONMENT="prod")
def test_env():
    settings = Settings()
    assert settings.log_level == "debug"
    assert settings.environment == "test"
