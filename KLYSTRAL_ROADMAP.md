# Klystral product roadmap — making it meaningfully better

"100x better" should mean measurably easier to use, more reliable, and better at preserving image quality under real workloads—not 100 toggles or unverified performance claims. The 0.3.0 build kit established a reproducible portable baseline. The milestones through 1.0 and the next priorities are below.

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

Current 0.5 progress: the Quality Lab supports live A/B/split viewing, metadata-checked screenshot comparisons, PSNR/SSIM and clearly labelled screen diagnostics. A guided paired-capture flow now records the reference and processed screenshots at one paused session/time, rejects a seek or source change, and compares the pair without file picking. HDR scoring remains disabled until a verified common normalization path exists; perceptual metric validation and visual review remain open.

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

Current 0.7 progress: the portable settings page opens the local NVIDIA VFG, AMD, Intel XeSS and RIFE runtime folders. Its runtime inventory reports hashes, versions, sizes and available provenance. These tools inspect or open local files; they do not download or install vendor runtimes. A durable local export journal now detects an unfinished temporary output after a process crash and explains why it cannot safely resume without a finalized checkpoint; it keeps the file untouched. Automatic restart from a checkpoint and a full in-app import/provenance manager remain open.

Acceptance: interrupted jobs can resume or explain why they cannot; model/runtime provenance is visible; support bundles never contain media files or personal paths by default.

## 1.0 — Signed, hardware-specific releases

- Create Klystral-owned NVIDIA and AMD runtime stages only after the relevant SDK/model/runtime redistribution terms are reviewed.
- Create Klystral's own Ed25519 signing key and update repository. Never reuse Veyra's signing key, update manifest or endpoints.
- Run physical-device test matrices for NVIDIA, AMD and Intel where backends are actually supported; publish the exact tested drivers and hardware.

Acceptance: each release has a complete SBOM/licence audit, source archive, SHA-256 list, signed provenance, rollback path and per-GPU regression evidence.

Current 1.0 progress: the Windows x64 portable workflow, update trust separation, rollback-capable launcher, checksums and GitHub artifact attestations are already implemented in the build kit. Stable release qualification still depends on the exact release build and hardware evidence.

## Post-1.0 priorities

These milestones complement the remaining 0.5–1.0 acceptance work. They add outcomes users can verify rather than more effect switches. Keep the Windows app portable, require an explicit user action for installing optional runtimes, and label unvalidated hardware paths as experimental.

### 1.1 — Trustworthy setup and feature activation (first priority)

