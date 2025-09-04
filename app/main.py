from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import timedelta
import re

from .database import Base, engine, SessionLocal
from .models import ShortURL, Click
from .schemas import CreateShortURLRequest, CreateShortURLResponse, StatsResponse, ClickData
from .utils import now_utc, isoformat_z, generate_code, mask_ip, base_url_from_request
from .logging_middleware import LoggingMiddleware

app = FastAPI(title="URL Shortener Service")  # generic

# Apply logging middleware
app.add_middleware(LoggingMiddleware)

# Create tables
Base.metadata.create_all(bind=engine)

# --------------- DB dependency ----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --------------- Error helpers ----------------
def json_error(status: int, code: str, message: str):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})

# --------------- Routes ----------------
@app.post("/shorturls", response_model=CreateShortURLResponse, status_code=201)
def create_short_url(payload: CreateShortURLRequest, request: Request, db: Session = Depends(get_db)):
    # Validity minutes
    valid = payload.validity if payload.validity is not None else 30
    if valid <= 0:
        raise HTTPException(status_code=400, detail={"error": {"code": "BAD_REQUEST", "message": "validity must be positive"}})

    # Shortcode handling
    if payload.shortcode:
        # ensure unique
        existing = db.scalar(select(ShortURL).where(ShortURL.shortcode == payload.shortcode))
        if existing:
            raise HTTPException(status_code=409, detail={"error": {"code": "SHORTCODE_TAKEN", "message": "shortcode already exists"}})
        shortcode = payload.shortcode
    else:
        # generate unique
        for length in (6, 7, 8):
            for _ in range(5):
                candidate = generate_code(length)
                if not db.scalar(select(ShortURL).where(ShortURL.shortcode == candidate)):
                    shortcode = candidate
                    break
            else:
                continue
            break
        else:
            raise HTTPException(status_code=500, detail={"error": {"code": "GENERATION_FAILED", "message": "could not allocate shortcode"}})

    created_at = now_utc()
    expiry = created_at + timedelta(minutes=valid)

    su = ShortURL(
        shortcode=shortcode,
        original_url=str(payload.url),
        created_at=created_at,
        valid_minutes=valid,
        expiry=expiry,
        clicks_count=0,
    )
    db.add(su)
    db.commit()

    base = base_url_from_request(request)
    return CreateShortURLResponse(shortLink=f"{base}/{shortcode}", expiry=isoformat_z(expiry))

@app.get("/{shortcode}")
def redirect(shortcode: str, request: Request, db: Session = Depends(get_db)):
    su = db.scalar(select(ShortURL).where(ShortURL.shortcode == shortcode))
    if not su:
        return json_error(404, "NOT_FOUND", "shortcode does not exist")

    now = now_utc()
    if now > su.expiry:
        return json_error(410, "EXPIRED", "short link has expired")  # 410 Gone

    # Record click
    referrer = request.headers.get("referer")  # spelled 'referer' in HTTP
    client_ip = request.client.host if request.client else None
    geo = mask_ip(client_ip)

    click = Click(shorturl_id=su.id, timestamp=now, referrer=referrer, geo=geo)
    su.clicks_count += 1
    db.add(click)
    db.add(su)
    db.commit()

    return RedirectResponse(url=su.original_url, status_code=307)

@app.get("/shorturls/{shortcode}", response_model=StatsResponse)
def stats(shortcode: str, request: Request, db: Session = Depends(get_db)):
    su = db.scalar(select(ShortURL).where(ShortURL.shortcode == shortcode))
    if not su:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "shortcode does not exist"}})

    base = base_url_from_request(request)

    clicks = db.scalars(select(Click).where(Click.shorturl_id == su.id).order_by(Click.timestamp.asc())).all()
    click_data = [ClickData(timestamp=isoformat_z(c.timestamp), referrer=c.referrer, geo=c.geo) for c in clicks]

    return StatsResponse(
        shortcode=su.shortcode,
        shortLink=f"{base}/{su.shortcode}",
        originalUrl=su.original_url,
        createdAt=isoformat_z(su.created_at),
        expiry=isoformat_z(su.expiry),
        validMinutes=su.valid_minutes,
        clicks=su.clicks_count,
        clickData=click_data,
    )

# --------- Exception normalization ---------
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    # If detail already in error format, pass through
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return json_error(exc.status_code, "HTTP_EXCEPTION", str(exc.detail))
