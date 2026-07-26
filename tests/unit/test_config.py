from app.core.config import Settings


def test_jwt_settings_have_secure_development_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.secret_key == "development-only-change-me"
    assert settings.algorithm == "HS256"
    assert settings.access_token_expire_minutes == 30
