from sqlalchemy import Column, Integer, Float, String, BigInteger

from .database import Base


class Tick(Base):
    __tablename__ = "ticks"

    id = Column(Integer, primary_key=True, index=True)

    instrument_token = Column(Integer, index=True)

    ts = Column(String, index=True)  # stored as ISO string, indexed for filtering

    last_price = Column(Float)

    volume = Column(BigInteger)  # cumulative volume — can be very large