"""
LinkedIn Publisher
- Generates a rotating visual template via image_generator.py for every post
- Optionally attaches Slide 2 (post_image_2.png) explaining Slide 1 when needed
- Retry logic (3 attempts, 30s delay)
- Auto-adds first comment with resource link for technical domains
"""

from __future__ import annotations

import os
import json
import time
import requests
from datetime import date


TECHNICAL_DOMAINS = {"Databricks", "AWS", "PySpark", "SQL / Analytics Engineering", "SQL / dbt"}

MAX_RETRIES  = 3
RETRY_DELAY  = 30
HTTP_TIMEOUT = 30


# ── Member URN ─────────────────────────────────────────────────────────────────

def get_member_urn(access_token: str) -> str:
    headers = {"Authorization": f"Bearer {access_token}"}
    r = requests.get("https://api.linkedin.com/v2/userinfo", headers=headers, timeout=HTTP_TIMEOUT)
    if r.status_code == 200:
        sub = r.json().get("sub", "")
        if sub:
            urn = f"urn:li:person:{sub}"
            print(f"✓ URN from userinfo: {urn}")
            return urn
    r2 = requests.get("https://api.linkedin.com/v2/me", headers=headers, timeout=HTTP_TIMEOUT)
    if r2.status_code == 200:
        mid = r2.json().get("id", "")
        if mid:
            urn = f"urn:li:member:{mid}"
            print(f"✓ URN from /v2/me: {urn}")
            return urn
    urn = os.environ.get("LINKEDIN_PERSON_URN", "")
    if urn:
        print(f"⚠ Using URN from secret: {urn}")
        return urn
    raise ValueError("Could not determine member URN")


# ── Image preparation ──────────────────────────────────────────────────────────


def prepare_images(post_data: dict) -> list[str]:
    """Render Slide 1 (and optional Slide 2 explanation) and return PNG paths."""
    from image_generator import get_images_for_post
    return get_images_for_post(post_data, "post_image.png", "post_image_2.png")


def prepare_image(post_data: dict) -> str | None:
    """Backward-compat helper returning the primary PNG path, or None on failure."""
    imgs = prepare_images(post_data)
    return imgs[0] if imgs else None


# ── LinkedIn image upload ──────────────────────────────────────────────────────

def upload_image(access_token: str, person_urn: str, png_path: str) -> str | None:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }
    reg = requests.post(
        "https://api.linkedin.com/v2/assets?action=registerUpload",
        headers=headers,
        timeout=HTTP_TIMEOUT,
        json={
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                "owner": person_urn,
                "serviceRelationships": [{
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent"
                }]
            }
        }
    )
    if reg.status_code != 200:
        print(f"⚠ Image registration failed {reg.status_code} — posting text-only")
        return None

    upload_url = reg.json()["value"]["uploadMechanism"][
        "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
    asset_urn  = reg.json()["value"]["asset"]

    with open(png_path, "rb") as f:
        up = requests.put(
            upload_url,
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "image/png"},
            data=f.read(),
            timeout=HTTP_TIMEOUT,
        )
    if up.status_code in (200, 201):
        print(f"✓ Image uploaded: {asset_urn}")
        return asset_urn

    print(f"⚠ Image upload failed {up.status_code} — text-only")
    return None


# ── Publish ────────────────────────────────────────────────────────────────────

def publish_post(
    access_token: str,
    person_urn: str,
    text: str,
    asset_urns: list[str] | str | None,
    title: str = "Data Engineering",
    description: str = "Data Engineering Visual",
) -> str:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    if isinstance(asset_urns, str):
        urn_list = [asset_urns] if asset_urns else []
    elif asset_urns:
        urn_list = [u for u in asset_urns if u]
    else:
        urn_list = []

    if urn_list:
        media_items = []
        for idx, urn in enumerate(urn_list):
            item_title = title if idx == 0 else f"{title[:88]} — Explained"
            item_desc = description if idx == 0 else f"Detailed explanation for: {description[:170]}"
            media_items.append({
                "status": "READY",
                "description": {"text": item_desc[:200]},
                "media": urn,
                "title": {"text": item_title[:100]},
            })
        share_content = {
            "shareCommentary": {"text": text},
            "shareMediaCategory": "IMAGE",
            "media": media_items,
        }
    else:
        share_content = {
            "shareCommentary": {"text": text},
            "shareMediaCategory": "NONE",
        }

    payload = {
        "author":         person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": share_content},
        "visibility":     {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
    }

    for attempt in range(1, MAX_RETRIES + 1):
        print(f"  Publish attempt {attempt}/{MAX_RETRIES}...")
        resp = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            headers=headers, json=payload, timeout=HTTP_TIMEOUT,
        )
        if resp.status_code == 201:
            post_id = resp.headers.get("x-restli-id", "unknown")
            print(f"✓ Published! ID: {post_id}")
            return post_id

        print(f"  Failed: {resp.status_code} {resp.text}")
        if resp.status_code in (401, 403):
            resp.raise_for_status()
        if attempt < MAX_RETRIES:
            print(f"  Retrying in {RETRY_DELAY}s...")
            time.sleep(RETRY_DELAY)

    resp.raise_for_status()


