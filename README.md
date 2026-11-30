# Klystral — Windows Build Kit for making your own changes while following open source

This is the reproducible Windows build kit for Klystral, an independent GPL-3.0 fork of `Likely7/Veyra-NRVideo` at `v2.2.2` (`52481824847b6ad20c9872af1fa3575ff8b74141`).

**Start here:** read [`KLYSTRAL_BUILD_README.md`](KLYSTRAL_BUILD_README.md), then run the `Klystral Windows build` workflow in Actions in this public repository. Set `release_version` to build updater-enabled release packages. A Windows 2022 runner performs the MSVC/Qt/FFmpeg build and produces the portable packages plus corresponding source archive.

The 0.3.0 baseline uses a generic portable marker. NVIDIA RTX GPUs are supported by the Direct3D 12 playback path and preferred in high-performance adapter selection. Signed release builds compile in the public Klystral repository and Ed25519 verification key; the private signing key stays offline under the maintainer's Windows account. The update channel is active from the first signed 0.3.1 package onward. Proprietary runtimes are still installed locally and are not part of public releases.

The kit does not contain a compiled EXE or proprietary runtime payloads. It contains the source patchers, runtime importer, brand assets, package verifier, local diagnostics script and a Windows build workflow. See [`KLYSTRAL_BUILD_STATUS.md`](KLYSTRAL_BUILD_STATUS.md) for exactly what has and has not been validated, and [`KLYSTRAL_ROADMAP.md`](KLYSTRAL_ROADMAP.md) for the next product features and their acceptance criteria.
