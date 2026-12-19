from src.config import parse_cors_origins
from src.main import _is_loopback


def test_cors_origins_are_trimmed_and_empty_entries_dropped():
    assert parse_cors_origins("http://localhost:5173, http://127.0.0.1:5173 ,") == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    assert parse_cors_origins("  ,  ") == []
    assert parse_cors_origins("http://localhost:8080") == ["http://localhost:8080"]


def test_loopback_detection():
    assert _is_loopback("127.0.0.1")
    assert _is_loopback("::1")
    assert _is_loopback("localhost")
    assert not _is_loopback("0.0.0.0")
    assert not _is_loopback("192.168.1.10")
    assert not _is_loopback("not-an-ip")
