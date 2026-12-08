from django.conf import settings
from django.http import HttpResponsePermanentRedirect


class CanonicalHostMiddleware:
    """
    301 www./alias hosts to the canonical host, and http to https when the
    proxy says the request came in over http (X-Forwarded-Proto).
    Only active when CANONICAL_HOST is set, so dev and tests are unaffected.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.host = getattr(settings, "CANONICAL_HOST", "")

    def __call__(self, request):
        if self.host:
            host = request.get_host().split(":")[0].lower()
            proto = request.META.get("HTTP_X_FORWARDED_PROTO", "").split(",")[0].strip().lower()
            local = host in ("localhost", "127.0.0.1")
            if not local and (host != self.host or proto == "http"):
                return HttpResponsePermanentRedirect(f"https://{self.host}{request.get_full_path()}")
        return self.get_response(request)
