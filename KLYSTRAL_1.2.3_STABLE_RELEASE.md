# Klystral 1.2.3 Stable Hotfix — NVIDIA

Klystral 1.2.3 is a Windows x64 NVIDIA-channel portable hotfix.

## Hotfix changes

- Fixes Smart Setup apply buttons for active sources without a stable file label. The selected profile applies to the current session; the app saves it per source when an identity is available.
- Keeps recommendations gated by the active processing mode and actual runtime readiness, with a clear reason when a profile cannot run.
- Prevents missing calibration and source-rate measurements from raising QML binding errors while Settings loads.

## Compatibility and limits

- Windows x64 portable package; NVIDIA stable channel.
- AMD packages remain candidate-only pending physical-device validation.
- DLSS and other vendor effects still require compatible hardware, drivers, and user-supplied runtime files.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and update manifest after offline signing.
- Corresponding source archive, SHA-256 checksums, and rollback evidence.
