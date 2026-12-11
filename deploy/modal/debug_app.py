"""One-off diagnostics on the deployed image: `modal run deploy/modal/debug_app.py`."""
import subprocess
from pathlib import Path

import modal

HERE = Path(__file__).parent
image = modal.Image.from_dockerfile(HERE / "Dockerfile", context_dir=HERE / "build", add_python="3.11")
app = modal.App("scamtrail-debug", image=image)


@app.function(cpu=4.0, memory=8192, timeout=600)
def diag() -> str:
    cmds = [
        "ls -la /app | head -20; command -v llama-server; ls -la /srv/models; nproc; free -m | head -2",
        "cd /tmp && timeout 120 /app/llama-server -m /srv/models/Qwen3.5-4B-Q4_K_M.gguf --lora /srv/models/scamtrail-lora.gguf "
        "--host 127.0.0.1 --port 8099 -c 4096 -np 1 --jinja --chat-template-kwargs '{\"enable_thinking\":false}' > /tmp/ls.log 2>&1 & "
        "for i in $(seq 1 110); do curl -sf -m 2 http://127.0.0.1:8099/health >/dev/null 2>&1 && echo READY_AFTER_${i}s && break; sleep 1; done; "
        "grep -iE 'error|fail|lora|unknown|invalid|listening|loaded|unsupported|usage' /tmp/ls.log | head -20; echo '--- tail'; tail -8 /tmp/ls.log",
    ]
    out = []
    for c in cmds:
        r = subprocess.run(["bash", "-c", c], capture_output=True, text=True)
        out.append(f"$ {c[:60]}...\n{r.stdout[-3000:]}{r.stderr[-1500:]}")
    return "\n".join(out)


@app.local_entrypoint()
def main():
    print(diag.remote())
