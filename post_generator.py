"""
LinkedIn Post Generator — Ankit Patel
Uses Groq (Llama 3.1 70B) to generate daily job-hunting posts for a
Senior Data Engineer / Data Platform Lead in Healthcare/Biotech.
"""

from __future__ import annotations

import os
import json
import random
import re
import requests
from datetime import date
from groq import Groq

# -- Profile context -------------------------------------------------------
PROFILE = """
Name: Ankit Patel
Current role: Lead Data Engineer at Tata Consultancy Services (5 years exp)
Target role: Senior Data Engineer / Data Platform Lead
Target industry: Healthcare / Biotech
Key skills: AWS (Glue, Lambda, S3, Redshift, Lake Formation, ECS/EKS),
            Databricks, Apache Spark, PySpark, Delta Lake, dbt, Airflow,
            Terraform, CloudFormation, Docker, GitHub Actions CI/CD,
            LangChain, LLM API integration (Anthropic, OpenAI),
            Kafka, Kinesis, Data Mesh, Data Contracts
Certifications: AWS Certified AI Practitioner, AWS Solutions Architect - Associate,
                AWS Cloud Practitioner
Achievements:
  - 10TB zero-downtime cloud migration, 20% cost reduction
  - 40% ETL runtime reduction on 500M+ daily records
  - 2nd prize GenAI Hackathon (LLMs, LangChain, semantic search)
  - Reusable ETL framework cutting onboarding time by 50%
  - GitHub Actions CI/CD pipelines reducing deployment cycle by 35%
Open to: Senior Data Engineer, Data Platform Lead, or Cloud Data roles
         in Healthcare / Biotech (open to remote/hybrid)
"""

# -- Topic domains - one is picked randomly to focus each post -----------
TOPIC_DOMAINS = [
    {
        "domain": "databricks",
        "label": "Databricks",
        "topics": [
            "Delta Lake ACID transactions and why they matter for healthcare data",
            "Databricks Unity Catalog for data governance in regulated industries",
            "Auto Loader vs COPY INTO for incremental ingestion",
            "Delta Live Tables (DLT) pipelines - declarative ETL in practice",
            "Databricks Photon engine - when it helps and when it doesn't",
            "Z-ordering and liquid clustering for query optimisation",
            "Databricks Workflows vs Apache Airflow - when to use which",
            "Databricks Feature Store for ML pipelines in biotech",
            "Optimising small file problems in Delta Lake",
            "Change Data Feed (CDF) in Delta Lake for CDC pipelines",
            "Delta Sharing for secure cross-team data access",
            "Databricks SQL dashboards for operational analytics",
            "Managing Lakehouse data quality with expectations and alerts",
            "Databricks Repos and CI/CD for governed data projects",
            "Streaming ETL patterns with Auto Loader and Kafka",
            # -- explainer-style topics: map cleanly onto the infographic template --
            "Delta Lake explained simply - what it is and why it exists",
            "Reliable Databricks pipelines - data quality checks that actually catch bad data",
            "End-to-end Databricks Lakehouse architecture, from raw files to dashboards",
            "Medallion architecture explained simply for a non-technical stakeholder",
            "Why Unity Catalog matters - governance for regulated healthcare data",
        ],
    },
    {
        "domain": "aws",
        "label": "AWS",
        "topics": [
            "AWS Glue vs EMR vs Lambda - choosing the right compute for ETL",
            "AWS Lake Formation fine-grained access control for PHI data",
            "S3 lifecycle policies and Intelligent-Tiering for cost optimisation",
            "AWS Glue Data Quality - catching bad data before it hits production",
            "Redshift Spectrum vs Athena - when to query S3 directly",
            "AWS Step Functions for orchestrating multi-step data pipelines",
            "Kinesis Data Streams vs Kafka - real-time ingestion trade-offs",
            "AWS ECS vs EKS for containerised data workloads",
            "CloudFormation vs Terraform for data infrastructure as code",
            "AWS Glue Catalog as a central metadata store",
            "Designing resilient ingestion with EventBridge and Lambda",
            "Amazon Redshift performance tuning for healthcare analytics",
            "AWS Backup and disaster recovery patterns for data platforms",
            "S3 object tagging and lineage for governance at scale",
            "Choosing the right AWS storage layer for analytics workloads",
            # -- explainer-style topics: map cleanly onto the infographic template --
            "Amazon Redshift explained simply - where your data lives for analytics",
            "Reliable AWS data pipelines start with data quality",
            "End-to-end data pipeline on AWS, simple and fully automated",
            "AWS Glue explained simply for a non-technical stakeholder",
            "Why Lake Formation matters for PHI data governance",
        ],
    },
    {
        "domain": "pyspark",
        "label": "PySpark",
        "topics": [
            "PySpark broadcast joins - when and how to use them",
            "Avoiding data skew in PySpark with salting techniques",
            "PySpark UDFs vs Pandas UDFs - performance difference explained",
            "Spark execution plan - how to read and optimise it",
            "Partitioning strategies in PySpark for large-scale ETL",
            "PySpark window functions for time-series healthcare data",
            "Caching and persistence in Spark - .cache() vs .persist()",
            "Spark shuffle - what it is and how to reduce it",
            "Writing efficient PySpark transformations for 500M+ record datasets",
            "PySpark structured streaming for near-real-time pipelines",
            "Optimising joins for large healthcare fact tables",
            "Using dynamic partitions in PySpark for scalable ETL",
            "How to debug slow Spark jobs with UI and plans",
            "Managing stateful streaming jobs in PySpark",
            "Schema evolution strategies in large PySpark pipelines",
            # -- explainer-style topics: map cleanly onto the infographic template --
            "PySpark explained simply - how distributed processing actually works",
            "Reliable PySpark pipelines - catching data quality issues before they scale",
            "End-to-end PySpark ETL pipeline, from raw files to a clean table",
            "Why partitioning strategy matters as your data grows",
        ],
    },
    {
        "domain": "sql",
        "label": "SQL / Analytics Engineering",
        "topics": [
            "Window functions every data engineer should master (RANK, LAG, LEAD)",
            "dbt incremental models - full refresh vs append vs merge strategies",
            "SQL query optimisation patterns for large analytical workloads",
            "CTEs vs subqueries vs temp tables - performance and readability trade-offs",
            "Slowly Changing Dimensions (SCD Type 2) with dbt and Delta Lake",
            "dbt tests and data contracts - enforcing data quality at the model layer",
            "Materialised views in Redshift and Databricks SQL",
            "SQL anti-patterns that kill pipeline performance",
            "Using dbt macros to build reusable SQL components",
            "Designing star schemas for healthcare analytics warehouses",
            "Building reusable semantic layer metrics with dbt",
            "Optimising fact and dimension modelling for BI queries",
            "Data contracts for cross-team analytics handoffs",
            "How to choose between views, materialized views, and tables",
            "Writing readable SQL for high-stakes healthcare reporting",
            # -- explainer-style topics: map cleanly onto the infographic template --
            "dbt explained simply - how a modern analytics engineering workflow works",
            "Reliable analytics starts with data contracts and dbt tests",
            "End-to-end analytics engineering pipeline, from raw tables to a trusted metric",
            "Why a semantic layer matters for cross-team reporting",
        ],
    },
]

