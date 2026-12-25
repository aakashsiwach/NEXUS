"""Read-only Android/ADB diagnostics for NEXUS.

This module intentionally does not attempt lock-screen bypass, exploit execution,
credential guessing, bootloader operations, flashing, reset, or private-data extraction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def run_read_only(command: list[str], timeout: int = 8) -> dict[str, Any]:
    """Run a bounded diagnostic command and capture its result."""
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout.strip(),
            "stderr": completed.stderr.strip(),
        }
    except subprocess.TimeoutExpired:
        return {"command": command, "error": f"Timed out after {timeout}s"}
    except OSError as exc:
        return {"command": command, "error": str(exc)}


def parse_devices(output: str) -> list[dict[str, str]]:
    devices: list[dict[str, str]] = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        entry = {"serial": parts[0], "state": parts[1]}
        for token in parts[2:]:
            if ":" in token:
                key, value = token.split(":", 1)
                entry[key] = value
        devices.append(entry)
    return devices


def collect_report() -> dict[str, Any]:
    adb_path = shutil.which("adb")
    report: dict[str, Any] = {
        "tool": "NEXUS Android Forensics Read-only MVP",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "read-only diagnostics; no device modifications or data extraction",
        "adb": {"installed": bool(adb_path), "path": adb_path},
        "devices": [],
        "notes": [
            "Unauthorized ADB connections cannot be used to read device properties.",
            "MTP file transfer usually requires the phone to be unlocked.",
            "This tool does not bypass Android authentication or encryption.",
        ],
    }

    if not adb_path:
        report["adb"]["error"] = "adb executable was not found on PATH"
        return report

    version = run_read_only([adb_path, "version"])
    devices_result = run_read_only([adb_path, "devices", "-l"])
    report["adb"]["version_check"] = version
    report["adb"]["devices_check"] = devices_result

    if devices_result.get("returncode") != 0:
        return report

    for device in parse_devices(devices_result.get("stdout", "")):
        item: dict[str, Any] = dict(device)
        serial = device["serial"]
        if device["state"] == "device":
            state_result = run_read_only([adb_path, "-s", serial, "get-state"])
            item["state_check"] = state_result
            if state_result.get("returncode") == 0:
                props: dict[str, str] = {}
                for prop in (
                    "ro.product.manufacturer",
                    "ro.product.model",
                    "ro.build.version.release",
                    "ro.build.version.sdk",
                ):
                    result = run_read_only([adb_path, "-s", serial, "shell", "getprop", prop])
                    if result.get("returncode") == 0 and result.get("stdout"):
                        props[prop] = result["stdout"]
                item["read_only_properties"] = props
        elif device["state"] == "unauthorized":
            item["access"] = "ADB host is not authorized; no further device commands were sent."
        elif device["state"] == "offline":
            item["access"] = "ADB reports the device offline; no recovery or state-changing action was attempted."
        report["devices"].append(item)

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect read-only Android ADB diagnostics.")
    parser.add_argument("--output", type=Path, help="Optional JSON report destination.")
    args = parser.parse_args()

    report = collect_report()
    serialized = json.dumps(report, indent=2, sort_keys=True)
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    output = json.dumps({"report": report, "report_sha256": digest}, indent=2, sort_keys=True)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
        print(f"Report written to: {args.output}")
        print(f"SHA-256: {digest}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
