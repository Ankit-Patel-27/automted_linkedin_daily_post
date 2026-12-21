import os
from PIL import Image
import image_generator


SAMPLE_POST = {
    "format_type": "concept_explainer",
    "domain": "Databricks",
    "topic": "Unity Catalog for Healthcare Data Governance",
    "hashtags": "#DataEngineering #Databricks #UnityCatalog #HealthTech",
    "infographic": {
        "title": "UNITY CATALOG FOR HEALTHCARE DATA",
        "subtitle": "Fine-grained governance, lineage, and auditing across every table",
        "badge": "DBX",
        "problem_heading": "THE REAL PROBLEM",
        "problem_points": [
            "Scattered permissions across workspaces and metastores",
            "No end-to-end column lineage for PHI audits",
            "Duplicate copies created by siloed analytics teams",
            "Hard to prove who accessed sensitive patient rows",
        ],
        "solution_heading": "HOW DATA ENGINEERS HANDLE THIS",
        "pipeline_heading": "GOVERNED LAKEHOUSE FLOW",
        "pipeline_steps": [
            {"label": "Raw S3", "icon": "database"},
            {"label": "Unity ACLs", "icon": "lock"},
            {"label": "Bronze/Silver", "icon": "gear"},
            {"label": "Lineage", "icon": "magnify"},
            {"label": "BI & ML", "icon": "chart"},
        ],
        "why_heading": "WHY THIS MATTERS",
        "why_matters": [
            {"title": "PHI Security", "desc": "Row & column-level policies enforced centrally", "icon": "shield"},
            {"title": "Audit Ready", "desc": "Every query and access event logged automatically", "icon": "clock"},
            {"title": "Zero Silos", "desc": "One catalog across SQL, PySpark, and ML teams", "icon": "database"},
            {"title": "Lower Cost", "desc": "Less duplicated storage and governance rework", "icon": "coin"},
        ],
        "mindset_heading": "KEY MINDSET OF A DATA ENGINEER",
        "mindset_before": "Bolt on security right before compliance audit.",
        "mindset_after": "Build governance into the catalog from day one.",
        "simple_words_heading": "IN SIMPLE WORDS",
        "simple_words_chain": ["One Catalog", "Trusted PHI"],
        "tagline": "Govern once. Query safely everywhere.",
    },
}


def test_all_visual_templates_render_distinct_nonempty_pngs(tmp_path):
    sizes = set()
    for tpl in image_generator.VISUAL_TEMPLATES:
        post = dict(SAMPLE_POST, visual_template=tpl, visual_theme="domain")
        out_path = tmp_path / f"{tpl}.png"
        ok = image_generator.get_image_for_post(post, output_path=str(out_path))
        assert ok is True, f"Failed to render {tpl}"
        assert out_path.exists() and out_path.stat().st_size > 10_000
        with Image.open(out_path) as im:
            sizes.add(im.size)
    # Templates span portrait, square, and landscape dimensions
    assert len(sizes) >= 4


def test_get_image_for_post_handles_missing_infographic_payload(tmp_path):
    out_path = tmp_path / "fallback.png"
    post = {"format_type": "open_to_work", "domain": "AWS", "topic": "S3 Lifecycle Policies"}
    ok = image_generator.get_image_for_post(post, output_path=str(out_path))
    assert ok is True
    assert os.path.exists(out_path) and os.path.getsize(out_path) > 10_000


def test_get_images_for_post_renders_slide2_when_needed(tmp_path):
    p1 = tmp_path / "slide1.png"
    p2 = tmp_path / "slide2.png"
    post = dict(
        SAMPLE_POST,
        visual_template="pipeline_blueprint",
        visual_theme="amber",
        explanation_slide={
            "needed": True,
            "title": "HOW EACH STAGE WORKS",
            "subtitle": "Breaking down the governed Lakehouse flow from Slide 1",
            "items": [
                {
                    "label": "Raw S3 Landing",
                    "detail": "Store immutable source files partitioned by ingestion date so pipelines are replayable.",
                    "example": "s3://raw-health/claims/dt=2026-12-21/",
                },
                {
                    "label": "Unity Catalog ACLs",
                    "detail": "Apply row filters and column masks once in the catalog instead of duplicating tables per team.",
                    "example": "CREATE ROW FILTER phi_filter ON catalog.schema.patients",
                },
                {
                    "label": "Bronze to Silver",
                    "detail": "Validate schema contracts, deduplicate records, and quarantine bad rows before publishing.",
                    "example": "DLT EXPECT (patient_id IS NOT NULL) ON VIOLATION DROP ROW",
                },
                {
                    "label": "Lineage & Auditing",
                    "detail": "Track column-level transformations and access logs automatically for HIPAA/PHI audits.",
                    "example": "system.access.audit + Unity Catalog Lineage tab",
                },
            ],
            "takeaway": "Govern at the catalog layer once instead of patching permissions in every downstream tool.",
        },
    )
    images = image_generator.get_images_for_post(post, str(p1), str(p2))
    assert images == [str(p1), str(p2)]
    assert p1.exists() and p1.stat().st_size > 10_000
    assert p2.exists() and p2.stat().st_size > 10_000


def test_get_images_for_post_skips_slide2_and_cleans_stale_file(tmp_path):
    p1 = tmp_path / "slide1.png"
    p2 = tmp_path / "slide2.png"
    p2.write_bytes(b"stale")
    post = dict(SAMPLE_POST, visual_template="spotlight_card", explanation_slide={"needed": False, "items": []})
    images = image_generator.get_images_for_post(post, str(p1), str(p2))
    assert images == [str(p1)]
    assert p1.exists()
    assert not p2.exists()
