# Klystral 1.0.1 Stable Hotfix — HDR

Klystral 1.0.1 is a Windows x64 NVIDIA portable hotfix.

## HDR changes

- Settings now report whether Windows HDR is active on the display currently used by the player.
- When Windows HDR is off, the app explains that HDR video is tone-mapped to SDR and provides a direct link to Windows Display settings.
- Added a manual display-state refresh action for changes made in Windows settings.
- Added HDR display-state and output-tuning regression checks to the release workflow.

HDR rendering continues to follow the active display state and selected output format. Enable **Use HDR** for the player's display in Windows **Settings → System → Display** to view HDR output. HDR metadata is an optional display hint and may be ignored by Windows or the monitor.

## Package

- `Klystral-1.0.1-Windows-Standalone-NVIDIA.zip`
- Corresponding source archive, SHA-256 checksums, and portable rollback evidence

The portable package does not include proprietary NVIDIA runtime DLLs or model weights.
