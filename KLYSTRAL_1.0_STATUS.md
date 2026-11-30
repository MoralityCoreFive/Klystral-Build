# Klystral roadmap progress toward 1.0

Status date: 2026-12-01. This document tracks the acceptance evidence for [KLYSTRAL_ROADMAP.md](KLYSTRAL_ROADMAP.md). The 1.0.0 build path is a QA candidate until every stable-release gate below is met.

## 0.4 — Smart Setup and hardware profiles

The candidate adds Conservative, Balanced and Quality recommendations. Balanced and Quality remain disabled unless the active adapter and required DLSS/NR runtime checks pass. Each option shows its pipeline stages and reason for being unavailable. Applying a profile requires a user action and saves a versioned choice under hashes of the device hint and current source identity; no media path is stored and no profile is silently applied.

The existing app already reports adapter/runtime readiness, source dimensions and FPS, HDR status, display refresh, stage timings and GPU memory use. The new profiles reuse its built-in processing chains. Configurable VRAM and GPU-time budget controls and automatic fallback under measured load remain open work.

## 0.5 — Visual Quality Lab

The candidate adds metadata to Klystral screenshots and a Quality Lab in Settings. It verifies that both images came from the same paused source session and position, that their capture color path matches, that file hashes still match their capture sidecars, and that dimensions are identical. For SDR screenshots it reports RGB PSNR and BT.709-luma SSIM over 8×8 windows. It saves a local JSON report without copying images or recording full paths.

The existing live A/B/split preview remains available. The Quality Lab rejects HDR metrics until the images can be normalized through a verified common HDR path. Automated capture of the untouched and processed pair, clipping/chroma/banding/edge overlays, a validated perceptual metric, and full transfer/primaries/bit-depth reporting remain open work. Metrics are descriptive and do not replace visual review.

## 0.6 — Adaptive playback engine

The pinned app source already contains per-stage timing and queue diagnostics, frame-pacing repair, adaptive frame-generation controls with strict mode, seek/EOF handling, and audio-sync controls. The Windows build workflow runs the upstream UI preference and deinterlacing cadence regressions. That does not establish end-to-end playback, audio sync or latency results on named physical systems. Those benchmark receipts are still required.

## 0.7 — Workflow and reliability

Versioned presets, source-session state, hash-checked optional runtime/model tools, and user-reviewed local diagnostic bundles are present. Export resumes after a GPU reset while the app remains alive; recovery after an application/process crash is not implemented. Runtime provenance is visible for the NVIDIA manual setup flow; a unified cross-vendor storage/provenance manager remains open work.

## 1.0 — Signed hardware-specific releases

The Klystral Ed25519 update trust key/repository and rollback-capable updater are already separate from Veyra. This build-kit update adds an SPDX 2.3 inventory with per-file SHA-256 checksums and package verification code, verifies that inventory against both the staged folder and ZIP, generates SHA-256 lists, and has GitHub Actions attest release archives and their SBOMs. The repository is public, so the workflow uses GitHub artifact attestations with a short-lived Sigstore certificate; no private update key is placed in Actions. The 1.0.0 QA candidate has update checks disabled and cannot install from the stable feed.

The per-file license audit is currently **incomplete**: the SPDX inventory records `NOASSERTION` for files whose exact terms have not been individually confirmed. The clean public package intentionally excludes proprietary NVIDIA/AMD runtime DLLs and model weights. This is not a complete redistribution-license review.

## Stable 1.0.0 release gates

The workflow accepts a 1.0.0 `candidate` for QA, but blocks `stable` 1.0.0 until all of these are attached to the release evidence:

- Complete per-component and per-file license review for the packaged Qt, MSVC, vcpkg, FFmpeg/libass, OpenSSL, libdovi and application components. Any separately distributed proprietary runtimes need their own written redistribution review.
- Physical regression runs on supported NVIDIA and AMD hardware, with exact GPU model, driver, OS, source clip hashes, settings, frame pacing, dropped frames, end-to-end latency and audio-sync results. Intel is tested only for backends the app actually supports.
- A release SBOM with no unresolved license conclusions, corresponding source archive, checksums, signed provenance, and a verified rollback test.

The local PC reports an NVIDIA GeForce RTX 5070 Ti (driver 32.0.16.2101) and AMD Radeon integrated graphics (driver 32.0.13036.4). Candidate run [#32](https://github.com/MoralityCoreFive/Klystral-Build/actions/runs/46436554991), built from commit `8e17033c5f1423e7e627a6353480cdcdc713f4e7`, completed successfully on a Windows 2022 runner. MSVC compilation, playback/UI regression checks, staged Windows launcher smoke test, NVIDIA and AMD package generation and SBOM verification, corresponding-source archive generation, Defender scan, artifact upload and three GitHub attestations all passed. The uploaded artifact digest is `sha256:ca078b9eb9f95ba9cd9da092ba802cdd1fffa7d29e4b61830d6621a9ede7b381`.

The NVIDIA candidate was also extracted and launched locally in an isolated QA directory. It reached `qml-window-ready`, exited cleanly, and the app enumerated the NVIDIA GeForce RTX 5070 Ti with 15,995 MiB dedicated memory. This verifies startup and adapter enumeration only; it is not a playback-quality, performance, frame-pacing or audio-sync test. The app enumerated only the NVIDIA adapter during this run, so there is no local AMD physical validation receipt. Both generated standalone ZIPs passed their package inventory/hash verification and contain no proprietary runtime payload. Their metadata marks them `1.0.0` QA candidates with stable update checks disabled. The complete per-file license review and physical playback regression matrix remain open, so this evidence does not authorize a stable 1.0.0 release.
