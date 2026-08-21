import functools
import json
import logging

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .services import VmControlError, VmNotAllowedError, get_vm_status, list_vms, start_vm, stop_vm

logger = logging.getLogger(__name__)


def require_api_key(view_func):
    """Simple shared-secret auth via the X-API-Key header. No-op if API_KEY is unset."""

    @functools.wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if settings.API_KEY:
            supplied = request.headers.get("X-API-Key", "")
            if supplied != settings.API_KEY:
                return JsonResponse({"status": "error", "error": "unauthorized"}, status=401)
        return view_func(request, *args, **kwargs)

    return wrapped


def _handle(fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
        return JsonResponse({"status": "ok", "result": result})
    except VmNotAllowedError as exc:
        return JsonResponse({"status": "error", "error": str(exc)}, status=403)
    except VmControlError as exc:
        logger.warning("VM control error: %s", exc)
        return JsonResponse({"status": "error", "error": str(exc)}, status=502)


@csrf_exempt
@require_api_key
@require_http_methods(["GET"])
def vm_list(request):
    return _handle(list_vms)


@csrf_exempt
@require_api_key
@require_http_methods(["GET"])
def vm_status(request, vm_name):
    return _handle(get_vm_status, vm_name)


@csrf_exempt
@require_api_key
@require_http_methods(["POST"])
def vm_start(request, vm_name):
    return _handle(start_vm, vm_name)


@csrf_exempt
@require_api_key
@require_http_methods(["POST"])
def vm_stop(request, vm_name):
    force = False
    if request.body:
        try:
            payload = json.loads(request.body)
            force = bool(payload.get("force", False))
        except json.JSONDecodeError:
            pass
    return _handle(stop_vm, vm_name, force=force)
