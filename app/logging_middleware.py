import time
import uuid
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("app")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        rid = str(uuid.uuid4())[:8]
        client_ip = request.client.host if request.client else None
        path = request.url.path
        method = request.method

        response = None
        try:
            response = await call_next(request)
            return response
        finally:
            dur_ms = int((time.time() - start) * 1000)
            status = response.status_code if response else 500
            logger.info(
                "rid=%s ip=%s %s %s status=%s dur_ms=%s",
                rid, client_ip, method, path, status, dur_ms
            )
