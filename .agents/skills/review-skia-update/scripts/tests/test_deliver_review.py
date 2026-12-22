import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deliver_review import MARKER, comment_body, deliver, load_report


PAIR = ("123", "456", "a" * 40, "b" * 40)
SUMMARY = "The sync repins Skia. Generated bindings match the trusted generator."


def report():
    return {
        "meta": {"skiaPrNumber": 123, "skiasharpPrNumber": 456, "analyzedAt": "2026-12-20T12:00:00Z",
                 "shas": {"prHead": PAIR[2], "companionHead": PAIR[3]}},
        "riskAssessment": "LOW",
        "summary": SUMMARY,
        "generatedFiles": {"status": "PASS"},
        "upstreamIntegrity": {"status": "PASS"},
        "interopIntegrity": {"status": "PASS"},
        "depsAudit": {"status": "PASS"},
        "companionPr": {"status": "REVIEW_REQUIRED"},
    }


def request(summary=SUMMARY, follow_up="Confirm the `cgmanifest.json` hashes."):
    return {"items": [{"type": "deliver_skia_review", "summary": summary, "follow_up": follow_up}]}


class DeliverReviewTests(unittest.TestCase):
    def test_builds_factual_fields_from_report_and_refuses_unmatched_prose(self):
        body = comment_body(report(), request(), "789")
        self.assertIn("### Skia sync review: LOW risk", body)
        self.assertIn("| Companion PR | 🔍 Review required |", body)
        self.assertIn(f"?pr=123&skia={PAIR[2]}&skiasharp={PAIR[3]}", body)
        self.assertIn("- Confirm the `cgmanifest.json` hashes.", body)
        for item, error in (
            (request(summary="A different review."), "differs"),
            (request(follow_up=""), "flagged"),
            (request(follow_up="[Untrusted link](https://example.com)"), "plain"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                comment_body(report(), item, "789")

    def test_report_must_match_dispatch_even_if_filename_matches(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / PAIR[0] / f"{PAIR[2]}-{PAIR[3]}.json"
            path.parent.mkdir()
            wrong = report()
            wrong["meta"]["skiasharpPrNumber"] += 1
            path.write_text(json.dumps(wrong))
            with self.assertRaisesRegex(ValueError, "does not match"):
                load_report(Path(work), PAIR)

    def test_preview_uses_same_body_without_calling_github(self):
        body = comment_body(report(), request(), "789")
        with tempfile.TemporaryDirectory() as work, patch("deliver_review.gh_api") as api:
            summary = Path(work) / "summary.md"
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}):
                self.assertEqual(deliver(PAIR, body, preview=True), "skipped")
            self.assertIn(body, summary.read_text())
            api.assert_not_called()

    def test_main_updates_existing_bot_comment_only_if_pair_is_current(self):
        body = comment_body(report(), request(), "789")
        legacy = {"id": 7, "user": {"login": "github-actions[bot]"}, "body": MARKER}
        for comments, current, expected in (([], True, "POST"), ([legacy], True, "PATCH"),
                                            ([legacy], False, None), ([], False, None)):
            with (self.subTest(method=expected, has_comment=bool(comments)),
                  patch("deliver_review.gh_api", side_effect=([comments], {})) as api,
                  patch("deliver_review.is_current", return_value=current) as heads):
                self.assertEqual(deliver(PAIR, body, preview=False), "success" if expected else "skipped")
                heads.assert_called_once_with(*PAIR)
                self.assertEqual(api.call_count, 2 if expected else 1)
                if expected:
                    self.assertEqual(api.call_args.args[-2:], ("-X", expected))
                    self.assertEqual(api.call_args.kwargs["data"], {"body": body})

    def test_older_attempt_cannot_replace_newer_comment_for_same_pair(self):
        old = report()
        old["meta"]["analyzedAt"] = "2026-12-19T12:00:00Z"
        body = comment_body(old, request(), "789")
        new = {"id": 7, "user": {"login": "github-actions[bot]"},
               "body": comment_body(report(), request(), "790")}
        with patch("deliver_review.gh_api", return_value=[[new]]) as api:
            self.assertEqual(deliver(PAIR, body, preview=False), "skipped")
            api.assert_called_once()
