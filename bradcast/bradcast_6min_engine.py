#!/usr/bin/env python3
"""
bradcast_6min_engine.py
Generates a 6-minute RIG World Brief script (3 stories).
Run: docker exec rig-backend python /app/scripts/bradcast/bradcast_6min_engine.py
"""

import json, os, re, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import psycopg2, requests

DB_DSN      = os.environ["DATABASE_URL_SYNC"]
OLLAMA_URL  = os.getenv("OLLAMA_URL", "http://172.30.0.1:11435")
OLLAMA_MODEL= os.getenv("BRADCAST_MODEL", "qwen2.5:14b")
OUTPUT_DIR  = Path("/app/scripts/bradcast/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
IST = timezone(timedelta(hours=5, minutes=30))

SELECT_SQL = """
SELECT id, title, topic_category, geo_primary, published_at,
    COALESCE(summary_executive, lead_text_translated, LEFT(full_text_translated, 1200)) AS content
FROM public.articles
WHERE published_at > NOW() - INTERVAL '4 hours'
    AND (full_text_translated IS NOT NULL OR lead_text_translated IS NOT NULL)
    AND title IS NOT NULL
    AND title ~ '^[[:ascii:]]+$'
    AND LENGTH(COALESCE(summary_executive, lead_text_translated, full_text_translated, '')) > 100
ORDER BY published_at DESC LIMIT 60
"""

def fetch_articles():
    conn = psycopg2.connect(DB_DSN)
    cur  = conn.cursor()
    cur.execute(SELECT_SQL)
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": str(r[0]), "title": r[1],
            "category": r[2] or "WORLD", "geo": r[3] or "",
            "published_at": r[4].isoformat() if r[4] else "",
            "content": re.sub(r'<[^>]+>', '', r[5] or "")
        }
        for r in rows
    ]

def call_llm(prompt, system="", max_tokens=1200):
    full = f"{system}\n\n{prompt}" if system else prompt
    r = requests.post(f"{OLLAMA_URL}/api/generate",
        json={"model": OLLAMA_MODEL, "prompt": full, "stream": False,
              "options": {"num_predict": max_tokens, "temperature": 0.3}},
        timeout=180)
    r.raise_for_status()
    return r.json()["response"].strip()

def select_stories(articles):
    catalog = "\n".join(
        f"{i+1}. [{a['category']}] [{a['geo']}] {a['title']}"
        for i, a in enumerate(articles[:50])
    )
    prompt = f"""You are selecting 3 stories for an international radio news broadcast.

EXCLUDE (do not select):
- Celebrity relationships, breakups, or personal drama
- Politician family weddings or personal events
- Sports celebrity gossip or fan reactions
- Sexually explicit content
- Entertainment industry drama

PREFER:
- International conflict, diplomacy, war
- Economics, markets, policy decisions with global impact
- Science, technology, health breakthroughs
- Crime, justice, corruption with public significance
- Political power shifts with real consequences

Rules:
- Exactly 3 stories
- All 3 must be hard news
- Maximum 1 story from India
- Prefer global over regional
- Return ONLY a JSON array of 3 numbers e.g. [4,17,32]

Stories:
{catalog}

Selected (JSON array only):"""

    raw = call_llm(prompt, max_tokens=30)
    match = re.search(r'\[[\d,\s]+\]', raw)
    if not match:
        return articles[:3]
    indices = json.loads(match.group())
    return [articles[i-1] for i in indices if 0 < i <= len(articles)][:3]

BROADCAST_SYSTEM = """You are writing for Rohit Gandhi, anchor of Rig World Brief — a crisp international radio broadcast.
Rules:
- Max 15 words per sentence. Short. Punchy. Then longer when building.
- Active voice only. Never passive.
- Numbers spoken out: "fourteen hundred" not "1,400"
- No "sources say", "according to", passive attribution
- No bullet points, headers, markdown
- Write for the ear — rhythm matters more than grammar
- Output valid JSON only. No explanation."""

