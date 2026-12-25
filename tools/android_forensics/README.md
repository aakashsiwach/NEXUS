# NEXUS Android Forensics (Read-only MVP)

This module is a non-invasive diagnostics and evidence-preservation helper. It does not unlock devices, bypass PINs, exploit Android, change device state, or extract private app data.

## Scope
- Detect whether ADB is installed and callable.
- Record ADB server/device state.
- Read basic device properties only when Android reports an already-authorized ADB connection.
- Save a timestamped JSON diagnostic report and SHA-256 hash.
- Make no changes to the connected phone.

## Requirements
- Python 3.10+
- Android Platform Tools (adb) on PATH
- USB debugging must already be enabled and this computer must already be authorized on the phone to read device properties.

## Usage
From the repository root:
    python -m tools.android_forensics.device_probe --output artifacts/oppo-a12-diagnostic.json

The command only runs read-only ADB queries: adb version, adb devices -l, adb -s SERIAL get-state, and (only for an authorized device) selected getprop reads.

## OPPO A12 recovery notes
A locked phone with no previously authorized ADB host generally cannot provide internal-storage access through ADB. MTP normally requires the device to be unlocked and file transfer to be selected. Android file-based encryption is designed to protect user data while the device is locked.

Do not use this toolkit to reset, flash, unlock the bootloader, alter partitions, or remove credentials. Those actions can permanently destroy access to encrypted data. For the actual OPPO A12, preserve power and seek an OPPO-authorized, data-preserving assessment. Do not approve a reset or firmware reinstall.

## Future safe extensions
- Hash and catalogue files that the owner has already exported through an authenticated channel.
- Create chain-of-custody manifests for acquired files.
- Parse user-provided Android bug reports and exported diagnostic archives.
- Detect and report backup locations without attempting account access.

Any acquisition feature must require an already authenticated, explicitly authorized channel and must preserve original evidence.
