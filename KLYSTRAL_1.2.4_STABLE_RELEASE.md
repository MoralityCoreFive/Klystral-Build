# Klystral 1.2.4 Stable Hotfix — NVIDIA

Klystral 1.2.4 is a Windows x64 NVIDIA-channel portable hotfix.

## Hotfix changes

- Smart Setup refreshes its recommendations while its Settings page is open, so source and runtime-readiness changes are reflected without leaving the page. It updates the recommendation list only when its data changes.
- Preset management adds versioned portable settings backup and import. The import preview lists recognized setting names, reports unknown entries, and rejects invalid or unsupported files without replacing the existing profile.
- The settings archive uses a fixed preference allowlist. It excludes media, media paths, device identifiers, credentials, runtime files and preset libraries; custom presets retain their separate backup and merge flow.

## Compatibility and limits

- Windows x64 portable package; NVIDIA stable channel.
- AMD packages remain candidate-only pending physical-device validation.
- DLSS and other vendor effects still require compatible hardware, drivers and user-supplied runtime files.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and update manifest after offline signing.
- Corresponding source archive, SHA-256 checksums and build records.
