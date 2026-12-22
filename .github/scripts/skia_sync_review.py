#!/usr/bin/env python3
"""Workflow-only steps for Sync - Skia Review: decide whether to run and pick the SDK."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

SKILL_SCRIPTS = Path(__file__).resolve().parents[2] / ".agents/skills/review-skia-update/scripts"
sys.path.insert(0, str(SKILL_SCRIPTS))

from common import NUMBER, SHA, TRUSTED_BASE, gh_api, is_current, public_pr  # noqa: E402
from skia_review import checked, report_path  # noqa: E402

RAW_DATA = "https://raw.githubusercontent.com/dotnet/SkiaSharp/aw-data/skia-sync"


def write_output(name, value):
    with open(os.environ["GITHUB_OUTPUT"], "a") as outputs:
        print(f"{name}={value}", file=outputs)


def select_sdk(number):
    if not NUMBER.fullmatch(number):
        raise ValueError("Invalid companion PR number")
    pr = public_pr("dotnet/SkiaSharp", number)
    if not (SHA.fullmatch(pr["baseRefOid"]) and TRUSTED_BASE.fullmatch(pr["baseRefName"])):
        raise ValueError("Expected a trusted SkiaSharp base branch")
    url = f"https://raw.githubusercontent.com/dotnet/SkiaSharp/{pr['baseRefOid']}/global.json"
    with urlopen(url, timeout=30) as response:
        version = json.load(response)["sdk"]["version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.-]+)?", version):
        raise ValueError("Invalid .NET SDK pin")
    write_output("version", version)


def run_title(pr, companion, skia, companion_sha):
    """Must match the workflow's run-name; PR numbers matter if a PR is recreated at the same heads."""
    return f"Skia review {pr}/{companion} {skia}-{companion_sha}"


def previously_uploaded(pr, companion, skia, companion_sha):
    """Cover the gap between a successful upload and the aw-data push."""
    repo = os.environ["GITHUB_REPOSITORY"]
    title = run_title(pr, companion, skia, companion_sha)
    runs = json.loads(subprocess.check_output(
        ["gh", "api", "--method", "GET",
         f"repos/{repo}/actions/workflows/review-skia-sync.lock.yml/runs",
         "-f", "branch=main", "-f", "status=success",
         "-f", "per_page=100", "--paginate", "--slurp"], text=True,
    ))
    for page in runs:
        for run in page["workflow_runs"]:
            if run["display_title"] != title or str(run["id"]) == os.environ["GITHUB_RUN_ID"]:
                continue
            attempt = run["run_attempt"]
            names = {f"aw-data-{attempt}"}
            if attempt == 1:
                names.add("aw-data")  # Legacy runs without an attempt-qualified artifact.
            pages = gh_api(
                f"repos/{repo}/actions/runs/{run['id']}/artifacts?per_page=100", "--paginate", "--slurp",
            )
            if any(artifact["name"] in names and not artifact["expired"]
                   for page in pages for artifact in page["artifacts"]):
                return True
    return False


def published(pr, skia_sha, companion_sha):
    try:
        with urlopen(f"{RAW_DATA}/{report_path(pr, skia_sha, companion_sha)}", timeout=30):
            return True
    except HTTPError as error:
        if error.code != 404:
            raise
        return False


def gate(args, *, force=False):
    """Decide in pre-activation whether this pair still needs a review.

    ``force`` re-reviews an already reviewed pair, but never a stale one.
    """
    pr, companion, skia_sha, companion_sha = checked(args)
    if not is_current(pr, companion, skia_sha, companion_sha):
        reason = "the requested heads no longer identify an open PR pair"
    elif force:
        reason = None
    elif published(pr, skia_sha, companion_sha):
        reason = "a review is already published for this pair"
    elif previously_uploaded(pr, companion, skia_sha, companion_sha):
        reason = "a successful run already uploaded this pair; replay persistence if needed"
    else:
        reason = None
    if reason:
        print(f"Skipping review: {reason}.")
    write_output("skip", "true" if reason else "false")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sdk = commands.add_parser("sdk")
    sdk.add_argument("skiasharp_pr")
    check = commands.add_parser("gate")
    check.add_argument("inputs", nargs=4)
    check.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.command == "sdk":
        select_sdk(args.skiasharp_pr)
    else:
        gate(args.inputs, force=args.force)


if __name__ == "__main__":
    main()
