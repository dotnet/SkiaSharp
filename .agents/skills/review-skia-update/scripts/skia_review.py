#!/usr/bin/env python3
"""Prepare pinned Skia sync review evidence, then validate the annotated report."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from common import GROUPS, NUMBER, SHA

HERE = Path(__file__).resolve().parent
SECTIONS = ("generatedFiles", "upstreamIntegrity", "interopIntegrity", "depsAudit", "companionPr")


def report_path(pr, skia, companion):
    return Path(str(pr)) / f"{skia}-{companion}.json"


def validated_report(path):
    subprocess.run([sys.executable, HERE / "validate-skia-review.py", path], check=True)
    report = json.loads(path.read_text())
    meta = report["meta"]
    if (meta["repo"] != "dotnet/skia" or meta["skiasharpPrNumber"] != report["companionPr"]["prNumber"]
            or not {"companionHead", "companionBase", "oldUpstream", "generator"} <= meta["shas"].keys()):
        raise ValueError("Report lacks matching automated revision provenance")
    return report


def annotate(raw, notes):
    meta = {key: raw["meta"][key] for key in
            ("skiaPrNumber", "skiasharpPrNumber", "upstreamBranch", "oldUpstreamBranch",
             "analyzedAt", "shas")}
    report = {"meta": {"schemaVersion": "1.0", "repo": "dotnet/skia", **meta}}
    prose = ("summary", "recommendations")
    report.update({key: notes[key] for key in (*prose, "riskAssessment")})
    for section in SECTIONS:
        evidence = raw[section]
        annotation = notes[section]
        target = {key: value for key, value in evidence.items() if key != "generatorLog"}
        target.update({key: annotation[key] for key in prose})
        identity = "name" if section == "depsAudit" else "path"
        for group in GROUPS:
            entries = target.get(group, [])
            comments = annotation.get(group, {})
            if comments.keys() != {item[identity] for item in entries}:
                raise ValueError(f"{section}.{group} annotations must match all evidence items")
            for entry in entries:
                item_note = comments[entry[identity]]
                entry["summary"] = item_note["summary"]
                if "relatedFiles" in item_note and identity == "path":
                    entry["relatedFiles"] = item_note["relatedFiles"]
        report[section] = target
    return report


def checked(args):
    pr, companion, skia_sha, companion_sha, *rest = args
    if (not all(NUMBER.fullmatch(value) for value in (pr, companion, *rest))
            or not all(SHA.fullmatch(value) for value in (skia_sha, companion_sha))):
        raise ValueError("Expected positive PR numbers, milestone, and two full head SHAs")
    return args


def prepare(work, args):
    pr, companion, skia_sha, companion_sha, milestone = checked(args)
    if work.exists():
        raise ValueError(f"Review evidence directory already exists: {work}")
    collected = subprocess.run(
        [sys.executable, HERE / "run_review.py", "--skia-pr", pr, "--skiasharp-pr", companion,
         "--milestone", milestone, "--skia-head", skia_sha, "--skiasharp-head", companion_sha,
         "--output-dir", work],
    )
    evidence = work / "raw-results.json"
    if collected.returncode or not evidence.exists():
        sys.exit(f"Preparation failed; diagnostics are in {work}")
    digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
    (work / "evidence.sha256").write_text(digest + "\n")
    print(f"Evidence: {evidence} (sha256 {digest})")


def finalize(evidence, notes, dest, digest=None):
    """Join annotations to unchanged evidence and write the validated report.

    ``digest`` defaults to the one ``prepare`` recorded beside the evidence.
    """
    raw_bytes = evidence.read_bytes()
    if digest is None:
        digest = (evidence.parent / "evidence.sha256").read_text().strip()
    if hashlib.sha256(raw_bytes).hexdigest() != digest:
        raise ValueError("Prepared evidence changed after collection")
    report = annotate(json.loads(raw_bytes), json.loads(notes.read_text()))
    meta = report["meta"]
    path = dest / report_path(meta["skiaPrNumber"], meta["shas"]["prHead"], meta["shas"]["companionHead"])
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(report, ensure_ascii=False) + "\n")
    try:
        validated_report(pending)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    print(f"Review JSON: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("work", type=Path)
    prep.add_argument("inputs", nargs=5, metavar="SKIA_PR SKIASHARP_PR SKIA_HEAD SKIASHARP_HEAD MILESTONE")
    finish = commands.add_parser("finalize")
    for name in ("evidence", "notes", "dest"):
        finish.add_argument(name, type=Path)
    finish.add_argument("--digest", help="expected evidence sha256; defaults to evidence.sha256")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.work, args.inputs)
    else:
        finalize(args.evidence, args.notes, args.dest, args.digest)


if __name__ == "__main__":
    main()
