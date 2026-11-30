# Bradcast — Full Project Context
*Paste this into a new chat to resume exactly where we left off.*

---

## What is this

"Rig World Brief" — an automated hourly AI news broadcast. A Python pipeline pulls live articles from the RIG Postgres database, rewrites them as broadcast scripts using a local LLM, clones journalist Rohit Gandhi's voice with Chatterbox TTS, and assembles a full FM-radio-style MP3. The cron runs every hour on Hetzner.

**First broadcast produced:** `C:\Users\Dell\Desktop\bradcast\rig_20260623_nomusic.mp3` — listen to this to understand the current quality baseline.

---

## Infrastructure

| System | Access |
|--------|--------|
| Hetzner (Linux server) | `ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP` |
| TRIJYA-8 (Windows, RTX 4070 12GB) | From Hetzner: `sshpass -p "$TRIJYA_PASS" ssh -o StrictHostKeyChecking=no sshuser@$TRIJYA_IP` |
| Ollama LLM | `http://172.30.0.1:11435` (autossh tunnel on Hetzner → TRIJYA-8 port 11434) |
| Docker | `rig-backend` container. Bind mount: `/root/rig/scripts` → `/app/scripts` |
| DB | `docker exec rig-postgres psql -U rig -d rig -c "<sql>"` |

---

## Voice Clone — LOCKED. Do not change these settings.

- **Model:** Chatterbox TTS (installed on TRIJYA-8)
- **Reference audio:** `C:\Users\sshuser\rohit_ref_denoised.wav`
- **Generation settings:** `exaggeration=0.5, cfg_weight=0.65, temperature=0.85`
- **Post-processing (ffmpeg):** `atempo=0.85,loudnorm=I=-11:TP=-1:LRA=9` — nothing else, no echo, no compand
- **Text rules:** Write "Rig" not "RIG". Use `!` and `—` for energy. Spell "Gandhi" plainly.
- **Per-block exaggeration overrides:**
  - B2 signature: `0.55`
  - B3 lead headline: `0.60`
  - B4 headlines: `0.62`
  - B5 lead story: `0.60`
  - B6 stories 2–10: `0.58–0.61` (alternating)
  - B7 sign-off: `0.55`

---

## All Files

### On local machine (`C:\Users\Dell\Desktop\bradcast\`)
| File | Purpose |
|------|---------|
| `bradcast_script_engine.py` | Script engine (also deployed to Hetzner) |
| `bradcast_tts_runner.py` | TTS runner (also deployed to TRIJYA-8) |
| `bradcast_assemble.sh` | FFmpeg assembly (also on Hetzner) |
| `bradcast_run.sh` | Master orchestrator + cron script (also on Hetzner) |
| `fix_wavlist.py` | Fixes Windows backslash paths in wav_list.txt (also on Hetzner) |
| `rig_hero_theme.mp3` | Opening jingle (15s, from The_Meridian_Hour.mp3 first 15s) |
| `rig_bg_bed.mp3` | Background music bed (2m45s, from 15s–end of same file, pulled to -28 LUFS) |
| `rig_20260623_nomusic.mp3` | First test broadcast — no music, voice only |
| `rig_20260623_0200.mp3` | First test broadcast — with music mix |

### On Hetzner
| File | Location |
|------|----------|
| Script engine | `/root/rig/scripts/bradcast_script_engine.py` |
| Run orchestrator | `/root/bradcast/bradcast_run.sh` |
| FFmpeg assembler | `/root/bradcast/bradcast_assemble.sh` |
| Path fix utility | `/root/bradcast/fix_wavlist.py` |
| TTS runner (master copy) | `/root/bradcast/bradcast_tts_runner.py` |
| Hero theme | `/root/bradcast/rig_hero_theme.mp3` |
| BG bed | `/root/bradcast/rig_bg_bed.mp3` |
| Broadcast output | `/root/broadcasts/YYYY-MM-DD/HH00.mp3` |
| Logs | `/root/broadcasts/logs/cron.log` |

### On TRIJYA-8
| File | Location |
|------|----------|
| TTS runner | `C:\Users\sshuser\bradcast_tts_runner.py` |
| WAV segments | `C:\Users\sshuser\broadcast_wavs\<broadcast_id>\` |

---

## Pipeline Flow

```
[Hetzner - Docker]
bradcast_script_engine.py
  → fetches 80 articles from Postgres (last 4 hours, ASCII titles, no URLs)
  → LLM (qwen2.5:14b via Ollama) selects 10 stories, filters out entertainment/non-English
  → generates 7 blocks (B2→B7) as Template A BBC-style broadcast
  → outputs /app/scripts/bradcast/output/rig_YYYYMMDD_HHMM.json

[bradcast_run.sh orchestrates the rest]
  1. Run engine in Docker → JSON
  2. scp JSON to TRIJYA-8 /Users/sshuser/<id>.json
  3. ssh TRIJYA-8 → python bradcast_tts_runner.py → WAVs saved to broadcast_wavs/<id>/
  4. scp WAVs back to Hetzner using GLOB (no -r, Windows OpenSSH limitation)
  5. python fix_wavlist.py → converts Windows backslash paths to Linux paths
  6. bash bradcast_assemble.sh → FFmpeg mixes hero + speech + looped bg bed → MP3

