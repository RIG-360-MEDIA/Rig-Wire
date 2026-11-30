#!/usr/bin/env python3
"""
bradcast_script_engine.py — Template A, Full 28-32 Min Edition
Generates a complete RIG World Brief bulletin from live DB articles.
Run: docker exec rig-backend python /app/scripts/bradcast/bradcast_script_engine.py
"""

import json, os, re, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import psycopg2, requests

DB_DSN       = os.environ["DATABASE_URL_SYNC"]
LLM_URL          = os.getenv("BRADCAST_LLM_URL", "http://172.30.0.1:5001")  # TabbyAPI primary (8 slots)
LLM_FALLBACK_URL = os.getenv("BRADCAST_LLM_FALLBACK", "http://172.30.0.1:5000")  # TabbyAPI on TRIJYA-8 (2 slots)
LLM_MODEL        = os.getenv("BRADCAST_MODEL", "Qwen3-14B-exl3-4bpw")
OUTPUT_DIR   = Path("/app/scripts/bradcast/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

IST = timezone(timedelta(hours=5,  minutes=30))
JST = timezone(timedelta(hours=9,  minutes=0))
EST = timezone(timedelta(hours=-5, minutes=0))
GMT = timezone.utc

STATION = "Rig World Brief"
ANCHOR  = "Rohit Gandhi"

# Priority: 1=India domestic, 2=international, 3=economy, 4=society/science, 5=sport
PRIORITY_MAP = {
    "politics": 1, "governance": 1, "policy": 1, "election": 1, "government": 1,
    "world": 2, "international": 2, "conflict": 2, "diplomacy": 2, "military": 2,
    "war": 2, "foreign": 2, "global": 2,
    "economy": 3, "business": 3, "market": 3, "finance": 3, "trade": 3,
    "industry": 3, "commerce": 3,
    "society": 4, "culture": 4, "science": 4, "health": 4, "technology": 4,
    "environment": 4, "education": 4, "crime": 4, "justice": 4,
    "sport": 5, "sports": 5, "cricket": 5, "football": 5,
}

TRANSITION_MAP = {
    (1, 1): "Turning now —",
    (1, 2): "In international affairs —",
    (1, 3): "On the economic front —",
    (1, 4): "In other developments —",
    (1, 5): "And in sport —",
    (2, 1): "Back home —",
    (2, 2): "Turning now to —",
    (2, 3): "On the economic front —",
    (2, 4): "In other news —",
    (2, 5): "And in sport —",
    (3, 1): "Back home —",
    (3, 2): "In international affairs —",
    (3, 3): "Elsewhere in business —",
    (3, 4): "In other news —",
    (3, 5): "And in sport —",
    (4, 1): "In politics —",
    (4, 2): "In international affairs —",
    (4, 3): "On the economic front —",
    (4, 4): "Also —",
    (4, 5): "And in sport —",
    (5, 5): "In other sport —",
}

SELECT_SQL = """
SELECT id, title, topic_category, geo_primary, published_at,
    COALESCE(summary_executive, lead_text_translated, LEFT(full_text_translated, 1800)) AS content
FROM public.articles
WHERE published_at > NOW() - INTERVAL '4 hours'
    AND (full_text_translated IS NOT NULL OR lead_text_translated IS NOT NULL)
    AND title IS NOT NULL
    AND title ~ '^[[:ascii:]]+$'
    AND title NOT LIKE 'http%'
    AND title NOT LIKE 'www.%'
    AND LENGTH(title) > 15
    AND LENGTH(COALESCE(summary_executive, lead_text_translated, full_text_translated, '')) > 100
ORDER BY published_at DESC
LIMIT 80
"""

BROADCAST_SYSTEM = """You are writing broadcast copy for Rohit Gandhi, anchor of Rig World Brief — a prestigious international radio news service.

Absolute rules:
- Active voice. Subject-verb-object. Every sentence.
- Maximum 15 words per sentence. Vary rhythm: short. Then longer to build. Then short again.
- Spell out numbers below ten. Numerals for 10 and above.
- Expand all acronyms on first mention.
- No jargon, no internal shorthand. Write for the ear.
- No "sources say", no passive attribution.
- No bullet points, no markdown, no headers.
- Output plain spoken English only."""


def fetch_articles():
    conn = psycopg2.connect(DB_DSN)
    cur  = conn.cursor()
    cur.execute(SELECT_SQL)
    rows = cur.fetchall()
    conn.close()
    return [{
        "id": str(r[0]),
        "title": r[1],
        "category": (r[2] or "GENERAL").upper(),
        "geo": r[3] or "",
        "published_at": r[4].isoformat() if r[4] else "",
        "content": re.sub(r'<[^>]+>', '', r[5] or ""),
    } for r in rows]


def category_priority(article):
    cat = article["category"].lower()
    geo = (article["geo"] or "").lower()
    for key, p in PRIORITY_MAP.items():
        if key in cat:
            if p == 1 and any(x in geo for x in ("india", "delhi", "mumbai", "bengal", "chennai", "hyderabad")):
                return 1
            return p
    return 3


def _strip_think(text):
    # Qwen3 is a thinking model — never let reasoning reach the mic.
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"^\s*</?think>\s*", "", text)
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
    raise RuntimeError(f"All LLM endpoints failed ({LLM_URL}, {LLM_FALLBACK_URL}): {last_err}")


