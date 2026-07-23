"""Basic smoke tests for ThaistockClient."""

from __future__ import annotations

from py_thaistock import ThaistockClient, __version__


def test_version() -> None:
    """Version is defined."""
    assert len(__version__.split(".")) == 3, f"Invalid semver: {__version__}"


def test_client_creation() -> None:
    """Can create a client instance."""
    client = ThaistockClient(timeout=10.0)
    assert client is not None
    client.close()


def test_client_context_manager() -> None:
    """Client works as context manager."""
    with ThaistockClient(timeout=10.0) as client:
        assert client.cache_size >= 0


def test_submodules_accessible() -> None:
    """All sub-modules are accessible."""
    client = ThaistockClient(timeout=10.0)
    assert client.price is not None
    assert client.market is not None
    assert client.fundamental is not None
    assert client.dividend is not None
    assert client.corporate is not None
    client.close()


def test_clear_cache() -> None:
    """clear_cache runs without error."""
    client = ThaistockClient(timeout=10.0)
    client.clear_cache()
    assert client.cache_size == 0
    client.close()
