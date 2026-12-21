"""
Notifications & Monitoring
- Token expiry check (warns in logs + creates expiry_warning.txt)
- Failure report written to FAILURE_REPORT.md in repo
"""

import os
import json
import sys
from datetime import date, datetime, timedelta


def check_token_expiry():
    """
    Tracks token issue date in token_meta.json.
    Writes expiry_warning.txt if within 7 days — visible in repo.
    """
    meta_path = "token_meta.json"

    if not os.path.exists(meta_path):
        with open(meta_path, "w") as f:
            json.dump({"issued_date": str(date.today())}, f)
        print("✓ Token issue date recorded")
        return

    try:
        with open(meta_path) as f:
            meta = json.load(f)
        issued = datetime.strptime(meta.get("issued_date", str(date.today())), "%Y-%m-%d").date()
    except (json.JSONDecodeError, ValueError, OSError) as e:
        print(f"⚠ Invalid {meta_path} ({e}) — resetting issued_date to today")
        issued = date.today()
        with open(meta_path, "w") as f:
            json.dump({"issued_date": str(issued)}, f)

    expiry    = issued + timedelta(days=60)
    days_left = (expiry - date.today()).days

    print(f"🔑 LinkedIn token expires in {days_left} days ({expiry})")

    warning_path = "expiry_warning.txt"

    if days_left <= 0:
        msg = (
            f"🚨 LINKEDIN TOKEN EXPIRED on {expiry}\n"
            f"The bot will fail until you renew it.\n\n"
            f"Renew at: https://www.linkedin.com/developers/tools/oauth/token-generator\n"
            f"Then update LINKEDIN_ACCESS_TOKEN in GitHub Secrets."
        )
        with open(warning_path, "w") as f:
            f.write(msg)
        print(f"🚨 Token EXPIRED — written to {warning_path}")

    elif days_left <= 7:
        msg = (
            f"⚠️ LINKEDIN TOKEN EXPIRING IN {days_left} DAYS (on {expiry})\n\n"
            f"Renew at: https://www.linkedin.com/developers/tools/oauth/token-generator\n"
            f"Then update LINKEDIN_ACCESS_TOKEN in GitHub Secrets."
        )
        with open(warning_path, "w") as f:
            f.write(msg)
        print(f"⚠️ Token expiry warning written to {warning_path}")

    else:
        if os.path.exists(warning_path):
            os.remove(warning_path)


def write_failure_summary(error: str):
    """
    Writes a FAILURE_REPORT.md to the repo so failures are visible
    in GitHub without needing to dig through Actions logs.
    """
    content = (
        f"# 🚨 LinkedIn Bot Failure Report\n\n"
        f"**Date:** {date.today()}\n\n"
        f"**Error:**\n```\n{error[:800]}\n```\n\n"
        f"**Action required:** Check the [Actions logs]"
        f"(../../actions) for full details.\n\n"
        f"---\n*This file is overwritten on each failure and deleted on next success.*\n"
    )
    with open("FAILURE_REPORT.md", "w") as f:
        f.write(content)
    print("✓ FAILURE_REPORT.md written to repo")


def clear_failure_report():
    """Remove failure report when bot runs successfully."""
    if os.path.exists("FAILURE_REPORT.md"):
        os.remove("FAILURE_REPORT.md")
        print("✓ Cleared old FAILURE_REPORT.md")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"

    if mode == "success":
        clear_failure_report()
        check_token_expiry()

    elif mode == "failure":
        error_msg = sys.argv[2] if len(sys.argv) > 2 else "Unknown error — check Actions logs"
        write_failure_summary(error_msg)
        check_token_expiry()

    elif mode == "check":
        check_token_expiry()