def rewrite_story(article, next_title=None):
    next_hint = f'Tease the NEXT story without naming it directly: "{next_title}"' if next_title else "Tease something big is coming next."

    prompt = f"""Rewrite this news story as a 90-second radio broadcast segment for anchor Rohit Gandhi.
Use short punchy sentences. Build to the reveal. End with momentum.

Title: {article['title']}
Category: {article['category']}
Location: {article['geo']}
Content: {article['content'][:1000]}

Output this exact JSON:
{{
  "headline_line": "one punchy line under 18 words — conflict or consequence",
  "scene": "15-second open. Drop listener into the moment. Short sentences. Where, who, what.",
  "context": "20-second background. One fact that makes everything make sense. Build tension.",
  "turn": "25-second reveal. The detail that changes everything. Most punchy section.",
  "implication": "20-second forward look. What happens next. End with motion not summary.",
  "signpost": "8-second tease. {next_hint}"
}}"""

    raw = call_llm(prompt, system=BROADCAST_SYSTEM, max_tokens=700)
    try:
        match = re.search(r'\{{.*\}}', raw, re.DOTALL)
        return json.loads(match.group())
    except Exception:
        return {
            "headline_line": article['title'],
            "scene": article['content'][:200],
            "context": "", "turn": "", "implication": "",
            "signpost": "More ahead — stay with us."
        }

def generate_hook(top_story):
    prompt = f"""Write a 1-sentence cold open for news anchor Rohit Gandhi.
One shocking concrete detail. Not a question. Under 20 words. No attribution. Ends with a hard stop.
Story: {top_story['title']} — {top_story['content'][:400]}
Output the single sentence only:"""
    return call_llm(prompt, max_tokens=60)

def generate_headlines(stories):
    lines = "\n".join(f"- {s['title']} ({s['content'][:200]})" for s in stories)
    prompt = f"""Write 3 one-sentence headlines for a radio broadcast.
Each: under 15 words, active voice, punchy, ends with a period.
Format: one sentence per line, no numbering.
Stories:
{lines}
Output 3 lines only:"""
    raw = call_llm(prompt, max_tokens=120)
    return [l.strip() for l in raw.strip().split('\n') if l.strip()][:3]

def generate_close(stories):
    lines = "\n".join(f"- {s['title']}" for s in stories)
    prompt = f"""Write a 30-second broadcast sign-off for Rohit Gandhi on Rig World Brief.
Include: one-sentence recap of each story (3 total), then sign-off line "Don't just be informed — be ahead."
Active voice. Under 15 words per sentence. Natural spoken English.
Stories:
{lines}
Output the full sign-off text only (no JSON):"""
    return call_llm(prompt, max_tokens=200)

def main():
    now_ist = datetime.now(IST)
    now_utc = datetime.now(timezone.utc)
    now_est = datetime.now(timezone(timedelta(hours=-5)))

    print(f"[bradcast-6min] Starting at {now_ist.strftime('%Y-%m-%d %H:%M IST')}")

    articles = fetch_articles()
    print(f"[bradcast-6min] Fetched {len(articles)} articles")

    if len(articles) < 3:
        print("[bradcast-6min] Not enough articles. Exiting.")
        sys.exit(1)

    selected = select_stories(articles)
    print(f"[bradcast-6min] Selected {len(selected)} stories:")
    for s in selected:
        print(f"  - {s['title'][:70]}")

    hook = generate_hook(selected[0])
    print(f"[bradcast-6min] Hook: {hook}")

    headlines = generate_headlines(selected)

    stories = []
    for i, article in enumerate(selected):
        next_title = selected[i+1]['title'] if i+1 < len(selected) else None
        print(f"[bradcast-6min] Writing story {i+1}/3: {article['title'][:60]}")
        script = rewrite_story(article, next_title=next_title)
        stories.append({
            "article_id": article["id"],
            "category": article["category"],
            "geo": article["geo"],
            "original_title": article["title"],
            **script
        })

    close = generate_close(selected)

    broadcast = {
        "generated_at": now_ist.isoformat(),
        "broadcast_id": now_ist.strftime("rig6m_%Y%m%d_%H%M"),
        "format": "6min",
        "anchor": "Rohit Gandhi",
        "hook": hook,
        "time_ist": now_ist.strftime("%-I:%M %p IST"),
        "time_gmt": now_utc.strftime("%-I:%M %p GMT"),
        "time_est": now_est.strftime("%-I:%M %p EST"),
        "headlines": headlines,
        "stories": stories,
        "close": close,
    }

    out_path = OUTPUT_DIR / f"{broadcast['broadcast_id']}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(broadcast, f, indent=2, ensure_ascii=False)

    print(f"[bradcast-6min] Done -> {out_path}")

if __name__ == "__main__":
    main()
