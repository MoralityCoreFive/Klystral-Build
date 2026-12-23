<div align="center">
  <img src="assets/klystral-logo.png" width="240" alt="Klystral">
  <h1>Klystral</h1>
  <p><strong>Live video enhancement and capture tools for Windows.</strong></p>
  <p>
    <a href="https://github.com/MoralityCoreFive/Klystral-Build/releases/latest">Get Klystral 1.2.3 Stable (NVIDIA)</a>
    · <a href="KLYSTRAL_BUILD_README.md">Build from source</a>
    · <a href="KLYSTRAL_1.2.3_STABLE_RELEASE.md">See release scope</a>
  </p>
</div>

![Klystral playback workspace with video preview, enhancement controls and live signal/performance panels](assets/screenshots/player-workspace.png)

Klystral is an independent, open-source Windows video-processing project with its own portable package, desktop interface, and update identity. Third-party origins and license terms are documented in the notices file.

## What you can do

- **Bring in video your way.** Open local video or image files, connect a capture card, or start the PS5, Xbox, PC-streaming and screen-capture flows.
- **Start with a console-ready profile.** The `GTA 6 Console (NVIDIA)` starting preset targets 1440p60 capture, one NVIDIA NR detail-restoration layer, RTX Video Super Resolution toward UHD/4K, automatic cadence and 2X NVIDIA Video Frame Generation. Adjust every stage to suit your setup.
- **Shape the processing chain.** Configure denoise, anti-aliasing, super resolution, frame generation, color and HDR controls in one live workspace. NVIDIA DLSS/RTX Video, NVIDIA NR, AMD FSR, Intel XeSS and other vendor effects become available only when the compatible GPU and licensed runtime files are present.
- **Tune quality with feedback.** Smart Setup offers Conservative, Balanced and Quality profiles per device/source. Quality Lab compares matching paused SDR captures with PSNR and luma SSIM, records your motion-artifact review notes, then saves local, preset-linked snapshots.
- **Measure before changing settings.** The optional 10-second calibration samples the current source and preset, reports measured GPU P95/P99 against its frame budget, and suggests a next step. It never changes the profile without a click.
- **Protect performance.** Set a per-effect VRAM ceiling and use the preview recovery flow to shed optional stages when estimated GPU memory headroom is low. The signal and frame-pacing panels help you watch input/output size, cadence, GPU stages and presentation timing.
- **Know what is ready.** Runtime status separates detected files from effects confirmed to produce output, and reports startup failures. Checks cover NVIDIA components for NR, DLSS SR/FG, RTX Video HDR and Video Frame Generation. Klystral Doctor creates a local Windows/hardware/package report to help diagnose setup problems.
- **See audio health.** Settings reports live capture A/V skew, capture underruns, endpoint recovery and output-device fallback when those measurements are available.
- **Review installed runtimes locally.** The portable kit includes an inventory tool that reports file hashes, versions, provenance and disk footprint without uploading runtime files or absolute paths.
- **Make it yours.** Use the blue-green Tide appearance or switch to the Classic palette, save presets and tune playback behavior for your screen and source.

### In-app preview

The player workspace keeps the preview, processing controls and signal/performance readouts together. The screenshot uses a local sample image and shows the interface; enhancement availability depends on the installed runtime and hardware.

### Runtime and QA notes

The **1.2.3 stable release targets NVIDIA Windows x64**. The AMD package remains in the candidate channel because no physical AMD playback test was available for this release. Proprietary NVIDIA/AMD runtime DLLs and model weights are not bundled; install only vendor runtime files you are authorized to use. A detected DLL does not guarantee that the effect will initialize on every driver/GPU combination.

## Windows build kit

This public repository contains Klystral’s reproducible Windows build kit. The workflow builds from a pinned public source revision, applies Klystral-specific patches, and includes source and license provenance in each release.

**Build from source:** read [`KLYSTRAL_BUILD_README.md`](KLYSTRAL_BUILD_README.md), then run the `Klystral Windows build` workflow in Actions. Set `release_version` to the intended version and `release_channel` to `stable` for the NVIDIA portable, or `candidate` for NVIDIA and AMD QA packages. The workflow produces corresponding source, checksums and GitHub artifact attestations. The latest published scope is in [`KLYSTRAL_1.2.3_STABLE_RELEASE.md`](KLYSTRAL_1.2.3_STABLE_RELEASE.md).

**Portable-only distribution:** Klystral is delivered as extract-and-run Windows ZIP packages. The build workflow rejects Klystral MSI/MSIX/app installer outputs and only uploads the named portable packages, signed portable update ZIPs, source archive and build records.

**Next build-kit update (not in the 1.2.3 portable yet):** Smart Setup recommendations refresh while Settings is open, and preset management gains versioned preference backup/import with a setting-name review step. The backup is allowlisted and excludes media paths, device IDs, credentials, runtimes and preset libraries.

The 0.3.0 baseline uses a generic portable marker. NVIDIA RTX GPUs are supported by the Direct3D 12 playback path and preferred in high-performance adapter selection. Stable signed release builds include the public repository and Ed25519 verification key; the private signing key stays offline under the maintainer's Windows account. The update channel is active only in stable signed packages from 0.3.1 onward. Proprietary runtimes are installed locally and are not part of public releases. The roadmap implementation and remaining acceptance evidence are tracked in [`KLYSTRAL_1.0_STATUS.md`](KLYSTRAL_1.0_STATUS.md).

The kit contains source patchers, a runtime importer, brand assets, a package verifier, a local diagnostics script and a Windows build workflow. See [`KLYSTRAL_BUILD_STATUS.md`](KLYSTRAL_BUILD_STATUS.md) for build history and [`KLYSTRAL_ROADMAP.md`](KLYSTRAL_ROADMAP.md) for product criteria.
