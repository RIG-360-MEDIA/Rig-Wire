# Task: A/B test the best expressive open-source TTS on TRIJYA-8 (no cloning — built-in voices)

## Goal
Pick the most **expressive, crisp, real-reporter/podcast-host** open TTS for "Rig World Brief".
Cloning is NOT required — use each model's built-in voice. Render the SAME broadcast block in
each, then blind-listen against the reference clip `D:\Video Project 17 (2).m4a` and keep the winner.

Candidates (in priority order):
1. **VibeVoice-1.5B** (Microsoft, community fork) — long-form podcast-host engagement. ~7GB VRAM, fits easily.
2. **Higgs Audio v2** (Boson AI) — most expressive/crisp single reporter. 3B model → needs 4/6/8-bit
   quant on a 12GB card (use the low-VRAM UI fork).
3. (baseline) existing **Chatterbox** sample already on the box.

## Environment — TRIJYA-8 (Windows, RTX 4070 **12GB**, user `sshuser`)
Access from Hetzner:
`sshpass -p "$TRIJYA_PASS" ssh -o StrictHostKeyChecking=no sshuser@$TRIJYA_IP`

### ⚠️ VRAM contention — READ FIRST
TRIJYA-8's 4070 (12GB) is ALSO running **TabbyAPI on :5000** (Qwen3-14B-exl3, the RIG LLM pool's
*secondary* node — the primary 8-slot node is :5001 on <tabby-host>). 12GB cannot hold TabbyAPI +
a 3B TTS at once.
- For the **VibeVoice-1.5B** test (~7GB): may coexist, but safest to stop TabbyAPI first.
- For the **Higgs 3B** test: you MUST free VRAM — **stop TabbyAPI :5000 on TRIJYA-8 for the duration.**
  This is tolerable: the pool keeps 8 slots on :5001. Restart TabbyAPI when done.
- Find/stop it: `tasklist | findstr /I python` then stop the TabbyAPI python PID (note it first so
  you can relaunch). Confirm with: `curl -s http://127.0.0.1:5000/v1/models` returns empty after stop.

Use **separate Python venvs per model** — do NOT pollute the Chatterbox/TabbyAPI envs.

## The test transcript (use this EXACT text for every model)
Save as `C:\Users\sshuser\tts_ab\script.txt`:
```
This is Rig World Brief — the nine o'clock news. I am Rohit Gandhi.
Our lead tonight: negotiators in Geneva have reached a fragile ceasefire — and already, both
sides are testing its limits. The deal came after eleven hours of talks. It holds, for now.
On the economic front — markets in Mumbai closed sharply higher, lifted by a surprise cut in
lending rates. Analysts are cautious. They have seen rallies like this fade before.
And in sport — a stunning finish in the final over hands the title to the underdogs.
Those stories — and more — after this.
```

## Model 1 — VibeVoice-1.5B (do this first; lowest risk)
```bash
cd C:\Users\sshuser\tts_ab
python -m venv venv_vibe && venv_vibe\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cu121
git clone https://github.com/vibevoice-community/VibeVoice.git
cd VibeVoice && pip install -e .
# Single-speaker synthesis with a built-in voice. Use the repo's demo/inference entrypoint:
#   see README "inference" — point --txt at ..\script.txt, pick a single built-in speaker,
#   output to ..\out_vibevoice.wav
```
Pick a deep/engaged male voice preset. Target one continuous render (its strength is long-form).

## Model 2 — Higgs Audio v2 (free VRAM first!)
```bash
# STOP TabbyAPI :5000 first (see VRAM section). Then:
cd C:\Users\sshuser\tts_ab
git clone https://github.com/boson-ai/higgs-audio.git
# For 12GB use the low-VRAM quantized fork instead if the base OOMs:
#   https://github.com/Paxurux/higgs-audio-v2-ui  (4/6/8-bit options — use 8-bit first)
python -m venv venv_higgs && venv_higgs\Scripts\activate
pip install -r requirements.txt
# Built-in voice (no cloning):
python examples/generation.py --transcript "%cd%\..\script.txt" --ref_audio belinda \
    --temperature 0.3 --out_path ..\out_higgs.wav
# Try 2-3 built-in voices; pick the most "engaged reporter". If OOM at bf16 -> use the 8-bit fork.
# RELAUNCH TabbyAPI :5000 when finished.
```

## Compare
Pull all three WAVs back to local for listening:
```
out_vibevoice.wav   out_higgs.wav   (+ existing Chatterbox sample as baseline)
scp from TRIJYA-8 -> Hetzner -> local, same glob pattern bradcast_run.sh uses.
```
Blind-listen each against `D:\Video Project 17 (2).m4a`. Judge on: expressiveness, crispness,
"sounds like a real engaged reporter/host". Pick ONE winner.

## After a winner is chosen
- Swap the TTS stage in the pipeline (replaces Chatterbox in `bradcast_tts_runner.py`).
- Drop the `rohit_ref_denoised.wav` cloning step — built-in voice means no reference management.
- Keep post-processing minimal; re-tune loudnorm to taste (do NOT carry over Chatterbox's
  `atempo=0.85` blindly — these models pace differently).
- Then resume the length + selection fixes in the script engine.

## Do NOT
- Leave TabbyAPI :5000 stopped after testing — relaunch it.
- Run Higgs 3B and TabbyAPI on the 4070 simultaneously (12GB OOM).
- Touch the Hetzner script engine / cron in this task — TTS swap only.
```
