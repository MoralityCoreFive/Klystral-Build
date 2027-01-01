# Klystral release validation status

This file used to track the 1.0 milestone. Its old run-by-run history has been replaced with current release guidance so stale versions and unverified claims do not appear as current status.

Klystral stable builds are Windows x64 portable packages. The stable channel is NVIDIA-only because the current PC has no AMD system for physical playback validation. Cloud CI can compile and test package behavior but cannot qualify image quality, HDR output, frame pacing, or audio synchronization on hardware it does not have.

Every stable build must pass the complete Windows workflow, produce a checksummed standalone portable ZIP and corresponding source archive, and include a signed updater manifest that matches the embedded public key. Retain source and third-party notices in redistributed packages. User-supplied vendor runtime files are not bundled.

See `KLYSTRAL_BUILD_STATUS.md` for the source pin and release gates, and the newest `KLYSTRAL_<version>_STABLE_RELEASE.md` for the exact release scope.
