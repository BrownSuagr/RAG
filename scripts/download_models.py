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


def download_hf_repo(repo_id: str, revision: str, cache_dir: Path, entry_id: str) -> None:
    try:
        from huggingface_hub import snapshot_download
    except ImportError as e:
        raise SystemExit("Install huggingface_hub: pip install huggingface_hub tqdm") from e

    target = cache_dir / entry_id.replace("embedding-", "").replace("rerank-", "")
    target.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {repo_id} -> {target}")

    if tqdm:
        with tqdm(unit="file", desc=repo_id) as pbar:
            snapshot_download(
                repo_id=repo_id,
                revision=revision,
                local_dir=str(target),
                local_dir_use_symlinks=False,
            )
            pbar.update(1)
    else:
        snapshot_download(
            repo_id=repo_id,
            revision=revision,
            local_dir=str(target),
            local_dir_use_symlinks=False,
        )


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
    args = parser.parse_args()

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

    total_bytes = sum(e.get("approx_size_bytes", 0) for e in selected)
    if tqdm and total_bytes:
        bar = tqdm(total=total_bytes, unit="B", unit_scale=True, desc="Overall")
    else:
        bar = None

    for entry in selected:
        for src in entry.get("sources", []):
            if src.get("type") == "huggingface":
                download_hf_repo(
                    src["repo"],
                    src.get("revision", "main"),
                    cache_dir,
                    entry["id"],
                )
        if bar and entry.get("approx_size_bytes"):
            bar.update(entry["approx_size_bytes"])

    if bar:
        bar.close()
    print(f"Models cache ready: {cache_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())