[Cron on Hetzner]
  0 * * * * /root/bradcast/bradcast_run.sh >> /root/broadcasts/logs/cron.log 2>&1
```

---

## Broadcast Format (Template A)

| Block | Content | Target length |
|-------|---------|---------------|
| B2 | Station signature: "This is Rig World Brief — the X PM news. It is X:00 IST — X GMT — X EST — X JST. I am Rohit Gandhi." | ~20s |
| B3 | Lead headline — one cold declarative sentence | ~5s |
| B4 | "Also in this bulletin —" + 9 headlines + "Those stories — and more — after our lead report." | ~60s |
| B5 | Lead story full report (280–300 words at 150wpm = ~2 min) | ~2 min |
| B6 | Stories 2–10, each 230–260 words with transition phrase | ~1.5 min each |
| B7 | Sign-off: "That is the X:00 bulletin on Rig World Brief. I am Rohit Gandhi. Our next full bulletin is at X:00 IST. Stay with us." | ~15s |

**Story priority order:** India/politics → International → Economy → Society/Science → Sport

**Transition phrases between stories:**
- Domestic → International: "In international affairs —"
- International → Economy: "On the economic front —"
- Any → Sport: "And in sport —"
- Same category: "Turning now to —" / "Elsewhere in business —" / "Also —"

---

## Script Engine Details

- **Run:** `docker exec rig-backend python /app/scripts/bradcast_script_engine.py`
- **LLM:** `qwen2.5:14b` at `http://172.30.0.1:11435`, temperature=0.3
- **SQL filter:** last 4 hours, ASCII titles only, NOT LIKE 'http%', min 100 chars content, COALESCE(summary_executive, lead_text_translated, LEFT(full_text_translated, 1800))
- **Selection:** LLM picks 10 from 80 candidates, told to exclude WWE/entertainment/non-English/gossip
- **Word count enforcement:** Prompts include hard word caps. Retry logic if output < 180 words.
- **Output JSON structure:**
```json
{
  "broadcast_id": "rig_20260623_0200",
  "blocks": {
    "b2_signature": "...",
    "b3_lead_headline": "...",
    "b4_headlines": "...",
    "b5_lead_story": "...",
    "b6_stories": [{"story_num": 2, "body": "...", "transition": "..."}, ...],
    "b7_signoff": "..."
  }
}
```

---

## TTS Runner Details

- **Run on TRIJYA-8:** `python C:\Users\sshuser\bradcast_tts_runner.py <path_to_json>`
- **Output:** numbered WAVs in `C:\Users\sshuser\broadcast_wavs\<broadcast_id>\`
  - `02_signature.wav`, `03_lead_headline.wav`, `04_headlines.wav`, `05_lead_story.wav`
  - `07_story2.wav` through `15_story10.wav`
  - `99_signoff.wav`
  - `wav_list.txt` (ordered list — written with forward slashes)
- **Each WAV:** raw generation → `atempo=0.85,loudnorm=I=-11:TP=-1:LRA=9` → final WAV

---

## FFmpeg Assembly Details

- **Hero theme plays first** at full volume (15s)
- **Speech starts at t=15s**
- **BG bed** starts at t=15s, looped, at volume=0.07 (~-23dB relative), fades out 5s before end
- **Silences:** 0.3s between B2/B3/B4, 0.5s between stories
- **Final mix:** `loudnorm=I=-16:TP=-1.5:LRA=11`, 44100Hz stereo, 192k MP3
- **Known issue:** music version sounded bad to user. No-music version (speech only) is the reference.

---

## Known Issues / What To Work On Next

1. **Music mix is bad** — user said "horrible". Need to re-evaluate: too loud? wrong EQ? fix the bed levels or remove it entirely. The no-music version is the usable one right now.
2. **Broadcast duration is ~9 min** — target is 28–32 min. Current ~250w/story × 10 stories at 150wpm ≈ ~9 min speech. To reach 28 min need either longer stories (400–500w) or more stories.
3. **Story selection occasionally slips** — WWE wrestling, non-English titles, entertainment got through. The LLM exclusion prompt catches most but not all.
4. **scp path quirk** — TRIJYA-8 Windows OpenSSH doesn't support recursive `scp -r`. Must use glob. `fix_wavlist.py` converts backslash paths. Both are baked into `bradcast_run.sh`.

---

## Quick Commands

```bash
# Run the full pipeline manually (from local machine)
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "bash /root/bradcast/bradcast_run.sh"

# Run just the script engine
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "docker exec rig-backend python /app/scripts/bradcast_script_engine.py"

# Check cron logs
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "tail -50 /root/broadcasts/logs/cron.log"

# List broadcasts produced
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "find /root/broadcasts -name '*.mp3' | sort"

# SSH to TRIJYA-8 directly (from Hetzner)
sshpass -p "$TRIJYA_PASS" ssh -o StrictHostKeyChecking=no sshuser@$TRIJYA_IP

# Check if TTS is running on TRIJYA-8
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "sshpass -p "$TRIJYA_PASS" ssh -o StrictHostKeyChecking=no sshuser@$TRIJYA_IP 'tasklist | findstr python'"
```
