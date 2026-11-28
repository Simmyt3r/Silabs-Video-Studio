# Silabs Video Studio

A personal-first Windows desktop application for creating animated videos offline.

## Development status

The repository contains the v0.3 source preview plus build-hardening updates dated November 28, 2026. It is **not yet a finished Windows installer**. The AI model weights have not been bundled, and no clean Windows offline installation or AI inference run has been verified. All 17 source tests pass in the development environment; these tests do not prove model inference or Windows installer compatibility.

## Source code

The current, browsable source is in [source_tree/](source_tree/). The downloadable [v0.3 source archive](source/Silabs_Video_Studio_v0.3_Source.zip) is the earlier source snapshot; the latest build-hardening changes are in `source_tree/`.

## Current capabilities

- Local scene and project editing
- Story-to-scenes drafting without an AI model
- Reusable vector characters
- Image, audio and video import
- Multi-scene MP4 rendering with captions and camera motion
- Audio-level-driven mouth animation (not phoneme-accurate lip sync)
- Split-package installer verification utilities

The current mouth animation reacts to audio loudness; it is not phoneme-accurate lip synchronization. The editor is an early production tool, not a full non-destructive video editor.

## Selected offline AI stack

- Qwen3 4B Instruct GGUF Q4_K_M — storyboard and script generation (Apache-2.0)
- Stable Diffusion 1.5 — image generation (CreativeML OpenRAIL-M)
- Wan 2.1 T2V 1.3B — video generation (Professional edition; Apache-2.0)
- Piper Lessac — offline narration (MIT)
- FFmpeg — rendering and media processing

The build checks model-card license identifiers and records exact model revisions. Read [THIRD_PARTY_NOTICES.md](source_tree/THIRD_PARTY_NOTICES.md) and each downloaded model card/license before redistribution. No model weights are committed to this repository.

## Offline installer design

GitHub Actions runs source tests, then a trusted self-hosted Windows x64 runner downloads model files and dependencies during the build. It packages the application, models, embedded runtime and setup program into numbered volumes. You download all release files over Wi-Fi once; installation and normal use are intended to work without internet.

Before choosing an edition, run [the Windows hardware preflight script](source_tree/build_tools/check_hardware.ps1) on the target PC. The manual build requires CPython 3.11.9, PowerShell 7, GitHub CLI, network access, a registered runner labelled `animation-builder`, and at least 50 GiB free for Standard / 150 GiB for Professional. The runner has not yet been provisioned or used for a full build. The workflow creates a draft release for validation, not a production release.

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

Do not treat the source ZIP as the completed model-containing installer. Review model redistribution licenses, pin model and package revisions, test inference on supported hardware, and complete [the acceptance checklist](source_tree/docs/ACCEPTANCE_TESTS.md) before publishing a production release.

**Repository visibility:** this repository is currently public. Change it to private in GitHub Settings if you want the source restricted to your account.
