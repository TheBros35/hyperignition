import base64
import functools
import logging

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render

from .services import VmControlError, VmNotAllowedError, list_vms, start_vm, stop_vm

logger = logging.getLogger(__name__)


def require_basic_auth(view_func):
    """Gate the browser dashboard with HTTP Basic Auth. No-op if unconfigured."""

    @functools.wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not settings.DASHBOARD_USER:
            return view_func(request, *args, **kwargs)

        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if auth_header.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
                user, _, password = decoded.partition(":")
            except (ValueError, UnicodeDecodeError):
                user, password = "", ""

            if user == settings.DASHBOARD_USER and password == settings.DASHBOARD_PASSWORD:
                return view_func(request, *args, **kwargs)

        response = HttpResponse("Authentication required", status=401)
        response["WWW-Authenticate"] = 'Basic realm="Hyper-V Control"'
        return response

    return wrapped


@require_basic_auth
def dashboard(request):
    error = None
    vms = []
    try:
        vms = list_vms()
    except VmControlError as exc:
        error = str(exc)

    return render(request, "vmcontrol/dashboard.html", {"vms": vms, "error": error})


@require_basic_auth
def dashboard_start(request, vm_name):
    if request.method == "POST":
        try:
            start_vm(vm_name)
            messages.success(request, f"Start requested for '{vm_name}'.")
        except (VmControlError, VmNotAllowedError) as exc:
            messages.error(request, f"Couldn't start '{vm_name}': {exc}")
    return redirect("dashboard")


@require_basic_auth
def dashboard_stop(request, vm_name):
    if request.method == "POST":
        force = request.POST.get("force") == "1"
        try:
            stop_vm(vm_name, force=force)
            messages.success(request, f"Stop requested for '{vm_name}'.")
        except (VmControlError, VmNotAllowedError) as exc:
            messages.error(request, f"Couldn't stop '{vm_name}': {exc}")
    return redirect("dashboard")
