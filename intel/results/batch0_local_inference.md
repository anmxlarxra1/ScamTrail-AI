# Batch 0: local inference verification (MacBook Air M4, 16 GB)
Model: mlx-community/gemma-3-text-4b-it-4bit (text weights of google/gemma-3-4b-it, 4-bit)
- Generation: 26.5 tok/s, 306 tokens in 11.6 s, peak memory 3.2 GB
- PEFT->MLX adapter: zero-B adapter max logit diff 0.0 (lossless mapping); random-B diff 49.4 (applied); 476 tensors, 34 layers, attn+MLP
- Base (system B) on the Hinglish fee+Aadhaar probe: verdict likely_scam, grounding 100%, schema error (scam_family returned as list), stage first_contact (gold: payment_or_data_request)
Command: python scripts/verify_local_inference.py models/gemma-3-text-4b-it-4bit
