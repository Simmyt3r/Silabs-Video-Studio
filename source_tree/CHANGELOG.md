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

