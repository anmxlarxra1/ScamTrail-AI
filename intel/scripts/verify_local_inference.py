"""Batch-0 gate: can this Mac run the 4B base model AND apply a PEFT LoRA via our converter?

1. Load the 4-bit base model, generate the ScamTrail JSON for a probe; report speed + peak memory.
2. Build a synthetic PEFT adapter in the exact PEFT layout (attention + MLP, all layers):
   a) lora_B = 0  -> logits must equal base (proves key mapping/loading is lossless)
   b) lora_B != 0 -> logits must change (proves the adapter is actually applied)
Usage: python scripts/verify_local_inference.py <mlx_model_dir>
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import mlx.core as mx
from mlx.utils import tree_flatten
from mlx_lm import generate, load
from mlx_lm.tuner.utils import linear_to_lora_layers, load_adapters

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from schema import extract_json, user_message, validate  # noqa: E402
from scripts.peft_to_mlx import convert  # noqa: E402

PROBE = ("[Recruiter]: Hello ji, aapka resume shortlist ho gaya hai. Ghar baithe kaam, roz 3000 kamao.\n"
         "[Candidate]: Kya karna hoga?\n"
         "[Recruiter]: Bas joining ke liye 1500 bhejna hoga is number pe, kal tak kar dena warna seat chali jayegi. "
         "Aadhaar ki photo bhi bhej do.")
KEYS = ["self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj",
        "linear_attn.in_proj_qkv", "linear_attn.in_proj_z", "linear_attn.out_proj",  # Qwen3.5 hybrid layers
        "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"]
R, ALPHA = 16, 32


def chat_prompt(tok, artifact_type: str, artifact: str) -> str:
    msgs = [{"role": "user", "content": user_message(artifact_type, artifact)}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)


def last_logits(model, tok, text: str) -> mx.array:
    ids = mx.array(tok.encode(text))[None]
    out = model(ids)[0, -1].astype(mx.float32)
    mx.eval(out)
    return out


def make_peft(model_dir: str, dst: Path, zero_b: bool) -> None:
    """Write a PEFT-layout adapter whose shapes are taken from the real model."""
    model, _ = load(model_dir)
    n = len(model.layers)
    linear_to_lora_layers(model, n, {"rank": R, "scale": ALPHA / R, "dropout": 0.0, "keys": KEYS})
    tensors = {}
    for name, p in tree_flatten(model.parameters()):
        if not name.endswith(("lora_a", "lora_b")):
            continue
        sub = name.split("layers.", 1)[1].rsplit(".", 1)[0]  # "{i}.self_attn.q_proj"
        peft_base = f"base_model.model.model.language_model.layers.{sub}"
        if name.endswith("lora_a"):
            tensors[f"{peft_base}.lora_A.weight"] = (mx.random.normal(p.shape) * 0.02).T
        else:
            b = mx.zeros(p.shape) if zero_b else mx.random.normal(p.shape) * 0.05
            tensors[f"{peft_base}.lora_B.weight"] = b.T
    dst.mkdir(parents=True, exist_ok=True)
    mx.save_safetensors(str(dst / "adapter_model.safetensors"), tensors)
    (dst / "adapter_config.json").write_text(json.dumps({
        "peft_type": "LORA", "r": R, "lora_alpha": ALPHA, "target_modules": [k.split(".")[-1] for k in KEYS],
        "base_model_name_or_path": "Qwen/Qwen3.5-4B"}))
    del model


def main(model_dir: str) -> None:
    report = {}
    mx.random.seed(0)
    model, tok = load(model_dir)
    prompt = chat_prompt(tok, "chat", PROBE)
    t0 = time.time()
    text = generate(model, tok, prompt=prompt, max_tokens=400, verbose=False)
    dt = time.time() - t0
    n_tok = len(tok.encode(text))
    obj = extract_json(text)
    v = validate(obj, PROBE)
    report["base_generation"] = {
        "seconds": round(dt, 1), "output_tokens": n_tok, "tok_per_s": round(n_tok / dt, 1),
        "peak_mem_gb": round(mx.get_peak_memory() / 1e9, 2), "json_valid": obj is not None,
        "schema_ok": v.ok, "schema_errors": v.errors, "grounding_rate": v.grounding_rate,
        "verdict": (obj or {}).get("verdict"), "raw_head": text[:600],
    }
    base_logits = last_logits(model, tok, prompt)
    del model

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for zero_b in (True, False):
            peft_dir, mlx_dir = td / f"peft_{zero_b}", td / f"mlx_{zero_b}"
            make_peft(model_dir, peft_dir, zero_b)
            info = convert(peft_dir, Path(model_dir), mlx_dir)
            m, _ = load(model_dir)
            load_adapters(m, str(mlx_dir))
            diff = float(mx.abs(last_logits(m, tok, prompt) - base_logits).max())
            report[f"adapter_zeroB_{zero_b}"] = {"converted": info["tensors"], "num_layers": info["num_layers"],
                                                  "max_abs_logit_diff": round(diff, 5)}
            del m
    report["adapter_mapping_lossless"] = report["adapter_zeroB_True"]["max_abs_logit_diff"] < 1e-3
    report["adapter_applied"] = report["adapter_zeroB_False"]["max_abs_logit_diff"] > 1e-2
    report["peak_mem_gb_overall"] = round(mx.get_peak_memory() / 1e9, 2)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
