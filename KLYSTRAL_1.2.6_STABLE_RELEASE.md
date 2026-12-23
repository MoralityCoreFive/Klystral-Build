# Klystral 1.2.6 Stable — NVIDIA

Klystral 1.2.6 is a Windows x64 NVIDIA-channel portable release.

## Updates

- Removes inherited product wording from the active player, diagnostics and virtual-camera identity.
- Reworks remaining English-interface text and removes Chinese-language entries from the shipped locale catalog.
- Aligns build verification with the current Klystral executable, test targets and logging environment.
- Keeps the signed portable updater feed and runtime readiness checks in the release package.

## Compatibility and limits

- Windows x64 portable package; NVIDIA stable channel.
- This release rotates the updater verification key. Users on 1.2.5 or earlier must install 1.2.6 manually once. Later updates can use the new signed feed.
- AMD packages remain candidate-only pending physical-device validation.
- DLSS and other vendor effects require compatible hardware, drivers and user-supplied runtime files.
- Japanese and other non-Chinese locales remain available.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and matching update manifest.
- Corresponding source archive, SHA-256 checksums and rollback evidence.
