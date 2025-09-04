from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from .database import Base

class ShortURL(Base):
    __tablename__ = "shorturls"
    id = Column(Integer, primary_key=True, index=True)
    shortcode = Column(String(64), unique=True, index=True, nullable=False)
    original_url = Column(String(2048), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    valid_minutes = Column(Integer, nullable=False, default=30)
    expiry = Column(DateTime(timezone=True), index=True, nullable=False)
    clicks_count = Column(Integer, nullable=False, default=0)

    clicks = relationship("Click", back_populates="shorturl", cascade="all, delete-orphan")

class Click(Base):
    __tablename__ = "clicks"
    id = Column(Integer, primary_key=True, index=True)
    shorturl_id = Column(Integer, ForeignKey("shorturls.id"), index=True, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    referrer = Column(String(2048), nullable=True)
    geo = Column(String(128), nullable=True)

    shorturl = relationship("ShortURL", back_populates="clicks")

Index("ix_clicks_shorturl_id_timestamp", Click.shorturl_id, Click.timestamp)
