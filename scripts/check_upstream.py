#!/usr/bin/env python3
"""Check fxfall/ZWRT upstream mainline for new commits and compare D840L
compatibility fingerprints. Read-only: it never modifies files or triggers
builds. Prints a JSON summary to $GITHUB_OUTPUT (or stdout locally).
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

FP_PATH = "configs/upstream-fingerprint.json"


def gh_api(path, token):
    url = "https://api.github.com" + path
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "d840l-fxfall-check",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_blob_sha(path, ref, token, upstream):
    enc = urllib.parse.quote(path, safe="/")
    try:
        obj = gh_api(f"/repos/{upstream}/contents/{enc}?ref={ref}", token)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(f"::warning::Upstream fingerprint file missing: {path}", file=sys.stderr)
            return ""
        raise
    return obj.get("sha", "")


def resolve_branch(upstream, branch, token):
    """Fall back to the upstream default branch if the configured branch was retired."""
    try:
        gh_api(f"/repos/{upstream}/commits?sha={branch}&per_page=1", token)
        return branch
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        meta = gh_api(f"/repos/{upstream}", token)
        default = meta.get("default_branch", "")
        if not default:
            raise SystemExit(
                f"::error::Branch '{branch}' not found on {upstream} and no default branch reported"
            )
        print(
            f"::warning::Branch '{branch}' no longer exists on {upstream}; "
            f"using default branch '{default}' (update {FP_PATH})",
            file=sys.stderr,
        )
        return default


def main():
    token = os.environ.get("GH_TOKEN", "")
    fp = json.load(open(FP_PATH, encoding="utf-8"))
    upstream = fp["upstream"]
    branch = resolve_branch(upstream, fp["branch"], token)
    cur_sha = fp["verified_sha"]

    try:
        commits = gh_api(f"/repos/{upstream}/commits?sha={branch}&per_page=1", token)
    except urllib.error.HTTPError as e:
        raise SystemExit(
            f"::error::GitHub API HTTP {e.code} while checking {upstream}@{branch}: {e.reason}"
        )
    if not commits:
        print("No commits found", file=sys.stderr)
        return 2
    latest_sha = commits[0]["sha"]
    latest_date = commits[0]["commit"]["committer"]["date"]
    latest_msg = commits[0]["commit"]["message"].splitlines()[0]

    print(f"current verified: {cur_sha}")
    print(f"latest upstream:  {latest_sha}  {latest_date}")
    print(f"  {latest_msg}")

    new_available = latest_sha != cur_sha
    result = {
        "current_sha": cur_sha,
        "latest_sha": latest_sha,
        "latest_date": latest_date,
        "latest_msg": latest_msg,
        "new_available": new_available,
        "fingerprints": {},
        "verdict": "up_to_date",
    }

    if new_available:
        changed = []
        for path, meta in fp["files"].items():
            new_sha = get_blob_sha(path, latest_sha, token, upstream)
            same = new_sha == meta["sha"]
            result["fingerprints"][path] = {
                "baseline": meta["sha"],
                "latest": new_sha,
                "unchanged": same,
                "why": meta["why"],
            }
            print(f"  {'SAME    ' if same else 'CHANGED '} {path}")
            if not same:
                changed.append(path)

        result["verdict"] = "safe_to_sync" if not changed else "needs_review"
        print(f"VERDICT: {result['verdict']}")
        if changed:
            print("  changed files:", ", ".join(changed))

    out = os.environ.get("GITHUB_OUTPUT")
    line = json.dumps(result, ensure_ascii=False)
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"result={line}\n")
    else:
        print("RESULT_JSON=" + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
