# Klystral build status

## Current release baseline

GitHub's latest published stable release before this update is **1.2.9 NVIDIA Windows x64 portable**. This update targets **1.2.10** and pins source tag `v2.2.7` at commit `41c34fad845625b09c5c553c6abf6a50da7d90f3`.

The Windows build kit applies the full Klystral patch sequence to a clean pinned source checkout. It includes English-only application text, runtime readiness and feature activation checks, Smart Setup, quality comparison and motion-review tools, playback and audio diagnostics, HDR state refresh, portable settings backup, playlist support, safer memory-budget recovery, and a Klystral-owned deployed QML module path.

## Required release evidence

A stable release is ready only after GitHub Actions succeeds for the exact release commit and version. The workflow checks compilation, playback/UI contracts, portable package structure, required dependencies, launcher startup, relocation, rollback behavior, source archive, checksums, security scan and artifact attestations. The stable workflow builds an NVIDIA portable package and update archive. It does not claim AMD hardware validation.

The update manifest is signed offline with the private Ed25519 key matching `KLYSTRAL-UPDATE-PUBLIC-KEY.txt`. The key is never stored in this repository or in Actions. The manifest and update archive must both be attached to the stable release before the release is considered complete.

Physical tests remain limited to the current PC. Do not infer image quality, sustained frame pacing, HDR monitor switching, or long-session audio synchronization from a successful cloud build or short playback smoke.
