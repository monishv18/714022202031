# URL Shortener Microservice — Design

## Architecture
- Single FastAPI service.
- SQLite via SQLAlchemy for persistence.
- Request-scoped DB session with dependency injection.
- Structured logging middleware (per-request correlation id).

## Data Model
**ShortURL**
- `id` (int, PK)
- `shortcode` (str, unique, indexed)
- `original_url` (str)
- `created_at` (UTC datetime)
- `valid_minutes` (int)
- `expiry` (UTC datetime, indexed)
- `clicks_count` (int)

**Click**
- `id` (int, PK)
- `shorturl_id` (FK → ShortURL.id, indexed)
- `timestamp` (UTC datetime)
- `referrer` (nullable str)
- `geo` (nullable str)

## Key Design Decisions
- **Validity default**: 30 minutes when `validity` is omitted.
- **Shortcode rules**: alphanumeric only, 3–32 length. Custom codes are validated and must be unique.
- **Redirection**: HTTP 307 used to preserve method/headers; alternative 302 would also work.
- **Expiry behavior**: Expired links return `410 Gone`.
- **Coarse geo**: based on masked client IP; avoids third-party lookups to keep the service offline-friendly.
- **Error schema**: `{ "error": { "code": "...", "message": "..." } }`.
- **Observability**: structured logs at INFO with request id and latency.


## Endpoints Summary
- `POST /shorturls` → create short link.
- `GET  /{shortcode}` → redirect and record click.
- `GET  /shorturls/{shortcode}` → fetch stats.

## Future Enhancements
- Rate limiting & authentication.
- Custom domains per user.
- Soft delete / extend validity.
- Export analytics (CSV).
