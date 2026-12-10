"""Convert a PEFT LoRA adapter (AutoScientist download) into an mlx-lm adapter directory.

PEFT:  <prefix>.layers.{i}.{module}.lora_A.weight  shape (r, in)
       <prefix>.layers.{i}.{module}.lora_B.weight  shape (out, r)
MLX:   <model param prefix>.layers.{i}.{module}.lora_a  shape (in, r)
       <model param prefix>.layers.{i}.{module}.lora_b  shape (r, out)
scale = lora_alpha / r  (or lora_alpha / sqrt(r) when use_rslora)

Usage: python scripts/peft_to_mlx.py <peft_dir> <mlx_model_dir> <out_dir>
Only safetensors are read (never pickle/.bin).
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import mlx.core as mx
from mlx.utils import tree_flatten
from mlx_lm import load

KEY_RE = re.compile(r"layers\.(\d+)\.(.+)\.lora_([AB])(?:\.default)?\.weight$")


def convert(peft_dir: Path, model_dir: Path, out_dir: Path) -> dict:
    cfg = json.loads((peft_dir / "adapter_config.json").read_text())
    if cfg.get("peft_type", "LORA").upper() != "LORA":
        raise ValueError(f"unsupported peft_type {cfg.get('peft_type')}")
    r = int(cfg["r"])
    alpha = float(cfg.get("lora_alpha", r))
    scale = alpha / math.sqrt(r) if cfg.get("use_rslora") else alpha / r
    weights = mx.load(str(peft_dir / "adapter_model.safetensors"))

    model, _ = load(str(model_dir))
    param_names = [n for n, _ in tree_flatten(model.parameters())]
    n_layers = len(model.layers)

    modules, layers_seen, out = set(), set(), {}
    for key, w in weights.items():
        m = KEY_RE.search(key)
        if not m:
            raise ValueError(f"unrecognised adapter key: {key}")
        layer, module, ab = int(m.group(1)), m.group(2), m.group(3)
        # strip wrapper prefixes like 'base_layer' if present
        module = module.replace(".base_layer", "")
        modules.add(module)
        layers_seen.add(layer)
        suffix = f"layers.{layer}.{module}.weight"
        target = [n for n in param_names if n.endswith(suffix)]
        if len(target) != 1:
            raise ValueError(f"cannot map {key} -> model param ({len(target)} matches for {suffix})")
        base = target[0][: -len(".weight")]
        out[f"{base}.lora_{ab.lower()}"] = w.T  # PEFT A:(r,in)->(in,r); B:(out,r)->(r,out)

    first = min(layers_seen)
    num_layers = n_layers - first  # mlx applies LoRA to the LAST num_layers blocks
    out_dir.mkdir(parents=True, exist_ok=True)
    mx.save_safetensors(str(out_dir / "adapters.safetensors"), out)
    mlx_cfg = {
        "fine_tune_type": "lora",
        "num_layers": num_layers,
        "lora_parameters": {"rank": r, "scale": scale, "dropout": 0.0, "keys": sorted(modules)},
        "source": {"peft_dir": str(peft_dir), "base_model": cfg.get("base_model_name_or_path")},
    }
    (out_dir / "adapter_config.json").write_text(json.dumps(mlx_cfg, indent=2))
    return {"tensors": len(out), "modules": sorted(modules), "layers": [first, max(layers_seen)], "scale": scale, "num_layers": num_layers}


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    print(json.dumps(convert(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])), indent=2))
