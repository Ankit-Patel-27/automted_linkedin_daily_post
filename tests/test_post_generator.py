import json
import sys
import types

# Allow running unit tests even in environments where groq isn't installed
if "groq" not in sys.modules:
    _groq_stub = types.ModuleType("groq")
    _groq_stub.Groq = object
    sys.modules["groq"] = _groq_stub

import post_generator
import linkedin_poster
import analytics


class MockMessage:
    def __init__(self, content):
        self.content = content


class MockChoice:
    def __init__(self, message):
        self.message = message


class MockResponse:
    def __init__(self, content):
        self.choices = [MockChoice(MockMessage(content))]


class MockCompletions:
    def __init__(self, response_content):
        self._response_content = response_content

    def create(self, *args, **kwargs):
        return MockResponse(self._response_content)


class MockChat:
    def __init__(self, response_content):
        self.completions = MockCompletions(response_content)


class MockGroq:
    def __init__(self, api_key=None, response_content=None):
        self.chat = MockChat(response_content)


def test_sanitize_text_removes_markdown_and_preserves_lines():
    s = "Line one **bold**\nLine two with `code`\n```sql\nSELECT 1\n```\n\u200bDone."
    out = post_generator.sanitize_post_text(s, "#DataEngineering #AWS #Databricks #SQL")
    assert "**" not in out
    assert "`" not in out
    assert "```" not in out
    assert "\u200b" not in out
    assert "Line one bold\nLine two with code" in out
    assert "Done." in out


def test_sanitize_post_text_removes_nested_json_fragments_and_stray_braces():
    raw = '{"post_text": "This is a clean caption with braces {and quotes}. { \\"post_text\\": \\"duplicate\\" }"}'
    out = post_generator.sanitize_post_text(raw, "#DataEngineering #DataPlatform #AWS #SQL")
    assert "post_text" not in out
    assert "{" not in out
    assert "}" not in out
    assert "This is a clean caption" in out


def test_sanitize_post_text_caps_length_at_80_words():
    long_body = " ".join(["word"] * 140)
    out = post_generator.sanitize_post_text(long_body, "#A #B #C #D")
    body = out.split("\n\n")[0]
    assert len(body.split()) <= 80


def test_pick_hashtags_count():
    tags = post_generator.pick_hashtags("insight", "databricks")
    count = len(tags.split())
    assert 4 <= count <= 6


def test_usable_model_ids_excludes_reasoning_and_non_chat_models():
    models = [
        {"id": "openai/gpt-oss-20b"},
        {"id": "deepseek-r1-distill-llama-70b"},
        {"id": "whisper-large-v3"},
        {"id": "llama-guard-3-8b"},
        {"id": "llama-3.3-70b-versatile"},
        {"id": "qwen-qwq-32b"},
    ]
    usable = post_generator._usable_model_ids(models)
    assert usable == ["llama-3.3-70b-versatile"]


def test_extract_json_recovers_truncated_infographic():
    truncated = (
        '{"post_text":"Short caption here.",'
        '"hashtags":"#DataEngineering #AWS #Spark #SQL",'
        '"infographic":{"title":"UNITY CATALOG EXPLAINED",'
        '"subtitle":"Governed data access across teams",'
        '"problem_points":["No lineage","Weak ACLs","Duplicate tables"],'
        '"pipeline_head'
    )
    recovered = json.loads(post_generator.extract_json_from_text(truncated))
    assert recovered["post_text"] == "Short caption here."
    assert recovered["infographic"]["title"] == "UNITY CATALOG EXPLAINED"
    assert recovered["infographic"]["problem_points"] == ["No lineage", "Weak ACLs", "Duplicate tables"]


def test_pick_visual_template_avoids_recent_three():
    used = [
        {"visual_template": "spotlight_card"},
        {"visual_template": "bento_grid"},
        {"visual_template": "numbered_playbook"},
    ]
    for _ in range(20):
        picked = post_generator.pick_visual_template(used, "open_to_work")
        assert picked not in {"spotlight_card", "bento_grid", "numbered_playbook"}


