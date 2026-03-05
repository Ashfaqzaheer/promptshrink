"""Security middleware for PromptShrink API."""

import time
from collections import defaultdict
from typing import Callable, Dict
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from ..utils.logging import get_logger

logger = get_logger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware to prevent abuse.
    
    Limits requests per IP address within a time window.
    """
    
    def __init__(
        self,
        app: ASGIApp,
        requests_per_minute: int = 60,
        requests_per_hour: int = 1000
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        self.minute_requests: Dict[str, list] = defaultdict(list)
        self.hour_requests: Dict[str, list] = defaultdict(list)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with rate limiting."""
        # Exempt health check endpoint from rate limiting
        if request.url.path == "/health":
            return await call_next(request)
        
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()
        
        # Clean old entries
        self._clean_old_entries(client_ip, current_time)
        
        # Check minute limit
        if len(self.minute_requests[client_ip]) >= self.requests_per_minute:
            logger.warning(
                f"Rate limit exceeded for IP {client_ip}",
                event_type="rate_limit_exceeded",
                client_ip=client_ip,
                limit_type="minute"
            )
            return JSONResponse(
                status_code=429,
                content={
                    "error_message": "Rate limit exceeded. Please try again later.",
                    "status_code": 429
                }
            )
        
        # Check hour limit
        if len(self.hour_requests[client_ip]) >= self.requests_per_hour:
            logger.warning(
                f"Rate limit exceeded for IP {client_ip}",
                event_type="rate_limit_exceeded",
                client_ip=client_ip,
                limit_type="hour"
            )
            return JSONResponse(
                status_code=429,
                content={
                    "error_message": "Hourly rate limit exceeded. Please try again later.",
                    "status_code": 429
                }
            )
        
        # Record request
        self.minute_requests[client_ip].append(current_time)
        self.hour_requests[client_ip].append(current_time)
        
        response = await call_next(request)
        return response
    
    def _clean_old_entries(self, client_ip: str, current_time: float):
        """Remove entries older than the time windows."""
        # Clean minute window (60 seconds)
        self.minute_requests[client_ip] = [
            t for t in self.minute_requests[client_ip]
            if current_time - t < 60
        ]
        
        # Clean hour window (3600 seconds)
        self.hour_requests[client_ip] = [
            t for t in self.hour_requests[client_ip]
            if current_time - t < 3600
        ]


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to limit request body size.
    
    Prevents large payloads that could cause memory issues.
    """
    
    def __init__(self, app: ASGIApp, max_size_mb: float = 10.0):
        super().__init__(app)
        self.max_size_bytes = int(max_size_mb * 1024 * 1024)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with size limit check."""
        content_length = request.headers.get("content-length")
        
        if content_length:
            content_length = int(content_length)
            if content_length > self.max_size_bytes:
                logger.warning(
                    f"Request body too large: {content_length} bytes",
                    event_type="request_too_large",
                    content_length=content_length,
                    max_size=self.max_size_bytes
                )
                return JSONResponse(
                    status_code=413,
                    content={
                        "error_message": f"Request body too large. Maximum size is {self.max_size_bytes / (1024 * 1024):.1f}MB",
                        "status_code": 413
                    }
                )
        
        response = await call_next(request)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to responses.
    
    Implements security best practices similar to Helmet.js.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        # Content Security Policy
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "frame-ancestors 'none'"
        )
        
        return response


class InputSanitizationMiddleware(BaseHTTPMiddleware):
    """
    Middleware for basic input sanitization.
    
    Validates that provider names are from whitelist.
    """
    
    ALLOWED_PROVIDERS = {"openai", "anthropic", "gemini", "groq", "local"}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate provider parameter if present."""
        # Only check POST requests to /compress and /validate-connection
        if request.method == "POST" and request.url.path in ["/compress", "/validate-connection"]:
            try:
                body = await request.body()
                # Re-create request with body for downstream processing
                request._body = body
                
                # Parse JSON to check provider
                import json
                try:
                    data = json.loads(body.decode())
                    provider = data.get("provider", "").lower()
                    
                    if provider and provider not in self.ALLOWED_PROVIDERS:
                        logger.warning(
                            f"Invalid provider attempted: {provider}",
                            event_type="invalid_provider",
                            provider=provider
                        )
                        return JSONResponse(
                            status_code=400,
                            content={
                                "error_message": f"Invalid provider. Allowed providers: {', '.join(sorted(self.ALLOWED_PROVIDERS))}",
                                "status_code": 400
                            }
                        )
                except json.JSONDecodeError:
                    # Let FastAPI handle JSON parsing errors
                    pass
            except Exception as e:
                logger.error(f"Error in input sanitization: {e}")
        
        response = await call_next(request)
        return response
