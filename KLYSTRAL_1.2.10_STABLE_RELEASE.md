# Klystral 1.2.10 Stable — NVIDIA

Klystral 1.2.10 is a Windows x64 NVIDIA-channel portable hotfix built from pinned source tag `v2.2.7` at commit `41c34fad845625b09c5c553c6abf6a50da7d90f3`.

## Hotfix changes

- Renames the deployed QML module directory, module identifier and player load path to Klystral.
- Updates the portable update package and package verifier to require the Klystral QML entry point.
- Preserves the English interface, signed stable updater, runtime readiness reporting and the features shipped in 1.2.9.

## Compatibility

- Windows x64 portable package. NVIDIA stable channel.
- Existing 1.2.9 installations can update through the signed stable feed.
- AMD packages remain outside this stable release because physical AMD validation is unavailable.
- Proprietary GPU runtimes and model files are not included. Install only compatible runtime files you are authorized to use.
- A detected runtime file alone does not prove that the selected effect will initialize or produce output.

## Release checks

The release is published only after the Windows CI build, playback/UI regression suite, package checks, launcher smoke test, portable dependency closure, relocation, rollback simulation, checksum verification, Microsoft Defender scan, corresponding-source archive and artifact attestations succeed. The signed updater manifest is verified against the embedded public key.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and matching update manifest.
- Corresponding source archive, SHA-256 checksums and rollback evidence.
