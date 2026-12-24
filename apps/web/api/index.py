"""Vercel entry: the NEXUS API as one serverless function, on the same address as the pages.

Without a database only routes that need none work, such as the Quote Checker. Connect a
PostgreSQL database to the Vercel project and redeploy, and accounts work too.
"""
import hashlib
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# The build command in vercel.json copies services/ and migrations/ beside this folder.
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "services").is_dir())
sys.path.insert(0, str(ROOT))

names = ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL", "VERCEL_URL")
hosts = [os.environ[name] for name in names if os.getenv(name)]
if hosts:
    os.environ.setdefault("NEXUS_ALLOWED_HOSTS", ",".join(hosts))
    os.environ.setdefault("CORS_ORIGINS", ",".join(f"https://{host}" for host in hosts))

database = os.getenv("DATABASE_URL_UNPOOLED") or os.getenv("DATABASE_URL")
if database:
    os.environ["DATABASE_URL"] = database
    os.environ.setdefault("NEXUS_ENV", "production")
    # The address holds the database password, so its hash is a secret that needs no extra setting.
    os.environ.setdefault("NEXUS_SECRET_KEY", hashlib.sha256(f"nexus sign-in {database}".encode()).hexdigest())

from fastapi import HTTPException

from services.api.app.core.config import settings
from services.api.app.db.session import SessionLocal, get_db
from services.api.app.main import app

if database:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    with ThreadPoolExecutor(1) as thread:  # migrations/env.py starts its own event loop
        thread.submit(command.upgrade, config, "head").result()
    # Each request may get a new event loop, and an open connection cannot move to another one.
    SessionLocal.configure(bind=create_async_engine(settings.database_url, poolclass=NullPool))
else:
    def no_database():
        raise HTTPException(503, "Accounts are not available on this site yet. The Quote Checker works without one.")

    app.dependency_overrides[get_db] = no_database
