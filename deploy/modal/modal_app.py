"""ScamTrail on Modal: `modal deploy deploy/modal/modal_app.py` (after deploy/modal/prepare.sh).
GPU only while someone uses it; scales to zero after 2 idle minutes (frugal: the account has $1 of credit, no payment method)."""
import subprocess
from pathlib import Path

import modal

HERE = Path(__file__).parent
image = modal.Image.from_dockerfile(HERE / "Dockerfile", context_dir=HERE / "build", add_python="3.11")
app = modal.App("scamtrail-ai", image=image)


@app.function(cpu=4.0, memory=8192, timeout=3600, scaledown_window=120, max_containers=1)  # CPU (GPU needs a card) + 2-min scale-to-zero
@modal.concurrent(max_inputs=20)
@modal.web_server(port=7860, startup_timeout=600)
def web():
    subprocess.Popen(["/srv/start.sh"])
