"""Shared test fixtures and configuration."""

from __future__ import annotations

import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def vcr_cassette_dir() -> str:
    """Directory for VCR cassettes."""
    return str(Path(__file__).parent / "cassettes")


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def client():
    """Create a ThaistockClient for testing.

    Uses VCR mode when VCR_MODE=recording or VCR_MODE=replay is set.
    """
    from py_thaistock import ThaistockClient

    return ThaistockClient(timeout=10.0)
