"""Health monitoring for deployed apps."""
import time
import requests


def check_url(url: str, expected_status: int = 200) -> dict:
    start = time.time()
    try:
        r = requests.get(url, timeout=15, allow_redirects=True)
        elapsed = round((time.time() - start) * 1000)
        return {
            "url": url,
            "status": r.status_code,
            "ok": r.status_code == expected_status,
            "response_time_ms": elapsed,
            "error": None,
        }
    except requests.exceptions.ConnectionError:
        return {
            "url": url,
            "status": None,
            "ok": False,
            "response_time_ms": None,
            "error": "Connection refused — app may not be running",
        }
    except requests.exceptions.Timeout:
        return {
            "url": url,
            "status": None,
            "ok": False,
            "response_time_ms": None,
            "error": "Request timed out",
        }
    except Exception as e:
        return {
            "url": url,
            "status": None,
            "ok": False,
            "response_time_ms": None,
            "error": str(e),
        }
