# Copy-paste this entire block into a new chat to resume Bradcast

---

I'm building "Rig World Brief" — an automated hourly AI news broadcast. We've built the full pipeline and it's running. Here's everything you need to know to continue exactly where we left off.

## What exists and works

**Full pipeline deployed and cron-scheduled on Hetzner.** One MP3 produced and tested. The pipeline:
1. Python script engine runs inside Docker on Hetzner → pulls articles from Postgres → LLM (qwen2.5:14b) rewrites them as broadcast scripts → JSON output
2. JSON copied to TRIJYA-8 (Windows GPU machine, RTX 4070) via SSH
3. Chatterbox TTS on TRIJYA-8 generates WAV per block using Rohit Gandhi's cloned voice
4. WAVs copied back to Hetzner
5. FFmpeg assembles MP3 with hero jingle + bg music bed → saved to /root/broadcasts/

## Infrastructure

- **Hetzner:** `ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP`
- **TRIJYA-8 (from Hetzner):** `sshpass -p "$TRIJYA_PASS" ssh -o StrictHostKeyChecking=no sshuser@$TRIJYA_IP`
- **Ollama LLM:** `http://172.30.0.1:11435` (autossh tunnel on Hetzner to TRIJYA-8:11434, model: qwen2.5:14b)
- **Docker:** `rig-backend` container. `/root/rig/scripts` → `/app/scripts`
- **DB:** `docker exec rig-postgres psql -U rig -d rig -c "..."`

## Voice clone — LOCKED, never change

- Chatterbox TTS on TRIJYA-8
- Ref audio: `C:\Users\sshuser\rohit_ref_denoised.wav`
- Settings: `exaggeration=0.5, cfg_weight=0.65, temperature=0.85`
- FFmpeg post-process: `atempo=0.85,loudnorm=I=-11:TP=-1:LRA=9` only
- Text: write "Rig" not "RIG", use `!` and `—` for energy

## All scripts (local + deployed)

Local: `C:\Users\Dell\Desktop\bradcast\`
- `bradcast_script_engine.py` → also at `/root/rig/scripts/bradcast_script_engine.py` on Hetzner
- `bradcast_tts_runner.py` → also at `C:\Users\sshuser\bradcast_tts_runner.py` on TRIJYA-8
- `bradcast_assemble.sh` → also at `/root/bradcast/bradcast_assemble.sh` on Hetzner
- `bradcast_run.sh` → also at `/root/bradcast/bradcast_run.sh` on Hetzner (master orchestrator)
- `fix_wavlist.py` → also at `/root/bradcast/fix_wavlist.py` on Hetzner
- `rig_hero_theme.mp3` → also at `/root/bradcast/rig_hero_theme.mp3` (15s opening jingle)
- `rig_bg_bed.mp3` → also at `/root/bradcast/rig_bg_bed.mp3` (2m45s background music bed)

Cron on Hetzner: `0 * * * * /root/bradcast/bradcast_run.sh >> /root/broadcasts/logs/cron.log 2>&1`

## Broadcast format (Template A, BBC-style)

7 blocks per hour:
- B2: Station signature — "This is Rig World Brief — the X PM news. IST/GMT/EST/JST times. I am Rohit Gandhi."
- B3: Lead headline — one cold sentence
- B4: "Also in this bulletin —" + 9 headlines + "Those stories — and more — after our lead report."
- B5: Lead story — 280–300 words
- B6: Stories 2–10 — 230–260 words each, with transition phrases
- B7: Sign-off — "That is the X:00 bulletin. I am Rohit Gandhi. Next bulletin at X:00 IST."

Story priority: India/politics → International → Economy → Society → Sport

## Known issues to fix (what we're working on now)

1. **Music mix sounds bad** — user called it "horrible". Have a no-music version (`rig_20260623_nomusic.mp3`) that's the usable baseline. Need to decide: fix the music levels or remove music entirely.
2. **Broadcast too short (~9 min)** — target is 28–32 min. Currently ~250 words/story × 10 stories ≈ 9 min. Need longer stories (400–500w) or more of them.
3. **Story selection slips occasionally** — entertainment/wrestling/non-English titles get through the LLM filter sometimes.

## Quick command to test pipeline

```bash
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "bash /root/bradcast/bradcast_run.sh"
```

## What I want to do next

[FILL THIS IN — e.g. "fix the music levels", "make stories longer", "improve story selection", etc.]

---

Full context doc: `C:\Users\Dell\Desktop\bradcast\BRADCAST_CONTEXT.md`
