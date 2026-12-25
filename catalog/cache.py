import hashlib
import json
from functools import wraps

from django.conf import settings
from django.core.cache import cache
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response


CATALOG_VERSION_KEY = "catalog:version"


def current_catalog_version():
    cache.add(CATALOG_VERSION_KEY, 1, timeout=None)
    return cache.get(CATALOG_VERSION_KEY, 1)


def invalidate_catalog_cache():
    current_catalog_version()
    cache.incr(CATALOG_VERSION_KEY)


def cache_catalog_response(resource):
    def decorate(view_method):
        @wraps(view_method)
        def wrapped(self, request, *args, **kwargs):
            if request.method != "GET":
                return view_method(self, request, *args, **kwargs)

            request_key = (
                f"{request.get_full_path()}|"
                f"{request.META.get('HTTP_ACCEPT', '')}"
            )
            digest = hashlib.sha256(request_key.encode("utf-8")).hexdigest()
            cache_key = (
                f"catalog:{resource}:v{current_catalog_version()}:{digest}"
            )
            cached_data = cache.get(cache_key)
            if cached_data is not None:
                return Response(cached_data)

            response = view_method(self, request, *args, **kwargs)
            if response.status_code == 200:
                cache.set(
                    cache_key,
                    json.loads(JSONRenderer().render(response.data)),
                    timeout=settings.CATALOG_CACHE_TTL,
                )
            return response

        return wrapped

    return decorate
