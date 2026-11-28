# Silabs Video Studio

A personal-first Windows desktop application for creating animated videos offline.

## Development status

This repository contains the v0.3 source preview. It is not yet a finished Windows installer, and the AI models have not yet been bundled or validated on a clean offline Windows PC. The source tests passed locally (17 tests); The latest GitHub Actions run also passed against the browsable source tree. These tests do not prove AI model inference or a clean Windows installation.

## Source code

The browsable application source is in [source_tree/](source_tree/). A downloadable snapshot is also available at [source/Silabs_Video_Studio_v0.3_Source.zip](source/Silabs_Video_Studio_v0.3_Source.zip).

## Current capabilities

- Local scene and project editing
- Story-to-scenes drafting without an AI model
- Reusable vector characters
- Image, audio and video import
- Multi-scene MP4 rendering with captions and camera motion
- Audio-level-driven mouth animation (not phoneme-accurate lip sync)
- Split-package installer verification utilities

The current mouth animation reacts to audio loudness; it is not phoneme-accurate lip synchronization. The editor is an early production tool, not a full non-destructive video editor.

## Planned offline AI stack

- Qwen 2.5 3B Instruct GGUF — local script/storyboard generation
- Stable Diffusion 1.5 — local image generation
- Wan 2.1 T2V 1.3B — local video generation (Professional edition)
- Piper — offline narration
- FFmpeg — rendering and media processing

These are candidate integrations. Model revisions, licenses, dependency compatibility and GPU requirements must be verified before a model-containing release. No model weights are committed to this repository.

## Offline installer design

GitHub Actions downloads pinned model files and dependencies during a trusted Windows build. It packages the application, models, embedded runtime and setup program into numbered volumes. You download all release files over Wi-Fi once; installation and normal use are intended to work without internet.

The manual build currently requires a trusted self-hosted Windows x64 runner labelled `animation-builder` with substantial free disk space (plan for at least 100 GiB for Professional). The runner has not yet been provisioned or used for a full build.

## Run the source preview

Requirements: Python 3.11+, Pillow and imageio-ffmpeg.

```powershell
cd source_tree
python -m pip install Pillow imageio-ffmpeg
python studio/app.py
```

Run tests:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q studio build_tools
```

The editor and basic renderer work without AI models. AI generation requires the complete local runtime and model bundle.

## Release safety

Do not treat the source ZIP as the completed model-containing installer. Review model redistribution licences, pin model and package revisions, test inference on supported hardware, and complete [docs/ACCEPTANCE_TESTS.md](source_tree/docs/ACCEPTANCE_TESTS.md) before publishing a production release. The build workflow creates a draft release for validation only.

**Repository visibility:** this repository is currently public. Change it to private in GitHub Settings if you want the source restricted to your account.
