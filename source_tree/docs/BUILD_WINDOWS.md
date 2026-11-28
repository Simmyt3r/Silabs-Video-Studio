# Windows fully-offline bundle — build and release procedure

Goal: each published edition must contain all the software and model files it needs so installation and first use make **zero** model downloads.

## Build prerequisites

- A private or appropriately secured GitHub repository holding this source, including `.github/`.
- A registered **trusted self-hosted Windows x64 Actions runner** with `animation-builder` label, PowerShell 7, GitHub CLI, network access, CPython 3.11.9, and at least 50 GiB free for Standard / 150 GiB for Professional (conservative build-space targets, not final installed-size estimates).
- Review licenses of all included weights, voices, PyTorch CUDA distributions, FFmpeg and redistributable runtime components. Do not assume a model's license permits commercial redistribution.
- CUDA/NVIDIA for GPU-only Wan Professional inference. Standard can run certain workflows on CPU but AI image generation may be very slow.

## Steps

1. On the intended Windows PC, run `powershell -ExecutionPolicy Bypass -File .\build_tools\check_hardware.ps1` and save the output. This checks CPU, RAM, free disk and available GPU/driver details locally; it does not upload anything. Use the report to choose Standard or Professional and confirm that the PC can run the selected models.
2. Run the source test workflow; do not build until it passes.
3. In GitHub Actions choose `Offline Windows bundle`, and select `standard` or `professional`.
4. The runner downloads model snapshots into `payload/models/`, verifies expected files and license identifiers, and records resolved revisions in `model-lock.json`. The text model is the official Qwen3 4B Q4_K_M GGUF (Apache-2.0), not the former Qwen2.5 GGUF artifact (whose repository uses a non-commercial Qwen Research License). Before a production build, review the generated model lock, pass it back with `-ModelLock path\to\model-lock.json`, and pin all Python wheels in a constraints/lock file. A build without `-ModelLock` resolves current model revisions.
5. The runner builds an embedded Python distribution, bundles inference libraries, and builds `SilabsVideoStudio.exe` plus `Setup.exe` using PyInstaller.
6. `build_tools/pack.py` creates a manifest and numbered volumes, each no more than 1,500 MiB. `verify_bundle.py` checks their checksums before upload. The workflow makes a **draft** GitHub Release, not a public one.
7. Download `Setup.exe`, `manifest.json` and **all** `Silabs-###.bin` parts into one folder. Verify checksums from an authenticated release channel. Run `Setup.exe` on a disconnected Windows PC. The installer stages and validates each file; it does not download anything.
8. Smoke-test Qwen3, Piper, SD and (Professional only) Wan, and both picture and video project exports offline. Only publish after passing acceptance on representative hardware.

## Practical limitations

- The package is split into release-sized assets. GitHub-hosted default runners generally lack sufficient storage for Professional.
- Runtime and third-party DLL availability on clean Windows installations need validation. These build scripts have **not** yet been executed on a Windows runner in this conversation.
- GPU model compatibility, CUDA drivers and VRAM requirements vary; the installer does not supply NVIDIA drivers.
- The current manifest is integrity-checked but not signed. An attacker who replaces both manifest and all parts could bypass it; code signing and authenticated hashes are important for release.
