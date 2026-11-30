# Klystral roadmap progress toward 1.0

Status date: 2026-12-01. This document tracks the acceptance evidence for [KLYSTRAL_ROADMAP.md](KLYSTRAL_ROADMAP.md). The 1.0.0 build path is a QA candidate until every stable-release gate below is met.

## 0.4 — Smart Setup and hardware profiles

The candidate adds Conservative, Balanced and Quality recommendations. Balanced and Quality remain disabled unless the active adapter and required DLSS/NR runtime checks pass. Each option shows its pipeline stages and reason for being unavailable. Applying a profile requires a user action and saves a versioned choice under hashes of the device hint and current source identity; no media path is stored and no profile is silently applied.

The existing app already reports adapter/runtime readiness, source dimensions and FPS, HDR status, display refresh, stage timings and GPU memory use. The new profiles reuse its built-in processing chains. The resource-budget patch adds a persisted 60/70/80/90% frame-interval target for Auto NR and an Auto or fixed 512/1024/1536/2048 MiB threshold for the optional full-screen VRAM-growth safeguard. Auto NR changes its NR level from measured enhancement P95 with the existing hysteresis; the conservative profile remains available as a manual fallback. The VRAM threshold acts only when the existing protection switch is enabled and triggers its windowed-playback fallback. A general per-effect VRAM cap with automatic stage shutdown remains open. The patcher and complete clean-source patch sequence pass locally; the Windows build and QML/runtime check are pending.

## 0.5 — Visual Quality Lab

The candidate adds metadata to Klystral screenshots and a Quality Lab in Settings. It verifies that both images came from the same paused source session and position, that their capture color path matches, that file hashes still match their capture sidecars, and that dimensions are identical. For SDR screenshots it reports RGB PSNR and BT.709-luma SSIM over 8×8 windows. It saves a local JSON report without copying images or recording full paths.

The existing live A/B/split preview remains available. The Quality Lab rejects HDR metrics until the images can be normalized through a verified common HDR path. Automated capture of the untouched and processed pair, clipping/chroma/banding/edge overlays, a validated perceptual metric, and full transfer/primaries/bit-depth reporting remain open work. Metrics are descriptive and do not replace visual review.

## 0.6 — Adaptive playback engine

The pinned app source already contains per-stage timing and queue diagnostics, frame-pacing repair, adaptive frame-generation controls with strict mode, seek/EOF handling, and audio-sync controls. The Windows build workflow runs the upstream UI preference and deinterlacing cadence regressions. That does not establish end-to-end playback, audio sync or latency results on named physical systems. Those benchmark receipts are still required.

## 0.7 — Workflow and reliability

Versioned presets, source-session state, hash-checked optional runtime/model tools, and user-reviewed local diagnostic bundles are present. Export resumes after a GPU reset while the app remains alive; recovery after an application/process crash is not implemented. Runtime provenance is visible for the NVIDIA manual setup flow; a unified cross-vendor storage/provenance manager remains open work.

## 1.0 — Signed hardware-specific releases

The Klystral Ed25519 update trust key/repository and rollback-capable updater are already separate from Veyra. This build-kit update adds an SPDX 2.3 inventory with per-file SHA-256 checksums and package verification code, verifies that inventory against both the staged folder and ZIP, generates SHA-256 lists, and has GitHub Actions attest release archives and their SBOMs. The repository is public, so the workflow uses GitHub artifact attestations with a short-lived Sigstore certificate; no private update key is placed in Actions. The 1.0.0 QA candidate has update checks disabled and cannot install from the stable feed.

The per-file license audit is currently **incomplete**: the SPDX inventory records `NOASSERTION` for files whose exact terms have not been individually confirmed. The clean public package intentionally excludes proprietary NVIDIA/AMD runtime DLLs and model weights. The next candidate patch also stages the AMD FidelityFX SDK v1.1.4 MIT text from AMD's pinned public source; the prior run #36 package omitted a license file named by its notice. Qt, MSVC and vcpkg component-level terms still need review, so this does not complete the redistribution-license audit.

## Stable 1.0.0 release gates

The workflow accepts a 1.0.0 `candidate` for QA, but blocks `stable` 1.0.0 until all of these are attached to the release evidence:

