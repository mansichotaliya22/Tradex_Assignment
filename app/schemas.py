from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class CandleResponse(BaseModel):
    bucket: str
    open: float
    high: float
    low: float
    close: float
    volume: int