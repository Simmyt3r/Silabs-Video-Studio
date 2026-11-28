# Windows fully-offline bundle — build and release procedure

Goal: each published edition must contain all the software and model files it needs so installation and first use make **zero** model downloads.

## Build prerequisites

- A private or appropriately secured GitHub repository holding this source, including `.github/`.
- A registered **trusted self-hosted Windows x64 Actions runner** with `animation-builder` label, PowerShell 7, GitHub CLI, network access, and at least 45 GiB free for standard / 100 GiB for professional (larger may be required after measuring actual downloaded models and wheels).
- Review licenses of all included weights, voices, PyTorch CUDA distributions, FFmpeg and redistributable runtime components. Do not assume a model's license permits commercial redistribution.
- CUDA/NVIDIA for GPU-only Wan Professional inference. Standard can run certain workflows on CPU but AI image generation may be very slow.

## Steps

1. Run the source test workflow; do not build until it passes.
2. In GitHub Actions choose `Offline Windows full bundle`, and select `standard` or `professional`.
3. The runner downloads model snapshots at fixed resolved revisions into `payload/models/`; the script validates key files and stores `model-lock.json`. **Before a production build**, pass a previously reviewed lock using `--lock` in `build_tools/models.py` and pin all wheel versions in a constraints/lock file. The workflow as supplied resolves newest revisions on each build.
4. The runner builds an embedded Python distribution, bundles inference libraries, and builds `SilabsVideoStudio.exe` plus `Setup.exe` using PyInstaller.
5. `build_tools/pack.py` creates a manifest and many numbered volumes, each no more than 1,500 MiB. `verify_bundle.py` checks their checksums before upload. The workflow makes a **draft** GitHub Release, not a public one.
6. Download `Setup.exe`, `manifest.json` and **all** `Silabs-###.bin` parts into one folder. Verify checksums from an authenticated release channel. Run `Setup.exe` on a disconnected Windows PC. The installer stages and validates each file; it does not download anything.
7. Smoke-test Qwen, Piper, SD and (Professional only) Wan, and both picture and video project exports offline. Only publish after passing acceptance on representative hardware.

## Practical limitations

- Each GitHub Release asset is limited in size; this design uses split parts. GitHub-hosted default runners generally lack sufficient storage for Professional.
- Runtime and third-party DLL availability on clean Windows installations need validation. These build scripts have **not** yet been executed on a Windows runner in this conversation.
- GPU model compatibility, CUDA drivers and VRAM requirements vary; the installer does not supply NVIDIA drivers.
- The current manifest is integrity-checked but not signed. An attacker who replaces both manifest and all parts could bypass it; code signing and authenticated hashes are important for release.

