"""Tests for Alembic migrations.

Tests cover:
- alembic upgrade head runs without error on a fresh database
- alembic downgrade base runs without error
- upgrade+downgrade+upgrade is idempotent
"""

import subprocess
import sys

import pytest


def _run_alembic(*args: str) -> subprocess.CompletedProcess:
    """Run an alembic command via subprocess and return the result."""
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result


def _reset_db() -> None:
    """Reset the database to a clean state (no tables, no enum types)."""
    result = subprocess.run(
        [
            "docker", "exec", "hackeragent-postgres-1",
            "psql", "-U", "postgres", "-d", "hackeragent",
            "-c", "DROP SCHEMA public CASCADE; CREATE SCHEMA public;",
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, f"DB reset failed: {result.stderr}"


class TestAlembicMigrations:
    """Alembic migration tests against a real PostgreSQL database."""

    def test_upgrade_head_on_fresh_database(self) -> None:
        """alembic upgrade head runs without error on a fresh database."""
        _reset_db()
        result = _run_alembic("upgrade", "head")
        assert result.returncode == 0, (
            f"alembic upgrade head failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "Running upgrade" in result.stderr

    def test_downgrade_base(self) -> None:
        """alembic downgrade base runs without error."""
        # First make sure we're at head
        _reset_db()
        up_result = _run_alembic("upgrade", "head")
        assert up_result.returncode == 0

        # Now downgrade
        result = _run_alembic("downgrade", "base")
        assert result.returncode == 0, (
            f"alembic downgrade base failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "Running downgrade" in result.stderr

    def test_upgrade_downgrade_upgrade_idempotent(self) -> None:
        """upgrade+downgrade+upgrade produces a clean schema."""
        _reset_db()

        # First upgrade
        result1 = _run_alembic("upgrade", "head")
        assert result1.returncode == 0, f"First upgrade failed: {result1.stderr}"

        # Downgrade
        result2 = _run_alembic("downgrade", "base")
        assert result2.returncode == 0, f"Downgrade failed: {result2.stderr}"

        # Second upgrade (should be identical to first)
        result3 = _run_alembic("upgrade", "head")
        assert result3.returncode == 0, f"Second upgrade failed: {result3.stderr}"
        assert "Running upgrade" in result3.stderr
