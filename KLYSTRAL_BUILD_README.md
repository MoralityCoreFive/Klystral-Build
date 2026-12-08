# Klystral — Windows build kit

This is the first automated path to a **separate Klystral Windows application**. It does not install Veyra, use a Veyra install, or rename a Veyra release binary. The workflow fetches the open-source upstream source at a pinned commit, applies the Klystral patches, compiles the program on a Windows 2022 runner, and assembles a portable folder with its own `Klystral.exe` launcher and user-data identity.

Klystral is distributed as portable Windows ZIPs only. Extract the package and run `Klystral.exe`; the workflow rejects Klystral MSI/MSIX/app installer packages and uploads only named portable app ZIPs, portable update ZIPs, the corresponding-source ZIP and build records. Optional device components may include their own setup utility, but there is no Klystral application installer.

## Build it without Visual Studio on your PC

1. The public build repository is `MoralityCoreFive/Klystral-Build`. The `.github/workflows/klystral-windows-build.yml` file drives the Windows build.
2. Open **Actions → Klystral Windows build → Run workflow**. Leave `release_version` blank for the generic 0.3.0 baseline. For a new stable package, set `release_version` to a new, unused version greater than the current stable `1.2.3` and set `release_channel` to `stable`. Use `candidate` to build NVIDIA and AMD QA packages; AMD stays candidate-only until physical AMD playback validation is available.
3. Candidate builds produce NVIDIA and AMD standalone packages, a corresponding-source archive, checksums, an SPDX SBOM and an explicit license-audit report. Release archives and SBOMs receive GitHub artifact attestations. A stable update release additionally prepares signed update packages; a maintainer signs the update index with the local offline private key. The private key must never be uploaded to GitHub.
4. Install `Klystral-<version>-Windows-Standalone-NVIDIA.zip` for an NVIDIA system, or the AMD package for an AMD system. Extract the full ZIP to a normal local folder and launch **Klystral.exe**. Do not run it from inside the ZIP, a cloud-placeholder folder, or a network share.
5. Keep the corresponding-source ZIP and `SHA256SUMS.txt` with the build. The source archive is included for GPL corresponding-source obligations; the checksum file verifies the downloaded packages.
6. To add the Veyra 2.2.2 NVIDIA runtime set from a verified local Veyra installation, follow **Import the Veyra NVIDIA runtime set** below. For optional RIFE interpolation, run `Install-Rife-Runtime.ps1 -PackageRoot <portable-folder>`; it fetches hash-pinned dependencies and model files. Proprietary runtime payloads remain local and outside public releases.

To verify a downloaded portable ZIP on Windows, run `python .\scripts\verify_klystral_package.py --zip <path-to-zip>` and `python .\scripts\verify_klystral_sbom.py --zip <path-to-zip>` from the build-kit folder. The package check validates the versioned NVIDIA/AMD/GENERIC layout, native x64 PE executables, QML modules, DXIL shaders, safe ZIP paths, updater trust metadata, and exclusion of proprietary runtime payloads. An explicitly incomplete license audit is reported as `REVIEW`; it is not treated as a passing license review.

The workflow also builds the generic baseline when build-kit files are pushed to `main` or `master`. A push to `qa-candidate-1.0.0` produces only the versioned 1.0.0 QA candidate. Stable releases build the NVIDIA package and its versioned update ZIP; AMD remains candidate-only pending physical validation. A stable Actions run leaves a GitHub draft until the maintainer signs and publishes the feed offline. The 0.3.0 baseline has no update key; install the first signed package manually. Later signed stable releases can be installed from **Settings → About → Check for updates**.

### Quality and hardware setup

