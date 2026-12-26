"""Small cache-backed limiter. Per process with the default cache; use a shared cache at scale."""
from django.core.cache import cache


def _ident(request):
    if request.user.is_authenticated:
        return f'u{request.user.pk}'
    # Render's proxy appends the real client address as the last X-Forwarded-For entry.
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return forwarded.split(',')[-1].strip() or request.META.get('REMOTE_ADDR', '')


def too_many(request, scope, limit, window):
    """Count this hit and return True once more than `limit` arrive within `window` seconds."""
    key = f'rl:{scope}:{_ident(request)}'
    cache.add(key, 0, window)
    try:
        return cache.incr(key) > limit
    except ValueError:
        cache.set(key, 1, window)
        return False