# -- Post format rotation -------------------------------------------------
POST_FORMATS = [
    {
        "type": "insight",
        "instruction": (
            "Share a practical technical insight or lesson learned about the given topic. "
            "Write from personal experience. Start with a punchy hook (one bold sentence). "
            "Use short paragraphs (2-3 lines max). End with a question to spark comments."
        ),
    },
    {
        "type": "achievement",
        "instruction": (
            "Highlight one of Ankit's real achievements, tying it to the given topic. "
            "Frame it as 'here's a problem I solved' - the challenge, the approach, "
            "the result. Make it feel human, not like a resume bullet."
        ),
    },
    {
        "type": "industry_take",
        "instruction": (
            "Share a thoughtful, opinionated take on the given topic in the context of "
            "healthcare or biotech data infrastructure. Reference real tools and trade-offs. "
            "Be direct. Avoid buzzwords. Invite debate."
        ),
    },
    {
        "type": "open_to_work",
        "instruction": (
            "Write a genuine, confident 'open to opportunities' post, weaving in the given "
            "technical topic as evidence of Ankit's expertise. Mention target role "
            "(Senior Data Engineer / Data Platform Lead) and healthcare/biotech focus. "
            "Be direct and human. End with a call to connect or share."
        ),
    },
    {
        "type": "concept_explainer",
        "instruction": (
            "Explain the given technical concept clearly for a data engineering audience. "
            "Use an analogy or real-world example. Format as a short explainer with "
            "3-5 key points or steps. Write as someone who has used this in production."
        ),
    },
    {
        "type": "tip",
        "instruction": (
            "Share 3-5 concise, actionable tips about the given topic. "
            "Each tip should be one or two lines. Lead with a strong hook. "
            "End with a CTA (save this, share it, try it today)."
        ),
    },
    {
        "type": "project_spotlight",
        "instruction": (
            "Spotlight a specific project or initiative Ankit worked on that relates to "
            "the given topic. Tell the story: context -> problem -> solution -> impact. "
            "Include real numbers where possible. Keep it authentic."
        ),
    },
    {
        "type": "myth_vs_reality",
        "instruction": (
            "Pick a common misconception or bad practice related to the given topic. "
            "Structure as 'Myth vs Reality' or 'What most people do vs what actually works'. "
            "Be specific and practical. Show real expertise."
        ),
    },
]

HASHTAG_SETS = {
    "insight":           "#DataEngineering #DataPlatform #HealthcareData #TechLeadership",
    "achievement":       "#DataEngineering #CloudMigration #AWS #CareerGrowth #TechLeadership",
    "industry_take":     "#DataEngineering #HealthTech #DataMesh #GenAI #CloudArchitecture",
    "open_to_work":      "#OpenToWork #DataEngineering #AWS #Databricks #HiringNow #HealthcareIT",
    "concept_explainer": "#DataEngineering #LearnInPublic #TechEducation #DataPlatform",
    "tip":               "#DataEngineering #TechTips #LearnInPublic #DataPlatform",
    "project_spotlight": "#DataEngineering #GenAI #Databricks #ProjectShowcase #HealthTech",
    "myth_vs_reality":   "#DataEngineering #BestPractices #DataPlatform #TechTips",
}

# Domain-specific hashtag additions (appended to the base set above)
DOMAIN_HASHTAGS = {
    "databricks": "#Databricks #DeltaLake #ApacheSpark",
    "aws":        "#AWS #CloudEngineering #AWSCloud",
    "pyspark":    "#PySpark #ApacheSpark #BigData",
    "sql":        "#SQL #dbt #AnalyticsEngineering",
}

# Allowed icon names for infographic content - keep in sync with image_icons.py's ICON_KINDS
ALLOWED_ICONS = [
    "check", "cross", "warning", "gear", "shield", "rocket", "bulb",
    "chart", "lock", "target", "database", "star", "magnify", "coin",
    "clock", "refresh", "cloud", "scale", "puzzle", "arrow_up",
]

