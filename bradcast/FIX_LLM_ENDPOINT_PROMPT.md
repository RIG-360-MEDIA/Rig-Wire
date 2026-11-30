# Task: Fix Rig World Brief — LLM endpoint is dead (broadcast hasn't run in 3 days)

## Context
"Rig World Brief" is an automated hourly AI news broadcast. Pipeline: Hetzner Docker
script engine → Postgres articles → local LLM rewrites them as broadcast scripts → JSON
→ TRIJYA-8 Chatterbox TTS → FFmpeg MP3. Cron runs hourly on Hetzner.

## Diagnosis (already confirmed — do not re-investigate)
- `bradcast_script_engine.py` calls **Ollama** at `http://172.30.0.1:11435` (`qwen2.5:14b`)
  via Ollama's `/api/generate` API.
- That Ollama is **gone**. TRIJYA-8 has no `ollama.exe`; both Ollama tunnels (`:11434`,
  `:11435`) return empty. The RIG pool migrated to **TabbyAPI** (`LOCAL_LLM_ENABLED=0`).
- So every hourly cron run dies on the FIRST LLM call (`select_stories`), aborts at
  `[1/5]`, produces no JSON and no MP3. Last good output: 2026-06-23.
- DB supply is healthy (~1171 articles in the 4h window). Tunnels/processes are alive.

## What is live now
TabbyAPI, OpenAI-compatible, model `Qwen3-14B-exl3-4bpw`:
- `http://172.30.0.1:5001` — host <tabby-host> — 8 slots  ← USE THIS (primary)
- `http://172.30.0.1:5000` — TRIJYA-8 — 2 slots            ← fallback

## The fix (one file, bind-mounted, no rebuild)
File: `/root/rig/scripts/bradcast/bradcast_script_engine.py` (host) = `/app/scripts/...`
in `rig-backend`. Also keep the local copy `C:\Users\Dell\Desktop\bradcast\bradcast_script_engine.py` in sync.

1. Repoint the constants:
   - `OLLAMA_URL`  → `LLM_URL  = os.getenv("BRADCAST_LLM_URL", "http://172.30.0.1:5001")`
   - `OLLAMA_MODEL`→ `LLM_MODEL = os.getenv("BRADCAST_MODEL", "Qwen3-14B-exl3-4bpw")`

2. Rewrite `call_llm()` to use TabbyAPI **`POST /v1/chat/completions`** (OpenAI shape):
   ```python
   def call_llm(prompt, system="", max_tokens=1200):
       messages = []
       if system:
           messages.append({"role": "system", "content": system})
       # Qwen3 is a thinking model — suppress reasoning so it never reaches the mic
       messages.append({"role": "user", "content": prompt + " /no_think"})
       r = requests.post(
           f"{LLM_URL}/v1/chat/completions",
           json={"model": LLM_MODEL, "messages": messages,
                 "max_tokens": max_tokens, "temperature": 0.3, "stream": False},
           timeout=300)
       r.raise_for_status()
       text = r.json()["choices"][0]["message"]["content"].strip()
       # belt-and-suspenders: strip any residual <think>...</think>
       text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
       return text
   ```

3. CRITICAL: verify no `<think>` content survives in any block, especially the spoken
   blocks (b3, b5, b6 bodies). If Qwen3 ignores `/no_think`, also send
   `"chat_template_kwargs": {"enable_thinking": False}` in the JSON body.

## Verify before trusting cron
```bash
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP \
  "docker exec rig-backend python /app/scripts/bradcast/bradcast_script_engine.py"
# then inspect the newest JSON for: 10 stories, word counts in range, NO <think>, English-only
ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP \
  "ls -t /root/rig/scripts/bradcast/output/*.json | head -1 | xargs cat | head -c 4000"
```
Only after a clean JSON, optionally run the full pipeline:
`ssh -i ~/.ssh/rig_hetzner root@$HETZNER_IP "bash /root/bradcast/bradcast_run.sh"`

## Do NOT touch
Voice clone settings, `bradcast_tts_runner.py`, `bradcast_assemble.sh`, cron. The two
known follow-up issues (broadcast length ~9min vs 28-32min target; story-selection
leakage) live in the same prompts and can be folded in AFTER the engine produces JSON
again — separate step.
