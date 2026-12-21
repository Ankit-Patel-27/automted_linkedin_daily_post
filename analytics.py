"""
LinkedIn Post Analytics
Fetches impressions, likes, comments and shares for recent posts
and saves a weekly performance report to analytics_report.json
"""

import os
import json
import requests
from datetime import date, timedelta


HTTP_TIMEOUT = 20


def get_member_urn(access_token: str) -> str:
    r = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=HTTP_TIMEOUT,
    )
    if r.status_code == 200:
        sub = r.json().get("sub", "")
        if sub:
            return f"urn:li:person:{sub}"
    r2 = requests.get(
        "https://api.linkedin.com/v2/me",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=HTTP_TIMEOUT,
    )
    if r2.status_code == 200:
        mid = r2.json().get("id", "")
        if mid:
            return f"urn:li:member:{mid}"
    urn = os.environ.get("LINKEDIN_PERSON_URN", "")
    if urn:
        return urn
    raise ValueError("Could not determine member URN")


def fetch_post_stats(access_token: str, post_id: str) -> dict:
    """Fetch social actions (likes, comments, shares) for a post."""
    if not post_id or post_id == "unknown":
        return {"likes": 0, "comments": 0, "shares": 0, "impressions": 0}

    headers = {
        "Authorization": f"Bearer {access_token}",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    stats = {"likes": 0, "comments": 0, "shares": 0, "impressions": 0}

    # post_history stores the LinkedIn share URN directly; prefix only if raw id.
    target_urn = post_id if post_id.startswith("urn:li:") else f"urn:li:ugcPost:{post_id}"
    encoded_id = requests.utils.quote(target_urn, safe="")
    try:
        r = requests.get(
            f"https://api.linkedin.com/v2/socialActions/{encoded_id}",
            headers=headers,
            timeout=HTTP_TIMEOUT,
        )
    except requests.exceptions.RequestException as e:
        print(f"  ⚠ Analytics fetch error for {post_id}: {e}")
        return stats

    if r.status_code == 200:
        data = r.json()
        stats["likes"] = (
            data.get("likesSummary", {}).get("totalLikes")
            or data.get("likesSummary", {}).get("total", 0)
            or 0
        )
        stats["comments"] = (
            data.get("commentsSummary", {}).get("totalFirstLevelComments")
            or data.get("commentsSummary", {}).get("total", 0)
            or 0
        )
        stats["shares"] = (
            data.get("sharesSummary", {}).get("totalShares")
            or data.get("sharesSummary", {}).get("total", 0)
            or 0
        )
        stats["impressions"] = (
            data.get("impressionsSummary", {}).get("totalImpressions")
            or data.get("impressionsSummary", {}).get("total", 0)
            or data.get("impressions", 0)
            or 0
        )
    else:
        print(f"  ⚠ socialActions returned {r.status_code} for {post_id}: {r.text[:160]}")

    return stats


def build_report(access_token: str) -> dict:
    """Build analytics report from post_history.json"""
    if not os.path.exists("post_history.json"):
        print("⚠ No post_history.json found")
        return {}

    with open("post_history.json") as f:
        history = json.load(f)

    # Only look at last 30 days
    cutoff = str(date.today() - timedelta(days=30))
    recent = [p for p in history if p.get("date", "") >= cutoff]

    print(f"📊 Fetching stats for {len(recent)} recent posts...")

    enriched = []
    for post in recent:
        post_id = post.get("post_id", "")
        if post_id and post_id != "unknown":
            stats = fetch_post_stats(access_token, post_id)
            post.update(stats)
            print(f"  {post['date']} [{post.get('format_type')}] "
                  f"❤ {stats['likes']}  💬 {stats['comments']}  🔁 {stats['shares']}")
        enriched.append(post)

    # Best performing format
    format_scores = {}
    for p in enriched:
        ft = p.get("format_type", "unknown")
        score = p.get("likes", 0) * 3 + p.get("comments", 0) * 5 + p.get("shares", 0) * 4
        if ft not in format_scores:
            format_scores[ft] = {"total_score": 0, "count": 0}
        format_scores[ft]["total_score"] += score
        format_scores[ft]["count"] += 1

    format_avg = {
        ft: round(v["total_score"] / v["count"], 1)
        for ft, v in format_scores.items()
    }
    total_score = sum(format_avg.values())
    if not format_avg:
        best_format = "N/A"
    elif total_score == 0:
        best_format = "N/A (no engagement data yet)"
    else:
        best_format = max(format_avg, key=format_avg.get)

    report = {
        "generated_date": str(date.today()),
        "posts_analysed": len(enriched),
        "total_likes":    sum(p.get("likes", 0) for p in enriched),
        "total_comments": sum(p.get("comments", 0) for p in enriched),
        "total_shares":   sum(p.get("shares", 0) for p in enriched),
        "best_format":    best_format,
        "format_avg_scores": format_avg,
        "posts": enriched,
    }

    with open("analytics_report.json", "w") as f:
        json.dump(report, f, indent=2)

    print(f"\n✓ Report saved to analytics_report.json")
    print(f"  Best performing format: {best_format}")
    print(f"  Total engagement: ❤ {report['total_likes']}  "
          f"💬 {report['total_comments']}  🔁 {report['total_shares']}")

    return report


if __name__ == "__main__":
    token = os.environ.get("LINKEDIN_ACCESS_TOKEN")
    if not token:
        raise ValueError("LINKEDIN_ACCESS_TOKEN not set")
    build_report(token)