# JSON schema for LLM output (defined once to avoid format string issues)
JSON_SCHEMA = """{
  "post_text": string,         // short LinkedIn caption (20-50 words, 2-3 lines) - the image carries the content
  "hashtags": string,          // 4-6 hashtags separated by spaces (will be placed on the last line)
  "infographic": {
    "title": string,                 // bold headline, 4-8 words, ALL CAPS, e.g. "RELIABLE PIPELINES START WITH DATA QUALITY"
    "subtitle": string,               // one short supporting line, <=12 words
    "badge": string,                  // 2-4 char label for the corner badge, e.g. "AWS", "PY", "SQL", "DBX"
    "problem_heading": string,        // e.g. "THE REAL PROBLEM"
    "problem_points": [string, string, string, string],  // 4 short pain points, <=6 words each
    "solution_heading": string,       // e.g. "HOW DATA ENGINEERS HANDLE THIS"
    "pipeline_heading": string,       // e.g. "REAL PIPELINE WITH QUALITY CHECKS"
    "pipeline_steps": [{"label": string, "icon": string}, ...],  // 4-5 steps, label <=2 words, icon from the allowed list below
    "why_heading": string,            // e.g. "WHY THIS MATTERS"
    "why_matters": [{"title": string, "desc": string, "icon": string}, ...],  // exactly 4 items, title <=3 words, desc <=6 words
    "mindset_heading": string,        // e.g. "KEY MINDSET OF A DATA ENGINEER"
    "mindset_before": string,         // <=8 words, the naive/common approach
    "mindset_after": string,          // <=8 words, what strong engineers actually do
    "simple_words_heading": string,   // usually "IN SIMPLE WORDS"
    "simple_words_chain": [string, string],  // 2 short phrases, <=2 words each, forming a "X -> Y" takeaway
    "tagline": string                 // short closing line, <=8 words, e.g. "Better data. Better insights. Better impact."
  },
  "explanation_slide": {
    "needed": boolean,                // true ONLY when Slide 1 has technical steps, concepts, or trade-offs that benefit from a clear Slide 2 breakdown; false for simple/self-contained posts (e.g. open_to_work, brief takes)
    "title": string,                  // bold Slide 2 headline, 3-7 words, ALL CAPS, e.g. "HOW EACH STEP WORKS"
    "subtitle": string,               // one-line bridge from Slide 1, <=14 words
    "items": [                        // 3-5 items explaining Slide 1's steps, concepts, or comparisons (leave [] if needed is false)
      {
        "label": string,              // short concept/step name matching Slide 1, <=4 words
        "detail": string,             // clear plain-English explanation, 1-2 short sentences, <=28 words
        "example": string             // optional concrete tool/config/real-world example, <=14 words (or "")
      }
    ],
    "takeaway": string                // practical rule of thumb closing Slide 2, <=16 words
  }
}"""

ICON_HINT = ", ".join(ALLOWED_ICONS)


# -- Visual template & theme rotation -------------------------------------
VISUAL_TEMPLATES = [
    "infographic_vertical",
    "pipeline_blueprint",
    "myth_vs_reality",
    "numbered_playbook",
    "bento_grid",
    "spotlight_card",
]

VISUAL_THEMES = ["domain", "ocean", "emerald", "violet", "amber", "crimson"]

FORMAT_TEMPLATE_AFFINITY = {
    "myth_vs_reality":   ["myth_vs_reality", "bento_grid", "spotlight_card"],
    "concept_explainer": ["pipeline_blueprint", "infographic_vertical", "bento_grid"],
    "tip":               ["numbered_playbook", "bento_grid", "infographic_vertical"],
    "project_spotlight": ["pipeline_blueprint", "spotlight_card", "numbered_playbook"],
    "achievement":       ["spotlight_card", "numbered_playbook", "bento_grid"],
    "industry_take":     ["spotlight_card", "myth_vs_reality", "bento_grid"],
    "open_to_work":      ["spotlight_card", "bento_grid", "numbered_playbook"],
    "insight":           ["bento_grid", "spotlight_card", "infographic_vertical"],
}


def get_available_models(api_key: str) -> list:
    """
    Fetch available models from Groq API.
    Returns a list of model objects.
    """
    url = "https://api.groq.com/openai/v1/models"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()
        data = response.json()
        return data.get("data", [])
    except requests.exceptions.RequestException as e:
        print(f"Error fetching models from Groq API: {e}")
        return []


# Known-good Groq chat/text models, in priority order. This list is the
# primary source of truth - we no longer trust "first model returned by
# /models" because that list also contains whisper/tts/guard/vision-preview
# or heavy reasoning models that either can't do plain chat JSON output,
# burn max_tokens on thinking traces, or require separate terms acceptance.
PREFERRED_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-70b-versatile",
    "llama3-70b-8192",
    "mixtral-8x7b-32768",
    "llama-3.1-8b-instant",
    "llama3-8b-8192",
    "gemma2-9b-it",
]

# Substrings that mark a model as unsuitable for this plain-text/JSON task
# (audio, moderation/guard, vision-only, embeddings, TTS, or reasoning models
# that consume max_tokens with hidden thinking output and truncate JSON).
_EXCLUDE_SUBSTRINGS = [
    "whisper", "tts", "guard", "vision", "image", "multimodal",
    "embed", "moderation", "prompt-guard",
    "gpt-oss", "deepseek-r1", "qwq", "reasoning", "orpheus", "playai",
    "compound",
]


def _usable_model_ids(models: list) -> list:
    """Filter the raw /models response down to plain chat/text models,
    dropping audio/vision/guard/embedding models that aren't relevant here
    and often need separate terms acceptance on Groq's console."""
    ids = []
    for m in models:
        mid = m.get("id", "")
        if not mid:
            continue
        if any(bad in mid.lower() for bad in _EXCLUDE_SUBSTRINGS):
            continue
        ids.append(mid)
    return ids


