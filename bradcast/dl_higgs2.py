from huggingface_hub import snapshot_download
p = snapshot_download("bosonai/higgs-tts-2-3b-base")
print("[dl] done ->", p)
