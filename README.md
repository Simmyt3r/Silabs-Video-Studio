# Silabs Video Studio

A personal-first Windows desktop application for creating animated videos offline.

## Development status

This repository starts with the v0.3 source preview. It is not yet a finished Windows installer and does not yet contain bundled AI model weights. The source tests passed in the development environment (17 tests); this does not validate model inference or a clean offline Windows installation.

## Source package

Download `source/Silabs_Video_Studio_v0.3_Source.zip` from this repository and extract it to work with the full source tree. The package contains the Tkinter desktop app, scene/timeline tools, local renderer, model build scripts, installer utilities, documentation and tests.

## Current capabilities

- Local scene and project editing
- Story-to-scenes drafting without an AI model
- Reusable vector characters
- Image, audio and video import
- Multi-scene MP4 rendering with captions and camera motion
- Audio-level-driven mouth animation (not phoneme-accurate lip sync)
- Split-package installer verification utilities

## Planned offline AI stack

- Qwen 2.5 3B Instruct GGUF — local script/storyboard generation
- Stable Diffusion 1.5 — local image generation
- Wan 2.1 T2V 1.3B — local video generation (Professional edition)
- Piper — offline narration
- FFmpeg — rendering and media processing

These are candidate integrations. Model revisions, licenses, dependency compatibility and GPU requirements must be verified before a model-containing release. No weights are committed to this repository.

## Offline installer design

GitHub Actions downloads pinned model files and dependencies during a trusted Windows build. It packages the application, models, embedded runtime and setup program into numbered volumes. The user downloads all release files over Wi-Fi once; installation and ordinary use are intended to work without internet. A Windows x64 self-hosted runner with substantial free disk space is currently required for the Professional build.

## Important

Do not treat the source ZIP as the completed model-containing installer. The Windows build has not yet been run and validated on a clean disconnected machine. Review model redistribution licenses, pin revisions and dependencies, and complete `docs/ACCEPTANCE_TESTS.md` before publishing a production release.

## Quick start after extracting source

Python 3.11+ is required for source development:

```powershell
python -m pip install Pillow imageio-ffmpeg
python studio/app.py
python -m unittest discover -s tests -v
```

The editor and basic renderer work without AI models. AI generation requires the full local runtime and model bundle.