def select_model_candidates(api_key: str) -> list:
    """
    Build an ordered list of model IDs to try, most-preferred first.
    Never returns an empty list - always ends with the PREFERRED_MODELS
    list as a hardcoded safety net, in case the /models call itself fails.
    """
    available = set(_usable_model_ids(get_available_models(api_key)))

    candidates = []
    # 1. Preferred models that Groq confirms are currently available.
    for m in PREFERRED_MODELS:
        if m in available and m not in candidates:
            candidates.append(m)
    # 2. Any other usable (non-audio/vision/guard) model Groq lists, in case
    #    all of our hardcoded preferences have since been deprecated.
    for m in available:
        if m not in candidates:
            candidates.append(m)
    # 3. Hardcoded safety net, even if the /models call failed entirely or
    #    returned nothing usable - chat.completions.create will simply 404
    #    on a truly-gone model and we move to the next candidate.
    for m in PREFERRED_MODELS:
        if m not in candidates:
            candidates.append(m)

    return candidates


def select_best_model(api_key: str) -> str:
    """Back-compat single-model getter (kept for any external callers) -
    returns the top candidate. generate_post() itself now tries the full
    candidate list with retries rather than trusting a single model."""
    return select_model_candidates(api_key)[0]


def call_groq_with_fallback(client, model_candidates: list, **create_kwargs):
    """
    Try each candidate model in order until one succeeds. Handles the
    real-world Groq failure modes we've hit: a model being decommissioned,
    a model requiring separate terms acceptance on the console, a model
    rejecting response_format, or a model being temporarily unavailable.
    Raises the last error if every candidate fails.
    """
    last_error = None
    for i, model in enumerate(model_candidates):
        try:
            response = client.chat.completions.create(model=model, **create_kwargs)
            if i > 0:
                print(f"✓ Used fallback model: {model}")
            return response, model
        except Exception as e:
            msg = str(e).lower()
            # If the model rejects JSON response_format, retry once without it.
            if "response_format" in create_kwargs and (
                "response_format" in msg or "json_object" in msg or "json mode" in msg
            ):
                try:
                    retry_kwargs = {k: v for k, v in create_kwargs.items() if k != "response_format"}
                    response = client.chat.completions.create(model=model, **retry_kwargs)
                    print(f"✓ Used model '{model}' without response_format")
                    return response, model
                except Exception as e2:
                    e = e2
                    msg = str(e).lower()

            reason = "error"
            if "decommission" in msg or "deprecat" in msg:
                reason = "decommissioned"
            elif "terms" in msg or "accept" in msg or "consent" in msg:
                reason = "needs terms acceptance"
            elif "not found" in msg or "does not exist" in msg or "404" in msg:
                reason = "not available"
            elif "rate limit" in msg or "429" in msg:
                reason = "rate limited"
            print(f"⚠ Model '{model}' failed ({reason}): {e}")
            last_error = e
            continue

    raise RuntimeError(
        f"All {len(model_candidates)} candidate models failed. Last error: {last_error}"
    )


def load_used_topics(path="used_topics.json"):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return []


def save_used_topic(
    format_type,
    domain,
    topic,
    path="used_topics.json",
    visual_template: str | None = None,
    visual_theme: str | None = None,
):
    topics = load_used_topics(path)
    entry = {
        "type": format_type,
        "domain": domain,
        "topic": topic,
        "date": str(date.today()),
    }
    if visual_template:
        entry["visual_template"] = visual_template
    if visual_theme:
        entry["visual_theme"] = visual_theme
    topics.append(entry)
    # Keep last 40 entries
    topics = topics[-40:]
    with open(path, "w") as f:
        json.dump(topics, f, indent=2)


def pick_format(used_topics):
    """Pick a format not used in the last 6 posts."""
    recent_types = [t["type"] for t in used_topics[-6:]]
    available = [f for f in POST_FORMATS if f["type"] not in recent_types]
    if not available:
        available = POST_FORMATS
    return random.choice(available)


def pick_visual_template(used_topics, format_type: str | None = None) -> str:
    """Pick a visual template not used in the last 3 posts, preferring affinity."""
    recent_templates = [
        t.get("visual_template") for t in used_topics[-3:] if t.get("visual_template")
    ]
    preferred = [
        tpl for tpl in FORMAT_TEMPLATE_AFFINITY.get(format_type or "", [])
        if tpl not in recent_templates
    ]
    if preferred:
        return random.choice(preferred)
    available = [tpl for tpl in VISUAL_TEMPLATES if tpl not in recent_templates]
    return random.choice(available or VISUAL_TEMPLATES)


def pick_visual_theme(used_topics) -> str:
    """Pick a color theme variant not used in the last 2 posts."""
    recent_themes = [
        t.get("visual_theme") for t in used_topics[-2:] if t.get("visual_theme")
    ]
    available = [th for th in VISUAL_THEMES if th not in recent_themes]
    return random.choice(available or VISUAL_THEMES)


def pick_hashtags(format_type: str, domain: str) -> str:
    """Return a compact hashtag set suitable for the post."""
    base_tags = HASHTAG_SETS.get(format_type, HASHTAG_SETS["insight"]).split()
    domain_tags = DOMAIN_HASHTAGS.get(domain.lower(), "").split()
    tags = (base_tags + domain_tags)[:6]
    return " ".join(tags)


