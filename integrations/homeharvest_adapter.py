
import os, sys, json
from datetime import datetime
from typing import Optional

try:
    from homeharvest import scrape_property
except Exception:
    print("Install homeharvest: pip install homeharvest")
    raise

APP_DIR = os.environ.get("APP_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
if APP_DIR not in sys.path: sys.path.insert(0, APP_DIR)

from db import init_db, SessionLocal
from ingestion import upsert_listing

def run_once():
    LOCATIONS = os.environ.get("HH_LOCATIONS","Atlanta, GA;Savannah, GA").split(";")
    TYPES = os.environ.get("HH_TYPES","for_sale;for_rent").split(";")
    PAST_DAYS = int(os.environ.get("HH_PAST_DAYS","1"))
    init_db()
    ins=upd=skp=0
    with SessionLocal() as db:
        for loc in LOCATIONS:
            for lt in TYPES:
                props = scrape_property(location=loc, listing_type=lt, past_days=PAST_DAYS, return_type="pydantic", limit=1000)
                records = list(props) if not hasattr(props, "to_dict") else props.to_dict(orient="records")
                for p in records:
                    addr = getattr(getattr(p,"address",None),"formatted_address",None) if not isinstance(p, dict) else p.get("address")
                    rec = {
                        "source":"homeharvest",
                        "url": getattr(p,"property_url",None) if not isinstance(p, dict) else p.get("property_url"),
                        "address": addr,
                        "city": getattr(getattr(p,"address",None),"city",None) if not isinstance(p, dict) else p.get("city"),
                        "state": getattr(getattr(p,"address",None),"state",None) if not isinstance(p, dict) else p.get("state"),
                        "postal_code": getattr(getattr(p,"address",None),"zip_code",None) if not isinstance(p, dict) else p.get("zip_code"),
                        "price": getattr(p,"list_price",None) if not isinstance(p, dict) else p.get("list_price"),
                    }
                    res = upsert_listing(db, rec)
                    if res["action"]=="inserted": ins+=1
                    elif res["action"]=="updated": upd+=1
                    else: skp+=1
    print(json.dumps({"inserted":ins,"updated":upd,"skipped":skp}, indent=2))

if __name__ == "__main__":
    run_once()
