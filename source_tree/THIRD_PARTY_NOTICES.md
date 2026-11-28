# Third-party model notices

Silabs Video Studio is a local desktop application. The following model assets are downloaded during the trusted build, not by the end-user installer. Each model remains subject to its own license and use restrictions; these notices do not replace the full license files and model cards included in the model folders.

| Component | Source | License identifier shown by the model repository |
|---|---|---|
| Local story and storyboard model | https://huggingface.co/Qwen/Qwen3-4B-GGUF | Apache-2.0 |
| Image generation | https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5 | CreativeML OpenRAIL-M |
| Video generation (Professional edition) | https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers | Apache-2.0 |
| English narration voice | https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium | MIT |

## Distribution checklist

- Keep the downloaded model card, license/notice files and `model-lock.json` with the corresponding model assets.
- Review the full CreativeML OpenRAIL-M terms before distributing Stable Diffusion weights or outputs.
- Keep the Apache-2.0 and MIT notices with their corresponding assets.
- Re-check license metadata and the actual license text whenever a model source or revision changes.
- Do not redistribute model files from any source whose license check fails.

The build script checks the license identifier exposed by each Hugging Face model card. This is a build guard, not legal advice or a substitute for reviewing the complete license terms.
