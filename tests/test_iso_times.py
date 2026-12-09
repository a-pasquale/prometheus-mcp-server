"""Tests for PROMETHEUS_ISO_TIMES, which adds an ISO-8601 UTC time to each sample."""

import pytest
from unittest.mock import patch
from fastmcp import Client

from prometheus_mcp_server.server import mcp, with_iso_times


@pytest.fixture
def mock_make_request():
    with patch("prometheus_mcp_server.server.make_prometheus_request") as mock:
        yield mock


def test_with_iso_times_vector_and_matrix():
    """Each vector and matrix sample gets its time in ISO 8601 UTC."""
    result = [
        {"metric": {"job": "a"}, "value": [1796749440, "82.8"]},
        {"metric": {"job": "b"}, "values": [[1796749440.5, "1"], [1796749455, "2"]]},
    ]
    assert with_iso_times(result) == [
        {"metric": {"job": "a"}, "value": [1796749440, "82.8", "2026-12-08T17:04:00Z"]},
        {
            "metric": {"job": "b"},
            "values": [
                [1796749440.5, "1", "2026-12-08T17:04:00Z"],
                [1796749455, "2", "2026-12-08T17:04:15Z"],
            ],
        },
    ]


def test_with_iso_times_leaves_other_results_alone():
    """Scalar and string results, a single [time, value], are left as they are."""
    assert with_iso_times([1796749440, "1"]) == [1796749440, "1"]
    assert with_iso_times("text") == "text"


@pytest.mark.asyncio
@pytest.mark.parametrize("iso_times", [False, True])
async def test_execute_query_iso_times(mock_make_request, iso_times):
    """execute_query adds ISO times only when PROMETHEUS_ISO_TIMES is set."""
    mock_make_request.return_value = {
        "resultType": "vector",
        "result": [{"metric": {"__name__": "up"}, "value": [1796749440, "1"]}],
    }
    with patch("prometheus_mcp_server.server.config.iso_times", iso_times):
        async with Client(mcp) as client:
            result = await client.call_tool("execute_query", {"query": "up"})
    value = result.data["result"][0]["value"]
    expected = [1796749440, "1", "2026-12-08T17:04:00Z"] if iso_times else [1796749440, "1"]
    assert value == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("iso_times", [False, True])
async def test_execute_range_query_iso_times(mock_make_request, iso_times):
    """execute_range_query adds ISO times only when PROMETHEUS_ISO_TIMES is set."""
    mock_make_request.return_value = {
        "resultType": "matrix",
        "result": [{"metric": {"__name__": "up"}, "values": [[1796749440, "1"]]}],
    }
    with patch("prometheus_mcp_server.server.config.iso_times", iso_times):
        async with Client(mcp) as client:
            result = await client.call_tool(
                "execute_range_query",
                {
                    "query": "up",
                    "start": "2026-12-08T17:00:00Z",
                    "end": "2026-12-08T18:00:00Z",
                    "step": "15s",
                },
            )
    values = result.data["result"][0]["values"]
    expected = [[1796749440, "1", "2026-12-08T17:04:00Z"]] if iso_times else [[1796749440, "1"]]
    assert values == expected
