"""Dual-engine 4-Store DatabaseManager (SQLite 2-file Local vs PostgreSQL 4-schema Staging/Prod).

- Local Dev:
  * core_ops -> ./.local_db/core_ops.db
  * pii_vault + doc_meta + worm_audit -> ./.local_db/pii_audit_vault.db (physically separate file)
- Staging / Production (PostgreSQL):
  * 4 isolated schemas: core_ops, pii_vault, doc_meta, worm_audit
  * Uses NullPool on serverless (Vercel) to avoid idle connection exhaustion.
- WORM triggers installed automatically on both SQLite and PostgreSQL to block UPDATE/DELETE on audit_logs.
"""

from __future__ import annotations

import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

from packages.database.models_audit import AuditBase
from packages.database.models_core import CoreBase
from packages.database.models_doc import DocBase
from packages.database.models_pii import PiiBase


def _ensure_sqlite_parent_dir(url: str) -> None:
    if not url.startswith("sqlite:///"):
        return
    raw_path = url.removeprefix("sqlite:///")
    if raw_path in ("", ":memory:") or raw_path.startswith("file:"):
        return
    path = Path(raw_path)
    if path.parent:
        path.parent.mkdir(parents=True, exist_ok=True)


def _create_tuned_engine(url: str, *, schema_name: str | None = None) -> Engine:
    _ensure_sqlite_parent_dir(url)
    is_sqlite = url.startswith("sqlite:")
    is_memory = ":memory:" in url
    is_serverless = os.getenv("VERCEL") == "1"

    kwargs: dict[str, Any] = {"future": True}
    if is_sqlite:
        kwargs["connect_args"] = {"check_same_thread": False}
        if is_memory:
            kwargs["poolclass"] = StaticPool
        else:
            kwargs["poolclass"] = NullPool
    else:
        if is_serverless:
            kwargs["poolclass"] = NullPool
        else:
            kwargs["pool_pre_ping"] = True
        if schema_name:
            kwargs["execution_options"] = {"schema_translate_map": {None: schema_name}}

    engine = create_engine(url, **kwargs)

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn: Any, _conn_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=5000")
            if not is_memory:
                cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


