
import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///listings.db")
engine = create_engine(DATABASE_URL, echo=False, future=True, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

class Listing(Base):
    __tablename__ = "listings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(50), nullable=True)
    url = Column(Text, nullable=True)
    url_hash = Column(String(64), nullable=True, index=True)
    address = Column(Text, nullable=True)
    address_key = Column(String(255), nullable=True, index=True)
    city = Column(String(100), nullable=True)
    state = Column(String(20), nullable=True)
    postal_code = Column(String(20), nullable=True)
    unit = Column(String(50), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    price = Column(Integer, nullable=True)
    beds = Column(Float, nullable=True)
    baths = Column(Float, nullable=True)
    sqft = Column(Integer, nullable=True)
    lot_size = Column(Float, nullable=True)
    year_built = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    first_image_url = Column(Text, nullable=True)
    first_image_phash = Column(String(32), nullable=True)
    listed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)
    status = Column(String(30), nullable=True, default="active")
    reviewed = Column(Boolean, default=False, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)
    categories = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    modified_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    __table_args__ = (
        UniqueConstraint("url_hash", name="uq_url_hash"),
        UniqueConstraint("address_key", name="uq_address_key"),
    )

def init_db():
    Base.metadata.create_all(bind=engine)
