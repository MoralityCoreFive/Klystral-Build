# Klystral Windows portable build kit

This repository builds Klystral as a native Windows x64 portable ZIP. The published stable channel currently targets NVIDIA. AMD packages are candidate-only because this PC has no AMD test system.

## Build and publish a stable portable

1. In GitHub Actions, run **Klystral Windows build** on `main` with the intended three-part version and `stable`. The default version is `1.2.9`.
2. Wait for the Windows build, package verification, launcher, relocation and rollback checks, archive attestations, and stable-draft preparation to finish successfully.
3. Download and extract the `klystral-<version>-windows-x64` workflow artifact.
4. On the signing PC, run `scripts/Publish-KlystralStableRelease.ps1` with the artifact directory, matching corresponding-source package tool, and the offline Ed25519 private key. The script checks the key against `KLYSTRAL-UPDATE-PUBLIC-KEY.txt`, validates package hashes, signs the portable update manifest, attaches it to the draft, and verifies publication.

Keep the private signing key outside Git and workflow artifacts. Never publish an unsigned update manifest. Stable versions must increase beyond the latest published release tag.

## Portable package behavior

Extract the standalone ZIP to a writable folder and launch `Klystral.exe`. The update worker installs signed updates into versioned folders and rolls back if the replacement does not start. User profile data and `runtime_local\nvidia` remain in the portable root across updates.

Clean packages omit proprietary NVIDIA/AMD runtime DLLs and model files. Place only runtime files you are authorized to use in `runtime_local\nvidia`, following `NVIDIA-RUNTIME-INSTALL.txt`. A detected file does not prove the effect can initialize on a particular GPU or driver. NVIDIA NR and DLSS features also require the package's Klystral NGX identity file.

## Source and notices

The workflow pins a source tag and commit, applies the Klystral patch set, builds on Windows 2022, runs package and launcher checks, and publishes a corresponding source archive. Preserve `LICENSE`, `THIRD_PARTY_NOTICES.md`, and dependency notices when redistributing source or binaries.

For current feature scope and release evidence, see `README.md` and the versioned stable release notes. Hardware-specific image quality, frame pacing, HDR and audio synchronization still need testing on each claimed device class.
