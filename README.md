<div align="center">
  <img src="assets/klystral-logo.png" width="240" alt="Klystral">
  <h1>Klystral</h1>
  <p><strong>Live video playback, enhancement and capture for Windows.</strong></p>
  <p>
    <a href="https://github.com/MoralityCoreFive/Klystral-Build/releases/tag/v1.2.9">Get Klystral 1.2.9 Stable (NVIDIA)</a>
    · <a href="KLYSTRAL_BUILD_README.md">Build from source</a>
    · <a href="KLYSTRAL_1.2.9_STABLE_RELEASE.md">Release details</a>
  </p>
</div>

![Klystral player workspace with video preview, enhancement controls and signal/performance panels](assets/screenshots/player-workspace.png)

Klystral is a portable Windows video-processing workspace with a native playback pipeline, optional GPU effects and its own signed update channel.

## Features

- Play local files and manage playlists, subtitles, capture, recording, screenshots and export.
- Configure noise reduction, super resolution, frame generation, color and HDR processing in one workspace.
- Use Smart Setup recommendations that show effect readiness and processing stages before you apply a profile.
- Compare paused SDR captures in Quality Lab, review motion artifacts, and save preset-linked local snapshots.
- Monitor frame pacing, GPU-stage timings, memory budgets, capture health and audio recovery indicators.
- Inspect runtime readiness and activation state. A detected file is distinguished from an effect that has initialized and produced output.
- Use the Tide appearance or the selectable Classic palette, with English application text.

## Portable and runtime notes

The stable release targets NVIDIA Windows x64. AMD packages remain candidate-only because this release was not physically tested on AMD hardware. Clean packages do not include proprietary GPU runtime DLLs or model weights. Install only compatible runtime files you are authorized to use under `runtime_local\nvidia`. Hardware, driver and runtime compatibility determine whether an effect will initialize.

The signed updater verifies the manifest and package hash before staging an update. Failed launches can roll back to the previous version. User data and manually installed NVIDIA runtimes stay in the portable root.

## Build kit

This repository contains the pinned Windows build workflow, Klystral patch set, package verification scripts and release tooling. The workflow builds the native Windows x64 portable package, runs regression and relocation checks, and creates a corresponding source archive. The offline Ed25519 private key is never stored in Git or GitHub Actions. See [build instructions](KLYSTRAL_BUILD_README.md) and [current release evidence](KLYSTRAL_BUILD_STATUS.md).

Source and third-party notices are included with the project and must be retained when redistributing it.