Settings → Performance now offers runtime-gated Conservative, Balanced and Quality Smart Setup profiles. It shows exact stages and keeps a saved choice per device/source; nothing is applied until you click a profile. Settings → Quality Lab compares matching paused SDR screenshots, verifies the capture sidecars and hashes, and reports PSNR plus luma SSIM. It can save a preset-linked snapshot under `%LOCALAPPDATA%\Klystral\quality-snapshots` (or the active portable profile's data directory). Snapshots include metrics and screenshot names, never image pixels or full image paths. HDR metrics are disabled until a verified common HDR conversion path is available.

If the active preview's conservative GPU-memory estimate exceeds current adapter headroom, Klystral retries with optional stages disabled one at a time (frame generation, NR, DLAA, super resolution, then HDR conversion) and names the stage in its notice. The source dimensions are retained while effects are trimmed; export does not change requested effects automatically.

Settings → Performance also provides an optional per-effect VRAM ceiling (Auto, 256, 512, 1024 or 2048 MiB). It checks each preview stage's conservative texture and SDK estimate before graph allocation, including enhancement prewarm. An over-cap stage is disabled through the same visible recovery flow; Auto uses adapter-budget admission. This is an estimate, so verify unusually large workloads on the target GPU.

The 1.0.0 `candidate` channel is for QA and is built with update checks disabled. The stable 1.0.0 scope is NVIDIA x64; AMD packages are published as QA candidates until physical AMD validation is available. See [KLYSTRAL_1.0_STATUS.md](KLYSTRAL_1.0_STATUS.md) for current evidence and open acceptance items.

## Signed update channel

The public repository name and Ed25519 public key are compiled into updater-enabled release builds. The private key is kept offline in the maintainer's Windows profile, protected by Windows EFS, and is used only to sign the release manifest. Never place it in the source repository, a GitHub Actions secret, build artifact or release. The signed manifest binds each update ZIP to its SHA-256, size, version and GPU flavor. Stable releases currently publish the NVIDIA flavor only. Klystral verifies the signature and archive hash before staging an update, checks that the new player starts, and switches versions only after that check succeeds.

### Finalize a stable update release

The stable workflow prepares an unpublished GitHub draft containing the standalone ZIP, NVIDIA update ZIP, source ZIP, checksums and rollback evidence. This keeps the new tag out of the updater's `releases/latest` response until its manifest has been signed. Download and extract the workflow artifact, extract its corresponding-source ZIP, and run the finalizer from this build-kit folder while `gh auth status` succeeds:

```powershell
Expand-Archive .\artifact\Klystral-1.2.3-corresponding-source.zip .\source-1.2.3
.\scripts\Publish-KlystralStableRelease.ps1 `
  -Version 1.2.3 `
  -ArtifactDirectory .\artifact `
  -PackageTool .\source-1.2.3\scripts\package-portable-update.py `
  -PrivateKeyPath 'C:\path\to\offline\Klystral-update-signing-key.pem'
```

The finalizer checks the private key against the embedded public key, verifies the NVIDIA update ZIP against the artifact checksum list, signs the manifest, uploads it to the draft, then publishes and verifies the latest release tag. Keep the key on the offline Windows profile; the script writes only a temporary public-key file and never copies the private key into the artifact or release. Use a new version tag for each stable update.

The updater only replaces versioned application files. It leaves `runtime_local\nvidia`, the Klystral NGX identity and user data in the portable root, so locally installed NVIDIA runtime files remain in place across updates. The 0.3.0 baseline and previously built run18 package do not contain the new trust key; they cannot update themselves and need a one-time manual move to the 0.3.1 standalone package.

The optional RIFE runtime is installed under the active version folder, so reinstall it with `Install-Rife-Runtime.ps1` after moving to a later app version. For the first move, copy `runtime_local\nvidia` from the existing run18 folder into the new standalone folder if you want to keep the same locally installed NVIDIA runtime set; copy its `runtime_local\config\ngx-local.json` too if you want to preserve that Klystral NGX identity.

## What the 0.3.0 baseline contains

The Direct3D 12 playback path supports NVIDIA RTX GPUs. The engine follows a selected compute adapter or Windows' high-performance adapter order, so a discrete RTX adapter is preferred on hybrid systems.

- Klystral product identity, isolated settings/profile identity and its own portable launcher.
- The Klystral 0.2.0 deinterlacing improvements: Automatic, D3D12 GPU, CPU BWDIF and Off, plus Film/Video cadence and field-order selection for the CPU path.
- A generic portable marker so the launcher can start a baseline build without pretending it is an NVIDIA-only or AMD-only runtime package.
- English translations for joined capture-format and controller status fragments, including “Range candidate (verified on connection)”.
- The first-run **GTA 6 Console (NVIDIA)** preset enables one NVIDIA NR detail-restoration layer, RTX Video SR to UHD 4K, Auto cadence, and 2X NVIDIA VFG for 1440p60 console capture. It remains editable. The Windows build includes hash-pinned CUDA Driver API, ONNX Runtime and DirectML headers for the VFG, high-bitrate/streaming SR and RIFE backends; proprietary NVIDIA DLLs and optional RIFE runtime/model files are installed separately.
- A refreshable NVIDIA runtime readiness panel for NR, DLSS SR/FG, RTX Video HDR and VFG, including the DLSS NGX identity file and a shortcut to `runtime_local\nvidia`.
- In-app runtime setup help: open the packaged NVIDIA setup guide or copy a local readiness report with detected capabilities and missing-runtime reasons. Klystral does not send the report.
- A local Klystral Doctor script that reports Windows, CPU, memory, detected display adapters/drivers and required package-file presence. The report is saved locally and is not uploaded by the script.
- Performance diagnostics now write English Klystral reports to `Diagnostics\Klystral-Diagnostics_*`, name included log files for Klystral, and retain read support for existing Veyra diagnostic archives. Reports remain local; review hardware, process and settings details before sharing.
- A pinned source commit, pinned dependency revisions, corresponding source archive, package-structure verification, checksums, SPDX file inventories, license-audit reports and GitHub attestations for versioned candidate source archives and package SBOMs.

## Klystral Tide visual identity

Klystral defaults to Tide: blue-green surfaces, sea-glass highlights, a restrained indigo gradient, tighter corners and Segoe UI for English Windows UI. The original neutral Classic palette remains selectable.

## Baseline package and optional Veyra runtime import

The GitHub workflow intentionally omits proprietary NVIDIA/AMD runtime DLLs and model weights. Consequently some vendor AI effects are unavailable in the baseline ZIP even though the Veyra 2.2.2 source adapters are present. The optional local importer below copies runtime assets from the installed Veyra 2.2.2 NVIDIA package after checking its pinned package manifest and every runtime file hash. It never copies or renames the Veyra application executable. A separate local installer provides RIFE's DirectML runtime and MIT models for users who want that experimental option.

### Import the Veyra NVIDIA runtime set

The official Veyra 2.2.2 NVIDIA package contains the runtime files used by the same upstream source commit as Klystral 0.3.0. First download/install it from the official [Veyra 2.2.2 release](https://github.com/Likely7/Veyra-NRVideo/releases/tag/v2.2.2) and verify the installer or portable ZIP against that release's `SHA256SUMS.txt`. Then extract the Klystral portable ZIP and run PowerShell from its root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Import-Veyra-Runtimes.ps1 `
  -VeyraVersionDirectory "$env:LOCALAPPDATA\Programs\Veyra (NVIDIA)\versions\2.2.2" `
  -KlystralPackageRoot "$PWD"
```

The importer verifies the pinned Veyra package-manifest SHA-256 and all 54 runtime records before copying. It places NGX, NR, RTX Video, VFG and DLSSG files under `runtime_local\nvidia`, supporting VFG libraries under `runtime_local\nvidia-vfg`, and matching AMD FSR/Intel XeSS and capture/model files in their versioned runtime folders. It preserves a distinct Klystral NGX identity or creates one if missing; if an older package has Veyra's identity, it replaces that ID with a fresh Klystral one. It never copies Veyra's app-specific identity. `KLYSTRAL-VEYRA-RUNTIME-IMPORT.json` records each copied file and hash.

The importer adds the NVIDIA package's experimental and community runtime variants exactly as published by Veyra. The helper and runtime manifest stay in the Klystral package, while the vendor payloads remain out of source Git and the GitHub build artifact. Keep the imported package local unless you have redistribution rights for every included vendor and community asset.

### Add your own NVIDIA runtime files

The portable package includes a `runtime_local\nvidia` folder with a `README.txt` and Klystral-specific NGX identity. You can put authorized runtime files there yourself; Klystral detects DLSS Frame Generation (`nvngx_dlssg.dll`), DLSS SR (`nvngx_dlss.dll`), RTX Video HDR (`nvngx_truehdr.dll`), RTX Video SR (`nvngx_vsr.dll`), and the NVIDIA-original NR runtime (`nvngx_dlssnr.dll`) from that folder. The root NR DLL is used for the NVIDIA-original RTX 50 path. If you keep multiple NR variants, place them in `nr-original` and `nr-ampere`; the matching subfolder takes precedence. Keep companion DLLs and model files from the same runtime package together, and restart Klystral after adding files. The app does not fetch or redistribute these proprietary runtimes.

For optional RIFE frame interpolation, run `Install-Rife-Runtime.ps1` from the Build Kit and pass the extracted portable folder with `-PackageRoot`. It downloads pinned ONNX Runtime/DirectML packages and the upstream RIFE models, verifies their SHA-256 hashes and places them under the active `versions\<version>\runtime\rife` folder. RIFE can be GPU-intensive at 4K, so NVIDIA VFG is the recommended first choice for live gaming.

Settings → Components & Licenses now has a Runtime readiness section for NVIDIA NR, DLSS SR/FG, RTX Video HDR and VFG. It checks detected hardware and package files, separates missing DLSS DLLs from a missing NGX identity file, and can open `runtime_local\nvidia` for manual runtime installation. A detected file does not guarantee successful GPU initialization; the runtime verifies compatibility when the effect starts.

The application still requires Windows 11 x64 and a compatible DirectX 12 GPU. The cloud runner can compile the DirectX code, but it cannot validate image quality, frame pacing or actual output on your physical GPU. Those checks must be run on the target PC.

## First-run diagnostics

Run `Start-Klystral-Doctor.cmd` from the extracted folder. It creates a local text report in `%LOCALAPPDATA%\Klystral\diagnostics` and opens it in Notepad. The report checks the NVIDIA, AMD, or generic portable marker; required OpenSSL and core DLLs; PE headers for wrong-architecture files; required fields in the local NGX identity file; and optional NVIDIA runtimes as ready for initialization, incompatible, or not installed. It uses package-relative file paths so reports do not expose the portable folder's full user path. These checks do not load vendor DLLs or prove GPU compatibility. The Doctor is diagnostic only: it does not install drivers, alter Windows graphics settings, change game profiles, install virtual-camera drivers or transmit system data.

## Safety and source integrity

The workflow clones only `https://github.com/Likely7/Veyra-NRVideo` at tag `v2.2.2` and refuses to proceed unless the checked-out commit is exactly `52481824847b6ad20c9872af1fa3575ff8b74141`. It obtains public SDK headers from pinned upstream commits and builds FFmpeg from source using the upstream repository's hash-verified patches. It does not download a precompiled Veyra release.

The original upstream `LICENSE`, `THIRD_PARTY_NOTICES.md` and dependency notices are retained in the app package and corresponding-source archive. Klystral is an independent fork and is not endorsed by the upstream maintainers.

## If the build fails

Open the failed GitHub Actions run and inspect the first red step. Do not work around source-pin, SDK hash, FFmpeg patch hash, compiler or package verification failures by removing the checks. Save the full log and the `Klystral-Doctor` report from your machine; those are the two useful inputs for diagnosing the failure or a launch problem.


## Runtime inventory

Run `Start-Klystral-Runtime-Inventory.cmd` from the portable folder to create `%LOCALAPPDATA%\Klystral\diagnostics\runtime-inventory.json`. It lists runtime DLLs and model payloads with package-relative paths, SHA-256 hashes, DLL versions, and total storage size. It checks NVIDIA import and RIFE manifests when present. For a manually installed file, add a sibling `<filename>.klystral-runtime.json` with `sourceUrl`, `version`, `license`, and `sha256` fields. The report remains local and contains no absolute package paths. A hash match is integrity evidence, not a license or redistribution approval.
