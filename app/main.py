from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
import os

from .database import SessionLocal, engine
from .loader import load_data
from .schemas import CandleResponse, HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_data()
    yield


app = FastAPI(title="TradeX Assignment", lifespan=lifespan)

# Serve static files (the UI)
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok"}


@app.get("/ohlcv/1min", response_model=List[CandleResponse])
def get_ohlcv_1min(
    instrument_token: int,
    from_: str = Query(..., alias="from"),
    to: str = Query(..., alias="to"),
):
    db = SessionLocal()

    check = db.execute(
        text("SELECT 1 FROM ticks WHERE instrument_token = :token LIMIT 1"),
        {"token": instrument_token}
    ).fetchone()

    if not check:
        db.close()
        raise HTTPException(status_code=404, detail="Instrument not found")

    if from_ >= to:
        db.close()
        raise HTTPException(status_code=400, detail="'from' must be before 'to'")

    sql = text("""
        WITH all_buckets AS (
            SELECT
                strftime('%Y-%m-%dT%H:%M:00Z', datetime(ts)) AS bucket,
                last_price,
                volume,
                ROW_NUMBER() OVER (
                    PARTITION BY strftime('%Y-%m-%dT%H:%M:00Z', datetime(ts))
                    ORDER BY ts ASC
                ) AS rn_asc,
                ROW_NUMBER() OVER (
                    PARTITION BY strftime('%Y-%m-%dT%H:%M:00Z', datetime(ts))
                    ORDER BY ts DESC
                ) AS rn_desc
            FROM ticks
            WHERE
                instrument_token = :token
                AND ts <= :to_ts
        ),
        candles AS (
            SELECT
                bucket,
                MAX(CASE WHEN rn_asc  = 1 THEN last_price END) AS open,
                MAX(last_price)                                  AS high,
                MIN(last_price)                                  AS low,
                MAX(CASE WHEN rn_desc = 1 THEN last_price END) AS close,
                MAX(volume)                                      AS max_vol
            FROM all_buckets
            GROUP BY bucket
        ),
        with_volume AS (
            SELECT
                bucket,
                open, high, low, close,
                max_vol - COALESCE(
                    LAG(max_vol) OVER (ORDER BY bucket), 0
                ) AS volume
            FROM candles
        )
        SELECT * FROM with_volume
        WHERE bucket >= :from_ts
        ORDER BY bucket
    """)

    rows = db.execute(sql, {
        "token": instrument_token,
        "from_ts": from_,
        "to_ts": to,
    }).fetchall()

    db.close()

    return [
        CandleResponse(
            bucket=row.bucket,
            open=row.open,
            high=row.high,
            low=row.low,
            close=row.close,
            volume=max(int(row.volume), 0),
        )
        for row in rows
    ]


@app.get("/ohlcv/daily", response_model=List[CandleResponse])
def get_ohlcv_daily(
    instrument_token: int,
    from_: str = Query(..., alias="from"),
    to: str = Query(..., alias="to"),
):
    db = SessionLocal()

    check = db.execute(
        text("SELECT 1 FROM ticks WHERE instrument_token = :token LIMIT 1"),
        {"token": instrument_token}
    ).fetchone()

    if not check:
        db.close()
        raise HTTPException(status_code=404, detail="Instrument not found")

    if from_ >= to:
        db.close()
        raise HTTPException(status_code=400, detail="'from' must be before 'to'")

    sql = text("""
        WITH all_buckets AS (
            SELECT
                strftime('%Y-%m-%d', datetime(ts)) AS bucket,
                last_price,
                volume,
                ROW_NUMBER() OVER (
                    PARTITION BY strftime('%Y-%m-%d', datetime(ts))
                    ORDER BY ts ASC
                ) AS rn_asc,
                ROW_NUMBER() OVER (
                    PARTITION BY strftime('%Y-%m-%d', datetime(ts))
                    ORDER BY ts DESC
                ) AS rn_desc
            FROM ticks
            WHERE
                instrument_token = :token
                AND ts <= :to_ts
        ),
        candles AS (
            SELECT
                bucket,
                MAX(CASE WHEN rn_asc  = 1 THEN last_price END) AS open,
                MAX(last_price)                                  AS high,
                MIN(last_price)                                  AS low,
                MAX(CASE WHEN rn_desc = 1 THEN last_price END) AS close,
                MAX(volume)                                      AS max_vol
            FROM all_buckets
            GROUP BY bucket
        ),
        with_volume AS (
            SELECT
                bucket,
                open, high, low, close,
                max_vol - COALESCE(
                    LAG(max_vol) OVER (ORDER BY bucket), 0
                ) AS volume
            FROM candles
        )
        SELECT * FROM with_volume
        WHERE bucket >= :from_date
        ORDER BY bucket
    """)

    from_date = from_[:10]

    rows = db.execute(sql, {
        "token": instrument_token,
        "from_date": from_date,
        "to_ts": to,
    }).fetchall()

    db.close()

    return [
        CandleResponse(
            bucket=row.bucket,
            open=row.open,
            high=row.high,
            low=row.low,
            close=row.close,
            volume=max(int(row.volume), 0),
        )
        for row in rows
    ]