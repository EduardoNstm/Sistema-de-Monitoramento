import pytest
from fastapi import HTTPException
from unittest.mock import MagicMock
from app.auth import require_api_key
from app.config import Settings


def make_settings(key: str = "valid-key") -> Settings:
    return Settings(influxdb_write_token="t", api_key=key)


class TestRequireApiKey:
    def test_correct_key_does_not_raise(self):
        settings = make_settings("my-secret")
        require_api_key(key="my-secret", settings=settings)

    def test_wrong_key_raises_403(self):
        settings = make_settings("my-secret")
        with pytest.raises(HTTPException) as exc_info:
            require_api_key(key="wrong-key", settings=settings)
        assert exc_info.value.status_code == 403

    def test_missing_key_raises_403(self):
        settings = make_settings("my-secret")
        with pytest.raises(HTTPException) as exc_info:
            require_api_key(key=None, settings=settings)
        assert exc_info.value.status_code == 403