def test_generate_post_parses_json_and_assigns_visual(monkeypatch, tmp_path):
    mock_json = json.dumps({
        "post_text": "Clean pipelines beat clever pipelines.\nHere is how we keep healthcare data reliable.",
        "hashtags": "#DataEngineering #HealthTech #DataMesh #GenAI #CloudArchitecture",
        "infographic": {
            "title": "RELIABLE PIPELINES",
            "subtitle": "How quality gates prevent silent failures",
            "badge": "AWS",
            "problem_points": ["Null keys", "Dupes", "Schema drift", "Late files"],
            "pipeline_steps": [
                {"label": "S3", "icon": "database"},
                {"label": "Glue", "icon": "gear"},
                {"label": "Checks", "icon": "shield"},
                {"label": "Redshift", "icon": "chart"},
            ],
            "why_matters": [
                {"title": "Trust", "desc": "Reliable numbers", "icon": "shield"},
                {"title": "Speed", "desc": "Fewer reruns", "icon": "clock"},
                {"title": "Cost", "desc": "Less waste", "icon": "coin"},
                {"title": "Scale", "desc": "Grows cleanly", "icon": "chart"},
            ],
            "mindset_before": "Fix it downstream.",
            "mindset_after": "Validate at ingestion.",
            "simple_words_chain": ["Checks", "Trust"],
            "tagline": "Better checks. Better data.",
        },
    })

    monkeypatch.setattr(post_generator, "Groq", lambda api_key=None: MockGroq(response_content=mock_json))
    monkeypatch.setattr(post_generator, "select_model_candidates", lambda api_key=None: ["mock-model"])
    monkeypatch.setattr(post_generator, "load_used_topics", lambda path="used_topics.json": [])
    monkeypatch.setattr(post_generator, "save_used_topic", lambda *args, **kwargs: None)

    result = post_generator.generate_post(api_key="dummy")
    assert result["visual_template"] in post_generator.VISUAL_TEMPLATES
    assert result["visual_theme"] in post_generator.VISUAL_THEMES
    assert result["infographic"]["title"] == "RELIABLE PIPELINES"
    assert "Clean pipelines beat clever pipelines." in result["text"]


def test_generate_post_uses_fallback_caption_when_blank(monkeypatch):
    mock_json = json.dumps({"post_text": "\u200b   ", "hashtags": "#DataEngineering #AWS #Spark #SQL"})
    monkeypatch.setattr(post_generator, "Groq", lambda api_key=None: MockGroq(response_content=mock_json))
    monkeypatch.setattr(post_generator, "select_model_candidates", lambda api_key=None: ["mock-model"])
    monkeypatch.setattr(post_generator, "load_used_topics", lambda path="used_topics.json": [])
    monkeypatch.setattr(post_generator, "save_used_topic", lambda *args, **kwargs: None)

    result = post_generator.generate_post(api_key="dummy")
    body = result["text"].split("\n\n")[0]
    assert len(body.split()) >= 5


def test_add_first_comment_handles_full_urn_and_sql_domain(monkeypatch):
    captured = {}

    class DummyResp:
        status_code = 201
        text = ""

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        return DummyResp()

    monkeypatch.setattr(linkedin_poster.requests, "post", fake_post)
    linkedin_poster.add_first_comment(
        "tok", "urn:li:share:123456", "urn:li:person:abc", "SQL / Analytics Engineering"
    )
    assert "urn%3Ali%3Ashare%3A123456" in captured["url"]
    assert "ugcPost" not in captured["url"]
    assert "dbt docs" in captured["json"]["message"]["text"]


def test_analytics_best_format_handles_all_zero_scores(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "post_history.json").write_text(json.dumps([
        {
            "date": str(analytics.date.today()),
            "post_id": "urn:li:share:999",
            "format_type": "concept_explainer",
            "domain": "AWS",
        }
    ]))
    monkeypatch.setattr(
        analytics,
        "fetch_post_stats",
        lambda token, post_id: {"likes": 0, "comments": 0, "shares": 0, "impressions": 0},
    )
    report = analytics.build_report("dummy-token")
    assert report["best_format"] == "N/A (no engagement data yet)"


def test_merge_explanation_slide_requires_explicit_flag_and_items():
    assert post_generator.merge_explanation_slide(None)["needed"] is False
    assert post_generator.merge_explanation_slide({"needed": False, "items": []})["needed"] is False
    # Only 1 valid item -> should skip Slide 2
    assert post_generator.merge_explanation_slide({
        "needed": True,
        "items": [{"label": "Only one", "detail": "Not enough for a full slide"}],
    })["needed"] is False
    # Valid Slide 2
    out = post_generator.merge_explanation_slide({
        "needed": True,
        "title": "STEP BREAKDOWN",
        "subtitle": "Details behind Slide 1",
        "items": [
            {"label": "Step 1", "detail": "Ingest raw files safely.", "example": "Auto Loader"},
            {"label": "Step 2", "detail": "Validate schema before load.", "example": "DLT Expectations"},
        ],
        "takeaway": "Catch bad rows early.",
    })
    assert out["needed"] is True
    assert len(out["items"]) == 2


def test_publish_post_supports_multiple_images(monkeypatch):
    captured = {}

    class DummyResp:
        status_code = 201
        text = ""
        headers = {"x-restli-id": "urn:li:share:555"}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["payload"] = json
        return DummyResp()

    monkeypatch.setattr(linkedin_poster.requests, "post", fake_post)
    post_id = linkedin_poster.publish_post(
        "tok",
        "urn:li:person:abc",
        "Caption",
        ["urn:li:digitalmediaAsset:1", "urn:li:digitalmediaAsset:2"],
        title="Unity Catalog",
        description="Healthcare governance",
    )
    assert post_id == "urn:li:share:555"
    media = captured["payload"]["specificContent"]["com.linkedin.ugc.ShareContent"]["media"]
    assert len(media) == 2
    assert media[0]["media"] == "urn:li:digitalmediaAsset:1"
    assert media[1]["media"] == "urn:li:digitalmediaAsset:2"
    assert "Explained" in media[1]["title"]["text"]
