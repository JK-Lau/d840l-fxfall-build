#!/usr/bin/env python3
"""Advance the D840L build pin to a chosen fxfall/ZWRT commit SHA, with a
fingerprint gate. Refuses to proceed when hardware-relevant upstream files
changed, unless --force is given (meaning a human reviewed the change).
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

FP_PATH = "configs/upstream-fingerprint.json"
WF_PATH = ".github/workflows/build-d840l.yml"
README = "README.md"


def gh_api(path, token):
    url = "https://api.github.com" + path
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "d840l-fxfall-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def get_blob(path, ref, token, upstream):
    enc = urllib.parse.quote(path, safe="/")
    obj = gh_api(f"/repos/{upstream}/contents/{enc}?ref={ref}", token)
    return obj.get("sha", "")


def run(cmd, check=True):
    print("+ " + " ".join(cmd))
    return subprocess.run(cmd, check=check, text=True, capture_output=True)


def replace_once(text, pattern, repl, label):
    new, n = re.subn(pattern, repl, text, count=1, flags=re.M)
    if n != 1:
        raise SystemExit(f"Expected exactly one match for {label}, got {n}")
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True, help="Upstream commit SHA (or branch name)")
    ap.add_argument("--force", action="store_true", help="Override fingerprint gate after manual review")
    args = ap.parse_args()

    token = os.environ.get("GH_TOKEN", "")
    if not token:
        raise SystemExit("GH_TOKEN is required")

    fp = json.load(open(FP_PATH, encoding="utf-8"))
    upstream = fp["upstream"]

    ref = args.ref
    if re.fullmatch(r"[0-9a-f]{7,40}", ref):
        sha = gh_api(f"/repos/{upstream}/commits/{ref}", token)["sha"]
    else:
        sha = gh_api(f"/repos/{upstream}/commits?sha={ref}&per_page=1", token)[0]["sha"]
    print(f"Target: {upstream}@{sha}")

    # ---- fingerprint gate ----
    changed = []
    new_shas = {}
    for path, meta in fp["files"].items():
        blob = get_blob(path, sha, token, upstream)
        new_shas[path] = blob
        same = blob == meta["sha"]
        print(f"  {'SAME    ' if same else 'CHANGED '} {path}")
        if not same:
            changed.append((path, meta["sha"], blob))

    if changed and not args.force:
        print("\n::error::Fingerprint gate blocked the sync. Hardware-relevant upstream files changed.")
        for path, old, new in changed:
            print(f"  {path}: {old[:12]} -> {new[:12]}")
        print("Review the changes and re-run with force_sync=true only if the D840L profile still applies.")
        return 3

    # ---- update fingerprint baseline ----
    today = datetime.date.today().isoformat()
    old_sha = fp["verified_sha"]
    fp["verified_sha"] = sha
    fp["verified_date"] = today
    for path, blob in new_shas.items():
        fp["files"][path]["sha"] = blob
    with open(FP_PATH, "w", encoding="utf-8") as f:
        json.dump(fp, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # ---- update build workflow pin ----
    wf = open(WF_PATH, encoding="utf-8").read()
    wf = replace_once(wf, r"^  UPSTREAM_SHA: [0-9a-f]{40}$",
                      f"  UPSTREAM_SHA: {sha}", "UPSTREAM_SHA")
    with open(WF_PATH, "w", encoding="utf-8") as f:
        f.write(wf)

    # ---- update README note ----
    rd = open(README, encoding="utf-8").read()
    note = (
        f"> [!NOTE]\n> 已同步到 fxfall/ZWRT 上游 `{sha}`（{today}）。"
        "指纹闸门已通过；正在重新编译。产物尚未下载与实机验证，"
        "安装前请按「验证与安装」流程先用 initramfs TFTP 启动核对。\n"
    )
    rd = re.sub(r"> \[!(?:NOTE|SUCCESS)\]\n(?:>.*\n?)+", note, rd, count=1, flags=re.M)
    with open(README, "w", encoding="utf-8") as f:
        f.write(rd)

    # ---- commit & push ----
    branch = os.environ.get("TARGET_BRANCH", "").strip()
    if not branch:
        branch = run(["git", "branch", "--show-current"]).stdout.strip()
    if not branch:
        raise SystemExit("TARGET_BRANCH env is required (detached HEAD)")
    run(["git", "config", "user.name", "d840l-upstream-sync"])
    run(["git", "config", "user.email", "d840l-upstream-sync@users.noreply.github.com"])
    run(["git", "add", FP_PATH, WF_PATH, README])
    commit = run(["git", "commit", "-m", f"Sync fxfall upstream to {sha[:12]}"], check=False)
    if commit.returncode != 0 and "nothing to commit" not in commit.stdout:
        print(commit.stdout, commit.stderr)
        raise SystemExit("git commit failed")
    run(["git", "push", "origin", f"HEAD:{branch}"])
    print(f"Pushed to {branch}")

    # ---- trigger build ----
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    data = json.dumps({"ref": branch}).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "d840l-fxfall-sync",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/actions/workflows/build-d840l.yml/dispatches",
        data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        resp.read()
    print("Triggered build-d840l workflow")
    print(f"::notice::Synced fxfall upstream from {old_sha[:12]} to {sha[:12]} and triggered build")
    return 0


if __name__ == "__main__":
    sys.exit(main())
