# Klystral 1.2.7 Stable — NVIDIA

Klystral 1.2.7 is a Windows x64 NVIDIA-channel portable release.

## Updates

- Pins the player interface, launcher messages and update dialogs to English, regardless of the Windows locale or older saved preferences.
- Removes alternate interface-language choices and ships the English UI catalog only.
- Keeps legacy preference imports compatible by normalizing their language setting to English.
- Preserves selectable languages for subtitles, OCR and live translation content.

## Compatibility and limits

- Windows x64 portable package; NVIDIA stable channel.
- Existing 1.2.6 installations can use the signed stable update feed.
- AMD packages remain candidate-only pending physical-device validation.
- DLSS and other vendor effects require compatible hardware, drivers and user-supplied runtime files.
- Internal developer log messages may retain source-language text.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and matching update manifest.
- Corresponding source archive, SHA-256 checksums and rollback evidence.
