#!/usr/bin/env python3
"""Download model weights listed in config/models.manifest.json (with progress bars)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None


def load_manifest(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


DEFAULT_HF_ENDPOINT = "https://hf-mirror.com"

# Inference-only weights (skip imgs/, onnx/, README assets). Avoids hf-mirror 403 on imgs/.DS_Store.
HF_ALLOW_PATTERNS_INFERENCE = [
    "*.json",
    "*.bin",
    "*.safetensors",
    "*.pt",
    "*.model",
    "sentencepiece.bpe.model",
    "tokenizer.model",
]


def _hf_endpoint() -> str:
    return (os.getenv("HF_ENDPOINT") or os.getenv("HUGGINGFACE_HUB_ENDPOINT") or "").strip()


def configure_hf_endpoint(explicit: str | None = None) -> str:
    """Must run before huggingface_hub HTTP calls; sets process env for all hub clients."""
    ep = (explicit or _hf_endpoint() or DEFAULT_HF_ENDPOINT).rstrip("/")
    os.environ["HF_ENDPOINT"] = ep
    os.environ["HUGGINGFACE_HUB_ENDPOINT"] = ep
    return ep


def download_hf_repo(
    repo_id: str,
    revision: str,
    cache_dir: Path,
    entry_id: str,
    *,
    endpoint: str,
) -> None:
    try:
        from huggingface_hub import snapshot_download
    except ImportError as e:
        raise SystemExit("Install huggingface_hub: pip install huggingface_hub tqdm") from e

    target = cache_dir / entry_id.replace("embedding-", "").replace("rerank-", "")
    target.mkdir(parents=True, exist_ok=True)
    print(f"HF endpoint: {endpoint}")
    print(f"Downloading {repo_id} -> {target} (resume_download=True)")
    print("大文件开始可能 1–3 分钟无输出；另开终端: watch -n5 du -sh data/models/*")

    kwargs: dict = {
        "repo_id": repo_id,
        "revision": revision,
        "local_dir": str(target),
        "resume_download": True,
        "endpoint": endpoint,
        "allow_patterns": HF_ALLOW_PATTERNS_INFERENCE,
    }
    if tqdm is not None:
        kwargs["tqdm_class"] = tqdm
    snapshot_download(**kwargs)


def main() -> int:
    parser = argparse.ArgumentParser(description="Download local model weights")
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "config" / "models.manifest.json"),
        help="Path to models.manifest.json",
    )
    parser.add_argument(
        "--cache",
        default=os.getenv("MODELS_CACHE_DIR", str(ROOT / "var" / "models")),
        help="Model cache directory",
    )
    parser.add_argument("--roles", default="embedding,rerank,classifier", help="Comma-separated roles")
    parser.add_argument("--profile", default="default", help="Manifest profile: default | full-retrieval")
    parser.add_argument(
        "--hf-endpoint",
        default="",
        help=f"Hub API base URL (default: HF_ENDPOINT env or {DEFAULT_HF_ENDPOINT})",
    )
    args = parser.parse_args()

    endpoint = configure_hf_endpoint(args.hf_endpoint or None)

    manifest = load_manifest(Path(args.manifest))
    cache_dir = Path(args.cache)
    cache_dir.mkdir(parents=True, exist_ok=True)
    roles = {r.strip() for r in args.roles.split(",") if r.strip()}

    entries = manifest.get("entries", [])
    selected = []
    for entry in entries:
        role = entry.get("role")
        if role not in roles:
            continue
        if entry.get("optional") and os.getenv("CLASSIFIER_MODE", "api") == "api" and role == "classifier":
            continue
        profile = entry.get("profile")
        is_default = entry.get("default", False)
        if args.profile == "full-retrieval":
            if profile == "full-retrieval" or (is_default and role == "embedding"):
                selected.append(entry)
            elif is_default and role != "embedding":
                selected.append(entry)
            continue
        if profile and profile != "default":
            continue
        if is_default or profile is None:
            selected.append(entry)

    if not selected:
        print("No manifest entries matched; check --roles and --profile")
        return 1

    print(f"将下载 {len(selected)} 个模型到 {cache_dir}")
    for entry in selected:
        for src in entry.get("sources", []):
            if src.get("type") == "huggingface":
                download_hf_repo(
                    src["repo"],
                    src.get("revision", "main"),
                    cache_dir,
                    entry["id"],
                    endpoint=endpoint,
                )
    print(f"Models cache ready: {cache_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())