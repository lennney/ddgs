"""Tests for _search method - verifying that successful backends are not dropped when one fails."""

import time
from unittest.mock import MagicMock, patch

import pytest

from ddgs import DDGS
from ddgs.exceptions import DDGSException
from ddgs.results import TextResult


@pytest.fixture(autouse=True)
def pause_between_tests() -> None:
    time.sleep(2)


def test_search_keeps_successful_results_when_one_backend_fails() -> None:
    """When one backend fails, results from successful backends should be preserved."""
    # Create mock engines that return TextResult objects
    successful_engine = MagicMock()
    successful_engine.name = "successful"
    successful_engine.provider = "successful_provider"
    successful_engine.priority = 1
    successful_engine.search.return_value = [
        TextResult(title="Result 1", href="http://example1.com", body="Body 1"),
        TextResult(title="Result 2", href="http://example2.com", body="Body 2"),
    ]

    failing_engine = MagicMock()
    failing_engine.name = "failing"
    failing_engine.provider = "failing_provider"
    failing_engine.priority = 1
    failing_engine.search.side_effect = Exception("Backend failed")

    # Mock _get_engines on the instance
    ddgs = DDGS()
    ddgs._get_engines = MagicMock(return_value=[successful_engine, failing_engine])

    results = ddgs._search_sync("text", "test query", backend="successful,failing")

    # Should have results from the successful backend
    assert len(results) == 2
    assert results[0]["title"] == "Result 1"
    assert results[1]["title"] == "Result 2"


def test_search_raises_when_all_backends_fail() -> None:
    """When all backends fail, should raise DDGSException."""
    engine1 = MagicMock()
    engine1.name = "engine1"
    engine1.provider = "provider1"
    engine1.priority = 1
    engine1.search.side_effect = Exception("Backend 1 failed")

    engine2 = MagicMock()
    engine2.name = "engine2"
    engine2.provider = "provider2"
    engine2.priority = 1
    engine2.search.side_effect = Exception("Backend 2 failed")

    ddgs = DDGS()
    ddgs._get_engines = MagicMock(return_value=[engine1, engine2])

    with pytest.raises(DDGSException):
        ddgs._search_sync("text", "test query", backend="engine1,engine2")


def test_search_combines_results_from_multiple_successful_backends() -> None:
    """Results from multiple successful backends should be combined."""
    engine1 = MagicMock()
    engine1.name = "engine1"
    engine1.provider = "provider1"
    engine1.priority = 1
    engine1.search.return_value = [
        TextResult(title="Result from engine1", href="http://engine1.com", body="Body 1"),
    ]

    engine2 = MagicMock()
    engine2.name = "engine2"
    engine2.provider = "provider2"
    engine2.priority = 1
    engine2.search.return_value = [
        TextResult(title="Result from engine2", href="http://engine2.com", body="Body 2"),
    ]

    ddgs = DDGS()
    ddgs._get_engines = MagicMock(return_value=[engine1, engine2])

    results = ddgs._search_sync("text", "test query", backend="engine1,engine2")

    # Should have results from both engines
    assert len(results) == 2
    titles = [r["title"] for r in results]
    assert "Result from engine1" in titles
    assert "Result from engine2" in titles
