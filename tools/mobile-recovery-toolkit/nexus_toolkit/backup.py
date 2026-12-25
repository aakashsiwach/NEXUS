"""Copy only selected files from an already-authorized Android device."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ALLOWED_ROOTS = ("/sdcard/", "/storage/emulated/0/")

class BackupError(RuntimeError):
    pass

def validate_remote_path(remote_path: str) -> str:
    value = remote_path.strip()
    if not value.startswith(ALLOWED_ROOTS) or ".." in Path(value).parts:
        raise BackupError("Choose a shared-storage path under /sdcard/ or /storage/emulated/0/.")
    return value

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def create_manifest(destination: Path, source: str) -> Path:
    files = []
    for item in sorted(p for p in destination.rglob("*") if p.is_file() and p.name != "nexus-manifest.json"):
        files.append({"relative_path": str(item.relative_to(destination)), "size_bytes": item.stat().st_size,
                      "sha256": sha256_file(item)})
    output = destination / "nexus-manifest.json"
    output.write_text(json.dumps({"created_at": datetime.now(timezone.utc).isoformat(),
        "source_device_path": source, "files": files}, indent=2), encoding="utf-8")
    return output

def pull_shared_storage(adb_path: str, serial: str, remote_path: str, destination: str,
                        progress: Callable[[str], None] | None = None) -> Path:
    remote = validate_remote_path(remote_path)
    if not serial or not adb_path or not os.path.isfile(adb_path):
        raise BackupError("ADB executable and selected device are required.")
    target = Path(destination).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    probe = subprocess.run([adb_path, "-s", serial, "get-state"], capture_output=True, text=True,
        timeout=10, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if probe.returncode or probe.stdout.strip() != "device":
        raise BackupError("Device is not online and authorized. No files were copied.")
    if progress:
        progress(f"Copying {remote} to {target}; source files are not modified.")
    result = subprocess.run([adb_path, "-s", serial, "pull", remote, str(target)],
        capture_output=True, text=True, timeout=3600, check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise BackupError(result.stderr.strip() or result.stdout.strip() or "ADB pull failed.")
    create_manifest(target, remote)
    return target
