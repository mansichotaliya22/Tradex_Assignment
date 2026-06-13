# 📈 TradeX OHLCV Candle Service

> A miniature trading data pipeline that turns raw market ticks into clean OHLCV candles, served over a REST API with a browser UI.

---

## What This Project Does

In real trading systems, price ticks arrive continuously from market feeds. Two things make them tricky to work with:

- **Volume is cumulative** — each tick reports the total volume traded since market open, not just for that tick
- **Ticks arrive out of order** — network delays mean a tick from 9:17 might arrive after one from 9:18

This service handles both correctly. It loads raw ticks into a database, then aggregates them into OHLCV candles entirely in SQL — deriving per-bucket volume from the cumulative figure using window functions, and always sorting by timestamp before aggregating.

---

## Project Structure

```
tradex-assignment/
│
├── app/
│   ├── __init__.py          — package marker
│   ├── database.py          — database engine and session
│   ├── loader.py            — reads ticks.jsonl, loads into SQLite
│   ├── main.py              — FastAPI routes and SQL aggregation
│   ├── models.py            — Tick database model
│   ├── schemas.py           — API response schemas
│   └── static/
│       └── index.html       — browser UI
│
├── tests/
│   ├── __init__.py
│   ├── test_api.py          — endpoint tests with real candle value assertions
│   └── test_ohlcv.py        — unit tests for aggregation logic
│
├── ticks.jsonl              — raw input tick data (3015 ticks)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Data Model

One table, `ticks`, stores the raw feed exactly as received:

```
┌──────────────────┬───────────┬──────────────────────────────────┐
│ Column           │ Type      │ Notes                            │
├──────────────────┼───────────┼──────────────────────────────────┤
│ id               │ INTEGER   │ Primary key, auto-increment      │
│ instrument_token │ INTEGER   │ Stock identifier — indexed       │
│ ts               │ VARCHAR   │ ISO-8601 timestamp — indexed     │
│ last_price       │ FLOAT     │ Price at this tick               │
│ volume           │ BIGINT    │ Cumulative day volume            │
└──────────────────┴───────────┴──────────────────────────────────┘
```

No separate candle tables. Candles are computed on the fly in SQL at query time.

---

## API

| Method | Endpoint        | Description            |
|--------|-----------------|------------------------|
| GET    | `/health`       | Server health check    |
| GET    | `/ohlcv/1min`   | 1-minute OHLCV candles |
| GET    | `/ohlcv/daily`  | Daily OHLCV candles    |

**Query parameters** (for both OHLCV endpoints):

| Parameter          | Example                    |
|--------------------|----------------------------|
| `instrument_token` | `738561`                   |
| `from`             | `2026-06-09T09:00:00Z`     |
| `to`               | `2026-06-09T16:00:00Z`     |

**Response shape:**
```json
[
  {
    "bucket": "2026-06-09T09:15:00Z",
    "open":   1836.90,
    "high":   1839.36,
    "low":    1836.90,
    "close":  1839.36,
    "volume": 164790
  }
]
```

**Error responses:**

| Code  | Reason                          |
|-------|---------------------------------|
| `404` | Instrument token not found      |
| `400` | `from` is equal to or after `to`|

---

## Requirements

- Python 3.11+
- Windows PowerShell

---

## How to Run

**Step 1 — Clone the repo and navigate into it**
```powershell
git clone https://github.com/mansichotaliya22/Tradex_Assignment.git
cd tradex-assignment
```

**Step 2 — Create a virtual environment**
```powershell
py -3.11 -m venv venv
```

**Step 3 — Activate the virtual environment**
```powershell
venv\Scripts\Activate.ps1
```

> If you get a permissions error, run this first:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

**Step 4 — Install dependencies**
```powershell
pip install -r requirements.txt
pip install aiofiles
```

**Step 5 — Start the server**
```powershell
uvicorn app.main:app --reload --port 8000
```

Wait until you see:
```
Loaded 3015 ticks successfully.
INFO:     Application startup complete.
```

**Step 6 — Open the browser UI**
```
http://127.0.0.1:8000
```

Swagger API docs are also available at:
```
http://127.0.0.1:8000/docs
```

---

## How to Test

Open a second PowerShell window, activate the venv, and run:

```powershell
venv\Scripts\Activate.ps1
pytest tests/ -v
```

**Expected result:**
```
tests/test_api.py::test_health                               PASSED
tests/test_api.py::test_unknown_instrument_returns_404       PASSED
tests/test_api.py::test_invalid_date_range_returns_400       PASSED
tests/test_api.py::test_unknown_instrument_daily_returns_404 PASSED
tests/test_api.py::test_1min_candle_shape                    PASSED
tests/test_api.py::test_1min_candle_high_gte_low             PASSED
tests/test_api.py::test_1min_specific_bucket_values          PASSED
tests/test_api.py::test_1min_volume_is_positive              PASSED
tests/test_api.py::test_daily_candle_shape                   PASSED
tests/test_api.py::test_daily_specific_values                PASSED
tests/test_ohlcv.py::test_ohlc_calculation                   PASSED
tests/test_ohlcv.py::test_out_of_order_ticks                 PASSED
tests/test_ohlcv.py::test_volume_delta                       PASSED
tests/test_ohlcv.py::test_invalid_date_range                 PASSED

14 passed
```

**What the tests verify:**
- Exact candle values for bucket `2026-06-09T14:57` — `open=1774.16, high=1777.94, low=1771.15, close=1777.94, volume=26843`
- Exact daily candle — `open=1836.9, high=1848.4, low=1717.5, close=1791.28, volume=6,479,823`
- Out-of-order ticks produce correct open and close
- Volume delta is always positive
- Unknown instrument returns 404
- Reversed date range returns 400

---

## Sample Requests

```powershell
# Health check
curl http://127.0.0.1:8000/health

# 1-minute candles — token 738561
curl "http://127.0.0.1:8000/ohlcv/1min?instrument_token=738561&from=2026-06-09T09:00:00Z&to=2026-06-09T16:00:00Z"

# Daily candle — token 738561
curl "http://127.0.0.1:8000/ohlcv/daily?instrument_token=738561&from=2026-06-09T00:00:00Z&to=2026-06-09T23:59:59Z"

# 1-minute candles — token 408065
curl "http://127.0.0.1:8000/ohlcv/1min?instrument_token=408065&from=2026-06-09T09:00:00Z&to=2026-06-09T16:00:00Z"
```

---

## Design Tradeoff

**On-the-fly SQL aggregation vs. pre-materialised candle tables**

Candles are computed at query time directly from the `ticks` table, rather than being pre-computed and stored in a separate table at ingest time.

The reason is the out-of-order tick problem. If a candle for the `09:17` bucket is written at ingest time and a late tick for `09:17` arrives five seconds later, the stored candle is now wrong — and there is no easy way to detect this without comparing every new tick against every existing candle.

By keeping only raw ticks and computing candles on demand, the SQL always sees the complete set of ticks for a bucket before aggregating. Correctness is guaranteed regardless of arrival order.

The tradeoff is query speed. For a production system with millions of ticks, scanning the full `ticks` table on every request would be too slow. The right next step is a background job that materialises candles into a `candles_1min` table after a short settling window — say, 5 minutes after a bucket closes — while keeping the `ticks` table as the source of truth for recomputation if needed.

---

## Environment Variables

| Variable       | Default               | Description                        |
|----------------|-----------------------|------------------------------------|
| `DATABASE_URL` | `sqlite:///./ticks.db`| SQLAlchemy-compatible database URL |
| `TICKS_PATH`   | `ticks.jsonl`         | Path to the input tick data file   |
