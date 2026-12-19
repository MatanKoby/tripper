"""Shared fixtures. The offline suite must pass with zero secrets and zero
network — tripper's in-tree agent CI job runs it via `pytest -m "not e2e"`.
"""

import pytest

from flight_finder import core
from flight_finder.config import Settings

# Nothing listens on the discard port, so the connection is refused at once.
UNREACHABLE_AUTOCOMPLETE_HOST = "http://127.0.0.1:9"


@pytest.fixture(autouse=True)
def _offline_place_resolution(request, monkeypatch):
    """Keep city-name resolution off the network in every non-e2e test.

    resolve_location() asks the keyless autocomplete API first and uses the
    built-in city table only when that API is unreachable, so without this a
    test passing a city name would depend on a live third-party service
    whenever the machine is online. Point the API at a closed port and give
    each test an empty resolver cache, so names resolve from the offline table.
    e2e tests are left alone: resolving against the live API is their job.
    """
    if request.node.get_closest_marker("e2e"):
        return
    monkeypatch.setattr(core, "AUTOCOMPLETE_HOST", UNREACHABLE_AUTOCOMPLETE_HOST)
    monkeypatch.setattr(core, "_resolve_cache", {})


@pytest.fixture
def offline_settings() -> Settings:
    """Hermetic settings: ignore any developer .env / env vars and force the
    keyless offline backends (simulated pricing, heuristic extractor)."""
    return Settings(
        _env_file=None,
        pricing_backend="mock",
        llm_backend="heuristic",
        travelpayouts_token="",
        nebius_endpoint_url="",
        nebius_endpoint_token="",
        nebius_endpoint_id="",
        ollama_host_url="",
    )
