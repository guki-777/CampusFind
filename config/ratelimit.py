"""Simple cache-backed rate limiting helper for sensitive views."""

from functools import wraps

from django.contrib import messages
from django.core.cache import cache
from django.shortcuts import redirect


def _get_client_ip(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def rate_limit_post(key_prefix: str, max_attempts: int = 10, window_seconds: int = 300, redirect_to: str | None = None):
    """
    Throttle POST requests per user/IP using Django's cache backend.
    Allows GET requests through without incrementing counters.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.method == "POST":
                identity = f"user:{request.user.pk}" if request.user.is_authenticated else f"ip:{_get_client_ip(request)}"
                cache_key = f"rl:{key_prefix}:{identity}"
                count = cache.get(cache_key, 0)
                if count >= max_attempts:
                    messages.error(
                        request,
                        "Too many requests in a short period. Please wait a few minutes and try again.",
                    )
                    if redirect_to:
                        return redirect(redirect_to)
                    return redirect(request.path)
                if count == 0:
                    cache.set(cache_key, 1, timeout=window_seconds)
                else:
                    try:
                        cache.incr(cache_key)
                    except ValueError:
                        cache.set(cache_key, count + 1, timeout=window_seconds)
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
