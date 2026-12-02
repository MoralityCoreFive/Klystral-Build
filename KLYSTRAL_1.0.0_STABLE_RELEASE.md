# Klystral 1.0.0 Stable — NVIDIA

Klystral 1.0.0 is a native Windows x64 standalone release for NVIDIA systems. Extract the complete ZIP to a local folder and run `Klystral.exe`.

## Highlights

- Smart Setup profiles and per-effect GPU memory limits with visible preview recovery.
- Quality Lab comparisons for matching SDR captures, with local preset-linked snapshots.
- NVIDIA runtime readiness and setup guidance for NR, DLSS Super Resolution, DLSS Frame Generation, RTX Video HDR and Video Frame Generation.
- Local runtime provenance inventory and Windows diagnostics.
- Corresponding source archive, SHA-256 manifest, GitHub artifact attestations and launcher rollback evidence.

Proprietary NVIDIA runtime DLLs and model weights are not included. The app's Components and licenses page links to the DLSS source pages and NVIDIA license; runtime files remain user-installed under `runtime_local/nvidia`.

## Validation scope

The release workflow builds and checks the Windows x64 package. The NVIDIA package also has local Windows 11 / RTX 5070 Ti startup and short playback evidence. These checks do not establish sustained performance, image quality, audio synchronization or behavior on every NVIDIA driver and GPU. AMD hardware was unavailable for this release, so there is no AMD stable package; AMD remains available through the QA candidate channel.

Install this initial stable version from the standalone ZIP. Signed in-app update packages are prepared separately and require the maintainer's offline signing step before publication.