- Give each effect a clear progression: missing component, invalid/wrong-architecture component, unsupported GPU/driver or required signal, initialization failure, and working output. Show the actual backend and a specific remedy; a file scan or successful API query alone must not show **Working**. Distinguish game-renderer frame generation from video-frame interpolation, including their different input requirements ([Streamline DLSS-G](https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideDLSS_G.md), [NVIDIA Video Frame Generation](https://docs.nvidia.com/maxine/vfx/latest/Filters/VideoFrameGeneration.html)).
- Extend the existing local runtime inventory into a user-invoked import/preflight flow: inspect architecture, version, hash, expected path and feature dependency before copying; show a dry-run result and never silently download or activate a vendor payload. Preserve the manually supplied `runtime_local` tree through portable updates.
- Make the portable ZIP self-contained for its permitted dependencies. Check imports of every shipped executable and DLL, then launch from a clean Windows account and from a path containing spaces or OneDrive synchronization. Diagnose a missing startup dependency by name instead of leaving a Windows loader dialog as the only explanation.

Acceptance: exercise missing file, wrong architecture, incompatible adapter and runtime initialization failure with recorded fixtures; verify a successfully produced effect frame on named NVIDIA hardware. Each state has the correct UI label and actionable relative path, with simulated and physical evidence identified separately. A freshly extracted ZIP starts without a missing-DLL error, and a version change keeps local runtimes and presets intact. Do not claim AMD or Intel success from NVIDIA-only evidence.

Implementation progress: runtime rows now say **Ready to try** after file and adapter checks. They say **Working** only after the active effect has a measured stage and presented output; a rejected start shows the translated backend warning. The package pipeline also scans regular and delay-loaded PE imports, and its optional relocation smoke launches from a path with spaces while checking that `runtime_local` is unchanged. Physical startup and per-effect activation evidence remains release-gated.

### 1.2 — Motion, HDR and audio quality

- Add short-sequence A/B review to Quality Lab for moving characters, camera pans, scene cuts, fine text/HUD, dark detail and grain. Flag ghost trails, waxy texture, blur, flicker and cut interpolation; protect moving detail in the default NR/FG recommendations. Keep static PSNR/SSIM as diagnostics, not the decision maker for temporal quality.
- Validate SDR and HDR paths from decode through preview, screenshot, recording, virtual camera and export. Re-query the active display after Windows HDR changes, monitor moves and hotplug; verify swapchain color space, transfer/primaries, bit depth and output metadata. Negotiate an effect-compatible format or show a visible fallback when HDR, frame generation and UI composition cannot share one path ([Microsoft HDR guidance](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range)). Enable HDR comparisons only after both images use a validated common normalization path.
- Measure audio/video offset, underruns and sample continuity during seek, pause, frame generation, audio endpoint changes and long playback. Preserve channel balance, quiet samples and source timestamps; recover from a default-device change without silently dropping audio.
- Add an optional calibration pass that measures per-stage P95/P99 cost and visible frame pacing on a user's source, then explains a suggested quality/performance preset and its expected tradeoff. It must not change the active preset without confirmation.

Acceptance: save paired motion clips and reviewer decisions beside preset snapshots; no default preset ships with an unreviewed motion artifact on the named clip set. Use reference patterns and captured outputs to verify SDR/HDR metadata, highlight detail and monitor-switch behavior. Publish measured A/V offset, underruns, P95/P99 pacing and the hardware/driver/source hashes for each qualified preset; a recommendation that misses its measured budget falls back visibly.

Implementation progress: Quality Lab can attach a human motion review checklist to a local report/snapshot. The 10-second calibration view reports measured enhancement P95/P99, frame budget, scheduling lateness, submit 1% low and the highest-cost measured stage; it only suggests a profile and waits for the user to apply it. HDR capability changes invalidate the cached DXGI display state so the active monitor is queried again. Audio settings expose capture skew, underruns, resets, endpoint retries and output fallback. These controls are code-complete in the build kit; motion-review clip qualification, physical HDR monitor-switch checks and measured A/V offset runs still need evidence on the target hardware.

### 1.3 — Reliable output across the whole workflow

- Make preview, local file, capture card, screen/console capture, recording, export and virtual camera report the same effective processing stages, frame timestamps and color tags. If an output format forces a different graph, show the difference before starting it.
- Finish the 0.7 export recovery gap with finalized segment checkpoints, source and settings fingerprints, atomic finalization and a restart decision that never joins incompatible segments. Keep an interrupted partial available for review when a safe resume is impossible.
- Run sustained mixed-workload tests with capture, NR, super resolution and the supported frame-generation path. Include alt-tab, seek, display/HDR switch, audio-device switch and GPU-device loss; track P95/P99 pacing, memory growth, A/V drift and recovery outcome rather than average FPS alone.

Acceptance: for each supported source/output pair, compare recorded/output metadata and timestamps with the preview or document the deliberate conversion. A forced process exit resumes only from a valid checkpoint; mismatched source/settings refuse resume without damaging the partial. A 30–60 minute run on each claimed GPU class finishes without a crash or unrecovered device loss and publishes the measured trace and any regressions.

### 1.4 — Accessible, maintainable portable releases

- Gate English releases on a real UI pass through setup, player, settings, menus, errors, update flow and diagnostics. Built-in English text has no Chinese remnants or old product branding. Check keyboard access, focus visibility, contrast and 100/150/200% scaling for the main workflows.
- Add versioned import/export of non-media settings and presets with a preview of changes. Migrate older schemas and reject corrupt data without replacing the user's current profile or exposing absolute media paths.
- Exercise a signed portable update end to end: interrupted download, failed first launch, rollback, channel mismatch and data migration. Verify that presets, user-supplied runtimes and the previous runnable version survive each failure.

Acceptance: a repeatable UI capture checklist passes in English on the packaged app, and the primary flows work without a mouse. Old and malformed profile fixtures produce a reviewed import or a safe rejection. The exact release ZIP passes the update/rollback drill on a clean Windows machine; CI build success alone is not release evidence.

Current implementation in the build kit: the preset manager adds bulk backup and merge for custom preset libraries. Export validates the serialized file and writes through a temporary file before replacement; import reads only the selected file, uses the existing versioned parser/migrations, previews incoming and conflicting-name counts, refuses imports over the 64-entry limit, preserves the current default, and renames conflicts without replacing local entries. The file includes preset settings only, not media or runtime payloads. This implementation has not yet been compiled into a portable package. The updater pipeline now prepares stable drafts with a versioned NVIDIA update ZIP and waits for offline manifest signing before publication; signer/hash generation passed a disposable Ed25519 fixture. The already-published 1.2.0 release lacks the feed assets, and the packaged app download/install/rollback smoke remains unverified. Full preference backup and UI accessibility review also remain open.

For every post-1.0 release, record the package hash, OS, GPU, driver, runtime versions, test-clip hashes, measured baselines and known unsupported combinations. Keep feature claims scoped to the hardware and output paths actually tested.

## What we will not do

- Claim DLSS, FSR, XeSS, CUDA, Vulkan, RIFE or ANR support simply because a header, SDK or UI selector exists.
- Modify GPU clocks, voltages, drivers, Windows policies or game profiles without a clear user action and rollback path.
- install a driver or virtual-camera component silently.
- claim "100x faster" or "100x better quality" without published, repeatable measurements.