def trim_to_words(text, max_words):
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip(",;") + "."


def select_stories(articles):
    catalog = "\n".join(
        f"{i+1}. [{a['category']}] [{a['geo']}] {a['title']}"
        for i, a in enumerate(articles[:60])
    )
    prompt = f"""Select exactly 10 stories for an international radio news bulletin — Rig World Brief.

EXCLUDE — hard stop, never select these:
- Any title that is not in English (Bahasa Indonesia, Malay, Croatian, French, German, etc.)
- Wrestling, WWE, entertainment industry news
- Celebrity relationships, breakups, personal drama
- Politician family weddings or personal events
- Sports celebrity gossip or fan reactions
- Sexually explicit content
- Listicles or opinion disguised as news

PREFER:
- International conflict, diplomacy, war, sanctions
- Political power shifts with real public consequences
- Economics, markets, policy with global impact
- Science, health, technology breakthroughs
- Crime, justice, major disasters, public safety

Rules:
- Exactly 10 stories — English titles only, hard news only
- Maximum 2 stories per category
- Prefer global over local
- Return ONLY a JSON array of 10 numbers e.g. [1,4,7,9,12,15,18,22,31,44]

Stories:
{catalog}

Selected (JSON array only):"""

    raw = call_llm(prompt, max_tokens=60)
    match = re.search(r'\[[\d,\s]+\]', raw)
    if not match:
        return articles[:10]
    indices = json.loads(match.group())
    selected = [articles[i - 1] for i in indices if 0 < i <= len(articles)][:10]
    selected.sort(key=category_priority)
    return selected


def generate_lead_headline(story):
    prompt = f"""Write one sentence for a news anchor to read cold on air.
No preamble. No "Our top story is". Just one declarative sentence. Active voice. Under 20 words. No acronyms.
A complete, intelligible statement that stands alone.

Story: {story['title']} — {story['content'][:400]}

Output the single sentence only:"""
    return call_llm(prompt, max_tokens=60)


def generate_other_headlines(stories):
    lines = "\n".join(
        f"{i+1}. {s['title']} — {s['content'][:120]}"
        for i, s in enumerate(stories)
    )
    prompt = f"""Write 9 short broadcast headlines — one sentence each, for stories 2 through 10.
Each headline: under 15 words, active voice, subject-verb-object, ends with a period.
Do not number them. Do not add any preamble. Output exactly 9 lines, one headline per line.

Stories:
{lines}

Output 9 lines only:"""
    raw = call_llm(prompt, max_tokens=350)
    return [l.strip() for l in raw.strip().split('\n') if l.strip()][:9]


def generate_lead_story(story):
    base_prompt = f"""Write the full lead story for Rohit Gandhi on Rig World Brief.

This is a 2-minute radio report. You must write EXACTLY 280-300 words — not less.
Use all the detail available. Expand every fact. Give full context. Do not summarise.
If the source is sparse, elaborate on the implications, the background, and what happens next.

Structure:
1. Two sentences re-establishing context (fresh language, not the headline).
2. Full body: who, what, where, when, why — each point deserves 2-3 sentences.
3. What happens next — at least 3 sentences on consequences and outlook.
4. Clean close.

Title: {story['title']}
Category: {story['category']}
Location: {story['geo']}
Content: {story['content'][:1800]}

Write 280-300 words. Count before outputting. Output spoken broadcast text only:"""
    raw = call_llm(base_prompt, system=BROADCAST_SYSTEM, max_tokens=700)
    result = trim_to_words(raw, 300)
    # Retry once if word count too low
    if len(result.split()) < 180:
        retry_prompt = base_prompt + f"\n\nPrevious attempt was only {len(result.split())} words. EXPAND significantly — fill 280-300 words by elaborating context, implications and background."
        raw = call_llm(retry_prompt, system=BROADCAST_SYSTEM, max_tokens=700)
        result = trim_to_words(raw, 300)
    return result


def generate_story(story, transition):
    base_prompt = f"""Write a full broadcast news report for Rohit Gandhi on Rig World Brief.

This is a 100-second radio report. You must write EXACTLY 230-260 words — not less.
Use all the detail available. Expand every fact. Give context and consequences.

Open with this exact transition phrase: "{transition}"
Then one introductory sentence in fresh language.
Then full body: who, what, where, when, why — 2-3 sentences per point.
What happens next — at least 2 sentences on outlook.
End cleanly.

Title: {story['title']}
Category: {story['category']}
Location: {story['geo']}
Content: {story['content'][:1500]}

Write 230-260 words. Count before outputting. Output spoken broadcast text only:"""
    raw = call_llm(base_prompt, system=BROADCAST_SYSTEM, max_tokens=600)
    result = trim_to_words(raw, 260)
    # Retry once if word count too low
    if len(result.split()) < 150:
        retry_prompt = base_prompt + f"\n\nPrevious attempt was only {len(result.split())} words. EXPAND — fill 230-260 words."
        raw = call_llm(retry_prompt, system=BROADCAST_SYSTEM, max_tokens=600)
        result = trim_to_words(raw, 260)
    return result


