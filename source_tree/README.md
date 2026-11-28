# Silabs Video Studio

**A personal-first Windows desktop studio for building animated videos locally.** The project is being developed around an offline-first workflow: source code and model files are prepared during a trusted build, then shipped together so installation and normal use do not need internet access.

> **Development status:** this repository currently contains the v0.3 source preview. It is not a finished Windows installer, and the AI models have not yet been bundled or validated on a clean offline Windows PC. The 17 automated source tests pass in the development environment; they do not prove that Qwen3, Stable Diffusion, Piper or Wan inference works on your computer.

## What works in the current source preview

- Windows-friendly Tkinter desktop interface and local project folders.
- Create and edit a scene list, set dialogue and visual prompts, reorder scenes and save projects locally.
- Draft a basic storyboard from text without an AI model.
- Create reusable original vector characters and attach them to scenes.
- Import images, audio and video clips into scenes.
- Render multi-scene MP4 videos with captions, camera motion, audio and audio-level-driven mouth frames.
- Run long generation tasks in a separate process and cancel them.
- Testable split-package installer logic with per-file and per-volume SHA-256 verification.

The current mouth animation reacts to audio loudness; it is **not** phoneme-accurate lip synchronization. The scene editor is an early production tool, not a full non-destructive NLE comparable to CapCut. Generated video support depends on a compatible model and GPU.

## Planned local AI stack

| Capability | Selected model | Role |
|---|---|---|
| Script and storyboard | Qwen3 4B Instruct GGUF (Q4_K_M) | Local story direction and structured scene drafts |
| Image generation | Stable Diffusion 1.5 | Character concepts, props and backgrounds |
| Video generation | Wan 2.1 T2V 1.3B | Short generative video clips (Professional edition) |
| Offline narration | Piper Lessac voice | Speech generated on-device |
| Video processing | FFmpeg | Composition, audio, captions and MP4 export |

These are the selected model sources for the offline build, not a claim that the models have been successfully packaged. The build checks each model card license and records exact Hugging Face revisions in `model-lock.json`. Qwen3 is Apache-2.0; Stable Diffusion 1.5 is CreativeML OpenRAIL-M; Wan 2.1 and the Piper Lessac voice are listed as Apache-2.0 and MIT respectively. Read `THIRD_PARTY_NOTICES.md` and each downloaded model card/license before redistributing a build. Exact dependency-wheel compatibility, VRAM needs and clean-machine inference still need verification. The application must never silently fall back to a remote inference API.

## Offline release design

1. GitHub Actions runs source tests.
2. A trusted Windows x64 build runner with sufficient disk space downloads model snapshots and Python dependencies during the build.
3. The build creates a self-contained application, an offline installer, a manifest and numbered package volumes (each below 1.5 GiB).
4. The installer checks every volume and extracted file.
5. After all release files are downloaded over Wi-Fi, the user runs `Setup.exe`. Installation and normal use are intended to work without a network connection.

**No model weights are committed to this repository.** Do not publish a model-containing release until each model's license and redistribution conditions have been reviewed and a disconnected Windows installation has passed the acceptance checklist.

## Repository layout

```text
.github/workflows/  Source tests and manual offline Windows build
build_tools/        Model acquisition, packaging and setup utilities
docs/               Build and offline acceptance documentation
studio/             Desktop application, worker, timeline and renderer
tests/              Automated tests for projects, rendering and packaging
```

## Run the source preview

Requirements: Python 3.11+, Pillow and imageio-ffmpeg.

```powershell
python -m pip install Pillow imageio-ffmpeg
python studio/app.py
```

This runs the local scene editor and rendering workflow. It does not download AI models. AI generation and Piper narration require the complete model/runtime bundle, which is not yet available.

Run the automated tests:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q studio build_tools
```

## Build requirements

Before selecting an edition, run `powershell -ExecutionPolicy Bypass -File .\build_tools\check_hardware.ps1` on the target Windows PC. It reports CPU, RAM, free disk and GPU details locally; it does not upload anything. Use that report to choose Standard or Professional.

The manual **Offline Windows full bundle** workflow targets a trusted self-hosted Windows x64 runner labelled `animation-builder`, with PowerShell 7, GitHub CLI, network access and CPython 3.11.9. Plan for at least 50 GiB free for Standard and 150 GiB for Professional; actual requirements must be measured during the first Windows build. Do not expose this runner to untrusted pull requests. See [docs/BUILD_WINDOWS.md](docs/BUILD_WINDOWS.md).

The workflow creates a **draft** release for validation. It is not production-ready: model revisions and package dependencies need to be pinned, model licenses reviewed, and the build must be run and tested on Windows. GitHub-hosted default runners are not assumed to have enough storage for the full Professional bundle.

See [Third-party model notices](THIRD_PARTY_NOTICES.md) for model sources and license identifiers.

## Security and privacy

- Projects, media and generated output are stored locally.
- No analytics, account login or remote inference is required by the source preview.
- Model downloads occur only in the build process, not at runtime.
- Review third-party model and dependency licenses before redistribution.
- Release manifests detect accidental corruption; they are not a substitute for signed releases and authenticated checksums.

## Current acceptance status

See [docs/ACCEPTANCE_TESTS.md](docs/ACCEPTANCE_TESTS.md). Source-level tests are automated; clean Windows installation, offline model inference, GPU compatibility, installer signing and performance checks remain pending.
