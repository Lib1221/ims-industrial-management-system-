from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# services/api/app/config.py -> repo root is three levels up
_REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://ims:ims@localhost:5432/ims"
    api_title: str = "Industrial Management System API"
    # Comma-separated origins for browser dev server (e.g. Vite on port 5173)
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173,"
        "http://localhost:8080,http://127.0.0.1:8080,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    # Multi-sensor rule thresholds (tune per site / ECE calibration)
    rule_temp_warning_c: float = 55.0
    rule_temp_critical_c: float = 70.0
    rule_smoke_warning_ppm: float = 80.0
    rule_smoke_critical_ppm: float = 200.0
    # Require smoke + heat for critical if flame is false (reduces dust false positives)
    rule_require_smoke_and_temp_for_critical: bool = True

    # Optional SMTP for critical alarm emails (comma-separated recipients)
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    smtp_use_ssl: bool = False  # if True, use SMTP_SSL on smtp_port (e.g. 465)
    notify_emails: str = ""

    # JWT (set JWT_SECRET in production — min 32 random bytes)
    jwt_secret: str = "dev-only-change-me-use-env-jwt-secret-32chars-min"
    jwt_expire_minutes: int = 60 * 24

    # Bootstrap admin user (seed on first DB init if no users exist)
    admin_username: str = "admin"
    admin_initial_password: str = "changeme"

    # Optional: require this header value on POST /telemetry when set (device/simulator auth)
    device_api_key: str | None = None

    # Broker URL for operator commands (must match worker / ECE)
    mqtt_url: str = "mqtt://localhost:1883"


settings = Settings()


def cors_origin_list() -> list[str]:
    return [x.strip() for x in settings.cors_origins.split(",") if x.strip()]
