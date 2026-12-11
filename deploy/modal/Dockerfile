# ScamTrail on Modal (CPU; GPU functions need a payment method on file). Same app + same LoRA conversion as deploy/hf-space, CUDA llama.cpp, models baked into the image.
FROM python:3.11-slim AS lora
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir numpy safetensors sentencepiece "transformers>=4.57" huggingface_hub
RUN git clone https://github.com/ggml-org/llama.cpp.git /llama.cpp && cd /llama.cpp && git checkout d317870 && pip install --no-cache-dir ./gguf-py
COPY peft-run2 /peft
RUN python /llama.cpp/convert_lora_to_gguf.py --base-model-id Qwen/Qwen3.5-4B --outtype f16 --outfile /scamtrail-lora.gguf /peft
RUN python -c "from huggingface_hub import hf_hub_download as d; d('unsloth/Qwen3.5-4B-GGUF','Qwen3.5-4B-Q4_K_M.gguf', local_dir='/models')"

FROM ghcr.io/ggml-org/llama.cpp:server
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY backend /srv/backend
COPY intel /srv/intel
COPY ui /srv/ui
COPY --from=lora /scamtrail-lora.gguf /srv/models/scamtrail-lora.gguf
COPY --from=lora /models/Qwen3.5-4B-Q4_K_M.gguf /srv/models/Qwen3.5-4B-Q4_K_M.gguf
RUN python3 -m venv /srv/venv && /srv/venv/bin/pip install --no-cache-dir -r /srv/backend/requirements.txt
COPY start.sh /srv/start.sh
RUN chmod +x /srv/start.sh
ENTRYPOINT []
