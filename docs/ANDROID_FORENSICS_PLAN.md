# NEXUS Android Forensics: Scope and Roadmap

## Mission
Support lawful, owner-authorized preservation and acquisition of Android evidence without defeating authentication or compromising encryption.

## Initial target
Owner-reported device: OPPO A12, powered on, PIN locked, no known registered security email, ADB previously not authorized, and MTP not visible.

## Technical constraints
- Android user data is protected by device credentials and encryption.
- ADB is useful only when debugging was enabled and this host was authorized in advance.
- MTP typically requires an unlocked session and an explicit USB file-transfer selection.
- A tool running on a PC cannot legitimately derive the PIN or decrypt user data merely from the USB connection.
- Factory reset, bootloader unlocking, firmware flashing, and partition modification are out of scope because they can destroy access to the data.

## MVP
The read-only ADB probe records host/tool availability, device connection state, and a limited set of public build properties only if the device is already authorized. It creates a timestamped JSON report with a SHA-256 digest.

## Roadmap
1. Read-only diagnostics: ADB state and authorized device properties.
2. Evidence manifest: Hash and catalogue files already exported by the owner.
3. Backup inspection: Parse owner-provided local Android/Google backup exports without logging into accounts or bypassing access controls.
4. Diagnostic parsing: Parse bug reports and logs supplied by the owner, with sensitive values redacted by default.
5. Authenticated acquisition adapters: Consider only documented Android APIs and channels that require normal device authentication and explicit user authorization.

## Acceptance criteria
- No command sends reset, reboot, flash, unlock, erase, format, or credential-guessing instructions.
- No attempt is made to bypass PIN, biometrics, secure boot, or file-based encryption.
- Unauthorized ADB devices receive no shell commands.
- Reports clearly distinguish observed facts from assumptions.
- Evidence exports are hashed and original files are never modified.