def generate_signoff(now_ist, next_ist):
    return (
        f"That is the {now_ist.strftime('%-I:%M')} bulletin on {STATION}. "
        f"I am {ANCHOR}. "
        f"Our next full bulletin is at {next_ist.strftime('%-I:00')} Indian Standard Time. "
        f"Stay with us."
    )


def main():
    now_ist  = datetime.now(IST)
    now_gmt  = datetime.now(GMT)
    now_est  = datetime.now(EST)
    now_jst  = datetime.now(JST)
    next_ist = now_ist.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)

    print(f"[engine] Starting — {now_ist.strftime('%Y-%m-%d %H:%M IST')}")

    articles = fetch_articles()
    print(f"[engine] Fetched {len(articles)} articles")
    if len(articles) < 5:
        print("[engine] Not enough articles. Exiting.")
        sys.exit(1)

    selected = select_stories(articles)
    print(f"[engine] Selected {len(selected)} stories:")
    for i, s in enumerate(selected):
        print(f"  {i+1}. [{s['category']}] {s['title'][:65]}")

    # Block 2 — station signature (pre-written, not LLM)
    b2 = (
        f"This is {STATION} — the {now_ist.strftime('%-I %p')} news. "
        f"It is {now_ist.strftime('%-I:%M')} Indian Standard Time — "
        f"{now_gmt.strftime('%-I:%M')} Greenwich Mean Time — "
        f"{now_est.strftime('%-I:%M')} Eastern in New York — "
        f"and {now_jst.strftime('%-I:%M')} in Tokyo. "
        f"I am {ANCHOR}. "
        f"Here is the headline at this hour."
    )
    print("[engine] Block 2 done")

    # Block 3 — lead headline
    b3 = generate_lead_headline(selected[0])
    print(f"[engine] Block 3: {b3[:70]}")

    # Block 4 — headlines 2-10
    other_headlines = generate_other_headlines(selected[1:])
    b4 = (
        "Also in this bulletin — "
        + " ".join(other_headlines)
        + " Those stories — and more — after our lead report."
    )
    print(f"[engine] Block 4: {len(other_headlines)} headlines")

    # Block 5 — lead story
    print("[engine] Block 5: writing lead story...")
    b5 = generate_lead_story(selected[0])
    print(f"[engine] Block 5: {len(b5.split())} words")

    # Block 6 — stories 2-10
    b6_stories = []
    for i in range(1, len(selected)):
        prev_p = category_priority(selected[i - 1])
        curr_p = category_priority(selected[i])
        geo    = (selected[i]["geo"] or "").split(",")[0].strip()
        transition = TRANSITION_MAP.get(
            (prev_p, curr_p),
            f"From {geo} —" if geo else "Turning now to —"
        )
        print(f"[engine] Block 6 story {i+1}: {selected[i]['title'][:55]}")
        body = generate_story(selected[i], transition)
        b6_stories.append({
            "story_num": i + 1,
            "original_title": selected[i]["title"],
            "category": selected[i]["category"],
            "geo": selected[i]["geo"],
            "transition": transition,
            "body": body,
            "word_count": len(body.split()),
        })

    # Block 7 — sign-off
    b7 = generate_signoff(now_ist, next_ist)
    print(f"[engine] Block 7: {b7[:60]}")

    broadcast = {
        "generated_at": now_ist.isoformat(),
        "broadcast_id": now_ist.strftime("rig_%Y%m%d_%H%M"),
        "template": "A",
        "anchor": ANCHOR,
        "station": STATION,
        "times": {
            "ist": now_ist.strftime("%-I:%M %p IST"),
            "gmt": now_gmt.strftime("%-I:%M %p GMT"),
            "est": now_est.strftime("%-I:%M %p EST"),
            "jst": now_jst.strftime("%-I:%M %p JST"),
            "next_ist": next_ist.strftime("%-I:00 %p IST"),
        },
        "blocks": {
            "b2_signature": b2,
            "b3_lead_headline": b3,
            "b4_headlines": b4,
            "b5_lead_story": b5,
            "b6_stories": b6_stories,
            "b7_signoff": b7,
        },
    }

    out_path = OUTPUT_DIR / f"{broadcast['broadcast_id']}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(broadcast, f, indent=2, ensure_ascii=False)
    print(f"[engine] Done -> {out_path}")
    return str(out_path)


if __name__ == "__main__":
    main()
