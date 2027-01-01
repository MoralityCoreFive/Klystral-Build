# Klystral 1.2.9 Stable — NVIDIA

Klystral 1.2.9 is a Windows x64 NVIDIA-channel portable release built from pinned source tag `v2.2.7` at commit `41c34fad845625b09c5c553c6abf6a50da7d90f3`.

## Updates

- Brings the portable build baseline forward and reapplies the full Klystral feature set against the updated source.
- Keeps the application interface English-only, including joined capture labels, runtime notices and diagnostics.
- Improves runtime readiness and effect activation reporting so a detected file is distinguished from a feature that has initialized and produced output.
- Includes Smart Setup recommendations, per-effect memory safeguards, playback recovery, Quality Lab comparisons, motion-review notes, audio health indicators and HDR display-state refresh.
- Adds portable playlist handling and settings backup/import with reviewable changes.
- Preserves signed portable update delivery and rollback checks.

## Compatibility

- Windows x64 portable package. NVIDIA stable channel.
- Existing 1.2.8 installations can update through the signed stable feed.
- AMD packages remain outside this stable release because physical AMD validation is unavailable.
- Proprietary GPU runtimes and model files are not included. Install only compatible runtime files you are authorized to use.
- A detected runtime file alone does not prove that the selected effect will initialize or produce output.

## Release checks

The release is published only after the Windows CI build, package checks, launcher startup, relocation, rollback simulation, checksum verification, corresponding-source archive and artifact attestations succeed. The signed updater manifest is verified against the embedded public key.

## Assets

- NVIDIA standalone portable ZIP.
- Signed NVIDIA versioned update ZIP and matching update manifest.
- Corresponding source archive, SHA-256 checksums and rollback evidence.
