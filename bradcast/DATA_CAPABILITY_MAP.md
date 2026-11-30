# RIG Surveillance — Data Capability Map
**Generated:** 2026-06-22  
**Scope:** Complete data ecosystem across RIG Surveillance, World Monitor, OSINT/Dossier, and Bradcast layers.

---

## Table of Contents
1. [What Data Do We Have — Master Inventory](#1-what-data-do-we-have)
2. [What Data Do We Collect](#2-what-data-do-we-collect)
3. [Scraper-by-Scraper Breakdown](#3-scraper-by-scraper-breakdown)
4. [Derived & Generated Intelligence](#4-derived--generated-intelligence)
5. [Content Type Capability Matrix](#5-content-type-capability-matrix)
6. [Metadata Inventory](#6-metadata-inventory)
7. [Intelligence Capabilities](#7-intelligence-capabilities)
8. [Data Flow Maps](#8-data-flow-maps)
9. [Master Catalog](#9-master-catalog)

---

## 1. What Data Do We Have

### 1.1 Primary Database
**Engine:** PostgreSQL 15 + pgvector extension  
**Image:** `ankane/pgvector:latest`  
**Location:** Docker container `rig-postgres`, volume `rig-postgres-data`  
**Connection:** `postgresql://USER:PASSWORD@rig-postgres:5432/rig`  
**Total tables:** 154 (public schema + auth + analytics + rigwire schemas)

---

### 1.2 Complete Table Inventory

#### CORE ARTICLE TABLES

---

**`articles`** *(primary news corpus)*
- **Purpose:** Central repository for every news article ingested by the system
- **Source:** RSS feeds, direct HTML scraping, FreshRSS
- **Update frequency:** Continuous — RSS every 15 min, Direct RSS every 30 min
- **Record count:** Primary table (row count not surfaced separately; article_links has 16.4M rows against it)
- **Key fields:** See §1.3 for full column breakdown
- **Relationships:** Referenced by all `article_*` satellite tables, `generated_articles`, `briefs`, `entity_dictionary` (via entity mentions)

---

**`article_claims`**
- **Purpose:** Factual claims extracted from each article by NLP
- **Source:** Derived from `articles` via Groq LLM extraction
- **Update frequency:** Async after article ingestion
- **Key fields:** `article_id`, `claim_text`, `subject_entity_id` (→ entity_dictionary), `claim_type`, `is_verified`, created_at
- **Relationships:** FK → articles, FK → entity_dictionary (subject_entity_id)

---

**`article_contradictions`**
- **Purpose:** Detected contradictions between claims across different articles/sources
- **Source:** Cross-article claim comparison (NLP pipeline)
- **Key fields:** `entity_id` (→ entity_dictionary), `article_a_id`, `article_b_id`, contradiction fields
- **Relationships:** FK → entity_dictionary, FK → articles

---

**`article_districts`**
- **Purpose:** Maps articles to Indian administrative districts
- **Source:** NLP geo-extraction + district lookup
- **Key fields:** `article_id`, `district_id`, `is_primary`
- **Index:** `article_districts_primary_idx` on (district_id, is_primary WHERE is_primary=true)
- **Relationships:** FK → articles, FK → districts

---

**`article_entity_mentions`** *(1,439,680 rows)*
- **Purpose:** Every named entity mentioned in every article, with role and confidence
- **Source:** NLP entity extraction pipeline
- **Key fields:** `article_id`, `entity_id`, `role`, `confidence`, `country`, mention metadata
- **Relationships:** FK → articles, FK → entity_dictionary

---

**`article_events`**
- **Purpose:** Structured events extracted from article content
- **Source:** Event extraction NLP
- **Key fields:** event type, date, participants, article reference

---

**`article_links`** *(16,363,799 rows — largest table)*
- **Purpose:** Every outbound hyperlink found in scraped article bodies
- **Source:** HTML parsing during article ingestion
- **Key fields:** `article_id`, `target_url`, `anchor_text`, link metadata
- **Note:** 16.4M rows reveals deep web-graph coverage

---

**`article_locations`**
- **Purpose:** Geographic locations mentioned in articles (city/region level, more granular than districts)
- **Source:** NLP geo-tagger
- **Key fields:** `article_id`, location name, coordinates, admin level

---

**`article_media`** *(5,175,560 rows)*
- **Purpose:** All media assets (images, videos, thumbnails) attached to articles
- **Source:** HTML parsing, OG tag extraction, SearXNG thumbnail fallback
- **Key fields:** `article_id`, `url`, `media_type`, dimensions, alt text

---

**`article_numbers`**
- **Purpose:** Numeric figures extracted from article text (statistics, money, counts)
- **Source:** NLP number extraction
- **Key fields:** `article_id`, `value`, `unit`, `context`, `position` (character offset)

---

**`article_quotes`**
- **Purpose:** Attributed direct quotes extracted from articles
- **Source:** NLP quote extraction pipeline
- **Key fields:** `article_id`, `speaker_name`, `speaker_entity_id` (→ entity_dictionary), `quote_text`, `char_offset_start`, `char_offset_end`
- **Relationships:** FK → articles, FK → entity_dictionary

---

**`article_stances`**
- **Purpose:** Stance of named actors toward topics/issues within articles
- **Source:** NLP stance classifier
- **Key fields:** `article_id`, `actor_entity_id`, stance label, target topic
- **Relationships:** FK → articles, FK → entity_dictionary (actor_entity_id)

---

**`article_tweets`**
- **Purpose:** Twitter/X posts embedded in or referenced by articles
- **Source:** Social embed detection in article HTML

---

**`generated_articles`**
- **Purpose:** LLM-generated editorial variants of scraped articles (rewritten, enriched)
- **Source:** Generated by Groq/Cerebras LLM pipeline
- **Key fields:** `article_id` (PK, FK → articles), `gen_status` (pending/published/fallback/error), `gen_image_url` (Wikimedia Commons licensed fallback image)
- **Note:** gen_image_url used when scraped thumbnail is missing/reused/placeholder

---

#### ENTITY INTELLIGENCE TABLES

---

**`entity_dictionary`**
- **Purpose:** Canonical registry of all named entities (people, organisations, places, parties, bills)
- **Source:** NLP extraction + manual curation + dict_reload_task periodic refresh
- **Key fields:** `id` (UUID), `canonical_name`, `entity_type`, `aliases` (text[]), `state`, `party`, `metadata` (jsonb), `country` (char(2)), `source`, `redirected_to` (deprecated entity pointer)
- **Indexes:** Trigram GIN on canonical_name for fuzzy lookup; unique on canonical_name; type+country composite
- **Relationships:** Referenced by article_claims, article_contradictions, article_quotes, article_stances, article_entity_mentions, journalist_profiles

---

**`entity_aliases`**
- **Purpose:** Alternative names and spelling variants for entities
- **Source:** Manual + NLP discovery
- **Relationships:** FK → entity_dictionary

---

**`entity_dict_meta`**
- **Purpose:** Metadata about the entity dictionary (build stats, last reload, version)

---

**`entity_lookup`**
- **Purpose:** Fast entity name → UUID lookup table (denormalised for query speed)
- **Source:** Maintained by dict_reload_task

---

**`entity_match_index`**
- **Purpose:** Pre-computed entity match candidates for fuzzy deduplication
- **Source:** Background entity matching pipeline

---

**`entity_mention_daily`**
- **Purpose:** Aggregated daily count of how many articles mention each entity
- **Source:** Daily aggregation job over article_entity_mentions
- **Key fields:** `entity_id`, `mention_date`, `article_count`, `source_count`
- **Intelligence use:** Entity trending, prominence tracking

---

#### GEOGRAPHIC / ADMINISTRATIVE TABLES

---

**`districts`**
- **Purpose:** Canonical Indian district registry (all ~775 districts)
- **Source:** Static administrative data, seeded at migration
- **Key fields:** `id` (text, e.g. "IN-AP-001"), district name, state_code, lat/lon

---

**`assembly_constituencies`**
- **Purpose:** India's Vidhan Sabha assembly constituencies
- **Source:** Election Commission data
- **Key fields:** constituency number, name, state, unique constraint on (state, number)
- **Intelligence use:** Electoral monitoring, political geography

---

**`district_geo_backfill_cursor`**
- **Purpose:** Tracks progress of background geo-backfill job over historical articles

---

#### NEWSPAPER / PRINT MEDIA TABLES

---

**`newspaper_sources`**
- **Purpose:** Configuration for physical newspaper sources (publication names, language, edition geography)
- **Source:** Manual setup

---

**`newspaper_editions`**
- **Purpose:** Each daily edition of a tracked newspaper
- **Key fields:** `newspaper_source_id`, `edition_date`, edition metadata

---

**`newspaper_clippings`**
- **Purpose:** Individual article clippings extracted from scanned newspaper pages via OCR
- **Source:** Newspaper layout pipeline (Vision AI + OCR)
- **Key fields:** `id`, `edition_date`, `page_number`, `headline`, `headline_translated`, `article_text`, `article_text_translated`, `bbox_left/right/top/bottom` (bounding box coordinates), `clipping_image_b64` (base64 image of the clip)
- **Intelligence:** Print media monitoring, non-digital source coverage

---

**`clippings`** *(richer version with NLP applied)*
- **Purpose:** Processed version of newspaper_clippings with full NLP metadata applied
- **Key fields:** `id`, `newspaper_source_id`, `headline`, `body_text`, `section`, `language`, `subheadline`, `byline`, `vision_text` (unverified Vision retelling), `text_source` (ocr=grounded OCR body / vision=unverified / none=unanchored), `detected_language`, `clip_source`
- **NLP satellite tables:** clipping_claims, clipping_events, clipping_locations, clipping_numbers, clipping_quotes, clipping_stances (mirror of article_* structure)

---

#### STRUCTURED DATA / SIGNAL TABLES

---

**`acled_events`**
- **Purpose:** Armed conflict and political violence events from ACLED dataset
- **Source:** ACLED API (acled_sink_task.py, requires ACLED_ACCESS_TOKEN)
- **Status:** 0 live rows — collector exists but data not yet populated in prod
- **Key fields:** `event_id` (ACLED native ID), `event_date`, `event_type`, `sub_event_type`, `actor1`, `actor2`, `location`, `district_id` (→ districts), `state_code`, `fatalities` (integer ≥ 0), `raw` (jsonb full ACLED payload), `inserted_at`
- **Intelligence use:** Conflict monitoring, security analysis, Telangana-specific event tracking

---

**`mandi_prices`**
- **Purpose:** Agricultural commodity prices from Indian mandis (wholesale markets)
- **Source:** Agmarknet API (mandi_agmarknet_task.py)
- **Status:** 0 live rows — collector exists, data not yet populated
- **Key fields:** `id`, `market`, `district_id` (→ districts), `commodity`, `price` (decimal), `recorded_at` (date), `inserted_at`
- **Indexes:** commodity+date DESC, district+date DESC; unique on (market, commodity, recorded_at)
- **Intelligence use:** Food price inflation monitoring, commodity tracking by district

---

**`air_quality_readings`**
- **Purpose:** Air quality index (AQI) readings from CPCB monitoring stations
- **Source:** CPCB (Central Pollution Control Board) API via cpcb_aqi_task.py
- **Status:** 0 live rows
- **Key fields:** `id`, station, `pm25`, `pm10`, `aqi`, `district_id`, `recorded_at`
- **Intelligence use:** Pollution monitoring, health risk alerts

---

**`power_grid_status`**
- **Purpose:** Telangana electricity grid demand/supply/deficit metrics
- **Source:** TGSPDCL API (tgspdcl_power_task.py)
- **Status:** 0 live rows
- **Key fields:** `id`, `district_id`, `state_code`, `demand_mw`, `supply_mw`, `deficit_mw`, `feeder_status`, `notes`, `recorded_at`, `inserted_at`
- **Intelligence use:** Power shortage alerts, infrastructure monitoring

---

**`welfare_coverage`**
- **Purpose:** Coverage data for government welfare schemes by district
- **Source:** welfare_coverage_task.py
- **Status:** 0 live rows
- **Intelligence use:** Policy implementation tracking, welfare gap detection

---

#### BROADCAST / NEWSROOM TABLES

---

**`newsroom_channels`**
- **Purpose:** Tracked YouTube news channels (TV newsrooms)
- **Key fields:** `id`, `yt_channel_id`, channel name, metadata

---

**`newsroom_broadcasts`**
- **Purpose:** Individual YouTube broadcast videos from tracked news channels
- **Key fields:** `id`, `channel_id`, `yt_video_id`, `title`, `started_at`, `is_live`, `duration_sec`, `created_at`
- **Indexes:** channel+started_at DESC; is_live+started_at (partial, WHERE is_live=true); unique on (channel_id, yt_video_id)

---

**`newsroom_breaking_segments`**
- **Purpose:** Breaking news segments extracted from broadcast transcripts

---

#### AI / BRIEFING TABLES

---

**`briefs`**
- **Purpose:** Daily AI-generated intelligence briefings per user
- **Source:** Brief generation pipeline (brief_task.py), runs daily
- **Key fields:** `id`, `user_id`, `content` (full brief text), `brief_date`, `generated_at`, `articles_used` (array of article IDs), `brief_type`, `evidence` (jsonb with `{govt_docs[], social_posts[], newspaper_clippings[], video_clips[]}`)
- **Relationships:** FK → users; evidence references article/clipping/video IDs

---

**`brief_quality_scores`**
- **Purpose:** Quality evaluation scores for each generated brief
- **Key fields:** `id`, `user_id`, `brief_date`, quality metrics
- **Unique:** one score per user per date

---

**`generated_articles`** *(see above)*

---

#### ANALYST / OSINT TABLES

---

**`analyst_sessions`**
- **Purpose:** AI analyst chat sessions (users querying the intelligence layer)
- **Key fields:** `id`, `room`, `user_id`, `updated_at`

---

**`analyst_turns`**
- **Purpose:** Individual messages within analyst sessions
- **Key fields:** `id`, `room`, `session_id`, turn content, role (user/assistant)

---

**`impersonation_sessions`**
- **Purpose:** OSINT dossier impersonation sessions (analyst role-plays as a persona to probe entities)
- **Key fields:** `id`, `user_id`, persona metadata, target entity

---

**`impersonation_actions`**
- **Purpose:** Individual actions taken within impersonation sessions

---

**`journalist_profiles`**
- **Purpose:** Profiles of journalists covering specific beats
- **Source:** enrich_journalist.py backfill task (runs every 6h on HTML sources)
- **Status:** 0 live rows — enrichment exists, not yet populated
- **Key fields:** `id`, journalist name, outlets, beats, country, entity linkage

---

#### STORY CLUSTERING / EVENT INTELLIGENCE TABLES

---

**`event_clusters_archive`**
- **Purpose:** Archived clusters of articles grouped around the same news event
- **Source:** Story clustering pipeline (story_clustering/pipeline.py)
- **Key fields:** cluster_id, member article IDs, importance score, date range

---

**`event_dissent`**
- **Purpose:** Dissenting coverage within an event cluster (articles that contradict the cluster narrative)
- **Source:** Derived from story clustering + contradiction detection

---

#### COVERAGE ANALYSIS TABLES

---

**`coverage_gaps_daily`**
- **Purpose:** Topics/regions that went un-covered on a given day
- **Source:** coverage_summary_task.py (periodic)
- **Intelligence use:** Blind spot detection, editorial gap identification

---

**`coverage_panel_summaries`**
- **Purpose:** Summarised coverage panels for dashboard display

---

#### INFRASTRUCTURE / QUEUE TABLES

---

**`sources`**
- **Purpose:** Configuration table for every news source the system tracks
- **Key fields:** `id`, `name`, `domain`, `rss_url`, `source_type` (rss/html/youtube/newspaper), `source_tier` (1=premium/2=standard), `language` (default 'en'), `geo_states` (text[], regional tags), `topics` (text[]), `country` (2-char ISO, e.g. IN/US/GB), `political_lean`
- **Indexes:** active sources by type; unique on domain
- **Note:** country field used for country-grouping queries; geo_states for region/state tags

---

**`celery_taskmeta`**, **`celery_tasksetmeta`**  
**`kombu_message`**, **`kombu_queue`**  
- **Purpose:** Celery task queue broker tables (PostgreSQL-backed, no Redis required for the main pipeline)

---

**`mc_host_metrics`**
- **Purpose:** Host-level metrics for monitoring (memory, CPU, network)

---

### 1.3 Complete `articles` Table Schema

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| id | uuid | NOT NULL | Primary key |
| url_hash | text | NOT NULL | SHA-256 of URL for deduplication (unique index) |
| title | text | NOT NULL | Article headline |
| lead_text_original | text | nullable | First paragraph in original language |
| lead_text_translated | text | nullable | Lead paragraph translated to English |
| full_text_scraped | text | nullable | Full article body (raw HTML stripped) |
| full_text_translated | text | nullable | Full body translated to English |
| language_detected | varchar | nullable | ISO 639-1 language code (e.g. 'en', 'hi', 'te') |
| language_iso | text | nullable | Normalised ISO language code |
| published_at | timestamptz | nullable | Author-stated publication date/time |
| collected_at | timestamptz | NOT NULL | Timestamp when system first ingested |
| updated_at | timestamptz | nullable | Last field update |
| nlp_processed | timestamptz | nullable | When NLP pipeline completed |
| nlp_claimed_at | timestamptz | nullable | When NLP worker claimed this article |
| nlp_confidence | text | nullable | NLP pipeline confidence label |
| embedded_at | timestamptz | nullable | When LaBSE embedding was generated |
| embedding_model | text | nullable | Model ID (e.g. sentence-transformers/LaBSE) |
| embedding_revision | text | nullable | HuggingFace commit hash of embedding model |
| labse_embedding | vector | nullable | LaBSE semantic embedding vector (pgvector) |
| topic_category | text | nullable | Primary topic bucket (legacy classifier) |
| topic_category_v2 | text | nullable | Richer 25-bucket topic (post-2026-05-30 classifier) |
| topic_category_orig | text | nullable | Original topic string before normalisation |
| geo_primary | text | nullable | Primary geography of the story |
| geo_secondary | text | nullable | Secondary geography |
| article_type | text | nullable | 'news' / 'opinion' / 'analysis' / 'listicle' / 'horoscope' / 'recipe' / 'live_blog' / 'photo_essay' |
| article_type_orig | text | nullable | Raw article type before normalisation |
| body_quality | text | nullable | 'high' / 'medium' / 'low' / 'unknown' — Unicode-aware junk score |
| word_count | integer | nullable | Word count of full article body |
| reading_minutes | smallint | nullable | Estimated reading time |
| primary_subject | text | nullable | Primary subject matter label |
| register_style | text | nullable | Writing style register |
| register_emotion | text | nullable | Emotional register of article |
| register_is_breaking | boolean | nullable | Whether classified as breaking news |
| narrative_frame | text | nullable | Groq-tagged framing label — used by Source Comparator |
| byline | text | nullable | Author byline extracted from HTML |
| thumbnail_url | text | nullable | Primary image URL (OG:image or extracted) |
| entities_extracted | jsonb | nullable | Raw entity extraction output |
| thread_id | uuid | nullable | Story thread / event cluster this article belongs to |
| claims_extracted | boolean | NOT NULL | Whether claim extraction has run |
| quotes_extracted | boolean | NOT NULL | Whether quote extraction has run |
| extract_failed | boolean | nullable | Whether body extraction failed |
| summary_preview | text | nullable | Short preview summary |
| summary_snippet | text | nullable | Snippet-length summary |
| summary_executive | text | nullable | Executive summary (used by Bradcast) |
| fts | tsvector | nullable | Full-text search vector (title=A weight, lead_text=B weight) — BM25 hybrid retrieval |
| source_id | uuid | nullable | FK → sources table |
| is_duplicate | boolean | nullable | Whether identified as duplicate |
| duplicate_of | uuid | nullable | FK → articles (canonical original) |
| content_type | text | nullable | Content type classification |

---

### 1.4 World Monitor Redis Cache
**Container:** `rig-wm-redis` (Redis 7, 256MB LRU)  
**REST Layer:** `rig-wm-redis-rest` (Upstash-compatible REST API)  
**Purpose:** Real-time cache for World Monitor dashboard signals  
**Update frequency:** Every `SEEDER_INTERVAL_SEC` (default 3600s) via seeder container  
**Data stored:** AIS vessel positions, financial quotes, energy prices, economic indicators, conflict events, wildfire data, aviation data — all cached as JSON in Redis keys

---

### 1.5 FreshRSS Feed Database
**Container:** `rig-freshrss`  
**Purpose:** RSS feed aggregator — subscribes to all configured RSS feeds, polls every 15 minutes, serves unified GReader API to the backend  
**Data stored:** Feed items (title, URL, pub date, content snippets), feed metadata, subscription list

---

## 2. What Data Do We Collect

### 2.1 News Articles
- **What:** Full text, headlines, images, publication dates, author bylines, outbound links from thousands of news sources
- **Where from:** RSS feeds subscribed in FreshRSS + direct HTML scraping of sources that reject RSS subscription
- **Frequency:** Continuous — RSS every 15 min; Direct RSS every 30 min
- **Raw or processed:** Ingested raw, NLP-processed asynchronously
- **Historical vs real-time:** Both — live articles stream continuously; no historical bulk backfill described

### 2.2 Government Documents (India)
- **What:** PDFs, circulars, notifications, bills, gazette notifications, budget documents, policy orders
- **Sources:**
  - Gazette of India (egazette.gov.in)
  - Ministry of Finance (finmin.nic.in) — notifications & circulars
  - Parliament of India (parliament.sansad.in / sansad.in) — bills, summaries
  - PRS Legislative Research (billtrack page) — structured bill summaries
  - Telangana state government portals
  - IP Permits (IP permit notifications)
  - Opposition party press releases (opposition_pr.py)
- **Frequency:** Every 2–30 days (configurable `since_days` per source; budget/policy sources bumped to 30 days)
- **Raw or processed:** Raw PDFs → link extraction → downstream content scraper → text → NLP
- **Note:** `documents` queue exists in Celery routing but has no worker consumer in prod — tasks queue but never execute. Known gap per docs/qa/sources-why-broken.md.

### 2.3 International Institutional Publications
- **What:** Reports, research, country assessments, policy filings
- **Sources:**
  - World Bank India research papers (wb_india_report)
  - Asian Development Bank India reports (adb_india_report)
  - IMF Article IV / Country Reports (imf_country_report)
  - UN India publications (un_india_publication)
  - ILO India publications (ilo_india_publication)
  - WTO India filings (wto_india_filing)
  - BIS Annual Reports (bis_publication)
- **Frequency:** Every 2 days (since_days=2 default)
- **Scope:** India-relevant publications (geo filtering happens downstream in relevance scorer, not at discovery)

### 2.4 Newspaper Scans (Print Media)
- **What:** Physical newspaper page scans → OCR → clippings
- **Sources:** Configured newspaper sources (newspaper_sources table)
- **Processing:** Vision AI layout segmentation + OCR + text cleaning + normalisation
- **Output:** Individual article clippings with bounding box coordinates, base64 images, text, translations
- **Languages:** Multi-lingual (detected via language detection)

### 2.5 YouTube Broadcasts (TV News)
- **What:** YouTube video metadata, transcripts, entity mentions from television news broadcasts
- **Sources:** `newsroom_channels` table — tracked TV news YouTube channels
- **Pipeline stages:** discovery.py → extraction.py → embedding → metrics.py → pipeline.py
- **Data extracted:** video title, duration, started_at, is_live, yt_video_id, transcript segments, entity mentions, breaking segment detection
- **Frequency:** Continuous (youtube queue, concurrency=1)
- **Output:** newsroom_broadcasts, newsroom_breaking_segments, LaBSE embeddings

### 2.6 Agricultural Commodity Prices
- **What:** Wholesale prices at mandis (agricultural markets) across India
- **Source:** Agmarknet API (Ministry of Agriculture)
- **Fields:** market name, commodity, price, district, recorded date
- **Frequency:** Periodic (mandi_agmarknet_task)
- **Status:** Collector built, not yet populating prod

### 2.7 Air Quality (AQI)
- **What:** Particulate matter (PM2.5, PM10) and AQI readings from CPCB stations
- **Source:** CPCB (Central Pollution Control Board)
- **Frequency:** Periodic (cpcb_aqi_task)
- **Status:** Collector built, not yet populating prod

### 2.8 Weather Data
- **What:** Weather observations and forecasts
- **Source:** IMD (India Meteorological Department)
- **Frequency:** Periodic (imd_weather_task)

### 2.9 Power Grid Status
- **What:** Electricity demand, supply, deficit, and feeder status by district
- **Source:** TGSPDCL (Telangana Southern Power Distribution Company)
- **Frequency:** Periodic (tgspdcl_power_task)
- **Scope:** Telangana state initially

### 2.10 Welfare Scheme Coverage
- **What:** District-level coverage statistics for government welfare schemes
- **Source:** Government APIs (welfare_coverage_task)
- **Frequency:** Periodic

### 2.11 Conflict Events (ACLED)
- **What:** Armed conflict events, political violence, protests with location, actors, fatalities
- **Source:** ACLED API (acled_sink_task)
- **Fields:** event_id, event_date, event_type, sub_event_type, actor1, actor2, location, district, fatalities, full raw jsonb
- **Scope:** Telangana-specific via ACLED_ACCESS_TOKEN query
- **Status:** Collector built, 0 rows in prod

### 2.12 Real-Time World Signals (World Monitor)
- **What:** Live global intelligence signals cached in Redis
- **Sources and data types:**
  - **AISStream** — maritime vessel AIS positions (ship_name, MMSI, lat/lon, speed, course, vessel_type)
  - **Finnhub** — financial market quotes (equities, forex, commodities)
  - **EIA** — US energy prices and production data
  - **FRED** — US Federal Reserve economic indicators (GDP, inflation, unemployment)
  - **ACLED** — global conflict event stream
  - **NASA FIRMS** — active wildfire hotspot coordinates
  - **Cloudflare** — internet traffic and DDoS metrics
  - **AviationStack** — real-time flight positions and status
- **Frequency:** Seeder loop every 3600s (configurable via SEEDER_INTERVAL_SEC)
- **Storage:** Redis (LRU, 256MB) — not persisted to Postgres

---

## 3. Scraper-by-Scraper Breakdown

### 3.1 RSS Collector (`tasks.collect_rss`)
- **Target source:** All sources in `sources` table with active RSS subscriptions via FreshRSS
- **Mechanism:** FreshRSS GReader API (rig-freshrss container, port 8081)
- **Pages/endpoints:** `/api/greader.php` unified feed endpoint
- **Data extracted:**
  - Article URL
  - Title (as published in feed)
  - Published date
  - Lead text / summary from feed
  - Source identity (matched to sources table by domain)
- **Fields captured:** url_hash, title, lead_text_original, published_at, source_id, collected_at
- **Frequency:** Every 15 min (FreshRSS CRON_MIN=*/15); backend polls FreshRSS continuously
- **Retry:** max_retries=3, countdown=60s
- **Output:** Inserted into `articles` table; body extraction queued for HTML collector

---

### 3.2 Direct RSS Collector (`tasks.collect_rss_direct`)
- **Target source:** Sources in DB whose rss_url is NOT in FreshRSS subscription list
- **Mechanism:** Browser-grade HTTP headers + TieredFetcher body extraction
- **Why it exists:** FreshRSS refuses some feeds (anti-bot protection, non-standard RSS); direct fetch bypasses this
- **Data extracted:** Same as RSS Collector, plus attempts full body extraction in same pass
- **Auto-disable:** Sources disabled after 10 consecutive failures
- **Frequency:** Every 30 min
- **Retry:** max_retries=2
- **Output:** `articles` table

---

### 3.3 HTML Collector (`tasks.collect_html`)
- **Target source:** Article URLs that were ingested via RSS but whose body was not extracted in feed
- **Mechanism:** TieredFetcher (tiered_fetcher.py) — tiered approach: direct HTTP → rotating headers → browser emulation
- **Data extracted:**
  - Full article body text (full_text_scraped)
  - Byline
  - Thumbnail/OG image
  - Outbound links → article_links
  - Media embeds → article_media
- **Output:** Updates `articles.full_text_scraped`, `article_links`, `article_media`

---

### 3.4 YouTube V2 Pipeline (`youtube` queue)
- **Target sources:** All channels in `newsroom_channels` table
- **Pipeline files:** discovery.py, extraction.py, metrics.py, pipeline.py
- **Pages/endpoints monitored:** YouTube Data API + YouTube page scraping
- **Data extracted per video:**
  - `yt_video_id` — YouTube video ID
  - `title` — video title
  - `started_at` — live start / upload time
  - `is_live` — live stream flag
  - `duration_sec` — duration in seconds
  - Full transcript (auto-generated or manual captions)
  - Entity mentions extracted from transcript
  - Segment-level breaking news detection
  - LaBSE embedding of transcript
- **Output tables:** `newsroom_broadcasts`, `newsroom_breaking_segments`, `newsroom_channels`
- **Frequency:** Continuous (concurrency=1)

---

### 3.5 Government Gazette Scraper (`scrape_egazette`)
- **Target:** egazette.gov.in
- **What it monitors:** Gazette of India official notifications portal
- **Pages monitored:** Static index page + PDF link harvesting
- **Data extracted:**
  - PDF URLs of gazette notifications
  - Document title (anchor text)
  - Document type tag
- **Known limitation:** Site uses CAPTCHA/AS protection — returns empty if session unavailable; partial harvest from static index fallback
- **Fields captured:** url, title, published_at (None if unparseable), type
- **Output cap:** 15 documents per run (`PER_PORTAL_CAP`)

---

### 3.6 Ministry of Finance Scraper (`scrape_mof_notifications`)
- **Target:** finmin.nic.in
- **What it monitors:** Ministry of Finance notifications, circulars, Office Memoranda
- **Keywords targeted:** notification, circular, office-memorandum, om, order
- **Data extracted:**
  - PDF links and anchor text
  - Keyword-matched notification links
  - title derived from anchor text
- **Output cap:** 15 documents per run

---

### 3.7 Parliament / PRS Bills Scraper (`scrape_parliament` / PRS billtrack)
- **Targets:**
  - `parliament.sansad.in` — parliament portal (primary)
  - NIC legacy fallback URL — used when sansad.in yields fewer than threshold anchors
  - PRS Legislative Research `/billtrack` — structured bill summaries (Drupal HTML)
- **What it monitors:**
  - Bill PDFs and summaries from Lok Sabha / Rajya Sabha
  - PRS bill tracker entries
- **Data extracted:**
  - `.pdf` links (required — non-PDF links dropped for PRS)
  - `/billtrack/<slug>` detail pages for downstream scraping
  - Anchor text as document title
- **Fields captured:** url, title, type=bill/bill_summary, published_at

---

### 3.8 International Body Scrapers
All share the same signature: `async def scrape_X(portal_url, document_type, since_days=2) -> list[dict]`

| Scraper | Target | What is captured |
|---------|--------|-----------------|
| `scrape_wb_india` | worldbank.org | India research papers, country assessments |
| `scrape_adb_india` | adb.org | ADB India project/research publications |
| `scrape_imf_country` | imf.org | Article IV consultations, Country Reports |
| `scrape_un_india` | un.org | UN India publications, UNDP reports |
| `scrape_ilo_india` | ilo.org | ILO India labour/employment publications |
| `scrape_wto_india` | wto.org | WTO India trade filings, dispute records |
| `scrape_bis` | bis.org | BIS Annual Reports, working papers |

**Fields captured by all:** `{url, title, published_at: None, type: <document_type>}`  
**Output cap:** 15 per scraper per run  
**Note:** India relevance filtering is NOT done at discovery — happens downstream in relevance scorer via geography_affected field

---

### 3.9 Newspaper Layout Pipeline
- **Target:** Scanned newspaper page images
- **Pipeline stages:**
  1. **vision_segmenter.py** — Vision AI segments the page into article regions
  2. **clip_locator.py** — Locates individual article clippings within regions
  3. **hybrid_pipeline.py** — Combines OCR and Vision results
  4. **ocr.py** — Runs OCR on cropped article regions
  5. **text_cleaner.py** — Cleans OCR output (noise, ligatures, encoding errors)
  6. **normalizer.py** — Normalises text structure
  7. **postprocess.py** — Final cleanup and field assembly
  8. **region_filter.py** — Filters out non-article regions (ads, mastheads, etc.)
- **Data extracted:**
  - headline, subheadline, byline
  - body_text (OCR output)
  - vision_text (Vision AI retelling — unverified)
  - bounding box coordinates (bbox_left, bbox_right, bbox_top, bbox_bottom)
  - clipping_image_b64 (base64 crop of the article region)
  - detected_language
  - text_source flag (ocr / vision / none)
  - section, page_number
- **Output:** `newspaper_clippings`, `clippings`
- **Translation:** headline_translated, article_text_translated added by translation pipeline

---

### 3.10 ACLED Conflict Sink (`acled_sink_task`)
- **Target:** ACLED API (Armed Conflict Location & Event Data)
- **Scope:** Telangana events (ACLED_ACCESS_TOKEN query parameter)
- **Data extracted:**
  - event_id (ACLED native ID)
  - event_date
  - event_type, sub_event_type
  - actor1, actor2 (conflict actors)
  - location, district_id, state_code
  - fatalities (integer)
  - raw (full ACLED JSON payload)
- **Output:** `acled_events`

---

### 3.11 Agmarknet Mandi Scraper (`mandi_agmarknet_task`)
- **Target:** data.gov.in / Agmarknet API
- **Data extracted:** market name, commodity, price per quintal, recording date, district
- **Output:** `mandi_prices`

---

### 3.12 CPCB AQI Collector (`cpcb_aqi_task`)
- **Target:** CPCB (Central Pollution Control Board) API
- **Data extracted:** station ID, PM2.5, PM10, AQI value, district, timestamp
- **Output:** `air_quality_readings`

---

### 3.13 IMD Weather Collector (`imd_weather_task`)
- **Target:** India Meteorological Department API
- **Data extracted:** Observations and/or forecasts by district

---

### 3.14 TGSPDCL Power Collector (`tgspdcl_power_task`)
- **Target:** Telangana power utility (TGSPDCL)
- **Data extracted:** demand_mw, supply_mw, deficit_mw, feeder_status, district_id, state_code
- **Output:** `power_grid_status`

---

### 3.15 World Monitor Seeder (7 sub-seeders, `seed-*.mjs`)
Each seed script runs independently and caches to Redis:

| Seed | API | Data fetched |
|------|-----|-------------|
| AIS | AISStream WebSocket | Vessel positions: MMSI, ship_name, lat/lon, speed, course, vessel_type |
| Financial | Finnhub | Stock quotes, indices, forex rates |
| Energy | EIA | US oil/gas prices, production stats |
| Economic | FRED | Macroeconomic indicators |
| Conflict | ACLED | Global conflict events (global scope, unlike DB sink) |
| Wildfire | NASA FIRMS | Active fire hotspots: lat/lon, brightness, confidence |
| Aviation | AviationStack | Flight positions, status, route |

---

### 3.16 Thumbnail Fallback Task (`thumbnail_task`)
- **Target:** SearXNG private search engine (rig-searxng)
- **Purpose:** Find licensed images for articles missing og:image
- **Input:** Article title + subject
- **Output:** `generated_articles.gen_image_url` with Wikimedia Commons image

---

### 3.17 Byline Backfill Task
- **Target:** HTML-sourced articles lacking bylines
- **Mechanism:** Re-scrapes article page for structured byline markup
- **Frequency:** Every 6 hours
- **Output:** `articles.byline`

---

## 4. Derived & Generated Intelligence

### 4.1 Language Detection
- **Input:** full_text_scraped or lead_text_original
- **Output:** `articles.language_detected` (ISO 639-1), `articles.language_iso`
- **Use:** Routes non-English articles to translation pipeline

### 4.2 Translation
- **Input:** Non-English lead_text_original, full_text_scraped
- **Output:** `articles.lead_text_translated`, `articles.full_text_translated`
- **LLM used:** Groq (groq_client.py, GROQ_API_KEYS)
- **Use:** Enables downstream NLP and Bradcast on multilingual sources

### 4.3 Topic Classification
- **Input:** Title + lead text (or full text)
- **Output (legacy):** `articles.topic_category` — coarse topic bucket
- **Output (v2):** `articles.topic_category_v2` — 25-bucket richer taxonomy (articles processed after 2026-05-30)
- **Note:** Older articles have NULL topic_category_v2 → fall back to topic_category
- **Use:** Category filtering in Bradcast story selector, story grouping, coverage analysis

### 4.4 Article Type Classification
- **Input:** Full text + metadata
- **Output:** `articles.article_type` — one of: news / opinion / analysis / listicle / horoscope / recipe / live_blog / photo_essay
- **Use:** Filters out non-news content (horoscopes, recipes) from feeds

### 4.5 Narrative Framing
- **Input:** Article text
- **Output:** `articles.narrative_frame` — Groq-tagged framing label
- **Use:** Source Comparator — surfaces how different sources frame the same story differently

### 4.6 Body Quality Scoring
- **Input:** full_text_scraped
- **Output:** `articles.body_quality` — high / medium / low / unknown
- **Method:** Unicode-aware junk score (detects boilerplate, encoding garbage, ad text)
- **Use:** Filter out low-quality extractions from NLP pipeline and Bradcast

### 4.7 Entity Extraction
- **Input:** Full article text
- **Output:**
  - `articles.entities_extracted` (jsonb) — raw extraction
  - `article_entity_mentions` table — structured: entity_id, role, confidence, country (1.4M rows)
- **Process:** NER → canonical lookup in entity_dictionary → fuzzy match via trigram index if needed → insert
- **Entity types:** person, organisation, place, party, bill, scheme

### 4.8 Quote Extraction
- **Input:** Full article text
- **Output:** `article_quotes` — speaker_name, speaker_entity_id, quote_text, char offsets
- **Signal on articles:** `articles.quotes_extracted` boolean
- **Use:** Tracks what public figures actually said; powers Source Comparator quote surfacing

### 4.9 Claim Extraction
- **Input:** Full article text
- **Output:** `article_claims` — claim_text, subject_entity_id, claim_type, is_verified
- **LLM:** Groq
- **Signal on articles:** `articles.claims_extracted` boolean
- **Use:** Fact-checking scaffolding, contradiction detection

### 4.10 Contradiction Detection
- **Input:** article_claims across multiple articles about same entity/event
- **Output:** `article_contradictions` — pairs of contradicting articles with entity reference
- **Use:** Surfaces editorial disagreements across sources

### 4.11 Stance Classification
- **Input:** Article text + entity list
- **Output:** `article_stances` — actor_entity_id, stance label, target topic
- **Use:** Political stance monitoring; tracking actor positions over time

### 4.12 Geographic Mapping
- **Input:** Entity mentions, location references in text
- **Output:**
  - `articles.geo_primary` — primary geography text
  - `articles.geo_secondary` — secondary geography
  - `article_locations` — extracted location mentions
  - `article_districts` — mapped to canonical district IDs (with `is_primary` flag)
- **District backfill:** district_geo_backfill_cursor tracks progress over historical articles

### 4.13 Semantic Embedding (LaBSE)
- **Input:** Article title + lead text
- **Output:** `articles.labse_embedding` (pgvector column) + `articles.embedded_at`, `embedding_model`, `embedding_revision`
- **Model:** sentence-transformers/LaBSE (Language-agnostic BERT Sentence Embedding)
- **Use:** Semantic similarity search, deduplication, story clustering, RAG retrieval
- **Note:** Mixed embedding_revision values across rows = incomparable vector spaces → re-embed required for full index consistency. Backfill handled by embed_fill_task.py.

### 4.14 Full-Text Search Index
- **Input:** title + lead_text
- **Output:** `articles.fts` (tsvector) — title weighted A, lead_text weighted B
- **Use:** BM25 component of hybrid RRF (Reciprocal Rank Fusion) retrieval in RAG engine

### 4.15 Story Clustering
- **Pipeline:** `story_clustering/` — candidates.py → assignment.py → aggregates.py → judge.py
- **Input:** Recent articles + LaBSE embeddings
- **Output:** `event_clusters_archive`, `articles.thread_id`
- **Method:** Candidate generation → embedding similarity → LLM judge confirms cluster membership
- **Use:** Groups all coverage of the same news event; powers "story threads" in UI

### 4.16 Cluster Importance Scoring
- **Input:** event_clusters_archive + member article metadata
- **Output:** Importance score per cluster (cluster_importance_task.py)
- **Use:** Ranks which story clusters deserve top-of-feed placement

### 4.17 Relevance Scoring (Per-User)
- **Pipeline:** relevance_scorer.py + relevance_adapters.py + relevance_feed.py (nlp/relevance queues)
- **Input:** Article metadata + user interest profile + entity watchlist
- **Output:** Per-user relevance scores for articles and documents
- **Adapters:** Multiple adapters combine topic match, geo match, entity match, breaking news signal
- **Use:** Personalised feed, personalised daily brief

### 4.18 Executive Summary Generation
- **Input:** Full article text
- **Output:** `articles.summary_executive` — paragraph-length summary
- **LLM:** Groq/Cerebras
- **Use:** Primary content field for Bradcast story_selector (falls back from summary_executive → lead_text_translated → full_text_translated[:1200])

### 4.19 Daily Brief Generation
- **Input:** Top-relevance articles + govt documents + newspaper clippings + video clips per user
- **Output:** `briefs` — personalised narrative brief with evidence JSON
- **LLM:** Groq/Cerebras (brief_task.py)
- **Evidence structure:** `{govt_docs[], social_posts[], newspaper_clippings[], video_clips[]}`
- **Quality:** Scored in `brief_quality_scores`
- **Frequency:** Daily (beat schedule)

### 4.20 Entity Daily Aggregates
- **Input:** article_entity_mentions (daily window)
- **Output:** `entity_mention_daily` — entity_id, date, article_count, source_count
- **Use:** Trending entities, prominence ranking

### 4.21 Coverage Gap Detection
- **Input:** article volume by topic × district × day
- **Output:** `coverage_gaps_daily`, `coverage_panel_summaries`
- **Use:** Identifies which topics or regions are under-covered — editorial blind spots

### 4.22 Journalist Enrichment
- **Input:** Articles with bylines
- **Output:** `journalist_profiles` — reporter profiles with beats and outlets
- **Task:** enrich_journalist.py (every 6h)
- **Status:** Infrastructure exists; 0 rows in prod

### 4.23 Bradcast Script Generation
- **Input:** `articles` (last 4 hours, ASCII titles, min 100 chars content)
- **LLM:** qwen2.5:14b via Ollama on TRIJYA-8 (with Groq fallback)
- **Output:** `/app/scripts/bradcast/output/rig_YYYYMMDD_HHMM.json` with:
  - broadcast_id, generated_at, anchor, hook
  - timestamp_ist, timestamp_gmt, timestamp_est
  - stories[] each containing: article_id, category, geo, original_title, headline_line, scene, context, turn, implication, signpost
  - close_recap[] (3 strings)
  - watch_story (top story title)
- **Frequency:** Hourly (planned cron on Hetzner)

---

## 5. Content Type Capability Matrix

| Content Type | Entry Method | Extraction | Storage | Processing |
|---|---|---|---|---|
| **Plain text articles** | RSS feed / Direct HTTP | Full body scrape | articles.full_text_scraped | NLP full pipeline |
| **HTML articles** | HTML Collector / TieredFetcher | Boilerplate removal, link extraction | articles, article_links, article_media | NLP full pipeline |
| **RSS feed items** | FreshRSS GReader API | Title, URL, date, lead snippet | articles (initial record) | Body fetched separately |
| **Government PDFs** | Govt scrapers (egazette, finmin, parliament) | Link discovery → PDF URL | clippings (after download) | Text extraction → NLP |
| **Bill summaries** | PRS billtrack scraper | PDF links + /billtrack detail pages | clippings | NLP |
| **Scanned newspapers** | Newspaper layout pipeline | Vision segmentation + OCR | newspaper_clippings, clippings | Translation, NLP |
| **YouTube TV broadcasts** | YouTube V2 pipeline | Transcript, metadata, entity mentions | newsroom_broadcasts, breaking_segments | LaBSE embedding, NLP |
| **Images / thumbnails** | OG tag extraction / SearXNG fallback | URL only (not pixel analysis) | article_media, generated_articles.gen_image_url | SearXNG licensed-image search |
| **Agricultural data** | Agmarknet API | Commodity, price, market, district | mandi_prices | No NLP — structured data |
| **Air quality readings** | CPCB API | PM2.5, PM10, AQI, station | air_quality_readings | No NLP — structured data |
| **Conflict events** | ACLED API | Full event record + raw jsonb | acled_events | District FK mapping |
| **Power grid data** | TGSPDCL API | demand_mw, supply_mw, deficit_mw | power_grid_status | No NLP |
| **Maritime vessel positions** | AISStream WebSocket | MMSI, name, lat/lon, speed, course | Redis (WM cache only) | Map display |
| **Financial market data** | Finnhub API | Prices, rates, indices | Redis (WM cache only) | Chart display |
| **Wildfire data** | NASA FIRMS | lat/lon, brightness, confidence | Redis (WM cache only) | Map overlay |
| **Aviation data** | AviationStack | Flight ID, position, status | Redis (WM cache only) | Map display |
| **Economic indicators** | FRED API | GDP, inflation, unemployment series | Redis (WM cache only) | Chart display |
| **Energy data** | EIA API | Oil/gas prices, production | Redis (WM cache only) | Chart display |

---

## 6. Metadata Inventory

Every metadata field available anywhere in the system:

### 6.1 Article-Level Metadata

| Field | Table | Description |
|-------|-------|-------------|
| id | articles | UUID primary key |
| url_hash | articles | SHA-256 of canonical URL — deduplication key |
| source_id | articles | FK → sources (which publication) |
| published_at | articles | Author-stated publication datetime |
| collected_at | articles | System ingestion timestamp |
| updated_at | articles | Last field modification |
| nlp_processed | articles | NLP completion timestamp |
| nlp_claimed_at | articles | When NLP worker locked this article |
| embedded_at | articles | Vector embedding generation timestamp |
| embedding_model | articles | Model ID (e.g. sentence-transformers/LaBSE) |
| embedding_revision | articles | HuggingFace commit hash of model used |
| language_detected | articles | ISO 639-1 language code |
| language_iso | articles | Normalised ISO language code |
| body_quality | articles | high / medium / low / unknown |
| word_count | articles | Word count of body |
| reading_minutes | articles | Estimated reading time |
| article_type | articles | news / opinion / analysis / listicle / live_blog / etc. |
| article_type_orig | articles | Raw pre-normalisation type string |
| topic_category | articles | Topic bucket (legacy) |
| topic_category_v2 | articles | 25-bucket topic (post-2026-05-30) |
| topic_category_orig | articles | Raw pre-normalisation category string |
| geo_primary | articles | Primary geography tag |
| geo_secondary | articles | Secondary geography tag |
| primary_subject | articles | Subject label |
| register_style | articles | Writing style register |
| register_emotion | articles | Emotional register |
| register_is_breaking | articles | Breaking news flag |
| narrative_frame | articles | Groq framing label |
| byline | articles | Author name(s) |
| thumbnail_url | articles | Primary image URL |
| is_duplicate | articles | Duplicate flag |
| duplicate_of | articles | FK → articles (canonical) |
| claims_extracted | articles | Boolean claim extraction completed |
| quotes_extracted | articles | Boolean quote extraction completed |
| extract_failed | articles | Boolean body extraction failure |
| nlp_confidence | articles | NLP pipeline confidence label |
| thread_id | articles | FK → event cluster |
| content_type | articles | Content type classification |

### 6.2 Source Metadata (per news publication)

| Field | Table | Description |
|-------|-------|-------------|
| id | sources | UUID |
| name | sources | Publication name |
| domain | sources | Domain (unique) |
| rss_url | sources | RSS feed URL |
| source_type | sources | rss / html / youtube / newspaper |
| source_tier | sources | 1=premium, 2=standard |
| language | sources | Primary language (default 'en') |
| geo_states | sources | text[] — region/state tags |
| topics | sources | text[] — topic coverage tags |
| country | sources | 2-char ISO country code (IN, US, GB, XX=global) |
| political_lean | sources | Political lean label |

### 6.3 Newspaper Clipping Metadata

| Field | Table | Description |
|-------|-------|-------------|
| edition_date | newspaper_clippings | Date of newspaper edition |
| page_number | newspaper_clippings | Physical page number |
| bbox_left/right/top/bottom | newspaper_clippings | Bounding box in page coordinates |
| clipping_image_b64 | newspaper_clippings | Base64 crop image |
| text_source | clippings | ocr / vision / none |
| detected_language | clippings | Language of the clipping |
| clip_source | clippings | Clip origin indicator |

### 6.4 Entity Metadata

| Field | Table | Description |
|-------|-------|-------------|
| canonical_name | entity_dictionary | Unique canonical name |
| entity_type | entity_dictionary | person / organisation / place / party / bill / scheme |
| aliases | entity_dictionary | text[] of known alternative names |
| state | entity_dictionary | Indian state (if applicable) |
| party | entity_dictionary | Political party (for politicians) |
| country | entity_dictionary | 2-char ISO country code |
| source | entity_dictionary | Provenance of entity creation |
| metadata | entity_dictionary | jsonb — additional structured facts |
| redirected_to | entity_dictionary | Deprecated duplicate pointer |

### 6.5 Media Metadata

| Field | Table | Description |
|-------|-------|-------------|
| media_type | article_media | image / video / audio |
| url | article_media | Media asset URL |
| dimensions | article_media | Width × height (if image) |
| alt_text | article_media | Alt attribute from HTML |

### 6.6 YouTube Broadcast Metadata

| Field | Table | Description |
|-------|-------|-------------|
| yt_video_id | newsroom_broadcasts | YouTube video ID |
| started_at | newsroom_broadcasts | Live start or upload time |
| is_live | newsroom_broadcasts | Live stream flag |
| duration_sec | newsroom_broadcasts | Duration in seconds |

### 6.7 Conflict Event Metadata (ACLED)

| Field | Table | Description |
|-------|-------|-------------|
| event_id | acled_events | ACLED native ID |
| event_date | acled_events | Event date |
| event_type | acled_events | ACLED event type classification |
| sub_event_type | acled_events | Sub-classification |
| actor1, actor2 | acled_events | Conflict actors |
| location | acled_events | Location name |
| district_id | acled_events | FK → districts |
| state_code | acled_events | State code |
| fatalities | acled_events | Death count (≥0) |
| raw | acled_events | Full ACLED JSON payload |

### 6.8 Commodity Price Metadata

| Field | Table | Description |
|-------|-------|-------------|
| market | mandi_prices | Market name |
| commodity | mandi_prices | Crop/commodity name |
| price | mandi_prices | Price per quintal |
| district_id | mandi_prices | FK → districts |
| recorded_at | mandi_prices | Date of price recording |

### 6.9 Brief Metadata

| Field | Table | Description |
|-------|-------|-------------|
| user_id | briefs | FK → user account |
| brief_date | briefs | Date of brief |
| brief_type | briefs | Brief category |
| articles_used | briefs | Array of article UUIDs |
| evidence | briefs | jsonb: {govt_docs[], social_posts[], newspaper_clippings[], video_clips[]} |

---

## 7. Intelligence Capabilities

Based on the data collected and processed, the following analytical capabilities are possible today or with minimal additional build:

### 7.1 AVAILABLE NOW

**News Monitoring**
- Real-time ingestion of articles from hundreds of sources
- Full-text search (BM25) + semantic search (LaBSE vector) over entire corpus
- Article deduplication via url_hash
- Language-agnostic coverage via LaBSE embeddings
- Datasets enabling this: `articles`, `article_links`, `sources`

**Topic Classification & Filtering**
- Categorise any article into 25 topic buckets (v2 classifier)
- Filter articles by category for any downstream use (Bradcast, briefs, dashboards)
- Datasets: `articles.topic_category`, `articles.topic_category_v2`

**Entity Tracking**
- Track any named person, organisation, or place across 1.4M+ mentions
- Resolve name variants via entity_dictionary aliases and trigram matching
- Count article mentions per entity per day
- Datasets: `article_entity_mentions`, `entity_dictionary`, `entity_mention_daily`

**Quote Attribution**
- Extract what any named entity actually said across all articles
- Trace speaker → quote → article → source
- Datasets: `article_quotes`, `entity_dictionary`

**Narrative Framing Analysis (Source Comparator)**
- Identify how different media sources frame the same story differently
- Uses `articles.narrative_frame` (Groq-tagged framing labels)
- Datasets: `articles`, `sources`

**Story / Event Clustering**
- Group all articles covering the same news event into a thread
- Rank event clusters by importance
- Datasets: `event_clusters_archive`, `articles.thread_id`

**Contradiction Detection**
- Surface conflicting claims between articles about the same entity
- Datasets: `article_contradictions`, `article_claims`, `entity_dictionary`

**Geographic Intelligence**
- Map any article to its primary district and state
- Query all news from a specific district or state
- Datasets: `article_districts`, `districts`, `articles.geo_primary`

**Electoral & Political Monitoring**
- Constituency-level news mapping
- Party stance tracking via entity_stances
- Political lean of sources via sources.political_lean
- Datasets: `assembly_constituencies`, `article_stances`, `sources`

**Print Media Intelligence**
- Monitor physical newspaper coverage (regional papers not digitally indexed)
- OCR-extracted claims, quotes, stances from newspaper clippings
- Datasets: `newspaper_clippings`, `clippings`, `clipping_*` tables

**TV Broadcast Monitoring**
- Track breaking news segments from TV news YouTube channels
- Identify what major TV channels are leading with
- Datasets: `newsroom_broadcasts`, `newsroom_breaking_segments`, `newsroom_channels`

**Daily AI Briefing**
- Personalised per-user intelligence brief synthesising articles, govt docs, clippings, video
- Evidence-backed with source citations
- Quality scored
- Datasets: `briefs`, `brief_quality_scores`

**Hourly Audio Broadcast (Bradcast)**
- LLM-scripted FM-style news bulletin from last 4 hours of articles
- 10 stories selected by significance, rewritten for broadcast audio
- Voice-cloned anchor (Chatterbox TTS — Rohit Gandhi)
- Output: JSON script → WAV audio

**Coverage Gap Detection**
- Identify which topics or districts went uncovered on a given day
- Datasets: `coverage_gaps_daily`, `coverage_panel_summaries`

**Real-Time World Intelligence Dashboard (World Monitor)**
- Live maritime vessel positions (AIS)
- Active wildfires (NASA FIRMS)
- Live flight tracking (AviationStack)
- Financial market quotes (Finnhub)
- Economic indicators (FRED)
- Energy prices (EIA)
- Storage: Redis (real-time only, not persisted)

**OSINT Entity Dossier**
- Build structured dossiers on any named entity
- Integrates OpenSanctions (sanctions/watchlist data) via OPENSANCTIONS_API_KEY
- Integrates OpenCorporates (corporate registry) via OPENCORPORATES_API_KEY
- Uses SearXNG for private web enrichment (DOSSIER_ENABLED flag)
- Powers analyst_sessions and impersonation_sessions tables

### 7.2 POSSIBLE WITH EXISTING DATA (BUILD REQUIRED)

**Trend Detection**
- Entity prominence over time via entity_mention_daily
- Topic volume trends via articles grouped by topic_category + date
- Requires: time-series aggregation query + visualisation

**Sentiment Analysis**
- Per-article sentiment scoring via register_emotion field
- Requires: register_emotion field to be populated (field exists, population status unclear)

**Cross-Source Correlation**
- Identify which sources cover (or ignore) the same story
- Requires: story_cluster membership + source_id join

**Government Activity Monitoring**
- Track ministry output (notifications, circulars, gazette entries) per department
- Requires: documents queue worker to be added (5-line patch to start.sh per docs/qa/sources-why-broken.md)

**Conflict Monitoring (State-Level)**
- ACLED event timeline for any Indian district
- Requires: acled_sink_task to populate prod (token available, worker exists)

**Agricultural Price Tracking**
- Commodity price trends by district and market
- Requires: mandi_agmarknet_task to populate prod

**Air Quality Monitoring**
- AQI trends by district over time
- Requires: cpcb_aqi_task to populate prod

**Power Supply Monitoring**
- District-level electricity deficit tracking
- Requires: tgspdcl_power_task to populate prod

**Journalist Beat Mapping**
- Who covers what — journalist → topic → source attribution
- Requires: journalist_profiles to be populated by enrich_journalist task

---

## 8. Data Flow Maps

### 8.1 News Article Flow

```
Source Website / RSS Feed
    │
    ▼ (every 15 min)
FreshRSS (rig-freshrss)
    │ GReader API
    ▼
RSS Collector (tasks.collect_rss)              Direct RSS Collector (tasks.collect_rss_direct)
    │                                                  │
    └────────────────────┬──────────────────────────────┘
                         ▼
              articles table (initial record)
              [url_hash, title, published_at, source_id, collected_at]
                         │
                         ▼ (async)
              HTML Collector (tasks.collect_html)
              TieredFetcher
              [full_text_scraped, byline, thumbnail_url]
                         │
                         ├──► article_links (16.4M rows)
                         ├──► article_media (5.2M rows)
                         │
                         ▼ (nlp queue, concurrency=4)
              NLP Pipeline
              ├── Language detection → articles.language_detected
              ├── Translation → lead_text_translated, full_text_translated
              ├── Topic classification → topic_category, topic_category_v2
              ├── Article type → article_type
              ├── Body quality → body_quality (high/medium/low/unknown)
              ├── Register tags → register_style, register_emotion, register_is_breaking
              ├── Narrative framing → narrative_frame
              ├── Executive summary → summary_executive
              ├── Entity extraction → article_entity_mentions, entities_extracted
              ├── Quote extraction → article_quotes
              ├── Claim extraction → article_claims
              ├── Stance classification → article_stances
              ├── Geographic mapping → article_locations, article_districts
              ├── LaBSE embedding → labse_embedding (pgvector)
              └── FTS index → fts (tsvector)
                         │
                         ▼ (story_clustering pipeline)
              Story Clustering
              [candidates → assignment → aggregates → judge]
              → event_clusters_archive, articles.thread_id
                         │
                         ▼ (relevance queue, concurrency=4)
              Relevance Scoring (per-user)
              → personalised article rankings
                         │
                         ▼ (brief queue, daily)
              Brief Generation
              → briefs (per-user daily narrative)
                         │
                         ▼ (Bradcast, hourly)
              Bradcast Script Engine
              SELECT last 4h articles → LLM → JSON script
              → /app/scripts/bradcast/output/rig_YYYYMMDD_HHMM.json
                         │
                         ▼ (TTS pipeline — IN PROGRESS)
              Chatterbox TTS on TRIJYA-8
              → WAV segments
                         │
                         ▼ (audio assembly — PLANNED)
              FFmpeg on Hetzner
              → MP3 broadcast file
```

### 8.2 Government Document Flow

```
Govt Portals (egazette, finmin, parliament, PRS, international bodies)
    │
    ▼ (govt_collector, beat schedule: every 2-30 days per source)
Govt PDF Scraper
[link discovery → PDF URL list]
    │
    ▼ (documents queue — CURRENTLY NO WORKER)
⚠ QUEUED BUT UNEXECUTED — tasks rot in kombu_queue
    │
    ▼ (when worker exists)
PDF Download + Text Extraction
    │
    ▼
NLP Pipeline (subset — topic, entity, summary)
    │
    ▼
clippings or articles table
    │
    ▼
Relevance Scoring → briefs.evidence.govt_docs[]
```

### 8.3 Newspaper Scan Flow

```
Newspaper Page Scan (image)
    │
    ▼
Newspaper Layout Pipeline
├── vision_segmenter → page region detection
├── clip_locator → article bounding boxes
├── hybrid_pipeline → merge OCR + Vision outputs
├── ocr → text extraction per clip
├── text_cleaner → noise removal
├── normalizer → structure normalisation
└── postprocess → final assembly
    │
    ▼
newspaper_clippings (headline, body, bbox, image_b64)
    │
    ▼
Translation pipeline
→ headline_translated, article_text_translated
    │
    ▼
NLP Pipeline (clipping_* tables)
├── clipping_claims
├── clipping_quotes
├── clipping_events
├── clipping_locations
├── clipping_numbers
└── clipping_stances
    │
    ▼
clippings (rich NLP-enhanced version)
    │
    ▼
Relevance Scoring → briefs.evidence.newspaper_clippings[]
```

### 8.4 YouTube Broadcast Flow

```
YouTube News Channels (newsroom_channels)
    │
    ▼ (youtube queue, continuous)
YouTube V2 Pipeline
├── discovery.py → new video IDs
├── extraction.py → transcript + metadata
├── metrics.py → engagement metrics
└── pipeline.py → orchestration
    │
    ├──► newsroom_broadcasts (yt_video_id, title, started_at, is_live, duration_sec)
    ├──► newsroom_breaking_segments (breaking news clips)
    └──► LaBSE embedding
    │
    ▼
Relevance Scoring → briefs.evidence.video_clips[]
```

### 8.5 World Monitor (Real-Time) Flow

```
External APIs
(AISStream, Finnhub, EIA, FRED, ACLED, NASA FIRMS, Cloudflare, AviationStack)
    │
    ▼ (rig-wm-seeder, every 3600s)
seed-*.mjs scripts
    │
    ▼
Upstash Redis REST API (rig-wm-redis-rest)
    │
    ▼
Redis (rig-wm-redis, 256MB LRU)
    │
    ▼
World Monitor API (rig-worldmonitor, port 46123)
    │
    ▼
Frontend iframe embed (Next.js proxy: /world-monitor-app/*)
```

### 8.6 ACLED + Structured Atlas Layer Flow

```
ACLED API
    │
    ▼ (acled_sink_task — periodic)
acled_events table (+ FK → districts)
    │
    ▼
mv_district_acled_7d (materialised view — conflict summary)

Agmarknet API → mandi_prices (+ FK → districts)
CPCB API → air_quality_readings
TGSPDCL → power_grid_status
IMD → weather (table TBD)
Welfare API → welfare_coverage

All → district-level analytics joins possible with districts table
```

---

## 9. Master Catalog

### 9.1 Every Source

| Source | Type | Geo | Language | Collection Method |
|--------|------|-----|----------|------------------|
| All sources in `sources` table | news/rss/html | IN + global | multi | RSS (FreshRSS) + Direct RSS |
| egazette.gov.in | govt PDF | IN | en | Govt scraper |
| finmin.nic.in | govt PDF | IN | en | Govt scraper |
| parliament.sansad.in | govt PDF | IN | en | Parliament scraper |
| PRS Legislative Research | bill summaries | IN | en | PRS scraper |
| Telangana state portals | govt notifications | IN-TG | en/te | telangana_state.py |
| IP Permits portal | permit notifications | IN | en | ip_permits.py |
| Opposition party portals | press releases | IN | en | opposition_pr.py |
| World Bank (worldbank.org) | research | Global | en | wb_india_report scraper |
| ADB (adb.org) | research | Asia | en | adb_india_report scraper |
| IMF (imf.org) | country reports | Global | en | imf_country_report scraper |
| UN (un.org) | publications | Global | en | un_india_publication scraper |
| ILO (ilo.org) | labour reports | Global | en | ilo_india_publication scraper |
| WTO (wto.org) | trade filings | Global | en | wto_india_filing scraper |
| BIS (bis.org) | financial reports | Global | en | bis_publication scraper |
| Newspaper sources (newspaper_sources) | print scans | IN | multi | OCR pipeline |
| YouTube news channels (newsroom_channels) | broadcast | IN | multi | YouTube V2 |
| Agmarknet | commodity prices | IN | en | mandi_agmarknet_task |
| CPCB | air quality | IN | en | cpcb_aqi_task |
| IMD | weather | IN | en | imd_weather_task |
| TGSPDCL | power grid | IN-TG | en | tgspdcl_power_task |
| Welfare scheme APIs | welfare data | IN | en | welfare_coverage_task |
| ACLED API | conflict events | IN-TG + Global | en | acled_sink_task |
| AISStream | vessel AIS | Global | - | WM seeder |
| Finnhub | financial markets | Global | - | WM seeder |
| EIA | energy data | Global | - | WM seeder |
| FRED | economic indicators | Global | - | WM seeder |
| NASA FIRMS | wildfire hotspots | Global | - | WM seeder |
| Cloudflare | internet metrics | Global | - | WM seeder |
| AviationStack | aviation | Global | - | WM seeder |
| OpenSanctions | sanctions/watchlists | Global | en | OSINT dossier (API) |
| OpenCorporates | corporate registry | Global | en | OSINT dossier (API) |

---

### 9.2 Every Scraper

| Scraper | Queue | Frequency | Output Table(s) |
|---------|-------|-----------|----------------|
| RSSCollector (collect_rss) | collectors | Every 15 min | articles |
| DirectRSSCollector (collect_rss_direct) | collectors | Every 30 min | articles |
| HTMLCollector (collect_html) | collectors | Continuous | articles, article_links, article_media |
| YouTube V2 Pipeline | youtube | Continuous | newsroom_broadcasts, breaking_segments |
| GovtCollector — egazette | collectors | Every 2+ days | clippings (when worker added) |
| GovtCollector — finmin | collectors | Every 2+ days | clippings |
| GovtCollector — parliament | collectors | Every 2+ days | clippings |
| GovtCollector — PRS | collectors | Every 2+ days | clippings |
| GovtCollector — international (7) | collectors | Every 2+ days | clippings |
| Newspaper layout pipeline | collectors | On scan upload | newspaper_clippings, clippings |
| acled_sink_task | collectors | Periodic | acled_events |
| mandi_agmarknet_task | collectors | Periodic | mandi_prices |
| cpcb_aqi_task | collectors | Periodic | air_quality_readings |
| imd_weather_task | collectors | Periodic | (weather table) |
| tgspdcl_power_task | collectors | Periodic | power_grid_status |
| welfare_coverage_task | collectors | Periodic | welfare_coverage |
| WM seeder (7 seeds) | N/A (direct) | Every 3600s | Redis (WM cache) |
| thumbnail_task | collectors | Post-ingestion | generated_articles.gen_image_url |
| byline_backfill | collectors | Every 6h | articles.byline |
| Bradcast script engine | N/A (direct) | Hourly (planned) | /app/scripts/bradcast/output/*.json |

---

### 9.3 Every Dataset (All 154+ Tables)

**Core news tables:** articles, sources, article_links, article_media  
**NLP satellite tables:** article_claims, article_contradictions, article_districts, article_entity_mentions, article_events, article_locations, article_numbers, article_quotes, article_stances, article_tweets  
**Entity tables:** entity_dictionary, entity_aliases, entity_dict_meta, entity_lookup, entity_match_index, entity_mention_daily  
**Geographic tables:** districts, assembly_constituencies, district_geo_backfill_cursor  
**Newspaper tables:** newspaper_sources, newspaper_editions, newspaper_clippings, clippings, clipping_claims, clipping_events, clipping_locations, clipping_numbers, clipping_quotes, clipping_stances  
**Structured signals:** acled_events, mandi_prices, air_quality_readings, power_grid_status, welfare_coverage  
**Broadcast tables:** newsroom_channels, newsroom_broadcasts, newsroom_breaking_segments  
**Story intelligence:** event_clusters_archive, event_dissent  
**AI output tables:** generated_articles, briefs, brief_quality_scores  
**Coverage analysis:** coverage_gaps_daily, coverage_panel_summaries  
**Analyst/OSINT tables:** analyst_sessions, analyst_turns, impersonation_sessions, impersonation_actions, journalist_profiles  
**Infrastructure tables:** celery_taskmeta, celery_tasksetmeta, kombu_message, kombu_queue, mc_host_metrics  
**Bradcast output:** /app/scripts/bradcast/output/rig_YYYYMMDD_HHMM.json (filesystem, not DB)  
**World Monitor cache:** Redis (AIS, financial, energy, economic, conflict, wildfire, aviation)

---

### 9.4 Every Extracted Field (Raw)

From articles: id, url_hash, title, lead_text_original, full_text_scraped, byline, published_at, thumbnail_url, outbound links (→ article_links), media embeds (→ article_media)

From RSS feeds: title, URL, published date, lead snippet, source metadata

From government PDFs: PDF URL, anchor text title, document type, approximate date

From newspaper scans: headline, subheadline, byline, body text, bounding box, page number, clipping image (base64), section

From YouTube: video ID, title, start time, duration, live status, full transcript, entity mentions, breaking segments

From ACLED: event_id, event_date, type, sub_type, actor1, actor2, location, district, fatalities, full raw JSON

From Agmarknet: market, commodity, price, district, date

From CPCB: station, PM2.5, PM10, AQI, district

From TGSPDCL: demand_mw, supply_mw, deficit_mw, feeder_status, district

From World Monitor APIs: vessel AIS positions, financial quotes, energy prices, economic indicators, conflict events, wildfire hotspots, flight positions

---

### 9.5 Every Derived Field

| Field | Source → Derivation |
|-------|-------------------|
| language_detected | full_text_scraped → language detector |
| lead_text_translated | lead_text_original → Groq translation |
| full_text_translated | full_text_scraped → Groq translation |
| topic_category | title+lead → NLP classifier (legacy) |
| topic_category_v2 | title+lead → NLP classifier v2 (25 buckets, post-2026-05-30) |
| article_type | full text → NLP type classifier |
| body_quality | full_text_scraped → Unicode junk scorer |
| word_count | full_text_scraped → word tokeniser |
| reading_minutes | word_count / 200 wpm |
| register_style | text → style register classifier |
| register_emotion | text → emotion register classifier |
| register_is_breaking | metadata + text → breaking news detector |
| narrative_frame | article text → Groq framing tagger |
| byline | HTML body → byline extractor |
| summary_preview | full text → Groq summariser |
| summary_snippet | full text → snippet generator |
| summary_executive | full text → Groq executive summary |
| entities_extracted | full text → NER model → jsonb |
| article_entity_mentions | entities_extracted → entity_dictionary lookup → table rows |
| article_quotes | full text → Groq quote extractor → speaker + text + offsets |
| article_claims | full text → Groq claim extractor → claim_text + entity |
| article_stances | full text + entities → stance classifier |
| article_locations | full text → geo-NER → location records |
| article_districts | article_locations → district canonical lookup |
| article_numbers | full text → number extractor → value + unit + context |
| labse_embedding | title + lead → LaBSE model → pgvector float vector |
| fts | title + lead → PostgreSQL tsvector (title=A, lead=B) |
| thread_id | articles → story clustering pipeline → event_clusters_archive |
| entity_mention_daily | article_entity_mentions → daily aggregation |
| narrative_frame (clippings) | clipping body → same Groq pipeline |
| headline_translated | newspaper headline → translation |
| article_text_translated | clipping body → translation |
| gen_image_url | article title → SearXNG → Wikimedia Commons |
| brief content | selected articles + docs + clippings → Groq synthesis |
| Bradcast hook | top article → qwen2.5:14b prompt |
| Bradcast story scripts | articles → qwen2.5:14b rewrite (scene/context/turn/implication) |
| Bradcast close_recap | top 3 stories → qwen2.5:14b recap |

---

### 9.6 Every Metadata Field

*(See Section 6 for full table — summary here)*

Article-level (30+ fields): id, url_hash, source_id, published_at, collected_at, updated_at, nlp_processed, nlp_claimed_at, embedded_at, embedding_model, embedding_revision, language_detected, language_iso, body_quality, word_count, reading_minutes, article_type, article_type_orig, topic_category, topic_category_v2, topic_category_orig, geo_primary, geo_secondary, primary_subject, register_style, register_emotion, register_is_breaking, narrative_frame, byline, thumbnail_url, is_duplicate, duplicate_of, claims_extracted, quotes_extracted, extract_failed, nlp_confidence, thread_id, content_type

Source-level: id, name, domain, rss_url, source_type, source_tier, language, geo_states, topics, country, political_lean

Entity-level: canonical_name, entity_type, aliases[], state, party, country, source, metadata (jsonb), redirected_to

Clipping-level: edition_date, page_number, bbox_left/right/top/bottom, clipping_image_b64, text_source, detected_language, clip_source

Conflict-level: event_id, event_date, event_type, sub_event_type, actor1, actor2, location, district_id, state_code, fatalities, raw (jsonb)

Commodity-level: market, commodity, price, district_id, recorded_at

Broadcast-level: yt_video_id, started_at, is_live, duration_sec, channel_id

Brief-level: user_id, brief_date, brief_type, articles_used[], evidence (jsonb with govt_docs/social_posts/newspaper_clippings/video_clips)

---

*End of Data Capability Map — RIG Surveillance Ecosystem*  
*Compiled from live database inspection, source code analysis, and infrastructure configuration.*  
*Every table, scraper, field, and derived intelligence item documented above represents actual code or schema present in production on Hetzner ($HETZNER_IP) as of 2026-06-22.*
