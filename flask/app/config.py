import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Carga .env desde la raiz del monorepo si existe (ejecucion local)
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env")


def build_database_uri() -> str:
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]

    user = quote_plus(os.getenv("POSTGRES_USER", "clinica_admin"))
    password = quote_plus(os.getenv("POSTGRES_PASSWORD", "clinica_dev_pass"))
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db_name = os.getenv("POSTGRES_DB", "clinica_web")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db_name}"


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "flask-dev-secret-change-in-prod")
    DEBUG = os.getenv("FLASK_DEBUG", "true").lower() in ("1", "true", "yes")
    SQLALCHEMY_DATABASE_URI = build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }
    AUTH0_DOMAIN = os.getenv("AUTH0_DOMAIN", "")
    AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE", "")
