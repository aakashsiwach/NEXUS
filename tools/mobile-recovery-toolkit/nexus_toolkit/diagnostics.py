"""Read-only Android and Windows diagnostics. No device state is changed."""
from __future__ import annotations
import json
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

@dataclass
class Check:
    name: str
    status: str
    detail: str

def run(command: list[str], timeout: int = 12) -> tuple[int, str, str]:
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"Command not found: {command[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", "Command timed out"
    except OSError as exc:
        return 1, "", str(exc)

def find_adb(configured_path: str | None = None) -> str | None:
    if configured_path and os.path.isfile(configured_path):
        return configured_path
    return shutil.which("adb")

def inspect_adb(adb_path: str | None = None) -> dict[str, Any]:
    adb = find_adb(adb_path)
    if not adb:
        return {"available": False, "path": None, "version": None, "devices": [],
                "detail": "ADB not found. Install official Android SDK Platform Tools."}
    _, version, version_err = run([adb, "version"])
    rc, output, err = run([adb, "devices", "-l"])
    devices = []
    for line in output.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and not parts[0].startswith("*"):
            devices.append({"serial": parts[0], "state": parts[1], "details": " ".join(parts[2:])})
    return {"available": True, "path": adb, "version": version or version_err,
            "devices": devices, "devices_exit_code": rc, "detail": err}

def inspect_windows_usb() -> dict[str, Any]:
    if os.name != "nt":
        return {"available": False, "devices": [], "detail": "Windows PnP inventory requires Windows."}
    script = r"""$items = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match '^(USB|SWD)\' -or $_.Class -match 'WPD|USB' } | Select-Object Status,Class,FriendlyName,InstanceId; $items | ConvertTo-Json -Depth 3 -Compress"""
    rc, output, err = run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], 20)
    if rc != 0:
        return {"available": False, "devices": [], "detail": err or output or f"PowerShell exit {rc}"}
    try:
        parsed = json.loads(output) if output else []
        if isinstance(parsed, dict):
            parsed = [parsed]
        devices = []
        for item in parsed:
            instance = str(item.get("InstanceId", ""))
            cls = str(item.get("Class", ""))
            devices.append({"status": str(item.get("Status", "")), "class": cls,
                "name": str(item.get("FriendlyName", "")), "instance_id": instance,
                "is_oppo_vendor": "VID_22D9" in instance.upper(),
                "is_mtp_class": cls.upper() in {"WPD", "PORTABLEDEVICE"}})
        return {"available": True, "devices": devices, "detail": ""}
    except (json.JSONDecodeError, AttributeError, TypeError) as exc:
        return {"available": False, "devices": [], "detail": f"PnP parse error: {exc}"}

def run_diagnostics(adb_path: str | None = None) -> dict[str, Any]:
    adb, pnp = inspect_adb(adb_path), inspect_windows_usb()
    states = [d["state"] for d in adb.get("devices", [])]
    oppo = any(d["is_oppo_vendor"] for d in pnp["devices"])
    mtp = any(d["is_mtp_class"] for d in pnp["devices"])
    checks = [
        Check("Windows USB inventory", "OK" if pnp["available"] else "UNAVAILABLE",
              f"{len(pnp['devices'])} present PnP entries" if pnp["available"] else pnp["detail"]),
        Check("OPPO vendor interface", "DETECTED" if oppo else "NOT DETECTED",
              "VID_22D9 indicates USB enumeration only, not file access." if oppo else "No present VID_22D9 device found."),
        Check("MTP / portable device", "DETECTED" if mtp else "NOT DETECTED",
              "Windows reports a portable-device class entry." if mtp else "No WPD/Portable Device class entry found."),
        Check("ADB", "AVAILABLE" if adb["available"] else "NOT INSTALLED", adb["version"] or adb["detail"]),
        Check("ADB authorization", "AUTHORIZED" if "device" in states else "UNAUTHORIZED" if "unauthorized" in states else "OFFLINE" if "offline" in states else "NO DEVICE",
              "Backup requires an already-authorized online device.")]
    return {"generated_at": datetime.now(timezone.utc).isoformat(), "application": "NEXUS Mobile Recovery Toolkit",
            "version": "0.1.0", "checks": [asdict(c) for c in checks], "adb": adb, "windows_pnp": pnp,
            "safety": {"mode": "read-only diagnostics", "no_device_changes": True,
                       "note": "USB detection does not imply MTP, ADB authorization, or decryption."}}
