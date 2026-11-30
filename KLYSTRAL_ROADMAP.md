# Klystral product roadmap — making it meaningfully better

"100x better" should mean measurably easier to use, more reliable, and better at preserving image quality under real workloads—not 100 toggles or unverified performance claims. The 0.3.0 build kit establishes a reproducible portable baseline. The next product work should be prioritised in this order.

Implementation progress and release gates are tracked in [KLYSTRAL_1.0_STATUS.md](KLYSTRAL_1.0_STATUS.md). A roadmap item stays open until its acceptance evidence exists; a UI option or generated artifact alone does not count as backend or hardware validation.

## 0.4 — Smart Setup and Hardware Profiles

- Detect GPU vendor/model, driver, available video engines, output refresh rate, source resolution/FPS, HDR state and interlacing.
- Offer conservative, Balanced and Quality profiles based only on tested backends. Show exactly which pipeline stages each recommendation enables.
- Let users tune Auto NR's GPU-time target against the measured source-frame interval; let them set a full-screen VRAM-growth threshold while retaining an adapter-relative Auto option.
- Let users set a conservative per-effect VRAM ceiling for preview graphs, with Auto delegating to measured adapter-budget admission.
- Reduce Auto NR's resolution from measured P95 with hysteresis, keep the Conservative profile available as a manual fallback, and never silently switch to an unsupported backend.
- Save profiles per device and per source, with an explanation of why a setting was selected.

Acceptance: a profile can be reproduced from a saved diagnostic report; Auto NR follows measured GPU-time pressure; the full-screen VRAM safeguard uses its configured growth threshold and leaves full-screen after sustained excess; a fallback is selected when an adapter or runtime is missing; the UI never labels an unavailable backend as active. The per-effect ceiling is persisted, checked before preview graph allocation and prewarm adoption, and removes only the estimated over-cap stage before retrying. Auto keeps adapter-budget admission, output dimensions stay fixed, and export remains strict.

## 0.5 — Visual Quality Lab

- One-click A/B and split-screen compare with matched zoom, crop and playback position.
- Capture an untouched reference frame and compare the processed result with SSIM/PSNR plus a clearly labelled perceptual metric where valid.
- Add clipping, chroma, banding and edge diagnostics; report HDR transfer/primaries and bit-depth changes through the pipeline.
- Store comparison snapshots beside the preset so changes can be reviewed later.

Acceptance: comparisons use the same source frame and colour-management path; metrics are not presented as an objective substitute for human judgement.

## 0.6 — Adaptive Playback Engine

- Measure stage timings and queue depth continuously, not just total FPS.
- Use hysteresis to adjust optional effects before presentation misses its frame budget; provide a strict mode that never changes user settings automatically.
- Preserve audio synchronisation and source timestamps through seek, pause/resume, variable frame rate, interlaced content and EOF drain.
- Export a diagnostic trace that identifies the bottleneck (decode, transfer, enhancement, frame generation, present or audio).

Acceptance: frame pacing, dropped frames, end-to-end latency and audio sync are benchmarked against named systems and the same repeatable clips.

## 0.7 — Workflow and Reliability

- Recover interrupted export jobs and preserve project/session state.
- Add non-destructive per-source processing profiles and versioned presets.
- Provide clear runtime/model management with hashes, source URLs, version, licence and storage footprint.
- Add structured crash/diagnostic bundles with explicit user review before sharing; no silent telemetry.

Acceptance: interrupted jobs can resume or explain why they cannot; model/runtime provenance is visible; support bundles never contain media files or personal paths by default.

## 1.0 — Signed, hardware-specific releases

- Create Klystral-owned NVIDIA and AMD runtime stages only after the relevant SDK/model/runtime redistribution terms are reviewed.
- Create Klystral's own Ed25519 signing key and update repository. Never reuse Veyra's signing key, update manifest or endpoints.
- Run physical-device test matrices for NVIDIA, AMD and Intel where backends are actually supported; publish the exact tested drivers and hardware.

Acceptance: each release has a complete SBOM/licence audit, source archive, SHA-256 list, signed provenance, rollback path and per-GPU regression evidence.

## What we will not do

- Claim DLSS, FSR, XeSS, CUDA, Vulkan, RIFE or ANR support simply because a header, SDK or UI selector exists.
- Modify GPU clocks, voltages, drivers, Windows policies or game profiles without a clear user action and rollback path.
- install a driver or virtual-camera component silently.
- claim "100x faster" or "100x better quality" without published, repeatable measurements.