- Complete per-component and per-file license review for the packaged Qt, MSVC, vcpkg, FFmpeg/libass, OpenSSL, libdovi and application components. Any separately distributed proprietary runtimes need their own written redistribution review.
- Physical regression runs on supported NVIDIA and AMD hardware, with exact GPU model, driver, OS, source clip hashes, settings, frame pacing, dropped frames, end-to-end latency and audio-sync results. Intel is tested only for backends the app actually supports.
- A release SBOM with no unresolved license conclusions, corresponding source archive, checksums, signed provenance, and a verified rollback test.

The local PC reports an NVIDIA GeForce RTX 5070 Ti (driver 32.0.16.2101) and AMD Radeon(TM) Graphics (driver 32.0.13036.4). Windows currently reports the AMD display device as `CM_PROB_DISABLED`, so this machine cannot provide a valid AMD regression run without a separate hardware/configuration change. Candidate run [#32](https://github.com/MoralityCoreFive/Klystral-Build/actions/runs/46436554991), built from commit `8e17033c5f1423e7e627a6353480cdcdc713f4e7`, completed successfully on a Windows 2022 runner. The NVIDIA candidate was extracted and launched locally in an isolated QA directory; it reached `qml-window-ready` and enumerated the RTX 5070 Ti with 15,995 MiB dedicated memory. This verifies startup and adapter enumeration only. The app enumerated only NVIDIA during that run, so it is not an AMD physical validation receipt or a playback-quality, performance, frame-pacing or audio-sync test.

Candidate run [#36](https://github.com/MoralityCoreFive/Klystral-Build/actions/runs/46452070873), built from commit `2d0c2ab94f1df65769c2890c5204c8d209ce47fb`, completed successfully on Windows 2022. The full MSVC compile, playback/UI regressions, staged launcher smoke test, NVIDIA and AMD portable packages, corresponding source archive, Defender scan, SBOM checks, artifact upload and all three GitHub attestations passed. The outer artifact digest is `sha256:7b42d09a3578b6799e0c2c3d98ffaad5cbdcab28c2b3bb70d0102ce775da6aae`. Its `SHA256SUMS.txt` verifies all seven payload files; the NVIDIA and AMD packages each pass SPDX 2.3 inventory/hash verification and contain no proprietary runtime payload. Their package checks explicitly report the license audit as incomplete.

The 1.0 resource-budget patch was built by push run [#40](https://github.com/MoralityCoreFive/Klystral-Build/actions/runs/46494802351), commit `5dfd64705958b372bba2b796112cba080e417c3b`. On Windows 2022 the full MSVC build, playback/UI regression tests, staged portable-launcher smoke, source archive, Defender scan and upload all succeeded. This was the generic 0.3.0 workflow path, so it validates the code and packaging pipeline but is not the 1.0.0 candidate. The following 1.0.0 candidate will also include the AMD license-notice correction described above.

The run #36 NVIDIA package analyzer was exercised against an earlier Klystral/Veyra diagnostic archive. It read the legacy log names and generated English `SUMMARY.md`, HTML and report fields; the checked summary, finding and cause fields contained no CJK text. This test used a local diagnostic archive and did not upload it. The candidate packages have update checks disabled and cannot install from the stable feed. The complete per-file license review and physical playback regression matrix remain open, so this evidence does not authorize a stable 1.0.0 release.

The same run #36 NVIDIA package was also launched locally against the source-controlled promo clip, with an isolated data directory. On the RTX 5070 Ti (driver 32.0.16.2101, Windows 11), the app decoded and submitted 300 source frames over roughly five seconds, displayed 298 frames before the planned close, reported zero expired generated frames, zero audio underruns, and no device-lost event. The engine reported 261 MiB VRAM, decode P95 up to 0.750 ms during warm-up and 0.376–0.400 ms in steady samples, GPU-ready P95 1.442–1.491 ms, and present P95 0.345–0.486 ms in steady samples. This was a short base-playback smoke with no enhancement or frame-generation stages active; it is not a sustained benchmark, audio-sync measurement, or quality/runtime validation. The test clip SHA-256 was `D96EB614943382E816B87AA3D26CDC262E88F7BDBB3E0B4AC912FEC705387BD2`. Logs are retained locally under `build-output/run36-local-playback-rtx5070ti` and contain device-specific information, so they are not included in the public package.