def pick_domain_and_topic(used_topics):
    """
    Pick a domain, then a topic within it.
    - Avoids repeating the same domain 2 posts in a row.
    - Avoids repeating a specific topic seen in the last 40 posts.
    """
    recent_domains = [t.get("domain") for t in used_topics[-2:]]
    recent_topics  = {t.get("topic") for t in used_topics[-40:]}

    # Filter out the domain used in the last 2 posts if possible
    available_domains = [d for d in TOPIC_DOMAINS if d["domain"] not in recent_domains]
    if not available_domains:
        available_domains = TOPIC_DOMAINS

    domain = random.choice(available_domains)

    # Filter out recently used specific topics
    available_topics = [t for t in domain["topics"] if t not in recent_topics]
    if not available_topics:
        available_topics = domain["topics"]

    topic = random.choice(available_topics)
    return domain, topic


def sanitize_text(s: str, default_hashtags: str = "") -> str:
    """Compatibility wrapper used by the existing tests."""
    if not s:
        return ""
    return sanitize_post_text(s, default_hashtags or "#DataEngineering #DataPlatform")


def sanitize_post_text(s: str, default_hashtags: str) -> str:
    """Sanitize raw model output into a LinkedIn-ready post text.

    - Remove reasoning blocks and zero-width characters
    - Remove fenced code blocks and markdown styling
    - Strip malformed JSON wrappers, duplicate post_text chunks, and stray braces/quotes
    - Preserve intentional line breaks while collapsing excess blank lines
    - Ensure 4-6 hashtags sit cleanly on the last line
    - Cap caption body length at 80 words so the graphic stays the hero
    """
    if not s:
        return ""

    s = strip_reasoning_blocks(s)
    # Strip invisible zero-width chars that caused blank previews in post_history
    s = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", s)
    s = s.strip()
    s = s.replace("\\n", "\n").replace('\\"', '"').replace("\\'", "'")

    # Remove fenced code blocks ``` ``` and ```lang
    s = re.sub(r"```[\s\S]*?```", "", s)
    s = re.sub(r"`", "", s)
    s = s.replace("**", "")

    # Drop common malformed JSON wrappers repeatedly produced by models.
    s = re.sub(r'(?s)^\s*\{\s*"?post_text"?\s*:\s*', '', s, count=1)
    s = re.sub(r'(?s)\{\s*"?post_text"?\s*:\s*', '', s)
    s = re.sub(r'(?s)\{\s*"?image_prompt"?\s*:\s*', '', s)
    s = re.sub(r'(?s)\{\s*"?hashtags"?\s*:\s*', '', s)
    s = re.sub(r'(?s)\s*\}\s*$', '', s)
    s = re.sub(r'(?s)\s*"\s*\}\s*', '', s)

    # Drop any leftover curly braces from leaked JSON fragments
    s = s.replace("{", "").replace("}", "")

    # Trim stray leading/trailing quotes/brackets caused by mixed JSON and text output.
    s = re.sub(r'(?s)^\s*[\[]+', '', s)
    s = re.sub(r'(?s)[\]]+\s*$', '', s)
    s = re.sub(r'(?s)^\s*[\"\']+', '', s)
    s = re.sub(r'(?s)[\"\']+\s*$', '', s)

    # Drop leftover wrapper labels like "Title:" / "Caption:" at the very start
    s = re.sub(r'(?im)^\s*(title|caption|post)\s*:\s*', '', s)

    # Extract hashtags (deduplicated, preserving order) and remove from body
    seen_tags = set()
    tags = []
    for t in re.findall(r"(?:#\w[\w-]*)", s):
        tl = t.lower()
        if tl not in seen_tags:
            seen_tags.add(tl)
            tags.append(t)
    body = re.sub(r"(?:#\w[\w-]*)", "", s)

    # Prefer model hashtags only if count is 4-6; otherwise fall back
    if 4 <= len(tags) <= 6:
        hashtags_line = " ".join(tags)
    else:
        default_tags = re.findall(r"(?:#\w[\w-]*)", default_hashtags or "")
        dedup_defaults = []
        seen_def = set()
        for t in default_tags:
            if t.lower() not in seen_def:
                seen_def.add(t.lower())
                dedup_defaults.append(t)
        hashtags_line = " ".join(dedup_defaults[:6]) if dedup_defaults else (default_hashtags or "").strip()

    # Preserve intentional line breaks while normalizing horizontal whitespace
    cleaned_lines = [re.sub(r"[ \t]+", " ", line).strip() for line in body.splitlines()]
    body = "\n".join(cleaned_lines)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()

    # Keep captions concise and visually oriented (cap at 80 words)
    words = body.split()
    if len(words) > 80:
        truncated = " ".join(words[:80])
        m = re.search(r"(.+[\.\!\?])\s+[^\.\!\?]*$", truncated)
        body = m.group(1) if m else truncated

    if not body:
        return hashtags_line
    return body.rstrip() + "\n\n" + hashtags_line


def build_fallback_caption(topic: str, domain_label: str, fmt_type: str) -> str:
    """Safe non-empty caption if the LLM returns blank/malformed post_text."""
    short_topic = topic.split(" - ")[0].split(" – ")[0].strip()
    if fmt_type == "open_to_work":
        return (
            f"{short_topic} — one of the core areas I focus on in Healthcare & Biotech data platforms.\n"
            f"Open to Senior Data Engineer and Data Platform Lead roles."
        )
    return (
        f"{short_topic}.\n"
        f"Here is a quick {domain_label} breakdown of why it matters and how it works in production."
    )



