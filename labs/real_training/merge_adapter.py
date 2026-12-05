"""Weeks 28 and 30: merge a LoRA adapter into its base model and write checksums.

A merged model is a normal model directory that serving tools such as vLLM can
load directly. Merging a QLoRA adapter should be done onto a higher-precision
(bf16) copy of the base, not onto the 4-bit training copy.

    python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import torch
from peft import AutoPeftModelForCausalLM
from transformers import AutoTokenizer


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    model = AutoPeftModelForCausalLM.from_pretrained(
        str(args.adapter), dtype=torch.bfloat16
    )
    base_id = model.peft_config["default"].base_model_name_or_path
    merged = model.merge_and_unload()
    merged.save_pretrained(str(args.out), safe_serialization=True)
    AutoTokenizer.from_pretrained(str(args.adapter)).save_pretrained(str(args.out))

    files = sorted(
        p for p in args.out.iterdir() if p.is_file() and p.name != "package.json"
    )
    manifest = {
        "base_model": base_id,
        "adapter_dir": str(args.adapter),
        "merge_state": "merged",
        "dtype": "bfloat16",
        "files": {p.name: sha256(p) for p in files},
    }
    (args.out / "package.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
