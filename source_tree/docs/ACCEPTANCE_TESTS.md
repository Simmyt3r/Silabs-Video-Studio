# Offline release acceptance criteria

## Source tests (automated)

- Old v0.2 projects open in v0.3; project and character identity round-trip without changes.
- Invalid scene IDs, character colors and unsafe relative paths fail validation.
- Split installer reconstructs bytes unchanged and refuses corruption, missing volumes, path traversal and existing destinations.
- Real FFmpeg export succeeds with images, video clips, vector characters, captions and audio; audio-driven mouth detector reacts to speech and remains closed in silence.
- Local drafting creates usable scenes without AI models.

## Mandatory Windows/manual tests (pending)

- [ ] Download no models or Python dependencies during installation or launch on a network-disconnected PC.
- [ ] Complete build with pinned, license-reviewed model files succeeds on Windows x64 runner.
- [ ] CPU-only laptop opens project, drafts scenes, renders PNG timeline and exports MP4.
- [ ] Piper generates recognizable offline narration with correct timing.
- [ ] Qwen generates valid JSON scenes offline; missing weights produce a useful error.
- [ ] SD generates an image in both compatible CPU/GPU environments.
- [ ] Wan generates a video on a supported NVIDIA GPU and the resulting clip is imported into film export.
- [ ] Clean Windows system (without developer Python) installs and starts correctly.
- [ ] Disk-full and damaged/missing package parts fail without leaving a damaged installation.
- [ ] Disconnect network, reboot, open app and edit/export again. No account sign-in, API key, telemetry or model fetch.
- [ ] Performance, VRAM consumption, clean uninstall and signature verification are satisfactory.

