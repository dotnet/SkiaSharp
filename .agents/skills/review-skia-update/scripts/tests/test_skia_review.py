import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skia_review import SECTIONS, annotate, finalize, report_path


class AutomatedReviewTests(unittest.TestCase):
    def test_finalize_checks_the_evidence_digest_and_writes_one_report(self):
        prose = {"summary": "The deterministic checks found no differences requiring review.",
                 "recommendations": []}
        shas = {key: character * 40 for key, character in zip(
            ("prHead", "base", "upstream", "companionHead", "companionBase", "oldUpstream", "generator"),
            "abcdef0",
        )}
        raw = {
            "meta": {"skiaPrNumber": 1234, "skiasharpPrNumber": 4321, "upstreamBranch": "chrome/m160",
                     "oldUpstreamBranch": "chrome/m160", "analyzedAt": "2026-12-18T00:00:00Z", "shas": shas},
            **{section: {"status": "PASS", "unchanged": 0} for section in SECTIONS},
        }
        raw["generatedFiles"] = {"status": "PASS", "checked": ["binding/SkiaSharp/Generated"]}
        raw["companionPr"].update(prNumber=4321, status="REVIEW_REQUIRED", changed=[
            {"path": "cgmanifest.json", "diff": "- old pin\n+ new pin"},
        ])
        notes = {**prose, "riskAssessment": "LOW", **{section: prose for section in SECTIONS}}
        notes["recommendations"] = ["Verify the new upstream pin."]
        notes["companionPr"] = {
            "summary": "The companion PR updates the upstream pin.",
            "recommendations": ["Verify the new upstream pin."],
            "changed": {"cgmanifest.json": {"summary": "Records the new upstream revision."}},
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence = root / "raw-results.json"
            annotations = root / "annotations.json"
            evidence.write_text(json.dumps(raw))
            annotations.write_text(json.dumps(notes))
            digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
            (root / "evidence.sha256").write_text(digest)
            finalize(evidence, annotations, root / "explicit", digest)
            finalize(evidence, annotations, root / "recorded")
            pair = report_path(1234, shas["prHead"], shas["companionHead"])
            self.assertEqual((root / "explicit" / pair).read_bytes(), (root / "recorded" / pair).read_bytes())
            with self.assertRaisesRegex(ValueError, "changed after collection"):
                finalize(evidence, annotations, root / "tampered", "0" * 64)
            report = json.loads((root / "explicit" / pair).read_text())
            self.assertEqual([], report["generatedFiles"]["recommendations"])
            self.assertEqual(["Verify the new upstream pin."], report["companionPr"]["recommendations"])
            self.assertEqual(["explicit", "recorded"], sorted(path.name for path in root.iterdir() if path.is_dir()))

    def test_annotations_cannot_replace_pinned_metadata_or_diff(self):
        prose = {"summary": "A review summary", "recommendations": ["Review the diff."]}
        raw = {
            "meta": {key: key for key in ("skiaPrNumber", "skiasharpPrNumber",
                                         "upstreamBranch", "oldUpstreamBranch", "analyzedAt", "shas")},
            **{section: {"status": "PASS"} for section in SECTIONS},
        }
        raw["companionPr"]["changed"] = [{"path": "binding/example.cs", "diff": "original diff"}]
        notes = {**prose, "riskAssessment": "LOW", "meta": {"shas": "changed"},
                 **{section: dict(prose) for section in SECTIONS}}
        notes["companionPr"]["changed"] = {
            "binding/example.cs": {"summary": "Explains the change", "diff": "replacement"},
        }
        review = annotate(raw, notes)
        self.assertEqual(raw["meta"]["shas"], review["meta"]["shas"])
        self.assertEqual("original diff", review["companionPr"]["changed"][0]["diff"])
        self.assertEqual("Explains the change", review["companionPr"]["changed"][0]["summary"])
        notes["companionPr"]["changed"] = {}
        with self.assertRaisesRegex(ValueError, "must match all evidence"):
            annotate(raw, notes)
