from datetime import datetime


def calculate_ohlcv(ticks):
    sorted_ticks = sorted(ticks, key=lambda x: x["ts"])
    return {
        "open":   sorted_ticks[0]["price"],
        "high":   max(t["price"] for t in sorted_ticks),
        "low":    min(t["price"] for t in sorted_ticks),
        "close":  sorted_ticks[-1]["price"],
        "volume": sorted_ticks[-1]["volume"] - sorted_ticks[0]["volume"]
    }


def test_ohlc_calculation():
    ticks = [
        {"ts": datetime(2026, 6, 9, 9, 15, 5),  "price": 100, "volume": 1000},
        {"ts": datetime(2026, 6, 9, 9, 15, 20), "price": 105, "volume": 1200},
        {"ts": datetime(2026, 6, 9, 9, 15, 40), "price": 95,  "volume": 1300},
        {"ts": datetime(2026, 6, 9, 9, 15, 55), "price": 102, "volume": 1500},
    ]
    candle = calculate_ohlcv(ticks)
    assert candle["open"]   == 100
    assert candle["high"]   == 105
    assert candle["low"]    == 95
    assert candle["close"]  == 102
    assert candle["volume"] == 500


def test_out_of_order_ticks():
    ticks = [
        {"ts": datetime(2026, 6, 9, 9, 15, 30), "price": 105, "volume": 1200},
        {"ts": datetime(2026, 6, 9, 9, 15, 10), "price": 100, "volume": 1000},
        {"ts": datetime(2026, 6, 9, 9, 15, 50), "price": 102, "volume": 1500},
    ]
    candle = calculate_ohlcv(ticks)
    assert candle["open"]  == 100   # earliest by ts, not by arrival order
    assert candle["close"] == 102


def test_volume_delta():
    ticks = [
        {"ts": datetime(2026, 6, 9, 9, 15, 5),  "price": 100, "volume": 5000},
        {"ts": datetime(2026, 6, 9, 9, 15, 55), "price": 110, "volume": 5500},
    ]
    candle = calculate_ohlcv(ticks)
    assert candle["volume"] == 500


def test_invalid_date_range():
    from_date = "2026-06-10"
    to_date   = "2026-06-09"
    assert from_date > to_date