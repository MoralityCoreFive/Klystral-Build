# Klystral 1.2.2 Stable Hotfix — NVIDIA

Klystral 1.2.2 is a Windows x64 NVIDIA-channel portable hotfix.

## Hotfix changes

- Adds a configurable 5, 10, 15, or 30-second keyboard seek step. Shift+Left and Shift+Right provide a fixed 30-second jump.
- Improves portable diagnostics for package flavor, required x64 components, OpenSSL, optional NVIDIA runtime architecture, and NGX identity configuration.
- Fixes Smart Setup recommendations being unavailable when the optional saved-preset catalog has no built-in entries; applying a profile now preserves saved color and audio settings.
- Keeps diagnostic paths relative to the portable folder and does not load vendor DLLs as part of the scan.

## Compatibility and limits

- Windows x64 portable package; NVIDIA stable channel.
- AMD packages remain candidate-only pending physical-device validation.
- DLSS and other vendor effects still require compatible hardware, drivers, and user-supplied runtime files.
- The portable Doctor checks file headers and configuration fields; successful effect initialization still depends on the running GPU and driver.
- The 0.3.0 baseline predates the Klystral update trust key and must be moved to a newer standalone portable package manually.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and update manifest after offline signing.
- Corresponding source archive, SHA-256 checksums, and rollback evidence.
