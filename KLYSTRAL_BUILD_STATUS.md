# Klystral 0.3.0 — build status and evidence

## What this kit actually delivers

This is a buildable-source workflow, not a precompiled Windows application. It is designed to fetch the exact public upstream source revision, apply the Klystral patches, compile on a Windows 2022 runner, and create a separate portable package whose entry point is `Klystral.exe`.

The package layout keeps the player, update worker and frame analyser together under `versions/0.3.0`; its launcher, portable marker and profile identity are Klystral-specific. Veyra does not need to be installed.

## Included source changes

- **0.1.0 — product fork:** Klystral branding, launcher identity, user-data/profile namespace, package identity and updater isolation. The Klystral update endpoint and signing key remain blank; no Veyra update endpoint or signing key is reused.
- **0.2.0 — playback:** explicit Automatic / D3D12 GPU / CPU BWDIF / Off deinterlacing choices, Film / Video cadence and Auto / TFF / BFF field order for the CPU BWDIF path. The patch does not claim CUDA, Vulkan or NVDEC support.
- **0.3.0 — portable baseline:** adds a `GENERIC` portable marker for a clean build that omits vendor-specific proprietary runtime payloads. Adds a local-only Klystral Doctor hardware/package report and a package verifier.

## Build workflow

`.github/workflows/klystral-windows-build.yml` pins the upstream tag and commit, stages pinned public SDK headers, builds FFmpeg and libdovi from source, configures Qt/MSVC, builds the player/launcher/update worker/virtual-camera/shaders, runs a UI preference contract test and a deinterlacing cadence regression, verifies the portable stage and ZIP, scans the outputs with Microsoft Defender, and uploads the portable ZIP, corresponding GPL source archive, checksums and build provenance attestation.

The workflow has **not yet been run** in a Windows Actions environment. Therefore no `.exe` has been compiled or smoke-tested on an actual Windows machine as part of this delivery.

## Checks performed in this workspace

- Python syntax compilation passed for the three patchers and package scripts.
- The 0.3.0 patcher applied to a synthetic 0.2.0-shaped source fixture; its post-apply checks passed.
- The package verifier passed against a synthetic portable folder and ZIP containing mock PE headers, expected Qt/QML file layout, shader file, licences and Klystral package identity.
- The workflow YAML parsed successfully and its build/test/package/source-archive/security/provenance steps were checked for presence.

These checks validate the packaging logic and patcher fixture only. They are **not** a C++ compilation, Windows launcher run, GPU validation, or real video-quality benchmark.

## Known limitations of the first baseline

- Proprietary NVIDIA/AMD runtime DLLs and inference model weights are not included. Some DLSS/FSR/XeSS/ANR/RIFE and frame-generation paths may therefore be unavailable until separately sourced, licensed and tested.
- The generic baseline is not the finished hardware-specific performance release.
- Physical tests are still required on supported NVIDIA, AMD and Intel systems, including HDR, audio sync, frame pacing, capture cards, and export.
- The online update channel is disabled until Klystral has its own repository and Ed25519 signing key.

Do not publish a claim that Klystral is faster or higher-quality than Veyra until repeatable benchmarks and matched-source image comparisons demonstrate it.
