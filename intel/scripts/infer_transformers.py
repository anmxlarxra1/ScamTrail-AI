"""Non-Apple inference (Linux/Windows, CPU or CUDA) with transformers + peft. NOT tested on the dev Mac (no torch there).
  pip install torch transformers peft accelerate
  python intel/scripts/infer_transformers.py intel/models/peft-run2 "ARTIFACT TEXT" [job_post|chat|sms|email|offer_letter]
The adapter is the PEFT LoRA downloaded from Adaption AutoScientist (Run 2). Base model: Qwen/Qwen3.5-4B.
Output: the same JSON schema as the app; evidence is NOT grounding-checked here (the backend does that)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import torch  # noqa: E402
from peft import PeftModel  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from schema import extract_json, user_message  # noqa: E402

adapter, text = sys.argv[1], sys.argv[2]
kind = sys.argv[3] if len(sys.argv) > 3 else "job_post"
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-4B", torch_dtype="auto", device_map="auto")
model = PeftModel.from_pretrained(model, adapter).eval()
prompt = tok.apply_chat_template([{"role": "user", "content": user_message(kind, text)}], tokenize=False,
                                 add_generation_prompt=True, enable_thinking=False)
ids = tok(prompt, return_tensors="pt").to(model.device)
with torch.no_grad():
    out = model.generate(**ids, max_new_tokens=450, do_sample=False)
raw = tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)
print(extract_json(raw) or raw)
