
import hashlib, re
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from db import Listing

_RE_PUNCT = re.compile(r"[^\w\s]")
SUFFIX_MAP = {"st":"street","ave":"avenue","blvd":"boulevard","rd":"road","ln":"lane","dr":"drive","trl":"trail","hwy":"highway","pkwy":"parkway","ct":"court","pl":"place","cir":"circle"}

def normalize_address(addr: str) -> str:
    if not addr: return ""
    s = _RE_PUNCT.sub(" ", addr.lower().strip())
    return " ".join(SUFFIX_MAP.get(p,p) for p in s.split() if p)

def address_key(address: str, city: Optional[str], state: Optional[str], postal: Optional[str], unit: Optional[str]) -> str:
    parts = [normalize_address(address), (city or "").lower().strip(), (state or "").lower().strip(), (postal or "").strip(), (unit or "").lower().strip()]
    return " | ".join([p for p in parts if p])

def url_hash(url: Optional[str]) -> Optional[str]:
    if not url: return None
    return hashlib.sha256(url.strip().lower().encode("utf-8")).hexdigest()

def upsert_listing(db: Session, data: Dict[str, Any]) -> Dict[str, Any]:
    akey = address_key(data.get("address",""), data.get("city"), data.get("state"), data.get("postal_code"), data.get("unit"))
    uhash = url_hash(data.get("url"))

    existing = db.query(Listing).filter(Listing.url_hash == uhash).one_or_none() if uhash else None
    if not existing and akey:
        existing = db.query(Listing).filter(Listing.address_key == akey).one_or_none()

    if existing:
        existing.price = data.get("price", existing.price)
        existing.status = data.get("status", existing.status)
        existing.updated_at = data.get("updated_at", existing.updated_at)
        existing.description = data.get("description", existing.description)
        existing.first_image_url = data.get("first_image_url", existing.first_image_url)
        db.add(existing); db.commit()
        return {"action":"updated","id":existing.id}
    else:
        rec = Listing(
            source=data.get("source"), url=data.get("url"), url_hash=uhash,
            address=data.get("address"), address_key=akey, city=data.get("city"), state=data.get("state"),
            postal_code=data.get("postal_code"), unit=data.get("unit"),
            latitude=data.get("latitude"), longitude=data.get("longitude"),
            price=data.get("price"), beds=data.get("beds"), baths=data.get("baths"),
            sqft=data.get("sqft"), lot_size=data.get("lot_size"), year_built=data.get("year_built"),
            description=data.get("description"), first_image_url=data.get("first_image_url"),
            listed_at=data.get("listed_at"), updated_at=data.get("updated_at"),
            status=data.get("status","active"), categories=data.get("categories"), notes=data.get("notes"),
        )
        db.add(rec)
        try:
            db.commit()
            return {"action":"inserted","id":rec.id}
        except IntegrityError:
            db.rollback()
            return {"action":"skipped_duplicate"}