# ── First comment ──────────────────────────────────────────────────────────────

def add_first_comment(access_token: str, post_id: str, person_urn: str, domain: str):
    links = {
        "Databricks": "📚 Databricks docs: https://docs.databricks.com",
        "AWS":        "📚 AWS Data & Analytics: https://aws.amazon.com/big-data/",
        "PySpark":    "📚 PySpark docs: https://spark.apache.org/docs/latest/api/python/",
        "SQL / Analytics Engineering": "📚 dbt docs: https://docs.getdbt.com",
        "SQL / dbt":  "📚 dbt docs: https://docs.getdbt.com",
    }
    comment_text = links.get(domain, "")
    if not comment_text or not post_id or post_id == "unknown":
        return

    # LinkedIn returns full URNs like urn:li:share:... — avoid double-prefixing.
    target_urn = post_id if post_id.startswith("urn:li:") else f"urn:li:ugcPost:{post_id}"
    encoded = requests.utils.quote(target_urn, safe="")
    resp = requests.post(
        f"https://api.linkedin.com/v2/socialActions/{encoded}/comments",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        },
        json={"actor": person_urn, "message": {"text": comment_text}},
        timeout=HTTP_TIMEOUT,
    )
    if resp.status_code == 201:
        print("✓ First comment added")
    else:
        print(f"⚠ Comment failed {resp.status_code} {resp.text[:200]} — non-critical")


# ── Log ────────────────────────────────────────────────────────────────────────

def log_post(post_data: dict, post_id: str, had_image: bool, image_count: int | None = None):
    path    = "post_history.json"
    history = []
    if os.path.exists(path):
        with open(path) as f:
            history = json.load(f)
    history.append({
        "date":        str(date.today()),
        "post_id":     post_id,
        "format_type": post_data.get("format_type"),
        "domain":      post_data.get("domain"),
        "had_image":   had_image,
        "image_count": image_count if image_count is not None else (1 if had_image else 0),
        "preview":     post_data["text"][:120] + "...",
    })
    history = history[-90:]
    with open(path, "w") as f:
        json.dump(history, f, indent=2)
    print(f"✓ Logged to {path}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    access_token = os.environ.get("LINKEDIN_ACCESS_TOKEN")
    if not access_token:
        raise ValueError("LINKEDIN_ACCESS_TOKEN not set")

    if not os.path.exists("today_post.json"):
        raise FileNotFoundError("today_post.json not found")

    with open("today_post.json") as f:
        post_data = json.load(f)

    person_urn = get_member_urn(access_token)
    domain     = post_data.get("domain", "")

    print(f"\n▶ [{post_data['format_type']}] · [{domain}] · {post_data['date']}")
    print(f"  Author: {person_urn}")
    print(f"\n--- Preview ---\n{post_data['text'][:200]}...\n")

    # Every post gets Slide 1; posts that benefit from deeper context also get Slide 2
    png_paths = prepare_images(post_data)
    asset_urns = []
    for path in png_paths:
        urn = upload_image(access_token, person_urn, path)
        if urn:
            asset_urns.append(urn)
    if not asset_urns:
        print("⚠ No image available — posting text-only")
    elif len(asset_urns) > 1:
        print(f"✓ Uploading {len(asset_urns)} images (Slide 1 + Explanation Slide 2)")

    post_id = publish_post(
        access_token,
        person_urn,
        post_data["text"],
        asset_urns,
        title=post_data.get("infographic", {}).get("title") or domain or "Data Engineering",
        description=post_data.get("topic") or "Data Engineering Visual",
    )
    log_post(post_data, post_id, had_image=bool(asset_urns), image_count=len(asset_urns))
    add_first_comment(access_token, post_id, person_urn, domain)


if __name__ == "__main__":
    main()
