import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ── Health ────────────────────────────────────────────────────────────────────

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ── Failure paths ─────────────────────────────────────────────────────────────

def test_unknown_instrument_returns_404():
    response = client.get(
        "/ohlcv/1min",
        params={
            "instrument_token": 999999,
            "from": "2026-06-09T09:00:00Z",
            "to":   "2026-06-09T16:00:00Z",
        },
    )
    assert response.status_code == 404


def test_invalid_date_range_returns_400():
    """'from' after 'to' must be rejected."""
    response = client.get(
        "/ohlcv/1min",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T16:00:00Z",
            "to":   "2026-06-09T09:00:00Z",
        },
    )
    assert response.status_code == 400


def test_unknown_instrument_daily_returns_404():
    response = client.get(
        "/ohlcv/daily",
        params={
            "instrument_token": 000000,
            "from": "2026-06-09T00:00:00Z",
            "to":   "2026-06-09T23:59:59Z",
        },
    )
    assert response.status_code == 404


# ── 1-minute candle values ────────────────────────────────────────────────────

def test_1min_candle_shape():
    """Every candle must have all six required fields."""
    response = client.get(
        "/ohlcv/1min",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T09:00:00Z",
            "to":   "2026-06-09T16:00:00Z",
        },
    )
    assert response.status_code == 200
    candles = response.json()
    assert len(candles) > 0
    for c in candles:
        assert set(c.keys()) == {"bucket", "open", "high", "low", "close", "volume"}


def test_1min_candle_high_gte_low():
    """high must always be >= low in every candle."""
    response = client.get(
        "/ohlcv/1min",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T09:00:00Z",
            "to":   "2026-06-09T16:00:00Z",
        },
    )
    for c in response.json():
        assert c["high"] >= c["low"], f"high < low in bucket {c['bucket']}"


def test_1min_specific_bucket_values():
    """
    Bucket 2026-06-09T14:57 for token 738561 has 8 ticks.
    Expected values computed directly from ticks.jsonl:
      open=1774.16, high=1777.94, low=1771.15, close=1777.94, volume=26843
    """
    response = client.get(
        "/ohlcv/1min",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T14:57:00Z",
            "to":   "2026-06-09T14:57:59Z",
        },
    )
    assert response.status_code == 200
    candles = response.json()
    assert len(candles) == 1, f"Expected 1 candle, got {len(candles)}"

    c = candles[0]
    assert c["open"]   == pytest.approx(1774.16, abs=0.01)
    assert c["high"]   == pytest.approx(1777.94, abs=0.01)
    assert c["low"]    == pytest.approx(1771.15, abs=0.01)
    assert c["close"]  == pytest.approx(1777.94, abs=0.01)
    assert c["volume"] == 26843


def test_1min_volume_is_positive():
    """Volume in each bucket must be >= 0 (cumulative delta can't be negative)."""
    response = client.get(
        "/ohlcv/1min",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T09:00:00Z",
            "to":   "2026-06-09T16:00:00Z",
        },
    )
    for c in response.json():
        assert c["volume"] >= 0, f"Negative volume in bucket {c['bucket']}"


# ── Daily candle values ───────────────────────────────────────────────────────

def test_daily_candle_shape():
    response = client.get(
        "/ohlcv/daily",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T00:00:00Z",
            "to":   "2026-06-09T23:59:59Z",
        },
    )
    assert response.status_code == 200
    candles = response.json()
    assert len(candles) == 1
    assert set(candles[0].keys()) == {"bucket", "open", "high", "low", "close", "volume"}


def test_daily_specific_values():
    """
    Full day 2026-06-09 for token 738561.
    Expected values computed from ticks.jsonl:
      open=1836.9, high=1848.4, low=1717.5, close=1791.28, volume=6479823
    """
    response = client.get(
        "/ohlcv/daily",
        params={
            "instrument_token": 738561,
            "from": "2026-06-09T00:00:00Z",
            "to":   "2026-06-09T23:59:59Z",
        },
    )
    assert response.status_code == 200
    c = response.json()[0]

    assert c["open"]   == pytest.approx(1836.9,   abs=0.01)
    assert c["high"]   == pytest.approx(1848.4,   abs=0.01)
    assert c["low"]    == pytest.approx(1717.5,   abs=0.01)
    assert c["close"]  == pytest.approx(1791.28,  abs=0.01)
    assert c["volume"] == 6479823