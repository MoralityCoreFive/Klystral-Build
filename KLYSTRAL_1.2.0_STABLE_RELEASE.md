# Klystral 1.2.0 Stable — NVIDIA

Klystral 1.2.0 is a Windows x64 portable NVIDIA-channel release.

## Highlights

- Quality Lab includes saved motion-review checklists and short per-stage performance calibration with user-applied recommendations.
- HDR display state refreshes when the active monitor or Windows HDR mode changes, with explicit output fallback reporting.
- Playback diagnostics expose audio endpoint recovery, underruns, sample continuity, and audio/video timing information.
- Runtime readiness distinguishes files that are ready to try from effects confirmed to be producing output.
- Export recovery records interrupted export state and offers a recovery notice on the next launch.

## Compatibility and scope

- This stable release publishes the NVIDIA portable package. AMD packages remain on the candidate channel pending physical-device validation.
- Advanced NR and frame-generation effects depend on a compatible NVIDIA GPU, driver, and user-supplied runtime components. Effects without a successful local activation remain unavailable or experimental.
- Proprietary NVIDIA runtime DLLs and model weights are not included.
- Hardware-specific image quality, HDR output, frame pacing, and audio/video synchronization can vary by GPU, driver, display, and runtime version.

## Package

- `Klystral-1.2.0-Windows-Standalone-NVIDIA.zip`
- Corresponding source archive, SHA-256 checksums, and portable rollback evidence
