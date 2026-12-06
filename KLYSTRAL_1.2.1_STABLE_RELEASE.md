# Klystral 1.2.1 Stable Hotfix — NVIDIA

Klystral 1.2.1 is a Windows x64 portable NVIDIA-channel hotfix.

## Hotfix changes

- Adds the signed, versioned NVIDIA update archive and manifest to the stable release flow so compatible updater-enabled Klystral installs can download and verify this update.
- Adds bulk backup and merge for custom preset libraries. Imports preview conflicts, preserve the current default preset, and avoid replacing existing entries.
- Keeps user data and manually supplied runtime files in the portable root while application files are staged and switched.

## Compatibility

- Windows x64 portable package; NVIDIA stable channel.
- AMD packages remain QA candidates pending physical-device validation.
- DLSS and other vendor effects still require compatible hardware, drivers and user-supplied runtime files.
- The 0.3.0 baseline predates the Klystral update trust key and must be moved to a newer standalone portable package manually.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and update manifest.
- Corresponding source archive, SHA-256 checksums and rollback evidence.
