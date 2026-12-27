"""Reject untrusted Host headers (DNS rebinding) and cross-site browser writes before handlers run."""
from urllib.parse import urlsplit

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

LOOPBACK_HOSTS = frozenset({'localhost', '127.0.0.1', '::1'})


def _origin(value):
    try:
        parsed = urlsplit(value)
        if parsed.scheme not in {'http', 'https', 'tauri'} or not parsed.hostname:
            return None
        if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            return None
        port = parsed.port or {'http': 80, 'https': 443}.get(parsed.scheme)
        return parsed.scheme, parsed.hostname.lower(), port
    except ValueError:
        return None


def _parse_allowed_host(value):
    raw = (value or '').strip()
    if not raw:
        return None
    try:
        if '://' in raw:
            parsed = urlsplit(raw)
            if parsed.scheme not in {'http', 'https'} or not parsed.hostname:
                return None
        else:
            parsed = urlsplit('http://' + raw)
            if not parsed.hostname:
                return None
        if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            return None
        return parsed.hostname.lower(), parsed.port
    except ValueError:
        return None


class BrowserWriteOriginMiddleware:
    def __init__(self, app, allowed_origins, allowed_hosts=()):
        self.app = app
        self.allowed = {_origin(value) for value in allowed_origins} - {None}
        self.allowed_hosts = {_parse_allowed_host(value) for value in allowed_hosts} - {None}
        self.cors_hosts = {
            host
            for scheme, host, _port in self.allowed
            if scheme in {'http', 'https'} and host != 'tauri.localhost'
        }

    def _is_trusted_target(self, target):
        if target is None:
            return False
        _scheme, host, port = target
        if host in LOOPBACK_HOSTS:
            return True
        if target in self.allowed or host in self.cors_hosts:
            return True
        return (host, None) in self.allowed_hosts or (host, port) in self.allowed_hosts

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        hosts = headers.getlist('host')
        target = _origin(scope['scheme'] + '://' + hosts[0]) if len(hosts) == 1 else None
        if not self._is_trusted_target(target):
            response = JSONResponse(
                {'detail': 'This host is not allowed to access Voicebox.'},
                status_code=403,
            )
            return await response(scope, receive, send)
        if scope['method'] in {'GET', 'HEAD', 'OPTIONS'}:
            return await self.app(scope, receive, send)
        origins = headers.getlist('origin')
        if origins:
            origin = _origin(origins[0]) if len(origins) == 1 else None
            allowed = origin is not None and (origin in self.allowed or origin == target)
        else:
            # CLI/native clients omit Origin. Browser cross-site form/fetch writes
            # still fail closed when Fetch Metadata identifies their source.
            allowed = headers.get('sec-fetch-site') != 'cross-site'
        if not allowed:
            response = JSONResponse(
                {'detail': 'This website is not allowed to change Voicebox or generate audio.'},
                status_code=403,
            )
            return await response(scope, receive, send)
        return await self.app(scope, receive, send)
