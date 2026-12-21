# LinkedIn Daily Post Bot — Ankit Patel

Automatically generates and publishes a LinkedIn post **every 5 days at 6:30 AM IST** (`0 1 */5 * *` UTC) via GitHub Actions, powered by **Groq** and a **rotating multi-template visual generator**.

Tailored for Senior Data Engineer / Data Platform Lead roles in Healthcare & Biotech.

---

## File Structure

```
.
├── post_generator.py              # Generates caption + structured infographic JSON via Groq
├── image_generator.py             # Renders 6 distinct visual templates with matplotlib
├── image_icons.py                 # Pure-matplotlib vector icon library (20 icons)
├── linkedin_poster.py             # Uploads PNG, publishes UGC post, adds first comment
├── analytics.py                   # Fetches post engagement stats (last 30 days)
├── notify.py                      # Writes WEEKLY_REPORT.md, FAILURE_REPORT.md, expiry_warning.txt
├── requirements.txt
├── tests/
│   ├── test_post_generator.py
│   └── test_image_generator.py
└── .github/workflows/
    ├── daily_post.yml             # Every-5-days posting pipeline
    └── weekly_analytics.yml       # Monday 9:30 AM IST analytics summary
```

Generated state/report files committed by Actions: `used_topics.json`, `post_history.json`, `today_post.json`, `post_image.png`, optional `post_image_2.png`, `analytics_report.json`, `token_meta.json`, `WEEKLY_REPORT.md`, `FAILURE_REPORT.md`, and `expiry_warning.txt`.

---

## Rotating Visual Templates & Themes

Every post rotates through **6 distinct layouts** (avoiding the last 3 used templates, with format affinity) and **6 color themes** (`domain`, `ocean`, `emerald`, `violet`, `amber`, `crimson`) so your feed never looks repetitive. When a post benefits from extra context (steps, architecture, or myth-vs-reality breakdowns), a matching **Slide 2 explanation image (`post_image_2.png`)** is automatically generated and attached to the same LinkedIn post in the same theme and aspect ratio.

| Template | Layout & Aspect Ratio | Best For |
|---|---|---|
| `infographic_vertical` | Classic tall explainer (`10 × 14.8`, light) | Deep concept explainers & tips |
| `pipeline_blueprint` | Dark-mode architecture blueprint (`12 × 7.2`, landscape) | Pipelines, architecture, project spotlights |
| `myth_vs_reality` | Split-screen comparison with `VS` badge (`11.5 × 8.2`, landscape) | Myth vs Reality & opinion takes |
| `numbered_playbook` | Warm editorial `01–04` cheat sheet (`10 × 12.2`, portrait) | Actionable tips & step-by-step guides |
| `bento_grid` | Modern square bento-box dashboard (`11 × 11`, square) | Insights, comparisons & summaries |
| `spotlight_card` | Minimalist dark executive takeaway (`10.8 × 10.8`, square) | Open to work, achievements & hot takes |

---

## Post Format & Domain Rotation

- **8 formats** (never repeats within last 6 posts): `insight`, `achievement`, `industry_take`, `open_to_work`, `concept_explainer`, `tip`, `project_spotlight`, `myth_vs_reality`.
- **4 technical domains** (never repeats within last 2 posts; topics not repeated within last 40): `Databricks`, `AWS`, `PySpark`, `SQL / Analytics Engineering`.
- **Groq model selection**: prefers reliable chat/JSON models (`llama-3.3-70b-versatile`, `llama-3.1-70b-versatile`, etc.), excludes audio/vision/guard/reasoning models (such as `gpt-oss` and `deepseek-r1`), uses JSON mode with automatic fallback, and recovers partial fields if output is ever truncated.

---

## Setup

### GitHub Secrets

In **Settings → Secrets and variables → Actions**, add:

| Secret | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Yes | API key from https://console.groq.com |
| `LINKEDIN_ACCESS_TOKEN` | Yes | 60-day OAuth token (`openid`, `profile`, `w_member_social`) |
| `LINKEDIN_PERSON_URN` | Yes (fallback) | `urn:li:person:YOUR_ID` |

> **Note on Token Expiry:** LinkedIn access tokens expire every 60 days. Update `LINKEDIN_ACCESS_TOKEN` in GitHub Secrets and reset `token_meta.json` (`{"issued_date": "YYYY-MM-DD"}`) after renewing so `expiry_warning.txt` stays accurate.

> **Note on Analytics:** LinkedIn's `/v2/socialActions` endpoint requires appropriate API product permissions; if unauthorized, `analytics.py` logs the HTTP status code and records `0`s safely while reporting `N/A (no engagement data yet)` as the best format.

---

## Running Locally & Testing

```bash
pip install -r requirements.txt

# Run tests
pytest

# Generate a post + preview its image locally
export GROQ_API_KEY=your_key_here
python post_generator.py
python -c "import json, image_generator; image_generator.get_image_for_post(json.load(open('today_post.json')), 'post_image.png')"

# Publish (requires LinkedIn token)
export LINKEDIN_ACCESS_TOKEN=your_token_here
export LINKEDIN_PERSON_URN=urn:li:person:YOUR_ID
python linkedin_poster.py
```

---

## Monitoring (Repo-Based)

- **`FAILURE_REPORT.md`** — automatically created on workflow failure and deleted on the next successful run.
- **`WEEKLY_REPORT.md`** — updated every Monday with 30-day engagement metrics and format breakdown.
- **`expiry_warning.txt`** — created when `token_meta.json` indicates the token is within 7 days of expiry (or expired).
