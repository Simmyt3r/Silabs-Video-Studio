# Changelog

## 0.3.0 — local character animation and film assembly
- Reusable project-scoped 2D vector actors with persistent identity and simple appearance controls.
- Audio-level-driven talking-mouth animation in exported MP4 films.
- Imported and AI-generated video clips can now be included in the film timeline.
- Inherit imported video sound when no separate scene narration is assigned.
- Automatic batch narration job for unvoiced scenes (requires bundled Piper voice).
- Automatically extend scenes to accommodate generated speech, up to the per-scene maximum.
- Model-free story-to-scene drafting for use on basic laptops.
- Included a reproducible source preview and automated mixed-media rendering tests.
- New tests for character serialization, lip animation, local drafting and mixed-media export.
- Clarified offline build, test and hardware requirements.

Known limits: no fully tested Windows installer yet, no phoneme-accurate lip sync, no articulated human face tracking, no actual model inference smoke tests, no professional nonlinear editing timeline.

## Build hardening — 2026-11-28

- Replaced the Qwen2.5 GGUF candidate with the official Qwen3 4B Q4_K_M GGUF under Apache-2.0; the previous Qwen2.5 GGUF repository used a non-commercial research license.
- Added model-card license checks and stronger required-file checks for Stable Diffusion, Wan and Piper.
- Added a reviewed model-lock input for reproducible model downloads.
- Made the Windows Actions build explicitly use CPython 3.11.9 to match the embedded runtime ABI.
- Raised conservative free-space targets to 50 GiB (Standard) and 150 GiB (Professional).
- Added a local Windows hardware preflight script for CPU, RAM, disk and GPU reporting.
- This remains source/build hardening only; no Windows installer or AI inference has yet been validated.
