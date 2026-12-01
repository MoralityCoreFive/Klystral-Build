<div align="center">
  <img src="assets/klystral-logo.png" width="240" alt="Klystral">
  <h1>Klystral</h1>
  <p><strong>Live video enhancement and capture tools for Windows.</strong></p>
  <p>
    <a href="https://github.com/MoralityCoreFive/Klystral-Build/releases/tag/v1.0.0-qa.58">Get the 1.0.0 QA candidate</a>
    · <a href="KLYSTRAL_BUILD_README.md">Build from source</a>
    · <a href="KLYSTRAL_1.0_STATUS.md">See QA status</a>
  </p>
</div>

![Klystral playback workspace with video preview, enhancement controls and live signal/performance panels](assets/screenshots/player-workspace.png)

Klystral is an independent, open-source Windows video processing project based on `Likely7/Veyra-NRVideo` v2.2.2. It brings capture, playback, enhancement controls and performance diagnostics together in a dedicated desktop app with its own Tide visual style.

## What you can do

- **Bring in video your way.** Open local video or image files, connect a capture card, or start the PS5, Xbox, PC-streaming and screen-capture flows.
- **Start with a console-ready profile.** The `GTA 6 Console (NVIDIA)` starting preset targets 1440p60 capture, one NVIDIA NR detail-restoration layer, RTX Video Super Resolution toward UHD/4K, automatic cadence and 2X NVIDIA Video Frame Generation. Adjust every stage to suit your setup.
- **Shape the processing chain.** Configure denoise, anti-aliasing, super resolution, frame generation, color and HDR controls in one live workspace. NVIDIA DLSS/RTX Video, NVIDIA NR, AMD FSR, Intel XeSS and other vendor effects become available only when the compatible GPU and licensed runtime files are present.
- **Tune quality with feedback.** Smart Setup offers Conservative, Balanced and Quality profiles per device/source. Quality Lab compares matching paused SDR captures with PSNR and luma SSIM, then saves local, preset-linked snapshots.
- **Protect performance.** Set a per-effect VRAM ceiling and use the preview recovery flow to shed optional stages when estimated GPU memory headroom is low. The signal and frame-pacing panels help you watch input/output size, cadence, GPU stages and presentation timing.
- **Know what is ready.** Runtime readiness checks show missing NVIDIA components for NR, DLSS SR/FG, RTX Video HDR and Video Frame Generation. Klystral Doctor creates a local Windows/hardware/package report to help diagnose setup problems.
- **Review installed runtimes locally.** The portable kit includes an inventory tool that reports file hashes, versions, provenance and disk footprint without uploading runtime files or absolute paths.
- **Make it yours.** Use the blue-green Tide appearance or switch to the Classic palette, save presets and tune playback behavior for your screen and source.

### In-app preview

The player workspace keeps the preview, processing controls and signal/performance readouts together. The screenshot uses a local sample image and shows the interface; enhancement availability depends on the installed runtime and hardware.

### Runtime and QA notes

The linked **1.0.0 build is a QA candidate**, not a stable release. NVIDIA and AMD standalone packages are available, but proprietary NVIDIA/AMD runtime DLLs and model weights are not bundled. Install only runtime files you are authorized to use; a detected DLL does not guarantee that the effect will initialize on every driver/GPU combination. Stable 1.0.0 still requires completion of the per-file license audit and physical-device regression evidence. Candidate update checks are disabled.

## Windows build kit

This public repository contains the reproducible build kit for an independent GPL-3.0 fork of `Likely7/Veyra-NRVideo` at `v2.2.2` (`52481824847b6ad20c9872af1fa3575ff8b74141`).

**Build from source:** read [`KLYSTRAL_BUILD_README.md`](KLYSTRAL_BUILD_README.md), then run the `Klystral Windows build` workflow in Actions. Set `release_version: 1.0.0` with `release_channel: candidate` for a QA build. The workflow produces standalone NVIDIA/AMD portable packages, corresponding source, checksums, SPDX inventories and GitHub artifact attestations. Stable 1.0.0 is gated on the license audit and physical-device evidence in [`KLYSTRAL_1.0_STATUS.md`](KLYSTRAL_1.0_STATUS.md).

The 0.3.0 baseline uses a generic portable marker. NVIDIA RTX GPUs are supported by the Direct3D 12 playback path and preferred in high-performance adapter selection. Stable signed release builds include the public repository and Ed25519 verification key; the private signing key stays offline under the maintainer's Windows account. The update channel is active only in stable signed packages from 0.3.1 onward. Proprietary runtimes are installed locally and are not part of public releases. The roadmap implementation and remaining acceptance evidence are tracked in [`KLYSTRAL_1.0_STATUS.md`](KLYSTRAL_1.0_STATUS.md).

The kit contains source patchers, a runtime importer, brand assets, a package verifier, a local diagnostics script and a Windows build workflow. See [`KLYSTRAL_BUILD_STATUS.md`](KLYSTRAL_BUILD_STATUS.md) for build history and [`KLYSTRAL_ROADMAP.md`](KLYSTRAL_ROADMAP.md) for product criteria.
