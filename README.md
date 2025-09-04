# URL Shortener Microservice (Interview-Ready)

A production-style HTTP microservice for shortening URLs with analytics and robust error handling.

## Features
- Create short URLs with **global uniqueness**.
- Optional **custom shortcode** (validated).
- **Default validity:** 30 minutes (override with `validity` in minutes).
- **Redirection** endpoint that tracks clicks: timestamp, referrer, and coarse-grained geo (masked IP).
- **Statistics** endpoint for each shortcode.
- Structured logging middleware.
- SQLite storage via SQLAlchemy (self-contained).

## Quick Start

```bash
# 1) Create and activate a virtual env (recommended)
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

# 2) Install deps
pip install -r requirements.txt

# 3) Run the service
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

The service will be available at: `http://localhost:8080`

> The base URL in responses is inferred from the incoming request's scheme+Host header.

## API

### 1) Create Short URL
- **Method:** `POST`
- **Route:** `/shorturls`
- **Request Body (JSON):**
```json
{
  "url": "https://example.com/some/very/long/path",
  "validity": 45,
  "shortcode": "abcD12"
}
```
- `url` *(required)*: original long URL (must be valid http/https).
- `validity` *(optional)*: minutes before expiry. Defaults to **30** if omitted.
- `shortcode` *(optional)*: desired custom code; must be alphanumeric (3–32). If omitted, a unique code is generated.

**Success (201):**
```json
{
  "shortLink": "http://localhost:8080/abcD12",
  "expiry": "2025-01-01T00:30:00Z"
}
```

**Error responses** use JSON like:
```json
{ "error": { "code": "BAD_REQUEST", "message": "explanation" } }
```

### 2) Redirect by Shortcode
- **Method:** `GET`
- **Route:** `/{shortcode}`
- Redirects (307) to the original URL and records a click (timestamp, referrer, coarse geo).  
- If expired → `410 Gone` with JSON error.

### 3) Retrieve Short URL Statistics
- **Method:** `GET`
- **Route:** `/shorturls/{shortcode}`
- **Success (200):**
```json
{
  "shortcode": "abcD12",
  "shortLink": "http://localhost:8080/abcD12",
  "originalUrl": "https://example.com/some/very/long/path",
  "createdAt": "2025-01-01T00:00:00Z",
  "expiry": "2025-01-01T00:30:00Z",
  "validMinutes": 30,
  "clicks": 2,
  "clickData": [
    {"timestamp": "2025-01-01T00:01:03Z", "referrer": "https://ref.site", "geo": "192.168.x.x"},
    {"timestamp": "2025-01-01T00:05:44Z", "referrer": null, "geo": "10.0.x.x"}
  ]
}
```

## Design Notes
- Storage: SQLite file `data.db` (created automatically).
- Coarse geo: masked client IP (e.g., `203.0.x.x`), avoiding any external lookup.
- Shortcode generation: random Base62 until unique; custom code validated via regex.
- Error handling: centralized exception handlers return consistent JSON.
- Logging: middleware logs method, path, status, latency, request id, and client IP.

## Project Layout
```
app/
  main.py
  database.py
  models.py
  schemas.py
  utils.py
  logging_middleware.py
requirements.txt
README.md
DESIGN.md
```

## Minimal cURL Test
```bash
# Create
curl -X POST http://localhost:8080/shorturls   -H "Content-Type: application/json"   -d '{"url":"https://example.com","validity":1}'
# Visit the shortLink printed above to trigger a redirect+click
# Stats
curl http://localhost:8080/shorturls/<SHORTCODE_FROM_ABOVE>
```