def strip_reasoning_blocks(s: str) -> str:
    """Remove <think>...</think> / <reasoning>...</reasoning> style blocks that
    some Groq reasoning models (e.g. deepseek-r1-distill, qwen) prepend to
    their answer. Handles the normal closed-tag case and also the case where
    the tag is left unclosed (model streamed reasoning but never emitted the
    closing tag) - in that case we cut everything up to the last such
    opening tag, since real content never follows it.
    """
    if not s:
        return s

    # Closed blocks: <think>...</think>, <thinking>...</thinking>, <reasoning>...</reasoning>
    s = re.sub(r"(?is)<\s*(think|thinking|reasoning)\s*>.*?<\s*/\s*\1\s*>", "", s)

    # Unclosed opening tag with no matching close - drop everything from the
    # last occurrence of the tag onward is wrong (content may follow); instead
    # drop from the tag to the next blank-line-separated block, or if none,
    # drop the tag itself and everything before the first '{' that follows it
    # (since our expected output is always JSON).
    def _drop_unclosed(match):
        tail = s[match.end():]
        brace = tail.find("{")
        return tail[brace:] if brace != -1 else ""

    m = re.search(r"(?is)<\s*(think|thinking|reasoning)\s*>", s)
    if m:
        s = s[:m.start()] + _drop_unclosed(m)

    return s.strip()


def extract_json_string_value(s: str, field: str) -> str | None:
    """Extract a JSON string field value from malformed model output."""
    pattern = rf'"{field}"\s*:\s*"((?:\\.|[^"\\])*)"'
    match = re.search(pattern, s)
    if not match:
        return None
    try:
        return json.loads(f'"{match.group(1)}"')
    except Exception:
        return None


def _extract_json_string_array(s: str, field: str) -> list[str] | None:
    """Recover a JSON array of strings from partially truncated output."""
    match = re.search(rf'"{field}"\s*:\s*\[(.*?)\]', s, re.DOTALL)
    if not match:
        return None
    items = []
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"', match.group(1)):
        try:
            items.append(json.loads(f'"{m.group(1)}"'))
        except Exception:
            continue
    return items or None


def _recover_partial_infographic(s: str) -> dict | None:
    """Best-effort recovery of infographic fields from truncated JSON."""
    info = {}
    str_fields = (
        "title", "subtitle", "badge", "problem_heading", "solution_heading",
        "pipeline_heading", "why_heading", "mindset_heading", "mindset_before",
        "mindset_after", "simple_words_heading", "tagline",
    )
    # Search inside the "infographic" slice if present so top-level keys don't collide.
    idx = s.find('"infographic"')
    scope = s[idx:] if idx != -1 else s

    for f in str_fields:
        val = extract_json_string_value(scope, f)
        if val:
            info[f] = val
    for lf in ("problem_points", "simple_words_chain"):
        arr = _extract_json_string_array(scope, lf)
        if arr:
            info[lf] = arr
    return info or None


def extract_json_from_text(s: str) -> str | None:
    """Try to extract a JSON object substring from a model response.

    Handles markdown code fences, surrounding prose, and partial/truncated JSON
    (recovering post_text, hashtags, and available infographic fields).
    """
    if not s:
        return None

    candidate = s.strip()
    # Strip ```json ... ``` or ``` ... ``` fences if present
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", candidate, re.IGNORECASE)
    if fence:
        candidate = fence.group(1).strip()

    # First try direct parse
    try:
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return json.dumps(parsed)
    except Exception:
        pass

    # Next try the outermost { ... } substring (handles prose before/after JSON)
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(candidate[start : end + 1])
            if isinstance(parsed, dict):
                return json.dumps(parsed)
        except Exception:
            pass

    # Fallback: recover individual fields from malformed or truncated JSON
    recovered = {}
    for field in ("post_text", "hashtags"):
        value = extract_json_string_value(candidate, field)
        if value is not None:
            recovered[field] = value

    partial_info = _recover_partial_infographic(candidate)
    if partial_info:
        recovered["infographic"] = partial_info

    if recovered:
        return json.dumps(recovered)

    return None


# -- Infographic fallback content ------------------------------------------
# Used to fill in any field the model leaves out or gets wrong, so the
# renderer never receives a broken/incomplete infographic payload.

DOMAIN_PIPELINE_DEFAULTS = {
    "databricks": [
        {"label": "Raw Data", "icon": "database"}, {"label": "Bronze", "icon": "gear"},
        {"label": "Silver", "icon": "refresh"}, {"label": "Gold", "icon": "chart"},
    ],
    "aws": [
        {"label": "Amazon S3", "icon": "database"}, {"label": "Lambda", "icon": "gear"},
        {"label": "Glue", "icon": "refresh"}, {"label": "Redshift", "icon": "database"},
        {"label": "Analytics", "icon": "chart"},
    ],
    "pyspark": [
        {"label": "Extract", "icon": "database"}, {"label": "Transform", "icon": "gear"},
        {"label": "Optimize", "icon": "refresh"}, {"label": "Load", "icon": "chart"},
    ],
    "sql": [
        {"label": "Source", "icon": "database"}, {"label": "Model", "icon": "gear"},
        {"label": "Test", "icon": "check"}, {"label": "Serve", "icon": "chart"},
    ],
}

DOMAIN_BADGE = {"databricks": "DBX", "aws": "AWS", "pyspark": "PY", "sql": "SQL"}


