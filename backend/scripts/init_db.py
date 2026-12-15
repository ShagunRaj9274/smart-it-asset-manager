"""One-command database setup (no psql needed - handy on Windows).

    python -m scripts.init_db            # create DB if missing, apply schema + seed
    python -m scripts.init_db --no-seed  # schema only
    python -m scripts.init_db --seed-only

Reads DATABASE_URL from the environment / .env (same as the API).
WARNING: schema.sql drops and recreates all tables.
"""

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[2]
DB_DIR = ROOT / "db"

sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import get_settings  # noqa: E402


def _libpq_url(sqlalchemy_url: str) -> str:
    return sqlalchemy_url.replace("postgresql+psycopg://", "postgresql://", 1)


def ensure_database(url: str) -> None:
    parsed = urlparse(url)
    db_name = parsed.path.lstrip("/")
    admin_url = urlunparse(parsed._replace(path="/postgres"))
    try:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)).fetchone()
            if not exists:
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
                print(f"✔ Created database '{db_name}'")
            else:
                print(f"✔ Database '{db_name}' already exists")
    except psycopg.Error as exc:  # managed DBs often forbid connecting to 'postgres'
        print(f"! Could not verify/create database automatically ({exc.__class__.__name__}); continuing.")


def run_sql_file(url: str, path: Path) -> None:
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(path.read_text(encoding="utf-8"))
    print(f"✔ Applied {path.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-seed", action="store_true", help="apply schema only")
    parser.add_argument("--seed-only", action="store_true", help="apply seed data only")
    args = parser.parse_args()

    url = _libpq_url(get_settings().database_url)
    ensure_database(url)
    if not args.seed_only:
        run_sql_file(url, DB_DIR / "schema.sql")
    if not args.no_seed:
        run_sql_file(url, DB_DIR / "seed.sql")
    print("Done. Start the API with:  uvicorn app.main:app --reload")


if __name__ == "__main__":
    main()
