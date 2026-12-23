# Klystral 0.3.0 — build status and evidence

## What this kit actually delivers

This is a buildable-source workflow, not a precompiled Windows application. It is designed to fetch the exact public upstream source revision, apply the Klystral patches, compile on a Windows 2022 runner, and create a separate portable package whose entry point is `Klystral.exe`.

The package layout keeps the player, update worker and frame analyser together under `versions/0.3.0`; its launcher, portable marker and profile identity are Klystral-specific. No separate player installation is required.

## Included source changes

- **0.1.0 — product fork:** Klystral branding, launcher identity, user-data/profile namespace, package identity and updater isolation. The Klystral update endpoint and signing key remain blank; no external product update endpoint or signing key is reused.
- **0.2.0 — playback:** explicit Automatic / D3D12 GPU / CPU BWDIF / Off deinterlacing choices, Film / Video cadence and Auto / TFF / BFF field order for the CPU BWDIF path. The patch does not claim CUDA, Vulkan or NVDEC support.
- **0.3.0 — portable baseline:** adds a `GENERIC` portable marker for a clean build that omits vendor-specific proprietary runtime payloads. Adds a local-only Klystral Doctor hardware/package report and a package verifier.
- **English UI localization fix:** normalizes four separator-prefixed capture and controller label entries so the runtime translator can find them after splitting joined labels. The complete catalog contains English entries; the screenshot’s Chinese range-candidate label was caused by this lookup mismatch.
- **Runtime readiness inspector:** adds refreshable in-app checks for NVIDIA NR, DLSS SR/FG, RTX Video HDR and VFG, plus a button to open the local NVIDIA runtime directory. NVIDIA NR and DLSS SR/FG require a Klystral-specific `runtime_local/config/ngx-local.json`; DLSS SR and FG report a missing feature DLL separately.
- **Runtime setup tools:** the Components & Licenses page can open the bundled NVIDIA runtime setup guide and copy a local readiness report with detected support, missing-file reasons and the expected relative runtime path. The report stays on the PC unless the user chooses to share it.
- **0.3.4 visual refresh:** replaces the inherited neon-purple look with blue-green surfaces, sea-glass controls and a quieter indigo gradient; tightens card/control corners and uses Segoe UI for English Windows UI. The neutral Classic palette remains available.
- **Klystral diagnostics:** performance summaries and HTML reports are English, exports use Klystral-named folders/log files, and the analyzer still reads legacy diagnostic archives.
- **GTA 6 preset detail fix:** enables one NVIDIA NR layer in the first-run 1440p60 console preset. A captured Klystral session showed `nr=0`, explaining why moving characters looked softer; the NVIDIA RTX 5070 Ti and DLSS frame-generation path initialized successfully.

## Build workflow

`.github/workflows/klystral-windows-build.yml` pins the upstream tag and commit, stages pinned public SDK headers, builds FFmpeg and libdovi from source, configures Qt/MSVC, builds the player/launcher/update worker/virtual-camera/shaders, runs the existing UI preference contract and deinterlacing cadence checks, verifies the portable stage and ZIP, scans the outputs with Microsoft Defender, and uploads standalone packages, the corresponding GPL source archive, checksums, SPDX inventories and license-audit reports. Versioned candidates also receive GitHub artifact attestations for the source archive and each package SBOM. Current milestone progress and remaining stable-release gates are in [KLYSTRAL_1.0_STATUS.md](KLYSTRAL_1.0_STATUS.md).

Windows Actions run #18 (`331c36bc510893149cd43fc0c520b97ab9d7299f`) compiled the native NVIDIA VFG/RTX Video SR and DirectML RIFE backends. The UI and playback checks, portable stage, launcher smoke check, GPL source archive, Microsoft Defender scan and artifact upload all completed successfully. The build SDK headers were pinned and used only for compilation; they are not copied into the app.

Windows Actions candidate run [#32](https://github.com/MoralityCoreFive/Klystral-Build/actions/runs/46436554991) built version 1.0.0 from pinned source commit `52481824847b6ad20c9872af1fa3575ff8b74141`. Compilation, UI/playback contract checks, launcher smoke, NVIDIA and AMD package verification, source archive, Defender scan and three artifact attestations passed. This is QA evidence, not the required physical playback matrix; the license audit still reports unresolved `NOASSERTION` files. See [KLYSTRAL_1.0_STATUS.md](KLYSTRAL_1.0_STATUS.md) before treating it as a stable release.

The private run18 NVIDIA bundle was assembled locally from the successful baseline artifact. It includes 157 NVIDIA runtime files verified against the pinned package manifest (954,255,799 bytes), a fresh Klystral-specific NGX identity, and optional RIFE DirectML/ONNX runtime DLLs plus two hash-pinned upstream models. The user’s existing run16 folder was left untouched. AMD-only FSR/AMF runtime assets are not included in this NVIDIA bundle.

## Checks performed in this workspace

- Python syntax compilation passed for the three patchers and package scripts.
- The 0.3.0 patcher applied to a synthetic 0.2.0-shaped source fixture; its post-apply checks passed.
- The package verifier passed against a synthetic portable folder and ZIP containing mock PE headers, expected Qt/QML file layout, shader file, licences and Klystral package identity.
- The workflow YAML and its build/test/package/source-archive/security steps were checked for presence.

The Windows runner does not validate image quality or performance on the user's RTX 5070 Ti. Earlier run16 telemetry showed 60 fps input and approximately 7.1 ms GPU-ready P95 for that session; this is useful headroom evidence, not a benchmark of the new run18 build or a guarantee of displayed FPS.

## Known limitations of the first baseline

- Proprietary NVIDIA/AMD runtime DLLs and inference model weights are not included in the clean baseline. Import the verified compatible NVIDIA runtime set for DLSS, RTX Video SR/HDR, NR, and native VFG/high-bitrate/streaming SR. The optional RIFE installer supplies its separate DirectML runtime and MIT model files. AMD FRC/VideoSR and FSR 4 still require compatible AMD hardware and driver components.
- The generic baseline is not the finished hardware-specific performance release.
- Physical tests are still required on supported NVIDIA, AMD and Intel systems, including HDR, audio sync, frame pacing, capture cards, and export.
- The 0.3.0 baseline remains update-disabled because it predates the Klystral trust key. Published v1.2.3 Stable Hotfix includes a signed NVIDIA update manifest and versioned update archive for compatible trust-enabled Klystral portable installs. The full app-driven download/install/rollback smoke remains unverified; the build workflow's rollback evidence is a launcher simulation.

Publish performance or image-quality comparisons only after repeatable benchmarks and matched-source image comparisons demonstrate the result.

