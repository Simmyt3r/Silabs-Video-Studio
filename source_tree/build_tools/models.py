"""Build-time model acquisition with license checks and reproducible revision locks."""
import argparse
import json
import shutil
from pathlib import Path

from huggingface_hub import HfApi, snapshot_download

# Use the official Qwen3 GGUF release under Apache-2.0. The former Qwen2.5
# GGUF artifact carried the Qwen Research License (non-commercial only).
SPECS = [
    {
        "name": "qwen",
        "source": "Qwen/Qwen3-4B-GGUF",
        "license": "apache-2.0",
        "include": ["Qwen3-4B-Q4_K_M.gguf", "README.md", "LICENSE"],
        "required": ["Qwen3-4B-Q4_K_M.gguf", "README.md", "LICENSE"],
    },
    {
        "name": "sd15",
        "source": "stable-diffusion-v1-5/stable-diffusion-v1-5",
        "license": "creativeml-openrail-m",
        "include": [
            "model_index.json", "README.md", "LICENSE*",
            "**/*.json", "**/*.txt", "**/*.fp16.safetensors",
        ],
        "required": [
            "model_index.json",
            "scheduler/scheduler_config.json",
            "tokenizer/merges.txt",
            "tokenizer/vocab.json",
            "tokenizer/tokenizer_config.json",
            "tokenizer/special_tokens_map.json",
            "text_encoder/config.json",
            "text_encoder/model.fp16.safetensors",
            "unet/config.json",
            "unet/diffusion_pytorch_model.fp16.safetensors",
            "vae/config.json",
            "vae/diffusion_pytorch_model.fp16.safetensors",
            "safety_checker/config.json",
            "safety_checker/model.fp16.safetensors",
            "feature_extractor/preprocessor_config.json",
        ],
    },
    {
        "name": "wan",
        "source": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
        "license": "apache-2.0",
        "include": [
            "model_index.json", "README.md", "LICENSE*",
            "**/*.json", "**/*.safetensors", "**/*.model", "**/*.txt",
        ],
        "required": [
            "model_index.json",
            "scheduler/scheduler_config.json",
            "text_encoder/config.json",
            "text_encoder/model.safetensors.index.json",
            "text_encoder/model-00001-of-00005.safetensors",
            "text_encoder/model-00002-of-00005.safetensors",
            "text_encoder/model-00003-of-00005.safetensors",
            "text_encoder/model-00004-of-00005.safetensors",
            "text_encoder/model-00005-of-00005.safetensors",
            "tokenizer/special_tokens_map.json",
            "tokenizer/spiece.model",
            "tokenizer/tokenizer.json",
            "tokenizer/tokenizer_config.json",
            "transformer/config.json",
            "transformer/diffusion_pytorch_model.safetensors.index.json",
            "transformer/diffusion_pytorch_model-00001-of-00002.safetensors",
            "transformer/diffusion_pytorch_model-00002-of-00002.safetensors",
            "vae/config.json",
            "vae/diffusion_pytorch_model.safetensors",
        ],
    },
    {
        "name": "piper",
        "source": "rhasspy/piper-voices",
        "license": "mit",
        "include": ["en/en_US/lessac/medium/*", "README.md", "LICENSE*"],
        "required": [
            "en/en_US/lessac/medium/en_US-lessac-medium.onnx",
            "en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
        ],
    },
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--edition", choices=("standard", "professional"), default="professional")
    parser.add_argument("--lock", type=Path, help="Reviewed model-lock.json from a previous acquisition")
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)

    pinned = {}
    if args.lock:
        raw_lock = json.loads(args.lock.read_text(encoding="utf-8"))
        pinned = {item["name"]: item for item in raw_lock}

    api = HfApi()
    lock = []
    for spec in SPECS:
        name = spec["name"]
        if name == "wan" and args.edition == "standard":
            continue

        if args.lock:
            if name not in pinned or pinned[name].get("source") != spec["source"]:
                raise ValueError(f"Model lock missing or mismatched: {name}")
            revision = pinned[name]["revision"]
            if pinned[name].get("license") != spec["license"]:
                raise ValueError(f"Model license changed or is not approved: {name}")
        else:
            revision = None

        info = api.model_info(spec["source"], revision=revision)
        resolved_revision = info.sha
        card_data = getattr(info, "card_data", None)
        actual_license = getattr(card_data, "license", None) if card_data else None
        if actual_license != spec["license"]:
            raise RuntimeError(
                f"{name}: expected license {spec['license']!r}, found {actual_license!r}; "
                "stop and review before redistributing this model."
            )
        if args.lock and resolved_revision != revision:
            raise RuntimeError(f"{name}: requested model revision did not resolve exactly")

        print(f"Downloading {name} @ {resolved_revision} ({actual_license})", flush=True)
        destination = args.root / name
        snapshot_download(
            repo_id=spec["source"],
            revision=resolved_revision,
            local_dir=destination,
            allow_patterns=spec["include"],
        )
        missing = [item for item in spec["required"] if not (destination / item).is_file()]
        if missing:
            raise RuntimeError(f"{name}: required model files missing: {missing}")
        shutil.rmtree(destination / ".cache", ignore_errors=True)
        lock.append({
            "name": name,
            "source": spec["source"],
            "revision": resolved_revision,
            "license": actual_license,
            "include": spec["include"],
        })

    (args.root / "model-lock.json").write_text(json.dumps(lock, indent=2), encoding="utf-8")
    print(f"Model acquisition complete: {len(lock)} model groups", flush=True)


if __name__ == "__main__":
    main()
