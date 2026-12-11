# ScamTrail on a free Hugging Face Space (CPU basic: 2 vCPU, 16 GB RAM). Real trained model, no external AI API.
# Stage 1: convert our PEFT LoRA (Adaption AutoScientist Run 2) to GGUF with llama.cpp's converter (pinned commit).
FROM python:3.11-slim AS lora
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir numpy safetensors sentencepiece "transformers>=4.57"
RUN git clone https://github.com/ggml-org/llama.cpp.git /llama.cpp && cd /llama.cpp && git checkout d317870 && pip install --no-cache-dir ./gguf-py
COPY peft-run2 /peft
RUN python /llama.cpp/convert_lora_to_gguf.py --base-model-id Qwen/Qwen3.5-4B --outtype f16 --outfile /scamtrail-lora.gguf /peft

# Stage 2: llama.cpp server + ScamTrail API + built UI in one container.
FROM ghcr.io/ggml-org/llama.cpp:server
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY backend /srv/backend
COPY intel /srv/intel
COPY ui /srv/ui
COPY --from=lora /scamtrail-lora.gguf /srv/models/scamtrail-lora.gguf
RUN python3 -m venv /srv/venv && /srv/venv/bin/pip install --no-cache-dir -r /srv/backend/requirements.txt huggingface_hub
COPY start.sh /srv/start.sh
RUN chmod +x /srv/start.sh && useradd -m -u 1000 user && chown -R user /srv
USER user
EXPOSE 7860
ENTRYPOINT ["/srv/start.sh"]