def build_fallback_infographic(topic: str, domain_key: str, domain_label: str, fmt_type: str) -> dict:
    """A complete, safe-to-render infographic payload built from the topic alone.
    Used to fill any gaps left by the model's JSON output."""
    short_topic = topic.split(" - ")[0].split(" – ")[0]
    return {
        "title": short_topic.upper(),
        "subtitle": f"A practical look for data engineers working with {domain_label}",
        "badge": DOMAIN_BADGE.get(domain_key, domain_label[:4].upper()),
        "problem_heading": "THE REAL PROBLEM",
        "problem_points": [
            "Inconsistent or messy inputs", "Manual, error-prone steps",
            "Hard to scale reliably", "Costly to fix downstream",
        ],
        "solution_heading": "HOW DATA ENGINEERS HANDLE THIS",
        "pipeline_heading": f"A REAL {domain_label.upper()} WORKFLOW",
        "pipeline_steps": DOMAIN_PIPELINE_DEFAULTS.get(domain_key, DOMAIN_PIPELINE_DEFAULTS["sql"]),
        "why_heading": "WHY THIS MATTERS",
        "why_matters": [
            {"title": "Builds Trust", "desc": "Stakeholders trust the data", "icon": "shield"},
            {"title": "Saves Time", "desc": "Less rework, fewer re-runs", "icon": "clock"},
            {"title": "Cost Efficient", "desc": "Less wasted compute & storage", "icon": "coin"},
            {"title": "Scales Well", "desc": "Holds up as data grows", "icon": "chart"},
        ],
        "mindset_heading": "KEY MINDSET OF A DATA ENGINEER",
        "mindset_before": "Anyone can move data around.",
        "mindset_after": "Great engineers build systems that hold up.",
        "simple_words_heading": "IN SIMPLE WORDS",
        "simple_words_chain": [domain_label, "Reliable Data"],
        "tagline": "Better data. Better insights. Better impact.",
    }


def _sanitize_icon(icon) -> str:
    if isinstance(icon, str) and icon.lower() in ALLOWED_ICONS:
        return icon.lower()
    return "check"


def merge_infographic(parsed_info, topic: str, domain_key: str, domain_label: str, fmt_type: str) -> dict:
    """Merge the model's infographic JSON over a safe fallback, field by field."""
    fallback = build_fallback_infographic(topic, domain_key, domain_label, fmt_type)
    info = parsed_info if isinstance(parsed_info, dict) else {}

    def s(key, maxlen=None):
        v = info.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()[:maxlen] if maxlen else v.strip()
        return fallback[key]

    out = {
        "title": s("title", 70),
        "subtitle": s("subtitle", 90),
        "badge": s("badge", 4).upper(),
        "problem_heading": s("problem_heading", 40),
        "solution_heading": s("solution_heading", 50),
        "pipeline_heading": s("pipeline_heading", 60),
        "why_heading": s("why_heading", 30),
        "mindset_heading": s("mindset_heading", 50),
        "mindset_before": s("mindset_before", 60),
        "mindset_after": s("mindset_after", 70),
        "simple_words_heading": s("simple_words_heading", 30),
        "tagline": s("tagline", 70),
    }

    pts = info.get("problem_points")
    if isinstance(pts, list) and len(pts) >= 3:
        out["problem_points"] = [str(p)[:60] for p in pts[:4]]
    else:
        out["problem_points"] = fallback["problem_points"]

    steps = info.get("pipeline_steps")
    if isinstance(steps, list) and len(steps) >= 3:
        out["pipeline_steps"] = [
            {"label": str(st.get("label", "Step"))[:16], "icon": _sanitize_icon(st.get("icon"))}
            for st in steps[:5] if isinstance(st, dict)
        ] or fallback["pipeline_steps"]
    else:
        out["pipeline_steps"] = fallback["pipeline_steps"]

    why = info.get("why_matters")
    if isinstance(why, list) and len(why) >= 3:
        out["why_matters"] = [
            {"title": str(w.get("title", ""))[:24], "desc": str(w.get("desc", ""))[:40],
             "icon": _sanitize_icon(w.get("icon"))}
            for w in why[:4] if isinstance(w, dict)
        ] or fallback["why_matters"]
    else:
        out["why_matters"] = fallback["why_matters"]

    chain = info.get("simple_words_chain")
    if isinstance(chain, list) and len(chain) >= 2:
        out["simple_words_chain"] = [str(c)[:16] for c in chain[:2]]
    else:
        out["simple_words_chain"] = fallback["simple_words_chain"]

    return out


def merge_explanation_slide(parsed_exp) -> dict:
    """Validate optional Slide 2 explanation payload.

    Only marks `needed=True` when the model explicitly requests it AND provides
    at least 2 valid explanation items — never invents filler Slide 2s.
    """
    if not isinstance(parsed_exp, dict) or parsed_exp.get("needed") is not True:
        return {"needed": False, "title": "", "subtitle": "", "items": [], "takeaway": ""}

    raw_items = parsed_exp.get("items")
    items = []
    if isinstance(raw_items, list):
        for it in raw_items[:5]:
            if not isinstance(it, dict):
                continue
            label = str(it.get("label") or "").strip()[:48]
            detail = str(it.get("detail") or "").strip()[:220]
            example = str(it.get("example") or "").strip()[:110]
            if label and detail:
                items.append({"label": label, "detail": detail, "example": example})

    if len(items) < 2:
        return {"needed": False, "title": "", "subtitle": "", "items": [], "takeaway": ""}

    return {
        "needed": True,
        "title": str(parsed_exp.get("title") or "HOW IT ACTUALLY WORKS").strip()[:64],
        "subtitle": str(parsed_exp.get("subtitle") or "A closer look at the concepts in Slide 1").strip()[:110],
        "items": items,
        "takeaway": str(parsed_exp.get("takeaway") or "").strip()[:120],
    }


