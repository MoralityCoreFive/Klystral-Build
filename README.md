# Klystral 0.3.0 — Windows Build Kit wanted to make my own changes still follows Open source.

This is the reproducible Windows build kit for Klystral, an independent GPL-3.0 fork of `Likely7/Veyra-NRVideo` at `v2.2.2` (`52481824847b6ad20c9872af1fa3575ff8b74141`).

**Start here:** read [`KLYSTRAL_BUILD_README.md`](KLYSTRAL_BUILD_README.md), upload this kit to a new GitHub repository, then run the `Klystral Windows build` workflow in Actions. A Windows 2022 runner performs the MSVC/Qt/FFmpeg build and produces a standalone portable package plus the corresponding source archive.

The included 0.3.0 patch adds a generic portable marker for the baseline package. NVIDIA RTX GPUs are supported by the Direct3D 12 playback path and are preferred in high-performance adapter selection. The workflow artifact omits proprietary runtime files; `Import-Veyra-Runtimes.ps1` can locally import and hash-check the NVIDIA runtime set from an installed official Veyra 2.2.2 package. The updater remains disabled until Klystral has its own repository and signing key.

The kit does not contain a compiled EXE or proprietary runtime payloads. It contains the source patchers, runtime importer, brand assets, package verifier, local diagnostics script and a Windows build workflow. See [`KLYSTRAL_BUILD_STATUS.md`](KLYSTRAL_BUILD_STATUS.md) for exactly what has and has not been validated, and [`KLYSTRAL_ROADMAP.md`](KLYSTRAL_ROADMAP.md) for the next product features and their acceptance criteria.
