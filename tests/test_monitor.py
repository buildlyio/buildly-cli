"""Tests for URL health monitoring."""
import pytest
from unittest.mock import patch, MagicMock
import requests
from buildly.monitor import check_url


def _mock_response(status_code: int, elapsed_ms: float = 42.0):
    r = MagicMock()
    r.status_code = status_code
    return r


def test_healthy_200():
    with patch("requests.get", return_value=_mock_response(200)):
        result = check_url("http://localhost:8080")
    assert result["ok"] is True
    assert result["status"] == 200
    assert result["error"] is None
    assert result["response_time_ms"] is not None


def test_unhealthy_500():
    with patch("requests.get", return_value=_mock_response(500)):
        result = check_url("http://localhost:8080", expected_status=200)
    assert result["ok"] is False
    assert result["status"] == 500


def test_custom_expected_status_201():
    with patch("requests.get", return_value=_mock_response(201)):
        result = check_url("http://localhost:8080", expected_status=201)
    assert result["ok"] is True


def test_connection_refused():
    with patch("requests.get", side_effect=requests.exceptions.ConnectionError()):
        result = check_url("http://localhost:9999")
    assert result["ok"] is False
    assert result["status"] is None
    assert "refused" in result["error"].lower() or "running" in result["error"].lower()


def test_timeout():
    with patch("requests.get", side_effect=requests.exceptions.Timeout()):
        result = check_url("http://localhost:8080")
    assert result["ok"] is False
    assert "timed out" in result["error"].lower()


def test_generic_exception():
    with patch("requests.get", side_effect=Exception("boom")):
        result = check_url("http://localhost:8080")
    assert result["ok"] is False
    assert "boom" in result["error"]


def test_url_preserved_in_result():
    url = "https://my-app.run.app/health"
    with patch("requests.get", return_value=_mock_response(200)):
        result = check_url(url)
    assert result["url"] == url


def test_response_time_is_non_negative():
    with patch("requests.get", return_value=_mock_response(200)):
        result = check_url("http://localhost:8080")
    assert result["response_time_ms"] >= 0