def generate_post(api_key: str) -> dict:
    # Build an ordered list of models to try (see call_groq_with_fallback below)
    model_candidates = select_model_candidates(api_key)

    client = Groq(api_key=api_key)

    used   = load_used_topics()
    fmt    = pick_format(used)
    domain, topic = pick_domain_and_topic(used)
    visual_template = pick_visual_template(used, fmt["type"])
    visual_theme    = pick_visual_theme(used)

    default_hashtags = pick_hashtags(fmt["type"], domain["domain"])

    system_prompt = f"""You are a LinkedIn ghostwriter and infographic content designer specialising in data engineering and cloud careers.
You produce two things for each post: (1) a short LinkedIn caption, and (2) the structured content for a premium, multi-section
LinkedIn infographic image (think: bold headline banner, "the real problem" section with pain points, a pipeline/flow diagram
with 4-5 labeled steps, a "why this matters" card grid, a "key mindset" before/after comparison, and an "in simple words" closing
banner — the exact style of a polished AWS/Databricks explainer carousel graphic).
Write in first person as Ankit Patel where the caption calls for it.
The image is the primary content — keep the caption extremely short: 20-50 words, 2-3 short lines max, no long explanations.
Do not ask the audience to comment, like, share, or follow. Keep it professional and self-contained.

Every field in the "infographic" object must be filled in and specific to today's topic — write like an engineer who has actually
used this in production, with concrete tool/API/config names where relevant. Keep every field within its stated word limit so it
fits its box in the layout. For every "icon" field, choose ONLY from this exact list: {ICON_HINT}.

Candidate profile:
{PROFILE}
"""

    # Build user prompt with proper handling of the JSON schema
    user_prompt = f"""Today's post format: {fmt['type']}
Today's technical topic: {topic}
Topic domain: {domain['label']}

Caption instructions: {fmt['instruction']}
Keep the caption to a short headline + one takeaway — the infographic image carries the actual explanation, not the caption.
Do not include audience engagement prompts such as comments, follows, shares, DM me, or 'let me know'.

Tie every infographic field to the specific topic above — no generic filler. Follow the word/item-count limits in the schema exactly
so the layout doesn't overflow. pipeline_steps should reflect a real, ordered technical flow for this topic (e.g. real AWS/Databricks/
Spark/SQL service or step names). why_matters must have exactly 4 items.

Optional Slide 2 (`explanation_slide`):
- Set `needed: true` ONLY when Slide 1 introduces technical steps, architectures, concepts, or myth-vs-reality claims that genuinely benefit from short, concrete explanations + examples on a second image.
- Set `needed: false` (and `items: []`) when Slide 1 is already self-explanatory (e.g., short `open_to_work`, brief opinion, or straightforward achievement highlight).
- When `needed: true`, make each `items` entry directly explain a step or concept shown on Slide 1 with real engineering specifics.

IMPORTANT: Output JSON only (no surrounding text, no markdown fences). The JSON schema must be:
{JSON_SCHEMA}

Use the hashtags provided earlier if helpful: {default_hashtags}
"""

    response, model = call_groq_with_fallback(
        client,
        model_candidates,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.85,
        max_tokens=2800,
        response_format={"type": "json_object"},
    )

    raw = (response.choices[0].message.content or "").strip()
    raw = strip_reasoning_blocks(raw)

    # Try to parse structured JSON from the model
    parsed = None
    post_text = None
    hashtags = None
    infographic_raw = None
    explanation_raw = None

    json_str = extract_json_from_text(raw)
    if json_str:
        try:
            parsed = json.loads(json_str)
            post_text = parsed.get("post_text")
            hashtags = parsed.get("hashtags")
            infographic_raw = parsed.get("infographic")
            explanation_raw = parsed.get("explanation_slide")
        except Exception:
            parsed = None

    if not parsed:
        # Fallback: treat entire response as post_text
        post_text = raw
        hashtags = None
        infographic_raw = None
        explanation_raw = None

    # Sanitize post_text and guarantee a non-empty caption body
    final_hashtags = hashtags if isinstance(hashtags, str) and hashtags.strip() else default_hashtags
    post_text_sanitized = sanitize_post_text(post_text or "", final_hashtags)
    body_only = re.sub(r"(?:#\w[\w-]*)", "", post_text_sanitized).strip()
    if len(body_only.split()) < 4:
        fallback_body = build_fallback_caption(topic, domain["label"], fmt["type"])
        post_text_sanitized = sanitize_post_text(fallback_body, final_hashtags)

    # Keep the normalized hashtags line consistent with post_text
    tag_matches = re.findall(r"(?:#\w[\w-]*)", post_text_sanitized)
    if tag_matches:
        final_hashtags = " ".join(tag_matches[:6])

    # Merge model infographic content over a safe fallback so the renderer
    # always gets a complete, on-topic payload even on partial LLM output.
    infographic = merge_infographic(infographic_raw, topic, domain["domain"], domain["label"], fmt["type"])
    explanation_slide = merge_explanation_slide(explanation_raw)

    save_used_topic(
        fmt["type"],
        domain["domain"],
        topic,
        visual_template=visual_template,
        visual_theme=visual_theme,
    )

    result = {
        "text": post_text_sanitized,
        "format_type": fmt["type"],
        "domain": domain["label"],
        "topic": topic,
        "date": str(date.today()),
        "model_used": model,
        "visual_template": visual_template,
        "visual_theme": visual_theme,
        "hashtags": final_hashtags,
        "infographic": infographic,
        "explanation_slide": explanation_slide,
        "raw_llm": raw,
    }

    return result


if __name__ == "__main__":
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable not set")

    result = generate_post(api_key)
    print(f"\n{'='*60}")
    print(f"Format  : {result['format_type']}")
    print(f"Domain  : {result['domain']}")
    print(f"Topic   : {result['topic']}")
    print(f"Visual  : {result['visual_template']} ({result['visual_theme']})")
    print(f"Date    : {result['date']}")
    print(f"Model   : {result['model_used']}")
    print(f"{'='*60}\n")
    print(result["text"])

    # Save post for the poster script to pick up
    with open("today_post.json", "w") as f:
        json.dump(result, f, indent=2)
    print("\n✓ Saved to today_post.json")
