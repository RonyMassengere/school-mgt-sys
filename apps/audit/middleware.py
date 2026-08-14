"""
Audit middleware for lightweight request auditing.

This middleware marks requests in process_view and, after the view is processed,
attempts to create an audit log via create_audit_log(...). All calls to the
external audit API are guarded so that failures do not affect request handling.

The class implements the simple callable-middleware interface compatible with
Django (has __init__ and __call__, and defines process_view).
"""
from typing import Any

# Try to import the real audit helper; if it's not available, fall back to a
# no-op so that middleware never breaks request processing.
try:
    from .services import create_audit_log  # type: ignore
except Exception:  # pragma: no cover - safe fallback
    def create_audit_log(*args: Any, **kwargs: Any) -> None:
        return None


class AuditMiddleware:
    """Middleware that marks requests and creates a simple audit entry.

    - process_view sets request._audit_start = True to mark the request for
      auditing.
    - After the view finishes (or an exception occurs), the middleware attempts
      to call create_audit_log(request=..., action='REQUEST', status_code=...,
      app_label=None, model_name=None).
    - All audit calls are wrapped in try/except so they cannot interfere with
      normal request processing.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        """Call the next middleware / view and then attempt to record an audit.

        The middleware keeps overhead minimal: it only checks request._audit_start
        and invokes create_audit_log once. Any errors during auditing are silently
        ignored so request handling remains unaffected.
        """
        try:
            response = self.get_response(request)
        except Exception:
            # If view raised, try to log a 500 then re-raise the exception.
            if getattr(request, "_audit_start", False):
                try:
                    create_audit_log(
                        request=request,
                        action="REQUEST",
                        status_code=500,
                        app_label=None,
                        model_name=None,
                    )
                except Exception:
                    pass
            raise

        # Successful response path
        if getattr(request, "_audit_start", False):
            try:
                create_audit_log(
                    request=request,
                    action="REQUEST",
                    status_code=getattr(response, "status_code", None),
                    app_label=None,
                    model_name=None,
                )
            except Exception:
                # Swallow errors to avoid affecting response delivery
                pass

        return response

    def process_view(self, request, view_func, view_args, view_kwargs) -> None:
        """Mark the request as started for auditing in a cheap way.

        Using a simple private attribute keeps the middleware cheap and avoids
        imposing work on every request unless the view lifecycle actually
        reaches process_view.
        """
        try:
            request._audit_start = True
        except Exception:
            # Defensive: if attribute assignment fails, ignore and continue.
            pass
        return None
