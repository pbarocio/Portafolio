import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent / ".config.env"
load_dotenv(env_path)

REQUIRED_KEYS = (
    "CONTAINER_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "BACKUP_DIR",
    "RETENTION_DAYS",
    "MOUNT_POINT",
    "MARIADB_ROOT_PASSWORD",
    "DB_NAME",
    "LOG_DIR",
    "REMOTE_BACKUP_DIR",
    "REMOTE_RETENTION_DAYS",
)

def _require_env(keys):
    values: dict[str, str] = {}
    missing: list[str] = []

    for key in keys:
        raw = os.getenv(key)
        if raw is None or raw.strip() == "":
            missing.append(key)
        else:
            values[key] = raw.strip()

    if missing:
        raise RuntimeError(
            f"Faltan variables obligatorias en {env_path}: {', '.join(missing)}"
        )

    return values


def _parse_positive_int(raw_value: str, key_name: str) -> int:
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise RuntimeError(
            f"{key_name} debe ser un entero valido, se recibio: {raw_value!r}"
        ) from exc

    if value <= 0:
        raise RuntimeError(
            f"{key_name} debe ser mayor a 0, se recibio: {value}"
        )

    return value


def _parse_optional_int(raw_value, key_name):
    if raw_value is None or raw_value.strip() == "":
        return None
    try:
        return int(raw_value.strip())
    except ValueError as exc:
        raise RuntimeError(
            f"{key_name} debe ser un entero valido, se recibio: {raw_value!r}"
        ) from exc


def get_config() -> dict:
    env = _require_env(REQUIRED_KEYS)

    retention_days = _parse_positive_int(env["RETENTION_DAYS"], "RETENTION_DAYS")
    remote_retention_days = _parse_positive_int(
        env["REMOTE_RETENTION_DAYS"], "REMOTE_RETENTION_DAYS"
    )

    raw_token = os.getenv("TELEGRAM_TOKEN")
    telegram_token = raw_token.strip() if raw_token and raw_token.strip() else None
    telegram_chat_id = _parse_optional_int(
        os.getenv("TELEGRAM_CHAT_ID"), "TELEGRAM_CHAT_ID"
    )

    return {
        "container_name": env["CONTAINER_NAME"],
        "db_user": env["DB_USER"],
        "db_password": env["DB_PASSWORD"],
        "backup_dir": Path(env["BACKUP_DIR"]),
        "retention_days": retention_days,
        "mount_point": Path(env["MOUNT_POINT"]),
        "pass_mariadb": env["MARIADB_ROOT_PASSWORD"],
        "db_name": env["DB_NAME"],
        "log_dir": Path(env["LOG_DIR"]),
        "telegram_token": telegram_token,
        "telegram_chat_id": telegram_chat_id,
        "remote_backup_dir": Path(env["REMOTE_BACKUP_DIR"]),
        "remote_retention_days": remote_retention_days,
    }
