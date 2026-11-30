#!/usr/bin/env python3
"""
bradcast_6min_tts.py
Reads broadcast JSON, generates all WAV segments with Chatterbox.
Run on TRIJYA-8: python bradcast_6min_tts.py <json_path>
"""

import json, os, subprocess, sys
from pathlib import Path
import torchaudio
from chatterbox.tts import ChatterboxTTS

JSON_PATH = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/sshuser/broadcast.json"
REF_AUDIO  = "C:/Users/sshuser/rohit_ref_denoised.wav"
OUT_DIR    = Path("C:/Users/sshuser/broadcast_segments")
OUT_DIR.mkdir(exist_ok=True)

print("Loading Chatterbox...")
model = ChatterboxTTS.from_pretrained(device='cuda')
print("Model loaded.\n")

def speak(text, out_name, exaggeration=0.60, cfg_weight=0.60, temperature=0.85):
    if not text or not text.strip():
        return None
    print(f"  [{out_name}] {text[:60]}...")
    wav = model.generate(
        text,
        audio_prompt_path=REF_AUDIO,
        exaggeration=exaggeration,
        cfg_weight=cfg_weight,
        temperature=temperature,
    )
    raw   = str(OUT_DIR / f"{out_name}_raw.wav")
    final = str(OUT_DIR / f"{out_name}.wav")
    torchaudio.save(raw, wav, model.sr)
    subprocess.run([
        "ffmpeg", "-i", raw,
        "-af", "atempo=0.85,loudnorm=I=-11:TP=-1:LRA=9",
        final, "-y", "-loglevel", "error"
    ])
    os.remove(raw)
    return final

with open(JSON_PATH, encoding="utf-8") as f:
    bcast = json.load(f)

segments = []

# 1. Hook
seg = speak(bcast["hook"], "00_hook", exaggeration=0.63, cfg_weight=0.60)
if seg: segments.append(seg)

# 2. Station ID
station_id = (
    f"I'm Rohit Gandhi. "
    f"This is Rig World Brief. "
    f"It's {bcast['time_ist']}. "
    f"Let's go."
)
seg = speak(station_id, "01_station_id", exaggeration=0.58, cfg_weight=0.60)
if seg: segments.append(seg)

# 3. Headlines
headlines_text = " ".join(bcast.get("headlines", []))
if headlines_text:
    seg = speak(f"This hour — {headlines_text}", "02_headlines", exaggeration=0.61, cfg_weight=0.60)
    if seg: segments.append(seg)

# 4. Stories
for i, story in enumerate(bcast["stories"]):
    n = i + 1
    print(f"\nStory {n}: {story['original_title'][:60]}")
    for part, exag in [
        ("scene",        0.60),
        ("context",      0.58),
        ("turn",         0.63),
        ("implication",  0.61),
        ("signpost",     0.62),
    ]:
        text = story.get(part, "").strip()
        if text:
            seg = speak(text, f"s{n}_{part}", exaggeration=exag, cfg_weight=0.60)
            if seg: segments.append(seg)

# 5. Close
close_text = bcast.get("close", "").strip()
if close_text:
    seg = speak(close_text, "99_close", exaggeration=0.58, cfg_weight=0.60)
    if seg: segments.append(seg)

print(f"\nGenerated {len(segments)} segments.")

# Assemble
concat_file = str(OUT_DIR / "concat.txt")
with open(concat_file, "w") as f:
    for seg in segments:
        f.write(f"file '{seg}'\n")

out_mp3 = str(OUT_DIR / f"{bcast['broadcast_id']}_v3.mp3")
subprocess.run([
    "ffmpeg", "-f", "concat", "-safe", "0",
    "-i", concat_file,
    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
    "-ar", "44100", "-ac", "2", "-b:a", "192k",
    out_mp3, "-y", "-loglevel", "error"
])
print(f"\nBroadcast assembled -> {out_mp3}")
