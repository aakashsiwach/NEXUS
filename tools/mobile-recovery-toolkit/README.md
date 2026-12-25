# NEXUS Mobile Recovery Toolkit

Windows-first, read-only Android diagnostics and owner-authorized backup utility. Initial target: OPPO A12.

## Safety contract
- Diagnostics do not change phone state.
- No PIN guessing, lock-screen bypass, exploits, credential extraction, or unauthorized access.
- No factory reset, bootloader unlock, firmware flashing, partition writes, or driver replacement.
- Copying is offered only when Android has already authorized this computer and exposes the selected files.
- USB detection does not imply access to user data or decryption of protected storage.

## v0.1 capabilities
1. Windows USB/Plug-and-Play inventory using read-only PowerShell queries.
2. ADB availability and device-state diagnostics.
3. MTP/portable-device presence checks.
4. OPPO vendor ID highlighting (VID_22D9) without assuming a PID proves model identity.
5. Copy accessible shared-storage files using ADB pull, only for one already-authorized online device.
6. SHA-256 manifest for copied files.
7. Diagnostic JSON export.

## Requirements
- Windows 10/11
- Python 3.11+
- PySide6
- Android SDK Platform Tools (adb.exe), optional for diagnostics and required for ADB copy

## Run
    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m nexus_toolkit

Get Platform Tools from https://developer.android.com/tools/releases/platform-tools

## Backup workflow
1. Unlock the phone normally and choose File Transfer if Android offers it.
2. If using ADB, authorize the computer through Android's normal prompt.
3. Refresh diagnostics and confirm exactly one device is listed as device, not unauthorized/offline.
4. Select a shared-storage folder and PC destination; review the confirmation prompt.
5. Verify the generated SHA-256 manifest.

For the current OPPO A12 case, the forgotten screen PIN and absent MTP/ADB access mean this workflow will not unlock or access internal storage.

## Layout
- nexus_toolkit/diagnostics.py: read-only Windows and ADB inspection
- nexus_toolkit/backup.py: authorized ADB pull and SHA-256 manifest
- nexus_toolkit/reporting.py: JSON report export
- nexus_toolkit/ui.py: PySide6 desktop UI
- tests/: safety tests

## Roadmap
- v0.1: diagnostics, authorized ADB pull, integrity manifest, reports.
- v0.2: SD-card read-only workflow and device profiles.
- v0.3: backup catalog, duplicate detection, restore planning with explicit confirmation.
- Later: signed Windows packaging and broader OEM validation.

This is not a forensic laboratory tool and cannot defeat Android encryption or screen-lock protections. Recovery feasibility depends on device condition, Android version, encryption state, credentials, and previously configured access.