class DatabaseManager:
    """Manages isolated engines and sessions across TuneRight's 4 data stores."""

    def __init__(
        self,
        *,
        core_url: str,
        pii_url: str,
        audit_url: str | None = None,
        doc_url: str | None = None,
    ) -> None:
        self.core_url = core_url
        self.pii_url = pii_url
        self.doc_url = doc_url or pii_url
        self.audit_url = audit_url or pii_url

        self.core_engine = _create_tuned_engine(self.core_url, schema_name="core_ops")
        self.pii_engine = _create_tuned_engine(self.pii_url, schema_name="pii_vault")

        if self.doc_url == self.pii_url and self.pii_url.startswith("sqlite:"):
            self.doc_engine = self.pii_engine
        else:
            self.doc_engine = _create_tuned_engine(self.doc_url, schema_name="doc_meta")

        if self.audit_url == self.pii_url and self.pii_url.startswith("sqlite:"):
            self.audit_engine = self.pii_engine
        else:
            self.audit_engine = _create_tuned_engine(self.audit_url, schema_name="worm_audit")

        self._core_session_factory = sessionmaker(
            bind=self.core_engine, autoflush=False, expire_on_commit=False
        )
        self._pii_session_factory = sessionmaker(
            bind=self.pii_engine, autoflush=False, expire_on_commit=False
        )
        self._doc_session_factory = sessionmaker(
            bind=self.doc_engine, autoflush=False, expire_on_commit=False
        )
        self._audit_session_factory = sessionmaker(
            bind=self.audit_engine, autoflush=False, expire_on_commit=False
        )

    def init_db(self) -> None:
        """Create schemas (PostgreSQL), tables across all 4 stores, and WORM triggers."""
        for engine, schema_name, base in (
            (self.core_engine, "core_ops", CoreBase),
            (self.pii_engine, "pii_vault", PiiBase),
            (self.doc_engine, "doc_meta", DocBase),
            (self.audit_engine, "worm_audit", AuditBase),
        ):
            if engine.dialect.name == "postgresql":
                with engine.begin() as conn:
                    conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"'))
            base.metadata.create_all(bind=engine)

        self._ensure_pii_column_migrations()
        self._install_worm_triggers()

    def _ensure_pii_column_migrations(self) -> None:
        """Idempotently add newly introduced columns on pre-existing local/staging DBs."""
        schema_arg = "pii_vault" if self.pii_engine.dialect.name == "postgresql" else None
        insp = inspect(self.pii_engine)
        if not insp.has_table("users", schema=schema_arg):
            return
        existing_cols = {col["name"] for col in insp.get_columns("users", schema=schema_arg)}
        table_ref = '"pii_vault"."users"' if schema_arg else "users"
        alters: list[str] = []
        if "pending_mfa_secret_enc" not in existing_cols:
            alters.append(f"ALTER TABLE {table_ref} ADD COLUMN pending_mfa_secret_enc TEXT")
        if "failed_mfa_count" not in existing_cols:
            alters.append(
                f"ALTER TABLE {table_ref} ADD COLUMN failed_mfa_count INTEGER NOT NULL DEFAULT 0"
            )
        if alters:
            with self.pii_engine.begin() as conn:
                for stmt in alters:
                    conn.execute(text(stmt))

    def _install_worm_triggers(self) -> None:
        if self.audit_engine.dialect.name == "sqlite":
            with self.audit_engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_update
                        BEFORE UPDATE ON audit_logs
                        BEGIN
                            SELECT RAISE(ABORT, 'WORM_VIOLATION: audit_logs is append-only (UPDATE forbidden)');
                        END;
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_delete
                        BEFORE DELETE ON audit_logs
                        BEGIN
                            SELECT RAISE(ABORT, 'WORM_VIOLATION: audit_logs is append-only (DELETE forbidden)');
                        END;
                        """
                    )
                )
        elif self.audit_engine.dialect.name == "postgresql":
            with self.audit_engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        CREATE OR REPLACE FUNCTION worm_audit.prevent_audit_mutation()
                        RETURNS trigger AS $$
                        BEGIN
                            RAISE EXCEPTION 'WORM_VIOLATION: audit_logs is append-only (UPDATE/DELETE forbidden)';
                        END;
                        $$ LANGUAGE plpgsql;
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        DO $$
                        BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM pg_trigger WHERE tgname = 'trg_audit_logs_worm_guard'
                            ) THEN
                                CREATE TRIGGER trg_audit_logs_worm_guard
                                BEFORE UPDATE OR DELETE ON worm_audit.audit_logs
                                FOR EACH ROW EXECUTE FUNCTION worm_audit.prevent_audit_mutation();
                            END IF;
                        END $$;
                        """
                    )
                )

    @contextmanager
    def core_session(self) -> Generator[Session, None, None]:
        session = self._core_session_factory()
        try:
            yield session
        finally:
            session.close()

    @contextmanager
    def pii_session(self) -> Generator[Session, None, None]:
        session = self._pii_session_factory()
        try:
            yield session
        finally:
            session.close()

    @contextmanager
    def doc_session(self) -> Generator[Session, None, None]:
        session = self._doc_session_factory()
        try:
            yield session
        finally:
            session.close()

    @contextmanager
    def audit_session(self) -> Generator[Session, None, None]:
        session = self._audit_session_factory()
        try:
            yield session
        finally:
            session.close()

    def check_health(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for label, engine in (("db_core", self.core_engine), ("db_pii", self.pii_engine)):
            try:
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                result[label] = "ok"
            except Exception:
                result[label] = "error"
        return result

    def dispose(self) -> None:
        seen: set[int] = set()
        for engine in (self.core_engine, self.pii_engine, self.doc_engine, self.audit_engine):
            if id(engine) not in seen:
                engine.dispose()
                seen.add(id(engine))


_GLOBAL_DB_MANAGER: DatabaseManager | None = None


def get_db_manager(
    *,
    core_url: str | None = None,
    pii_url: str | None = None,
    audit_url: str | None = None,
) -> DatabaseManager:
    global _GLOBAL_DB_MANAGER
    if _GLOBAL_DB_MANAGER is None:
        c_url = core_url or os.getenv("CORE_DATABASE_URL", "sqlite:///./.local_db/core_ops.db")
        p_url = pii_url or os.getenv("PII_DATABASE_URL", "sqlite:///./.local_db/pii_audit_vault.db")
        a_url = audit_url or os.getenv("AUDIT_DATABASE_URL", p_url)
        _GLOBAL_DB_MANAGER = DatabaseManager(core_url=c_url, pii_url=p_url, audit_url=a_url)
    return _GLOBAL_DB_MANAGER


def reset_db_manager() -> None:
    global _GLOBAL_DB_MANAGER
    if _GLOBAL_DB_MANAGER is not None:
        _GLOBAL_DB_MANAGER.dispose()
        _GLOBAL_DB_MANAGER = None
