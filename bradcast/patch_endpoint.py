#!/usr/bin/env python3
"""Idempotent in-place patch: repoint bradcast engine from dead Ollama to live TabbyAPI.
Fails loud if the expected source is not found (no silent partial patch)."""
import re, sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "/root/rig/scripts/bradcast/bradcast_script_engine.py"
src = open(PATH, encoding="utf-8").read()

OLD_CONST = (
    'OLLAMA_URL   = os.getenv("OLLAMA_URL", "http://172.30.0.1:11435")\n'
    'OLLAMA_MODEL = os.getenv("BRADCAST_MODEL", "qwen2.5:14b")'
)
NEW_CONST = (
    'LLM_URL          = os.getenv("BRADCAST_LLM_URL", "http://172.30.0.1:5001")  # TabbyAPI primary (8 slots)\n'
    'LLM_FALLBACK_URL = os.getenv("BRADCAST_LLM_FALLBACK", "http://172.30.0.1:5000")  # TabbyAPI on TRIJYA-8 (2 slots)\n'
    'LLM_MODEL        = os.getenv("BRADCAST_MODEL", "Qwen3-14B-exl3-4bpw")'
)

OLD_FN = '''def call_llm(prompt, system="", max_tokens=1200):
    full = f"{system}\\n\\n{prompt}" if system else prompt
    r = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": full,
            "stream": False,
            "options": {"num_predict": max_tokens, "temperature": 0.3},
        },
        timeout=300,
    )
    r.raise_for_status()
    return r.json()["response"].strip()'''

NEW_FN = '''def _strip_think(text):
    # Qwen3 is a thinking model — never let reasoning reach the mic.
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"^\\s*</?think>\\s*", "", text)
    return text.strip()


def call_llm(prompt, system="", max_tokens=1200):
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt + " /no_think"})
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.3,
        "stream": False,
    }
    last_err = None
    for base in (LLM_URL, LLM_FALLBACK_URL):
        try:
            r = requests.post(f"{base}/v1/chat/completions", json=payload, timeout=300)
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            return _strip_think(text)
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"All LLM endpoints failed ({LLM_URL}, {LLM_FALLBACK_URL}): {last_err}")'''

if "TabbyAPI primary" in src and "def _strip_think" in src:
    print("[patch] already applied — no-op")
    sys.exit(0)

if OLD_CONST not in src:
    print("[patch] FATAL: constants block not found (code drifted). Aborting, no change.")
    sys.exit(2)
if OLD_FN not in src:
    print("[patch] FATAL: call_llm body not found (code drifted). Aborting, no change.")
    sys.exit(2)

src = src.replace(OLD_CONST, NEW_CONST).replace(OLD_FN, NEW_FN)
open(PATH, "w", encoding="utf-8").write(src)
print(f"[patch] OK -> {PATH}")
