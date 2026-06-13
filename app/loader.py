import json
import os

from .database import Base, engine, SessionLocal
from .models import Tick


def load_data():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    # Skip loading if data already exists (avoid duplicates on restart)
    if db.query(Tick).first() is not None:
        print("Data already loaded, skipping.")
        db.close()
        return

    ticks_path = os.getenv("TICKS_PATH", "ticks.jsonl")

    if not os.path.exists(ticks_path):
        print(f"WARNING: ticks file not found at {ticks_path}")
        db.close()
        return

    batch = []
    with open(ticks_path, "r") as file:
        for line in file:
            data = json.loads(line)
            batch.append(Tick(
                instrument_token=data["instrument_token"],
                ts=data["ts"],
                last_price=data["last_price"],
                volume=data["volume"]
            ))

    db.bulk_save_objects(batch)
    db.commit()
    db.close()

    print(f"Loaded {len(batch)} ticks successfully.")


if __name__ == "__main__":
    load_data()