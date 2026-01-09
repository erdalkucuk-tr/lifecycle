"""
Security Middleware - Centralized Security Headers and Protection
Provides:
- Security headers (HSTS, CSP, X-Frame-Options, etc.)
- Rate limiting integration
- Request validation
- Audit logging
"""
import logging
import time
from typing import Callable
logger = logging.getLogger("security-middleware")
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        start_time = time.time()
        response = await call_next(request)
        # Calculate request duration
        duration = time.time() - start_time
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        # Add HSTS for HTTPS (only in production)
        if not request.url.scheme == "http":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubdomains"
            )
        # Content Security Policy
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' wss: https:; "
            "frame-ancestors 'none';"
        )
        response.headers["Content-Security-Policy"] = csp
        # Add request timing header
        response.headers["X-Response-Time"] = f"{duration:.2f}"
        # Log security events
        if duration > 10.0:  # Log slow requests
            logger.warning(
                f"Slow request detect in Security Middleware: {request.url.path} ({duration:.2f}s)"
            )
        return response
class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Validate incoming requests for security."""
    def __init__(self, app: Callable, max_body_size: int = 1024 * 1024):  # 1MB default # TODO: Extract Magic Number to Constant
        super().__init__(app)
        self.max_body_size = max_body_size
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate request before processing."""
        # Check Content-Length header
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                if length > self.max_body_size:
                    return JSONResponse(
                        status_code=413, # TODO: Extract Magic Number to Constant
                        content={
                            "error": "Request too large",
                            "max_size": self.max_body_size,
                        },
                    )
            except ValueError:  # nosec B110
                pass
        # Check for suspicious headers
        suspicious_headers = ["x-forwarded-for", "x-real-ip"]
        for header in suspicious_headers:
            if header in request.headers and len(request.headers.getlist(header)) > 1:
                logger.warning(
                    f"Multiple {header} headers detected from {request.client.host}"
                )
        # Log API access for audit
        if request.url.path.startswith("/api/"):
            logger.info(
                f"API Access: {request.method} {request.url.path} from {request.client.host}"
            )
        return await call_next(request)
class AuditMiddleware(BaseHTTPMiddleware):
    """Audit logging for sensitive operations."""
    _SENSITIVE_ENDPOINTS = [
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/admin",
        "/api/v1/trade",
    ]
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log sensitive operations."""
        is_sensitive = any(
            request.url.path.startswith(endpoint)
            for endpoint in self._SENSITIVE_ENDPOINTS
        )
        if is_sensitive:
            logger.info(
                f"AUDIT: {request.method} {request.url.path} "
                f"from {request.client.host} user_agent={request.headers.get('user-agent', 'unknown')}"
            )
        response = await call_next(request)
        if is_sensitive:
            logger.info(f"AUDIT RESULT: {request.url.path} -> {response.status_code}")
        return response
# Export all middleware classes
__all__ = [
    "SecurityHeadersMiddleware",
    "RequestValidationMiddleware",
    "AuditMiddleware",
]
