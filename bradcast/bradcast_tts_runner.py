#!/usr/bin/env python3
"""
bradcast_tts_runner.py — Template A TTS Pipeline
Reads broadcast JSON, generates WAVs with Chatterbox per block.
Run on TRIJYA-8: python bradcast_tts_runner.py <json_path>
Output: C:/Users/sshuser/broadcast_wavs/<broadcast_id>/XX_blockname.wav
"""

import json, os, subprocess, sys
from pathlib import Path
import torchaudio
from chatterbox.tts import ChatterboxTTS

if len(sys.argv) < 2:
    print("Usage: python bradcast_tts_runner.py <path_to_broadcast.json>")
    sys.exit(1)

JSON_PATH = sys.argv[1]
REF_AUDIO = "C:/Users/sshuser/rohit_ref_denoised.wav"
BASE_DIR  = Path("C:/Users/sshuser/broadcast_wavs")

print("Loading Chatterbox model...")
model = ChatterboxTTS.from_pretrained(device="cuda")
print(f"Model loaded. SR={model.sr}\n")

with open(JSON_PATH, encoding="utf-8") as f:
    bcast = json.load(f)

BROADCAST_ID = bcast["broadcast_id"]
OUT_DIR = BASE_DIR / BROADCAST_ID
OUT_DIR.mkdir(parents=True, exist_ok=True)
print(f"Output dir: {OUT_DIR}\n")

blocks = bcast["blocks"]


def speak(text, out_name, exaggeration=0.60, cfg_weight=0.65, temperature=0.85):
    """Generate one WAV segment. Returns path or None on empty input."""
    text = (text or "").strip()
    if not text:
        return None
    print(f"  [{out_name}] {text[:70]}...")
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
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", raw,
        "-af", "atempo=0.85,loudnorm=I=-11:TP=-1:LRA=9",
        final,
    ], check=True)
    os.remove(raw)
    print(f"  -> {final}")
    return final


wav_files = []

# Block 2 — station signature: measured, authoritative
print("=== Block 2: Station Signature ===")
w = speak(blocks["b2_signature"], "02_signature", exaggeration=0.55)
if w:
    wav_files.append(w)

# Block 3 — lead headline: cold, single beat
print("\n=== Block 3: Lead Headline ===")
w = speak(blocks["b3_lead_headline"], "03_lead_headline", exaggeration=0.60)
if w:
    wav_files.append(w)

# Block 4 — other headlines: brisker pace
print("\n=== Block 4: Headlines ===")
w = speak(blocks["b4_headlines"], "04_headlines", exaggeration=0.62)
if w:
    wav_files.append(w)

# Block 5 — lead story: full 300-word report
print("\n=== Block 5: Lead Story ===")
w = speak(blocks["b5_lead_story"], "05_lead_story", exaggeration=0.60)
if w:
    wav_files.append(w)

# Block 6 — stories 2-10
print("\n=== Block 6: Stories 2-10 ===")
for story in blocks["b6_stories"]:
    n   = story["story_num"]
    tag = f"{5 + n:02d}_story{n}"
    # Alternate exaggeration slightly to prevent monotony across stories
    exag = 0.61 if n % 2 == 0 else 0.58
    print(f"\n  Story {n}: {story['original_title'][:55]}")
    w = speak(story["body"], tag, exaggeration=exag)
    if w:
        wav_files.append(w)

# Block 7 — sign-off: unhurried, warm
print("\n=== Block 7: Sign-off ===")
w = speak(blocks["b7_signoff"], "99_signoff", exaggeration=0.55)
if w:
    wav_files.append(w)

# Write ordered file list with forward-slash paths (for Linux scp + sed on Hetzner)
list_path = str(OUT_DIR / "wav_list.txt")
with open(list_path, "w") as f:
    for path in wav_files:
        f.write(path.replace("\\", "/") + "\n")

print(f"\n[tts] Done. {len(wav_files)} WAVs written.")
print(f"[tts] List -> {list_path}")
print(f"[tts] Dir  -> {OUT_DIR}")
