import random
import re
from datetime import datetime, timezone
from fastapi import Request

ALPHANUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
SHORTCODE_REGEX = re.compile(r"^[A-Za-z0-9]{3,32}$")

def now_utc():
    return datetime.now(timezone.utc)

def isoformat_z(dt: datetime) -> str:
    # Return ISO 8601 with trailing 'Z'
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def generate_code(length: int = 6) -> str:
    return ''.join(random.choice(ALPHANUM) for _ in range(length))

def mask_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    if ':' in ip:  # IPv6 (very coarse: first 4 segments shown)
        parts = ip.split(':')
        shown = parts[:4]
        return ':'.join(shown + ['*'] * (8 - len(shown)))
    # IPv4
    try:
        a,b,c,d = ip.split('.')
        return f"{a}.{b}.x.x"
    except Exception:
        return ip

def base_url_from_request(request: Request) -> str:
    # Compose scheme://host from incoming request
    scheme = request.url.scheme
    host = request.headers.get('host') or request.url.netloc
    return f"{scheme}://{host}"
