"""
Thin wrapper around pywinrm for issuing Hyper-V control commands
(Start-VM / Stop-VM / Get-VM) against a remote Windows host.
"""
import json
import logging
import re

import winrm
from django.conf import settings

logger = logging.getLogger(__name__)

# Only allow VM names made of word chars, spaces, hyphens, underscores, and dots.
# This is a defense-in-depth check before the name is interpolated into a
# PowerShell script string — it does not replace the allowlist.
_SAFE_NAME_RE = re.compile(r"^[\w \-.]{1,128}$")


class VmControlError(Exception):
    """Raised for any failure talking to, or executing on, the Hyper-V host."""


class VmNotAllowedError(VmControlError):
    """Raised when a VM name fails the allowlist or safe-name check."""


def _validate_vm_name(vm_name: str) -> str:
    vm_name = (vm_name or "").strip()

    if not vm_name or not _SAFE_NAME_RE.match(vm_name):
        raise VmNotAllowedError(f"'{vm_name}' is not a valid VM name.")

    allowlist = settings.HYPERV_VM_ALLOWLIST
    if allowlist and vm_name not in allowlist:
        raise VmNotAllowedError(f"'{vm_name}' is not in the allowed VM list.")

    return vm_name


def _get_session() -> winrm.Session:
    if not settings.HYPERV_HOST or not settings.HYPERV_USER:
        raise VmControlError("HYPERV_HOST / HYPERV_USER are not configured.")

    scheme = "https" if settings.HYPERV_USE_SSL else "http"
    endpoint = f"{scheme}://{settings.HYPERV_HOST}:{settings.HYPERV_PORT}/wsman"

    return winrm.Session(
        endpoint,
        auth=(settings.HYPERV_USER, settings.HYPERV_PASSWORD),
        transport=settings.HYPERV_TRANSPORT,
        server_cert_validation=settings.HYPERV_CERT_VALIDATION,
    )


def _run_ps(script: str):
    session = _get_session()
    try:
        result = session.run_ps(script)
    except Exception as exc:  # noqa: BLE001 - surface as a domain error
        logger.exception("WinRM call failed")
        raise VmControlError(f"WinRM call failed: {exc}") from exc

    stdout = result.std_out.decode(errors="replace").strip()
    stderr = result.std_err.decode(errors="replace").strip()

    if result.status_code != 0:
        raise VmControlError(stderr or f"Command exited with status {result.status_code}")

    return stdout, stderr


def get_vm_status(vm_name: str) -> str:
    vm_name = _validate_vm_name(vm_name)
    script = f"""
    $ErrorActionPreference = 'Stop'
    $vm = Get-VM -Name '{vm_name}'
    $vm.State.ToString()
    """
    stdout, _ = _run_ps(script)
    return stdout


def start_vm(vm_name: str) -> str:
    vm_name = _validate_vm_name(vm_name)
    script = f"""
    $ErrorActionPreference = 'Stop'
    $vm = Get-VM -Name '{vm_name}'
    if ($vm.State -ne 'Running') {{
        Start-VM -Name '{vm_name}'
        'started'
    }} else {{
        'already running'
    }}
    """
    stdout, _ = _run_ps(script)
    return stdout


def stop_vm(vm_name: str, force: bool = False) -> str:
    vm_name = _validate_vm_name(vm_name)
    stop_cmd = f"Stop-VM -Name '{vm_name}'" + (" -Force" if force else "")
    script = f"""
    $ErrorActionPreference = 'Stop'
    $vm = Get-VM -Name '{vm_name}'
    if ($vm.State -ne 'Off') {{
        {stop_cmd}
        'stopped'
    }} else {{
        'already off'
    }}
    """
    stdout, _ = _run_ps(script)
    return stdout


def list_vms():
    """Return parsed list of dicts: [{Name, State, CPUUsage, MemoryAssigned}, ...].

    If HYPERV_VM_ALLOWLIST is set, results are filtered down to just those names.
    """
    # Wrapping in @(...) forces ConvertTo-Json to always emit an array,
    # even when there's exactly one VM (otherwise it emits a bare object).
    # State is explicitly cast to a string — otherwise ConvertTo-Json
    # sometimes serializes the VMState enum as its raw integer (e.g. 2, 3).
    script = """
    $ErrorActionPreference = 'Stop'
    @(Get-VM | Select-Object Name, @{Name='State';Expression={$_.State.ToString()}}, CPUUsage, MemoryAssigned) | ConvertTo-Json -Compress
    """
    stdout, _ = _run_ps(script)

    try:
        vms = json.loads(stdout) if stdout else []
    except json.JSONDecodeError as exc:
        raise VmControlError(f"Unexpected output from Get-VM: {stdout!r}") from exc

    allowlist = settings.HYPERV_VM_ALLOWLIST
    if allowlist:
        vms = [vm for vm in vms if vm.get("Name") in allowlist]

    return vms
